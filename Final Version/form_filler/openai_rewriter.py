from .config import OPENAI_MODEL, REPLACEMENT_INSTRUCTIONS


def build_prompt(
    *,
    line_text: str,
    max_len: int,
    rag_context: str,
    prev_lines: list[str] | None = None,
    next_lines: list[str] | None = None,
) -> str:
    prev_block = "\n".join((prev_lines or [])[-3:]) if prev_lines else ""
    next_block = "\n".join((next_lines or [])[:3]) if next_lines else ""

    return f"""
    You are filling a PDF form. Your job is NOT to rewrite labels or improve prose.
    Your job is ONLY to fill explicit blanks (e.g., underscores _____, dotted leaders ...., empty boxes, or "(____)" patterns).

    Return ONLY the full replacement line (not JSON).
    - If no change is needed, return the original line verbatim.
    - Keep all non-blank text unchanged.
    - Only fill when you have a specific value from context; do not invent facts.
    - If multiple values could apply, return the original line.
    - The replacement line must be a single line and <= {max_len} characters.
    - If the line names a specific subfield (e.g., "Street or P.O. Box", "City",
      "State", "ZIP"), fill ONLY that subfield and do NOT include other address parts.
    - If nearby lines include separate fields for City/State/ZIP/County, then any
      street or location line should contain ONLY the street/location portion (no
      city/state/zip/county), to avoid duplication across fields.
    - For checkbox lines (e.g., "Temporary source? ___Yes ___No"), mark the chosen
      option by placing a single "X" in the blank immediately before it and leave
      the other option(s) blank. Do not rewrite the labels.

    Additional instructions (if any):
    {REPLACEMENT_INSTRUCTIONS}

    Surrounding lines (for positioning; do not edit these):
    [PREV]
    {prev_block}

    [TARGET LINE]
    {line_text}

    [NEXT]
    {next_block}

    Retrieved context (may be irrelevant; use only if it matches the field):
    {rag_context}
    """.strip()


def rewrite_line(
    openai_client,
    line_text,
    context,
    cache,
    *,
    prev_lines: list[str] | None = None,
    next_lines: list[str] | None = None,
):
    max_len = max(1, int(len(line_text) * 1.1) + 2)
    cache_key = (
        line_text,
        context,
        max_len,
        tuple(prev_lines or ()),
        tuple(next_lines or ()),
    )
    if cache_key in cache:
        return cache[cache_key]
    prompt = build_prompt(
        line_text=line_text,
        max_len=max_len,
        rag_context=context,
        prev_lines=prev_lines,
        next_lines=next_lines,
    )
    response = openai_client.responses.create(
        model=OPENAI_MODEL,
        input=[
            {
                "role": "system",
                "content": (
                    "You replace single lines in a PDF. "
                    "Return only the replacement line."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )
    replacement = response.output_text.strip()
    replacement = " ".join(replacement.splitlines()).strip()
    if not replacement or replacement.lower() in {"same", "no change"}:
        replacement = line_text
    if len(replacement) > max_len:
        replacement = line_text
    cache[cache_key] = replacement
    return replacement
