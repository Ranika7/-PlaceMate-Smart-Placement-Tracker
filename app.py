import os
import tempfile
import uuid

import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import date, datetime, timedelta

from database.demo import seed_demo_data
from database.db import (
    active_db,
    create_table,

    # Applications
    add_application,
    get_applications,
    update_application,
    delete_application,

    # Interviews
    add_interview,
    get_interviews,
    update_interview,
    delete_interview,

    # Reminders
    add_reminder,
    get_reminders,
    complete_reminder,
    delete_reminder,

    # Preparation Tracker
    add_preparation_topic,
    get_preparation_topics,
    update_preparation_topic,
    delete_preparation_topic,

    # Notes & Preparation
    add_preparation_note,
    get_preparation_notes,
    update_preparation_note,
    delete_preparation_note,
    undo_last_delete
)


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="PlaceMate",
    page_icon="🎯",
    layout="wide"
)

# Initialize database
# Demo mode: every visitor gets a private database with sample data
try:
    DEMO_MODE = st.secrets.get("DEMO_MODE") == "1"
except FileNotFoundError:  # no secrets file on your laptop
    DEMO_MODE = os.getenv("DEMO_MODE") == "1"

if DEMO_MODE:
    new_visitor = "demo_db" not in st.session_state
    if new_visitor:
        st.session_state.demo_db = os.path.join(
            tempfile.gettempdir(), f"placemate_{uuid.uuid4().hex}.db"
        )
    active_db.set(st.session_state.demo_db)

create_table()

if DEMO_MODE:
    if new_visitor:
        seed_demo_data()
    st.info("Demo mode: sample data, private to your visit. It resets when you reload.")


# =====================================================
# CONSTANTS
# =====================================================

STATUS_OPTIONS = [
    "Applied",
    "Assessment",
    "Interview",
    "Selected",
    "Rejected",
    "Withdrawn"
]

JOB_TYPES = [
    "Internship",
    "Full-time",
    "Part-time"
]

INTERVIEW_ROUNDS = [
    "Online Assessment",
    "Aptitude Test",
    "Technical Interview",
    "HR Interview",
    "Group Discussion",
    "Final Interview",
    "Other"
]

INTERVIEW_STATUSES = [
    "Scheduled",
    "Completed",
    "Passed",
    "Failed",
    "Rescheduled",
    "Cancelled"
]

INTERVIEW_MODES = [
    "Online",
    "Offline",
    "Telephonic"
]

REMINDER_TYPES = [
    "Application Deadline",
    "Interview Preparation",
    "Resume Submission",
    "Follow-up",
    "Other"
]

APPLICATION_COLUMNS = [
    "ID",
    "Company",
    "Role",
    "Location",
    "Job Type",
    "Application Date",
    "Deadline",
    "Package",
    "Job Link",
    "Status"
]

INTERVIEW_COLUMNS = [
    "ID",
    "Company",
    "Role",
    "Interview Round",
    "Interview Date",
    "Interview Time",
    "Interview Mode",
    "Status",
    "Notes",
    "Application ID"
]


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def to_date(value):
    """Convert a stored date string into a date object."""

    if not value:
        return None

    if isinstance(value, date):
        return value

    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def option_index(options, value):
    """Return the index of a value in a dropdown."""

    if value in options:
        return options.index(value)

    return 0


def show_message_and_rerun(message):
    """Save a success message, then refresh the page."""

    st.session_state["flash_message"] = message
    st.rerun()


def application_labels(applications):
    """Create readable application dropdown labels."""

    return {
        app[0]: f"{app[1]} - {app[2]} (ID: {app[0]})"
        for app in applications
    }


# Show the message saved before the last refresh
if "flash_message" in st.session_state:
    st.toast(st.session_state.pop("flash_message"), icon="✅")


# =====================================================
# SIDEBAR NAVIGATION
# =====================================================

st.sidebar.title("🎯 PlaceMate")

st.sidebar.write("Your Placement Companion")

st.sidebar.divider()

menu = st.sidebar.radio(
    "Navigation",
[
    "Dashboard",
    "My Applications",
    "Interview Tracker",
    "Deadlines & Reminders",
    "Analytics",
    "Preparation Tracker",
    "Notes & Preparation"
]
)

st.sidebar.divider()

st.sidebar.caption("Stay organized. Get placed!")


# =====================================================
# FETCH COMMON DATA
# =====================================================

applications = get_applications()
interviews = get_interviews()
reminders = get_reminders()

today = date.today()

app_labels = application_labels(applications)
apps_by_id = {
    app[0]: app for app in applications
}

# =====================================================
# UNDO DELETE NOTIFICATION
# =====================================================

if st.session_state.get("show_undo", False):

    st.warning("🗑️ Item deleted. Want to restore it?")

    if st.button("↩️ Undo Delete", key="global_undo_delete"):

        restored_item = undo_last_delete()

        st.session_state["show_undo"] = False

        if restored_item:
            st.session_state["flash_message"] = "Item restored successfully!"
        else:
            st.error("Unable to restore the deleted item.")

        st.rerun()


# =====================================================
# 1. DASHBOARD
# =====================================================

