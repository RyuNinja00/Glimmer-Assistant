> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Local validation

Glimmer generated a 12-field tray spec from the multi-file brief and a file-bound clearance note. All 12 values matched the intended dimensions, including the 2 mm shelf margins and 0.35 mm fit. The staged OpenCode session used 8 tools in 41.2 seconds. The tray was then built with CadQuery. The integrated plate run used 6 tools in 32.1 seconds, read the saved hole diameter in a new process, recovered the four center coordinates and produced the same STL hash as the independently parameterized plate. Timings exclude model swaps and CAD export. Both model sessions restored the original 49,152 Auto settings. These are functional tests, not speed comparisons.

| Export | Dimensions in mm | Triangles | Result |
|---|---|---:|---|
| Body | 100 × 62 × 23 | 1,308 | One closed, oriented mesh |
| Lid, print orientation | 100 × 62 × 5.2 | 12,912 | One closed, oriented mesh |
| Plate | 80 × 44 × 4 | 3,196 | One closed, oriented mesh |
| Tray, assembled | 100 × 62 × 25 | STEP | Two valid solids, zero modeled overlap |

Generated solids and reimported STEP files passed shape validity and volume checks. Binary STL exports were reloaded with trimesh. The measured outer bounding boxes matched within 0.03 mm, with mesh-to-solid volume differences below 0.2%. Slot center points were checked for openings. A local offline Chromium test rendered the embedded meshes, switched between parts and moved the lid slider. The parts are illustrative prototypes, with no physical printing or fit test.

## Guard and catalog

On replay of 44 archived traces, the guard flagged 10 of 16 Qwen trials and none of 28 Glimmer trials. All six manually stopped Qwen loops were flagged. Three others exhausted the output allowance. One more eventually passed after exceeding the repair limit. These traces informed the thresholds, so the replay does not establish a future false-positive rate. A deliberately failing live subprocess stopped at the sixth tool error. Initial restricted-shell cleanup failed. The runner now falls back to ending the worker and warns if descendant cleanup cannot be confirmed. The normal local process-tree test passed.

The index tests covered multi-file retrieval, updating and renaming a source, stale memory exclusion, project separation, and selected secret and vendor exclusions. Project history and note retrieval were verified in separate processes. No existing projects, drivers, BIOS settings or overclocks were modified.
