"""Diff chunker used before hybrid retrieval."""

from memory.chunker import chunk_diff


def test_chunk_diff_splits_files():
    diff = (
        "diff --git a/auth.py b/auth.py\n"
        "+++ b/auth.py\n"
        "+password = request.GET['p']\n"
        "diff --git a/readme.md b/readme.md\n"
        "+++ b/readme.md\n"
        "+hello\n"
    )
    chunks = chunk_diff(diff)
    paths = {c.path for c in chunks}
    assert "auth.py" in paths
    assert "readme.md" in paths


def test_empty_diff_is_empty():
    assert chunk_diff("") == []
