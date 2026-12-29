# Glimmer Workshop development handoff

December 28, 2026 · Read [AGENTS.md](AGENTS.md) first. [Earlier development notes](docs/HANDOFF-HISTORY.md) and [the capability record](docs/CAPABILITIES.md) cover previous releases.

## Current state

The owner approved all six follow-up decisions. Branch `dev/project-reliability` now builds on the [reliability release](docs/PROJECT-RELIABILITY.md) at `8f9d879`. The [owner upgrade guide](docs/OWNER-UPGRADE.md) describes the new features and recovery. Runtime `7af78a1` and the [test record](evidence/owner-upgrade.json) cover the current source changes. Public RC5.2 predates both updates. This is a local source build without a new signed installer.

- The compact profile exposes 22 tools and retains direct calls to all 27 handlers. The same eight tasks passed on both profiles. Revised compact instructions took 21 calls and 144.4 seconds versus 24 calls and 153.2 seconds on the previous build. This small result does not establish general superiority.
- Public documentation examples from Django, Firebase, SQLAlchemy and MDN were retrieved and reopened with the actual Workshop tools.
- Personal memory is an explicit scope of `project_memory`. Keep it separate from similarly named project notes. GitHub.cmd is an interactive desktop workflow with a new confirmation for every push and a separate decision for each draft pull request. No remote changes were made during these checks.
- The historical benchmark lives privately outside Git. It contains 45 independently tested bug scenarios from 18 revisions with 15 cases reserved by revision. Do not publish its cases or include them in the source archive. Reference-patch validation is separate from model performance.
- All 38 Windows suites passed on the final runtime, including the unchanged learning-speed test and the original classic tool-size ceiling. GitHub writes were simulated. The Windows checkout, full Studio registration and model trials were exercised separately.

## Code map

[Workshop tools](outputs/Glimmer-Studio/workshop.py) handle compact discovery, reports and edit entry points. See [memory](outputs/Glimmer-Studio/project_memory.py), [web](outputs/Glimmer-Studio/research_tools.py), [GitHub review](outputs/Glimmer-Studio/github_owner.py), [apply and undo](outputs/Glimmer-Studio/project_apply.py), [running tests](outputs/Glimmer-Studio/project_run.py), [search](outputs/Glimmer-Studio/project_rag.py) and [learning](outputs/Glimmer-Studio/learning.py). The [new offline checks](tests/owner_features.py), [model comparison](tests/profile_tasks.py) and [complete suite](tests/run_all.py) are independent of private projects.

## Next in order

Keep the owner profile and settings intact during updates. Use the [source updater](docs/SETUP.md#update-a-source-installation) to back up and restore changes. Check the favorite text, connector state and inventory after switching builds. No standing approval exists for an external push or PR. The longer roadmap includes multi-attempt jobs, richer code relationships and CAD feature work. Use the private development split before considering a held-out model evaluation.
