"""Read the operator-configured dashboard origin for outbound account links."""
import os
from urllib.parse import urlsplit


def public_origin() -> str | None:
    value = os.getenv("VARIANT_PUBLIC_URL", "").strip()
    if not value or any(char.isspace() or char in "\\?#" for char in value):
        return None
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError:
        return None
    host = url.hostname
    loopback = url.scheme == "http" and host in {"localhost", "127.0.0.1", "::1"}
    if (not host or port == 0 or (url.scheme != "https" and not loopback)
            or url.username is not None or url.password is not None or url.path not in {"", "/"}):
        return None
    authority = f"[{host}]" if ":" in host else host
    if port is not None and port != (443 if url.scheme == "https" else 80):
        authority += f":{port}"
    return f"{url.scheme}://{authority}"
