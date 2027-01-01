"""Baut die ZIP-Datei fuer Mitspieler mit Windows: python weitergeben/bauen.py Ziel.zip

Es kommt nur hinein, was im Repository steht (git), also nie Spielstaende, Einstellungen oder Schluessel. uv.exe (aus dem
offiziellen Paket auf PyPI) laedt beim ersten Start Python, der Mitspieler muss nichts installieren."""
import io
import os
import subprocess
import sys
import tempfile
import zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HIER)
UV = "uv==0.14.0"
WEG = ("tests/", "weitergeben/", ".github/", ".gitignore", "trainieren.py", "README.md", "requirements.txt")


def bauen(ziel):
    stand = zipfile.ZipFile(io.BytesIO(subprocess.check_output(["git", "-C", REPO, "archive", "--format=zip", "HEAD"])))
    with tempfile.TemporaryDirectory() as ordner, zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
        for name in stand.namelist():
            if not name.endswith("/") and not name.startswith(WEG):
                z.writestr("Thingymution/" + name, stand.read(name))
        for name in ("start-windows.bat", "LIES-MICH.txt", "requirements-fest.txt"):
            with open(os.path.join(HIER, name), encoding="utf-8") as f:
                z.writestr("Thingymution/" + name, f.read().replace("\n", "\r\n").encode())
        subprocess.check_call([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "--only-binary", ":all:",
                               "--platform", "win_amd64", "-d", ordner, UV])
        with zipfile.ZipFile(os.path.join(ordner, os.listdir(ordner)[0])) as rad:
            for name in rad.namelist():
                if name.endswith("/scripts/uv.exe"):
                    z.writestr("Thingymution/uv.exe", rad.read(name))
                elif "/licenses/LICENSE" in name:
                    z.writestr("Thingymution/uv-lizenz/" + os.path.basename(name), rad.read(name))


if __name__ == "__main__":
    bauen(sys.argv[1])
