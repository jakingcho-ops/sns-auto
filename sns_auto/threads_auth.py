"""Secure local helper for Threads OAuth token setup.

Secrets are entered with terminal echo disabled, sent only to Meta's official
Threads OAuth endpoints, and written directly to the ignored project .env file.
No secret values or API response bodies are printed or logged.
"""

from __future__ import annotations

import getpass
import http.server
import os
import re
import secrets
import time
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from sns_auto.config import (
    _get_env_path,
    get_threads_app_id,
    get_threads_redirect_uri,
)

AUTH_URL = "https://threads.com/oauth/authorize"
TOKEN_URL = "https://graph.threads.com/oauth/access_token"
LONG_LIVED_URL = "https://graph.threads.com/access_token"
LOCAL_CALLBACK_HOST = "127.0.0.1"
LOCAL_CALLBACK_PORT = 8765
LOCAL_CALLBACK_PATH = "/auth/callback"


def local_callback_uri() -> str:
    """Candidate loopback URI; Meta must accept it before OAuth can use it."""
    return f"http://{LOCAL_CALLBACK_HOST}:{LOCAL_CALLBACK_PORT}{LOCAL_CALLBACK_PATH}"


class _OAuthCallbackHandler(http.server.BaseHTTPRequestHandler):
    """Capture only OAuth response parameters; never log the URL or auth code."""

    server_version = "LocalOAuthCallback"
    sys_version = ""

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != LOCAL_CALLBACK_PATH:
            self.send_error(404)
            return

        query = parse_qs(parsed.query)
        state = query.get("state", [""])[0]
        code = query.get("code", [""])[0]
        error = query.get("error", [""])[0]
        self.server.oauth_result = {"state": state, "code": code, "error": error}

        body = (
            "<html><meta charset='utf-8'><title>Threads authorization</title>"
            "<p>Threads 인증 응답을 받았습니다. 이 창을 닫고 실행 중인 터미널로 돌아가세요.</p></html>"
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format: str, *_args) -> None:
        # BaseHTTPRequestHandler would otherwise log the request target (including code/state).
        return


def receive_oauth_callback(state: str, timeout_seconds: int = 300) -> dict[str, str]:
    """Wait for one local OAuth callback, then immediately stop the server."""
    try:
        server = http.server.HTTPServer(
            (LOCAL_CALLBACK_HOST, LOCAL_CALLBACK_PORT), _OAuthCallbackHandler
        )
    except OSError:
        raise RuntimeError(
            "로컬 콜백 포트를 열 수 없습니다. 포트 사용 여부와 Windows 방화벽을 확인해주세요."
        ) from None
    server.oauth_result = None
    deadline = time.monotonic() + timeout_seconds
    try:
        while server.oauth_result is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RuntimeError("OAuth callback 시간 초과. 다시 시작해주세요.")
            server.timeout = min(1.0, remaining)
            server.handle_request()
        result = server.oauth_result
    finally:
        server.server_close()

    if not secrets.compare_digest(result.get("state", ""), state):
        raise RuntimeError("state 값이 일치하지 않습니다. 보안을 위해 중단했습니다.")
    if result.get("error"):
        raise RuntimeError("Threads 권한 승인이 취소되었거나 거절되었습니다.")
    if not result.get("code"):
        raise RuntimeError("OAuth 응답에 인증 코드가 없습니다.")
    return result


def build_authorization_url(app_id: str, redirect_uri: str, state: str) -> str:
    """Build official OAuth URL with the minimum permissions required to post."""
    query = urlencode(
        {
            "client_id": app_id,
            "redirect_uri": redirect_uri,
            "scope": "threads_basic,threads_content_publish",
            "response_type": "code",
            "state": state,
        }
    )
    return f"{AUTH_URL}?{query}"