if menu == "Dashboard":

    st.title("Welcome to PlaceMate! 👋")

    st.write(
        "Track your applications, interviews "
        "and placement progress in one place."
    )

    st.divider()

    # APPLICATION COUNTS

    total_applications = len(applications)

    counts = {
        status: sum(
            app[9] == status
            for app in applications
        )
        for status in STATUS_OPTIONS
    }

    total_interviews = len(interviews)

    selected_count = counts["Selected"]
    rejected_count = counts["Rejected"]

    week_start = today - timedelta(days=6)

    added_this_week = sum(
        week_start <= (to_date(app[5]) or date.min) <= today
        for app in applications
    )

    # OVERVIEW CARDS

    st.subheader("📊 Placement Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Applications",
        total_applications,
        f"+{added_this_week} this week"
    )

    col2.metric(
        "Total Interviews",
        total_interviews
    )

    col3.metric(
        "Offers Received",
        selected_count
    )

    col4.metric(
        "Rejections",
        rejected_count
    )

    st.divider()

    # UPCOMING DEADLINES

    st.subheader("⏰ Upcoming Application Deadlines")

    upcoming_deadlines = sorted(
        [
            app for app in applications
            if to_date(app[6]) is not None
            and to_date(app[6]) >= today
        ],
        key=lambda app: to_date(app[6])
    )

    if upcoming_deadlines:

        for app in upcoming_deadlines[:5]:

            deadline_date = to_date(app[6])

            st.info(
                f"**{app[1]} - {app[2]}**\n\n"
                f"Deadline: {deadline_date.strftime('%d %B %Y')}"
            )

    else:

        st.info("No upcoming application deadlines.")

    st.divider()

    # UPCOMING INTERVIEWS

    st.subheader("🎤 Upcoming Interviews")

    upcoming_interviews = sorted(
        [
            interview for interview in interviews
            if to_date(interview[4]) is not None
            and to_date(interview[4]) >= today
            and interview[7] == "Scheduled"
        ],
        key=lambda interview: to_date(interview[4])
    )

    if upcoming_interviews:

        for interview in upcoming_interviews[:5]:

            st.success(
                f"**{interview[1]} - {interview[3]}**\n\n"
                f"Date: {interview[4]} | Time: "
                f"{interview[5] or 'Not specified'}"
            )

    else:

        st.info("No upcoming scheduled interviews.")

    st.divider()

    # APPLICATION STATUS

    st.subheader("📌 Application Status")

    if total_applications > 0:

        status_columns = st.columns(2)

        for position, status in enumerate(STATUS_OPTIONS):

            with status_columns[position % 2]:

                st.write(
                    f"**{status}:** {counts[status]}"
                )

                st.progress(
                    counts[status] / total_applications
                )

    else:

        st.info(
            "Add your first application to see your placement progress."
        )


# =====================================================
# 2. MY APPLICATIONS
# =====================================================

elif menu == "My Applications":

    st.title("📝 My Applications")

    st.write(
        "Manage and track all your job applications."
    )

    st.divider()

    # ADD APPLICATION

    st.subheader("➕ Add New Application")

    with st.form("application_form"):

        col1, col2 = st.columns(2)

        with col1:

            company = st.text_input(
                "Company Name",
                key="add_company"
            )

            role = st.text_input(
                "Job Role",
                key="add_role"
            )

            location = st.text_input(
                "Location",
                key="add_location"
            )

            job_type = st.selectbox(
                "Job Type",
                JOB_TYPES,
                key="add_job_type"
            )

            application_date = st.date_input(
                "Application Date",
                value=today,
                key="add_application_date"
            )

        with col2:

            deadline = st.date_input(
                "Application Deadline",
                value=None,
                key="add_deadline"
            )

            package = st.text_input(
                "Package / Stipend",
                key="add_package"
            )

            job_link = st.text_input(
                "Job Application Link",
                key="add_job_link"
            )

            status = st.selectbox(
                "Application Status",
                STATUS_OPTIONS,
                key="add_status"
            )

        submit = st.form_submit_button(
            "Save Application"
        )

        if submit:

            if not company.strip() or not role.strip():

                st.error(
                    "Company Name and Job Role are required!"
                )

            else:

                add_application(
                    company.strip(),
                    role.strip(),
                    location.strip(),
                    job_type,
                    application_date.isoformat(),
                    deadline.isoformat() if deadline else None,
                    package.strip(),
                    job_link.strip(),
                    status
                )

                show_message_and_rerun(
                    "Application saved successfully!"
                )

    st.divider()

    applications = get_applications()

    if not applications:

        st.info("No applications added yet.")

    else:

        labels = application_labels(applications)

        apps_by_id = {
            app[0]: app for app in applications
        }

        # DISPLAY, SEARCH AND FILTER

        st.subheader("📋 Your Applications")

        df = pd.DataFrame(
            applications,
            columns=APPLICATION_COLUMNS
        )

        col1, col2 = st.columns(2)

        with col1:

            search = st.text_input(
                "🔍 Search Company or Job Role"
            )

        with col2:

            status_filter = st.selectbox(
                "Filter by Status",
                ["All"] + STATUS_OPTIONS
            )

        if search:

            df = df[
                df["Company"].str.contains(
                    search,
                    case=False,
                    na=False,
                    regex=False
                )
                |
                df["Role"].str.contains(
                    search,
                    case=False,
                    na=False,
                    regex=False
                )
            ]

        if status_filter != "All":

            df = df[
                df["Status"] == status_filter
            ]

        st.dataframe(
            df,
            width="stretch",
            hide_index=True
        )

        st.write(
            f"Total applications displayed: {len(df)}"
        )

        # EXPORT APPLICATIONS

        csv_data = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "⬇️ Download Applications CSV",
            data=csv_data,
            file_name="placemate_applications.csv",
            mime="text/csv"
        )

        st.divider()

        # EDIT APPLICATION

        st.subheader("✏️ Edit Application")

        edit_id = st.selectbox(
            "Select Application to Edit",
            list(labels),
            format_func=labels.get,
            key="edit_application"
        )

        app = apps_by_id[edit_id]

        with st.form(f"edit_form_{edit_id}"):

            col1, col2 = st.columns(2)

            with col1:

                company = st.text_input(
                    "Company Name",
                    value=app[1] or "",
                    key=f"edit_company_{edit_id}"
                )

                role = st.text_input(
                    "Job Role",
                    value=app[2] or "",
                    key=f"edit_role_{edit_id}"
                )

                location = st.text_input(
                    "Location",
                    value=app[3] or "",
                    key=f"edit_location_{edit_id}"
                )

                job_type = st.selectbox(
                    "Job Type",
                    JOB_TYPES,
                    index=option_index(JOB_TYPES, app[4]),
                    key=f"edit_job_type_{edit_id}"
                )

                application_date = st.date_input(
                    "Application Date",
                    value=to_date(app[5]) or today,
                    key=f"edit_date_{edit_id}"
                )

            with col2:

                deadline = st.date_input(
                    "Application Deadline",
                    value=to_date(app[6]),
                    key=f"edit_deadline_{edit_id}"
                )

                package = st.text_input(
                    "Package / Stipend",
                    value=app[7] or "",
                    key=f"edit_package_{edit_id}"
                )

                job_link = st.text_input(
                    "Job Application Link",
                    value=app[8] or "",
                    key=f"edit_link_{edit_id}"
                )

                status = st.selectbox(
                    "Application Status",
                    STATUS_OPTIONS,
                    index=option_index(STATUS_OPTIONS, app[9]),
                    key=f"edit_status_{edit_id}"
                )

            update = st.form_submit_button(
                "Update Application"
            )

            if update:

                if not company.strip() or not role.strip():

                    st.error(
                        "Company Name and Job Role are required!"
                    )

                else:

                    update_application(
                        edit_id,
                        company.strip(),
                        role.strip(),
                        location.strip(),
                        job_type,
                        application_date.isoformat(),
                        deadline.isoformat() if deadline else None,
                        package.strip(),
                        job_link.strip(),
                        status
                    )

                    show_message_and_rerun(
                        "Application updated successfully!"
                    )

        st.divider()

        # DELETE APPLICATION

        st.subheader("🗑️ Delete Application")

        delete_id = st.selectbox(
            "Select Application to Delete",
            list(labels),
            format_func=labels.get,
            key="delete_application"
        )

        confirm_delete = st.checkbox(
            f"Confirm deletion of {labels[delete_id]}",
            key=f"confirm_delete_{delete_id}"
        )

        if st.button("🗑️ Delete Application"):

            if confirm_delete:

                delete_application(delete_id)

                st.session_state["show_undo"] = True

                st.rerun()

            else:

                st.warning(
                    "Please confirm before deleting."
                )
                

        st.divider()

        # APPLICATION DETAILS

        st.subheader("📋 Application Details")

        detail_id = st.selectbox(
            "Select Application to View Details",
            list(labels),
            format_func=labels.get,
            key="view_application_details"
        )

        app = apps_by_id[detail_id]

        with st.container(border=True):

            st.markdown(f"### 🏢 {app[1]}")

            st.write("**Job Role:**", app[2])
            st.write("**Location:**", app[3] or "Not provided")
            st.write("**Job Type:**", app[4])
            st.write("**Application Date:**", app[5])
            st.write("**Deadline:**", app[6] or "Not provided")
            st.write("**Package / Stipend:**", app[7] or "Not provided")
            st.write("**Application Status:**", app[9])

            if app[8]:

                st.link_button(
                    "🔗 Open Job Application",
                    app[8]
                )

            else:

                st.info(
                    "No job application link provided."
                )


