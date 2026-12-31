import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from warmane import Warmane
from tests.test_warmane import response


class StorageTests(unittest.TestCase):
    def test_cross_client_cache_pacing_and_suspension(self):
        with tempfile.TemporaryDirectory() as d, patch("warmane.core.time.sleep") as sleep:
            path = Path(d) / "state.db"
            with Warmane(path) as a, patch.object(a.session, "get", return_value=response({"1":"one"})):
                a.reference("enchants")
            with Warmane(path) as b, patch.object(b.session, "get") as get:
                self.assertEqual(b.reference("enchants")[0]["data"], {"1":"one"})
                get.assert_not_called()
                denied = response({}, 429)
                denied.headers["Retry-After"] = "300"
                get.return_value = denied
                b.reference("gems")
                sleep.assert_called_once()
            with Warmane(path) as c, patch.object(c.session, "get") as get:
                row = c.reference("glyphs")[0]
                self.assertEqual(row["status"], "throttled")
                self.assertIn("HTTP 429", row["issues"][0])
                self.assertIn("Wait at least", row["issues"][0])
                get.assert_not_called()

    def test_inflight_lease(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "state.db"
            with Warmane(path) as a, Warmane(path) as b:
                token, _ = a.store.reserve("test")
                self.assertIsNone(b.store.reserve("test")[0])
                a.store.release("test", token)
                self.assertIsNotNone(b.store.reserve("test")[0])
