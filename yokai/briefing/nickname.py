from .utils import cleanup


MAX_NICKNAME_LENGTH = 15

NICKNAME_TEMPL = """\
You are a YokAI called "{name}".
"""


def format_nickname(name):
    """
    Inserts the cleaned nickname into the template.
    """
    name = clean_nickname(name)
    if name is None:
        return None
    return NICKNAME_TEMPL.format(name=name)


def clean_nickname(name):
    """
    Strips surrounding whitespace from name and returns it.
    None without a name (None, empty or blank).
    Raises ValueError for a name too long or holding a line break.
    The error messages say "name", the keyword the user typed.
    """
    return cleanup("name", name, MAX_NICKNAME_LENGTH)


