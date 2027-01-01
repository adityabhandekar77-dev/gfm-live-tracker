import hashlib
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Open a connection to the local MySQL database using .env credentials."""
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "gfm_system"),
    )


def fetch_all(query, params=None):
    """Run a SELECT query and return rows as a list of dicts."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def execute_query(query, params=None):
    """Run an INSERT, UPDATE, or DELETE query and commit."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, params or ())
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()


# --- Teachers & Auth ---

def get_teachers():
    """Fetch all GFMs (excluding password hashes)."""
    query = """
        SELECT gfm_id, name, subject_name, total_lectures
        FROM teachers
        ORDER BY gfm_id
    """
    return fetch_all(query)


def verify_teacher(gfm_id, password):
    """Check if the entered password matches the teacher's SHA-256 hash."""
    entered_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
    rows = fetch_all(
        "SELECT gfm_id FROM teachers WHERE gfm_id = %s AND password_hash = %s",
        (gfm_id, entered_hash),
    )
    return len(rows) == 1


def update_teacher_lectures(gfm_id, total_lectures):
    """Update total_lectures conducted by a GFM."""
    query = "UPDATE teachers SET total_lectures = %s WHERE gfm_id = %s"
    return execute_query(query, (total_lectures, gfm_id))


# --- Students ---

def get_students_by_gfm(gfm_id):
    """Fetch the 10 students assigned to a specific GFM."""
    query = """
        SELECT roll_no, name
        FROM students
        WHERE gfm_id = %s
        ORDER BY roll_no
    """
    return fetch_all(query, (gfm_id,))


# --- Attendance ---

def mark_attendance(roll_no, gfm_id, att_date, status):
    """Insert or update a student's attendance for a given GFM and date."""
    query = """
        INSERT INTO attendance (roll_no, gfm_id, att_date, status)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE status = VALUES(status)
    """
    return execute_query(query, (roll_no, gfm_id, att_date, status))


def get_attendance_summary(gfm_id):
    """Calculate attendance % for each student in a GFM's group."""
    query = """
        SELECT
            st.roll_no,
            st.name,
            COUNT(a.att_id) AS logged_lectures,
            COALESCE(SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END), 0) AS present_count,
            ROUND(
                100.0 * COALESCE(SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END), 0)
                / NULLIF(COUNT(a.att_id), 0),
                1
            ) AS attendance_pct
        FROM students st
        LEFT JOIN attendance a
            ON st.roll_no = a.roll_no AND a.gfm_id = %s
        WHERE st.gfm_id = %s
        GROUP BY st.roll_no, st.name
        ORDER BY st.roll_no
    """
    return fetch_all(query, (gfm_id, gfm_id))


# --- Assignments ---

def create_assignment_for_all(gfm_id, title, assigned_date, due_date):
    """Create an assignment once and assign it as Pending to all students in the GFM group."""
    query = """
        INSERT INTO assignments (roll_no, gfm_id, title, assigned_date, due_date, status, marks)
        SELECT roll_no, gfm_id, %s, %s, %s, 'Pending', 0
        FROM students
        WHERE gfm_id = %s
    """
    return execute_query(query, (title.strip(), assigned_date, due_date, gfm_id))


def get_assignments(gfm_id):
    """Fetch all assignments for a GFM's group including dates."""
    query = """
        SELECT
            a.assign_id,
            a.roll_no,
            st.name AS student_name,
            a.title,
            a.assigned_date,
            a.due_date,
            a.status,
            a.marks
        FROM assignments a
        JOIN students st ON a.roll_no = st.roll_no
        WHERE a.gfm_id = %s
        ORDER BY a.due_date DESC, a.assign_id DESC
    """
    return fetch_all(query, (gfm_id,))

def update_assignment(assign_id, status, marks):
    """Update an existing assignment's status and marks."""
    query = "UPDATE assignments SET status = %s, marks = %s WHERE assign_id = %s"
    return execute_query(query, (status, marks, assign_id))


def get_assignment_summary(gfm_id):
    """Count Submitted vs. Pending assignments for a GFM."""
    query = """
        SELECT
            COALESCE(SUM(CASE WHEN status = 'Submitted' THEN 1 ELSE 0 END), 0) AS Submitted,
            COALESCE(SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END), 0) AS Pending
        FROM assignments
        WHERE gfm_id = %s
    """
    rows = fetch_all(query, (gfm_id,))
    return rows[0] if rows else {"Submitted": 0, "Pending": 0}


# --- Exams ---

def save_exam_marks(roll_no, gfm_id, exam_type, marks_scored, max_marks):
    """Insert or update exam marks for a student."""
    query = """
        INSERT INTO exams (roll_no, gfm_id, exam_type, marks_scored, max_marks)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            marks_scored = VALUES(marks_scored),
            max_marks = VALUES(max_marks)
    """
    return execute_query(query, (roll_no, gfm_id, exam_type.strip(), marks_scored, max_marks))


def get_exams(gfm_id):
    """Fetch all exam records for a GFM's group."""
    query = """
        SELECT
            e.exam_id,
            e.roll_no,
            st.name AS student_name,
            e.exam_type,
            e.marks_scored,
            e.max_marks,
            ROUND(100.0 * e.marks_scored / e.max_marks, 1) AS percentage
        FROM exams e
        JOIN students st ON e.roll_no = st.roll_no
        WHERE e.gfm_id = %s
        ORDER BY e.exam_type, e.roll_no
    """
    return fetch_all(query, (gfm_id,))