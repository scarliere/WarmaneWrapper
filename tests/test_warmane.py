import json
import unittest
from unittest.mock import patch

import requests

from warmane import Warmane


IDENTITY = {"name": "Test", "realm": "Icecrown"}


ARMORY_PROFILE = """<div id="page-content">
<a class="active" href="/character/Example/Icecrown/profile">Profile</a>
<div class="information-left"><div class="name">Example <span class="guild-name">
<a href="/guild/Test/Icecrown/summary/Example">Test</a></span></div>
<div class="level-race-class">Level 80 Blood Elf Death Knight, Icecrown</div></div>
<div class="information-right"><div class="achievement-points">1,234</div></div>
<div id="character-profile">
<div class="item-model"><div class="item-slot"><a href="#self"></a></div>
<div class="item-slot"><a rel="item=51286&amp;ench=3817&amp;gems=3628:0:3525&amp;transmog=12"></a></div></div>
<div class="specialization"><div class="text">Frost <span class="value">0 / 71 / 0</span></div></div>
<div class="pvpbasic"><div class="text">Total Kills <span class="value">12</span></div></div>
</div></div>"""


def response(data, status=200, cache="max-age=60"):
    r = requests.Response()
    r.status_code = status
    html = isinstance(data, str)
    r.headers["Content-Type"] = "text/html" if html else "application/json"
    r.headers["Cache-Control"] = cache
    r._content = data.encode() if html else json.dumps(data).encode()
    return r


