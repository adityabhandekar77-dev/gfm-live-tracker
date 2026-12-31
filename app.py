import streamlit as st
import plotly.express as px
import pandas as pd
from src.db import get_students, get_subjects, add_subject, mark_attendance, get_attendance_summary
from datetime import date


# 1. Browser tab title and layout
st.set_page_config(page_title="GFM Live Tracker", layout="wide")

st.title("GFM Live Tracking Dashboard")
st.caption("Connected live to local MySQL ('gfm_system')")

# Sidebar: Add a new subject
with st.sidebar:
    st.header("Teacher Controls")
    with st.form("add_subject_form", clear_on_submit=True):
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

# 3. Display side-by-by in two columns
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