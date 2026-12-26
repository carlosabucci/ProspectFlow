"""Guard the local HTTP boundary without changing application routes."""

from hmac import compare_digest
from urllib.parse import urlsplit

from flask import Flask, Response, abort, request

LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def _authority(value: str, scheme: str) -> tuple[str, int] | None:
    try:
        parsed = urlsplit(f"{scheme}://{value}")
        if (
            not parsed.hostname
            or parsed.username is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
            or any(char.isspace() for char in value)
        ):
            return None
        return parsed.hostname, parsed.port or (443 if scheme == "https" else 80)
    except ValueError:
        return None


def register_local_access(app: Flask) -> None:
    @app.before_request
    def validate_request() -> Response | None:
        scheme = request.scheme
        authority = _authority(request.host, scheme)
        allowed_hosts = app.config.get("LOCAL_ALLOWED_HOSTS", LOOPBACK_HOSTS)
        port = app.config.get("LOCAL_BIND_PORT")
        if authority is None or authority[0] not in allowed_hosts:
            abort(400, "Host not allowed")
        if port is not None and authority[1] != port:
            abort(400, "Port not allowed")

        origin = request.headers.get("Origin")
        if origin is not None:
            origin_scheme, separator, origin_host = origin.partition("://")
            if (
                not separator
                or origin_scheme != scheme
                or _authority(origin_host, scheme) != authority
            ):
                abort(403, "Origin not allowed")
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            if request.headers.get("Sec-Fetch-Site") not in {None, "same-origin"}:
                abort(403, "Cross-origin changes are not allowed")

        token = app.config.get("LOCAL_LAN_TOKEN")
        if isinstance(token, str):
            auth = request.authorization
            if (
                auth is None
                or auth.type != "basic"
                or auth.username != "prospectflow"
                or not compare_digest((auth.password or "").encode(), token.encode())
            ):
                return Response(
                    "Private ProspectFlow workspace",
                    status=401,
                    headers={"WWW-Authenticate": 'Basic realm="ProspectFlow", charset="UTF-8"'},
                )
        return None

    @app.after_request
    def local_response(response: Response) -> Response:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        if app.config.get("LOCAL_LAN_TOKEN") and response.mimetype != "text/event-stream":
            response.headers["Cache-Control"] = "no-store"
        return response
