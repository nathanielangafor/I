import os

import pymupdf as fitz  # pip install pymupdf
from openai import OpenAI

from .config import (
    LINE_RANGE_END,
    LINE_RANGE_START,
    MAX_LINES,
    MAX_PAGES,
    OPENAI_API_KEY,
    OUTPUT_PDF_PATH,
    PDF_PATH,
    PRINT_LINE_BEFORE_AFTER,
    RAGIE_API_KEY,
)
from .openai_rewriter import rewrite_line
from .pdf_utils import insert_text_fitted, should_skip
from .ragie import get_ragie_context
from .utils import print_line_before_after, require_env, should_process_line


def main():
    require_env(RAGIE_API_KEY, "RAGIE_API_KEY")
    require_env(OPENAI_API_KEY, "OPENAI_API_KEY")
    if not os.path.exists(PDF_PATH):
        raise SystemExit(f"PDF not found: {PDF_PATH}")

    if (
        LINE_RANGE_START is not None
        and LINE_RANGE_END is not None
        and LINE_RANGE_START > LINE_RANGE_END
    ):
        raise ValueError("LINE_RANGE_START must be <= LINE_RANGE_END")

    openai_client = OpenAI(api_key=OPENAI_API_KEY)
    doc = fitz.open(PDF_PATH)
    ragie_cache = {}
    openai_cache = {}
    total_lines = 0
    done = False

    for page_num in range(len(doc)):
        if MAX_PAGES and page_num >= MAX_PAGES:
            break
        page = doc[page_num]
        blocks = page.get_text("dict")["blocks"]
        line_items = []
        for block in blocks:
            if "lines" not in block:
                continue
            for line in block["lines"]:
                spans = line.get("spans", [])
                if not spans:
                    continue
                line_text = "".join(span.get("text", "") for span in spans)
                if should_skip(line_text):
                    continue
                line_items.append({"line": line, "spans": spans, "text": line_text})

        replacements = []
        for page_line_index, item in enumerate(line_items, start=1):
            total_lines += 1
            if LINE_RANGE_END is not None and total_lines > LINE_RANGE_END:
                done = True
                break
            if MAX_LINES and total_lines > MAX_LINES:
                done = True
                break
            if not should_process_line(total_lines, LINE_RANGE_START, LINE_RANGE_END):
                continue

            line_text = item["text"]
            spans = item["spans"]
            fontname = spans[0].get("font", "helv")
            fontsize = spans[0].get("size", 11)
            bbox = fitz.Rect(item["line"]["bbox"])

            prev_lines = [li["text"] for li in line_items[max(0, page_line_index - 4) : page_line_index - 1]]
            next_lines = [li["text"] for li in line_items[page_line_index : page_line_index + 3]]

            context = get_ragie_context(
                line_text,
                ragie_cache,
                prev_lines=prev_lines,
                next_lines=next_lines,
            )
            replacement = rewrite_line(
                openai_client,
                line_text,
                context,
                openai_cache,
                prev_lines=prev_lines,
                next_lines=next_lines,
            )

            if PRINT_LINE_BEFORE_AFTER:
                label = f"[L{total_lines} P{page_num + 1} L{page_line_index}]"
                print_line_before_after(label, line_text, replacement)

            if replacement != line_text:
                page.add_redact_annot(bbox, fill=(1, 1, 1))
                replacements.append((bbox, replacement, fontname, fontsize, line_text))

        if replacements:
            page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)
            for bbox, replacement, fontname, fontsize, original in replacements:
                if not insert_text_fitted(page, bbox, replacement, fontname, fontsize):
                    print(
                        "Failed to fit text. "
                        f"Keeping original on page {page_num + 1}: {original}"
                    )

        if done:
            break

    doc.save(OUTPUT_PDF_PATH, deflate=True)
    doc.close()
    print(f"Saved: {OUTPUT_PDF_PATH}")
