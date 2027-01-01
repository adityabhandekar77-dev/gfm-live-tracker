from datetime import date, timedelta
import pandas as pd
import plotly.express as px
import streamlit as st

from src.db import (
    get_teachers,
    verify_teacher,
    update_teacher_lectures,
    get_students_by_gfm,
    mark_attendance,
    get_attendance_summary,
    create_assignment_for_all,
    get_assignments,
    update_assignment,
    get_assignment_summary,
    save_exam_marks,
    get_exams,
)

st.set_page_config(page_title="GFM Live Tracker", layout="wide")

# 1. Load all GFMs from MySQL
teachers = get_teachers()
if not teachers:
    st.error("No GFM teachers found in the database. Run sql/schema.sql first.")
    st.stop()

teacher_labels = {
    f"{t['name']} ({t['subject_name']})": t for t in teachers
}

# 2. Sidebar: Per-Teacher Login & Isolation
logged_in_teacher = None

with st.sidebar:
    st.header("Access Mode")
    mode = st.radio("Select Mode", ["Student (Read-Only)", "Teacher (Edit)"])

    if mode == "Teacher (Edit)":
        login_label = st.selectbox("Select Your Profile", list(teacher_labels.keys()))
        login_candidate = teacher_labels[login_label]
        entered_pass = st.text_input("Password", type="password")

        if entered_pass:
            if verify_teacher(login_candidate["gfm_id"], entered_pass):
                logged_in_teacher = login_candidate
                st.success(f"Logged in as {login_candidate['name']}")
            else:
                st.error("Incorrect password")

# 3. Main Header + GFM Category Switcher
st.title("GFM Live Tracking Dashboard")
st.caption("3-Tier Local App • MySQL (`gfm_system`) + Python + Streamlit")

selected_gfm_label = st.radio(
    "Select GFM Category",
    list(teacher_labels.keys()),
    horizontal=True,
)
current_gfm = teacher_labels[selected_gfm_label]
gfm_id = current_gfm["gfm_id"]

# Strict isolation: edit forms unlock ONLY for the logged-in teacher's own category
can_edit = (logged_in_teacher is not None) and (logged_in_teacher["gfm_id"] == gfm_id)

if logged_in_teacher and not can_edit:
    st.info(
        f"Viewing **{current_gfm['name']} ({current_gfm['subject_name']})** in Read-Only mode. "
        f"Switch to **{logged_in_teacher['name']}** to make edits."
    )

# Sidebar control: Update Total Lectures (only when editing own category)
if can_edit:
    with st.sidebar:
        st.divider()
        st.subheader(f"{current_gfm['subject_name']} Controls")
        with st.form("update_lectures_form", enter_to_submit=False):
            new_total = st.number_input(
                "Total Lectures Conducted",
                min_value=0,
                step=1,
                value=int(current_gfm["total_lectures"]),
            )
            if st.form_submit_button("Update Lectures"):
                update_teacher_lectures(gfm_id, int(new_total))
                st.success(f"Updated to {int(new_total)} lectures!")
                st.rerun()

# 4. Fetch live data scoped to the selected GFM
students = get_students_by_gfm(gfm_id)
att_summary = get_attendance_summary(gfm_id)
assignments = get_assignments(gfm_id)
asgn_summary = get_assignment_summary(gfm_id)
exams = get_exams(gfm_id)

student_map = {f"{s['roll_no']} - {s['name']}": s["roll_no"] for s in students}

# 5. Four Sub-Tabs for the Selected GFM
tab_overview, tab_attendance, tab_assignments, tab_exams = st.tabs(
    ["Overview", "Attendance", "Assignments", "Exams & Marks"]
)

# --- TAB 1: OVERVIEW ---
with tab_overview:
    df_att_kpi = pd.DataFrame(att_summary)
    if not df_att_kpi.empty and df_att_kpi["attendance_pct"].notna().any():
        avg_att = f"{df_att_kpi['attendance_pct'].dropna().mean():.1f}%"
    else:
        avg_att = "—"

    pending_count = int(asgn_summary["Pending"])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("GFM Students", len(students), border=True)
    m2.metric("Total Lectures", int(current_gfm["total_lectures"]), border=True)
    m3.metric("Avg Attendance", avg_att, border=True)
    m4.metric("Pending Work", pending_count, border=True)

    st.divider()
    st.subheader(f"{current_gfm['name']} — {current_gfm['subject_name']} Roster")

    if students:
        st.dataframe(
            pd.DataFrame(students),
            use_container_width=True,
            hide_index=True,
            column_config={
                "roll_no": "Roll No",
                "name": "Student Name",
            },
        )
    else:
        st.info("No students assigned to this GFM yet.")

