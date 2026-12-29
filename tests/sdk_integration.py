"""Offline asyncio tests. No external service or Discord account is required."""
import asyncio
import unittest
from unittest.mock import patch

import httpx

from warmane import (AccessDenied, CacheMiss, Character, DataUnavailable, get_character,
                     InvalidResponse, RateLimited, WarmaneClient)

KEY = dict(name="Example", realm="Icecrown")
SNAPSHOT = dict(character=dict(KEY, level=80, gearScore=5300, guild={"name":"Example guild"}),
                talents={"spec1":{"name":"Test","talentString":"0021"}},
                items=[None, {"itemId":42, "gemId1":55}],
                uwuLogs={"specId":"2"}, updatedAt="2026-11-10T00:00:00Z")


class SDKTests(unittest.IsolatedAsyncioTestCase):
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

    async def test_typed_helpers_and_cache(self):
        self.get.return_value = httpx.Response(200, json=SNAPSHOT)
        player = await self.client.get_character(**KEY)
        self.assertIsInstance(player, Character)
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

    async def test_errors(self):
        for code, error in [(404,CacheMiss),(403,AccessDenied),(429,RateLimited),(500,DataUnavailable),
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
        with self.assertRaises(ValueError):
            await self.client.get_character("../name","Test")
        await self.client.aclose()
        with self.assertRaises(RuntimeError):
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
