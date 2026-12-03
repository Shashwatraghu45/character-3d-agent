CHARACTER-TO-3D AGENT KIT: v0.3 ANTIGRAVITY-FIRST PROTOTYPE

QUICK START (step by step)
1. Copy this whole folder to the computer (keep the hidden .claude folder).
2. Install tools once on this computer. Windows: right-click setup.ps1 > Run with PowerShell (or
   `powershell -ExecutionPolicy Bypass -File setup.ps1`). Mac: `bash setup-macos.sh`.
   It installs Git, Python, Blender, Claude Code and the Antigravity CLI
   (`agy`, via Google's official installer) and tests Blender; it asks first.
   Do not repeat setup for each character.
3. Sign in to Antigravity yourself (a Google login cannot be automated): run
   `agy` once and follow the prompt. Then confirm in a NEW terminal: `agy --version`.
   Then test whether headless mode can create and save an image:
   `agy -p "Generate a simple red circle and save the image as test.png in the current folder"`.
   Confirm the actual file exists. If it does not, report the result; don't assume
   the CLI supports image output. Browser Gemini is the fallback.
4. Open a terminal in this folder, run `claude`, sign in when asked (Claude Code
   with a plan that includes Sonnet and Opus), then `/model sonnet`.
5. Type your character idea, e.g. "Make a 3D model of a silver-haired girl with
   green eyes and a navy jacket". Answer Claude's questions.
6. Wait. The intended flow is Antigravity front/left/back images, automatic
   review (one redo allowed), then Blender modeling and mouth-open/closed
   previews. This CLI image-generation/file-save path has NOT been verified;
   first run the test below. Approve permission prompts Claude Code shows.
   Output is in output\<name> if the run completes.
7. Many characters: just repeat step 5 with a new idea in the same session.
If Claude stops, read its message: usual causes are an Antigravity sign-in,
usage limit, or a failed second review.

Token-conscious modeling
- The planner's initial plan is capped at 500 words.
- The builder reuses a completed character script when available. It keeps one
  canonical script per character, separates shared build functions from
  character-specific data, and patches only affected code.
- Routine variations skip the Opus planning call. One builder task should handle
  the entire modeling run rather than reloading context for each fix.
- Modeling stops after three render/fix cycles per character. This excludes the
  one-time setup smoke test and required final front/left/back, reload, and
  mouth-open/closed verification renders. Two failed fixes for the same issue
  may trigger Opus diagnosis, but do not add cycles.
- Use one relevant preview at 512px or smaller for each fix. Blender's final
  views and mouth checks are still required.
- Antigravity console output is logged in output\\<name>\\logs. Blender verbose
  output should also go to a character-specific log. Share only exit status,
  artifact paths and a short relevant error excerpt with Claude, not full logs
  or entire scripts.
- Setup and smoke testing are once per computer. Do not reinstall tools or
  repeat environment research for every new character.

Goal
Use browser Gemini or Antigravity for anime-style character reference images, then
Claude Code and Blender for modeling and preview renders.

Current status
This prototype contains preparation templates, setup scripts, and a local tool
check. Claude Code instructions configure Sonnet implementation and Opus
planning/recovery. The Antigravity CLI installer is included; its documented
headless mode is wired to the workflow helper, but generating and saving actual
images through `agy -p` has NOT been verified. Browser Gemini is a fallback and
also requires testing on the target machine. Blender control uses agent-written
scripts, not a preinstalled integration or trained 3D model. End-to-end
character modeling, routing, and export are not live-verified.
No software or dependencies have been installed on the development computer.
No custom API key is required; model usage and account limits still apply.

Ready for transfer, not production-certified
- Included: reusable prompts, three model-specific agents, Windows/Mac setup,
  Antigravity CLI installation and headless orchestration, browser fallback
  instructions, saved request/retry/approval state, a Blender smoke test, and
  focused workflow tests.
- Not included: unattended login/security handling, guaranteed model quality,
  audio-driven lip-sync, or a full-body base model.
- Real acceptance test on the target computer: sign in to Claude Code, confirm
  all three agents are discovered and both models are available. Connect Chrome,
  generate/download one reference set in Gemini, inspect AI review and hashes,
  and verify it hands off without manually copying images or design approval.
  Pass the Blender smoke test and inspect its render, then model that character.
  Inspect saved/reloaded geometry and mouth-open/mouth-closed renders.

Pre-transfer validation
- Passed in this recheck: all 13 focused Python workflow tests, PowerShell
  syntax parsing, and the mocked Windows setup test (consent, successful smoke
  test, and failure cases). The Mac test could not run here because Git Bash is
  blocked by the sandbox's MSYS named-object restriction.
- Earlier: mocked Mac installer cases and example prompt generation passed.
  v0.2: 12 focused Python workflow tests passed, including one-retry exhaustion,
  stale/malformed review rejection, approval integrity, and launcher arguments.
  Pylance reported no diagnostics for the workflow helper.
- The latest Bash recheck was blocked by sandbox policy when Git Bash could
  not create its MSYS named object. Earlier Mac installer tests passed, but
  the latest setup-message change was not rerun. To rerun, update sandbox
  policy to permit Git Bash's required MSYS named-object access.
- No real installations, model calls, Blender renders, or character models
  have been run as part of this validation. Run the acceptance test above
  on the destination computer before relying on the workflow.

First prototype
Start with one head-and-shoulders character to evaluate likeness, solid hair
shapes, and clothing details. Full-body work comes after that quality check.
Reference images do not automatically reconstruct an accurate 3D mesh.

OPTIONAL FALLBACK: browser Gemini setup on Windows or Mac
Use this only when Antigravity CLI is unavailable or the user requests Gemini.
1. Run this project's OS setup below to install the modeling tools.
2. Install Google Chrome (or another supported Chromium browser), then install
   the official Claude in Chrome extension from:
   https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn
   The project installer does not silently install the browser or extension.
3. Use a direct eligible Anthropic plan, sign in with Claude Code /login, and
   sign into the extension. API keys, setup-token-only login, third-party model
   providers, and some organization policies do not support this integration.
4. Open Gemini in that browser and sign in yourself. Confirm your account
   supports image generation. Sign-in, CAPTCHAs, site permissions, usage-limit
   decisions, and purchases are never auto-approved.
5. In this project folder run claude --model sonnet --chrome and use /chrome
   to check the connection. Approve access only to the workflow sites needed.
   Never use a permission-bypass flag. Native Windows and macOS are supported;
   the official Chrome integration does not support WSL.
6. Exit that check session before launching a character. No API key, browser
   password export, Playwright install, or new paid API is required.

Image generator choice
Antigravity is used first through its headless CLI (`agy -p`): Claude Code
runs `reference_workflow.py generate <name> --view <view>`, Antigravity saves the
image into output\<name>\antigravity-inbox\, and Claude ingests, reviews and
approves it, then the Blender agents take over. Browser Gemini (Chrome
extension) is the fallback. One attempt never mixes generators.
Easiest use: open a terminal in this folder, run `claude --model sonnet`, and
describe the character; Claude asks about missing essentials. First verify the
Antigravity CLI image test on your machine. The helper has no safe fallback
after a view is reserved. Authentication failure during headless generation
also consumes that reservation; sign in interactively before using the helper.

AUTOMATED MODE: run a character
1. Copy characters\_template.txt to characters\<name>.txt and fill it in.
   Names must start with a letter/digit and use only letters, digits, _ or -.
2. From the project folder run:
   Windows: python reference_workflow.py run <name>
   Mac:     python3 reference_workflow.py run <name>
   Replace <name> with the filename without .txt. This starts Claude Code on
   Sonnet for Antigravity-first generation. Chrome is not required unless you
   choose the browser Gemini fallback. Keep the window open.
3. The coordinator follows CLAUDE.md and the selected generator's instructions.
   It reads BROWSER_WORKFLOW.txt only if browser Gemini fallback is needed. It submits one prompt per view,
   downloads images, ingests actual files, and calls reference-reviewer (Sonnet).
   No routine manual reference-design approval is needed.
4. If all five review checks pass, the helper copies approved references into
   output/<name>/references/approved and the coordinator passes their exact
   paths to the Opus planner and Sonnet builder. No manual image handoff.
5. A failed review allows ONE complete replacement set, then stops if the
   second review also fails. Maximum: six reserved single-view submissions,
   not a guarantee of Gemini's image count or quota charges. Browser actions,
   uploads, and reviews also consume Claude usage. Unexpected output is not
   approved simply because the budget is exhausted.

The five checks are brief match, identity consistency, correct views, framing/
pose, and modeling readability. They are subjective AI judgments, not proof
that you will like the design. You can inspect all images and review.json.
Final 3D quality and script/security permissions still require your attention.

State is saved under output/<name>/references, including both attempts and
reviews. Restart the same run command to resume, not reset, saved work.
Do not delete state or rename a failed character to evade the retry limit.
Reserved prompts are never submitted twice automatically. Missing downloads,
changed images/briefs, unsupported tools, account limits, and UI failures stop
the stage with an error. If a browser tool cannot download or identify the
generated file reliably, it must report that blocker; there is no silent
screenshot/manual fallback. Browser UI changes can break the workflow.
This needs a live Gemini/Chrome/Claude acceptance test on the target computer.
Official browser integration: https://code.claude.com/docs/en/chrome

Local helper commands (normally run by the coordinator)
    python reference_workflow.py start <name>
    python reference_workflow.py status <name>
    python reference_workflow.py request <name> --view front
    python reference_workflow.py ingest <name> --view front --file "<download>"
    python reference_workflow.py decide <name> --file "<review-json>"
    python reference_workflow.py retry <name>
Use python3 on Mac. Repeat request/ingest for left and back. A request reserves
one submission. The helper does not itself control Chrome or judge images.
It checks file signatures (PNG/JPEG/WebP, up to 10 MB), duplicate content,
hashes, report identifiers/schema, and retry budget. The reviewer must open
and inspect all three real image files; a signature is not a decoding check.
Actual image suffixes are preserved, not renamed blindly to .png.
Tests: python -m unittest discover -s tests -p test_reference_workflow.py -v

MANUAL ALTERNATIVE: making any number of characters
1. Copy characters\_template.txt to characters\<name>.txt and describe the
   character in plain words (see characters\example.txt).
2. Run:  python build_prompts.py            (all characters)
         python build_prompts.py <name>    (only that character)
   This writes output\<name>\1-front.txt and 2-views.txt.
   The prompts come from templates\; edit those to change every character.
3. In browser Gemini or Antigravity, use 1-front.txt, approve front.png, then attach front.png
   and run 2-views.txt (left and back). That is 3 images per character:
   front, left, back. Confirm that your installed version
   and account actually support generating/exporting images.
   Save images to output\<name>\front.png, left.png, and back.png.
   If the app cannot export two views at once, use the same second prompt for
   each missing view separately. Three approved images is the target, not a
   guarantee of only three generation attempts. Review consistency yourself.
   On Mac use forward slashes in paths and python3 instead of python.

Steps
1. Create character files as described above.
2. Generate and approve the reference images for each character.
3. Inspect the views for consistency before modeling.
4. Run the setup for your operating system below; Gemini may stay in a browser.
5. Verify a minimal Claude Code-to-Blender connection before adding automation.
   The first integration test should create a simple object, save a .blend
   file, and render an image. Character modeling comes after this test.
6. Model the bust with a single open/closed mouth control (shape key or jaw)
   plus a simple mouth interior, built from the closed-mouth front image.
   This gives basic talking flap only, not accurate audio-driven lip-sync.
7. Add approval before generated scripts run. Keep initial scripts limited to
   project files; do not allow arbitrary shell commands or network operations.

Tool check (Windows)
From this directory, run:
    .\check-tools.ps1 | Format-Table -AutoSize

For applications outside PATH, supply their real executable paths:
    .\check-tools.ps1 -ClaudePath 'C:\actual\path\claude.exe' -AntigravityPath 'C:\actual\path\Antigravity.exe' -BlenderPath 'C:\actual\path\blender.exe' | Format-Table -AutoSize

The example paths are placeholders. The checker only locates files; it does
not launch applications or verify login, subscriptions, capabilities, or
integration. Missing tools are reported explicitly. Invalid supplied paths
raise an error. It does not change PowerShell execution policy.

Manual-alternative handoff
Approved images -> Claude Code -> reviewed Blender Python script -> Blender
project and preview renders -> human review -> revisions.

Subscription access does not imply API access. Unattended coordination remains
unverified until supported interfaces in the installed apps are confirmed.

Setting up on another Windows PC
1. Copy this whole folder (including the hidden .claude folder) to the new PC.
2. Open PowerShell in the folder and run:
       powershell -ExecutionPolicy Bypass -File .\setup.ps1
   After confirmation it uses winget to install Git, Python, Node.js and Blender if missing, installs
   Claude Code with npm, attempts Google's official Antigravity CLI installer,
   then runs a Blender smoke test (cube -> smoke.blend +
   smoke.png in a fresh output\smoke-test-windows-* folder). A failed command
   or missing/empty artifact stops setup. Inspect the render yourself; these
   checks do not prove model reload. It saves Blender's path to blender-path.txt.
   Needs Windows 10/11 with winget and an internet connection. Installs may show
   admin prompts. The ExecutionPolicy flag applies to that one command only.
3. Run `claude` once in the folder and sign in with your Claude account.
4. Start the agent: claude --model sonnet
If a tool is not found after installation, open a new terminal and rerun setup.
Sign in to Antigravity with `agy` interactively before headless generation.
Configure Chrome only if using the browser Gemini fallback.
Not yet tested on a clean PC.

Setting up on a Mac
1. Copy the whole folder, including CLAUDE.md and the hidden .claude folder.
   The prompts, agent definitions, and Blender Python script are shared
   between Windows and macOS; setup.ps1 itself is Windows-only.
2. Install Homebrew from https://brew.sh if it is not already installed.
   Follow its terminal setup instructions. Homebrew may also require Apple's
   Command Line Tools. Do not run this project's setup using sudo.
3. In Terminal, change to the copied project folder and run:
       bash setup-macos.sh
   Review the confirmation before agreeing. It installs missing Git, Python 3,
   Claude Code (native Homebrew cask), and Blender. Node.js/npm are not needed
   for this Mac installation method. It also attempts Google's official
   Antigravity CLI install; if it fails, browser Gemini remains available.
   Existing tools are not upgraded.
4. The script checks command versions and runs smoke_test.py in Blender.
   Each run uses a fresh output/smoke-test-macos.* directory and requires a
   successful Blender exit plus nonempty smoke.blend and smoke.png files.
   Inspect smoke.png yourself. These checks do not prove model reload or
   character-modeling quality. Blender's path is saved in blender-path.txt.
5. Run claude in the project folder and sign in, then start with:
       claude --model sonnet
   Sign in to Antigravity with `agy` interactively before headless generation.
   Use python3 build_prompts.py to generate image prompts on Mac.

For a custom Blender location, provide the full executable path:
    BLENDER_PATH="/custom/location/Blender.app/Contents/MacOS/Blender" bash setup-macos.sh
The example path is a placeholder. An invalid override stops setup.
Do not copy blender-path.txt from another computer; rerun setup to replace it.
Use macOS paths on Mac, not Windows drive letters or backslashes.

Homebrew chooses builds for Apple Silicon or Intel; supported macOS versions
and Blender versions vary by hardware. Older Macs may need a compatible
Blender version installed manually, then BLENDER_PATH set as above.
If installation or rendering fails, the script stops with an error. It does
not bypass macOS security prompts or sign in for you. Internet and sufficient
disk space are required. No clean-Mac installation has been tested here.
For automated Gemini use, complete the Chrome setup above and use the run
command. Merely running setup-macos.sh does not connect your browser.
Installer validation (no downloads or real installations):
    bash -n setup-macos.sh
    bash tests/setup-macos.test.sh
The tests use fake tools to check consent, installation routing, and failures;
they do not verify Homebrew downloads, actual Blender renders, or macOS security.
Package references:
https://formulae.brew.sh/cask/claude-code
https://formulae.brew.sh/cask/blender

Automatic Claude model routing
Files: CLAUDE.md, .claude\agents\character-planner.md (Opus),
.claude\agents\blender-builder.md (Sonnet), and
.claude\agents\reference-reviewer.md (Sonnet). Not yet live-tested.

For the manual alternative, open Claude Code in this folder (restart it if
already open) and run:
    claude --model sonnet
Then ask, for example:
    Follow CLAUDE.md. Check Blender readiness, then model character <name>
    from characters\<name>.txt using the approved images in output\<name>.
    Start with a bust and one open/closed mouth control. Request approval
    for unclear design choices. Save the Blender project and preview renders
    in output\<name>. Do not overwrite my approved references.

Replace <name> with the character file's name (without .txt). On Mac use
forward slashes. The example character is sample text, not an approved design.

Opus makes the initial plan and diagnoses a problem after two failed fixes;
Sonnet does everything else. Missing tools, permissions, and account limits
are reported to you rather than retried on a more expensive model.
This is instruction-based delegation, not a guaranteed rule engine. Both
models must be available on your account, subagents use your usage limits,
and there is no guaranteed cost saving. Use the automated mode above for
Gemini and image handoff. Alternative built-in option: claude --model opusplan
(Opus in plan mode, Sonnet for execution).
Docs: https://code.claude.com/docs/en/sub-agents
