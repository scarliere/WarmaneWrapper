import unittest
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient
    from warmane_tools.api import app, client
except ImportError as exc:
    if exc.name not in {"fastapi","httpx"}:
        raise
    raise unittest.SkipTest("Install the api and test extras") from exc

from warmane import Warmane
from tests.test_warmane import IDENTITY, response


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.wrapper = Warmane(":memory:")
        self.addCleanup(self.wrapper.store.db.close)
        self.addCleanup(self.wrapper.session.close)
        app.dependency_overrides[client] = lambda: self.wrapper
        self.addCleanup(app.dependency_overrides.clear)
        self.http = TestClient(app)
        self.addCleanup(self.http.close)

    def test_docs_health(self):
        self.assertEqual(self.http.get("/health").json(), {"status":"ok"})
        self.assertIn("/uwu/{realm}/{name}/{spec}", self.http.get("/openapi.json").json()["paths"])
        self.assertEqual(self.http.get("/docs").status_code, 200)

    def test_profile_and_validation(self):
        with patch.object(self.wrapper.session,"get",return_value=response(dict(character=IDENTITY,items=[],talents={}))) as get:
            result = self.http.get("/characters/Icecrown/Test")
            self.assertEqual(result.json()[0]["status"], "ok")
            self.assertEqual(result.headers["cache-control"], "no-store")
            self.assertEqual(self.http.get("/characters/Icecrown/Test?section=garbage").status_code,422)
            self.assertEqual(self.http.get("/site/bad").status_code,422)
            get.assert_called_once()

    def test_cache_miss(self):
        with patch.object(self.wrapper.session,"get",return_value=response({},404)):
            self.assertEqual(self.http.get("/characters/Icecrown/Test").status_code,404)

    def test_dashboard_and_readiness(self):
        board = self.http.get("/guilds/Icecrown/%3Ctest%3E/dashboard")
        self.assertIn("&lt;test&gt;", board.text)
        self.assertNotIn("<test>", board.text)
        with patch.object(self.wrapper.session, "get") as get:
            get.return_value = response(dict(character=dict(IDENTITY,gearScore=5100),items=[],talents={}))
            r = self.http.get("/characters/Icecrown/Test/readiness?minimum_gs=5000")
            self.assertEqual(r.json()["result"], "met")
