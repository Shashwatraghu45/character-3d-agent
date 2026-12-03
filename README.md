# Character-to-3D Agent Kit (v0.3 prototype)

Describe an anime-style character to Claude Code. It asks about anything missing, has
Antigravity generate front / left / back reference images, reviews them automatically
(one regeneration round allowed), then builds a stylized bust in Blender with a simple
open/closed mouth control.

> **Status: prototype, not a verified end-to-end pipeline.** Setup scripts, prompts,
> review/approval state and agent routing are implemented and unit-tested with mocks.
> **Not yet verified:** that `agy -p` (Antigravity CLI headless mode) can generate and save
> images, live model delegation, and real Blender character modeling. Mac setup tests
> could not be run on the development machine. See [README.txt](README.txt) for details.

## Requirements
- Windows 10/11 (with winget) or macOS (with [Homebrew](https://brew.sh))
- A Claude Code account with Sonnet and Opus access
- A Google account with Antigravity access
- Setup installs Git, Python, Blender, Claude Code and the Antigravity CLI (`agy`) after asking

## Step-by-step
1. **Get the project**
   ```
   git clone https://github.com/Shashwatraghu45/character-3d-agent.git
   cd character-3d-agent
   ```
2. **Install tools once on this computer** (asks before installing)
   - Windows: `powershell -ExecutionPolicy Bypass -File .\setup.ps1`
   - Mac: `bash setup-macos.sh`

   It also runs a Blender smoke test; open the `smoke.png` it produces to check it.
   Do not rerun setup for each character.
3. **Sign in to Antigravity** (cannot be automated): run `agy` once and follow the prompts,
   then in a new terminal run `agy --version`.
4. **Test image generation** — this decides whether the main path works:
   ```
   agy -p "Generate a simple red circle and save the image as test.png in the current folder"
   ```
   Confirm `test.png` really exists. If not, the Antigravity path won't work yet;
   use the browser Gemini fallback described in [README.txt](README.txt).
5. **Start Claude Code** in the project folder: `claude`, sign in, then `/model sonnet`.
6. **Describe a character**, e.g. *"Make a 3D model of a silver-haired girl with green eyes and a navy jacket."* Answer its questions.
7. **Let it run.** Approve the permission prompts Claude Code shows. Output goes to `output/<name>/`. The coordinator uses the Antigravity instructions; it reads browser fallback instructions only if Gemini is needed.
8. **More characters:** repeat step 6. Each character gets its own file in `characters/`.

If it stops, the usual causes are Antigravity sign-in, a usage limit, or a failed second review.

## Keep modeling runs bounded
- The planner returns a plan of at most 500 words.
- The builder reuses an existing character script when available, keeps one canonical script per character, and patches only affected code.
- Routine variations skip the Opus planning call; one builder task handles the whole modeling run instead of reloading context for each fix.
- Modeling is capped at three render/fix cycles per character. Final front/left/back, reload, and mouth checks still run.
- Each fix uses one diagnostic preview at 512px or smaller, limited to the view needed for that issue.
- Antigravity console output is saved under `output/<name>/logs/`; check the named log only when generation fails.
- Blender verbose output should be logged in the character output folder, not pasted wholesale into Claude's conversation.

## Scope and limits
- Three references only (front, left, back), neutral mouth; Blender adds one open/closed mouth control. This is a basic talking flap, not audio-driven lip-sync.
- Reference images do not automatically reconstruct an accurate mesh; expect iteration.
- Model routing (Sonnet for builds, Opus for planning/recovery) is instruction-based delegation, and all usage counts against your plans.

## Layout
| Path | Purpose |
|---|---|
| `CLAUDE.md`, `.claude/agents/` | Coordinator rules and the Sonnet/Opus agents |
| `reference_workflow.py` | Reservation, generation, review and one-retry state |
| `BROWSER_WORKFLOW.txt` | Instructions loaded only for browser-Gemini fallback |
| `setup.ps1`, `setup-macos.sh`, `smoke_test.py` | Setup and Blender smoke test |
| `characters/`, `templates/`, `build_prompts.py` | Per-character briefs and prompt templates |
| `tests/` | Unit and mocked installer tests |

Run tests: `python -m unittest discover -s tests -p test_reference_workflow.py -v`
