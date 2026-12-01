"""Trust helpers for displaying scholarship application destinations."""
from urllib.parse import urlparse


def is_verified_https_url(url, verification_status="Demo"):
    """Return True only for HTTPS links on explicitly verified records."""
    try:
        parsed = urlparse(str(url or "").strip())
        host = (parsed.hostname or "").lower().rstrip(".")
        verified = str(verification_status or "").strip().casefold() in {
            "verified", "موثق", "متحقق"
        }
        return (
            verified
            and parsed.scheme == "https"
            and bool(host)
            and parsed.username is None
            and parsed.password is None
            and host != "example.org"
            and not host.endswith(".example.org")
        )
    except (TypeError, ValueError):
        return False
