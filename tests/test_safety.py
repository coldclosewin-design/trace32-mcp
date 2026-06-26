import pytest

from trace32_mcp.config import Settings
from trace32_mcp.safety import GuardError, require_flash, require_write


def test_require_write_blocks_when_off():
    with pytest.raises(GuardError):
        require_write(Settings(allow_write=False))


def test_require_write_allows_when_on():
    require_write(Settings(allow_write=True))  # no raise


def test_require_flash_blocks_when_off():
    with pytest.raises(GuardError):
        require_flash(Settings(allow_flash=False))


def test_require_flash_independent_of_write():
    # allow_write does NOT imply allow_flash
    with pytest.raises(GuardError):
        require_flash(Settings(allow_write=True, allow_flash=False))


def test_require_flash_allows_when_on():
    require_flash(Settings(allow_flash=True))  # no raise
