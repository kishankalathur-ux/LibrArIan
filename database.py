
import sqlite3
from pathlib import Path

from models import StoryProfile, ReaderPreferences


# --------------------------------------------------
# DATABASE LOCATION
# --------------------------------------------------

DATABASE_PATH = Path(__file__).parent / "data" / "books.db"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def connect():

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

def initialize_database():

    with connect() as connection:

        # Books
        connection.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT,
                profile TEXT NOT NULL,
                rating REAL,
                UNIQUE(title, author)
            )
        """)

        # Readers
        connection.execute("""
            CREATE TABLE IF NOT EXISTS readers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE
            )
        """)

        # Ratings
        connection.execute("""
            CREATE TABLE IF NOT EXISTS ratings (
                reader_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                rating REAL NOT NULL
                    CHECK(rating >= 1 AND rating <= 5),

                PRIMARY KEY(reader_id, book_id),

                FOREIGN KEY(reader_id)
                    REFERENCES readers(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE
            )
        """)

        # Preferences
        connection.execute("""
            CREATE TABLE IF NOT EXISTS preferences (
                reader_id INTEGER PRIMARY KEY,
                preferences_json TEXT NOT NULL,

                FOREIGN KEY(reader_id)
                    REFERENCES readers(id)
                    ON DELETE CASCADE
            )
        """)

        # Friend connections
        connection.execute("""
            CREATE TABLE IF NOT EXISTS friendships (
                requester_id INTEGER NOT NULL,
                receiver_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'accepted')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY(requester_id, receiver_id),

                FOREIGN KEY(requester_id)
                    REFERENCES readers(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(receiver_id)
                    REFERENCES readers(id)
                    ON DELETE CASCADE
            )
        """)

        # Reader presence
        connection.execute("""
            CREATE TABLE IF NOT EXISTS reader_presence (
                reader_id INTEGER PRIMARY KEY,
                last_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(reader_id)
                    REFERENCES readers(id)
                    ON DELETE CASCADE
            )
        """)

        # Direct messages
        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                receiver_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                read_at TEXT,

                FOREIGN KEY(sender_id)
                    REFERENCES readers(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(receiver_id)
                    REFERENCES readers(id)
                    ON DELETE CASCADE
            )
        """)


# --------------------------------------------------
# READER FUNCTIONS
# --------------------------------------------------

def create_reader(username):

    username = username.strip()

    if not username:
        raise ValueError("Username cannot be empty")

    with connect() as connection:

        cursor = connection.execute("""
            INSERT INTO readers (username)
            VALUES (?)
        """, (username,))

        return cursor.lastrowid


def get_reader_by_username(username):

    with connect() as connection:

        cursor = connection.execute("""
            SELECT * FROM readers
            WHERE username = ?
        """, (username.strip(),))

        row = cursor.fetchone()

        return dict(row) if row else None


def get_reader(reader_id):

    with connect() as connection:

        cursor = connection.execute("""
            SELECT * FROM readers
            WHERE id = ?
        """, (reader_id,))

        row = cursor.fetchone()

        return dict(row) if row else None


def get_readers():

    with connect() as connection:

        cursor = connection.execute("""
            SELECT * FROM readers
            ORDER BY username
        """)

        return [dict(row) for row in cursor.fetchall()]


def delete_reader(reader_id):

    with connect() as connection:

        cursor = connection.execute("""
            DELETE FROM readers
            WHERE id = ?
        """, (reader_id,))

        return cursor.rowcount > 0


# --------------------------------------------------
# BOOK FUNCTIONS
# --------------------------------------------------

def add_book(book: StoryProfile):

    with connect() as connection:

        cursor = connection.execute("""
            INSERT INTO books (
                title,
                author,
                profile,
                rating
            )

            VALUES (?, ?, ?, ?)

            ON CONFLICT(title, author)
            DO UPDATE SET
                profile = excluded.profile
        """, (
            book.title,
            book.author,
            book.model_dump_json(),
            None
        ))

        return cursor.lastrowid


