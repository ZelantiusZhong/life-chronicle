import pytest

from tools.privacy import safe


@pytest.mark.parametrize(
    "path",
    [
        "archive.sqlite3",
        "policy.json",
        ".env",
        "exports/day.md",
        "skills/life-chronicle/examples/real.json",
        "backup.tar.gz",
    ],
)
def test_block_private_files(path):
    assert not safe(path, b"text")


@pytest.mark.parametrize(
    "secret",
    [
        b"sk-" + b"X" * 40,
        b"guest" + b"@" + b"example.invalid",
        b"/Users/" + b"imaginary/fixture",
        b"\x00",
    ],
)
def test_block_secrets(secret):
    assert not safe("README.md", secret)
