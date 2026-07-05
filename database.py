"""
database.py
------------
Handles all SQLite database operations for the Quiz Game:
- Creating tables (categories, questions, options, scores)
- Seeding questions from quiz_data.json (only runs once, or when --reset is used)
- Fetching categories / questions for gameplay
- Saving and retrieving player scores (leaderboard)
"""

import json
import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quiz.db")
SEED_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quiz_data.json")

# Points awarded per difficulty level. Used by the scoring algorithm.
DIFFICULTY_POINTS = {"easy": 10, "medium": 20, "hard": 30}


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS questions (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            question     TEXT NOT NULL,
            options      TEXT NOT NULL,   -- JSON-encoded list of options
            answer       TEXT NOT NULL,
            difficulty   TEXT NOT NULL CHECK(difficulty IN ('easy', 'medium', 'hard')),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS scores (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            player_name   TEXT NOT NULL,
            category_name TEXT NOT NULL,
            correct       INTEGER NOT NULL,
            total         INTEGER NOT NULL,
            points        INTEGER NOT NULL,
            max_points    INTEGER NOT NULL,
            percentage    REAL NOT NULL,
            played_at     TEXT NOT NULL
        );
        """
    )
    conn.commit()


def is_seeded(conn):
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) AS c FROM questions")
    return cur.fetchone()["c"] > 0


def seed_from_json(conn, seed_path=SEED_FILE, reset=False):
    """Load categories/questions from the JSON seed file into the database.

    If reset=True, existing categories/questions are wiped first so the
    database can be rebuilt from the source file (e.g. after editing it).
    """
    cur = conn.cursor()

    if reset:
        cur.execute("DELETE FROM questions")
        cur.execute("DELETE FROM categories")
        conn.commit()
    elif is_seeded(conn):
        return  # already populated, nothing to do

    with open(seed_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for category in data.get("categories", []):
        cur.execute(
            "INSERT OR IGNORE INTO categories (name) VALUES (?)", (category["name"],)
        )
        cur.execute("SELECT id FROM categories WHERE name = ?", (category["name"],))
        category_id = cur.fetchone()["id"]

        for q in category.get("questions", []):
            cur.execute(
                """INSERT INTO questions
                   (category_id, question, options, answer, difficulty)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    category_id,
                    q["question"],
                    json.dumps(q["options"]),
                    q["answer"],
                    q["difficulty"],
                ),
            )
    conn.commit()


def get_categories(conn):
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM categories ORDER BY name")
    return cur.fetchall()


def get_questions(conn, category_id, difficulty=None, limit=None):
    cur = conn.cursor()
    query = "SELECT * FROM questions WHERE category_id = ?"
    params = [category_id]
    if difficulty and difficulty != "mixed":
        query += " AND difficulty = ?"
        params.append(difficulty)
    query += " ORDER BY RANDOM()"
    if limit:
        query += " LIMIT ?"
        params.append(limit)
    cur.execute(query, params)
    return cur.fetchall()


def save_score(conn, player_name, category_name, correct, total, points, max_points):
    percentage = round((points / max_points) * 100, 1) if max_points else 0.0
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO scores
           (player_name, category_name, correct, total, points, max_points, percentage, played_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            player_name,
            category_name,
            correct,
            total,
            points,
            max_points,
            percentage,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    return percentage


def get_leaderboard(conn, category_name=None, top_n=10):
    cur = conn.cursor()
    if category_name:
        cur.execute(
            """SELECT * FROM scores WHERE category_name = ?
               ORDER BY points DESC, percentage DESC LIMIT ?""",
            (category_name, top_n),
        )
    else:
        cur.execute(
            "SELECT * FROM scores ORDER BY points DESC, percentage DESC LIMIT ?",
            (top_n,),
        )
    return cur.fetchall()


def init_db(reset=False):
    """Convenience entry point: create tables and seed data if needed."""
    conn = get_connection()
    create_tables(conn)
    seed_from_json(conn, reset=reset)
    return conn
