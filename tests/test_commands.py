import unittest

from shared.commands import is_allowed_playback_request, transcript_to_command


class VoiceCommandTests(unittest.TestCase):
    def test_play_song(self):
        self.assertEqual(
            transcript_to_command("Play Believer by Imagine Dragons"),
            {"action": "play", "query": "Believer by Imagine Dragons"},
        )

    def test_pause(self):
        self.assertEqual(transcript_to_command("pause the music"), {"action": "pause"})

    def test_resume(self):
        self.assertEqual(transcript_to_command("resume the music"), {"action": "resume"})

    def test_skip(self):
        self.assertEqual(transcript_to_command("skip this song"), {"action": "skip"})

    def test_stop(self):
        self.assertEqual(transcript_to_command("stop the music"), {"action": "stop"})

    def test_unknown_request_is_ignored(self):
        self.assertIsNone(transcript_to_command("turn the lights off"))

    def test_empty_play_is_ignored(self):
        self.assertIsNone(transcript_to_command("play"))

    def test_bridge_rejects_unknown_actions(self):
        self.assertFalse(is_allowed_playback_request({"action": "leave"}))
        self.assertFalse(is_allowed_playback_request({"action": "skip", "query": "@everyone"}))

    def test_bridge_rejects_multiline_queries(self):
        self.assertFalse(is_allowed_playback_request({"action": "play", "query": "song\n@everyone"}))


if __name__ == "__main__":
    unittest.main()
