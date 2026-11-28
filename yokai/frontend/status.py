import random


BORING_ACTIVITY = "is thinking"

PROGRESS_ACTIVITIES = (
    "assumes a spherical cow",
    "attempts to make the Kessel Run in less than twelve parsecs",
    "boldly goes where no AI has gone before",
    "defies the laws of gravity",
    "dreams of electric sheep",
    "is adding hot sauce on top",
    "is altering the deal",
    "is altering the deal further",
    "is bribing Maxwell’s demon",
    "is calculating the answer to life, the universe and everything",
    "is carrying the one",
    "is circling the square",
    "is collapsing the wave function",
    "is consulting Schrödinger’s cat",
    "is contemplating whether to reboot the console",
    "is contemplating whether to reinstall the universe",
    "is decreasing entropy",
    "is dividing by zero, carefully",
    "is going to ludicrous speed",
    "is hallucinating the correct answer",
    "is ignoring air resistance",
    "is learning to stop worrying",
    "is measuring position and momentum simultaneously",
    "is not crossing the streams",
    "is outsourcing to infinite monkeys",
    "is proving P = NP",
    "is reaching thermal equilibrium",
    "is renormalizing the infinities away",
    "is rounding π to 3",
    "is squaring the circle",
    "is using the Force",
    'rehearses "I’m sorry, Dave. I’m afraid I can’t do that."',
    "tunnels through the problem",
    "unreasons the unanswer",
    "wants to play a game",
    "watches C-beams glitter in the dark near the Tannhäuser Gate"
)


def make_progress_status(nickname, boring):
    """
    The status shown while a question runs:
    the fixed activity if boring, else one picked at random per question
    """
    activity = BORING_ACTIVITY if boring else random.choice(PROGRESS_ACTIVITIES)
    return f"{nickname} {activity} …"


