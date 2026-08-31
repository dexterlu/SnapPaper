#!/usr/bin/env python3
"""
Local, per-platform alternative to .github/workflows/release.yml - builds
this machine's platform artifact and attaches it directly to a GitHub
Release via `gh`, without using GitHub Actions at all (so it costs no CI
minutes). PyInstaller cannot cross-compile, so this only produces the
artifact for whatever OS it runs on - run it once per platform (on a Mac,
on Windows, on Linux) against the same tag to assemble a full release.

Prerequisites: the tag itself must already exist and be pushed (this
script does not create or push git tags):
    git tag vX.Y.Z && git push origin vX.Y.Z

Usage:
    python3 scripts/release_local.py            # tag defaults to v<core.version.__version__>
    python3 scripts/release_local.py v1.3.1      # explicit tag
    python3 scripts/release_local.py --skip-build v1.3.1   # reuse an existing dist/ build
"""
import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from core.version import __version__


def run(cmd, cwd=None):
    print(f"$ {' '.join(cmd)}")
    subprocess.run(cmd, check=True, cwd=cwd or REPO_ROOT)


def build():
    run([sys.executable, "build.py"])


def package(tag: str) -> Path:
    """Mirrors the exact archive_cmd for this platform in release.yml."""
    dist = REPO_ROOT / "dist"
    if sys.platform == "darwin":
        archive = REPO_ROOT / f"SnapPaper-{tag}-macos.zip"
        # Plain zip dereferences symlinks inside the .app bundle and
        # corrupts it - ditto (Apple's own tool) preserves them.
        run(["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", "SnapPaper.app", str(archive)], cwd=dist)
    elif sys.platform.startswith("linux"):
        archive = REPO_ROOT / f"SnapPaper-{tag}-linux.tar.gz"
        run(["tar", "-c", "--use-compress-program=gzip -1", "-f", str(archive), "SnapPaper"], cwd=dist)
    elif sys.platform == "win32":
        archive = REPO_ROOT / f"SnapPaper-{tag}-windows.zip"
        run(["powershell", "-Command",
             f"Compress-Archive -Path SnapPaper -DestinationPath {archive} -Force"], cwd=dist)
    else:
        raise RuntimeError(f"Unsupported platform: {sys.platform}")
    return archive


def ensure_release(tag: str):
    """Creates the draft release if it doesn't exist yet - safe to call
    repeatedly (e.g. once per platform) since it just reuses it otherwise."""
    result = subprocess.run(["gh", "release", "view", tag], cwd=REPO_ROOT, capture_output=True)
    if result.returncode == 0:
        print(f"Release {tag} already exists - reusing it")
        return
    run(["gh", "release", "create", tag, "--draft", "--title", tag, "--notes-file", "CHANGELOG.md"])


def upload(tag: str, archive: Path):
    run(["gh", "release", "upload", tag, str(archive), "--clobber"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tag", nargs="?", default=f"v{__version__}",
                         help="Git tag to release against (default: v<core.version.__version__>)")
    parser.add_argument("--skip-build", action="store_true", help="Reuse an existing dist/ build instead of rebuilding")
    args = parser.parse_args()

    if not args.skip_build:
        build()
    archive = package(args.tag)
    ensure_release(args.tag)
    upload(args.tag, archive)
    print(f"Uploaded {archive.name} to release {args.tag}")


if __name__ == "__main__":
    main()
