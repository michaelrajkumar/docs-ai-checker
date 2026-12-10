"""Load a folder of Markdown pages (with optional YAML front matter)."""

from dataclasses import dataclass, field
from pathlib import Path

import yaml

# The whole docs folder is sent to Claude in one request. Refuse folders that
# clearly won't fit rather than silently cutting pages off.
MAX_CONTEXT_CHARS = 2_500_000


@dataclass
class Page:
    path: str            # path relative to the docs folder, e.g. "guides/refunds.md"
    text: str            # the full file, front matter included
    title: str | None
    description: str | None
    body: str            # the file without its front matter
    body_start_line: int  # line number (1-based) where the body starts in the file
    meta: dict = field(default_factory=dict)


def split_front_matter(text: str) -> tuple[dict, str, int]:
    """Return (front matter dict, body, line number where the body starts)."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text, 1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            meta = yaml.safe_load("".join(lines[1:i])) or {}
            if not isinstance(meta, dict):
                meta = {}
            return meta, "".join(lines[i + 1:]), i + 2
    return {}, text, 1  # no closing "---": treat the whole file as body


def first_heading(body: str) -> str | None:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def load_page(folder: Path, file: Path) -> Page:
    text = file.read_text(encoding="utf-8")
    try:
        meta, body, body_start = split_front_matter(text)
    except yaml.YAMLError as e:
        raise ValueError(f"{file}: the front matter is not valid YAML.\n{e}")
    title = str(meta["title"]).strip() if meta.get("title") else first_heading(body)
    description = str(meta["description"]).strip() if meta.get("description") else None
    return Page(
        path=file.relative_to(folder).as_posix(),
        text=text,
        title=title or None,
        description=description or None,
        body=body,
        body_start_line=body_start,
        meta=meta,
    )


def load_docs(folder: str | Path) -> list[Page]:
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f"Docs folder not found: {folder}")
    pages = [load_page(folder, f) for f in sorted(folder.rglob("*.md"))]
    if not pages:
        raise ValueError(f"No .md files found in {folder}")
    return pages


def docs_as_context(pages: list[Page]) -> str:
    """Wrap every page in a <document> tag so Claude can cite it by path."""
    parts = [f'<document path="{p.path}">\n{p.text.strip()}\n</document>' for p in pages]
    context = "\n\n".join(parts)
    if len(context) > MAX_CONTEXT_CHARS:
        raise ValueError(
            f"The docs are {len(context):,} characters, too large to send in one request "
            f"(limit {MAX_CONTEXT_CHARS:,}). Test a smaller folder."
        )
    return context
