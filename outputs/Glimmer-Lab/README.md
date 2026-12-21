> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Glimmer Lab

A local, opt-in OpenCode runner for trusted text projects and two parametric CAD families. Open PowerShell in the Glimmer-Lab folder. The installed workspace version is ready on this PC. Use this launcher for indexing, notes and loop protection. The earlier interactive launchers remain unchanged.

## Try the CAD examples

Open CAD-preview.html from the outputs folder in a WebGL browser. It embeds all three STL meshes. Drag to rotate, use the wheel to zoom and slide the lid down to 0 mm to close the assembly. The STEP and STL files are also directly usable without the viewer.

With Unsloth Studio open and Glimmer loaded, run either command below. Allow a model reload if starting from 48K. Avoid other active Unsloth Studio jobs during the run.

```powershell
.\Lab.cmd TraySpec design tray "Use the housing envelope, wall dimensions, ventilation and saved fit decision."
.\Lab.cmd PlateSpec design plate "Use drawing.md and coordinates.md with the saved hole diameter."
```

Each run prints its own new folder under work/glimmer-state. Find the proposed parameters in copy/model.json and the exports and checks.json in geometry. Review dimensions before printing. The runner requests 64K Auto, Medium effort and 8,128 maximum output tokens with one slot. It restores the previous Unsloth Studio runtime settings in a finally block. A power loss or forced exit can interrupt recovery. If another model is selected it leaves that session alone. The tested starting profile is Glimmer 1.5 IQ3_XXS, 49,152 context, 53 GPU layers, Q8_0 KV and vision off.

For fully deterministic generation with no model call, edit a copy of either JSON example. Choose a fresh output folder for each build.

```powershell
.\cad.cmd tray tray.json .\my-tray
.\cad.cmd plate plate.json .\my-plate
.\cad.cmd inspect ..\DryBox-Tray\lid.stl
.\cad.cmd inspect ..\DryBox-Tray\assembled.step
```

The tray height includes the cover. Slot length includes the round ends. The body and lid STLs sit on the print plane, with the lid exterior down. The assembly STEP places the lid in its seated position. The skirt locates the lid without a latch. The 0.35 mm per-side gap is an example. Check actual material tolerances, granule size and the available enclosure space. The plate uses [x, y, diameter] from its center. These examples have no physical fit or print validation. STEP is solid exchange geometry without an editable Fusion feature history. The commands do not drive Fusion, slice, or send jobs to a printer.

## Index, remember and work on a copy

```powershell
.\Lab.cmd TraySpec index
.\Lab.cmd TraySpec search "ventilation slots"
.\Lab.cmd TraySpec remember fit "Use clearance 0.35 mm per side on the locating skirt for the prototype." --bind fabrication/walls.md
.\Lab.cmd TraySpec notes
.\Lab.cmd TraySpec brief "housing margins and fit"
.\Lab.cmd TraySpec run "Summarize the enclosure constraints in a markdown table." --edit summary.md
.\Lab.cmd TraySpec history
```

Replace TraySpec with a quoted project folder. Use forward slashes for relative paths. To remove a decision use `Lab.cmd TraySpec forget fit`. Notes are explicit and project-specific. A bound note is withheld when its source changes. History lists run locations and outcome metadata. The model does not automatically promote previous answers into memory. A brief includes up to 1,600 characters of notes and 3,200 of ranked excerpts. The agent can read more of the staged files. It has permission to edit a single designated relative file. Review that copy manually. No automatic merge takes place.

The catalog refreshes by content hash. It uses SQLite full-text ranking over 18-line chunks. It ignores hidden files, common dependency folders, reparse links, binaries, likely secrets and files above 512 KiB. Limits are 2,500 text files and 48 MiB per project. This is lexical search. It does not index binary CAD geometry or guarantee secret removal. Use trusted, non-sensitive project subsets. AGENTS.md and opencode configurations from the source are excluded, so pass necessary constraints explicitly. The permissions restrict OpenCode actions but do not constitute an OS sandbox. The local database and staged copies contain source text. They remain under work/glimmer-state until removed. Moving a project gives it a different catalog. Do not use a run folder itself as the source.

## Loop guard

The noninteractive launcher monitors JSON events and terminates its own worker tree when it sees six consecutive tool errors, four verifier calls without an edit, five matching tool calls and results in twelve, a twelve-call cycle with at most three signatures, two consecutive output limits, more than 90 tool calls, or 15 minutes. Successful edits reset the short repetition counters. The standard staged runner denies shell commands, so the verifier rule is mainly relevant to archived benchmark runs. Check summary.json and trace.jsonl after a stop. A stop preserves the copy. A completed edit is not a correctness guarantee.

## Local installation

The scripts use the existing Unsloth Studio Python, loopback Unsloth Studio on port 8888, and the installed OpenCode under the configured tools folder. Session control uses the installed Unsloth CLI internals and may need updating after Unsloth Studio changes. The CAD interpreter is isolated at work/cad-env. The archive excludes interpreters, model weights, catalog and credentials. If extracting elsewhere, preserve the outputs/Glimmer-Lab structure. With Python 3.12, the CAD environment can be recreated from Glimmer-Lab with these commands.

```powershell
python -m venv ..\..\work\cad-env
& ..\..\work\cad-env\Scripts\python.exe -m pip install --only-binary=:all: -r .\cad-requirements.txt
```

Recreate the example notes at a new location using the fit command above and `Lab.cmd PlateSpec remember drill "All through holes are diameter 4.4 mm." --bind drawing.md`. The notes were already created for the original installed examples.
