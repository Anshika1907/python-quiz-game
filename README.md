# Quiz Game

A command-line quiz game in Python. Questions are stored in a SQLite
database (seeded from `quiz_data.json`), presented one at a time as
multiple-choice, and scored automatically with results saved to a
leaderboard.

## Files

- `quiz_game.py` — main program; run this to play.
- `database.py` — handles the SQLite database (schema, seeding, queries, scoring persistence).
- `quiz_data.json` — source data for categories and questions. Edit this to add your own questions.
- `quiz.db` — created automatically on first run (not included).

## Requirements

Python 3.7+ (standard library only — no extra installs needed).

## How to run

```bash
python quiz_game.py
```

On first run this creates `quiz.db` and loads all questions from
`quiz_data.json` into it automatically.

If you edit `quiz_data.json` and want the database rebuilt from the new
file, run:

```bash
python quiz_game.py --reset
```

## How it works

1. **Enter your name** — used for the leaderboard.
2. **Main menu** — start a new quiz or view the leaderboard.
3. **Pick a category** (Science, History, Geography, Programming, or
   whatever you've added to `quiz_data.json`).
4. **Pick a difficulty** — easy, medium, hard, or mixed.
5. **Pick how many questions** to answer.
6. **Answer each question** by typing the letter (A, B, C...) or the
   full answer text.
7. **See your results** — correct count, points, percentage, and a
   letter grade — and your score is saved to the leaderboard.

## Scoring algorithm

Each question awards points based on its difficulty:

| Difficulty | Points |
|-----------|--------|
| Easy      | 10     |
| Medium    | 20     |
| Hard      | 30     |

Final score = points earned / max possible points for the questions
answered, converted to a percentage, then mapped to a letter grade:

| Percentage | Grade |
|-----------|-------|
| 90–100    | A     |
| 80–89     | B     |
| 70–79     | C     |
| 60–69     | D     |
| Below 60  | F     |

## Adding your own questions

Edit `quiz_data.json`. Each category has a `name` and a list of
`questions`, each with a `question`, a list of `options`, the correct
`answer` (must match one option exactly), and a `difficulty` of
`"easy"`, `"medium"`, or `"hard"`. Then run with `--reset` to reload
the database from the file.

## Leaderboard

Every completed quiz is saved to the `scores` table in `quiz.db` with
the player's name, category, points, percentage, and timestamp. View
the top 10 all-time scores from the main menu.
