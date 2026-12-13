# Prompts

Every prompt, verbatim, in the order it was sent. The text below is copied from `transcripts/METRICS.json` (`audit.user_prompts`). Prompt 1 keeps the trailing backslashes that were stored on its wrapped lines.

Redact secrets before committing: API keys, tokens, passwords, cookies, and account identifiers. Replace the value with REDACTED and name the kind of value you removed. These two prompts contain none of those.

## 1. Build the castle

- Tool or surface: Codex Desktop
- Model: gpt-6.3-astra, medium effort
- When: 2026-12-13T01:17:43.908229Z (6,501 characters, 76 lines)
- Outcome: one session built `build_castle.py`, kept four passes, and an independent judge approved Pass 4. The per-pass fixes are in [WHAT-WENT-WRONG.md](WHAT-WENT-WRONG.md).

```text
Build a small Japanese castle with cherry trees in Blender, from Python only. No downloaded models, no image textures.\
\
The castle: a curved stone base, a five-roof keep with white plaster walls and gold fish on the top ridge, four corner towers, a gate with stairs.\
The grounds: a moat with water, an arched wooden bridge, paper lanterns along the path, stone lanterns, pines and 14 cherry trees.\
\
Animate it on the timeline in 4 stages:\
1\. Sketch: ink lines draw the moat, the walls and the five roofs.\
2\. Massing: plain white blocks rise out of the paper.\
3\. Detail: the blocks turn into stone, tiles and windows, the trees grow bare branches.\
4\. Built: a glowing wave turns the white clay into stone, plaster and water, and the cherries bloom right behind it. Then dusk falls, petals drift into the moat and the castle lights up.\
\
Give me one .py file and the one command that opens it in Blender so I can scrub the timeline and watch it build.\
\
\## Environment\
\- Blender 5.3.1 at /usr/local/bin/blender.\
\- Headless runner: \~/.agents/skills/blender-core/scripts/run_in_blender.py\
\- Skills: \~/.agents/skills/\
\- GPU: NVIDIA GeForce RTX 3080 Ti (use Cycles on the GPU for final renders).\
\
\## Hard rules\
\- Drive Blender only through Python run with the headless runner (\`run_in_blender.py\` or \`/usr/local/bin/blender -b --python\`).\
\- Every mesh, material, and animation must be generated procedurally in Python.\
\- Deliver one self-contained Python file (\`build_castle.py\`) in the working directory that builds the entire animated scene, saves \`castle.blend\` with timeline markers for Sketch, Massing, Detail, Built, and Dusk, and runs cleanly both headlessly and when opened in Blender GUI.\
\- Use a fixed random seed so rebuilds are deterministic.\
\- Never overwrite or delete prior pass artifacts in \`renders/pass-XX/\`.\
\
\## Skills to load and follow\
\- \~/.agents/skills/blender-core/SKILL.md\
\- \~/.agents/skills/blender-scene-setup/SKILL.md\
\- \~/.agents/skills/blender-hardsurface-modeling/SKILL.md\
\- \~/.agents/skills/blender-geometry-nodes/SKILL.md\
\- \~/.agents/skills/blender-environment-kits/SKILL.md\
\- \~/.agents/skills/blender-pbr-materials/SKILL.md\
\- \~/.agents/skills/blender-animation/SKILL.md\
\- \~/.agents/skills/blender-stylized-npr/SKILL.md\
\- \~/.agents/skills/blender-camera-framing/SKILL.md\
\- \~/.agents/skills/blender-lighting-lookdev/SKILL.md\
\- \~/.agents/skills/blender-time-of-day/SKILL.md\
\- \~/.agents/skills/blender-compositing/SKILL.md\
\- \~/.agents/skills/blender-rendering/SKILL.md\
\- \~/.agents/skills/blender-asset-qa/SKILL.md\
\- \~/.agents/skills/verification-before-completion/SKILL.md\
\
\## How to work (Builder / Judge Gauntlet Loop)\
1\. Preflight: run \`python3 \~/.agents/skills/blender-core/scripts/run_in_blender.py --which\`, \`--list\`, and \`--tool env_report\` to confirm Blender 5.3.1 and available tools.\
2\. Use working subagents to design, build, and refine \`build_castle.py\`.\
3\. Use separate evaluator/judge subagents to review each pass against every requirement. Judges inspect the rendered PNGs and QA JSON only; judges do not edit code.\
4\. Run the gauntlet loop, saving every pass into its own numbered directory (\`renders/pass-01/\`, \`renders/pass-02/\`, \`renders/pass-03/\`, ... — never delete or overwrite earlier passes):\
&#x20;  \- Working subagents build or revise \`build_castle.py\` and run \`python3 \~/.agents/skills/blender-core/scripts/run_in_blender.py --empty build_castle.py\` to generate \`castle.blend\`.\
&#x20;  \- Run the QA and render suite into \`renders/pass-XX/\`:\
&#x20;    \- \`python3 \~/.agents/skills/blender-core/scripts/run_in_blender.py --blend castle.blend --tool scene_audit\` (save JSON to \`renders/pass-XX/scene_audit.json\`)\
&#x20;    \- \`python3 \~/.agents/skills/blender-core/scripts/run_in_blender.py --blend castle.blend --tool qa_check -- --profile render\` (save JSON to \`renders/pass-XX/qa_check.json\`)\
&#x20;    \- \`python3 \~/.agents/skills/blender-core/scripts/run_in_blender.py --blend castle.blend --tool review_shots -- --mode solid --out \<abs path to renders/pass-XX/review\.png>\`\
&#x20;    \- \`python3 \~/.agents/skills/blender-core/scripts/run_in_blender.py --blend castle.blend --tool camera_frame -- --frames \<range>\`\
&#x20;    \- \`python3 \~/.agents/skills/blender-core/scripts/run_in_blender.py --blend castle.blend --tool render_batch -- --engine CYCLES --preset preview --frames \<stage frames> --out \<abs path to renders/pass-XX/>\`\
&#x20;  \- Judge agents inspect every PNG and QA JSON in \`renders/pass-XX/\` against the castle, grounds, 4 animation stages, dusk lighting, and framing requirements, and report what passes and what must change.\
&#x20;  \- Working subagents apply the judge feedback and start the next numbered pass.\
&#x20;  \- Repeat until all requirements are visibly met, \`qa_check\` reports zero errors, and a final judge review approves the build (at least 3 passes unless everything passes earlier).\
\
\## Deliverables\
\- \`build_castle.py\` (single self-contained Python file).\
\- \`castle.blend\` with the animated timeline and stage markers.\
\- All preserved pass folders (\`renders/pass-01/\`, \`renders/pass-02/\`, ...) with their PNGs and QA JSON intact.\
\- \`renders/final/\`:\
&#x20; \- Cycles PNG stills for each stage (Sketch, Massing, Detail, Built, and Dusk at 1920x1080 or higher).\
&#x20; \- \`final_timeline.mp4\`: full timeline animation encoded at 1920x1080, 24 fps, H.264 (\`yuv420p\`) for clean web/social playback.\
\- The single command that opens it in Blender so I can scrub the timeline and watch it build (e.g., \`blender --python build_castle.py\`).\
\
\## Final verification gate\
Before reporting completion, apply \`\~/.agents/skills/verification-before-completion/SKILL.md\`:\
\- Rebuild \`castle.blend\` from scratch via \`run_in_blender.py --empty build_castle.py\` and confirm exit code 0.\
\- Reopen \`castle.blend\` in a fresh headless process and verify the frame range, stage markers, object counts, and cherry tree count (14).\
\- Re-run \`qa_check\` and \`scene_audit\` on the saved file and read the full JSON output.\
\- Confirm every file in \`renders/final/\` (all stage PNGs and \`final_timeline.mp4\`) and all prior \`renders/pass-XX/\` folders exist and are non-empty, and visually inspect the final outputs.\
\- Report a requirement-by-requirement checklist with command output and file paths as evidence.
```

## 2. Work outside the sandbox

- Tool or surface: Codex Desktop
- Model: gpt-6.3-astra, medium effort
- When: 2026-12-13T01:19:31.997771Z (38 characters, 2 lines in the audit because the stored string ends in a newline)
- Outcome: recorded after the four builder subagents had already started (01:18:45Z through 01:18:56Z). The session continued through Pass 4.

```text
Work outside of the sandbox as needed
```
