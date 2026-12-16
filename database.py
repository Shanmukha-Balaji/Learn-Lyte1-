
import sqlite3
from datetime import date

DATABASE = "learnlyt.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    with get_db() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                notes TEXT,
                question TEXT,
                answer TEXT,
                created_at TEXT NOT NULL,
                next_review TEXT NOT NULL,
                last_score INTEGER,
                review_count INTEGER DEFAULT 0
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS review_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id INTEGER NOT NULL,
                score INTEGER NOT NULL,
                reviewed_at TEXT NOT NULL,
                next_review TEXT NOT NULL,
                FOREIGN KEY(topic_id)
                REFERENCES topics(id) ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY CHECK(id=1),
                daily_goal INTEGER NOT NULL DEFAULT 3
            )
        """)

        conn.execute("""
            INSERT OR IGNORE INTO settings (id, daily_goal)
            VALUES (1, 3)
        """)


def add_topic(title, notes, question, answer):
    today = date.today().isoformat()

    with get_db() as conn:
        conn.execute("""
            INSERT INTO topics
            (title, notes, question, answer, created_at, next_review)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, notes, question, answer, today, today))


def get_topics():
    with get_db() as conn:
        return conn.execute("""
            SELECT * FROM topics ORDER BY id DESC
        """).fetchall()


def get_topic(topic_id):
    with get_db() as conn:
        return conn.execute("""
            SELECT * FROM topics WHERE id=?
        """, (topic_id,)).fetchone()


def update_topic(topic_id, title, notes, question, answer):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE topics
            SET title=?, notes=?, question=?, answer=?
            WHERE id=?
        """, (title, notes, question, answer, topic_id))

        return cursor.rowcount > 0


def delete_topic(topic_id):
    with get_db() as conn:
        cursor = conn.execute("""
            DELETE FROM topics WHERE id=?
        """, (topic_id,))

        return cursor.rowcount > 0


def save_review(topic_id, score, next_review):
    today = date.today().isoformat()

    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE topics
            SET last_score=?,
                review_count=review_count+1,
                next_review=?
            WHERE id=?
        """, (score, next_review, topic_id))

        if cursor.rowcount == 0:
            return False

        conn.execute("""
            INSERT INTO review_history
            (topic_id, score, reviewed_at, next_review)
            VALUES (?, ?, ?, ?)
        """, (topic_id, score, today, next_review))

        return True


def get_history():
    with get_db() as conn:
        return conn.execute("""
            SELECT review_history.*, topics.title
            FROM review_history
            JOIN topics ON topics.id=review_history.topic_id
            ORDER BY review_history.id DESC
        """).fetchall()


def get_dashboard():
    today = date.today().isoformat()

    with get_db() as conn:

        total = conn.execute("""
            SELECT COUNT(*) FROM topics
        """).fetchone()[0]

        due = conn.execute("""
            SELECT COUNT(*) FROM topics
            WHERE next_review <= ?
        """, (today,)).fetchone()[0]

        reviewed = conn.execute("""
            SELECT COUNT(*) FROM topics
            WHERE review_count > 0
        """).fetchone()[0]

        average = conn.execute("""
            SELECT AVG(score) FROM review_history
        """).fetchone()[0]

        today_count = conn.execute("""
            SELECT COUNT(*) FROM review_history
            WHERE reviewed_at=?
        """, (today,)).fetchone()[0]

        goal = conn.execute("""
            SELECT daily_goal FROM settings WHERE id=1
        """).fetchone()[0]

        upcoming = conn.execute("""
            SELECT COUNT(*) FROM topics
            WHERE next_review > ?
            AND next_review <= date(?, '+7 days')
        """, (today, today)).fetchone()[0]

    return {
        "total": total,
        "due": due,
        "reviewed": reviewed,
        "average": round(average, 1) if average is not None else 0,
        "today_count": today_count,
        "goal": goal,
        "upcoming": upcoming,
        "progress": round(reviewed / total * 100) if total else 0
    }


def get_score_data():
    with get_db() as conn:
        return conn.execute("""
            SELECT reviewed_at, AVG(score) AS average
            FROM review_history
            GROUP BY reviewed_at
            ORDER BY reviewed_at
        """).fetchall()


def update_goal(goal):
    with get_db() as conn:
        conn.execute("""
            UPDATE settings SET daily_goal=? WHERE id=1
        """, (goal,))
