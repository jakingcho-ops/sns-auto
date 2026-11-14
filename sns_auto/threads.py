"""
Threads API를 통한 게시물 발행 모듈

Threads 공식 API (graph.threads.com)를 사용하여 게시물을 생성하고 발행합니다.
"""

import requests
import json
from typing import Optional

from sns_auto.config import get_threads_access_token, get_threads_user_id

# Threads API 기본 URL
THREADS_API_BASE = "https://graph.threads.com/v1.0"


def create_text_container(
    text: str,
    user_id: Optional[str] = None,
    access_token: Optional[str] = None,
) -> Optional[str]:
    """
    텍스트 게시물 미디어 컨테이너를 생성합니다. (1단계)

    Args:
        text: 게시할 텍스트 (최대 500자)
        user_id: Threads 사용자 ID (기본값: .env에서 로드)
        access_token: Threads 액세스 토큰 (기본값: .env에서 로드)

    Returns:
        생성된 미디어 컨테이너 ID (성공 시), None (실패 시)
    """
    user_id = user_id or get_user_id()
    access_token = access_token or get_access_token()

    if not user_id:
        print("[오류] Threads 사용자 ID가 설정되지 않았습니다. .env 파일을 확인해주세요.")
        return None

    if not access_token:
        print("[오류] Threads 액세스 토큰이 설정되지 않았습니다. .env 파일을 확인해주세요.")
        return None

    url = f"{THREADS_API_BASE}/{user_id}/threads"

    data = {
        "media_type": "TEXT",
        "text": text,
        "access_token": access_token,
    }

    try:
        response = requests.post(url, data=data, timeout=30)
        result = response.json()

        if response.status_code == 200 and "id" in result:
            container_id = result["id"]
            print(f"[Threads] 텍스트 컨테이너 생성 성공 (ID: {container_id})")
            return container_id
        else:
            print(f"[Threads 오류] 컨테이너 생성 실패 (상태: {response.status_code})")
            print(f"[Threads 오류] 응답: {json.dumps(result, ensure_ascii=False, indent=2)}")
            return None

    except requests.exceptions.Timeout:
        print("[Threads 오류] API 요청 시간이 초과되었습니다.")
        return None
    except requests.exceptions.ConnectionError:
        print("[Threads 오류] API 연결에 실패했습니다. 네트워크를 확인해주세요.")
        return None
    except Exception as e:
        print(f"[Threads 오류] 컨테이너 생성 중 예외 발생: {e}")
        return None


def publish_container(
    container_id: str,
    user_id: Optional[str] = None,
    access_token: Optional[str] = None,
) -> Optional[str]:
    """
    생성된 미디어 컨테이너를 게시합니다. (2단계)

    Args:
        container_id: 게시할 미디어 컨테이너 ID
        user_id: Threads 사용자 ID (기본값: .env에서 로드)
        access_token: Threads 액세스 토큰 (기본값: .env에서 로드)

    Returns:
        게시물 ID (성공 시), None (실패 시)
    """
    user_id = user_id or get_user_id()
    access_token = access_token or get_access_token()

    if not user_id:
        print("[오류] Threads 사용자 ID가 설정되지 않았습니다.")
        return None

    if not access_token:
        print("[오류] Threads 액세스 토큰이 설정되지 않았습니다.")
        return None

    url = f"{THREADS_API_BASE}/{user_id}/threads_publish"

    data = {
        "media_container": container_id,
        "access_token": access_token,
    }

    try:
        response = requests.post(url, data=data, timeout=30)
        result = response.json()

        if response.status_code == 200 and "id" in result:
            post_id = result["id"]
            print(f"[Threads] 게시 성공! (게시물 ID: {post_id})")
            return post_id
        else:
            print(f"[Threads 오류] 게시 실패 (상태: {response.status_code})")
            print(f"[Threads 오류] 응답: {json.dumps(result, ensure_ascii=False, indent=2)}")
            return None

    except requests.exceptions.Timeout:
        print("[Threads 오류] 게시 요청 시간이 초과되었습니다.")
        return None
    except requests.exceptions.ConnectionError:
        print("[Threads 오류] 게시 요청 연결에 실패했습니다.")
        return None
    except Exception as e:
        print(f"[Threads 오류] 게시 중 예외 발생: {e}")
        return None
def post_text(
    text: str,
    preview_only: bool = True,
    user_id: Optional[str] = None,
    access_token: Optional[str] = None,
) -> bool:
    """
    텍스트 게시물을 Threads에 발행합니다. (전체 과정)

    RULES.md 규칙에 따라:
    - 기본값은 미리보기(preview_only=True)입니다.
    - 사용자가 승인(preview_only=False)한 경우에만 실제 게시됩니다.

    Args:
        text: 게시할 텍스트 (최대 500자)
        preview_only: True면 미리보기만, False면 실제 게시
        user_id: Threads 사용자 ID
        access_token: Threads 액세스 토큰

    Returns:
        성공 여부
    """
    if len(text) > 500:
        print(f"[경고] 텍스트가 500자를 초과했습니다. ({len(text)}자)")
        print("[안내] 텍스트를 500자 이내로 줄여주세요.")
        return False

    if preview_only:
        print("\n" + "=" * 50)
        print("📝 [Threads 미리보기]")
        print("=" * 50)
        print(f"\n계정: soh.osi\n")
        print(text)
        print("\n" + "=" * 50)
        print("⚠️  이 글은 아직 게시되지 않았습니다.")
        print("게시하려면 post_text(..., preview_only=False) 로 호출해주세요.")
        print("=" * 50)
        return True

    # 실제 게시
    print("[Threads] 게시를 시작합니다...")
    print(f"계정: soh.osi")

    container_id = create_text_container(text, user_id, access_token)
    if not container_id:
        return False

    post_id = publish_container(container_id, user_id, access_token)
    if not post_id:
        return False

    threads_url = f"https://www.threads.net/@{get_user_id() or 'soh.osi'}/post/{post_id}"
    print(f"[Threads] 게시물 링크: {threads_url}")
    return True


def check_connection() -> dict:
    """
    Threads API 연결 상태를 확인합니다.

    Returns:
        연결 상태 딕셔너리
    """
    user_id = get_user_id()
    access_token = get_access_token()

    issues = []

    if not user_id:
        issues.append("THREADS_USER_ID가 .env에 설정되지 않음")
    if not access_token:
        issues.append("THREADS_ACCESS_TOKEN이 .env에 설정되지 않음")

    if issues:
        return {
            "connected": False,
            "issues": issues,
        }

    # 실제 API 연결 테스트
    try:
        url = f"{THREADS_API_BASE}/{user_id}"
        params = {
            "fields": "id,username,name",
            "access_token": access_token,
        }
        response = requests.get(url, params=params, timeout=15)
        result = response.json()

        if response.status_code == 200:
            return {
                "connected": True,
                "username": result.get("username"),
                "name": result.get("name"),
            }
        else:
            return {
                "connected": False,
                "issues": [f"API 응답 오류: {result.get('error', {}).get('message', '알 수 없음')}"],
            }

    except Exception as e:
        return {
            "connected": False,
            "issues": [f"연결 오류: {e}"],
        }
def get_user_id() -> Optional[str]:
    """Threads 사용자 ID를 반환합니다."""
    return get_threads_user_id()


def get_access_token() -> Optional[str]:
    """Threads 액세스 토큰을 반환합니다."""
    return get_threads_access_token()