# =====================================================
# 3. INTERVIEW TRACKER
# =====================================================

elif menu == "Interview Tracker":

    st.title("🎤 Interview Tracker")

    st.write(
        "Schedule, manage and track your interview rounds."
    )

    st.divider()

    applications = get_applications()
    interviews = get_interviews()

    if not applications:

        st.warning(
            "Please add an application first before scheduling an interview."
        )

    else:

        labels = application_labels(applications)

        # ADD INTERVIEW

        st.subheader("➕ Schedule New Interview")

        with st.form("add_interview_form"):

            application_id = st.selectbox(
                "Select Company / Application",
                list(labels),
                format_func=labels.get
            )

            col1, col2 = st.columns(2)

            with col1:

                interview_round = st.selectbox(
                    "Interview Round",
                    INTERVIEW_ROUNDS
                )

                interview_date = st.date_input(
                    "Interview Date",
                    value=today
                )

                interview_time = st.time_input(
                    "Interview Time"
                )

            with col2:

                interview_mode = st.selectbox(
                    "Interview Mode",
                    INTERVIEW_MODES
                )

                interview_status = st.selectbox(
                    "Interview Status",
                    INTERVIEW_STATUSES
                )

            notes = st.text_area(
                "Interview Notes"
            )

            submit_interview = st.form_submit_button(
                "Save Interview"
            )

            if submit_interview:

                add_interview(
                    application_id,
                    interview_round,
                    interview_date.isoformat(),
                    interview_time.strftime("%H:%M"),
                    interview_mode,
                    interview_status,
                    notes
                )

                show_message_and_rerun(
                    "Interview scheduled successfully!"
                )

        st.divider()

        # DISPLAY INTERVIEWS

        st.subheader("📋 All Interviews")

        interviews = get_interviews()

        if interviews:

            df = pd.DataFrame(
                interviews,
                columns=INTERVIEW_COLUMNS
            )

            col1, col2 = st.columns(2)

            with col1:

                search = st.text_input(
                    "🔍 Search Company or Interview Round"
                )

            with col2:

                status_filter = st.selectbox(
                    "Filter Interview Status",
                    ["All"] + INTERVIEW_STATUSES
                )

            if search:

                df = df[
                    df["Company"].str.contains(
                        search,
                        case=False,
                        na=False,
                        regex=False
                    )
                    |
                    df["Interview Round"].str.contains(
                        search,
                        case=False,
                        na=False,
                        regex=False
                    )
                ]

            if status_filter != "All":

                df = df[
                    df["Status"] == status_filter
                ]

            st.dataframe(
                df,
                width="stretch",
                hide_index=True
            )

            st.write(
                f"Total interviews displayed: {len(df)}"
            )

            # EDIT INTERVIEW

            st.divider()

            st.subheader("✏️ Edit Interview")

            interview_labels = {
                interview[0]: (
                    f"{interview[1]} - {interview[3]} "
                    f"({interview[4]})"
                )
                for interview in interviews
            }

            interviews_by_id = {
                interview[0]: interview
                for interview in interviews
            }

            edit_interview_id = st.selectbox(
                "Select Interview to Edit",
                list(interview_labels),
                format_func=interview_labels.get,
                key="edit_interview"
            )

            interview = interviews_by_id[edit_interview_id]

            with st.form(
                f"edit_interview_form_{edit_interview_id}"
            ):

                edit_application_id = st.selectbox(
                    "Company / Application",
                    list(labels),
                    index=option_index(
                        list(labels),
                        interview[9]
                    ),
                    format_func=labels.get,
                    key=f"edit_interview_app_{edit_interview_id}"
                )

                col1, col2 = st.columns(2)

                with col1:

                    edit_round = st.selectbox(
                        "Interview Round",
                        INTERVIEW_ROUNDS,
                        index=option_index(
                            INTERVIEW_ROUNDS,
                            interview[3]
                        ),
                        key=f"edit_round_{edit_interview_id}"
                    )

                    edit_date = st.date_input(
                        "Interview Date",
                        value=to_date(interview[4]) or today,
                        key=f"edit_date_{edit_interview_id}"
                    )

                    try:
                        current_time = datetime.strptime(
                            interview[5],
                            "%H:%M"
                        ).time() if interview[5] else datetime.now().time()

                    except ValueError:
                        current_time = datetime.now().time()

                    edit_time = st.time_input(
                        "Interview Time",
                        value=current_time,
                        key=f"edit_time_{edit_interview_id}"
                    )

                with col2:

                    edit_mode = st.selectbox(
                        "Interview Mode",
                        INTERVIEW_MODES,
                        index=option_index(
                            INTERVIEW_MODES,
                            interview[6]
                        ),
                        key=f"edit_mode_{edit_interview_id}"
                    )

                    edit_status = st.selectbox(
                        "Interview Status",
                        INTERVIEW_STATUSES,
                        index=option_index(
                            INTERVIEW_STATUSES,
                            interview[7]
                        ),
                        key=f"edit_status_{edit_interview_id}"
                    )

                edit_notes = st.text_area(
                    "Interview Notes",
                    value=interview[8] or "",
                    key=f"edit_notes_{edit_interview_id}"
                )

                update_interview_btn = st.form_submit_button(
                    "Update Interview"
                )

                if update_interview_btn:

                    update_interview(
                        edit_interview_id,
                        edit_application_id,
                        edit_round,
                        edit_date.isoformat(),
                        edit_time.strftime("%H:%M"),
                        edit_mode,
                        edit_status,
                        edit_notes
                    )

                    show_message_and_rerun(
                        "Interview updated successfully!"
                    )

            # DELETE INTERVIEW

            st.divider()

            st.subheader("🗑️ Delete Interview")

            delete_interview_id = st.selectbox(
                "Select Interview to Delete",
                list(interview_labels),
                format_func=interview_labels.get,
                key="delete_interview"
            )

            confirm_interview_delete = st.checkbox(
                "I confirm that I want to delete this interview.",
                key=f"confirm_interview_{delete_interview_id}"
            )

            if st.button("🗑️ Delete Interview"):

                if confirm_interview_delete:

                    delete_interview(delete_interview_id)

                    st.session_state["show_undo"] = True

                    st.rerun()

                else:

                    st.warning(
                        "Please confirm before deleting."
                    )


