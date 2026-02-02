def require_env(value, name):
    if not value:
        raise SystemExit(f"Set {name} before running.")


def parse_optional_int(value):
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def should_process_line(line_number, line_start, line_end):
    if line_start is not None and line_number < line_start:
        return False
    if line_end is not None and line_number > line_end:
        return False
    return True


def print_line_before_after(label, before, after):
    print(f"{label} BEFORE {before!r}")
    print(f"{label} AFTER  {after!r}")
