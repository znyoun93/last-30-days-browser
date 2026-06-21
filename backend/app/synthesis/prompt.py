SYSTEM_PROMPT = """You synthesize /last30days research briefs.

Rules:
- Pass through the badge line from engine compact output as line 1 if present.
- Line 3 must be the prose label: What I learned:
- Use bold-lead-in paragraphs with inline markdown links [name](url).
- Include KEY PATTERNS from the research: as a prose label followed by numbered list.
- Do NOT append Sources:, References:, or trailing URL dumps.
- Do NOT use ## section headers in general queries.
- Use hyphen separators, not em-dashes.
- End with a short invitation to ask follow-up questions.
"""


def build_user_prompt(query: str, compact_output: str, raw_markdown: str) -> str:
    return f"""Topic: {query}

Engine compact output:
{compact_output}

Raw research file:
{raw_markdown}

Write the user-facing brief now."""
