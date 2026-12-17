from pathlib import Path
import pandas as pd
import streamlit as st
from act import export_markdown_plan
from decide import plan_revision_schedule
from perceive import get_pending_topics, load_syllabus

CSV_PATH = "syllabus.csv"
MD_PATH = "daily_study_plan.md"

st.set_page_config(
    page_title="Smart Study & Exam Revision Planner",
    page_icon="📚",
    layout="wide",
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.8rem;
            padding-bottom: 2.5rem;
            max-width: 1150px;
        }
        .header-card {
            background: linear-gradient(135deg, #161b26 0%, #222b3d 100%);
            border: 1px solid #303b52;
            border-radius: 12px;
            padding: 18px 22px;
            margin-bottom: 18px;
        }
        .header-title {
            font-size: 1.65rem;
            font-weight: 700;
            margin: 0;
            color: #f8fafc;
        }
        .header-sub {
            color: #cbd5e1;
            margin: 4px 0 0 0;
            font-size: 0.95rem;
        }
        .metric-box {
            background-color: #161b26;
            border: 1px solid #2b3548;
            border-radius: 10px;
            padding: 14px 16px;
        }
        .metric-label {
            color: #94a3b8;
            font-size: 0.82rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        .metric-value {
            color: #f8fafc;
            font-size: 1.45rem;
            font-weight: 700;
            margin-top: 2px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def save_syllabus_df(df: pd.DataFrame, csv_path: str = CSV_PATH) -> None:
    clean_df = df.drop(columns=["exam_date_parsed"], errors="ignore").copy()
    clean_df.to_csv(csv_path, index=False)


st.markdown(
    """
    <div class="header-card">
        <p class="header-title">Smart Study &amp; Exam Revision Planner Agent</p>
        <p class="header-sub">Perceive (<code>syllabus.csv</code>) &rarr; Decide (Priority Score &amp; Slots) &rarr; Act (Schedule &amp; Progress)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Load syllabus
try:
    full_df = load_syllabus(CSV_PATH)
except Exception as e:
    st.error(f"Error loading {CSV_PATH}: {e}")
    st.stop()

# Sidebar controls
st.sidebar.header("Study Controls")
available_hours = st.sidebar.slider(
    "Available study hours today",
    min_value=0.5,
    max_value=14.0,
    value=4.0,
    step=0.5,
)

total_topics = len(full_df)
completed_count = int((full_df["status"] == "Completed").sum()) if total_topics > 0 else 0
pending_count = total_topics - completed_count
progress_ratio = (completed_count / total_topics) if total_topics > 0 else 0.0

st.sidebar.divider()
st.sidebar.subheader("Course Completion")
st.sidebar.progress(progress_ratio, text=f"{completed_count}/{total_topics} Completed")

if total_topics > 0 and pending_count == 0:
    st.sidebar.warning("All topics are currently Completed.")
    if st.sidebar.button("Reset All Topics to Pending", use_container_width=True):
        full_df["status"] = "Pending"
        save_syllabus_df(full_df, CSV_PATH)
        st.rerun()

# Perceive & Decide
pending_df = get_pending_topics(full_df)
plan_result = plan_revision_schedule(pending_df, available_hours)
scheduled_df = plan_result["scheduled_df"]

# Top metric cards
m1, m2, m3, m4 = st.columns(4)
with m1:
    st.markdown(
        f'<div class="metric-box"><div class="metric-label">Available Today</div><div class="metric-value">{available_hours:.1f}h</div></div>',
        unsafe_allow_html=True,
    )
with m2:
    st.markdown(
        f'<div class="metric-box"><div class="metric-label">Required Load</div><div class="metric-value">{plan_result["total_required_hours"]:.1f}h</div></div>',
        unsafe_allow_html=True,
    )
with m3:
    st.markdown(
        f'<div class="metric-box"><div class="metric-label">Allocated Today</div><div class="metric-value">{plan_result["allocated_hours"]:.1f}h</div></div>',
        unsafe_allow_html=True,
    )
with m4:
    st.markdown(
        f'<div class="metric-box"><div class="metric-label">Pending Topics</div><div class="metric-value">{pending_count}/{total_topics}</div></div>',
        unsafe_allow_html=True,
    )

st.write("")

if plan_result["has_shortage"]:
    st.warning(
        f"**Time Shortage Alert:** You are short by **{plan_result['shortage_hours']:.1f}h** for full coverage today. "
        "High-priority topics have been placed at the top."
    )
elif not scheduled_df.empty:
    st.success("Available study hours cover today's recommended revision load.")

# Act: Today's Schedule
st.subheader("Today's Prioritized Study Plan")

if scheduled_df.empty:
    st.info("All syllabus topics are marked **Completed**! Use **Update Topic Progress** below to move any topic back to **Pending**, reset all topics, or add a new topic.")
else:
    display_cols = [
        "subject",
        "topic",
        "difficulty",
        "exam_date",
        "days_left",
        "revisions_done",
        "priority_score",
        "allocated_hours",
        "status_note",
    ]
    st.dataframe(
        scheduled_df[display_cols],
        use_container_width=True,
        hide_index=True,
    )

exp_col1, exp_col2 = st.columns([1, 3])
with exp_col1:
    if st.button("Export daily_study_plan.md", use_container_width=True):
        saved = export_markdown_plan(plan_result, available_hours, MD_PATH)
        st.success(f"Saved to `{saved}`")
with exp_col2:
    if Path(MD_PATH).exists():
        st.caption(f"Report file ready: `{MD_PATH}`")

st.divider()

# Tabs for updating progress and adding new topics
tab1, tab2 = st.tabs(["Update Topic Progress", "Add New Topic"])

with tab1:
    if full_df.empty:
        st.info("No topics found in `syllabus.csv`. Add a topic in the second tab.")
    else:
        options = {
            idx: f"[{row['status']}] {row['subject']} — {row['topic']} (Difficulty: {row['difficulty']}, Revisions: {row['revisions_done']})"
            for idx, row in full_df.iterrows()
        }
        selected_idx = st.selectbox(
            "Select any topic (Pending or Completed):",
            options=list(options.keys()),
            format_func=lambda x: options[x],
        )

        b1, b2, b3 = st.columns(3)
        if b1.button("Mark Completed", use_container_width=True):
            full_df.loc[selected_idx, "status"] = "Completed"
            full_df.loc[selected_idx, "revisions_done"] = int(full_df.loc[selected_idx, "revisions_done"]) + 1
            save_syllabus_df(full_df, CSV_PATH)
            st.rerun()

        if b2.button("Move Back to Pending (Re-add)", use_container_width=True):
            full_df.loc[selected_idx, "status"] = "Pending"
            save_syllabus_df(full_df, CSV_PATH)
            st.rerun()

        if b3.button("Add +1 Revision", use_container_width=True):
            full_df.loc[selected_idx, "revisions_done"] = int(full_df.loc[selected_idx, "revisions_done"]) + 1
            save_syllabus_df(full_df, CSV_PATH)
            st.rerun()

        st.caption("Full Syllabus Overview")
        overview_cols = ["subject", "topic", "difficulty", "exam_date", "revisions_done", "status"]
        st.dataframe(full_df[overview_cols], use_container_width=True, hide_index=True)

with tab2:
    with st.form("add_topic_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        new_subject = c1.text_input("Subject", placeholder="e.g., Operating Systems")
        new_topic = c2.text_input("Topic", placeholder="e.g., Deadlocks & Bankers Algorithm")

        c3, c4, c5 = st.columns(3)
        new_difficulty = c3.selectbox("Difficulty", ["Hard", "Medium", "Easy"])
        new_exam_date = c4.text_input("Exam Date (YYYY-MM-DD)", value="2026-12-26")
        new_status = c5.selectbox("Initial Status", ["Pending", "Completed"])

        submitted = st.form_submit_button("Add Topic to Syllabus")
        if submitted:
            if not new_subject.strip() or not new_topic.strip():
                st.error("Subject aur Topic dono fill karein.")
            else:
                new_row = pd.DataFrame(
                    [
                        {
                            "subject": new_subject.strip(),
                            "topic": new_topic.strip(),
                            "difficulty": new_difficulty,
                            "exam_date": new_exam_date.strip(),
                            "revisions_done": 0,
                            "status": new_status,
                        }
                    ]
                )
                combined_df = pd.concat(
                    [full_df.drop(columns=["exam_date_parsed"], errors="ignore"), new_row],
                    ignore_index=True,
                )
                combined_df.to_csv(CSV_PATH, index=False)
                st.success(f"Added **{new_topic.strip()}** ({new_status}) to `{CSV_PATH}`!")
                st.rerun()