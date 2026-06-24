def strip_code_fences(text: str) -> str:
    text = text.strip()
    if not text.startswith("```"):
        return text

    text = text.split("\n", 1)[1] if "\n" in text else text[3:]

    if text.endswith("```"):
        text = text[:-3]

    text = text.strip()

    for i, ch in enumerate(text):
        if ch in ("{", "["):
            return text[i:]

    return text
