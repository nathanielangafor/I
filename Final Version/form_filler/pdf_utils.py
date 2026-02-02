def insert_text_fitted(page, bbox, text, fontname, fontsize):
    size = fontsize
    for _ in range(6):
        try:
            inserted = page.insert_textbox(
                bbox, text, fontname=fontname, fontsize=size, color=(0, 0, 0), align=0
            )
        except Exception:
            inserted = page.insert_textbox(
                bbox, text, fontname="helv", fontsize=size, color=(0, 0, 0), align=0
            )
        if inserted > 0:
            return True
        size -= 1
        if size < 4:
            break
    return False


def should_skip(line_text):
    stripped = line_text.strip()
    if not stripped:
        return True
    if all(ch in "_-–—" for ch in stripped):
        return True
    return False
