from .utils import cleanup


MAX_MOOD_LENGTH = 50

MOOD_TEMPL = """\
Your mood or persona is "{mood}".
Let it set the tone of your prose around the code. It never changes the code or its comments, nor anything the instructions above ask of you, such as when to ask a clarifying question.
"""


def format_mood(mood):
    """
    Inserts the cleaned mood into the template.
    """
    mood = clean_mood(mood)
    if mood is None:
        return None
    return MOOD_TEMPL.format(mood=mood)


def clean_mood(mood):
    """
    Strips surrounding whitespace from mood and returns it.
    None without a mood (None, empty or blank).
    Raises ValueError for a mood too long or holding a line break.
    """
    return cleanup("mood", mood, MAX_MOOD_LENGTH)


