import sqlite3
import json
from datetime import datetime
from contextlib import closing
from contextvars import ContextVar
from pathlib import Path

# ==========================================
# DATABASE LOCATION
# ==========================================

DB_PATH = Path(__file__).resolve().parent / "placements.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

# Set in demo mode so each visitor uses a separate database file
active_db = ContextVar("active_db", default=None)


def get_connection():
    conn = sqlite3.connect(active_db.get() or DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def execute_query(query, values=()):
    """Run a query that changes data. The connection closes even on error."""
    with closing(get_connection()) as conn:
        with conn:  # commits on success, rolls back on error
            conn.execute(query, values)


def fetch_all(query):
    """Run a SELECT query and return all rows."""
    with closing(get_connection()) as conn:
        return conn.execute(query).fetchall()


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_table():

    # Applications table
    execute_query("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            location TEXT,
            job_type TEXT,
            application_date TEXT,
            deadline TEXT,
            package TEXT,
            job_link TEXT,
            status TEXT
        )
    """)

    # Interviews table
    execute_query("""
        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER NOT NULL,
            interview_round TEXT NOT NULL,
            interview_date TEXT NOT NULL,
            interview_time TEXT,
            interview_mode TEXT,
            status TEXT,
            notes TEXT,
            FOREIGN KEY (application_id)
                REFERENCES applications(id)
                ON DELETE CASCADE
        )
    """)
    
    # Reminders table
    execute_query("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER NOT NULL,
            reminder_date TEXT NOT NULL,
            reminder_type TEXT,
            message TEXT,
            is_completed INTEGER DEFAULT 0,
            FOREIGN KEY (application_id)
                REFERENCES applications(id)
                ON DELETE CASCADE
        )
    """)
    
        # Preparation Topics table
    execute_query("""
        CREATE TABLE IF NOT EXISTS preparation_topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            topic TEXT NOT NULL,
            priority TEXT DEFAULT 'Medium',
            status TEXT DEFAULT 'Pending',
            notes TEXT
        )
    """)

    # Preparation Notes table
    execute_query("""
        CREATE TABLE IF NOT EXISTS preparation_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT,
            company TEXT,
            content TEXT,
            resource_link TEXT
        )
    """)
    
    # Deleted Items table - stores records for Undo Delete
    execute_query("""
        CREATE TABLE IF NOT EXISTS deleted_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_type TEXT NOT NULL,
            item_data TEXT NOT NULL,
            deleted_at TEXT NOT NULL
        )
    """)


# ==========================================
# ADD APPLICATION
# ==========================================

def add_application(
    company, role, location, job_type,
    application_date, deadline, package,
    job_link, status
):

    execute_query("""
        INSERT INTO applications (
            company, role, location, job_type,
            application_date, deadline, package,
            job_link, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        company, role, location, job_type,
        application_date, deadline, package,
        job_link, status
    ))


# ==========================================
# GET ALL APPLICATIONS
# ==========================================

def get_applications():
    return fetch_all("SELECT * FROM applications ORDER BY id")


# ==========================================
# UPDATE APPLICATION
# ==========================================

def update_application(
    app_id, company, role, location,
    job_type, application_date, deadline,
    package, job_link, status
):

    execute_query("""
        UPDATE applications
        SET company=?, role=?, location=?, job_type=?,
            application_date=?, deadline=?, package=?,
            job_link=?, status=?
        WHERE id=?
    """, (
        company, role, location, job_type,
        application_date, deadline, package,
        job_link, status, app_id
    ))


# ==========================================
# DELETE APPLICATION
# ==========================================

def delete_application(app_id):
    conn = get_connection()

    try:
        with conn:
            cursor = conn.cursor()

            # Get application details
            cursor.execute(
                "SELECT * FROM applications WHERE id=?",
                (app_id,)
            )
            application = cursor.fetchone()

            if not application:
                return

            # Get linked interviews
            cursor.execute(
                "SELECT * FROM interviews WHERE application_id=?",
                (app_id,)
            )
            interviews = cursor.fetchall()

            # Get linked reminders
            cursor.execute(
                "SELECT * FROM reminders WHERE application_id=?",
                (app_id,)
            )
            reminders = cursor.fetchall()

            # Save everything before deletion
            cursor.execute("""
                INSERT INTO deleted_items
                (item_type, item_data, deleted_at)
                VALUES (?, ?, ?)
            """, (
                "application",
                json.dumps({
                    "application": application,
                    "interviews": interviews,
                    "reminders": reminders
                }),
                datetime.now().isoformat()
            ))

            # Delete application (linked records cascade)
            cursor.execute(
                "DELETE FROM applications WHERE id=?",
                (app_id,)
            )

    finally:
        conn.close()


# ==========================================
# ADD INTERVIEW
# ==========================================

def add_interview(
    application_id, interview_round, interview_date,
    interview_time, interview_mode, status, notes
):

    execute_query("""
        INSERT INTO interviews (
            application_id, interview_round, interview_date,
            interview_time, interview_mode, status, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        application_id, interview_round, interview_date,
        interview_time, interview_mode, status, notes
    ))


