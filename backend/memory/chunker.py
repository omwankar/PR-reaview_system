"""Split a PR diff into retrievable chunks."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class DiffChunk:
    path: str
    start_line: int
    end_line: int
    content: str


def chunk_diff(diff: str, *, lines_per_chunk: int = 80) -> list[DiffChunk]:
    text = (diff or "").strip()
    if not text:
        return []
    current_path = "diff.patch"
    collected: list[tuple[str, str]] = []
    buf: list[str] = []

    def flush() -> None:
        if buf:
            collected.append((current_path, "\n".join(buf)))
            buf.clear()

    for line in text.splitlines():
        if line.startswith("diff --git "):
            flush()
            parts = line.split()
            current_path = parts[-1][2:] if len(parts) >= 4 else "diff.patch"
            continue
        if line.startswith("+++ b/"):
            current_path = line[6:] or current_path
        buf.append(line)
    flush()

    chunks: list[DiffChunk] = []
    for path, body in collected or [("diff.patch", text)]:
        lines = body.splitlines() or [body]
        for i in range(0, len(lines), lines_per_chunk):
            part = lines[i : i + lines_per_chunk]
            chunks.append(
                DiffChunk(
                    path=path or "diff.patch",
                    start_line=i + 1,
                    end_line=i + len(part),
                    content="\n".join(part),
                )
            )
    return chunks
