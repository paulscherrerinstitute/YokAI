
def cleanup(keyword, value, max_length):
    """
    Strips surrounding whitespace from value and returns it.
    None without a value (None, empty or blank).
    Raises ValueError for a value too long or holding a line break.
    """
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    length = len(text)
    if length > max_length:
        raise ValueError(f"{keyword} must be at most {max_length} characters long (got {length})")
    if "\n" in text:
        raise ValueError(f"{keyword} cannot contain line breaks (got {text!r})")
    return text


