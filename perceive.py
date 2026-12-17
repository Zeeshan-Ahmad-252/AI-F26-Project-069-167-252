from pathlib import Path
import pandas as pd

REQUIRED_COLUMNS = [
    "subject",
    "topic",
    "difficulty",
    "exam_date",
    "revisions_done",
    "status",
]
VALID_DIFFICULTIES = {"Easy", "Medium", "Hard"}


def load_syllabus(csv_path: str = "syllabus.csv") -> pd.DataFrame:
    """Load and validate syllabus.csv so downstream modules get clean data."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Syllabus file not found: {csv_path}")

    df = pd.read_csv(path)

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns in {csv_path}: {missing_cols}")

    if df.empty:
        return df

    df["subject"] = df["subject"].astype(str).str.strip()
    df["topic"] = df["topic"].astype(str).str.strip()
    df["difficulty"] = df["difficulty"].astype(str).str.strip().str.capitalize()
    df["status"] = df["status"].astype(str).str.strip().str.capitalize()
    df["revisions_done"] = pd.to_numeric(df["revisions_done"], errors="coerce").fillna(0).astype(int)
    df["exam_date_parsed"] = pd.to_datetime(df["exam_date"], errors="coerce")

    invalid_dates = df["exam_date_parsed"].isna()
    if invalid_dates.any():
        bad_rows = df.loc[invalid_dates, ["subject", "topic", "exam_date"]]
        raise ValueError(f"Invalid exam_date format (expected YYYY-MM-DD):\n{bad_rows}")

    invalid_diff = ~df["difficulty"].isin(VALID_DIFFICULTIES)
    if invalid_diff.any():
        bad_diff = df.loc[invalid_diff, ["subject", "topic", "difficulty"]]
        raise ValueError(f"Difficulty must be Easy, Medium, or Hard:\n{bad_diff}")

    return df


def get_pending_topics(df: pd.DataFrame) -> pd.DataFrame:
    """Return rows that are not marked Completed."""
    if df.empty:
        return df.copy()
    return df[df["status"] != "Completed"].copy()


def ask_daily_hours() -> float:
    """Prompt the user for positive daily available study hours."""
    while True:
        raw = input("Enter available study hours for today (e.g., 4): ").strip()
        try:
            hours = float(raw)
            if hours > 0:
                return hours
            print("Please enter a number greater than 0.")
        except ValueError:
            print("Invalid input. Please enter a numeric value like 3 or 4.5.")