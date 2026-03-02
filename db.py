# db.py
import sqlite3
from sqlite3 import Error

DB_FILE = "student_marks.db"


def create_connection():
    """Create a database connection to SQLite database"""
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        # Optional but recommended: enforce foreign keys
        conn.execute("PRAGMA foreign_keys = ON")
    except Error as e:
        print(f"Error connecting to database: {e}")
    return conn


def init_db():
    """Initialize the database with required tables"""
    conn = create_connection()
    cursor = conn.cursor()

    # ---------------- Sessions ----------------
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        created_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # ---------------- Schools ----------------
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS schools (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        country TEXT,
        state TEXT,
        district TEXT,
        center_no TEXT,
        school_name TEXT NOT NULL,
        principal_name TEXT,
        address_line1 TEXT,
        address_line2 TEXT,
        address_line3 TEXT,
        mobile_number TEXT,
        alt_mobile_number TEXT,
        practical_examiner1 TEXT,
        practical_examiner2 TEXT,
        practical_examiner3 TEXT,
        forms_submitted_on DATE,
        p_exam_complete_on DATE,
        practical_no_submitted_on DATE,
        theory_paper_delivered_on DATE,
        answer_paper_received_on DATE,
        result_delivered_on DATE,
        certificate_marksheet_delivered_on DATE,
        marksheet_completed_on DATE,
        certificate_completed_on DATE,
        marksheet_written_by TEXT,
        certificate_written_by TEXT,
        FOREIGN KEY (session_id) REFERENCES sessions(id)
    )
    """)

    # ---------------- Students (NO gender validation) ----------------
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        school_id INTEGER NOT NULL,
        roll_no TEXT,
        student_name TEXT NOT NULL,
        father_name TEXT,
        gender TEXT,                  -- ❌ NO CHECK constraint
        dob DATE,
        educational_year TEXT,
        degree TEXT,
        subject TEXT,
        subject_brief TEXT,
        UNIQUE(session_id, school_id, roll_no),
        FOREIGN KEY (session_id) REFERENCES sessions(id),
        FOREIGN KEY (school_id) REFERENCES schools(id)
    )
    """)

    # ---------------- Marks ----------------
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        subject TEXT,
        subject_brief TEXT,
        theory1 REAL,
        theory2 REAL,
        practical REAL,
        total REAL,
        division TEXT,
        remarks TEXT,
        FOREIGN KEY (session_id) REFERENCES sessions(id),
        FOREIGN KEY (student_id) REFERENCES students(id)
    )
    """)

    # ---------------- Index for performance ----------------
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_marks_student_session
    ON marks(student_id, session_id)
    """)

    conn.commit()
    conn.close()
