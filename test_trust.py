from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from trust import is_verified_https_url


def test_unverified_record_never_exposes_link():
    assert not is_verified_https_url("https://university.example/apply", "Demo")


def test_example_domain_is_never_exposed_even_if_marked_verified():
    assert not is_verified_https_url("https://example.org/apply", "Verified")
    assert not is_verified_https_url("https://sub.example.org/apply", "Verified")


def test_http_url_is_rejected():
    assert not is_verified_https_url("http://university.edu/apply", "Verified")


def test_verified_https_url_is_allowed():
    assert is_verified_https_url("https://university.edu/apply", "Verified")