# --- TAB 2: ATTENDANCE ---
with tab_attendance:
    if can_edit:
        st.subheader(f"Mark Attendance — {current_gfm['subject_name']}")
        if not students:
            st.warning("No students assigned to this GFM.")
        else:
            with st.form("attendance_form"):
                att_date = st.date_input("Lecture Date", value=date.today())
                st.write("Uncheck any absent students:")

                # 2-column compact checkbox grid
                left_col, right_col = st.columns(2)
                statuses = {}
                for idx, s in enumerate(students):
                    target_col = left_col if idx % 2 == 0 else right_col
                    is_present = target_col.checkbox(
                        f"{s['roll_no']} — {s['name']}",
                        value=True,
                        key=f"att_{gfm_id}_{s['roll_no']}",
                    )
                    statuses[s["roll_no"]] = "Present" if is_present else "Absent"

                if st.form_submit_button("Save Attendance"):
                    for roll_no, status in statuses.items():
                        mark_attendance(roll_no, gfm_id, att_date, status)
                    st.success(f"Saved attendance for {att_date}!")
                    st.rerun()
        st.divider()

    st.subheader(f"Live Attendance Analytics — {current_gfm['subject_name']}")
    if att_summary:
        df_att = pd.DataFrame(att_summary)
        df_att["attendance_pct"] = df_att["attendance_pct"].fillna(0).astype(float)
        df_att["standing"] = df_att["attendance_pct"].apply(
            lambda x: "On Track (>=75%)" if x >= 75 else "Below 75%"
        )

        fig_att = px.bar(
            df_att,
            x="name",
            y="attendance_pct",
            color="standing",
            text="attendance_pct",
            color_discrete_map={
                "On Track (>=75%)": "#2ecc71",
                "Below 75%": "#e74c3c",
            },
            labels={"name": "Student", "attendance_pct": "Attendance (%)", "standing": "Status"},
            title=f"{current_gfm['subject_name']} — Attendance %",
            range_y=[0, 105],
        )
        fig_att.add_hline(y=75, line_dash="dash", line_color="#f39c12", annotation_text="75% Minimum")
        fig_att.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_att, use_container_width=True)
    else:
        st.info("No attendance data to chart yet.")

# --- TAB 3: ASSIGNMENTS ---
with tab_assignments:
    if can_edit:
        st.subheader(f"Create New Assignment — {current_gfm['subject_name']}")
        with st.form("create_assignment_form", clear_on_submit=True, enter_to_submit=False):
            title = st.text_input("Assignment Title", placeholder="e.g. Normalization Lab")
            d1, d2 = st.columns(2)
            assigned_date = d1.date_input("Assigned Date (Start)", value=date.today())
            due_date = d2.date_input("Deadline (Due Date)", value=date.today() + timedelta(days=7))

            if st.form_submit_button("Assign to All Students"):
                if not title.strip():
                    st.error("Please enter an assignment title.")
                elif due_date < assigned_date:
                    st.error("Deadline cannot be earlier than the assigned date.")
                else:
                    create_assignment_for_all(gfm_id, title, assigned_date, due_date)
                    st.success(f"Assigned '{title.strip()}' to all {len(students)} students!")
                    st.rerun()
        st.divider()

    st.subheader(f"Assignments — {current_gfm['subject_name']}")
    if assignments:
        # Dropdown to pick an assignment instead of typing
        unique_titles = sorted(list({a["title"] for a in assignments}))
        selected_title = st.selectbox("Select Assignment", ["All Assignments"] + unique_titles)

        filtered_assignments = (
            assignments
            if selected_title == "All Assignments"
            else [a for a in assignments if a["title"] == selected_title]
        )

        st.dataframe(
            pd.DataFrame(filtered_assignments),
            use_container_width=True,
            hide_index=True,
            column_config={
                "assign_id": None,
                "roll_no": "Roll No",
                "student_name": "Student",
                "title": "Assignment",
                "assigned_date": "Assigned",
                "due_date": "Deadline",
                "status": "Status",
                "marks": "Marks",
            },
        )

        if can_edit:
            st.divider()
            st.write("**Update Student Submission & Marks**")
            assign_map = {
                f"{a['roll_no']} ({a['student_name']}) — {a['title']} [{a['status']}]": a
                for a in filtered_assignments
            }
            selected_label = st.selectbox("Select Student Entry", list(assign_map.keys()))
            selected_row = assign_map[selected_label]

            with st.form("update_assignment_form", enter_to_submit=False):
                u1, u2 = st.columns(2)
                status_options = ["Pending", "Submitted"]
                new_status = u1.selectbox(
                    "Status",
                    status_options,
                    index=status_options.index(selected_row["status"]),
                )
                new_marks = u2.number_input(
                    "Marks",
                    min_value=0,
                    step=1,
                    value=int(selected_row["marks"]),
                )
                if st.form_submit_button("Update"):
                    update_assignment(selected_row["assign_id"], new_status, int(new_marks))
                    st.success(f"Updated {selected_row['student_name']}!")
                    st.rerun()

        st.divider()
        df_asgn_chart = pd.DataFrame(
            {
                "Status": ["Submitted", "Pending"],
                "Count": [int(asgn_summary["Submitted"]), int(asgn_summary["Pending"])],
            }
        )
        fig_asgn = px.bar(
            df_asgn_chart,
            x="Status",
            y="Count",
            color="Status",
            text="Count",
            color_discrete_map={"Submitted": "#2ecc71", "Pending": "#e74c3c"},
            title=f"{current_gfm['subject_name']} — Submitted vs. Pending",
        )
        fig_asgn.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
        st.plotly_chart(fig_asgn, use_container_width=True)
    else:
        st.info("No assignments logged for this GFM yet.")
