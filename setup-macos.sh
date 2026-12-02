#!/bin/bash
set -euo pipefail

trap 'printf "Setup failed at line %s. Resolve the error above before retrying.\n" "$LINENO" >&2' ERR

fail() {
    printf 'Error: %s\n' "$*" >&2
    exit 1
}

if [ "$(uname -s)" != "Darwin" ]; then
    fail "This installer is for macOS. On Windows, use setup.ps1."
fi

if [ "$#" -gt 0 ]; then
    fail "No arguments are supported. Run: bash setup-macos.sh"
fi

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
[ -f "$ROOT/smoke_test.py" ] || fail "smoke_test.py is missing. Copy the whole project folder."

BREW="$(command -v brew || true)"
if [ -z "$BREW" ]; then
    for candidate in /opt/homebrew/bin/brew /usr/local/bin/brew; do
        if [ -x "$candidate" ]; then
            BREW="$candidate"
            break
        fi
    done
fi
[ -n "$BREW" ] || fail "Install Homebrew from https://brew.sh, complete its setup instructions, then rerun this script."
BREW_PREFIX="$("$BREW" --prefix)"
export PATH="$BREW_PREFIX/bin:$BREW_PREFIX/sbin:$PATH"

if [ -n "${BLENDER_PATH:-}" ] && [ ! -x "$BLENDER_PATH" ]; then
    fail "BLENDER_PATH is not executable: $BLENDER_PATH"
fi

find_blender() {
    if [ -n "${BLENDER_PATH:-}" ]; then
        printf '%s\n' "$BLENDER_PATH"
        return
    fi
    if command -v blender >/dev/null 2>&1; then
        command -v blender
        return
    fi
    local candidate
    for candidate in /Applications/Blender.app/Contents/MacOS/Blender \
        "$HOME/Applications/Blender.app/Contents/MacOS/Blender"; do
        if [ -x "$candidate" ]; then
            printf '%s\n' "$candidate"
            return
        fi
    done
    return 1
}

printf '%s\n' \
    "This will install missing Git, Python 3, Claude Code, Blender using Homebrew, and the Antigravity CLI using Google's official installer." \
    "It then runs the local Blender smoke-test script and saves its artifacts." \
    "It does not sign in or configure API billing. Google's CLI installer may add its bin directory to your shell profile." \
    "Homebrew downloads require internet access; installers may request approval."
read -r -p "Continue? [y/N] " answer || fail "Confirmation required; rerun in an interactive terminal."
case "$answer" in
    y|Y|yes|YES) ;;
    *) printf 'Cancelled; no packages installed.\n'; exit 0 ;;
esac

if ! command -v git >/dev/null 2>&1 || ! git --version >/dev/null 2>&1; then
    "$BREW" install git
fi
if ! command -v python3 >/dev/null 2>&1 || ! python3 --version >/dev/null 2>&1; then
    "$BREW" install python
fi
if ! command -v claude >/dev/null 2>&1; then
    "$BREW" install --cask claude-code
fi
if ! BLENDER="$(find_blender)"; then
    "$BREW" install --cask blender
    BLENDER="$(find_blender)" || fail "Blender was installed but not found. Set BLENDER_PATH to its executable and retry."
fi
hash -r

# Antigravity CLI is optional (browser Gemini is the fallback), so failure only warns.
if ! command -v agy >/dev/null 2>&1 && [ -z "${SKIP_ANTIGRAVITY:-}" ]; then
    if curl -fsSL https://antigravity.google/cli/install.sh | bash; then
        export PATH="$HOME/.local/bin:$PATH"
    else
        printf 'WARNING: Antigravity CLI install failed. Install it from antigravity.google/docs/cli/install.\n'
    fi
fi
if command -v agy >/dev/null 2>&1; then
    if ! agy --version; then
        printf 'WARNING: Antigravity CLI was found but its version check failed; browser Gemini remains available.\n'
    fi
fi

git --version
python3 --version
claude --version
"$BLENDER" --version

mkdir -p "$ROOT/output"
# A fresh directory prevents stale artifacts from producing a false success.
OUT_DIR="$(mktemp -d "$ROOT/output/smoke-test-macos.XXXXXX")"
"$BLENDER" --background --factory-startup --python-exit-code 1 \
    --python "$ROOT/smoke_test.py" -- "$OUT_DIR"
[ -s "$OUT_DIR/smoke.blend" ] || fail "Blender did not create a nonempty smoke.blend in $OUT_DIR."
[ -s "$OUT_DIR/smoke.png" ] || fail "Blender did not create a nonempty smoke.png in $OUT_DIR."
printf '%s\n' "$BLENDER" > "$ROOT/blender-path.txt"

printf '\nSmoke-test artifacts created: %s\n' "$OUT_DIR"
printf '%s\n' \
    "Open smoke.png to check the render visually; model reload is not tested here." \
    "Blender's executable path is saved in blender-path.txt." \
    "In Terminal, change to this project folder, run claude, and sign in." \
    "Then start the coordinator with: claude --model sonnet" \
    "Generate character prompts on Mac with: python3 build_prompts.py" \
    "For Antigravity-first generation, sign in with agy once, then use the conversation workflow in CLAUDE.md." \
    "For browser Gemini fallback, complete the Chrome setup in README.txt, then:" \
    "python3 reference_workflow.py run <name>"
