"""Offline checks for both CLI forms."""
import io
import json
import runpy
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from tests.test_warmane import response
from warmane import __version__, main


class CliTests(unittest.TestCase):
    def setUp(self):
        request = patch("requests.Session.get")
        self.get = request.start()
        self.addCleanup(request.stop)
        self.get.return_value = response(dict(
            character=dict(name="Example", realm="Icecrown", level=80, gearScore=5000),
            items=[dict(itemId=42)], talents=dict(spec1=dict(name="Build", talentString="0021"))))

    def invoke(self, *args, module=False):
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.argv", ["warmane", *args]), patch.dict("os.environ", WARMANE_DB=":memory:"), \
                redirect_stdout(out), redirect_stderr(err):
            try:
                if module:
                    runpy.run_module("warmane", run_name="__main__")
                code = main()
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_profile(self):
        code, text, err = self.invoke("Example", "--gear", "--talents", module=True)
        self.assertEqual((code, err), (0, ""))
        for value in ("Example (Icecrown)", "GearScore 5000", "Item 42", "Talent string 0021"):
            self.assertIn(value, text)
        self.get.assert_called_once()

    def test_json_and_url(self):
        self.get.return_value = response(dict(character=dict(name="Example", realm="Other"),
                                              items=[], talents={}, uwuLogs={"specId": "2"}))
        for args in [("Example", "Other", "--json"), ("character", "Example", "Other"),
                     ("https://armory.warmane.com/character/Example/Other/profile", "--json")]:
            code, text, err = self.invoke(*args)
            self.assertEqual((code, err), (0, ""))
            self.assertEqual([r["resource"] for r in json.loads(text)],
                             ["character.snapshot", "performance.summary"])
            self.assertEqual(self.get.call_args.args[0], "https://armory.raiding.site/api/character/Example/Other")

    def test_invalid_url_and_version(self):
        for name in ("https://example.org/character/A/B/profile", "https://armory.warmane.com/invalid",
                     "https://armory.warmane.com/character/%2F/B/profile", "../"):
            self.assertEqual(self.invoke(name)[0], 2)
        self.assertRegex(__version__, r"^(0|[1-9][0-9]*)[.](0|[1-9][0-9]*)[.](0|[1-9][0-9]*)$")
        self.assertEqual(self.invoke("--version"), (0, f"warmane {__version__}\n", ""))
        self.get.assert_not_called()

    def test_partial_and_reserved_name(self):
        self.get.return_value = response(dict(character=dict(name="site", realm="Icecrown")))
        code, text, err = self.invoke("lookup", "site", "--gear")
        self.assertEqual(code, 1)
        self.assertIn("Equipment unknown", text)
        self.assertIn("incomplete", err)
        self.get.return_value = response({}, 404)
        code, text, err = self.invoke("Example")
        self.assertEqual((code, text), (1, ""))
        self.assertIn("cache_miss", err)
