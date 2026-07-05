"""
quiz_game.py
------------
A command-line Quiz Game.

Features:
- Questions & answers are stored in and read from a SQLite database
  (quiz.db), which is seeded from quiz_data.json on first run.
- Simple text-based UI: pick a category, pick a difficulty, answer
  multiple-choice questions.
- Scoring algorithm: each question is worth points based on its
  difficulty (easy=10, medium=20, hard=30). Final score is reported
  as points earned, percentage, and a letter grade.
- Scores are saved to a leaderboard table so players can track
  progress over multiple sessions.

Run with:  python quiz_game.py
Reset/reseed the database with:  python quiz_game.py --reset
"""

import json
import sys
import textwrap

import database as db


DIVIDER = "=" * 60


def clear_line():
    print()


def print_header(title):
    print(DIVIDER)
    print(title.center(60))
    print(DIVIDER)


def choose_from_list(prompt, items, display_func):
    """Generic numbered-menu chooser. Returns the chosen item."""
    for idx, item in enumerate(items, start=1):
        print(f"  {idx}. {display_func(item)}")
    while True:
        choice = input(f"\n{prompt} (1-{len(items)}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(items):
            return items[int(choice) - 1]
        print("Invalid choice, please try again.")


def choose_difficulty():
    options = ["easy", "medium", "hard", "mixed"]
    print("\nChoose a difficulty:")
    for idx, opt in enumerate(options, start=1):
        print(f"  {idx}. {opt.capitalize()}")
    while True:
        choice = input(f"Enter choice (1-{len(options)}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return options[int(choice) - 1]
        print("Invalid choice, please try again.")


def choose_num_questions(max_available):
    while True:
        raw = input(
            f"How many questions would you like to answer? (1-{max_available}): "
        ).strip()
        if raw.isdigit() and 1 <= int(raw) <= max_available:
            return int(raw)
        print(f"Please enter a number between 1 and {max_available}.")


def ask_question(index, total, question_row):
    options = json.loads(question_row["options"])
    letters = ["A", "B", "C", "D", "E", "F"][: len(options)]

    print(f"\nQuestion {index}/{total} [{question_row['difficulty'].upper()}]")
    print(textwrap.fill(question_row["question"], width=60))
    for letter, opt in zip(letters, options):
        print(f"   {letter}) {opt}")

    while True:
        answer = input("Your answer: ").strip().upper()
        if answer in letters:
            chosen_text = options[letters.index(answer)]
            break
        # allow typing the full answer text too
        matches = [o for o in options if o.lower() == answer.lower()]
        if matches:
            chosen_text = matches[0]
            break
        print(f"Please enter one of: {', '.join(letters)}")

    is_correct = chosen_text.strip().lower() == question_row["answer"].strip().lower()
    if is_correct:
        print("Correct!")
    else:
        print(f"Incorrect. The correct answer was: {question_row['answer']}")
    return is_correct


def grade_for_percentage(pct):
    if pct >= 90:
        return "A"
    elif pct >= 80:
        return "B"
    elif pct >= 70:
        return "C"
    elif pct >= 60:
        return "D"
    return "F"


def run_quiz(conn, player_name):
    categories = db.get_categories(conn)
    if not categories:
        print("No categories found in the database. Exiting.")
        return

    category = choose_from_list("Choose a category", categories, lambda c: c["name"])
    difficulty = choose_difficulty()

    questions = db.get_questions(conn, category["id"], difficulty)
    if not questions:
        print("No questions found for that combination. Try again.")
        return

    num_questions = choose_num_questions(len(questions))
    questions = questions[:num_questions]

    correct_count = 0
    points = 0
    max_points = 0

    print_header(f"{category['name']} Quiz — {difficulty.capitalize()}")

    for i, q in enumerate(questions, start=1):
        earned = db.DIFFICULTY_POINTS[q["difficulty"]]
        max_points += earned
        if ask_question(i, len(questions), q):
            correct_count += 1
            points += earned

    percentage = round((points / max_points) * 100, 1) if max_points else 0.0
    grade = grade_for_percentage(percentage)

    print_header("Quiz Complete!")
    print(f"Player:        {player_name}")
    print(f"Category:      {category['name']}")
    print(f"Correct:       {correct_count}/{len(questions)}")
    print(f"Points:        {points}/{max_points}")
    print(f"Percentage:    {percentage}%")
    print(f"Grade:         {grade}")

    db.save_score(
        conn, player_name, category["name"], correct_count, len(questions), points, max_points
    )
    print("\nScore saved to leaderboard!")


def show_leaderboard(conn):
    print_header("Leaderboard — Top 10")
    rows = db.get_leaderboard(conn)
    if not rows:
        print("No scores recorded yet. Play a quiz first!")
        return
    print(f"{'#':<3}{'Player':<15}{'Category':<15}{'Points':<10}{'%':<8}{'When'}")
    for i, row in enumerate(rows, start=1):
        print(
            f"{i:<3}{row['player_name']:<15}{row['category_name']:<15}"
            f"{str(row['points']) + '/' + str(row['max_points']):<10}"
            f"{row['percentage']:<8}{row['played_at']}"
        )


def main_menu(conn, player_name):
    while True:
        print_header("QUIZ GAME MAIN MENU")
        print("  1. Start a new quiz")
        print("  2. View leaderboard")
        print("  3. Quit")
        choice = input("\nEnter choice (1-3): ").strip()

        if choice == "1":
            run_quiz(conn, player_name)
        elif choice == "2":
            show_leaderboard(conn)
        elif choice == "3":
            print(f"\nThanks for playing, {player_name}! Goodbye.")
            break
        else:
            print("Invalid choice, please try again.")


def main():
    reset = "--reset" in sys.argv
    conn = db.init_db(reset=reset)

    print_header("WELCOME TO THE QUIZ GAME")
    player_name = input("Enter your name: ").strip() or "Player"

    try:
        main_menu(conn, player_name)
    except KeyboardInterrupt:
        print("\n\nGoodbye!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
