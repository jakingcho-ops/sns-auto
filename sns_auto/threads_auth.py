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
import shutil
import subprocess
import queue
import threading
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


def _start_cloudflare_quick_tunnel(local_url: str) -> tuple[subprocess.Popen, str]:
    """Start cloudflared Quick Tunnel and capture its temporary HTTPS hostname."""
    executable = shutil.which("cloudflared")
    if not executable:
        candidate = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "cloudflared" / "cloudflared.exe"
        if candidate.is_file():
            executable = str(candidate)
    if not executable:
        raise RuntimeError(
            "cloudflared가 설치되지 않았습니다. Cloudflare 공식 Windows 설치 안내를 따라 설치 후 다시 실행하세요."
        )
    process = subprocess.Popen(
        [executable, "tunnel", "--url", local_url, "--no-autoupdate"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output: queue.Queue[str | None] = queue.Queue()
    stderr = process.stderr
    assert stderr is not None

    def collect_lines() -> None:
        for line in stderr:
            output.put(line)
        output.put(None)

    reader = threading.Thread(target=collect_lines, daemon=True)
    reader.start()
    deadline = time.monotonic() + 30
    url_pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
    # cloudflared prints the assigned tunnel URL in logs; do not echo those logs.
    while time.monotonic() < deadline and process.poll() is None:
        try:
            line = output.get(timeout=min(0.5, max(0.01, deadline - time.monotonic())))
        except queue.Empty:
            continue
        if line is None:
            break
        match = url_pattern.search(line)
        if match:
            return process, match.group(0)
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
    raise RuntimeError("임시 HTTPS 터널 URL을 받지 못했습니다. cloudflared 실행 상태를 확인하세요.")


def _stop_process(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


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
    if not app_id:
        print("THREADS_APP_ID를 .env에 먼저 설정해주세요.")
        return 2

    tunnel: subprocess.Popen | None = None
    state = os.urandom(24).hex()
    try:
        tunnel, base_url = _start_cloudflare_quick_tunnel(
            f"http://{LOCAL_CALLBACK_HOST}:{LOCAL_CALLBACK_PORT}"
        )
        redirect_uri = base_url + LOCAL_CALLBACK_PATH
        print("임시 HTTPS 리디렉션 주소가 생성되었습니다:")
        print(redirect_uri)
        print("Meta 앱의 Threads 설정에서 이 주소를 Valid OAuth Redirect URI로 등록하고 저장하세요.")
        print("Cloudflare Quick Tunnel은 임시 주소입니다. 이 실행 중에만 사용 가능합니다.")
        try:
            confirmation = input("Meta에서 주소가 저장된 것을 확인했으면 '저장됨'을 입력하세요: ").strip()
        except EOFError:
            print("터미널에서 입력을 받을 수 없어 tunnel을 종료했습니다. PowerShell에서 직접 다시 실행해주세요.")
            return 2
        if confirmation != "저장됨":
            print("저장을 확인하지 않아 인증을 시작하지 않았습니다.")
            return 2

        _write_env_values(_get_env_path(), {"THREADS_REDIRECT_URI": redirect_uri})
        auth_url = build_authorization_url(app_id, redirect_uri, state)
        print("Meta에서 Threads 권한을 승인하세요. 인증 URL을 채팅에 보내지 마세요.")
        print(auth_url)
        callback = receive_oauth_callback(state)

        app_secret = getpass.getpass("Threads App Secret (입력값은 숨김): ").strip()
        if not app_secret:
            print("App Secret이 비어 있어 중단했습니다.")
            return 2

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
    except RuntimeError as exc:
        print(str(exc))
        return 1
    except KeyboardInterrupt:
        print("사용자가 중단했습니다. 토큰을 교환하지 않았습니다.")
        return 130
    finally:
        _stop_process(tunnel)


if __name__ == "__main__":
    raise SystemExit(main())