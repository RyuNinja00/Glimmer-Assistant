"""Record local GPU samples and checker snapshots until interrupted."""
import argparse
import csv
import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


def record(app, destination):
    app = app.resolve(strict=True)
    checker = app / "results" / "checks.json"
    if (app.parent / "check.cjs").is_file():
        checker = app.parent / "checks.json"
    destination.mkdir(parents=True, exist_ok=False)
    previous = checker.stat().st_mtime_ns if checker.exists() else None
    with (destination / "samples.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["utc", "vram_mib", "gpu_percent", "temperature_c", "power_w"])
        while True:
            now = datetime.now(timezone.utc)
            if checker.exists():
                modified = checker.stat().st_mtime_ns
                if modified != previous:
                    try:
                        result = json.loads(checker.read_text(encoding="utf-8-sig"))
                        digest = hashlib.sha256((app / "index.html").read_bytes()).hexdigest()
                    except (OSError, ValueError):
                        time.sleep(0.2)
                        continue
                    snapshot = dict(observed_at=now.isoformat(), observed_sha256=digest, result=result)
                    (destination / f"check-{modified}.json").write_text(
                        json.dumps(snapshot, indent=2), encoding="utf-8"
                    )
                    previous = modified
            sample = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu,temperature.gpu,power.draw",
                 "--format=csv,noheader,nounits", "-i", "0"],
                capture_output=True, text=True, timeout=10, check=True
            )
            writer.writerow([now.isoformat(), *sample.stdout.strip().split(", ")])
            output.flush()
            time.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path, help="Directory containing the benchmark index.html")
    parser.add_argument("destination", type=Path, help="New directory outside the benchmark")
    args = parser.parse_args()
    try:
        record(args.app, args.destination)
    except KeyboardInterrupt:
        pass