# =====================================================
# 4. DEADLINES & REMINDERS
# =====================================================

elif menu == "Deadlines & Reminders":

    st.title("⏰ Deadlines & Reminders")

    st.write(
        "Never miss an application deadline or important placement activity."
    )

    st.divider()

    applications = get_applications()
    reminders = get_reminders()

    # APPLICATION DEADLINES

    st.subheader("📅 Application Deadlines")

    upcoming_deadlines = sorted(
        [
            app for app in applications
            if to_date(app[6]) is not None
        ],
        key=lambda app: to_date(app[6])
    )

    if upcoming_deadlines:

        deadline_filter = st.selectbox(
            "Filter Deadlines",
            [
                "All",
                "Upcoming",
                "Overdue",
                "Completed"
            ]
        )

        filtered_deadlines = []

        for app in upcoming_deadlines:

            deadline_date = to_date(app[6])

            if deadline_filter == "Upcoming":

                if deadline_date >= today:
                    filtered_deadlines.append(app)

            elif deadline_filter == "Overdue":

                if deadline_date < today:
                    filtered_deadlines.append(app)

            elif deadline_filter == "Completed":

                if app[9] in ["Selected", "Rejected", "Withdrawn"]:
                    filtered_deadlines.append(app)

            else:

                filtered_deadlines.append(app)

        deadline_df = pd.DataFrame(
            filtered_deadlines,
            columns=APPLICATION_COLUMNS
        )

        st.dataframe(
            deadline_df[
                [
                    "Company",
                    "Role",
                    "Deadline",
                    "Status"
                ]
            ],
            width="stretch",
            hide_index=True
        )

    else:

        st.info(
            "No application deadlines available."
        )

    st.divider()

    # ADD REMINDER

    st.subheader("➕ Add New Reminder")

    if not applications:

        st.warning(
            "Add an application first to create a reminder."
        )

    else:

        labels = application_labels(applications)

        with st.form("add_reminder_form"):

            application_id = st.selectbox(
                "Select Company / Application",
                list(labels),
                format_func=labels.get
            )

            reminder_date = st.date_input(
                "Reminder Date",
                value=today
            )

            reminder_type = st.selectbox(
                "Reminder Type",
                REMINDER_TYPES
            )

            message = st.text_area(
                "Reminder Message"
            )

            submit_reminder = st.form_submit_button(
                "Save Reminder"
            )

            if submit_reminder:

                add_reminder(
                    application_id,
                    reminder_date.isoformat(),
                    reminder_type,
                    message
                )

                show_message_and_rerun(
                    "Reminder added successfully!"
                )

    st.divider()

    # VIEW REMINDERS

    st.subheader("🔔 Your Reminders")

    reminders = get_reminders()

    if reminders:

        reminder_df = pd.DataFrame(
            reminders,
            columns=[
                "ID",
                "Company",
                "Role",
                "Reminder Date",
                "Reminder Type",
                "Message",
                "Completed",
                "Application ID"
            ]
        )

        reminder_df["Status"] = reminder_df[
            "Completed"
        ].apply(
            lambda value: "Completed" if value else "Pending"
        )

        st.dataframe(
            reminder_df[
                [
                    "Company",
                    "Role",
                    "Reminder Date",
                    "Reminder Type",
                    "Message",
                    "Status"
                ]
            ],
            width="stretch",
            hide_index=True
        )

        # COMPLETE REMINDER

        st.divider()

        st.subheader("✅ Complete a Reminder")

        pending_reminders = [
            reminder for reminder in reminders
            if reminder[6] == 0
        ]

        if pending_reminders:

            reminder_labels = {
                reminder[0]: (
                    f"{reminder[1]} - {reminder[4]} "
                    f"({reminder[3]})"
                )
                for reminder in pending_reminders
            }

            complete_id = st.selectbox(
                "Select Pending Reminder",
                list(reminder_labels),
                format_func=reminder_labels.get,
                key="complete_reminder"
            )

            if st.button("✅ Mark as Completed"):

                complete_reminder(complete_id)

                show_message_and_rerun(
                    "Reminder marked as completed!"
                )

        else:

            st.success(
                "All reminders are completed!"
            )

        # DELETE REMINDER

        st.divider()

        st.subheader("🗑️ Delete Reminder")

        all_reminder_labels = {
            reminder[0]: (
                f"{reminder[1]} - {reminder[4]} "
                f"({reminder[3]})"
            )
            for reminder in reminders
        }

        delete_reminder_id = st.selectbox(
            "Select Reminder to Delete",
            list(all_reminder_labels),
            format_func=all_reminder_labels.get,
            key="delete_reminder"
        )

        confirm_reminder_delete = st.checkbox(
            "Confirm reminder deletion",
            key=f"confirm_reminder_{delete_reminder_id}"
        )

        if st.button("🗑️ Delete Reminder"):

            if confirm_reminder_delete:

                delete_reminder(delete_reminder_id)

                st.session_state["show_undo"] = True

                st.rerun()

            else:

                st.warning(
                    "Please confirm before deleting."
                )


