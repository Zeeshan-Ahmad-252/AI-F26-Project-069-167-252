from datetime import datetime
from pathlib import Path
import pandas as pd


def render_terminal_plan(plan_result: dict, available_hours: float) -> None:
    """Print the revision schedule and shortage alerts in the terminal."""
    df: pd.DataFrame = plan_result["scheduled_df"]

    print("\n" + "=" * 68)
    print("SMART STUDY & EXAM REVISION PLANNER - TODAY'S SCHEDULE")
    print("=" * 68)
    print(f"Available Hours Today : {available_hours:.1f}h")
    print(f"Total Required Hours  : {plan_result['total_required_hours']:.1f}h")
    print(f"Allocated Hours Today   : {plan_result['allocated_hours']:.1f}h")

    if plan_result["has_shortage"]:
        print(
            f"[ALERT] Time shortage detected: {plan_result['shortage_hours']:.1f}h short for full coverage today."
        )
        print("        Tip: Increase daily study hours or focus on top-ranked Hard/urgent topics first.")
    else:
        print("[OK] Available study hours cover today's recommended topic load.")

    if df.empty:
        print("\nAll syllabus topics are marked Completed! Great job.")
        print("=" * 68)
        return

    display_cols = [
        "subject",
        "topic",
        "difficulty",
        "days_left",
        "priority_score",
        "allocated_hours",
        "status_note",
    ]
    print("\n" + df[display_cols].to_string(index=True))
    print("=" * 68)


def export_markdown_plan(
    plan_result: dict,
    available_hours: float,
    output_path: str = "daily_study_plan.md",
) -> str:
    """Write the current study schedule to daily_study_plan.md."""
    df: pd.DataFrame = plan_result["scheduled_df"]
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = [
        "# Daily Study & Exam Revision Plan",
        f"- **Generated:** {now_str}",
        f"- **Available Study Hours:** {available_hours:.1f}h",
        f"- **Total Required Hours:** {plan_result['total_required_hours']:.1f}h",
        f"- **Allocated Today:** {plan_result['allocated_hours']:.1f}h",
        "",
    ]

    if plan_result["has_shortage"]:
        lines.extend(
            [
                "> **Shortage Warning:** Required hours exceed today's available study time by "
                f"**{plan_result['shortage_hours']:.1f}h**. High-priority topics have been placed first.",
                "",
            ]
        )

    if df.empty:
        lines.append("All topics in `syllabus.csv` are completed.")
    else:
        lines.extend(
            [
                "| Rank | Subject | Topic | Difficulty | Days Left | Priority Score | Allocated (h) | Plan Status |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for idx, row in df.iterrows():
            lines.append(
                f"| {idx + 1} | {row['subject']} | {row['topic']} | {row['difficulty']} | "
                f"{int(row['days_left'])} | {row['priority_score']:.2f} | "
                f"{row['allocated_hours']:.1f} | {row['status_note']} |"
            )

    Path(output_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path


def mark_topic_progress(
    full_df: pd.DataFrame,
    csv_path: str = "syllabus.csv",
) -> pd.DataFrame:
    """Let the user mark a topic Completed or increment its revision count, then save CSV."""
    if full_df.empty:
        print("Syllabus is empty.")
        return full_df

    print("\nSelect a topic index to update progress:")
    for idx, row in full_df.iterrows():
        print(
            f"  [{idx}] {row['subject']} - {row['topic']} "
            f"(Status: {row['status']}, Revisions: {row['revisions_done']})"
        )

    raw_idx = input("Enter row number (or press Enter to cancel): ").strip()
    if not raw_idx:
        return full_df

    if not raw_idx.isdigit() or int(raw_idx) not in full_df.index:
        print("Invalid row index.")
        return full_df

    row_idx = int(raw_idx)
    action = input("Mark as (C)ompleted or add (R)evision? [C/R]: ").strip().upper()

    updated_df = full_df.copy()
    if action == "C":
        updated_df.loc[row_idx, "status"] = "Completed"
        updated_df.loc[row_idx, "revisions_done"] = int(updated_df.loc[row_idx, "revisions_done"]) + 1
    elif action == "R":
        updated_df.loc[row_idx, "revisions_done"] = int(updated_df.loc[row_idx, "revisions_done"]) + 1
    else:
        print("Unknown option. No changes made.")
        return full_df

    save_df = updated_df.drop(columns=["exam_date_parsed"], errors="ignore")
    save_df.to_csv(csv_path, index=False)
    print(f"Updated '{csv_path}' successfully.")
    return updated_df