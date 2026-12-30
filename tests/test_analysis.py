import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from warmane import Warmane
from warmane_tools import analysis
from tests.test_warmane import IDENTITY, response


# Mocked pacing must still give each history observation a distinct time.
OBSERVATIONS = [datetime(2026, 1, 1, second=s, tzinfo=timezone.utc) for s in (0, 10, 20)]


GUILD_HTML = """<div class="information-left"><div class="name">Example Guild</div>
<div class="level-faction-realm">Horde Guild, Icecrown, 1 member<br>416 PVE Points</div></div>
<table><thead><tr><th>Name</th><th>Race</th><th>Class</th><th>Faction</th><th>Level</th>
<th>Rank</th><th>Achievements Points</th><th>Professions</th></tr></thead>
<tbody id="data-table-list"><tr><td><a href="/character/Test/Icecrown/profile">Test</a></td>
<td><img alt="Blood Elf"></td><td><img alt="Death Knight"></td><td><img alt="Horde"></td>
<td>80</td><td>Guild Master</td><td>1,200</td><td><img alt="Mining"><img alt="Engineering"></td>
</tr></tbody></table>"""


class AnalysisTests(unittest.TestCase):
    def test_readiness(self):
        snapshot = {"character":{"gearScore":5200}}
        self.assertEqual(analysis.readiness(snapshot,None,5000)["result"],"met")
        self.assertEqual(analysis.readiness(snapshot,None,5300)["result"],"unmet")
        self.assertEqual(analysis.readiness(snapshot,None,5000,required=[123])["result"],"unknown")
        self.assertRaises(ValueError,analysis.readiness,snapshot,None)

    def test_changes_and_duplicates(self):
        a = dict(character=IDENTITY, items=[{"itemId":1,"enchantId":2},{"itemId":3},{"itemId":3}])
        b = dict(character=IDENTITY, items=[{"itemId":3},{"itemId":1,"enchantId":4}])
        diff = analysis.compare(a,b)
        self.assertEqual(diff["removed"],[3])
        self.assertEqual(diff["enhancements"]["1"]["enchantId"],[2,4])

    def test_lockouts(self):
        self.assertEqual(analysis.lockouts("WW1\nRaid\tHeroic\t25\t600")[0]["resetEpoch"],600)
        self.assertRaises(ValueError,analysis.lockouts,"not an export")

    @patch("warmane.core.time.sleep")
    @patch("warmane_tools.provider.datetime")
    def test_guild_latest_only(self, clock, sleep):
        clock.now.side_effect = OBSERVATIONS
        with Warmane(":memory:") as c, patch.object(c.session,"get") as get:
            for guild in ("Test Guild", None):
                identity = dict(IDENTITY,guild=guild)
                get.return_value = response(dict(character=identity,items=[],talents={}), cache="max-age=0")
                c.character(**IDENTITY,track=True)
                self.assertEqual(len(c.guild("test guild","Icecrown")["members"]), int(bool(guild)))

    def test_armory(self):
        html = """<div id="spec-0" class="talents-container"><div class="talent-frame">
        <div class="talent-tree"><div class="tier"><a class="talent col1" href="/spell=123">
        <span class="talent-points">2/5</span></a></div></div>
        <div class="talent-tree-info"><span>Holy</span><span>2</span></div></div></div>"""
        nodes = analysis.armory_talents(html)[0]["trees"][0]["nodes"]
        self.assertEqual(nodes[0]["spellId"], 123)
        self.assertRaises(ValueError, analysis.armory_talents, html.replace("2/5","1/5"))
        self.assertEqual(analysis.decode_talents("003")[2], {"position":3, "rank":3})

    def test_catalog_filters_non_gems(self):
        item, = analysis.equipment([dict(itemId=49623, enchantId=2649, gemId1=41386, gemId2=2787)])
        self.assertEqual(item["itemName"], "Shadowmourne")
        self.assertEqual(item["enchantName"], "+12 Stamina")
        self.assertEqual(item["gemNames"], [None, None, None])

    def test_equipment(self):
        gear = analysis.equipment([{"itemId":2,"gemId1":7,"enchantId":3}],
            {"3":"Test"}, {"7":{"name":"X"},"8":{"name":"Y","enchant_id":7}})
        self.assertEqual(gear[0]["enchantName"],"Test")
        self.assertEqual(len(gear[0]["gems"][0]["candidates"]), 2)

    def test_uwu(self):
        with Warmane(":memory:") as c, patch.object(c.session,"get") as get:
            get.return_value = response(dict(name="Test", server="Icecrown", bosses={"Boss":{}}))
            self.assertEqual(c.uwu("Test","Icecrown",3)[0]["status"], "ok")
            self.assertTrue(get.call_args.args[0].endswith("/character/Icecrown/Test/3"))
            self.assertRaises(ValueError, c.uwu, "Test","Icecrown",4)

    def test_guild_html(self):
        html = """<table><thead><tr><th>Name</th><th>Rank</th></tr></thead>
        <tbody id="data-table-list"><tr><td><a href="/character/Test/Icecrown/profile">Test</a></td>
        <td>Officer</td></tr></tbody></table>"""
        member = analysis.guild_profile(html)["members"][0]
        self.assertEqual(member["rank"], "Officer")
        self.assertIsNone(member["professions"])
        self.assertIsNone(member["level"])

    def test_roster_identity_and_count(self):
        with self.assertRaises(ValueError):
            analysis.guild_profile(GUILD_HTML, "Example Guild", "Lordaeron")
        html = GUILD_HTML.replace('<img alt="Mining"><img alt="Engineering">', "")
        data = analysis.guild_profile(html.replace("1,200", "0"))
        self.assertEqual(data["members"][0]["professions"], [])
        self.assertEqual(data["members"][0]["achievement_points"], 0)
        row = html[html.index("<tr><td>"):html.index("</tbody>")]
        self.assertEqual(len(analysis.guild_profile(html.replace(row, row * 2))["members"]), 1)
        empty = html.replace(row, "")
        with self.assertRaises(ValueError):
            analysis.guild_profile(empty)
        self.assertEqual(analysis.guild_profile(empty.replace("1 member", "0 members"))["members"], [])

    def test_no_store(self):
        with Warmane(":memory:") as c, patch.object(c.session,"get") as get:
            get.return_value = response(dict(character=IDENTITY, items=[], talents={}),cache="no-store")
            self.assertEqual(c.character(**IDENTITY,track=True)[0]["status"],"partial")
            self.assertFalse(c.history(**IDENTITY)["snapshots"])

    @patch("warmane.core.time.sleep")
    @patch("warmane_tools.provider.datetime")
    def test_history(self, clock, sleep):
        clock.now.side_effect = OBSERVATIONS
        with Warmane(":memory:") as c, patch.object(c.session,"get") as get:
            for item in (1,2):
                get.return_value = response(dict(character=IDENTITY, items=[{"itemId":item}], talents={}),cache="max-age=0")
                c.character(**IDENTITY, track=True)
            get.return_value = response(dict(character=IDENTITY,available=True,complete=True,
                groups=[{"raidSizes":[{"raidSize":10,"achievements":[{"earned":True,"id":123}]}]}]))
            c.character(**IDENTITY,sections="progression",track=True)
            h = c.history(**IDENTITY)
            self.assertEqual(h["snapshots"][-1]["changes"]["added"], [2])
            self.assertEqual(h["achievements"][0]["firstObservedIds"], ["123"])
