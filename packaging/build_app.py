"""Build the double-clickable app.

    python packaging/build_app.py

Produces ``dist/Film Scan Darkroom.app`` on macOS and
``dist/Film Scan Darkroom/`` with an ``.exe`` inside on Windows, or a plain
executable inside on Linux.

PyInstaller is a build tool, so it is deliberately not in requirements.txt.
"""

from __future__ import annotations

import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from fsd import __version__  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SPEC = REPO / "packaging" / "fsd.spec"
DIST = REPO / "dist"
APP_NAME = "Film Scan Darkroom"


#: Native libraries THIRD-PARTY-NOTICES.md accounts for.
#:
#: Checked after every build. A dependency that quietly starts bundling
#: something new shows up here as a failure rather than as an undocumented
#: library in someone else's download.
NOTICED_LIBRARIES = {
    # Every platform.
    "libavif", "libcrypto", "libde265", "libheif", "libjasper", "libjpeg",
    "liblcms2", "liblzma", "libmpdec", "libopenjp2", "libraw_r", "libsharpyuv",
    "libssl", "libtiff", "libwebp", "libwebpdemux", "libwebpmux", "libx265",
    "libxau", "libxcb", "libz", "libpython", "libpython3", "python",
    # Linux only: the manylinux wheels and the system Python.
    "libstdc++", "libgcc_s", "libgomp", "libmvec", "libscipy_openblas64_",
    "libfreetype", "libharfbuzz", "libpng16", "libbrotlicommon", "libbrotlidec",
    "libbz2", "libexpat", "libffi", "libuuid", "libzstd",
    # Windows only: the MSVC and Universal C runtimes, MinGW's (pillow-heif),
    # and LibRaw under rawpy's Windows name.
    "vcruntime140", "vcruntime140_1", "msvcp140", "vcomp140", "ucrtbase",
    "libgcc_s_seh", "libwinpthread", "raw_r",
}

#: Names that carry a version the set above cannot list ahead of time:
#: python312.dll, and the api-ms-win-* forwarders of the Universal C runtime.
NOTICED_PATTERN = re.compile(r"python3\d*|api-ms-win-[a-z0-9-]+")


def _library_stem(name: str) -> str:
    """'libwebpmux.3.dylib' -> 'libwebpmux', 'libheif-e72ea93c.so.1' -> 'libheif',
    'libx265-217-2e0e7b68fcae2b35c80284fe8b149b78.dll' -> 'libx265'.

    The hash is the one auditwheel (8 hex) or delvewheel (32 hex) adds to every
    library a wheel vendors; Windows names may put a version number before it.
    """
    return re.sub(r"(-\d+)?(-[0-9a-f]{8}|-[0-9a-f]{32})?$", "", name.split(".")[0].lower())


def audit_notices(root: Path) -> list[str]:
    """Native libraries in the build that the notices do not mention."""
    seen = set()
    for path in root.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        # Linux libraries carry their version after the suffix: libz.so.1.
        if path.suffix not in (".dylib", ".dll") and ".so" not in path.suffixes:
            continue
        # Python extension modules, not standalone libraries: the stdlib's are
        # covered by the PSF licence and a package's own by that package.
        if ".cpython-" in path.name or ".abi3." in path.name:
            continue
        stem = _library_stem(path.name)
        if (
            stem
            and stem not in NOTICED_LIBRARIES
            and not NOTICED_PATTERN.fullmatch(stem)
            and not stem.startswith("_")
        ):
            seen.add(path.name)
    return sorted(seen)


def check_toolchain() -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        sys.exit(
            "PyInstaller is not installed.\n"
            "  pip install pyinstaller\n"
            "It is a build tool, so it is deliberately not in requirements.txt."
        )


def archive(built: Path, version: str) -> Path:
    """Zip the build under a name that carries the version and the platform.

    Named from ``__version__`` rather than typed in by hand, so the archive can
    never drift from the code it contains. ``ditto`` on macOS, not
    ``shutil.make_archive``: an .app is full of symlinks, and a zip that
    resolves them into copies is both much larger and no longer a valid bundle.
    """
    system = {"darwin": "macOS", "win32": "Windows", "linux": "Linux"}.get(
        sys.platform, sys.platform
    )
    arch = platform.machine()
    out = DIST / f"{APP_NAME.replace(' ', '-')}-{version}-{system}-{arch}.zip"
    out.unlink(missing_ok=True)

    if sys.platform == "darwin":
        subprocess.run(
            ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(built), str(out)],
            check=True,
        )
    else:
        made = shutil.make_archive(str(out.with_suffix("")), "zip", built.parent, built.name)
        out = Path(made)
    return out


def main() -> int:
    check_toolchain()

    for stale in (DIST, REPO / "build"):
        if stale.exists():
            shutil.rmtree(stale)

    result = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(SPEC)],
        cwd=REPO,
    )
    if result.returncode != 0:
        return result.returncode

    built = DIST / (f"{APP_NAME}.app" if sys.platform == "darwin" else APP_NAME)
    if not built.exists():
        sys.exit(f"Build reported success but {built} is missing.")

    # Compliance material has to be *in* the bundle, not just in the repo. A
    # build that quietly stops shipping it cannot legally be handed to anyone.
    required = [
        "THIRD-PARTY-NOTICES.md",
        "pillow-heif-BUNDLED-LICENSES.txt",
        "LibRaw-LICENSE.txt",
    ]
    missing = [name for name in required if not list(built.rglob(name))]
    if missing:
        sys.exit(
            f"\nRefusing to finish: {', '.join(missing)} not in the bundle.\n"
            "The GPL and LGPL components here cannot be redistributed without them."
        )

    undocumented = audit_notices(built)
    if undocumented:
        for name in undocumented[:20]:
            print(f"  {name}", file=sys.stderr)
        sys.exit(
            f"\nRefusing to finish: {len(undocumented)} native librar(y/ies) above are "
            "not in\nTHIRD-PARTY-NOTICES.md. Check their licences, add them, and rebuild."
        )

    # Skip symlinks: PyInstaller points Contents/Resources at the files in
    # Contents/Frameworks, and following those counts the same bytes twice.
    size_mb = (
        sum(
            f.stat().st_size
            for f in built.rglob("*")
            if f.is_file() and not f.is_symlink()
        )
        / 1e6
    )
    print(f"\nBuilt {built}  ({size_mb:.0f} MB)")
    archive_path = archive(built, __version__)
    print(f"Packaged {archive_path.name}  ({archive_path.stat().st_size / 1e6:.0f} MB)")
    if sys.platform == "darwin":
        print(
            "\nUnsigned, so Gatekeeper will block it on another Mac. To share it:\n"
            "  codesign --deep --force --sign <Developer ID> "
            f'"{built}"\n'
            "  then notarise with notarytool. Locally, right-click > Open."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