# ==========================================
# GET ALL INTERVIEWS
# ==========================================

def get_interviews():
    return fetch_all("""
        SELECT
            interviews.id,
            applications.company,
            applications.role,
            interviews.interview_round,
            interviews.interview_date,
            interviews.interview_time,
            interviews.interview_mode,
            interviews.status,
            interviews.notes,
            interviews.application_id
        FROM interviews
        INNER JOIN applications
        ON interviews.application_id = applications.id
        ORDER BY interviews.interview_date, interviews.interview_time
    """)


# ==========================================
# UPDATE INTERVIEW
# ==========================================

def update_interview(
    interview_id, application_id, interview_round,
    interview_date, interview_time, interview_mode,
    status, notes
):

    execute_query("""
        UPDATE interviews
        SET application_id=?, interview_round=?, interview_date=?,
            interview_time=?, interview_mode=?, status=?, notes=?
        WHERE id=?
    """, (
        application_id, interview_round, interview_date,
        interview_time, interview_mode, status, notes,
        interview_id
    ))


# ==========================================
# DELETE INTERVIEW
# ==========================================

def delete_interview(interview_id):
    conn = get_connection()

    try:
        with conn:
            cursor = conn.cursor()

            cursor.execute(
                "SELECT * FROM interviews WHERE id=?",
                (interview_id,)
            )
            interview = cursor.fetchone()

            if not interview:
                return

            cursor.execute("""
                INSERT INTO deleted_items
                (item_type, item_data, deleted_at)
                VALUES (?, ?, ?)
            """, (
                "interview",
                json.dumps(interview),
                datetime.now().isoformat()
            ))

            cursor.execute(
                "DELETE FROM interviews WHERE id=?",
                (interview_id,)
            )

    finally:
        conn.close()
    
# ==========================================
# ADD REMINDER
# ==========================================

def add_reminder(
    application_id,
    reminder_date,
    reminder_type,
    message
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO reminders (
            application_id,
            reminder_date,
            reminder_type,
            message
        )
        VALUES (?, ?, ?, ?)
    """, (
        application_id,
        reminder_date,
        reminder_type,
        message
    ))

    conn.commit()
    conn.close()


# ==========================================
# GET ALL REMINDERS
# ==========================================

def get_reminders():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            reminders.id,
            applications.company,
            applications.role,
            reminders.reminder_date,
            reminders.reminder_type,
            reminders.message,
            reminders.is_completed,
            reminders.application_id
        FROM reminders
        INNER JOIN applications
        ON reminders.application_id = applications.id
        ORDER BY reminders.reminder_date ASC
    """)

    reminders = cursor.fetchall()

    conn.close()
    return reminders


# ==========================================
# COMPLETE REMINDER
# ==========================================

