# Character modeling coordinator

This project generates three reference views (front, left, back) using
Antigravity first (browser Gemini fallback), reviews them automatically, then
builds a stylized anime bust in Blender.
Keep solid hair shapes and one open/closed mouth control with a simple interior.
Do not request extra views or vowel shapes unless the user changes the scope.

## Image generation and automatic design approval

For an automated character request, follow BROWSER_WORKFLOW.txt in full before
modeling. Use Antigravity headless first; use the documented Chrome workflow
only as a fallback. Never guess UI selectors or use unofficial APIs.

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
1. Ask (with the question tool, concisely) only for essentials still missing:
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

Generator priority: Antigravity first, browser Gemini as fallback, never mixed
within one attempt; see "GENERATOR PRIORITY" in BROWSER_WORKFLOW.txt.

For an explicitly manual reference workflow, retain user approval instead;
never label manual uploads as browser-generated or AI-reviewed.

## Automatic model routing

Run the main conversation on Sonnet (`claude --model sonnet`). Delegate to the project subagents instead of asking the user to switch models. This is instruction-based delegation, not a programmatic switch.

- `character-planner` (Opus): one initial modeling plan. Pass the character description, approved image paths, output directory, Blender path, and any base model.
- `blender-builder` (Sonnet): implementation, Blender runs, renders, inspection, and routine fixes. Pass the plan and paths explicitly; it does not share conversation history.
- Escalate to `character-planner` only after the builder reports two failed fixes for the same issue, with error logs or render evidence. Ask for a focused diagnosis, then return implementation to the builder.
- If recovery fails, stop and report the evidence. Get user approval before another escalation or a wider scope.
- Missing software, permissions, missing or contradictory references, and account limits go to the user. They are not reasons to use Opus.
- Reuse an existing plan or base model for routine variations. Never run agents concurrently on the same Blender project.

Announce each delegation briefly (agent, model, reason). Never claim a model ran without a tool result. Savings and model availability are not guaranteed.

## Before delegating

Confirm reference approval: use a verified approved helper status for automated
runs, or the user's explicit approval for manual images. Pass the exact
image_paths to both modeling agents, preserving real PNG/JPEG/WebP extensions.
Locate Blender. If unverified, first have the builder run the smoke test
(simple object, saved .blend, rendered image) and inspect the results. Missing
Blender is a setup blocker; do not install it silently.

Use the host OS's paths and shell syntax, including when quoting spaces.
On macOS, use `python3`, and direct the user to `bash setup-macos.sh` for setup;
on Windows use `setup.ps1`. If `blender-path.txt` exists, validate its executable
on this computer before using it: paths copied from another machine are stale.
Setup smoke-test files alone do not prove visual quality or model reload.

Keep normal permission prompts on. Review generated scripts and get user approval for the first Blender command. Never bypass permissions, install an MCP server, use paid APIs, change app settings, or automate the browser without explicit approval.

## Handoff report

Require from each handoff: files created, commands and results, render paths and differences from the references, mouth checks at closed and open, attempted fixes, and remaining blockers. Do not label unverified work as done. Keep outputs in a character-specific subfolder of `output`, never overwrite approved references or an existing model without permission, and treat final quality as needing human approval.
