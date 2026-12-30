"""Exercise retry selection without contacting GitHub or sleeping."""
import os
import unittest
from unittest.mock import Mock, patch

from scripts import retry_ci


RUN = dict(id=100, path=".github/workflows/ci.yml", run_attempt=1,
           conclusion="failure", status="completed")
CAPACITY = "The job was not acquired by Runner of type hosted even after multiple attempts"


def job(number, conclusion="cancelled", step=None):
    return dict(id=number, conclusion=conclusion,
                steps=[] if not step else [dict(name=step, conclusion="failure")])


class RetryTests(unittest.TestCase):
    def simulate(self, jobs, reasons, run=RUN, latest=None):
        posts = []

        def api(path, post=False):
            if post:
                posts.append(path)
            elif path == "actions/runs/100/jobs?per_page=100":
                return dict(jobs=jobs, total_count=len(jobs))
            elif path == "actions/runs/100":
                return latest or run
            else:
                return [dict(message=reasons[int(path.split("/")[1])])]

        with patch.object(retry_ci, "api", side_effect=api), patch.object(retry_ci.time, "sleep") as sleep:
            retry_ci.retry(run)
            if posts:
                sleep.assert_called_once_with(300)
        return posts

    def test_only_failed_jobs_and_three_retry_limit(self):
        jobs = [job(1, "success"), job(2), job(3)]
        for attempt in (1, 2, 3, 4):
            result = self.simulate(jobs, {2: CAPACITY, 3: CAPACITY}, dict(RUN, run_attempt=attempt))
            self.assertEqual(result, ["actions/runs/100/rerun-failed-jobs"] if attempt <= 3 else [])

    def test_mixed_failure_targets_only_infrastructure(self):
        jobs = [job(1, "failure", "Run python -m unittest"), job(2)]
        self.assertEqual(self.simulate(jobs, {1: "Test failed", 2: CAPACITY}),
                         ["actions/jobs/2/rerun"])

    def test_no_manual_cancellation_or_publishing(self):
        for change in (dict(conclusion="cancelled"), dict(path=".github/workflows/publish.yml")):
            self.assertEqual(self.simulate([job(1)], {1: CAPACITY}, dict(RUN, **change)), [])
        self.assertEqual(self.simulate([job(1)], {1: "The operation was canceled."}), [])

    def test_stale_event(self):
        self.assertEqual(self.simulate([job(1)], {1: CAPACITY}, latest=dict(RUN, run_attempt=2)), [])

    @patch.dict(os.environ, GITHUB_REPOSITORY="example/test")
    @patch("scripts.retry_ci.subprocess.run")
    def test_network_only_during_setup(self, command):
        command.return_value = Mock(returncode=0, stdout=b"Connection reset by peer")
        for step in ("Run pip-audit", "Run mypy", "Run python -m unittest"):
            self.assertEqual(self.simulate([job(1, "failure", step)], {1: "exit 1"}), [])
        command.assert_not_called()
        jobs = [job(1, "failure", "Run python -m pip install .")]
        self.assertEqual(self.simulate(jobs, {1: "exit 1"}), ["actions/runs/100/rerun-failed-jobs"])
        command.return_value.stdout = b"Could not find a version"
        self.assertEqual(self.simulate(jobs, {1: "exit 1"}), [])
