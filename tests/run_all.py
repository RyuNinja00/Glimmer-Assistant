"""Run every offline suite and report each result. Uses the current interpreter."""
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SUITES = ["tests/verify_release.py", "tests/portable_checks.py", "tests/workshop_followup.py", "tests/owner_features.py", "tests/profile_tasks.py --self-test", "tests/project_reliability.py", "tests/field_tasks.py --self-test", "tests/harness_rc3.py", "tests/harness_rc4.py", "tests/harness_rc5.py",
          "tests/learning_trial.py", "tests/transfer_cases.py", "tests/verification_recovery.py --self-test",
          "tests/verification_recovery.py --self-test --missing-tool --reverse --seed 107",
          "tests/harness_proof.py", "tests/harness_hard.py --self-test", "tests/source_update.py",
          "tests/harness_v2.py", "tests/harness_context.py", "tests/harness_rag.py", "tests/harness_vision.py",
          "tests/harness_visual_checks.py", "tests/harness_cad_math.py", "tests/harness_turn_savings.py", "tests/harness_browser_stack.py",
          "tests/harness_windows_audit.py", "tests/harness_regression.py --browser", "tests/windows_setup.py",
          "tests/installer_vision.py", "tests/recovery_conflicts.py",
          "tests/registration.py", "tests/windows_restore.py", "tests/check.py --browser", "tests/browser_images.py", "tests/harness_windows_visual.py",
          "work/learning/check.py full", "work/continuity/probe.py full", "work/restore/roundtrip.py",
          "work/deferral/scale.py --browser"]
if sys.platform == "win32":
    SUITES.append("tests/harness_stop.py")

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    wanted = sys.argv[1:]
    unmatched = [x for x in wanted if not any(x in suite for suite in SUITES)]
    if unmatched:
        raise SystemExit("Unknown suite selection: "+", ".join(unmatched))
    selected = [suite for suite in SUITES if not wanted or any(x in suite for x in wanted)]
    failed = []
    for suite in selected:
        name, *args = suite.split()
        start = time.monotonic()
        try:
            done = subprocess.run([sys.executable, "-I", "-B", str(ROOT/name), *args], cwd=ROOT, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, timeout=900)
            code, text = done.returncode, done.stdout.decode("utf8", "replace")
        except subprocess.TimeoutExpired as exc:
            code, text = "timeout", (exc.stdout or b"").decode("utf8", "replace")
        print(("PASS" if code == 0 else "FAIL"), suite, f"{time.monotonic()-start:.0f} s", flush=True)
        if code == 0:
            for line in text.splitlines():
                if line.startswith(("SKIP ", "OK (skipped=")):
                    print("  "+line, flush=True)
        if code != 0:
            failed.append(suite)
            print(text[-3500:], flush=True)
    if failed:
        raise SystemExit("Failed: "+", ".join(failed))
    print(f"PASS {len(selected)} of {len(SUITES)} suites selected and run")
