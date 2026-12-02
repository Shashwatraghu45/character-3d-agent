#!/bin/bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf -- "$WORK"' EXIT

export FIXTURE="$WORK/project with spaces"
export MOCK_PREFIX="$WORK/brew with spaces"
export MOCK_LOG="$WORK/brew.log"
mkdir -p "$FIXTURE" "$MOCK_PREFIX/bin"
cp "$ROOT/setup-macos.sh" "$ROOT/smoke_test.py" "$FIXTURE/"

cat > "$WORK/fake-tool" <<'STUB'
#!/bin/bash
case "${0##*/}" in
    git|python3)
        if [ "${MOCK_NEEDS_INSTALL:-0}" = 1 ] && [ ! -f "$MOCK_PREFIX/${0##*/}.installed" ]; then
            exit 1
        fi
        printf 'mock version\n'
        ;;
    claude) printf 'mock Claude\n' ;;
    blender)
        if [ "${1:-}" = "--version" ]; then printf 'mock Blender\n'; exit 0; fi
        if [ "${MOCK_RENDER:-ok}" = "exit" ]; then exit 7; fi
        if [ "${MOCK_RENDER:-ok}" = "missing" ]; then exit 0; fi
        printf 'mock blend' > "${!#}/smoke.blend"
        printf 'mock png' > "${!#}/smoke.png"
        ;;
esac
STUB
cat > "$MOCK_PREFIX/bin/uname" <<'STUB'
#!/bin/bash
printf '%s\n' "${MOCK_OS:-Darwin}"
STUB
cat > "$MOCK_PREFIX/bin/brew" <<'STUB'
#!/bin/bash
if [ "$1" = "--prefix" ]; then printf '%s\n' "$MOCK_PREFIX"; exit 0; fi
printf '%s\n' "$*" >> "$MOCK_LOG"
if [ "${MOCK_BREW_FAIL:-0}" = 1 ]; then exit 9; fi
case "${!#}" in
    git) touch "$MOCK_PREFIX/git.installed" ;;
    python) touch "$MOCK_PREFIX/python3.installed" ;;
    claude-code) cp "$MOCK_TOOL" "$MOCK_PREFIX/bin/claude"; chmod +x "$MOCK_PREFIX/bin/claude" ;;
    blender) cp "$MOCK_TOOL" "$MOCK_PREFIX/bin/blender"; chmod +x "$MOCK_PREFIX/bin/blender" ;;
    *) exit 99 ;;
esac
STUB
chmod +x "$WORK/fake-tool" "$MOCK_PREFIX/bin/uname" "$MOCK_PREFIX/bin/brew"
export MOCK_TOOL="$WORK/fake-tool"
export SKIP_ANTIGRAVITY=1
export PATH="$MOCK_PREFIX/bin:/usr/bin:/bin"
for tool in git python3 claude blender; do cp "$MOCK_TOOL" "$MOCK_PREFIX/bin/$tool"; done

run_setup() {
    local answer="$1"
    local expected="$2"
    local actual=0
    printf '%s\n' "$answer" | bash "$FIXTURE/setup-macos.sh" > "$WORK/result.log" 2>&1 || actual=$?
    if [ "$actual" -ne "$expected" ]; then
        cat "$WORK/result.log"
        printf 'Expected exit %s, got %s\n' "$expected" "$actual" >&2
        exit 1
    fi
}

export MOCK_OS=Linux
run_setup y 1
grep -q 'for macOS' "$WORK/result.log"
[ ! -e "$MOCK_LOG" ]
export MOCK_OS=Darwin

run_setup n 0
grep -q 'Cancelled' "$WORK/result.log"
[ ! -e "$MOCK_LOG" ]
[ ! -d "$FIXTURE/output" ]

export BLENDER_PATH="$WORK/not an executable"
run_setup y 1
grep -q 'BLENDER_PATH is not executable' "$WORK/result.log"
unset BLENDER_PATH

run_setup y 0
[ ! -e "$MOCK_LOG" ]
[ "$(cat "$FIXTURE/blender-path.txt")" = "$MOCK_PREFIX/bin/blender" ]
grep -q 'Smoke-test artifacts created' "$WORK/result.log"

# Existing successful artifacts must not mask a later failed render.
export MOCK_RENDER=exit
run_setup y 7
if grep -q 'Smoke-test artifacts created' "$WORK/result.log"; then exit 1; fi
export MOCK_RENDER=missing
run_setup y 1
grep -q 'did not create a nonempty smoke.blend' "$WORK/result.log"
unset MOCK_RENDER

export MOCK_NEEDS_INSTALL=1
export MOCK_BREW_FAIL=1
run_setup y 9
grep -q '^install git$' "$MOCK_LOG"
if grep -q 'Smoke-test artifacts created' "$WORK/result.log"; then exit 1; fi
unset MOCK_BREW_FAIL
: > "$MOCK_LOG"
rm "$MOCK_PREFIX/bin/claude" "$MOCK_PREFIX/bin/blender"
run_setup y 0
for install in 'install git' 'install python' 'install --cask claude-code' 'install --cask blender'; do
    grep -qx -- "$install" "$MOCK_LOG"
done
[ "$(wc -l < "$MOCK_LOG" | tr -d ' ')" = 4 ]

printf 'PASS: platform guard, consent, invalid path, existing tools, render failures, and dependency installation (mocked).\n'
