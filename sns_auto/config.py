"""
SNS 자동 게시 프로그램 - 환경 설정 모듈

.env 파일에서 환경 변수를 읽어와 각 SNS의 API 토큰을 제공합니다.
"""

import os
from pathlib import Path
from typing import Optional


def _get_env_path() -> Path:
    """프로젝트 루트의 .env 파일 경로를 반환합니다."""
    return Path(__file__).resolve().parent.parent / ".env"


def load_env_file() -> None:
    """
    .env 파일을 읽어 환경 변수로 로드합니다.
    python-dotenv 라이브러리가 없을 경우 수동으로 파싱합니다.
    """
    env_path = _get_env_path()

    if not env_path.exists():
        print(f"[경고] .env 파일을 찾을 수 없습니다: {env_path}")
        print("[안내] .env.example을 .env로 복사한 후 토큰 값을 입력해주세요.")
        return

    try:
        # python-dotenv가 설치된 경우 사용
        from dotenv import load_dotenv
        load_dotenv(env_path)
        print(f"[정보] .env 파일 로드 완료: {env_path}")
        return
    except ImportError:
        pass

    # 수동 파싱 (fallback)
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip("\"'")
            if key and value:  # 값이 있을 때만 설정
                os.environ.setdefault(key, value)


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """환경 변수 값을 반환합니다."""
    return os.getenv(key, default)


# =============================================
# SNS별 토큰 및 설정 (함수로 제공 - 호출 시점에 .env에서 읽음)
# =============================================

def get_threads_access_token() -> Optional[str]:
    """Threads 액세스 토큰을 반환합니다."""
    return get_env("THREADS_ACCESS_TOKEN")


def get_threads_user_id() -> Optional[str]:
    """Threads 사용자 ID를 반환합니다."""
    return get_env("THREADS_USER_ID")


def get_threads_app_secret() -> Optional[str]:
    """Threads 앱 시크릿을 반환합니다."""
    return get_env("THREADS_APP_SECRET")


def get_threads_app_id() -> Optional[str]:
    """Threads 앱 ID를 반환합니다."""
    return get_env("THREADS_APP_ID")


def get_threads_redirect_uri() -> Optional[str]:
    """Threads OAuth에 등록된 Redirect URI를 반환합니다."""
    return get_env("THREADS_REDIRECT_URI")


def get_instagram_access_token() -> Optional[str]:
    """Instagram 액세스 토큰을 반환합니다."""
    return get_env("INSTAGRAM_ACCESS_TOKEN")


def get_instagram_account_id() -> Optional[str]:
    """Instagram 계정 ID를 반환합니다."""
    return get_env("INSTAGRAM_ACCOUNT_ID")


def get_instagram_app_secret() -> Optional[str]:
    """Instagram 앱 시크릿을 반환합니다."""
    return get_env("INSTAGRAM_APP_SECRET")


def get_naver_client_id() -> Optional[str]:
    """네이버 클라이언트 ID를 반환합니다."""
    return get_env("NAVER_CLIENT_ID")


def get_naver_client_secret() -> Optional[str]:
    """네이버 클라이언트 시크릿을 반환합니다."""
    return get_env("NAVER_CLIENT_SECRET")


def get_naver_blog_id() -> Optional[str]:
    """네이버 블로그 ID를 반환합니다."""
    return get_env("NAVER_BLOG_ID")


def get_naver_access_token() -> Optional[str]:
    """네이버 액세스 토큰을 반환합니다."""
    return get_env("NAVER_ACCESS_TOKEN")


def get_naver_refresh_token() -> Optional[str]:
    """네이버 리프레시 토큰을 반환합니다."""
    return get_env("NAVER_REFRESH_TOKEN")


def get_discord_bot_token() -> Optional[str]:
    """Discord 봇 토큰을 반환합니다."""
    return get_env("DISCORD_BOT_TOKEN")


def get_discord_channel_id() -> Optional[int]:
    """Discord 지정 채널 ID를 정수로 반환합니다."""
    value = get_env("DISCORD_CHANNEL_ID")
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def discord_auto_reply_enabled() -> bool:
    """지정 Discord 채널의 자동 응답 활성화 여부를 반환합니다."""
    return get_env("DISCORD_AUTO_REPLY_ENABLED", "false").strip().lower() in {
        "1", "true", "yes", "on"
    }


# 모듈 상단에서 바로 접근할 수 있는 변수 (모듈 로드 후 사용 가능)
# 함수 호출이 더 안전하지만, 편의를 위해 변수로도 제공
# 참고: 모듈 임포트 시점에 .env가 이미 로드되어 있어야 함
_THREADS_ACCESS_TOKEN: Optional[str] = None
_INSTAGRAM_ACCESS_TOKEN: Optional[str] = None


def check_tokens() -> dict:
    """
    필수 토큰의 설정 상태를 확인합니다.
    
    Returns:
        각 SNS별 토큰 설정 상태 (True/False) 딕셔너리
    """
    return {
        "threads": {
            "access_token": bool(get_threads_access_token()),
            "user_id": bool(get_threads_user_id()),
        },
        "instagram": {
            "access_token": bool(get_instagram_access_token()),
            "account_id": bool(get_instagram_account_id()),
        },
        "naver": {
            "client_id": bool(get_naver_client_id()),
            "client_secret": bool(get_naver_client_secret()),
            "blog_id": bool(get_naver_blog_id()),
            "access_token": bool(get_naver_access_token()),
        },
    }


def refresh_variables() -> None:
    """모듈 변수를 .env 파일의 현재 값으로 새로고침합니다."""
    global _THREADS_ACCESS_TOKEN, _INSTAGRAM_ACCESS_TOKEN
    _THREADS_ACCESS_TOKEN = get_threads_access_token()
    _INSTAGRAM_ACCESS_TOKEN = get_instagram_access_token()


# 모듈 로드 시 .env 파일 자동 로드 및 변수 초기화
load_env_file()
refresh_variables()