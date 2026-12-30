"""Offline checks for both CLI forms."""
import io
import json
import runpy
import tempfile
from pathlib import Path
import unittest
from tests.test_analysis import GUILD_HTML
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

    def test_public_roster(self):
        self.get.return_value = response(GUILD_HTML)
        code, out, _ = self.invoke("roster", "Example Guild")
        self.assertEqual(code, 0)
        for text in ("1/1 members", "416 PvE points", "Guild Master: Test", "Death Knight",
                     "Blood Elf", "Mining, Engineering", "1200"):
            self.assertIn(text, out)
        self.get.assert_called_once()
        self.assertEqual(self.get.call_args.args[0],
                         "https://armory.warmane.com/guild/Example%20Guild/Icecrown/summary")
        self.get.return_value = response(GUILD_HTML.replace("1 member", "2 members"))
        code, out, _ = self.invoke("guild", "Example Guild", "Icecrown", "--roster", "--json")
        record = json.loads(out)[0]
        self.assertEqual((code, record["status"], record["data"]["complete"]), (1, "partial", False))
        self.assertEqual(record["data"]["rank_counts"], {"Guild Master": 1})
        self.assertEqual(json.loads(self.invoke("guild", "Example Guild", "Icecrown")[1])["members"], [])
        self.assertEqual(self.get.call_count, 2)

    def invoke(self, *args, module=False, database=":memory:"):
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.argv", ["warmane", *args]), patch.dict("os.environ", WARMANE_DB=str(database)), \
                redirect_stdout(out), redirect_stderr(err):
            try:
                if module:
                    runpy.run_module("warmane", run_name="__main__")
                code = main()
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_sections_and_logs(self):
        identity = dict(name="Example", realm="Icecrown")
        self.get.side_effect = [
            response(dict(character=identity, stats={"str": 5})),
            response(dict(character=identity, available=True, complete=True, groups=[])),
            response(dict(character=identity, available=True, complete=True, groups=[])),
            response(dict(name="Example", server="Icecrown", bosses={})),
        ]
        for flag, resource in [("--stats", "character.stats"), ("--achievements", "character.progression"),
                               ("--progression", "character.progression"), ("--logs", "performance.encounter")]:
            args = ["2"] if flag == "--logs" else []
            code, out, _ = self.invoke("Example", flag, *args)
            self.assertEqual(code, 0, out)
            self.assertEqual([r["resource"] for r in json.loads(out)], [resource])
        self.assertEqual(self.get.call_count, 4)

    def test_missing_log_spec_preserves_profile(self):
        code, out, _ = self.invoke("Example", "--logs")
        self.assertEqual(code, 1)
        self.assertEqual([r["status"] for r in json.loads(out)], ["ok", "unavailable"])
        self.get.assert_called_once()

    def test_all(self):
        key = dict(name="Example", realm="Icecrown")
        self.get.side_effect = [
            response(dict(character=key, items=[], talents={}, uwuLogs={"specId": "2"})),
            response({}, 500),
            response(dict(character=key, available=True, complete=False, groups=[])),
            response(dict(character=key, gearSets=[])),
            response("""<div id="page-content"><a class="active" href="/character/Example/Icecrown/profile"></a>
                <div id="character-profile"><div class="pvpbasic">
                <div class="text">Total Kills<span class="value">123</span></div></div></div></div>"""),
            response(dict(name="Example", server="Icecrown", bosses={})),
        ]
        with patch("warmane.core.time.sleep"):
            code, out, _ = self.invoke("Example", "--all", "--stats", "--logs", "--gear")
        self.assertEqual(code, 1)
        records = {r["resource"]: r for r in json.loads(out)}
        self.assertEqual(records["character.stats"]["status"], "unavailable")
        self.assertEqual(records["character.progression"]["status"], "partial")
        self.assertEqual(records["character.pvp"]["data"], {"Total Kills": "123"})
        self.assertEqual(records["performance.encounter"]["key"]["spec"], 2)
        self.assertEqual(self.get.call_count, 6)

    def test_mismatched_pvp(self):
        self.get.return_value = response("""<div id="page-content">
            <a class="active" href="/character/Other/Icecrown/profile"></a></div>""")
        code, out, _ = self.invoke("Example", "--pvp")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)[0]["status"], "invalid")
        self.assertEqual(self.get.call_args.args[0], "https://armory.warmane.com/character/Example/Icecrown/profile")

    def test_export_history_and_cache(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "export.json"
            db = Path(folder) / "cache.db"
            code, out, _ = self.invoke("Example", "--track", "--export", str(target), "--json", database=db)
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(target.read_text()), json.loads(out))
            self.assertEqual(self.invoke("Example", "--export", str(target))[0], 2)
            self.assertEqual(json.loads(self.invoke("cache", "info", database=db)[1])["fresh"], 1)
            self.assertEqual(json.loads(self.invoke("cache", "clear", database=db)[1]), {"cleared": 1})
            self.assertEqual(json.loads(self.invoke("cache", "info", database=db)[1])["entries"], 0)
            history = json.loads(self.invoke("Example", "--history", database=db)[1])
            self.assertEqual(len(history["snapshots"]), 1)
            self.get.assert_called_once()
            with patch("warmane.core.time.sleep") as sleep:
                self.invoke("Example", database=db)
                sleep.assert_called_once()

    def test_compare_shortcut(self):
        with patch("warmane.Warmane.compare", return_value={"differences": {}}) as compare:
            self.assertEqual(self.invoke("Example", "OtherRealm", "--compare", "Second")[0], 0)
            compare.assert_called_once_with("Example", "OtherRealm", "Second", "OtherRealm")
        self.assertEqual(self.invoke("Example", "--history", "--track")[0], 2)
        self.get.assert_not_called()

    def test_realm_shortcuts(self):
        self.get.return_value = response("""<div id="page-content"><table id="wm-ui-plugin-statistics">
            <tr><td>Icecrown</td><td class="statistics"><img src="/icon"><span>1,200</span></td></tr>
            <tr><td colspan="3"><span>1200</span></td></tr></table></div>""")
        self.assertEqual(json.loads(self.invoke("online")[1]), {"online": 1200})
        self.assertEqual(json.loads(self.invoke("realms")[1])["realms"][0]["realm"], "Icecrown")
        self.assertEqual(json.loads(self.invoke("population")[1])[0]["data"]["total"], 1200)

    def test_serve(self):
        with patch.dict("sys.modules", {"uvicorn": None}):
            code, _, err = self.invoke("serve")
            self.assertEqual(code, 1)
            self.assertIn("warmane-wrapper[api]", err)
        from unittest.mock import Mock
        server = Mock()
        with patch.dict("sys.modules", {"uvicorn": server, "warmane_tools.api": Mock(app="app")}):
            self.assertEqual(self.invoke("serve")[0], 0)
            server.run.assert_called_once_with("app", host="127.0.0.1", port=8000, access_log=False)

    def test_named_gear_and_export(self):
        self.get.return_value = response(dict(
            character=dict(name="Example", realm="Icecrown"), talents={},
            items=[None, dict(itemId=51286, enchantId=3817, gemId1=3628, gemId3=3525),
                   dict(itemId=999999, enchantId=999999, gemId2=999999)]))
        code, output, _ = self.invoke("Example", "--gear")
        self.assertEqual(code, 0)
        for value in ("Sanctified Ahn'Kahar Blood Hunter's Headpiece (51286)",
                      "Arcanum of Torment (3817)", "Relentless Earthsiege Diamond (3628)",
                      "+50 Attack Power and +20 Critical Strike Rating",
                      "When active: +21 Agility & 3% Increased Critical Damage",
                      "Gem 3    Fractured Cardinal Ruby (3525)  |  +20 Armor Penetration Rating", "Item 999999", "ID 999999"):
            self.assertIn(value, output)
        self.get.assert_called_once()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "items.json"
            code, out, _ = self.invoke("Example", "--gear", "--json", "--export", str(path))
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out), json.loads(path.read_text()))
        items = json.loads(out)[0]["data"]["items"]
        self.assertIsNone(items[0])
        self.assertEqual(items[1]["gemNames"], ["Relentless Earthsiege Diamond", None, "Fractured Cardinal Ruby"])
        self.assertEqual(items[1]["enchantId"], 3817)
        self.assertEqual(items[1]["enchantStats"], "+50 Attack Power and +20 Critical Strike Rating")
        self.assertEqual(items[1]["gemStats"][1:], [None, "+20 Armor Penetration Rating"])
        self.assertEqual(items[2]["gemStats"], [None, None, None])
        self.assertIsNone(items[2]["enchantStats"])
        self.assertIsNone(items[2]["itemName"])
        self.assertNotIn("itemName", self.invoke("Example", "--json")[1])

    def test_analyze_includes_bonuses(self):
        self.get.return_value = response(dict(character=dict(name="Example", realm="Icecrown"),
                                              talents={}, items=[dict(itemId=49623, enchantId=3604)]))
        code, output, _ = self.invoke("analyze", "Example", "Icecrown")
        self.assertEqual(code, 0)
        self.assertIn("Use: +340 Haste Rating", json.loads(output)["equipment"][0]["enchantStats"])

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
