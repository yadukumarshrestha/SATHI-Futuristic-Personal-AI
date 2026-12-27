"""Small request checks for the localhost-only development server."""
from urllib.parse import urlsplit

_ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}


def allowed_host(value: str, port: int) -> bool:
    """Reject unexpected Host headers (including DNS-rebinding hostnames)."""
    if not value:
        return False
    try:
        parsed = urlsplit("//" + value)
        return (
            parsed.hostname in _ALLOWED_HOSTS
            and parsed.port in (None, port)
            and parsed.username is None
            and parsed.password is None
            and parsed.path == ""
        )
    except ValueError:
        return False


def allowed_origin(value: str, port: int) -> bool:
    """Allow only same-machine HTTP origins; absent Origin is for CLI clients."""
    if value is None:
        return True
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme == "http"
            and parsed.hostname in _ALLOWED_HOSTS
            and parsed.port == port
            and parsed.username is None
            and parsed.password is None
            and parsed.path in ("", "/")
            and not parsed.query
            and not parsed.fragment
        )
    except ValueError:
        return False
