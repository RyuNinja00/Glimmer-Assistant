"""Build the standalone Windows launcher from exactly the verified public export."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import update

OUT = ROOT/"work/launchcheck"/("build-"+update.BUILD)
CSC = Path(os.environ["SystemRoot"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"


def build(smoke=False):
    launcher = (HERE/"Glimmer.cs").read_text("utf8")
    if (f'AssemblyInformationalVersion("{update.BUILD}")' not in launcher
            or f'Backup = "{update.BACKUP}"' not in launcher or update.BASE_EXE.upper() not in launcher):
        raise RuntimeError("Windows version, rollback filename or stable identity mismatch")
    subprocess.run([sys.executable, "-I", "-B", ROOT/"tests/verify_release.py"], check=True)
    names = ["SHA256SUMS"] + [line.split("  ", 1)[1] for line in
                               (ROOT/"SHA256SUMS").read_text("utf8").splitlines()]
    OUT.mkdir(parents=True, exist_ok=True)
    app = OUT/("Smoke.exe" if smoke else "Glimmer.exe")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp)/"Workshop.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for name in names:
                z.writestr(zipfile.ZipInfo(name), (ROOT/name).read_bytes(), zipfile.ZIP_DEFLATED)
        command = [CSC, "/nologo", "/optimize+", "/platform:x64", "/out:"+str(app),
                   "/reference:System.IO.Compression.dll", "/reference:System.IO.Compression.FileSystem.dll",
                   "/reference:System.Management.dll", "/resource:"+str(archive)+",Workshop.zip"]
        if smoke:
            command.extend(["/target:exe", "/main:Smoke", ROOT/"tests/WindowsSmoke.cs"])
        else:
            command.append("/target:winexe")
        subprocess.run([*command, HERE/"Glimmer.cs"], check=True)
        print(app.name, hashlib.sha256(app.read_bytes()).hexdigest(), flush=True)
        if smoke:
            subprocess.run([app, tmp, OUT/"preview.png"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Exercise extraction and dependency installs in a temporary folder")
    build(parser.parse_args().smoke)
