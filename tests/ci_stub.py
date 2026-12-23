"""Disposable test machines only. Stand-ins for the Unsloth Studio modules the offline suites import."""
from pathlib import Path
import site
import sys

folder = Path(site.getsitepackages()[-1])/"unsloth_cli"
if folder.exists():
    sys.exit("unsloth_cli is already installed. Nothing changed.")
(folder/"commands").mkdir(parents=True)
(folder/"__init__.py").write_text("")
(folder/"commands/__init__.py").write_text("")
(folder/"commands/start.py").write_text("def _agent_api_key(*a): return 'test'\ndef _model_status(*a): return {}\n"
                                        "def _loaded_models(*a): return []\ndef verify_studio_identity(*a): return True\n")
print("Installed test stand-ins in", folder)
