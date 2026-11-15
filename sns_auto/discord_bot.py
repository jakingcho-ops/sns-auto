"""Discord 봇: 관리자 승인 후 지정 채널에만 초안을 전송합니다.

이 모듈은 Discord API를 공식 봇 계정으로 사용합니다. 토큰은 .env에서만 읽으며
로그에 출력하지 않습니다. 기본으로 방문자 DM이나 자동 전송은 하지 않습니다.
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Optional

logger = logging.getLogger("sns_auto.discord_bot")

from sns_auto.config import (
    discord_auto_reply_enabled,
    get_discord_bot_token,
    get_discord_channel_id,
)

MAX_MESSAGE_LENGTH = 2000
AUTO_REPLY_COOLDOWN_SECONDS = 30


def validate_draft(text: str) -> str:
    """초안 텍스트를 검사하고, 보낼 수 없으면 ValueError를 발생시킵니다."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("초안이 비어 있습니다.")
    if len(cleaned) > MAX_MESSAGE_LENGTH:
        raise ValueError(f"Discord 메시지는 최대 {MAX_MESSAGE_LENGTH}자까지 가능합니다.")
    # Discord mention syntax is neutralized to prevent unintended pings.
    return cleaned.replace("@", "＠")


def build_preview(text: str) -> str:
    """승인 전 미리보기 문구를 만듭니다."""
    return f"[미리보기 — 아직 전송되지 않음]\n\n{validate_draft(text)}"


def make_local_character_reply(message: str) -> str:
    """Make an original, locally selected energetic/playful character-style reply.

    This intentionally does not reproduce dialogue or signature catchphrases from
    the copyrighted character. It also does not persist or send the input elsewhere.
    """
    text = message.strip()
    if not text:
        return "오오오! 이야기를 던져줘! 내가 받아볼게!"

    lower = text.lower()
    # Keep serious or sensitive situations supportive and avoid pretending to be an expert.
    serious_markers = (
        "죽고 싶", "자해", "극단적", "폭력", "학대", "응급", "다쳤", "아파",
        "병원", "약 먹", "사기", "빚", "대출", "고소", "법률", "해고",
    )
    if any(marker in lower for marker in serious_markers):
        return "으응… 그건 장난으로 넘길 얘기가 아니야. 믿을 만한 사람이나 전문가에게 바로 도움을 요청해줘."

    if any(word in text for word in ("공부", "숙제", "출근", "시험", "일이 많", "과제")):
        return "으랏차차, 오늘 할 일과 대치 중이구나! 한 번에 하나씩 해치우자. 지금 제일 먼저 할 건 뭐야?"
    if any(word in text for word in ("고마워", "감사", "땡큐")):
        return "오오, 감사 인사 받았다! 기운 충전 완료! 다음 이야기 가져와!"
    if any(word in text for word in ("안녕", "하이", "반가", "ㅎㅇ")):
        return "오오오, 왔구나! 오늘의 첫 수다 출발! 무슨 얘기 할래?"
    if any(word in text for word in ("힘들", "속상", "슬퍼", "우울", "지쳤", "외로")):
        return "으으… 오늘은 마음이 무거운 날이구나. 여기 잠깐 앉아 있어도 돼. 말하고 싶으면 들어줄게!"
    if any(word in text for word in ("좋은 아침", "굿모닝", "아침")):
        return "아침이다아! 몸은 아직 이불 속인데 마음은 먼저 달려 나갔어! 오늘 뭐 할 거야?"
    if any(word in text for word in ("잘 자", "굿나잇", "졸려", "잠온")):
        return "졸음이 온다… 오늘 수고했어! 이불 속으로 돌격하고 푹 쉬자!"
    if any(word in text for word in ("밥", "먹었", "배고", "간식", "맛있")):
        return "먹는 얘기다! 귀가 쫑긋! 뭐 먹었는지 한입만큼만 자랑해줘!"
    if any(word in text for word in ("게임", "놀자", "재밌", "취미")):
        return "좋아좋아, 놀 거리 발견! 그거 할 때 제일 신나는 순간이 언제야?"
    if any(word in text for word in ("일", "공부", "숙제", "출근", "시험")):
        return "으랏차차, 오늘 할 일과 대치 중이구나! 한 번에 하나씩 해치우자. 지금 제일 먼저 할 건 뭐야?"
    if any(word in text for word in ("비", "날씨", "춥", "덥", "눈 와")):
        return "날씨가 오늘의 주인공이네! 바깥 나갈 거면 따뜻하게 챙기고, 무슨 날씨야?"
    if "?" in text or "？" in text:
        return "으음! 질문 접수! 같이 빙글빙글 생각해보자—어떤 점이 제일 궁금해?"

    # A tiny deterministic variety avoids the same generic line on every message.
    variants = (
        "오오, 그 얘기 흥미진진해! 다음 장면도 들려줘!",
        "잠깐만, 귀가 쫑긋 섰어! 그다음은 어떻게 됐어?",
        "좋아, 이야기 공 굴러간다! 너는 그때 어떤 기분이었어?",
        "오오오! 그 포인트 재밌다! 조금 더 말해줘!",
    )
    index = sum(ord(char) for char in text[:48]) % len(variants)
    return variants[index]