def _write_env_values(path: Path, values: dict[str, str]) -> None:
    """Update selected keys in .env without printing values or touching other keys."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = path.read_text(encoding="utf-8-sig").splitlines() if path.exists() else []
    updates = dict(values)
    output: list[str] = []
    for line in lines:
        match = re.match(r"^\s*([A-Z0-9_]+)\s*=", line)
        if match and match.group(1) in updates:
            key = match.group(1)
            output.append(f"{key}={updates.pop(key)}")
        else:
            output.append(line)
    if output and output[-1].strip():
        output.append("")
    output.extend(f"{key}={value}" for key, value in updates.items())
    path.write_text("\n".join(output) + "\n", encoding="utf-8")


def _post_for_json(url: str, data: dict[str, str]) -> dict:
    """POST form data; never expose request credentials or response body."""
    try:
        response = requests.post(url, data=data, timeout=30)
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError("Meta 토큰 교환에 실패했습니다. 네트워크와 설정을 확인해주세요.") from None

    if not response.ok or not isinstance(payload, dict):
        raise RuntimeError("Meta가 토큰 교환을 거절했습니다. 앱 ID, 권한, 코드, Redirect URI를 확인해주세요.")
    return payload


def exchange_authorization_code(
    *,
    app_id: str,
    app_secret: str,
    redirect_uri: str,
    code: str,
) -> tuple[str, str]:
    """Exchange a one-time authorization code for a short-lived token and user ID."""
    payload = _post_for_json(
        TOKEN_URL,
        {
            "client_id": app_id,
            "client_secret": app_secret,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
            "code": code,
        },
    )
    token = payload.get("access_token")
    user_id = payload.get("user_id")
    if not isinstance(token, str) or not token or not user_id:
        raise RuntimeError("Meta 응답에 필요한 값이 없습니다. 다시 인증해야 할 수 있습니다.")
    return token, str(user_id)


def exchange_for_long_lived_token(*, short_token: str, app_secret: str) -> str:
    """Exchange an unexpired short-lived token for a long-lived token via HTTPS GET."""
    try:
        response = requests.get(
            LONG_LIVED_URL,
            params={
                "grant_type": "th_exchange_token",
                "client_secret": app_secret,
                "access_token": short_token,
            },
            timeout=30,
        )
        payload = response.json()
    except (requests.RequestException, ValueError):
        raise RuntimeError("장기 토큰 교환에 실패했습니다. 단기 토큰이 만료되지 않았는지 확인해주세요.") from None

    token = payload.get("access_token") if isinstance(payload, dict) else None
    if not response.ok or not isinstance(token, str) or not token:
        raise RuntimeError("장기 토큰 교환에 실패했습니다. 단기 토큰이 만료되지 않았는지 확인해주세요.")
    return token


def main() -> int:
    app_id = get_threads_app_id()
    redirect_uri = get_threads_redirect_uri()
    if not app_id or not redirect_uri:
        print("THREADS_APP_ID와 THREADS_REDIRECT_URI를 .env에 먼저 설정해주세요.")
        return 2

    if redirect_uri != local_callback_uri():
        print("현재 도우미는 로컬 콜백 URI만 지원합니다.")
        print("대시보드에 아래 주소가 정확히 등록되고 Meta가 허용한 뒤에만 .env에 입력하세요:")
        print(local_callback_uri())
        return 2

    state = os.urandom(24).hex()
    auth_url = build_authorization_url(app_id, redirect_uri, state)
    print("Meta에서 Threads 권한을 승인하면 이 프로그램이 로컬 콜백으로 인증 코드를 받습니다.")
    print("승인 URL (Threads App ID와 등록 Redirect URI 포함):")
    print(auth_url)
    print("브라우저에서 URL을 열어 직접 로그인하고 권한을 승인하세요.")

    try:
        callback = receive_oauth_callback(state)
    except RuntimeError as exc:
        print(str(exc))
        return 2

    app_secret = getpass.getpass("Threads App Secret (입력값은 숨김): ").strip()
    if not app_secret:
        print("App Secret이 비어 있어 중단했습니다.")
        return 2

    try:
        short_token, user_id = exchange_authorization_code(
            app_id=app_id,
            app_secret=app_secret,
            redirect_uri=redirect_uri,
            code=callback["code"],
        )
        long_token = exchange_for_long_lived_token(
            short_token=short_token,
            app_secret=app_secret,
        )
    except RuntimeError as exc:
        print(str(exc))
        return 1

    _write_env_values(
        _get_env_path(),
        {
            "THREADS_ACCESS_TOKEN": long_token,
            "THREADS_USER_ID": user_id,
            "THREADS_APP_SECRET": app_secret,
        },
    )
    print("Threads 장기 토큰과 사용자 ID를 .env에 안전하게 저장했습니다. 값은 출력하지 않았습니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())