# =====================================================
# 5. ANALYTICS DASHBOARD
# =====================================================

elif menu == "Analytics":

    st.title("📊 Placement Analytics")

    st.write(
        "Understand your placement progress through detailed visual insights."
    )

    st.divider()

    # FETCH DATA

    applications = get_applications()
    interviews = get_interviews()

    if applications:

        df = pd.DataFrame(
            applications,
            columns=APPLICATION_COLUMNS
        )

        total = len(df)

        selected = len(df[df["Status"] == "Selected"])
        rejected = len(df[df["Status"] == "Rejected"])
        interview = len(df[df["Status"] == "Interview"])
        applied = len(df[df["Status"] == "Applied"])

        # KEY PLACEMENT METRICS

        st.subheader("📌 Key Placement Metrics")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Applications", total)
        col2.metric("Selected", selected)
        col3.metric("In Interview", interview)
        col4.metric("Rejected", rejected)

        st.divider()

        # APPLICATION STATUS ANALYSIS

        st.subheader("📊 Application Status Analysis")

        status_data = (
            df["Status"]
            .value_counts()
            .reset_index()
        )

        status_data.columns = ["Status", "Count"]

        col1, col2 = st.columns(2)

        with col1:

            fig_status = px.pie(
                status_data,
                names="Status",
                values="Count",
                title="Application Status Distribution",
                hole=0.45
            )

            st.plotly_chart(
                fig_status,
                width="stretch"
            )

        with col2:

            fig_status_bar = px.bar(
                status_data,
                x="Status",
                y="Count",
                title="Applications by Status",
                text="Count"
            )

            st.plotly_chart(
                fig_status_bar,
                width="stretch"
            )

        st.divider()

        # JOB TYPE ANALYSIS

        st.subheader("💼 Applications by Job Type")

        job_data = (
            df["Job Type"]
            .value_counts()
            .reset_index()
        )

        job_data.columns = ["Job Type", "Count"]

        fig_job = px.bar(
            job_data,
            x="Job Type",
            y="Count",
            title="Applications by Job Type",
            text="Count"
        )

        st.plotly_chart(
            fig_job,
            width="stretch"
        )

        st.divider()

        # MONTHLY APPLICATION TREND

        st.subheader("📈 Monthly Application Trend")

        df["Application Date"] = pd.to_datetime(
            df["Application Date"],
            errors="coerce"
        )

        monthly_data = (
            df.dropna(subset=["Application Date"])
            .groupby(
                df["Application Date"].dt.to_period("M")
            )
            .size()
            .reset_index(name="Applications")
        )

        if not monthly_data.empty:

            monthly_data["Month"] = (
                monthly_data["Application Date"].astype(str)
            )

            fig_monthly = px.line(
                monthly_data,
                x="Month",
                y="Applications",
                markers=True,
                title="Monthly Application Activity"
            )

            st.plotly_chart(
                fig_monthly,
                width="stretch"
            )

        else:

            st.info("Not enough date information for monthly trends.")

        st.divider()

        # PLACEMENT PERFORMANCE

        st.subheader("🏆 Placement Performance")

        selection_rate = (selected / total) * 100

        col1, col2 = st.columns(2)

        with col1:

            st.metric(
                "Selection Rate",
                f"{selection_rate:.2f}%"
            )

            st.progress(selection_rate / 100)

        with col2:

            st.metric(
                "Rejection Rate",
                f"{(rejected / total) * 100:.2f}%"
            )

            st.progress(rejected / total)

        st.caption(
            "Selection Rate = Selected Applications / Total Applications × 100"
        )

        st.divider()

        # DEADLINE ANALYTICS

        st.subheader("⏰ Application Deadline Analytics")

        df["Deadline"] = pd.to_datetime(
            df["Deadline"],
            errors="coerce"
        )

        today = pd.Timestamp.today().normalize()

        valid_deadlines = df.dropna(subset=["Deadline"])

        upcoming_deadlines = len(
            valid_deadlines[
                valid_deadlines["Deadline"] >= today
            ]
        )

        expired_deadlines = len(
            valid_deadlines[
                valid_deadlines["Deadline"] < today
            ]
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Applications with Deadlines",
            len(valid_deadlines)
        )

        col2.metric(
            "Upcoming Deadlines",
            upcoming_deadlines
        )

        col3.metric(
            "Expired Deadlines",
            expired_deadlines
        )

        st.divider()

    else:

        st.info(
            "Add applications to generate application analytics."
        )

    # INTERVIEW ANALYTICS

    st.subheader("🎤 Interview Analytics")

    if interviews:

        interview_columns = [
            "ID",
            "Company",
            "Role",
            "Interview Round",
            "Interview Date",
            "Interview Time",
            "Interview Mode",
            "Status",
            "Notes",
            "Application ID"
        ]

        interview_df = pd.DataFrame(
            interviews,
            columns=interview_columns
        )

        total_interviews = len(interview_df)

        interview_status = (
            interview_df["Status"]
            .value_counts()
            .reset_index()
        )

        interview_status.columns = ["Status", "Count"]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Interviews",
            total_interviews
        )

        col2.metric(
            "Scheduled Interviews",
            len(
                interview_df[
                    interview_df["Status"] == "Scheduled"
                ]
            )
        )

        col3.metric(
            "Completed Interviews",
            len(
                interview_df[
                    interview_df["Status"] == "Completed"
                ]
            )
        )

        fig_interview = px.pie(
            interview_status,
            names="Status",
            values="Count",
            title="Interview Status Distribution",
            hole=0.4
        )

        st.plotly_chart(
            fig_interview,
            width="stretch"
        )

        fig_round = px.bar(
            interview_df["Interview Round"].value_counts().reset_index(),
            x="Interview Round",
            y="count",
            title="Interviews by Round",
            text="count"
        )

        st.plotly_chart(
            fig_round,
            width="stretch"
        )

    else:

        st.info(
            "Schedule interviews to generate interview analytics."
        )

    st.divider()

    # EXPORT ANALYTICS DATA

    st.subheader("⬇️ Export Analytics Data")

    if applications:

        csv_data = df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "📥 Download Applications Analytics",
            data=csv_data,
            file_name="placemate_applications_analytics.csv",
            mime="text/csv"
        )

    if interviews:

        interview_csv = interview_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "📥 Download Interview Analytics",
            data=interview_csv,
            file_name="placemate_interview_analytics.csv",
            mime="text/csv"
        )


