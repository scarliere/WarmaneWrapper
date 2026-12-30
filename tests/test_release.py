import unittest

from scripts.release_notes import notes


class ReleaseTests(unittest.TestCase):
    def test_release_notes(self):
        text = "## [0.7.0]\n\n- Changes\n\n## [0.6.0]\nolder"
        self.assertEqual(notes("0.7.0", text, "v0.7.0"), "- Changes")
        for version, tag in [("0.7.0", "v0.6.0"), ("0.8.0", None), ("00.7.0", None)]:
            with self.assertRaises(ValueError):
                notes(version, text, tag)
        with self.assertRaises(ValueError):
            notes("0.7.0", "## [0.7.0]\n")
