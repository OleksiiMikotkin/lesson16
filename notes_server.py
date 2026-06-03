"""Notes MCP Server — persistent note-taking via stdio transport."""

import json
from datetime import datetime
from pathlib import Path

from mcp.server.fastmcp import FastMCP

NOTES_FILE = Path.home() / ".mcp_notes" / "notes.json"

mcp = FastMCP("notes-server")


# ---------------------------------------------------------------------------
# Storage helpers
# ---------------------------------------------------------------------------

def _load() -> dict:
    if not NOTES_FILE.exists():
        return {}
    with open(NOTES_FILE, encoding="utf-8") as f:
        return json.load(f)


def _save(notes: dict) -> None:
    NOTES_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def create_note(title: str, content: str, tags: list[str] | None = None) -> str:
    """Create a new note.

    Args:
        title:   Unique note title (required).
        content: Note body text (required).
        tags:    Optional list of tag strings, e.g. ["work", "idea"].
    """
    notes = _load()
    if title in notes:
        return f"Error: note '{title}' already exists. Use update_note to change it."
    notes[title] = {
        "content": content,
        "tags": tags or [],
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
    }
    _save(notes)
    return f"Note '{title}' created."


@mcp.tool()
def update_note(title: str, content: str | None = None, tags: list[str] | None = None) -> str:
    """Update an existing note's content and/or tags (both optional).

    Args:
        title:   Title of the note to update (required).
        content: New body text. Omit to keep current content.
        tags:    New tag list. Omit to keep current tags.
    """
    notes = _load()
    if title not in notes:
        return f"Error: note '{title}' not found."
    if content is not None:
        notes[title]["content"] = content
    if tags is not None:
        notes[title]["tags"] = tags
    notes[title]["updated_at"] = datetime.now().isoformat(timespec="seconds")
    _save(notes)
    return f"Note '{title}' updated."


@mcp.tool()
def delete_note(title: str) -> str:
    """Permanently delete a note by title.

    Args:
        title: Title of the note to delete (required).
    """
    notes = _load()
    if title not in notes:
        return f"Error: note '{title}' not found."
    del notes[title]
    _save(notes)
    return f"Note '{title}' deleted."


@mcp.tool()
def search_notes(query: str, tag: str | None = None) -> str:
    """Search notes by keyword, optionally filtered by tag.

    Args:
        query: Keyword to look for in titles and content (required).
        tag:   Restrict results to notes carrying this tag (optional).
    """
    notes = _load()
    q = query.lower()
    hits = []
    for title, note in notes.items():
        if tag and tag not in note["tags"]:
            continue
        if q in title.lower() or q in note["content"].lower():
            snippet = note["content"][:120].replace("\n", " ")
            tag_str = ", ".join(note["tags"]) if note["tags"] else "—"
            hits.append(f"• **{title}** [tags: {tag_str}]\n  {snippet}…")
    if not hits:
        return "No notes match your search."
    return f"Found {len(hits)} note(s):\n\n" + "\n\n".join(hits)


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------

@mcp.resource("notes://all")
def all_notes() -> str:
    """Return every note as formatted Markdown."""
    notes = _load()
    if not notes:
        return "No notes yet."
    sections = []
    for title, note in notes.items():
        tag_str = ", ".join(note["tags"]) if note["tags"] else "none"
        sections.append(
            f"## {title}\n"
            f"**Tags:** {tag_str}  |  **Created:** {note['created_at']}  |  **Updated:** {note['updated_at']}\n\n"
            f"{note['content']}"
        )
    return "\n\n---\n\n".join(sections)


@mcp.resource("notes://{title}")
def get_note(title: str) -> str:
    """Return a single note by title."""
    notes = _load()
    if title not in notes:
        return f"Note '{title}' not found."
    note = notes[title]
    tag_str = ", ".join(note["tags"]) if note["tags"] else "none"
    return (
        f"## {title}\n"
        f"**Tags:** {tag_str}  |  **Created:** {note['created_at']}  |  **Updated:** {note['updated_at']}\n\n"
        f"{note['content']}"
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")
