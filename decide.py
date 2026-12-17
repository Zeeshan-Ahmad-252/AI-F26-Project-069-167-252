from datetime import datetime
import numpy as np
import pandas as pd

DIFFICULTY_WEIGHT = {
    "Hard": 3.0,
    "Medium": 2.0,
    "Easy": 1.0,
}

RECOMMENDED_HOURS = {
    "Hard": 2.0,
    "Medium": 1.5,
    "Easy": 1.0,
}


def plan_revision_schedule(pending_df: pd.DataFrame, available_hours: float) -> dict:
    """Score pending topics, allocate daily study slots, and detect time shortages."""
    if pending_df.empty:
        return {
            "scheduled_df": pd.DataFrame(),
            "total_required_hours": 0.0,
            "allocated_hours": 0.0,
            "shortage_hours": 0.0,
            "has_shortage": False,
        }

    df = pending_df.copy()
    today = pd.Timestamp(datetime.today().date())

    df["days_left"] = (df["exam_date_parsed"] - today).dt.days
    effective_days = np.maximum(df["days_left"].to_numpy(), 1)

    weights = df["difficulty"].map(DIFFICULTY_WEIGHT).to_numpy(dtype=float)
    revisions = df["revisions_done"].to_numpy(dtype=float)

    raw_scores = (weights * 12.0) / effective_days - (revisions * 1.5)
    df["priority_score"] = np.round(np.maximum(raw_scores, 0.5), 2)

    df["required_hours"] = df["difficulty"].map(RECOMMENDED_HOURS).astype(float)

    df = df.sort_values(
        by=["priority_score", "days_left", "difficulty"],
        ascending=[False, True, True],
    ).reset_index(drop=True)

    remaining_budget = float(available_hours)
    allocated_list = []

    for req_h in df["required_hours"]:
        if remaining_budget <= 0:
            allocated_list.append(0.0)
        elif remaining_budget >= req_h:
            allocated_list.append(round(req_h, 2))
            remaining_budget = round(remaining_budget - req_h, 2)
        else:
            allocated_list.append(round(remaining_budget, 2))
            remaining_budget = 0.0

    df["allocated_hours"] = allocated_list
    df["status_note"] = np.where(
        df["allocated_hours"] >= df["required_hours"],
        "Scheduled",
        np.where(df["allocated_hours"] > 0, "Partial Slot", "Deferred (No Time Left)"),
    )

    total_required = round(float(df["required_hours"].sum()), 2)
    allocated_total = round(float(df["allocated_hours"].sum()), 2)
    shortage_hours = round(max(0.0, total_required - float(available_hours)), 2)

    return {
        "scheduled_df": df,
        "total_required_hours": total_required,
        "allocated_hours": allocated_total,
        "shortage_hours": shortage_hours,
        "has_shortage": shortage_hours > 0,
    }