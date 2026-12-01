from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.validate_catalog import audit


def test_demo_catalog_audit_reports_no_verified_application_links():
    result = audit(ROOT / "data" / "masar_scholarships_demo.csv")
    assert result["records"] == 20
    assert result["verified_https_application_links"] == 0
    assert result["records_with_unverified_or_missing_links"] == 20
    assert result["catalog_schema_valid"] is True
