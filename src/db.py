import os
from dotenv import load_dotenv
import mysql.connector

load_dotenv()

def get_connection():
    """Create and return a new connection to the local MySQL database. """
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME", "gfm_system"),
    )

def fetch_all(query, params=None):
    """Run a SELECT query and return rows as a list of dictionaries."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

def execute_query(query, params=None):
    """Run an INSERT, UPDATE, or DELETE query and comit the change."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, params or ())
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()

def get_students():
    """Return all students ordered by roll number."""
    return fetch_all("SELECT roll_no, name, gfm_id FROM students ORDER BY roll_no")


def get_subjects():
    """Return all subjects ordered alphabetically."""
    return fetch_all("SELECT subject_id, subject_name, total_lectures FROM subjects ORDER BY subject_name")


def add_subject(subject_name, total_lectures=0):
    """Add a new subject to the subjects table."""
    query = "INSERT INTO subjects (subject_name, total_lectures) VALUES (%s, %s)"
    return execute_query(query, (subject_name.strip(), total_lectures))


def mark_attendance(roll_no, subject_id, att_date, status):
    """Insert an attendance record, or update the status if already marked for that date."""
    query = """
        INSERT INTO attendance (roll_no, subject_id, att_date, status)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE status = VALUES(status)
    """
    return execute_query(query, (roll_no, subject_id, att_date, status))

def get_attendance_summary(subject_id):
    """Calculate present count, total logged lectures, and attendance % per student for a subject."""
    query = """
        SELECT
            s.roll_no,
            s.name,
            COALESCE(SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END), 0) AS present_days,
            COUNT(a.att_id) AS total_days,
            ROUND(
                COALESCE(SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END), 0) * 100.0
                / NULLIF(COUNT(a.att_id), 0),
                1
            ) AS attendance_pct
        FROM students s
        LEFT JOIN attendance a
            ON s.roll_no = a.roll_no AND a.subject_id = %s
        GROUP BY s.roll_no, s.name
        ORDER BY s.roll_no
    """
    return fetch_all(query, (subject_id,))

def add_assignment(roll_no, subject_id, title, status="Pending", marks=0):
    """Add a new assignment record for a student."""
    query = """
        INSERT INTO assignments (roll_no, subject_id, title, status, marks)
        VALUES (%s, %s, %s, %s, %s)
    """
    return execute_query(query, (roll_no, subject_id, title.strip(), status, marks))


def get_assignments(subject_id=None):
    """Fetch assignments with student and subject names, optionally filtered by subject."""
    base_query = """
        SELECT
            a.assign_id,
            a.roll_no,
            st.name AS student_name,
            sub.subject_name,
            a.title,
            a.status,
            a.marks
        FROM assignments a
        JOIN students st ON a.roll_no = st.roll_no
        JOIN subjects sub ON a.subject_id = sub.subject_id
    """
    if subject_id:
        return fetch_all(base_query + " WHERE a.subject_id = %s ORDER BY a.assign_id DESC", (subject_id,))
    return fetch_all(base_query + " ORDER BY a.assign_id DESC")


def update_assignment(assign_id, status, marks):
    """Update an existing assignment's status and marks."""
    query = """
        UPDATE assignments
        SET status = %s, marks = %s
        WHERE assign_id = %s
    """
    return execute_query(query, (status, marks, assign_id))      