class WrapperTests(unittest.TestCase):
    def setUp(self):
        self.client = Warmane(":memory:")
        self.addCleanup(self.client.session.close)
        self.addCleanup(self.client.store.db.close)
        self.get = self.enter_patch(patch.object(self.client.session, "get"))
        self.sleep = self.enter_patch(patch("warmane.core.time.sleep"))

    def enter_patch(self, p):
        self.addCleanup(p.stop)
        return p.start()

    def test_snapshot_and_rank_are_independent(self):
        self.get.return_value = response(dict(character=IDENTITY, items=[], talents={},
            updatedAt="2026-01-01T00:00:00Z", uwuLogs={"updatedAt":"2026-01-02T00:00:00Z", "overallRank":1}))
        first = self.client.character(**IDENTITY)
        self.assertEqual([r["resource"] for r in first], ["character.snapshot", "performance.summary"])
        self.assertNotEqual(first[0]["sourceUpdatedAt"], first[1]["sourceUpdatedAt"])
        first[0]["data"]["items"].append(1)
        second = self.client.character(**IDENTITY)
        self.assertEqual(second[0]["data"]["items"], [])
        self.assertEqual(second[0]["observedAt"], first[0]["observedAt"])
        self.get.assert_called_once()

    def test_no_fallback_for_section_misses_or_other_failures(self):
        self.get.side_effect = [response({}, 404), response({}, 500), response({}, 429)]
        self.assertEqual(self.client.character(**IDENTITY, sections=["stats"])[0]["status"], "unavailable")
        self.assertEqual(self.client.character(**IDENTITY)[0]["status"], "unavailable")
        self.assertEqual(self.client.character(**IDENTITY)[0]["status"], "throttled")
        self.assertEqual(self.get.call_count, 3)
        for call in self.get.call_args_list:
            self.assertTrue(call.args[0].startswith("https://armory.raiding.site/"))

    def test_armory_fallback_cache_and_tracking(self):
        self.get.side_effect = [response({}, 404), response(ARMORY_PROFILE), response({}, 404)]
        for _ in range(2):
            row = self.client.character("Example", "Icecrown", track=True)[0]
            self.assertEqual((row["status"], row["source"]), ("ok", "armory"))
            self.assertIsNone(row["sourceUpdatedAt"])
            self.assertIsNotNone(row["observedAt"])
            self.assertEqual(row["data"]["character"]["guild"], "Test")
            self.assertEqual(row["data"]["character"]["achievementPoints"], 1234)
        self.assertEqual(self.get.call_count, 3)
        snapshots = self.client.history("Example", "Icecrown")["snapshots"]
        self.assertEqual([s["source"] for s in snapshots], ["armory"])

    def test_armory_fallback_no_retention(self):
        self.get.side_effect = [response({}, 404), response(ARMORY_PROFILE, cache="no-store")]
        row = self.client.character("Example", "Icecrown", track=True)[0]
        self.assertEqual(row["status"], "partial")
        self.assertIn("ALEXSTRASZA", row["issues"][0])
        self.assertEqual(self.client.store.cache_info()["entries"], 0)
        self.assertEqual(self.client.history("Example", "Icecrown")["snapshots"], [])

    def test_armory_fallback_failures(self):
        for result, status in [(response(ARMORY_PROFILE.replace("Example", "Wrong")), "invalid"),
                               (response(ARMORY_PROFILE.replace("Icecrown</div>", "Other</div>")), "invalid"),
                               (response("<html></html>"), "invalid"), (response({}, 403), "denied")]:
            with self.subTest(status=status):
                self.get.side_effect = [response({}, 404), result]
                row = self.client.character("Example", "Icecrown")[0]
                self.assertEqual(row["status"], status)
                self.assertIsNone(row["data"])

    def test_partial_progression_and_empty_gearsets(self):
        self.get.side_effect = [response({}, 404), response({}, 404),
            response(dict(character=IDENTITY, available=True, complete=False, groups=[])),
            response(dict(character=IDENTITY, gearSets=[]))]
        rows = self.client.character(**IDENTITY, sections=["snapshot","progression","gearsets"])
        self.assertEqual([r["status"] for r in rows], ["cache_miss","partial","ok"])
        self.assertEqual(self.sleep.call_count, 2)
        self.assertGreater(self.sleep.call_args.args[0], 9)

    def test_rate_limit_stops_origin_only(self):
        self.get.side_effect = [response({}, 429), response('<div id="page-content"><div id="livestreams"></div></div>')]
        for row in self.client.character(**IDENTITY, sections=["stats","gearsets"]):
            self.assertEqual(row["status"], "throttled")
        self.assertEqual(self.client.site("streams")[0]["status"], "ok")
        self.assertEqual(self.get.call_count, 2)

    def test_denial_and_redirect(self):
        self.get.side_effect = [response({}, 403), response({}, 302)]
        self.assertEqual(self.client.reference("gems")[0]["status"], "denied")
        self.assertEqual(self.client.reference("enchants")[0]["status"], "denied")
        self.assertEqual(self.client.site("news")[0]["status"], "unavailable")
        self.assertFalse(self.get.call_args.kwargs["allow_redirects"])

    def test_challenge_before_json(self):
        self.get.return_value = response("<title>Just a moment</title>challenge-platform")
        rows = self.client.character(**IDENTITY, sections=["snapshot", "stats"])
        self.assertEqual([r["status"] for r in rows], ["denied", "denied"])
        self.get.assert_called_once()

    def test_invalid_rank_preserves_items(self):
        self.get.return_value = response(dict(character=IDENTITY, items=[], talents={}, uwuLogs="bad"))
        row, = self.client.character(**IDENTITY)
        self.assertEqual(row["status"], "partial")
        self.assertEqual(row["data"]["items"], [])

    def test_invalid_and_noncacheable(self):
        self.get.side_effect = [response({"bad": 1}), response({"1":"a"}, cache="no-store"),
                                response({"1":"b"}, cache="max-age=0, s-maxage=60"), response({"1":"c"})]
        self.assertEqual(self.client.reference("enchants")[0]["status"], "invalid")
        for expected in "abc":
            self.assertEqual(self.client.reference("enchants")[0]["data"]["1"], expected)

    def test_expiry(self):
        self.get.side_effect = [response({"1":"a"}), response({"1":"b"})]
        with patch("warmane.core.time.time", return_value=0) as clock:
            self.client.reference("enchants")
            clock.return_value = 61
            self.assertEqual(self.client.reference("enchants")[0]["data"]["1"], "b")

    def test_untrusted_inputs_and_identity(self):
        for name in ("..", "a/b", "a%2fb", ""):
            with self.assertRaises(ValueError):
                self.client.character(name, "Icecrown")
        self.get.assert_not_called()
        self.get.return_value = response({"character":dict(IDENTITY, name="Other")})
        self.assertEqual(self.client.character(**IDENTITY)[0]["status"], "invalid")

    def test_population_and_board(self):
        self.get.side_effect = [response("""<div id="page-content"><table id="wm-ui-plugin-statistics">
            <tr><td>Icecrown</td><td class="statistics"><img src="/icon"><span>1,200</span></td></tr>
            <tr><td colspan="3"><span>1200</span></td></tr></table></div>"""),
            response("""<div id="page-content"><select id="realm"><option selected value="Other">Other</option>
            </select></div>""")]
        self.assertEqual(self.client.site("population")[0]["data"]["total"], 1200)
        board = self.client.site("pveladder", "Icecrown")[0]
        self.assertEqual(board["status"], "partial")
        self.assertEqual(board["key"]["selected"]["realm"], "Other")

    def test_changelog_reads_one_selection(self):
        self.get.return_value = response("""<div id="page-content">
        <select id="changelogExpansion"><option value="1">Wrath</option><option value="2">Other</option></select>
        <select id="changelogDate"><option value="3">May</option><option value="4">June</option></select>
        <div class="page-articles-changelog"><table></table><h3>Items</h3><li>Change</li></div></div>""")
        row = self.client.site("changelog")[0]
        self.assertEqual(row["key"], {"expansion":"Wrath","id":3})
        self.assertEqual(row["data"]["sections"][0]["changes"][0]["text"], "Change")
        self.get.assert_called_once()
