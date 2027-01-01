"""Build the portable Windows release. Only the files below are distributed."""
from pathlib import Path
import hashlib
import subprocess
import sys
import zipfile

from PyInstaller.archive.readers import CArchiveReader

root = Path(__file__).resolve().parent
dist = root / "dist"
exe = dist / "Monika.exe"
archive = dist / "monika-DDLC-ai-main_V10.zip"


def build():
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
        "--noupx", "--name", "Monika", "--add-data", "certs/gigachat.pem;certs",
        "--hidden-import", "pystray._win32", "--hidden-import", "edge_tts",
        "--hidden-import", "edge_tts.communicate", "--hidden-import", "pyvts",
        "--hidden-import", "asyncio", "--hidden-import", "aiohttp", "--hidden-import", "aiofiles",
        "--collect-submodules", "pystray", "--collect-submodules", "edge_tts",
        "--collect-all", "cv2", "monika.py"
    ], check=True, cwd=root)


def package():
    reader = CArchiveReader(str(exe))
    if reader.extract(r"certs\gigachat.pem") != (root / "certs/gigachat.pem").read_bytes():
        raise ValueError("GigaChat CA mismatch")
    if any("monika_files" in entry or entry.endswith((".env", "settings.json", "memory.json"))
           for entry in reader.toc):
        raise ValueError("Unexpected personal data in executable")
    for flag in (b"--test-openrouter", b"--test-gigachat"):
        if flag not in reader.extract("monika"):
            raise ValueError("Missing connection test")
    files = [exe, root / "README.md", root / "RELEASE.md", root / "LICENSE"]
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for path in files:
            z.write(path, path.name, compress_type=zipfile.ZIP_STORED if path == exe else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() or z.namelist() != [p.name for p in files]:
            raise ValueError("Invalid archive")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii")
    print(archive.name, digest)


if __name__ == "__main__":
    if sys.argv[1:] != ["--package-only"]:
        build()
    package()
