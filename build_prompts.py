"""Build image-generation prompts for every character in characters/.

Usage: python build_prompts.py [character-name ...]
Writes output/<name>/1-front.txt and 2-views.txt.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parent
TEMPLATES = sorted((ROOT / "templates").glob("*.txt"))


def render_prompts(description: str) -> dict[str, str]:
    if not TEMPLATES:
        raise ValueError("No prompt templates found in templates.")
    return {
        template.name: template.read_text(encoding="utf-8").replace("{{CHARACTER}}", description)
        for template in TEMPLATES
    }


def main() -> int:
    wanted = set(sys.argv[1:])
    characters = [
        p for p in sorted((ROOT / "characters").glob("*.txt"))
        if not p.name.startswith("_") and (not wanted or p.stem in wanted)
    ]
    if not characters:
        print("No characters found. Copy characters/_template.txt to characters/<name>.txt.")
        return 1
    for character in characters:
        description = character.read_text(encoding="utf-8").strip()
        out_dir = ROOT / "output" / character.stem
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, text in render_prompts(description).items():
            (out_dir / name).write_text(text, encoding="utf-8")
        print(f"{character.stem}: wrote {len(TEMPLATES)} prompts to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