# ==========================================
# 6. PREPARATION TRACKER
# ==========================================

elif menu == "Preparation Tracker":

    st.title("📚 Preparation Tracker")
    st.write("Track your placement preparation and monitor your progress.")

    st.divider()

    # DEFAULT CATEGORIES
    default_categories = [
        "DSA",
        "Python",
        "C++",
        "Java",
        "DBMS",
        "OS",
        "CN",
        "OOP",
        "Aptitude",
        "Interview Preparation",
        "Data Analytics",
        "Machine Learning",
        "System Design",
        "Web Development",
        "Projects"
    ]

    # ==========================================
    # ADD NEW TOPIC
    # ==========================================

    st.subheader("➕ Add Preparation Topic")

    with st.form("add_topic_form"):

        col1, col2 = st.columns(2)

        with col1:

            category_choice = st.selectbox(
                "Select Category",
                default_categories + ["➕ Add Custom Category"]
            )

            custom_category = st.text_input(
                "Enter Your Own Category (Optional)"
            )

            if custom_category.strip():
                category = custom_category.strip()

            elif category_choice == "➕ Add Custom Category":
                category = ""

            else:
                category = category_choice

            topic = st.text_input("Topic Name")

        with col2:

            priority = st.selectbox(
                "Priority",
                ["High", "Medium", "Low"]
            )

            status = st.selectbox(
                "Status",
                ["Pending", "In Progress", "Completed"]
            )

        notes = st.text_area("Notes (Optional)")

        submit_topic = st.form_submit_button("Add Topic")

        if submit_topic:

            if topic.strip() and category:

                add_preparation_topic(
                    category,
                    topic.strip(),
                    priority,
                    status,
                    notes
                )

                show_message_and_rerun("Topic added successfully!")

            else:

                st.warning(
                    "Please enter both a topic name and category."
                )

    st.divider()

    # ==========================================
    # FETCH TOPICS
    # ==========================================

    topics = get_preparation_topics()

    if topics:

        topic_df = pd.DataFrame(
            topics,
            columns=[
                "ID",
                "Category",
                "Topic",
                "Priority",
                "Status",
                "Notes"
            ]
        )

        # ==========================================
        # PROGRESS OVERVIEW
        # ==========================================

        total_topics = len(topic_df)

        completed_topics = len(
            topic_df[topic_df["Status"] == "Completed"]
        )

        in_progress_topics = len(
            topic_df[topic_df["Status"] == "In Progress"]
        )

        pending_topics = len(
            topic_df[topic_df["Status"] == "Pending"]
        )

        progress = completed_topics / total_topics

        st.subheader("📊 Preparation Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Topics", total_topics)
        col2.metric("Completed", completed_topics)
        col3.metric("In Progress", in_progress_topics)
        col4.metric("Pending", pending_topics)

        st.subheader("Overall Preparation Progress")

        st.progress(progress)

        st.write(f"**{progress * 100:.1f}% Completed**")

        st.divider()

        # ==========================================
        # CATEGORY FILTER
        # ==========================================

        st.subheader("📋 Your Preparation Topics")

        all_categories = sorted(
            set(default_categories + topic_df["Category"].tolist())
        )

        selected_category = st.selectbox(
            "Filter by Category",
            ["All Categories"] + all_categories
        )

        if selected_category != "All Categories":

            display_df = topic_df[
                topic_df["Category"] == selected_category
            ]

        else:

            display_df = topic_df

        st.dataframe(
            display_df.drop(columns=["ID", "Notes"]),
            use_container_width=True,
            hide_index=True
        )

        # Show notes separately
        with st.expander("📝 View Topic Notes"):

            for _, row in display_df.iterrows():

                st.write(f"**{row['Topic']}**")

                st.write(row["Notes"] or "No notes added.")

                st.divider()

        st.divider()

        # ==========================================
        # UPDATE TOPIC
        # ==========================================

        st.subheader("✏️ Update Preparation Topic")

        topic_ids = topic_df["ID"].tolist()

        selected_id = st.selectbox(
            "Select Topic ID to Update",
            topic_ids,
            key="update_topic_id"
        )

        selected_topic = topic_df[
            topic_df["ID"] == selected_id
        ].iloc[0]

        edit_categories = sorted(
            set(
                default_categories
                + topic_df["Category"].tolist()
            )
        )

        with st.form("update_topic_form"):

            current_category = selected_topic["Category"]

            edit_category_choice = st.selectbox(
                "Category",
                edit_categories + ["➕ Add Custom Category"],
                index=(
                    edit_categories.index(current_category)
                    if current_category in edit_categories
                    else 0
                )
            )

            if edit_category_choice == "➕ Add Custom Category":

                new_category = st.text_input(
                    "Enter New Custom Category"
                )

            else:

                new_category = edit_category_choice

            new_topic = st.text_input(
                "Topic Name",
                value=selected_topic["Topic"]
            )

            new_priority = st.selectbox(
                "Priority",
                ["High", "Medium", "Low"],
                index=["High", "Medium", "Low"].index(
                    selected_topic["Priority"]
                )
            )

            new_status = st.selectbox(
                "Status",
                ["Pending", "In Progress", "Completed"],
                index=["Pending", "In Progress", "Completed"].index(
                    selected_topic["Status"]
                )
            )

            new_notes = st.text_area(
                "Notes",
                value=selected_topic["Notes"] or ""
            )

            update_button = st.form_submit_button("Update Topic")

            if update_button:

                if new_category.strip() and new_topic.strip():

                    update_preparation_topic(
                        selected_id,
                        new_category.strip(),
                        new_topic.strip(),
                        new_priority,
                        new_status,
                        new_notes
                    )

                    show_message_and_rerun("Topic updated successfully!")

                else:

                    st.warning(
                        "Please enter both a category and topic name."
                    )

        st.divider()

        # ==========================================
        # DELETE TOPIC
        # ==========================================

        st.subheader("🗑️ Delete Preparation Topic")

        delete_id = st.selectbox(
            "Select Topic to Delete",
            topic_ids,
            key="delete_topic_id"
        )

        if st.button("Delete Selected Topic"):

            delete_preparation_topic(delete_id)

            st.session_state["show_undo"] = True

            st.rerun()

    else:

        st.info(
            "No preparation topics added yet. "
            "Start by adding your first topic!"
        )
        
