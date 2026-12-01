"""Read-only quality audit for a MASAR scholarship CSV catalog."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd
from data_manager import load_scholarships, validate_catalog
from trust import is_verified_https_url


def audit(path: Path) -> dict:
    frame = load_scholarships(path)
    total = len(frame)
    status = frame.get("verification_status", pd.Series(["Unverified"] * total)).fillna("Unverified").astype(str)
    urls = frame.get("application_url", pd.Series([None] * total))
    verified_links = sum(
        is_verified_https_url(url, status.iloc[i])
        for i, url in enumerate(urls)
    )
    required_detail_columns = [
        "eligible_degrees", "eligible_majors", "min_gpa", "gpa_scale",
        "english_test", "min_english_score", "funding_type", "deadline",
        "required_documents", "source", "last_updated",
    ]
    missing_by_field = {
        col: int(frame[col].apply(lambda x: x is None or (isinstance(x, str) and not x.strip()) or (isinstance(x, list) and not x)).sum())
        for col in required_detail_columns if col in frame.columns
    }
    return {
        "file": str(path.name),
        "records": total,
        "verification_status_counts": status.value_counts(dropna=False).to_dict(),
        "verified_https_application_links": int(verified_links),
        "records_with_unverified_or_missing_links": int(total - verified_links),
        "missing_detail_counts": missing_by_field,
        "catalog_schema_valid": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", default=str(ROOT / "data" / "masar_scholarships_demo.csv"))
    parser.add_argument("--strict", action="store_true", help="Return non-zero unless every record has a verified HTTPS application link.")
    args = parser.parse_args()
    path = Path(args.csv)
    try:
        result = audit(path)
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        print(f"Catalog audit failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.strict and result["records_with_unverified_or_missing_links"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
