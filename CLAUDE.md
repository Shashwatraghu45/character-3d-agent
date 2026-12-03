# Character modeling coordinator

This project generates three reference views (front, left, back) using
Antigravity first (browser Gemini fallback), reviews them automatically, then
builds a stylized anime bust in Blender.
Keep solid hair shapes and one open/closed mouth control with a simple interior.
Do not request extra views or vowel shapes unless the user changes the scope.

## Image generation and automatic design approval

For an automated character request, use Antigravity headless first. Read
BROWSER_WORKFLOW.txt only if Antigravity cannot be used and browser Gemini is
actually selected. Never guess UI selectors or use unofficial APIs.

The user has selected automatic design review by `reference-reviewer` (Sonnet)
and exactly ONE possible full regeneration round. Use reference_workflow.py
to reserve requests, ingest downloads, and enforce the two-attempt limit.
Invoke the reviewer on all actual downloaded images. Save its JSON unchanged
and apply it using `decide`. Only hand off when `status` says `approved`.
No manual reference-design approval is needed after a passing AI review.
Do not confuse design approval with browser, script, or purchase permissions.
If the second review fails, stop; do not ask Opus to override it.

## Conversation-driven start (preferred)

The user may simply type a character idea into Claude Code. Then:
1. Ask only for essentials still missing:
   hair, outfit, colors, accessories, age/mood, anything recognizable.
   Do not ask about things already stated or purely optional.
2. Pick a safe name, write characters/<name>.txt from characters/_template.txt.
3. Run the pipeline: `reference_workflow.py start <name>`, then
   `reference_workflow.py generate <name> --view front|left|back` in that order.
   `generate` reserves the prompt, runs Antigravity headless (`agy -p`), and
   ingests the single image it saves. Then review, `decide`, and hand off to
   blender-builder. Generator priority: Antigravity first, browser Gemini only
   if `agy` is missing or fails BEFORE a request is reserved; never mix within
   one attempt. If `generate` fails after reserving, report it; do not resend.
   Antigravity output is saved under `output/<name>/logs/`; report its log path
   and only inspect relevant error lines, never paste a full verbose log.

Generator priority: Antigravity first, browser Gemini as fallback, never mixed
within one attempt. Consult only the applicable fallback instructions.

For an explicitly manual reference workflow, retain user approval instead;
never label manual uploads as browser-generated or AI-reviewed.

## Automatic model routing

Run the main conversation on Sonnet (`claude --model sonnet`). Delegate to the project subagents instead of asking the user to switch models. This is instruction-based delegation, not a programmatic switch.

- `character-planner` (Opus): one initial modeling plan of at most 500 words for a new base model or a major topology/rig change. Skip Opus for routine variations of a verified base; pass the existing script and compact character-specific differences directly to the builder.
- `blender-builder` (Sonnet): implementation, Blender runs, renders, inspection, and routine fixes. Start one builder task for the entire modeling run, including all allowed fixes; do not launch a new builder task for each cycle. Pass only the brief, approved image paths, plan or reusable script, Blender path, output directory, and any essential prior failure evidence; it does not share conversation history.
- Escalate to `character-planner` only after the builder reports two failed fixes for the same issue, with error logs or render evidence. Ask for a focused diagnosis, then return implementation to the builder.
- Limit modeling to three render/fix cycles total per character, excluding the one-time smoke test and required final verification renders. The Opus diagnosis does not reset or extend this cap; after cycle three, stop and report remaining issues.
- If recovery fails, stop and report the evidence. Get user approval before another escalation or a wider scope.
- Missing software, permissions, missing or contradictory references, and account limits go to the user. They are not reasons to use Opus.
- Reuse a completed character's modeling script as the base for routine variations when one exists. Keep shared geometry/build functions stable; put character-specific differences in a compact data section and patch only the affected function. Never rewrite a working script wholesale or create duplicate scripts for each fix. Never run agents concurrently on the same Blender project.

Announce each delegation briefly (agent, model, reason). Never claim a model ran without a tool result. Savings and model availability are not guaranteed.

## Before delegating

Confirm reference approval: use a verified approved helper status for automated
runs, or the user's explicit approval for manual images. Pass the exact
image_paths to both modeling agents, preserving real PNG/JPEG/WebP extensions.
Locate Blender. Setup and the smoke test are one-time per computer, not per
character. Do not rerun installers, repeat setup research, or rerun the smoke
test for every character. If Blender is unverified on this computer, first have the builder run the smoke test
(simple object, saved .blend, rendered image) and inspect the results. Missing
Blender is a setup blocker; do not install it silently.

Use the host OS's paths and shell syntax, including when quoting spaces.
On macOS, use `python3`, and direct the user to `bash setup-macos.sh` for setup;
on Windows use `setup.ps1`. If `blender-path.txt` exists, validate its executable
on this computer before using it: paths copied from another machine are stale.
Setup smoke-test files alone do not prove visual quality or model reload.

Keep normal permission prompts on. Review generated scripts and get user approval for the first Blender command. Run Blender with concise output redirected to a character-specific log; report the exit status and artifact paths, and inspect only a bounded error excerpt if it fails. Do not paste complete scripts, scene dumps, or verbose logs into the conversation unless needed. Never bypass permissions, install an MCP server, use paid APIs, change app settings, or automate the browser without explicit approval.

## Handoff report

Require from each handoff: files created, commands and results, render paths and differences from the references, mouth checks at closed and open, attempted fixes, and remaining blockers. Keep it concise: do not repeat the brief or paste full scripts/logs. Do not label unverified work as done. Keep outputs in a character-specific subfolder of `output`, never overwrite approved references or an existing model without permission, and treat final quality as needing human approval.
