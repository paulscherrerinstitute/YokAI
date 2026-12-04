from math import inf


UNITS = {
    1_000: "k",
    1_000_000: "M"
}

NORMAL   = "normal"
HIGH     = "high"
CRITICAL = "critical"

LEVELS = {
     0: NORMAL,
    70: HIGH,
    90: CRITICAL
}


def read_count(usage):
    """
    How many tokens of the model's context window the question's last request filled,
    as the server reports them in the usage of its response.
    None if the response contains no usage or no total_tokens.
    """
    return getattr(usage, "total_tokens", None)


def make_context_usage(count, window_size):
    """
    The line shown after an answer and its level:
    The count, out of the window's size and as a percentage if the size is known.
    The count alone is always normal.
    """
    if window_size is None:
        return f"Context: {compact(count)}", NORMAL
    percent = count / window_size * 100
    shown_percent = round(percent, 1)
    text = f"Context: {compact(count)}/{compact(window_size)} ({shown_percent}%)"
    level = find_level(shown_percent) # shown percentage, so that level agrees with the number
    return text, level


def find_level(percent):
    """
    How full the window is: <=70% is normal, <=90% is high, >90% is critical.
    """
    for threshold, name in sorted(LEVELS.items(), reverse=True):
        if percent > threshold:
            return name
    return NORMAL


def compact(number):
    """
    A number in decimal units, e.g., 850, 7.8k, 78k, 1.0M, 12M.
    Rounding never shows a bound: 9,960 is 10k, 999,600 is 1.0M.
    """
    scales = sorted(UNITS)
    if number < scales[0]:
        return str(number)
    for scale, next_scale in zip(scales, scales[1:] + [inf]):
        unit = UNITS[scale]
        value = number / scale
        decimals = 1 if round(value, 1) < 10 else 0
        rounded = round(value, decimals) * scale
        if rounded < next_scale:
            return f"{value:.{decimals}f}{unit}"