def get_all_books():

    with connect() as connection:

        cursor = connection.execute("""
            SELECT * FROM books
            ORDER BY title
        """)

        return [dict(row) for row in cursor.fetchall()]


def get_book(book_id):

    with connect() as connection:

        cursor = connection.execute("""
            SELECT * FROM books
            WHERE id = ?
        """, (book_id,))

        row = cursor.fetchone()

        return dict(row) if row else None


def delete_book(book_id):

    with connect() as connection:

        cursor = connection.execute("""
            DELETE FROM books
            WHERE id = ?
        """, (book_id,))

        return cursor.rowcount > 0


# --------------------------------------------------
# RATING FUNCTIONS
# --------------------------------------------------

def add_rating(reader_id, book_id, rating):

    rating = float(rating)

    if not 1 <= rating <= 5:
        raise ValueError("Rating must be between 1 and 5")

    with connect() as connection:

        connection.execute("""
            INSERT INTO ratings (
                reader_id,
                book_id,
                rating
            )

            VALUES (?, ?, ?)

            ON CONFLICT(reader_id, book_id)
            DO UPDATE SET
                rating = excluded.rating
        """, (
            reader_id,
            book_id,
            rating
        ))


def get_reader_ratings(reader_id):

    with connect() as connection:

        cursor = connection.execute("""
            SELECT
                books.id AS book_id,
                books.title,
                books.author,
                books.profile,
                ratings.rating

            FROM ratings

            JOIN books
                ON books.id = ratings.book_id

            WHERE ratings.reader_id = ?

            ORDER BY books.title
        """, (reader_id,))

        return [dict(row) for row in cursor.fetchall()]


def delete_rating(reader_id, book_id):

    with connect() as connection:

        cursor = connection.execute("""
            DELETE FROM ratings
            WHERE reader_id = ?
            AND book_id = ?
        """, (reader_id, book_id))

        return cursor.rowcount > 0


# --------------------------------------------------
# PREFERENCE FUNCTIONS
# --------------------------------------------------

def save_preferences(reader_id, preferences):

    if isinstance(preferences, dict):
        preferences = ReaderPreferences(**preferences)

    preferences_json = preferences.model_dump_json()

    with connect() as connection:

        connection.execute("""
            INSERT INTO preferences (
                reader_id,
                preferences_json
            )

            VALUES (?, ?)

            ON CONFLICT(reader_id)
            DO UPDATE SET
                preferences_json = excluded.preferences_json
        """, (
            reader_id,
            preferences_json
        ))


def get_preferences(reader_id):

    with connect() as connection:

        cursor = connection.execute("""
            SELECT preferences_json
            FROM preferences
            WHERE reader_id = ?
        """, (reader_id,))

        row = cursor.fetchone()

        if row is None:
            return None

        return ReaderPreferences.model_validate_json(
            row["preferences_json"]
        )


# --------------------------------------------------
# READER STATISTICS
# --------------------------------------------------

def get_reader_statistics(reader_id):

    with connect() as connection:

        cursor = connection.execute("""
            SELECT
                COUNT(*) AS books_rated,
                AVG(rating) AS average_rating

            FROM ratings

            WHERE reader_id = ?
        """, (reader_id,))

        row = cursor.fetchone()

        return {
            "books_rated": row["books_rated"],
            "average_rating": row["average_rating"] or 0.0
        }


# --------------------------------------------------
# FRIEND AND MESSAGE FUNCTIONS
# --------------------------------------------------

def update_presence(reader_id):
    with connect() as connection:
        connection.execute("""
            INSERT INTO reader_presence (reader_id, last_seen)
            VALUES (?, CURRENT_TIMESTAMP)
            ON CONFLICT(reader_id)
            DO UPDATE SET last_seen = CURRENT_TIMESTAMP
        """, (reader_id,))