# --- TAB 4: EXAMS & MARKS ---
with tab_exams:
    if can_edit:
        st.subheader(f"Log / Update Exam Marks — {current_gfm['subject_name']}")
        with st.form("exam_form", clear_on_submit=True, enter_to_submit=False):
            e1, e2 = st.columns(2)
            sel_exam_student = e1.selectbox("Student", list(student_map.keys()), key="exam_student")
            exam_type = e2.text_input("Exam Name", placeholder="e.g. Unit Test 1, Mid-Term")

            e3, e4 = st.columns(2)
            marks_scored = e3.number_input("Marks Scored", min_value=0.0, step=0.5, value=0.0)
            max_marks = e4.number_input("Max Marks", min_value=1.0, step=1.0, value=30.0)

            if st.form_submit_button("Save Exam Marks"):
                if not exam_type.strip():
                    st.error("Please enter an exam name.")
                elif marks_scored > max_marks:
                    st.error("Marks scored cannot exceed max marks.")
                else:
                    save_exam_marks(
                        student_map[sel_exam_student],
                        gfm_id,
                        exam_type,
                        float(marks_scored),
                        float(max_marks),
                    )
                    st.success(f"Saved {exam_type.strip()} marks for {sel_exam_student}!")
                    st.rerun()
        st.divider()

    st.subheader(f"Exam Results — {current_gfm['subject_name']}")
    if exams:
        df_exams = pd.DataFrame(exams)
        exam_types = ["All Exams"] + sorted(df_exams["exam_type"].unique().tolist())
        chosen_exam = st.selectbox("Filter by Exam", exam_types)

        if chosen_exam != "All Exams":
            df_exams = df_exams[df_exams["exam_type"] == chosen_exam]

        st.dataframe(
            df_exams,
            use_container_width=True,
            hide_index=True,
            column_config={
                "exam_id": None,
                "roll_no": "Roll No",
                "student_name": "Student",
                "exam_type": "Exam",
                "marks_scored": "Scored",
                "max_marks": "Max",
                "percentage": st.column_config.NumberColumn("Score (%)", format="%.1f%%"),
            },
        )

        st.divider()
        df_exams["percentage"] = df_exams["percentage"].astype(float)
        fig_exam = px.bar(
            df_exams,
            x="student_name",
            y="percentage",
            color="exam_type",
            barmode="group",
            text="percentage",
            labels={"student_name": "Student", "percentage": "Score (%)", "exam_type": "Exam"},
            title=f"{current_gfm['subject_name']} — Exam Performance (%)",
            range_y=[0, 105],
        )
        fig_exam.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_exam, use_container_width=True)
    else:
        st.info("No exam marks recorded for this GFM yet.")