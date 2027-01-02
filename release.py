"""Build the portable Windows release. Only the files below are distributed."""
from pathlib import Path
import hashlib
import os
import re
import subprocess
import sys
import zipfile

from PyInstaller.archive.readers import CArchiveReader

root = Path(__file__).resolve().parent
dist = root / "dist"
exe = dist / "Monika.exe"


def archive_name(tag):
    if not tag:
        source = (root / "monika.py").read_text(encoding="utf-8")
        version = re.search(r'^APP_VERSION = "([0-9.]+)"', source, re.MULTILINE)
        if not version:
            raise ValueError("Missing APP_VERSION")
        tag = "v" + version.group(1)
    if not re.fullmatch(r"v[0-9]+[.][0-9]+[.][0-9]+", tag):
        raise ValueError("Expected a version tag such as v10.1.0")
    return f"monika-DDLC-ai-main_V{tag[1:]}.zip"


archive = dist / archive_name(os.getenv("MONIKA_RELEASE_TAG"))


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


def sprite_paths():
    # Only package the reviewed artwork, never arbitrary files in a player's folder.
    paths = (root / "sprites/manifest.txt").read_text(encoding="utf-8").splitlines()
    if len(set(paths)) != len(paths):
        raise ValueError("Duplicate sprites")
    for name in paths:
        path = root / name
        if (not name.startswith("sprites/") or path.suffix not in (".png", ".webp")
                or not path.resolve().is_relative_to((root / "sprites").resolve())
                or not path.is_file() or path.relative_to(root).as_posix() != name):
            raise ValueError(f"Invalid sprite: {name}")
    for char in ("monika", "yuri", "sayori", "natsuki"):
        for folder in ("sprites" if char == "monika" else f"sprites/{char}",
                       f"sprites/chibi/{char}", f"sprites/chibi/{char}/ny"):
            if not any(re.fullmatch(rf"{folder}/neutral(?:_[a-z0-9_]+)?[.](?:png|webp)", n) for n in paths):
                raise ValueError(f"Missing neutral pose in {folder}")
    return paths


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
    sprites = sprite_paths()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for path in files:
            z.write(path, path.name, compress_type=zipfile.ZIP_STORED if path == exe else zipfile.ZIP_DEFLATED)
        for name in sprites:
            z.write(root / name, name, compress_type=zipfile.ZIP_STORED)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() or z.namelist() != [p.name for p in files] + sprites:
            raise ValueError("Invalid archive")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii", newline="\n")
    print(archive.name, digest)


if __name__ == "__main__":
    if sys.argv[1:] != ["--package-only"]:
        build()
    package()
