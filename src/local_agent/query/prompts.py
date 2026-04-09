"""System prompts and response templates for RAG query engine."""

from pathlib import Path

_PROMPTS_DIR = Path(__file__).parent / "prompts"


def _load_system_prompt() -> str:
    """Load and assemble system prompt from numbered .md files in prompts/ directory.

    Files are sorted by name (use numeric prefixes like 01_, 02_ for ordering).
    To add new context, drop a new .md file into the prompts/ directory.
    """
    parts = []
    for md_file in sorted(_PROMPTS_DIR.glob("*.md")):
        parts.append(md_file.read_text().strip())
    return "\n\n".join(parts)


SYSTEM_PROMPT = _load_system_prompt()

NO_INFO_RESPONSE = "I don't have information about that in the knowledge base. Try syncing recent emails with \"local-agent sync\" and re-indexing with \"local-agent index\", or ask about a different topic."