def send_friend_request(requester_id, receiver_id):
    if requester_id == receiver_id:
        raise ValueError("You cannot add yourself")

    with connect() as connection:
        existing = connection.execute("""
            SELECT requester_id, receiver_id, status
            FROM friendships
            WHERE (requester_id = ? AND receiver_id = ?)
               OR (requester_id = ? AND receiver_id = ?)
        """, (requester_id, receiver_id, receiver_id, requester_id)).fetchone()

        if existing:
            if existing["status"] == "accepted":
                return False
            if existing["requester_id"] == requester_id:
                return False

            connection.execute("""
                UPDATE friendships
                SET status = 'accepted'
                WHERE requester_id = ? AND receiver_id = ?
            """, (existing["requester_id"], existing["receiver_id"]))
            return True

        connection.execute("""
            INSERT INTO friendships (requester_id, receiver_id, status)
            VALUES (?, ?, 'pending')
        """, (requester_id, receiver_id))
        return True


def accept_friend_request(reader_id, requester_id):
    with connect() as connection:
        cursor = connection.execute("""
            UPDATE friendships
            SET status = 'accepted'
            WHERE requester_id = ? AND receiver_id = ? AND status = 'pending'
        """, (requester_id, reader_id))
        return cursor.rowcount > 0


def remove_friend(reader_id, other_id):
    with connect() as connection:
        cursor = connection.execute("""
            DELETE FROM friendships
            WHERE (requester_id = ? AND receiver_id = ?)
               OR (requester_id = ? AND receiver_id = ?)
        """, (reader_id, other_id, other_id, reader_id))
        return cursor.rowcount > 0


def get_friendships(reader_id):
    with connect() as connection:
        rows = connection.execute("""
            SELECT
                r.id,
                r.username,
                f.status,
                f.requester_id,
                f.receiver_id,
                p.last_seen,
                CASE WHEN p.last_seen >= datetime('now', '-5 minutes')
                    THEN 1 ELSE 0
                END AS online
            FROM friendships f
            JOIN readers r
                ON r.id = CASE
                    WHEN f.requester_id = ? THEN f.receiver_id
                    ELSE f.requester_id
                END
            LEFT JOIN reader_presence p ON p.reader_id = r.id
            WHERE f.requester_id = ? OR f.receiver_id = ?
            ORDER BY r.username
        """, (reader_id, reader_id, reader_id)).fetchall()
        return [dict(row) for row in rows]


def are_friends(reader_id, other_id):
    with connect() as connection:
        row = connection.execute("""
            SELECT 1
            FROM friendships
            WHERE status = 'accepted'
              AND ((requester_id = ? AND receiver_id = ?)
                OR (requester_id = ? AND receiver_id = ?))
        """, (reader_id, other_id, other_id, reader_id)).fetchone()
        return row is not None


def send_message(sender_id, receiver_id, message):
    message = message.strip()
    if not message:
        raise ValueError("Message cannot be empty")

    if not are_friends(sender_id, receiver_id):
        raise ValueError("You can only chat with friends")

    with connect() as connection:
        cursor = connection.execute("""
            INSERT INTO messages (sender_id, receiver_id, message)
            VALUES (?, ?, ?)
        """, (sender_id, receiver_id, message))
        return cursor.lastrowid


def get_conversation(reader_id, other_id):
    if not are_friends(reader_id, other_id):
        return []

    with connect() as connection:
        connection.execute("""
            UPDATE messages
            SET read_at = CURRENT_TIMESTAMP
            WHERE sender_id = ? AND receiver_id = ? AND read_at IS NULL
        """, (other_id, reader_id))

        rows = connection.execute("""
            SELECT
                id,
                sender_id,
                receiver_id,
                message,
                created_at,
                read_at
            FROM messages
            WHERE (sender_id = ? AND receiver_id = ?)
               OR (sender_id = ? AND receiver_id = ?)
            ORDER BY created_at ASC, id ASC
        """, (reader_id, other_id, other_id, reader_id)).fetchall()
        return [dict(row) for row in rows]


def get_unread_message_count(reader_id):
    with connect() as connection:
        row = connection.execute("""
            SELECT COUNT(*) AS unread_count
            FROM messages
            WHERE receiver_id = ? AND read_at IS NULL
        """, (reader_id,)).fetchone()
        return row["unread_count"]
