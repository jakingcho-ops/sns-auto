"""Tests for local Discord character replies; no Discord connection is needed."""

import unittest

from sns_auto.discord_bot import AUTO_REPLY_COOLDOWN_SECONDS, make_local_character_reply


class CharacterReplyTests(unittest.TestCase):
    def test_auto_reply_cooldown_is_three_seconds(self):
        self.assertEqual(AUTO_REPLY_COOLDOWN_SECONDS, 3)

    def test_situations_select_relevant_replies(self):
        cases = {
            "안녕": ("안녕",),
            "좋은 아침": ("아침", "굿모닝"),
            "고마워": ("고마워", "기뻐"),
            "오늘 너무 힘들어": ("힘들", "속상"),
            "시험 공부해야 해": ("일", "잘 풀리"),
            "배고파": ("먹", "맛있"),
            "게임하자": ("재밌", "놀이"),
            "비가 와": ("날씨", "창밖"),
            "잘 자": ("쉬어", "밤"),
        }
        for message, expected_words in cases.items():
            with self.subTest(message=message):
                reply = make_local_character_reply(message)
                self.assertTrue(any(word in reply for word in expected_words), reply)

    def test_sensitive_situation_takes_precedence(self):
        reply = make_local_character_reply("안녕, 다쳤어")
        self.assertIn("도움", reply)
        self.assertIn("전문가", reply)

    def test_fallbacks_and_deterministic_selection(self):
        self.assertIn("이야기", make_local_character_reply("  "))
        self.assertIn("궁금", make_local_character_reply("이건 뭐야?"))
        self.assertTrue(make_local_character_reply("새로운 이야기"))
        self.assertEqual(make_local_character_reply("안녕"), make_local_character_reply("안녕"))


if __name__ == "__main__":
    unittest.main()