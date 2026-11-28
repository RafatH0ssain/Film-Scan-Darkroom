"""The frozen build's load-bearing bits: its datas and its entry point.

Adapted from the Canon EDSDK app's ``test_packaging.py``. That app guarded
against shipping Canon's SDK; nothing here is licensed that way, so what is
worth testing is that the browser UI and the config seed are actually in the
bundle and that the bundle starts the same server the source does.
"""

from __future__ import annotations

import importlib.util

import pytest

from fsd.paths import REPO_ROOT


def _spec() -> str:
    return (REPO_ROOT / "packaging" / "fsd.spec").read_text(encoding="utf-8")


def test_spec_bundles_static_and_example_config():
    spec = _spec()
    assert "fsd/app/static" in spec, "the browser UI must be bundled"
    assert "config.example.yaml" in spec, "the seeded config must be bundled"


def test_spec_has_no_sdk_or_camera_leftovers():
    spec = _spec().lower()
    for leftover in ("edsdk", "camera", "cefs"):
        assert leftover not in spec, f"{leftover} survived the port"


def test_entry_runs_server_main(monkeypatch):
    import fsd.app.server as server

    called = []
    monkeypatch.setattr(server, "main", lambda: called.append(True) or 0)

    module_spec = importlib.util.spec_from_file_location(
        "fsd_packaging_entry", REPO_ROOT / "packaging" / "entry.py"
    )
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)

    assert module.run() == 0
    assert called == [True]


@pytest.fixture(scope="module")
def build_app():
    module_spec = importlib.util.spec_from_file_location(
        "build_app", REPO_ROOT / "packaging" / "build_app.py"
    )
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


def test_spec_bundles_the_licence_notices():
    """The binary is GPL v2; shipping it without these is not allowed."""
    spec = _spec()
    assert "THIRD-PARTY-NOTICES.md" in spec
    assert '"licenses"' in spec
    for name in ("pillow-heif-BUNDLED-LICENSES.txt", "LibRaw-LICENSE.txt"):
        assert (REPO_ROOT / "licenses" / name).is_file(), f"licenses/{name} is missing"


def test_notice_audit_sees_versioned_linux_libraries(build_app, tmp_path):
    """Linux wheels name libraries 'libfoo-<hash>.so.1.2', not 'libfoo.so'."""
    for name in (
        "libheif-e72ea93c.so.1.23.6",
        "libstdc++.so.6",
        "libpython3.14.so.1.0",
        "_rawpy.cpython-314-x86_64-linux-gnu.so",
        "libreadline.so.8",
    ):
        (tmp_path / name).write_bytes(b"")
    assert build_app.audit_notices(tmp_path) == ["libreadline.so.8"]


def test_notice_audit_sees_macos_libraries(build_app, tmp_path):
    for name in ("libwebpmux.3.dylib", "libmystery.1.dylib"):
        (tmp_path / name).write_bytes(b"")
    assert build_app.audit_notices(tmp_path) == ["libmystery.1.dylib"]


def test_notice_audit_sees_windows_libraries(build_app, tmp_path):
    """delvewheel names vendored DLLs 'libfoo-<32 hex>.dll', some with a
    soname version in front of the hash: 'libx265-217-<hash>.dll'."""
    for name in (
        "libheif-4b43c3b67a78628d49f433321cfa382f.dll",
        "libx265-217-2e0e7b68fcae2b35c80284fe8b149b78.dll",
        "libstdc++-6-5a48b730593dccfc96ec866a41503db3.dll",
        "msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll",
        "raw_r.dll",
        "VCOMP140.DLL",
        "ucrtbase.dll",
        "api-ms-win-crt-runtime-l1-1-0.dll",
        "python312.dll",
        "libmystery-0-0123456789abcdef0123456789abcdef.dll",
    ):
        (tmp_path / name).write_bytes(b"")
    assert build_app.audit_notices(tmp_path) == [
        "libmystery-0-0123456789abcdef0123456789abcdef.dll"
    ]