# ==========================================
# 7. NOTES & PREPARATION
# ==========================================

elif menu == "Notes & Preparation":

    st.title("📝 Notes & Preparation")

    st.write(
        "Create and manage company-wise placement preparation notes."
    )

    st.divider()

    # ==========================================
    # DEFAULT NOTE CATEGORIES
    # ==========================================

    note_categories = [
        "DSA",
        "Aptitude",
        "Technical Interview",
        "HR Interview",
        "DBMS",
        "Operating Systems",
        "Computer Networks",
        "OOP",
        "Programming",
        "Projects",
        "System Design",
        "Data Analytics",
        "Machine Learning",
        "Company Experience",
        "Other"
    ]

      # ==========================================
    # ADD MULTIPLE NOTES FOR ONE COMPANY
    # ==========================================

    st.subheader("➕ Add Company Preparation Notes")

    st.write(
        "Add multiple preparation notes for one company "
        "and save them together."
    )

    # Store note forms in session state
    if "company_note_entries" not in st.session_state:
        st.session_state.company_note_entries = 1

    if "company_note_data" not in st.session_state:
        st.session_state.company_note_data = {}

    company_name = st.text_input(
        "Company Name",
        placeholder="e.g. Deloitte, Amazon, Google",
        key="company_name_multiple"
    )

    st.divider()

    # Add or remove note sections
    col1, col2 = st.columns(2)

    with col1:
        if st.button("➕ Add Another Note"):
            st.session_state.company_note_entries += 1
            st.rerun()

    with col2:
        if st.button(
            "➖ Remove Last Note",
            disabled=st.session_state.company_note_entries <= 1
        ):
            st.session_state.company_note_entries -= 1
            st.rerun()

    st.divider()

    # Display multiple note sections
    for i in range(st.session_state.company_note_entries):

        st.markdown(f"### 📝 Note {i + 1}")

        col1, col2 = st.columns(2)

        with col1:

            note_category_choice = st.selectbox(
                "Category",
                note_categories + ["➕ Add Custom Category"],
                key=f"note_category_{i}"
            )

            if note_category_choice == "➕ Add Custom Category":

                note_category = st.text_input(
                    "Enter Custom Category",
                    key=f"custom_category_{i}"
                )

            else:

                note_category = note_category_choice

            note_title = st.text_input(
                "Note Title",
                placeholder="e.g. Important DSA Questions",
                key=f"note_title_{i}"
            )

        with col2:

            note_resource = st.text_input(
                "Resource Link (Optional)",
                placeholder="Paste resource link",
                key=f"note_resource_{i}"
            )

        note_content = st.text_area(
            "Write Your Notes",
            placeholder="Write questions, answers, concepts and preparation tips...",
            height=150,
            key=f"note_content_{i}"
        )

        st.divider()

        # Store current note details
        st.session_state.company_note_data[i] = {
            "category": note_category.strip(),
            "title": note_title.strip(),
            "content": note_content.strip(),
            "resource": note_resource.strip()
        }

    # Save all notes together
    if st.button("💾 Save All Notes", type="primary"):

        if not company_name.strip():

            st.warning("Please enter the company name.")

        else:

            valid_notes = []
            incomplete_notes = []

            for i in range(st.session_state.company_note_entries):

                note = st.session_state.company_note_data.get(i, {})

                if (
                    note.get("category")
                    and note.get("title")
                    and note.get("content")
                ):

                    valid_notes.append(note)

                else:

                    incomplete_notes.append(i + 1)

            if incomplete_notes:

                st.warning(
                    "Please complete the category, title and content "
                    f"for Note(s): {incomplete_notes}"
                )

            elif valid_notes:

                for note in valid_notes:

                    add_preparation_note(
                        note["title"],
                        note["category"],
                        company_name.strip(),
                        note["content"],
                        note["resource"]
                    )

                st.session_state["flash_message"] = (
                    f"Successfully saved {len(valid_notes)} notes "
                    f"under {company_name}!"
                )

                st.session_state.company_note_entries = 1
                st.session_state.company_note_data = {}

                st.rerun()

            else:

                st.warning("Please add at least one note.")

    # ==========================================
    # FETCH ALL COMPANY NOTES
    # ==========================================

    notes = get_preparation_notes()

    if notes:

        notes_df = pd.DataFrame(
            notes,
            columns=[
                "ID",
                "Title",
                "Category",
                "Company",
                "Content",
                "Resource Link"
            ]
        )

        # ==========================================
        # NOTES OVERVIEW
        # ==========================================

        st.subheader("📊 Notes Overview")

        total_notes = len(notes_df)

        total_companies = notes_df["Company"].nunique()

        total_categories = notes_df["Category"].nunique()

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Notes", total_notes)

        col2.metric("Companies", total_companies)

        col3.metric("Categories", total_categories)

        st.divider()

        # ==========================================
        # SEARCH AND FILTER NOTES
        # ==========================================

        st.subheader("🔍 Find Your Company Notes")

        col1, col2 = st.columns(2)

        with col1:

            company_options = sorted(
                notes_df["Company"].dropna().unique().tolist()
            )

            selected_company = st.selectbox(
                "Filter by Company",
                ["All Companies"] + company_options
            )

        with col2:

            category_options = sorted(
                notes_df["Category"].dropna().unique().tolist()
            )

            selected_note_category = st.selectbox(
                "Filter by Category",
                ["All Categories"] + category_options
            )

        search_note = st.text_input(
            "Search by Note Title or Content"
        )

        filtered_notes = notes_df.copy()

        if selected_company != "All Companies":

            filtered_notes = filtered_notes[
                filtered_notes["Company"] == selected_company
            ]

        if selected_note_category != "All Categories":

            filtered_notes = filtered_notes[
                filtered_notes["Category"] == selected_note_category
            ]

        if search_note.strip():

            search_text = search_note.strip()

            filtered_notes = filtered_notes[
                filtered_notes["Title"].str.contains(
                    search_text,
                    case=False,
                    na=False
                )
                |
                filtered_notes["Content"].str.contains(
                    search_text,
                    case=False,
                    na=False
                )
            ]

        # ==========================================
        # DISPLAY COMPANY NOTES
        # ==========================================

        st.divider()

        st.subheader("📚 Your Saved Company Notes")

        if not filtered_notes.empty:

            for company_name in sorted(
                filtered_notes["Company"].dropna().unique()
            ):

                company_notes = filtered_notes[
                    filtered_notes["Company"] == company_name
                ]

                with st.expander(
                    f"🏢 {company_name} ({len(company_notes)} Notes)"
                ):

                    for _, row in company_notes.iterrows():

                        st.markdown(
                            f"### 📌 {row['Title']}"
                        )

                        st.caption(
                            f"Category: {row['Category']}"
                        )

                        st.write(row["Content"])

                        if row["Resource Link"]:

                            st.markdown(
                                f"[🔗 Open Resource]({row['Resource Link']})"
                            )

                        st.divider()

        else:

            st.info(
                "No notes found for the selected filters."
            )

        st.divider()

        # ==========================================
        # EDIT EXISTING NOTES
        # ==========================================

        st.subheader("✏️ Edit Company Notes")

        note_ids = notes_df["ID"].tolist()

        selected_note_id = st.selectbox(
            "Select Note to Edit",
            note_ids,
            format_func=lambda x: (
                f"{notes_df.loc[notes_df['ID'] == x, 'Company'].iloc[0]}"
                f" - {notes_df.loc[notes_df['ID'] == x, 'Title'].iloc[0]}"
            ),
            key="edit_company_note"
        )

        selected_note = notes_df[
            notes_df["ID"] == selected_note_id
        ].iloc[0]

        with st.form("edit_company_note_form"):

            edit_company = st.text_input(
                "Company Name",
                value=selected_note["Company"] or ""
            )

            edit_title = st.text_input(
                "Note Title",
                value=selected_note["Title"] or ""
            )

            existing_categories = list(
                dict.fromkeys(
                    note_categories
                    + notes_df["Category"].dropna().tolist()
                )
            )

            current_category = selected_note["Category"]

            edit_category_choice = st.selectbox(
                "Category",
                existing_categories + ["➕ Add Custom Category"],
                index=(
                    existing_categories.index(current_category)
                    if current_category in existing_categories
                    else 0
                )
            )

            if edit_category_choice == "➕ Add Custom Category":

                edit_category = st.text_input(
                    "Enter Custom Category"
                )

            else:

                edit_category = edit_category_choice

            edit_content = st.text_area(
                "Note Content",
                value=selected_note["Content"] or "",
                height=220
            )

            edit_resource = st.text_input(
                "Resource Link",
                value=selected_note["Resource Link"] or ""
            )

            update_note_button = st.form_submit_button(
                "Update Notes"
            )

            if update_note_button:

                if (
                    edit_company.strip()
                    and edit_title.strip()
                    and edit_category.strip()
                    and edit_content.strip()
                ):

                    update_preparation_note(
                        selected_note_id,
                        edit_title.strip(),
                        edit_category.strip(),
                        edit_company.strip(),
                        edit_content.strip(),
                        edit_resource.strip()
                    )

                    show_message_and_rerun("Notes updated successfully!")

                else:

                    st.warning(
                        "Please fill in all required fields."
                    )

        st.divider()

        # ==========================================
        # DELETE COMPANY NOTES
        # ==========================================

        st.subheader("🗑️ Delete Company Notes")

        delete_note_id = st.selectbox(
            "Select Note to Delete",
            note_ids,
            format_func=lambda x: (
                f"{notes_df.loc[notes_df['ID'] == x, 'Company'].iloc[0]}"
                f" - {notes_df.loc[notes_df['ID'] == x, 'Title'].iloc[0]}"
            ),
            key="delete_company_note"
        )

        confirm_delete_note = st.checkbox(
            "I confirm that I want to delete this note."
        )

        if st.button("Delete Selected Note"):

            if confirm_delete_note:

                delete_preparation_note(delete_note_id)

                st.session_state["show_undo"] = True

                st.rerun()

            else:

                st.warning(
                    "Please confirm before deleting the note."
                )

    else:

        st.info(
            "No company notes added yet. "
            "Add your first company preparation note above!"
        )