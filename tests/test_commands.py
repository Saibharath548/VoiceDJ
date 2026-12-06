import unittest

from shared.commands import is_allowed_jockie_command, transcript_to_command


class VoiceCommandTests(unittest.TestCase):
    def test_play_song(self):
        self.assertEqual(
            transcript_to_command("Play Believer by Imagine Dragons", "m!"),
            "m!play Believer by Imagine Dragons",
        )

    def test_pause(self):
        self.assertEqual(transcript_to_command("pause the music", "m!"), "m!pause")

    def test_skip(self):
        self.assertEqual(transcript_to_command("skip this song", "m!"), "m!skip")

    def test_unknown_request_is_ignored(self):
        self.assertIsNone(transcript_to_command("turn the lights off", "m!"))

    def test_empty_play_is_ignored(self):
        self.assertIsNone(transcript_to_command("play", "m!"))

    def test_bridge_rejects_unapproved_command(self):
        self.assertFalse(is_allowed_jockie_command("m!leave", "m!"))
        self.assertFalse(is_allowed_jockie_command("m!skip\n@everyone", "m!"))


if __name__ == "__main__":
    unittest.main()
