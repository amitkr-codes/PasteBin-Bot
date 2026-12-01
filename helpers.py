"""Small pure helpers, kept separate so they can be tested without Telegram."""

MAX_FILE_BYTES = 500 * 1024


def parse_paste_args(text):
    """Parse the arguments of `/paste [name] [format]` -> (name, format).

    `None` as the name means "no custom name" (used for `/paste None format`).
    """
    parts = (text or "").split()
    name = parts[0] if parts else None
    fmt = parts[1] if len(parts) > 1 else None
    if name == "None":
        name = None
    return name, fmt


def decode_text(raw):
    """Decode file bytes as UTF-8 text. Returns None when the file is not readable text."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return None if "\x00" in text else text
