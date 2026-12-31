"""Offline asyncio tests. No external service or Discord account is required."""
import asyncio
import sqlite3
import tempfile
import unittest
from tests.test_analysis import GUILD_HTML
from tests.test_warmane import ARMORY_PROFILE
from pathlib import Path
from unittest.mock import patch

import httpx

from warmane import (AccessDenied, CacheMiss, Character, DataUnavailable, get_character,
                     InvalidResponse, QueueFull, RateLimited, RequestTimeout, WarmaneClient, WarmaneError)

KEY = dict(name="Example", realm="Icecrown")
SNAPSHOT = dict(character=dict(KEY, level=80, gearScore=5300, guild={"name":"Example guild"}),
                talents={"spec1":{"name":"Test","talentString":"0021"}},
                items=[None, {"itemId":42, "gemId1":55}],
                uwuLogs={"specId":"2"}, updatedAt="2026-11-10T00:00:00Z")


class SDKTests(unittest.IsolatedAsyncioTestCase):
    async def test_guild(self):
        self.get.return_value = httpx.Response(200, text=GUILD_HTML, headers={"content-type":"text/html"})
        guild, members = await asyncio.gather(self.client.get_guild("Example Guild"),
                                               self.client.get_guild_roster("Example Guild"))
        self.get.assert_awaited_once()
        self.assertEqual(guild.members, members)
        self.assertEqual((guild.guild_master, guild.faction, guild.pve_points), ("Test", "Horde", 416))
        m = members[0]
        self.assertEqual((m.realm, m.level, m.character_class, m.faction, m.achievement_points),
                         ("Icecrown", 80, "Death Knight", "Horde", 1200))
        self.assertEqual(m.professions, ("Mining", "Engineering"))
        with self.assertRaises(ValueError):
            await self.client.get_guild("../bad")
        with patch("warmane_tools.sdk.asyncio.sleep"), self.assertRaises(InvalidResponse):
            await self.client.get_guild("Wrong")

    async def test_partial_guild(self):
        html = GUILD_HTML.replace("1 member", "2 members")
        self.get.return_value = httpx.Response(200, text=html, headers={"content-type":"text/html"})
        guild = await self.client.get_guild("Example Guild")
        self.assertFalse(guild.complete)
        self.assertEqual(len(guild.members), 1)
        with self.assertRaisesRegex(DataUnavailable, "VARIAN"):
            await self.client.get_guild_roster("Example Guild")

    async def test_burst_and_shutdown(self):
        entered, release = asyncio.Event(), asyncio.Event()

        async def respond(url):
            entered.set()
            await release.wait()
            return httpx.Response(200, json=SNAPSHOT)

        self.get.side_effect = respond
        with self.assertLogs("warmane.sdk", level="DEBUG") as logs:
            tasks = [asyncio.create_task(self.client.get_character("Example")) for _ in range(500)]
            try:
                await asyncio.wait_for(entered.wait(), 5)
                for task in tasks[:50]:
                    task.cancel()
                closing = asyncio.create_task(self.client.aclose())
                await asyncio.sleep(0)
                self.assertFalse(closing.done())
                with self.assertRaises(RuntimeError):
                    await self.client.get_character("Example")
            finally:
                release.set()
            await asyncio.wait_for(closing, 5)
            results = await asyncio.gather(*tasks, return_exceptions=True)
        self.assertEqual(sum(isinstance(r, Character) for r in results), 450)
        self.assertEqual(self.client.cache_info()["coalesced"], 499)
        self.assertFalse(self.client._inflight)
        self.get.assert_awaited_once()
        self.assertEqual(logs.records[0].outcome, "ok")
        self.assertNotIn("Example", str(vars(logs.records[0])))

    async def test_queue_recovers_after_outage(self):
        async def down(url):
            raise httpx.ConnectError("offline")

        self.get.side_effect = down
        with patch("warmane_tools.sdk.asyncio.sleep"):
            results = await asyncio.gather(*(self.client.get_character(f"Test{i}") for i in range(200)),
                                           return_exceptions=True)
            self.assertTrue(all(isinstance(r, (QueueFull, DataUnavailable)) for r in results))
            self.assertGreater(self.client.cache_info()["rejected"], 0)
            self.assertEqual(self.client.cache_info()["queued"], 0)
            self.get.side_effect = None
            self.get.return_value = httpx.Response(200, json=SNAPSHOT)
            await self.client.get_character("Example")

    async def test_storage_errors_and_expiry(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "state.db"
            db.write_bytes(b"broken")
            async with WarmaneClient(db) as client:
                with patch.object(client._http, "get") as get:
                    with self.assertRaises(WarmaneError):
                        await client.get_character("Example")
                    get.assert_not_called()
            self.assertEqual(db.read_bytes(), b"broken")
            db = Path(tmp) / "healthy.db"
            async with WarmaneClient(db) as client:
                with patch.object(client._http, "get", return_value=httpx.Response(200, json=SNAPSHOT)) as get:
                    await client.get_character("Example")
                    conn = client._store.db
                    conn.execute("PRAGMA busy_timeout=1")
                    with conn:
                        conn.execute("UPDATE cache SET expires=0")
                    other = sqlite3.connect(db)
                    try:
                        other.execute("BEGIN IMMEDIATE")
                        with self.assertRaisesRegex(WarmaneError, "storage"):
                            await client.get_character("Example")
                    finally:
                        other.close()
                    get.assert_awaited_once()
                    with patch("warmane_tools.sdk.asyncio.sleep"):
                        await client.get_character("Example")
                    self.assertEqual(get.await_count, 2)

    async def test_malformed_payload_recovery(self):
        self.get.side_effect = [httpx.Response(200, content=b"[" * 5000, headers={"Content-Type": "application/json"}),
                                httpx.Response(200, json=SNAPSHOT)]
        with patch("warmane_tools.sdk.asyncio.sleep"):
            with self.assertRaises(InvalidResponse):
                await self.client.get_character("Example")
            await self.client.get_character("Example")

    async def test_busy_provider(self):
        entered, release = asyncio.Event(), asyncio.Event()

        async def respond(url):
            if "/Slow/" in url:
                entered.set()
                await release.wait()
                return httpx.Response(200, json=dict(SNAPSHOT, character=dict(KEY, name="Slow")))
            if url.endswith("/2"):
                return httpx.Response(200, json=dict(name="Example", server="Icecrown", bosses={}))
            return httpx.Response(200, json=SNAPSHOT)

        async with WarmaneClient(":memory:", max_queue=0) as client:
            with patch.object(client._http, "get", side_effect=respond) as get, patch("warmane_tools.sdk.asyncio.sleep"):
                await client.get_character("Example")
                slow = asyncio.create_task(client.get_character("Slow"))
                try:
                    await asyncio.wait_for(entered.wait(), 2)
                    await asyncio.wait_for(client.get_character("Example"), 2)
                    await asyncio.wait_for(client.get_uwu_logs("Example", spec=2), 2)
                    with self.assertRaisesRegex(QueueFull, "GALLYWIX"):
                        await asyncio.wait_for(client.get_character("Other"), 2)
                    self.assertEqual(client.cache_info()["active"], 1)
                finally:
                    release.set()
                    await slow
                self.assertEqual(get.await_count, 3)
                self.assertEqual(client.cache_info(), dict(hits=1, misses=3, rejected=1,
                                 coalesced=0, timeouts=0, active=0, queued=0))

    async def test_timeout_releases_slot(self):
        async def hang(url):
            await asyncio.Event().wait()

        async with WarmaneClient(":memory:", timeout=0.05) as client:
            with patch.object(client._http, "get", side_effect=hang) as get, patch("warmane_tools.sdk.asyncio.sleep"):
                with self.assertRaises(RequestTimeout):
                    await client.get_character("Example")
                get.side_effect = None
                get.return_value = httpx.Response(200, json=SNAPSHOT)
                await client.get_character("Example")
                self.assertEqual(client.cache_info()["timeouts"], 1)

    async def test_bulk(self):
        for kwargs in (dict(timeout=float("nan")), dict(timeout=0), dict(max_queue=-1)):
            with self.assertRaises(ValueError):
                WarmaneClient(**kwargs)
        with self.assertRaises(ValueError):
            await self.client.get_characters(["Example", "../"])
        self.get.assert_not_called()
        self.get.side_effect = [httpx.Response(200, json=SNAPSHOT), httpx.Response(404), httpx.Response(404)]
        with patch("warmane_tools.sdk.asyncio.sleep"):
            results = await self.client.get_characters(["Example", "Missing", "Example"])
        self.assertEqual(list(results), ["Example", "Missing"])
        self.assertIsInstance(results["Example"], Character)
        self.assertIsInstance(results["Missing"], CacheMiss)
        self.assertEqual(self.get.await_count, 3)

    async def test_one_call(self):
        with patch.dict("os.environ", WARMANE_DB=":memory:"), patch.object(
                httpx.AsyncClient, "get", return_value=httpx.Response(200, json=SNAPSHOT)) as get:
            player = await get_character("Example")
            self.assertEqual(player.gearscore, 5300)
            self.assertTrue(get.await_args.args[0].endswith("/Example/Icecrown"))

    async def test_default_realm_and_override(self):
        async with WarmaneClient(":memory:", realm="Lordaeron") as client:
            with patch.object(client._http, "get") as get, patch("warmane_tools.sdk.asyncio.sleep"):
                get.side_effect = [httpx.Response(200,json=dict(SNAPSHOT,character=dict(KEY,realm="Lordaeron"))),
                                   httpx.Response(200,json=SNAPSHOT)]
                self.assertEqual((await client.get_character("Example")).realm, "Lordaeron")
                self.assertEqual((await client.get_character("Example", "Icecrown")).realm, "Icecrown")
                self.assertEqual((await client.get_talents("Example"))["spec1"].points, 3)
                self.assertEqual(get.await_count, 2)

    async def asyncSetUp(self):
        self.client = WarmaneClient(":memory:")
        self.addAsyncCleanup(self.client.aclose)
        request = patch.object(self.client._http, "get")
        self.get = request.start()
        self.addCleanup(request.stop)

    async def test_gear_names_preserve_ids_and_raw_snapshot(self):
        row = dict(itemId=49623, enchantId=3789, gemId1=40117, gemId3=3525, transmogId=50730)
        self.get.return_value = httpx.Response(200, json=dict(SNAPSHOT, items=[row]))
        player = await self.client.get_character("Example")
        item, = await self.client.get_equipment("Example")
        self.assertEqual(player.equipment[0], item)
        self.assertEqual(item.item_name, "Shadowmourne")
        self.assertEqual(item.enchant_name, "Berserking")
        self.assertEqual(item.gem_names, ("Fractured Cardinal Ruby", None, "Fractured Cardinal Ruby"))
        self.assertEqual(item.gem_ids, (40117, None, 3525))
        self.assertEqual(item.transmog_name, "Glorenzelg, High-Blade of the Silver Hand")
        self.assertEqual(player.raw["items"], [row])
        self.get.assert_awaited_once()

    async def test_equipment_stats_are_per_caller(self):
        row = dict(itemId=49623, enchantId=3789, gemId1=40117, gemId3=3525)
        self.get.return_value = httpx.Response(200, json=dict(SNAPSHOT, items=[row]))
        plain, enriched = await asyncio.gather(
            self.client.get_character("Example"), self.client.get_equipment("Example", include_stats=True))
        self.assertIsNone(plain.equipment[0].gem_stats)
        self.assertIsNone(plain.equipment[0].enchant_stats)
        self.assertEqual(enriched[0].gem_stats, ("+20 Armor Penetration Rating", None, "+20 Armor Penetration Rating"))
        self.assertIn("Chance on hit: +400 Attack Power", enriched[0].enchant_stats)
        bulk = await self.client.get_characters(["Example"], include_stats=True)
        self.assertEqual(bulk["Example"].equipment, enriched)
        self.assertEqual(bulk["Example"].raw["items"], [row])
        self.get.assert_awaited_once()

    async def test_typed_helpers_and_cache(self):
        self.get.return_value = httpx.Response(200, json=SNAPSHOT)
        player = await self.client.get_character(**KEY)
        self.assertIsInstance(player, Character)
        self.assertEqual(player.source, "raiding")
        self.assertEqual((player.gearscore, player.guild), (5300,"Example guild"))
        self.assertEqual(player.equipment[0].gem_ids, (55,None,None))
        self.assertEqual(player.talents["spec1"].ranks, (0,0,2,1))
        self.assertEqual((await self.client.get_talents(**KEY))["spec1"].points, 3)
        self.assertEqual((await self.client.get_equipment(**KEY))[0].index, 1)
        self.get.assert_awaited_once()

    async def test_coalescing_and_cancellation(self):
        entered, finish = asyncio.Event(), asyncio.Event()
        async def wait(url):
            entered.set()
            await finish.wait()
            return httpx.Response(200,json=SNAPSHOT,headers={"Cache-Control":"no-store"})
        self.get.side_effect = wait
        first = asyncio.create_task(self.client.get_character(**KEY))
        await asyncio.wait_for(entered.wait(), 3)
        second = asyncio.create_task(self.client.get_equipment(**KEY))
        first.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await first
        finish.set()
        self.assertEqual((await second)[0].item_id,42)
        self.get.assert_awaited_once()

    async def test_progression_partial(self):
        award = dict(id=42,title="Boss",earned=True)
        payload = dict(character=KEY, available=True, complete=False,
                       groups=[dict(raidSizes=[dict(raidSize=10, achievements=[award,award])])])
        self.get.return_value = httpx.Response(200, json=payload)
        progress = await self.client.get_progression(**KEY)
        self.assertFalse(progress.complete)
        self.assertTrue(progress.issues)
        self.assertEqual(len(progress.achievements),1)
        self.assertTrue(progress.achievements[0].earned)

    async def test_local_reservation_countdown(self):
        from warmane_tools.provider import RAIDING
        from warmane_tools.store import Store

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "shared.db"
            store = Store(path)
            try:
                with patch("warmane_tools.store.time.time", return_value=1000):
                    token, _ = store.reserve(RAIDING)
                async with WarmaneClient(path) as client:
                    with patch.object(client._http, "get", return_value=httpx.Response(200, json=SNAPSHOT)) as get:
                        with patch("warmane_tools.store.time.time", return_value=1073.8):
                            with self.assertRaises(RateLimited) as caught:
                                await client.get_character("Example")
                        self.assertEqual(caught.exception.code, "CHROMIE")
                        self.assertEqual(caught.exception.retry_after, 47)
                        self.assertIn("local lookup", str(caught.exception))
                        self.assertIn("Retry in 47 seconds", str(caught.exception))
                        get.assert_not_awaited()
                        store.release(RAIDING, token, delay=0)
                        self.assertEqual((await client.get_character("Example")).name, "Example")
            finally:
                store.db.close()

    async def test_http_rate_limit_countdown(self):
        self.get.return_value = httpx.Response(429, headers={"Retry-After": "45"})
        for now, seconds in [(1000, 45), (1015, 30), (1046, None)]:
            with patch("warmane_tools.provider.time.time", return_value=now):
                with self.assertRaises(RateLimited) as caught:
                    await self.client.get_character("Example")
            self.assertEqual(caught.exception.code, "NOZDORMU")
            self.assertEqual(caught.exception.retry_after, seconds)
            self.assertIn("HTTP 429", str(caught.exception))
        self.get.assert_awaited_once()

    async def test_armory_fallback(self):
        self.get.side_effect = [httpx.Response(404), httpx.Response(200, text=ARMORY_PROFILE,
                                headers={"content-type": "text/html", "cache-control": "max-age=60"}),
                                httpx.Response(404)]
        plain, player = await asyncio.gather(self.client.get_character("Example"),
                                            self.client.get_character("Example", include_stats=True))
        self.assertEqual(self.get.await_count, 2)
        self.assertEqual(self.get.await_args.args[0],
                         "https://armory.warmane.com/character/Example/Icecrown/profile")
        self.assertEqual((player.source, player.name, player.realm), ("armory", "Example", "Icecrown"))
        self.assertEqual((player.race, player.character_class, player.level), ("Blood Elf", "Death Knight", 80))
        self.assertEqual((player.gearscore, player.average_item_level, player.talents, player.updated_at),
                         (None, None, None, None))
        item = player.equipment[0]
        self.assertEqual((item.index, item.item_id, item.enchant_id, item.transmog_id), (1, 51286, 3817, 12))
        self.assertEqual(item.gem_ids, (3628, None, 3525))
        self.assertEqual(item.source, "armory")
        self.assertIsNone(plain.equipment[0].gem_stats)
        self.assertIn("Armor Penetration", item.gem_stats[2])
        self.assertEqual(player.raw["specializations"], {"Frost": "0 / 71 / 0"})
        with patch("warmane_tools.sdk.asyncio.sleep"):
            self.assertEqual((await self.client.get_character("Example")).source, "armory")
        self.assertEqual(self.get.await_count, 3)

    async def test_unavailable_armory_gear_is_unknown(self):
        page = ARMORY_PROFILE.replace("item-model", "hidden")
        self.get.side_effect = [httpx.Response(404), httpx.Response(200, text=page,
                                headers={"content-type": "text/html"})]
        player = await self.client.get_character("Example")
        self.assertIsNone(player.equipment)
        self.assertEqual(player.level, 80)

    async def test_fallback_respects_armory_limit(self):
        self.get.side_effect = [httpx.Response(404), httpx.Response(429, headers={"Retry-After": "90"})]
        with self.assertRaises(RateLimited) as caught:
            await self.client.get_character("Example")
        self.assertEqual(caught.exception.retry_after, 90)
        self.assertEqual(self.get.await_count, 2)

    async def test_snapshot_cache_miss(self):
        self.get.return_value = httpx.Response(404)
        with self.assertRaises(CacheMiss) as caught:
            await self.client.get_character("Example", "Realm Two")
        self.assertEqual(caught.exception.code, "MAIEV")
        self.assertIn("Example on Realm Two (HTTP 404)", str(caught.exception))
        self.assertTrue(caught.exception.__suppress_context__)
        with patch("warmane_tools.sdk.asyncio.sleep"), self.assertRaisesRegex(DataUnavailable, "VALEERA"):
            await self.client.get_stats("Example", "Realm Two")

    async def test_error_codes(self):
        for reply, code in [
            (httpx.Response(403), "GARROSH"),
            (httpx.Response(503), "DEATHWING"), (httpx.Response(400), "SYLVANAS"),
            (httpx.Response(302), "WRATHION"), (httpx.Response(200, text="html"), "KALECGOS"),
            (httpx.Response(200, json={}), "YSERA"),
            (httpx.Response(200, json=dict(character=dict(KEY, name="Other"))), "ONYXIA"),
            (httpx.TimeoutException("timeout"), "JAINA"), (httpx.ConnectError("offline"), "THRALL"),
        ]:
            with self.subTest(code=code):
                async with WarmaneClient(":memory:") as client:
                    with patch.object(client._http, "get", side_effect=[reply]), self.assertRaises(WarmaneError) as caught:
                        await client.get_character("Example")
                    self.assertEqual(caught.exception.code, code)
                    self.assertTrue(str(caught.exception).startswith(f"[{code}] "))

    async def test_errors(self):
        for code, error in [(403,AccessDenied),(429,RateLimited),(500,DataUnavailable),
                            (200,InvalidResponse)]:
            async with WarmaneClient(":memory:") as client:
                with patch.object(client._http,"get",return_value=httpx.Response(code,json={})) as get:
                    with self.assertRaises(error):
                        await client.get_character(**KEY)
                    if code in (403,429):
                        with self.assertRaises(error):
                            await client.get_stats(**KEY)
                    get.assert_awaited_once()

    async def test_uwu_infers_only_provider_spec(self):
        self.get.side_effect = [httpx.Response(200,json=SNAPSHOT),
            httpx.Response(200,json={"name":"Example","server":"Icecrown","bosses":{}})]
        self.assertEqual((await self.client.get_uwu_logs(**KEY))["bosses"], {})
        self.assertTrue(self.get.await_args.args[0].endswith("/Icecrown/Example/2"))

    async def test_invalid_input_and_shutdown(self):
        with self.assertRaisesRegex(ValueError, "KHADGAR"):
            await self.client.get_character("../name","Test")
        await self.client.aclose()
        with self.assertRaisesRegex(RuntimeError, "TIRION"):
            await self.client.get_population()
        self.get.assert_not_called()

    async def test_population(self):
        html = """<div id="page-content"><table id="wm-ui-plugin-statistics">
        <tr><td>Test</td><td class="statistics"><img src="/icon"><span>30</span></td></tr>
        <tr><td colspan="3"><span>30</span></td></tr></table></div>"""
        self.get.return_value = httpx.Response(200,text=html,headers={"Content-Type":"text/html"})
        self.assertEqual((await self.client.get_population())["total"],30)

    async def test_compare(self):
        other = dict(SNAPSHOT,character=dict(KEY,name="Other",gearScore=5400))
        self.get.side_effect = [httpx.Response(200,json=x) for x in (SNAPSHOT,other)]
        with patch("warmane_tools.sdk.asyncio.sleep") as sleep:
            diff = await self.client.compare_characters("Example","Other","Icecrown")
        self.assertEqual(diff["differences"]["gearScore"],100)
        self.assertGreater(sleep.await_args.args[0], 9)
