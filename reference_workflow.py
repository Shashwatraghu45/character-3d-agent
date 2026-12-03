"""Bounded local state for Claude Code's Gemini browser workflow (no API calls)."""

import argparse
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Generator

from build_prompts import render_prompts

ROOT = Path(__file__).resolve().parent
VIEWS = ("front", "left", "back")
CHECKS = (
    "matches_brief",
    "identity_consistent",
    "correct_views",
    "framing_and_pose",
    "modeling_readability",
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def image_suffix(data: bytes) -> str:
    # Signature checks are not decoding. The visual reviewer must open each file.
    if len(data) >= 16:
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            return ".png"
        if data.startswith(b"\xff\xd8\xff"):
            return ".jpg"
        if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            return ".webp"
    raise ValueError("Download is not a recognized PNG, JPEG, or WebP image.")


@dataclass
class Image:
    filename: str
    sha256: str


@dataclass
class State:
    brief_sha256: str
    attempt: int = 1
    phase: str = "generating"
    requested: list[str] = field(default_factory=list)
    images: dict[str, Image] = field(default_factory=dict)
    feedback: str = ""


class Workflow:
    def __init__(self, root: Path, name: str):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name):
            raise ValueError("Use a character name containing only letters, digits, hyphens, and underscores.")
        self.brief = root / "characters" / f"{name}.txt"
        self.folder = root / "output" / name / "references"
        self.state_path = self.folder / "state.json"

    @contextmanager
    def lock(self) -> Generator[None, None, None]:
        self.folder.mkdir(parents=True, exist_ok=True)
        lock_path = self.folder / ".lock"
        try:
            handle = lock_path.open("x", encoding="utf-8")
        except FileExistsError as error:
            raise ValueError(
                f"Workflow is locked: {lock_path}. If a process crashed, confirm it stopped before removing only this lock."
            ) from error
        try:
            with handle:
                yield
        finally:
            lock_path.unlink()

    def description(self) -> str:
        text = self.brief.read_text(encoding="utf-8-sig").strip()
        if not text:
            raise ValueError("The character description is empty.")
        return text

    def run(self) -> None:
        self.description()
        claude = shutil.which("claude")
        if claude is None:
            raise ValueError("Claude Code is missing. Run the setup for this operating system first.")
        prompt = (
            f"Follow CLAUDE.md. Create character {self.brief.stem}. "
            "Generate each reference view with `reference_workflow.py generate` (Antigravity "
            "headless). Read BROWSER_WORKFLOW.txt only if browser Gemini fallback is needed. "
            "Use the reference-reviewer agent for automatic approval, allow only one full "
            "regeneration round, then hand the approved paths to the modeling agents. "
            "Resume saved state rather than resetting it. Stop on security checks, limits, "
            "missing tools for the selected generator, or a failed second review. Do not bypass permissions."
        )
        subprocess.run(
            [claude, "--model", "sonnet", prompt],
            cwd=self.brief.parent.parent,
            check=True,
        )

    def save(self, state: State) -> None:
        temporary = self.folder / "state.tmp"
        temporary.write_text(json.dumps(asdict(state), indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, self.state_path)

    def load(self) -> State:
        raw = json.loads(self.state_path.read_text(encoding="utf-8"))
        raw["images"] = {view: Image(**image) for view, image in raw["images"].items()}
        state = State(**raw)
        if state.attempt not in (1, 2):
            raise ValueError("Invalid attempt counter; refusing to reset the retry budget.")
        if state.brief_sha256 != digest(self.description().encode("utf-8")):
            raise ValueError("Character brief changed. Restore it or use a new character name; do not reuse approval.")
        for view, image in state.images.items():
            if view not in VIEWS or image.filename not in {view + ext for ext in (".png", ".jpg", ".webp")}:
                raise ValueError("Invalid stored image filename.")
            if digest((self.attempt_dir(state) / image.filename).read_bytes()) != image.sha256:
                raise ValueError(f"{view} image changed after ingestion; review cannot be reused.")
        return state

    def attempt_dir(self, state: State) -> Path:
        return self.folder / f"attempt-{state.attempt}"

    def start(self) -> dict:
        if self.state_path.exists() or (self.folder / "approved").exists():
            raise ValueError("Workflow already exists. Use status to resume; start never resets the budget.")
        state = State(brief_sha256=digest(self.description().encode("utf-8")))
        self.attempt_dir(state).mkdir(parents=True, exist_ok=False)
        self.save(state)
        return self.status()

    def request(self, view: str) -> dict:
        state = self.load()
        if state.phase != "generating" or view not in VIEWS or view in state.requested:
            raise ValueError("This generation request is not allowed or was already reserved. Do not resubmit it.")
        if view != "front" and "front" not in state.images:
            raise ValueError("Generate and ingest this attempt's front image before side/back views.")
        prompts = render_prompts(self.description())
        prompt = prompts["1-front.txt" if view == "front" else "2-views.txt"]
        if view != "front":
            prompt += f"\nFor THIS request generate ONLY the {view} view as ONE image, not a sheet or collage.\n"
        else:
            prompt += "\nGenerate exactly ONE image, not a sheet or collage.\n"
        if state.feedback:
            prompt += "\nPrevious set failed review. Correct these visual issues:\n" + state.feedback
        prompt_path = self.attempt_dir(state) / f"{view}-request.txt"
        prompt_path.write_text(prompt, encoding="utf-8")
        state.requested.append(view)
        self.save(state)
        return {
            "attempt": state.attempt,
            "view": view,
            "prompt_file": str(prompt_path),
            "attach": [] if view == "front" else [
                str(self.attempt_dir(state) / state.images["front"].filename)
            ],
            "instruction": "Submit this reserved prompt ONCE to the selected image generator, then ingest its original image. A reservation consumes this view's request.",
        }

    def ingest(self, view: str, source: Path) -> dict:
        state = self.load()
        if state.phase != "generating" or view not in state.requested or view in state.images:
            raise ValueError("Reserve this view first; an ingested image cannot be replaced within an attempt.")
        if not 16 <= source.stat().st_size <= 10 * 1024 * 1024:
            raise ValueError("Expected an image download between 16 bytes and 10 MB.")
        data = source.read_bytes()
        image = Image(view + image_suffix(data), digest(data))
        if any(existing.sha256 == image.sha256 for existing in state.images.values()):
            raise ValueError("The same download was supplied for two different views.")
        target = self.attempt_dir(state) / image.filename
        with target.open("xb") as handle:
            handle.write(data)
        state.images[view] = image
        if set(state.images) == set(VIEWS):
            state.phase = "ready_for_review"
        self.save(state)
        return self.status()

    def generate(self, view: str) -> dict:
        """Reserve a view, have Antigravity (agy headless) generate it, then ingest it."""
        agy = shutil.which("agy")
        if agy is None:
            raise ValueError("Antigravity CLI (agy) not found. Install/sign in to Antigravity or use the browser fallback before reserving a request.")
        info = self.request(view)
        inbox = self.folder.parent / "antigravity-inbox" / f"attempt-{info['attempt']}"
        inbox.mkdir(parents=True, exist_ok=True)
        attach = "".join(f"Use this image as the identity reference: {path}\n" for path in info["attach"])
        task = (
            f"Read the image-generation prompt in {info['prompt_file']} and follow it exactly.\n{attach}"
            f"Generate exactly ONE image and save the original image file as {inbox / view} "
            "with its true extension (.png, .jpg or .webp). Write nothing else outside that folder."
        )
        log_dir = self.folder.parent / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / f"antigravity-attempt-{info['attempt']}-{view}.log"
        try:
            with log_path.open("w", encoding="utf-8") as log:
                result = subprocess.run(
                    [agy, "-p", task, "--print-timeout", "5m"],
                    cwd=self.brief.parent.parent,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=360,
                    check=False,
                )
        except subprocess.TimeoutExpired as error:
            raise ValueError(
                f"Antigravity timed out while generating {view}; inspect {log_path}. "
                "The reserved request is consumed; do not resubmit it."
            ) from error
        if result.returncode != 0:
            raise ValueError(
                f"Antigravity failed with exit code {result.returncode} while generating {view}; "
                f"inspect {log_path}. The reserved request is consumed; do not resubmit it."
            )
        found = [p for p in inbox.glob(view + ".*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
        if len(found) != 1:
            raise ValueError(
                f"Antigravity produced {len(found)} matching files in {inbox}; the {view} request is consumed. Inspect, do not resend."
            )
        status = self.ingest(view, found[0])
        status["generation_log"] = str(log_path)
        return status

    def decide(self, report_path: Path) -> dict:
        state = self.load()
        if state.phase != "ready_for_review":
            raise ValueError("All three current images must be ingested before review.")
        report = json.loads(report_path.read_text(encoding="utf-8-sig"))
        if not isinstance(report, dict):
            raise ValueError("Review must be a JSON object.")
        expected_hashes = {view: image.sha256 for view, image in state.images.items()}
        if (
            type(report.get("attempt")) is not int
            or report["attempt"] != state.attempt
            or report.get("brief_sha256") != state.brief_sha256
            or report.get("image_sha256") != expected_hashes
        ):
            raise ValueError("Review does not identify this exact attempt, brief, and three image hashes.")
        checks = report.get("checks")
        if not isinstance(checks, dict) or set(checks) != set(CHECKS):
            raise ValueError("Review must include every required check exactly once.")
        for check in checks.values():
            if (
                not isinstance(check, dict)
                or type(check.get("passed")) is not bool
                or not isinstance(check.get("reason"), str)
                or not check["reason"].strip()
            ):
                raise ValueError("Every check requires a boolean passed and a nonempty evidence-based reason.")
        passed = all(check["passed"] for check in checks.values())
        if passed:
            approved = self.folder / "approved"
            if approved.exists():
                raise ValueError("Approved images already exist; refusing to overwrite them.")
            staging = self.folder / "approval-staging"
            staging.mkdir(exist_ok=False)
            for image in state.images.values():
                shutil.copyfile(self.attempt_dir(state) / image.filename, staging / image.filename)
            (staging / "review.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            staging.rename(approved)
            state.phase = "approved"
        else:
            state.feedback = json.dumps(
                {name: check["reason"] for name, check in checks.items() if not check["passed"]},
                indent=2,
            )
            state.phase = "retry_available" if state.attempt == 1 else "blocked"
        (self.attempt_dir(state) / "review.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        self.save(state)
        return self.status()

    def retry(self) -> dict:
        state = self.load()
        if state.phase != "retry_available" or state.attempt != 1:
            raise ValueError("Only one regeneration round is allowed, and only after a failed review.")
        state.attempt = 2
        state.phase = "generating"
        state.images = {}
        state.requested = []
        self.attempt_dir(state).mkdir(exist_ok=False)
        self.save(state)
        return self.status()

    def status(self) -> dict:
        state = self.load()
        result = asdict(state)
        result["review_checks"] = list(CHECKS)
        directory = self.folder / "approved" if state.phase == "approved" else self.attempt_dir(state)
        result["image_paths"] = {
            view: str(directory / image.filename) for view, image in state.images.items()
        }
        if state.phase == "approved":
            for view, image in state.images.items():
                if digest((directory / image.filename).read_bytes()) != image.sha256:
                    raise ValueError(f"Approved {view} changed; refusing modeling handoff.")
        return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "start", "status", "request", "generate", "ingest", "decide", "retry"))
    parser.add_argument("name")
    parser.add_argument("--view", choices=VIEWS)
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    if args.command in ("request", "generate", "ingest") and args.view is None:
        parser.error("--view is required")
    if args.command in ("ingest", "decide") and args.file is None:
        parser.error("--file is required")
    try:
        workflow = Workflow(ROOT, args.name)
        if args.command == "run":
            workflow.run()
            return 0
        with workflow.lock():
            if args.command == "request":
                assert args.view is not None
                result = workflow.request(args.view)
            elif args.command == "generate":
                assert args.view is not None
                result = workflow.generate(args.view)
            elif args.command == "ingest":
                assert args.view is not None and args.file is not None
                result = workflow.ingest(args.view, args.file)
            elif args.command == "decide":
                assert args.file is not None
                result = workflow.decide(args.file)
            else:
                result = getattr(workflow, args.command)()
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        print(f"Reference workflow stopped: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
