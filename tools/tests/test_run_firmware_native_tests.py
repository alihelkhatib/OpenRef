import subprocess
import sys
from pathlib import Path

from run_firmware_native_tests import ROOT, TESTS


SCRIPT = Path(__file__).parents[1] / "run_firmware_native_tests.py"


def test_help_lists_required_toolchain_and_output() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "--zig" in result.stdout
    assert "--output-dir" in result.stdout


def test_every_native_test_is_registered():
    """New C tests must actually run, rather than silently sit outside the suite."""
    registered = {source for sources in TESTS.values() for source in sources}
    available = {path.relative_to(ROOT).as_posix()
                 for path in (ROOT / "firmware").rglob("*_test.c")}
    assert available <= registered, f"Unregistered firmware tests: {available - registered}"
    for name, sources in TESTS.items():
        assert len(sources) == len(set(sources)), f"Duplicate sources in {name}"
        assert all((ROOT / source).is_file() for source in sources), name

