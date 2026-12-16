"""Where the game state is kept.

The game state is kept in Postgres
"""

import random
import os
import psycopg
from psycopg.types.json import Jsonb
from . import questions

TABLE = """
CREATE TABLE IF NOT EXISTS entries (
    id   SERIAL PRIMARY KEY,
    data JSONB NOT NULL
)
"""


def _connect():
    """Open a connection. Read DATABASE_URL only now, so a missing value
    shows up as a clear error at the first database call."""
    conn = psycopg.connect(
        os.environ["DATABASE_URL"], connect_timeout=3, autocommit=True
    )
    # Cheap, and it keeps the app working when it gets a fresh, empty database.
    conn.execute(TABLE)
    return conn


def _entry(row):
    """Turn a database row (id, data) into the dictionary the app uses."""
    return {"id": row[0], **row[1]}


def all_entries():
    """Return all entries, oldest first."""
    with _connect() as conn:
        rows = conn.execute("SELECT id, data FROM entries ORDER BY id").fetchall()
    return [_entry(row) for row in rows]


def add_entry(**fields):
    """Store a new entry and return it, with its id."""
    with _connect() as conn:
        row = conn.execute(
            "INSERT INTO entries (data) VALUES (%s) RETURNING id, data", [Jsonb(fields)]
        ).fetchone()
    return _entry(row)


def update_entry(entry_id, **fields):
    """Change the given fields of one entry and return it, or None if it does not exist.
    Fields you do not pass stay as they are."""
    with _connect() as conn:
        row = conn.execute(
            "UPDATE entries SET data = data || %s WHERE id = %s RETURNING id, data",
            [Jsonb(fields), entry_id],
        ).fetchone()
    return _entry(row) if row else None


WIN_TREATS = 8
MAX_WRONG = 5
MAX_STREAK = 5
START_HELPS = 2
MOOD_NAMES = ["happy", "a little sad", "so sad", "grumpy", "furious"]

_order = []
_position = 0
_options = []
_correct = 0
_treats = 0
_wrong = 0
_streak = 0
_helps_left = 0
_removed_option = None
_message = ""
_game_over = False
_ending = ""


def _save():
    state = {
        "order": [questions.QUESTIONS.index(q) for q in _order],
        "position": _position,
        "options": _options,
        "correct": _correct,
        "treats": _treats,
        "wrong": _wrong,
        "streak": _streak,
        "helps_left": _helps_left,
        "removed_option": _removed_option,
        "message": _message,
        "game_over": _game_over,
        "ending": _ending,
    }
    entries = all_entries()
    if not entries:
        add_entry(**state)
    else:
        update_entry(entries[0]["id"], **state)


def _load():
    global \
        _order, \
        _position, \
        _options, \
        _correct, \
        _treats, \
        _wrong, \
        _streak, \
        _helps_left, \
        _removed_option, \
        _message, \
        _game_over, \
        _ending

    entries = all_entries()
    if not entries:
        restart()
        return
    entry = entries[0]
    _order = [questions.QUESTIONS[i] for i in entry["order"]]
    _position = entry["position"]
    _options = entry["options"]
    _correct = entry["correct"]
    _treats = entry["treats"]
    _wrong = entry["wrong"]
    _streak = entry["streak"]
    _helps_left = entry["helps_left"]
    _removed_option = entry["removed_option"]
    _message = entry["message"]
    _game_over = entry["game_over"]
    _ending = entry["ending"]


def get_state():
    _load()
    mood = min(_wrong, 4)
    if _ending == "win":
        mood = 0
    elif _ending == "left" or _ending == "eaten":
        mood = 4
    return {
        "question": _order[_position]["question"],
        "options": list(_options),
        "removed_option": _removed_option,
        "treats": _treats,
        "wrong": _wrong,
        "streak": _streak,
        "mood": mood,
        "mood_name": MOOD_NAMES[mood],
        "helps_left": _helps_left,
        "message": _message,
        "game_over": _game_over,
        "ending": _ending,
    }


def answer(choice):
    global _treats, _wrong, _streak, _message, _game_over, _ending, _position
    _load()
    if _game_over:
        return
    if choice not in (0, 1, 2):
        return
    if choice == _removed_option:
        return
    is_right = choice == _correct

    if is_right:
        _treats += 1
        _streak = 0
        _message = random.choice(questions.RIGHT_MESSAGES)
    else:
        _wrong += 1
        _streak += 1
        _message = questions.WRONG_MESSAGES[
            min(_wrong, len(questions.WRONG_MESSAGES)) - 1
        ]

    if _streak >= MAX_STREAK:
        _game_over = True
        _ending = "eaten"
    elif _wrong >= MAX_WRONG:
        _game_over = True
        _ending = "left"
    if _treats == WIN_TREATS:
        _game_over = True
        _ending = "win"

    if _game_over == False:
        _position += 1
        _load_question()
    _save()


def help_used():
    global _helps_left, _removed_option
    _load()
    if _game_over:
        return
    if _helps_left <= 0:
        return
    if _removed_option is not None:
        return
    wrong_options = [i for i in range(3) if i != _correct]
    _removed_option = random.choice(wrong_options)
    _helps_left -= 1
    _save()


def _load_question():
    # THIS FUNCTION IS LOADING AND SHUFFLING THE QUESTIONS
    global _options, _correct, _removed_option
    q = _order[_position]
    right_text = q["options"][q["answer"]]
    _options = list(q["options"])
    random.shuffle(_options)
    _correct = _options.index(right_text)
    _removed_option = None


def restart():
    # THIS FUNCTION IS RESTARTING ALL IRREGULATR VARIABLES
    global \
        _treats, \
        _wrong, \
        _streak, \
        _helps_left, \
        _removed_option, \
        _message, \
        _game_over, \
        _ending, \
        _order, \
        _position

    _treats = _wrong = _streak = 0
    _helps_left = START_HELPS
    _removed_option = None
    _message = ""
    _game_over = False
    _ending = ""
    _order = list(questions.QUESTIONS)
    random.shuffle(_order)
    _position = 0
    _load_question()
    _save()