def create_bot():

    """discord.py 클라이언트를 구성합니다. 실행 시에만 라이브러리가 필요합니다."""
    try:
        import discord
        from discord import app_commands
    except ImportError as exc:
        raise RuntimeError(
            "discord.py가 설치되지 않았습니다. requirements.txt 설치 안내를 따라주세요."
        ) from exc

    token = get_discord_bot_token()
    channel_id = get_discord_channel_id()
    if not token:
        raise RuntimeError("DISCORD_BOT_TOKEN이 비어 있습니다. .env를 확인해주세요.")
    if not channel_id:
        raise RuntimeError("DISCORD_CHANNEL_ID가 올바르지 않습니다. .env를 확인해주세요.")

    auto_reply_enabled = discord_auto_reply_enabled()
    intents = discord.Intents.none()
    intents.guilds = True
    # Required Gateway intent for receiving guild MESSAGE_CREATE events.
    intents.guild_messages = True
    if auto_reply_enabled:
        # Privileged intent required to receive ordinary guild message content.
        intents.message_content = True

    class ApprovalBot(discord.Client):
        def __init__(self):
            super().__init__(intents=intents)
            self.tree = app_commands.CommandTree(self)
            # Keep distinct drafts per author so one draft cannot overwrite another.
            self.pending_drafts: dict[tuple[int, str], str] = {}
            self.last_auto_reply_at: dict[int, float] = {}

        async def setup_hook(self):
            await self.tree.sync()

        async def on_ready(self):
            logger.info("Discord READY event received")
            if auto_reply_enabled:
                logger.info(
                    "Discord connected; auto-reply enabled; configured channel suffix=%s; "
                    "message_content_intent=%s",
                    str(channel_id)[-6:],
                    self.intents.message_content,
                )
                configured_channel = self.get_channel(channel_id)
                if configured_channel is None:
                    logger.warning(
                        "Configured channel is not in the bot cache; verify the channel ID, server membership, and View Channel permission"
                    )
                else:
                    logger.info(
                        "Configured channel resolved; type=%s; channel suffix=%s",
                        type(configured_channel).__name__,
                        str(configured_channel.id)[-6:],
                    )
            else:
                logger.info("Discord connected; auto-reply disabled")

        async def on_message(self, message: discord.Message):
            # Log only metadata; never log message text or tokens.
            logger.info(
                "MESSAGE_CREATE received; channel suffix=%s; is_guild=%s; author_is_bot=%s; webhook=%s; content_present=%s",
                str(message.channel.id)[-6:],
                message.guild is not None,
                message.author.bot,
                message.webhook_id is not None,
                bool(message.content.strip()),
            )
            if not auto_reply_enabled:
                return
            if message.author.bot or message.webhook_id is not None:
                return
            if message.guild is None:
                return
            if message.channel.id != channel_id:
                logger.info(
                    "Auto-reply skipped: channel mismatch; configured suffix=%s; received suffix=%s",
                    str(channel_id)[-6:],
                    str(message.channel.id)[-6:],
                )
                return
            if not message.content.strip():
                logger.warning(
                    "Auto-reply skipped: message content is empty; check Message Content Intent in Developer Portal"
                )
                return

            now = time.monotonic()
            previous = self.last_auto_reply_at.get(message.author.id, 0.0)
            if now - previous < AUTO_REPLY_COOLDOWN_SECONDS:
                logger.info("Auto-reply skipped: per-user cooldown")
                return

            reply = make_local_character_reply(message.content)
            try:
                await message.reply(
                    reply,
                    mention_author=False,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
            except discord.HTTPException as exc:
                # Do not retry: the send outcome can be uncertain.
                logger.error(
                    "Auto-reply send failed or outcome uncertain (HTTP status=%s); not retrying",
                    getattr(exc, "status", "unknown"),
                )
                return
            self.last_auto_reply_at[message.author.id] = now
            logger.info("Auto-reply sent successfully")

    bot = ApprovalBot()

    def channel_mismatch_message(actual_channel_id: int) -> str:
        """현재 채널이 설정 채널과 다를 때 안전한 비교 힌트를 제공합니다."""
        configured_suffix = str(channel_id)[-6:]
        actual_suffix = str(actual_channel_id)[-6:]
        return (
            "이 명령은 .env에 지정한 채널에서만 쓸 수 있어요. "
            f"설정된 채널 ID 끝 6자리: `{configured_suffix}` / "
            f"현재 채널 ID 끝 6자리: `{actual_suffix}`. "
            "서버의 다른 채널이면 .env의 DISCORD_CHANNEL_ID를 그 채널 ID로 바꾸고 "
            "봇을 재시작해주세요."
        )

    @bot.tree.command(name="draft", description="대화 시작 문구를 미리보기로 제안합니다 (전송 안 함).")
    @app_commands.describe(text="승인 전에 검토할 초안")
    async def draft(interaction: discord.Interaction, text: str):
        if interaction.channel_id != channel_id:
            await interaction.response.send_message(
                channel_mismatch_message(interaction.channel_id), ephemeral=True
            )
            return
        try:
            preview = build_preview(text)
        except ValueError as exc:
            await interaction.response.send_message(str(exc), ephemeral=True)
            return
        draft = validate_draft(text)
        draft_id = os.urandom(4).hex()
        bot.pending_drafts[(interaction.user.id, draft_id)] = draft
        await interaction.response.send_message(
            preview + f"\n\n초안 ID: `{draft_id}`\n관리자가 확인한 뒤 `/approve`에서 이 ID를 지정해야 전송됩니다.",
            ephemeral=True,
        )

    @bot.tree.command(name="approve", description="내 미리보기 초안을 지정 채널에 승인 전송합니다.")
    @app_commands.describe(draft_id="미리보기에 표시된 초안 ID")
    async def approve(interaction: discord.Interaction, draft_id: str):
        if interaction.channel_id != channel_id:
            await interaction.response.send_message(
                channel_mismatch_message(interaction.channel_id), ephemeral=True
            )
            return
        if interaction.guild is None:
            await interaction.response.send_message("서버에서만 사용할 수 있어요.", ephemeral=True)
            return

        member = interaction.user
        if not isinstance(member, discord.Member) or not member.guild_permissions.manage_guild:
            await interaction.response.send_message(
                "승인은 서버 관리자만 할 수 있어요.", ephemeral=True
            )
            return

        draft_id = draft_id.strip().lower()
        text = bot.pending_drafts.get((interaction.user.id, draft_id))
        if not text:
            await interaction.response.send_message(
                "해당 ID의 내 초안을 찾을 수 없습니다. `/draft` 미리보기의 ID를 확인해주세요.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        channel = bot.get_channel(channel_id)
        if channel is None:
            try:
                channel = await bot.fetch_channel(channel_id)
            except discord.HTTPException:
                await interaction.followup.send(
                    "지정 채널을 확인하지 못했습니다. 전송을 중단했어요. 관리자에게 알려주세요.",
                    ephemeral=True,
                )
                return

        if not isinstance(channel, discord.TextChannel):
            await interaction.followup.send(
                "설정된 ID가 일반 텍스트 채널이 아닙니다. 전송을 중단했어요.",
                ephemeral=True,
            )
            return

        try:
            # Explicit human /approve action is the only path to a public send.
            sent = await channel.send(text, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            await interaction.followup.send(
                "Discord 전송 결과를 확인하지 못했습니다. 재시도하지 않고 멈췄어요. 채널에서 게시 여부를 확인해주세요.",
                ephemeral=True,
            )
            return

        bot.pending_drafts.pop((interaction.user.id, draft_id), None)
        await interaction.followup.send(
            f"승인한 초안을 지정 채널에 전송했어요. 메시지 ID: `{sent.id}`",
            ephemeral=True,
        )

    @bot.tree.command(name="cancel_draft", description="내 미리보기 초안을 폐기합니다.")
    @app_commands.describe(draft_id="폐기할 초안 ID")
    async def cancel_draft(interaction: discord.Interaction, draft_id: str):
        removed = bot.pending_drafts.pop((interaction.user.id, draft_id.strip().lower()), None)
        if removed is None:
            message = "내 초안에서 해당 ID를 찾지 못했어요. 아무것도 전송하지 않았습니다."
        else:
            message = "초안을 폐기했어요. 아무것도 전송하지 않았습니다."
        await interaction.response.send_message(message, ephemeral=True)

    return bot, token


def build_message_create_diagnostic() -> dict[str, object]:
    """Return non-secret local diagnostics for message event configuration."""
    from sns_auto.config import get_discord_channel_id

    bot, _token = create_bot()
    return {
        "discord_py_version": __import__("discord").__version__,
        "message_content_intent": bot.intents.message_content,
        "guilds_intent": bot.intents.guilds,
        "message_handler_registered": callable(type(bot).on_message),
        "configured_channel_valid": isinstance(get_discord_channel_id(), int),
    }


def main() -> None:
    log_path = Path(__file__).resolve().parent.parent / "logs" / "discord-startup.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        log_path.write_text("", encoding="utf-8")
    except OSError:
        # Retain console logging if the diagnostic file cannot be reset.
        pass
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_path, encoding="utf-8"),
        ],
    )
    logging.getLogger("discord").setLevel(logging.INFO)
    logging.getLogger("discord.http").setLevel(logging.WARNING)
    bot, token = create_bot()
    try:
        bot.run(token, log_handler=None)
    except Exception:
        # Do not echo exception data: library/network exceptions can include request details.
        logger.error("Discord bot stopped unexpectedly; sensitive details were not logged")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
