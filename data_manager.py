import json
from pathlib import Path

import pandas as pd

LIST_COLUMNS = {"eligible_degrees", "eligible_majors", "required_documents"}

def _parse_list(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, list):
        return value
    try:
        parsed = json.loads(str(value))
        return parsed if isinstance(parsed, list) else [str(parsed)]
    except (json.JSONDecodeError, TypeError):
        return [item.strip() for item in str(value).split(",") if item.strip()]

def validate_catalog(frame):
    """Validate the minimum catalog contract without inventing missing facts."""
    required = {"scholarship_id", "scholarship_name", "country", "university", "study_level"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError("Missing required scholarship columns: " + ", ".join(missing))
    if frame["scholarship_id"].isna().any() or frame["scholarship_id"].astype(str).str.strip().eq("").any():
        raise ValueError("Every scholarship must have a non-empty scholarship_id")
    normalized_ids = frame["scholarship_id"].astype(str).str.strip()
    if normalized_ids.duplicated().any():
        raise ValueError("Duplicate scholarship_id values are not allowed")
    if frame["scholarship_name"].isna().any() or frame["scholarship_name"].astype(str).str.strip().eq("").any():
        raise ValueError("Every scholarship must have a non-empty scholarship_name")
    return True


def load_scholarships(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"لم يتم العثور على ملف المنح: {path}")
    frame = pd.read_csv(path, encoding="utf-8-sig")
    validate_catalog(frame)
    for column in LIST_COLUMNS:
        if column in frame.columns:
            frame[column] = frame[column].apply(_parse_list)
    return frame.astype(object).where(pd.notna(frame), None)
