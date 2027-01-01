import streamlit as st
import plotly.express as px
import pandas as pd
from src.db import (
    get_students, 
    get_subjects, 
    add_subject, 
    mark_attendance, 
    get_attendance_summary,
    add_assignment,
    get_assignments,
    update_assignment,
)
from datetime import date


# 1. Browser tab title and layout
st.set_page_config(page_title="GFM Live Tracker", layout="wide")

st.title("GFM Live Tracking Dashboard")
st.caption("Connected live to local MySQL ('gfm_system')")

# Sidebar: Add a new subject
with st.sidebar:
    st.header("Teacher Controls")
    with st.form("add_subject_form", clear_on_submit=True, enter_to_submit=False):
        st.subheader("Add Subject")
        subj_name = st.text_input("Subject Name", placeholder="e.g. Data Structures")
        total_lec = st.number_input("Total Lectures", min_value=0, step=1, value=0)
        submitted = st.form_submit_button("Add Subject")

        if submitted:
            if not subj_name.strip():
                st.error("Please enter a subject name.")
            else:
                try:
                    add_subject(subj_name, int(total_lec))
                    st.success(f"Added '{subj_name.strip()}'!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not add subject: {e}")                            

# 2. Fetch live data from MySQL
students = get_students()
subjects = get_subjects()

subject_map = {s["subject_name"]: s["subject_id"] for s in subjects}

tab_overview, tab_attendance, tab_assignments = st.tabs(
    ["Overview", "Attendance", "Assignments"]
)

with tab_overview:
    col1, col2 = st.columns(2)
    with col1:
        st.subheader(f"Students ({len(students)})")
        st.dataframe(pd.DataFrame(students), use_container_width=True, hide_index=True)
    with col2:
        st.subheader(f"Subjects ({len(subjects)})")
        if subjects:
            st.dataframe(pd.DataFrame(subjects), use_container_width=True, hide_index=True)
        else:
            st.info("No subjects added yet.")

with tab_attendance:

    st.divider()
    st.subheader("Mark Attendance")

    if not subjects:
        st.warning("Add at least one subject in the sidebar first.")
    else:
        with st.form("attendance_form"):
            c1, c2, = st.columns(2)
            subject_map = {s["subject_name"]: s["subject_id"] for s in subjects}
            selected_subject = c1.selectbox("Subject", list(subject_map.keys()))
            att_date = c2.date_input("Date", value=date.today())

            st.write("Uncheck any absent students:")
            statuses = {}
            for s in students:
                is_present = st.checkbox(
                    f"{s['roll_no']} - {s['name']}",
                    value=True,
                    key=f"att_{s['roll_no']}",
                )
                statuses[s["roll_no"]] = "Present" if is_present else "Absent"

            if st.form_submit_button("Save Attendance"):
                subj_id = subject_map[selected_subject]
                for roll_no, status in statuses.items():
                    mark_attendance(roll_no, subj_id, att_date, status)
                st.success(f"Saved attendance for {selected_subject} on {att_date}!")

    st.divider()
    st.subheader("Live Attendance Analytics")

    if subjects:
        chart_subject = st.selectbox(
            "View Attendance Chart For",
            list(subject_map.keys()),
            key="chart_subject_select",
        )
        summary = get_attendance_summary(subject_map[chart_subject])
        df_att = pd.DataFrame(summary)
        df_att["attendance_pct"] = df_att["attendance_pct"].fillna(0)

        fig = px.bar(
            df_att,
            x="name",
            y="attendance_pct",
            text="attendance_pct",
            labels={"name": "Student", "attendance_pct": "Attendance (%)"},
            title=f"{chart_subject} — Attendance %",
            range_y=[0, 105],
        )
        fig.add_hline(y=75, line_dash="dash", line_color="red", annotation_text="75% Minimum")
        st.plotly_chart(fig, use_container_width=True)                            


with tab_assignments:
    st.subheader("Assignments")

    if not subjects:
        st.warning("Add at least one subject in the sidebar first.")
    else:
        student_map = {f"{s['roll_no']} - {s['name']}": s["roll_no"] for s in students}

        # 1. Form to add a new assignment
        with st.form("add_assignment_form", clear_on_submit=True, enter_to_submit=False):
            st.write("**Add New Assignment**")
            c1, c2 = st.columns(2)
            sel_student = c1.selectbox("Student", list(student_map.keys()))
            sel_subject = c2.selectbox("Subject", list(subject_map.keys()))

            c3, c4, c5 = st.columns([2, 1, 1])
            title = c3.text_input("Assignment Title", placeholder="e.g. ER Diagram Lab")
            status = c4.selectbox("Status", ["Pending", "Submitted"])
            marks = c5.number_input("Marks", min_value=0, step=1, value=0)

            if st.form_submit_button("Save Assignment"):
                if not title.strip():
                    st.error("Please enter an assignment title.")
                else:
                    add_assignment(
                        student_map[sel_student],
                        subject_map[sel_subject],
                        title,
                        status,
                        int(marks),
                    )
                    st.success(f"Saved '{title.strip()}' for {sel_student}!")
                    st.rerun()

        st.divider()

        # 2. Live table with subject filter
        filter_options = ["All Subjects"] + list(subject_map.keys())
        chosen_filter = st.selectbox("Filter by Subject", filter_options)
        filter_id = None if chosen_filter == "All Subjects" else subject_map[chosen_filter]

        assignments = get_assignments(filter_id)
        if assignments:
            st.dataframe(pd.DataFrame(assignments), use_container_width=True, hide_index=True)
            st.divider()
            st.write("**Update Assignment Status / Marks**")

            assign_map = {
                f"#{a['assign_id']} | {a['roll_no']} ({a['student_name']}) - {a['title']} [{a['status']}]": a
                for a in assignments
            }

            selected_label = st.selectbox("Select Assignment to Update", list(assign_map.keys()))
            selected_row = assign_map[selected_label]

            with st.form("update_assignment_form", enter_to_submit=False):
                u1, u2 = st.columns(2)
                status_options = ["Pending", "Submitted"]
                new_status = u1.selectbox(
                    "New Status",
                    status_options,
                    index=status_options.index(selected_row["status"]),
                )
                new_marks = u2.number_input(
                    "New Marks",
                    min_value=0,
                    step=1,
                    value=int(selected_row["marks"]),
                )

                if st.form_submit_button("Update Assignment"):
                    update_assignment(selected_row["assign_id"], new_status, int(new_marks))
                    st.success(f"Updated assignment #{selected_row['assign_id']}!")
                    st.rerun()
        else:
            st.info("No assignments found for this filter.")