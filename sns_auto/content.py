"""
Threads 게시물 작성을 위한 콘텐츠 도우미 모듈
"""
from typing import Optional


# 치이카와 말투 스타일 가이드
CHIIKAWA_VOICE_STYLE = """
치이카와 말투 가이드:
- 짧고 간결한 문장을 사용해 (마치 작고 귀여운 동물이 말하는 것처럼)
- 감정을 단순하게 표현해 (기쁨, 슬픔, 놀람 등 기본 감정 위주)
- "~다", "~야" 같은 해요체나 반말을 사용해
- 의성어/의태어를 자연스럽게 섞어줘 (예: "폴짝", "냠냠", "두근두근")
- 하루의 작은 순간들을 따뜻하게 담아줘
- 지나치게 철학적이거나 복잡한 주제는 피해줘
- 질문 형태로 끝맺음하면 더 치이카와 스러워 (예: "...그치?", "...하는 거야")
- 귀여운 이모지를 적절히 사용해
"""


def get_voice_guide() -> str:
    """치이카와 말투 스타일 가이드를 반환합니다."""
    return CHIIKAWA_VOICE_STYLE.strip()


def validate_post_length(text: str) -> tuple[bool, int]:
    """
    게시물 길이를 검증합니다.

    Returns:
        (통과여부, 현재길이)
    """
    length = len(text)
    if length > 500:
        print(f"[경고] Threads 게시물은 500자를 초과할 수 없습니다. (현재 {length}자)")
        print(f"[안내] {length - 500}자 초과했습니다.")
        return False, length
    return True, length