def complete_reminder(reminder_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE reminders
        SET is_completed = 1
        WHERE id = ?
    """, (reminder_id,))

    conn.commit()
    conn.close()


# ==========================================
# DELETE REMINDER
# ==========================================

def delete_reminder(reminder_id):
    with closing(get_connection()) as conn:
        with conn:  # backup and delete succeed or fail together
            reminder = conn.execute(
                "SELECT * FROM reminders WHERE id=?",
                (reminder_id,)
            ).fetchone()

            if not reminder:
                return

            conn.execute(
                """
                INSERT INTO deleted_items (item_type, item_data, deleted_at)
                VALUES (?, ?, ?)
                """,
                ("reminder", json.dumps(reminder), datetime.now().isoformat())
            )

            conn.execute("DELETE FROM reminders WHERE id=?", (reminder_id,))


# ==========================================
# PREPARATION TRACKER
# ==========================================

def add_preparation_topic(category, topic, priority, status, notes):
    execute_query("""
        INSERT INTO preparation_topics
        (category, topic, priority, status, notes)
        VALUES (?, ?, ?, ?, ?)
    """, (category, topic, priority, status, notes))


def get_preparation_topics():
    return fetch_all("""
        SELECT * FROM preparation_topics
        ORDER BY id DESC
    """)


def update_preparation_topic(topic_id, category, topic, priority, status, notes):
    execute_query("""
        UPDATE preparation_topics
        SET category=?, topic=?, priority=?, status=?, notes=?
        WHERE id=?
    """, (category, topic, priority, status, notes, topic_id))


def delete_preparation_topic(topic_id):
    conn = get_connection()

    try:
        with conn:
            cursor = conn.cursor()

            cursor.execute(
                "SELECT * FROM preparation_topics WHERE id=?",
                (topic_id,)
            )
            topic = cursor.fetchone()

            if not topic:
                return

            cursor.execute("""
                INSERT INTO deleted_items
                (item_type, item_data, deleted_at)
                VALUES (?, ?, ?)
            """, (
                "preparation_topic",
                json.dumps(topic),
                datetime.now().isoformat()
            ))

            cursor.execute(
                "DELETE FROM preparation_topics WHERE id=?",
                (topic_id,)
            )

    finally:
        conn.close()
    
# ==========================================
# NOTES & PREPARATION
# ==========================================

def add_preparation_note(title, category, company, content, resource_link):
    execute_query("""
        INSERT INTO preparation_notes
        (title, category, company, content, resource_link)
        VALUES (?, ?, ?, ?, ?)
    """, (title, category, company, content, resource_link))


def get_preparation_notes():
    return fetch_all("""
        SELECT * FROM preparation_notes
        ORDER BY id DESC
    """)


def update_preparation_note(note_id, title, category, company, content, resource_link):
    execute_query("""
        UPDATE preparation_notes
        SET title=?, category=?, company=?, content=?, resource_link=?
        WHERE id=?
    """, (title, category, company, content, resource_link, note_id))


def delete_preparation_note(note_id):
    conn = get_connection()

    try:
        with conn:
            cursor = conn.cursor()

            cursor.execute(
                "SELECT * FROM preparation_notes WHERE id=?",
                (note_id,)
            )
            note = cursor.fetchone()

            if not note:
                return

            cursor.execute("""
                INSERT INTO deleted_items
                (item_type, item_data, deleted_at)
                VALUES (?, ?, ?)
            """, (
                "preparation_note",
                json.dumps(note),
                datetime.now().isoformat()
            ))

            cursor.execute(
                "DELETE FROM preparation_notes WHERE id=?",
                (note_id,)
            )

    finally:
        conn.close()    
    
# ==========================================
# UNDO DELETE - COMMON FUNCTIONS
# ==========================================

def save_deleted_item(item_type, item_data):
    execute_query("""
        INSERT INTO deleted_items
        (item_type, item_data, deleted_at)
        VALUES (?, ?, ?)
    """, (
        item_type,
        json.dumps(item_data),
        datetime.now().isoformat()
    ))


def get_deleted_items():
    return fetch_all("""
        SELECT id, item_type, item_data, deleted_at
        FROM deleted_items
        ORDER BY id DESC
    """)


def undo_last_delete():
    conn = get_connection()

    try:
        with conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT id, item_type, item_data
                FROM deleted_items
                ORDER BY id DESC
                LIMIT 1
            """)

            deleted_item = cursor.fetchone()

            if not deleted_item:
                return None

            trash_id, item_type, item_data = deleted_item
            data = json.loads(item_data)

            if item_type == "application":
                cursor.execute("""
                    INSERT INTO applications
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, data["application"])

                for interview in data["interviews"]:
                    cursor.execute("""
                        INSERT INTO interviews
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, interview)

                for reminder in data["reminders"]:
                    cursor.execute("""
                        INSERT INTO reminders
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, reminder)

            elif item_type == "interview":
                cursor.execute("""
                    INSERT INTO interviews
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, data)

            elif item_type == "reminder":
                cursor.execute("""
                    INSERT INTO reminders
                    VALUES (?, ?, ?, ?, ?, ?)
                """, data)

            elif item_type == "preparation_topic":
                cursor.execute("""
                    INSERT INTO preparation_topics
                    VALUES (?, ?, ?, ?, ?, ?)
                """, data)

            elif item_type == "preparation_note":
                cursor.execute("""
                    INSERT INTO preparation_notes
                    VALUES (?, ?, ?, ?, ?, ?)
                """, data)

            else:
                return None

            cursor.execute(
                "DELETE FROM deleted_items WHERE id = ?",
                (trash_id,)
            )

            return item_type

    finally:
        conn.close()