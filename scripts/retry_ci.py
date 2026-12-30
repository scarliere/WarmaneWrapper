"""Retry only confirmed transient failures in non-publishing GitHub workflows."""
import json
import os
import subprocess
import time
from pathlib import Path

WORKFLOWS = {".github/workflows/ci.yml", ".github/workflows/release.yml"}
RUNNER_ERRORS = (
    "job was not acquired by runner of type hosted",
    "hosted runner lost communication",
    "runner has received a shutdown signal",
    "internal github actions error",
)
NETWORK_ERRORS = (
    "temporary failure in name resolution", "connection reset by peer",
    "could not resolve host", "read timed out", "connection timed out",
    "502 bad gateway", "503 service unavailable", "504 gateway timeout",
)


def api(path, *, post=False):
    args = ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"]
    if post:
        subprocess.run([*args, "--method", "POST", "--silent"], check=True)
    else:
        return json.loads(subprocess.check_output(args, timeout=30))


def transient(job):
    job_id = int(job["id"])
    annotations = api(f"check-runs/{job_id}/annotations?per_page=100")
    for note in annotations:
        message = note["message"].lower()
        if any(reason in message for reason in RUNNER_ERRORS):
            return True

    # Generic exit codes and arbitrary test output are not evidence of an outage.
    if job["conclusion"] != "failure":
        return False
    failed = [s["name"] for s in job["steps"] if s["conclusion"] == "failure"]
    if len(failed) != 1 or not failed[0].startswith((
        "Run actions/checkout@", "Run actions/setup-python@", "Run python -m pip install ",
    )):
        return False
    log = subprocess.run(
        ["gh", "run", "view", "--repo", os.environ["GITHUB_REPOSITORY"],
         "--job", str(job_id), "--log-failed"],
        capture_output=True, timeout=60,
    )
    return log.returncode == 0 and any(
        reason.encode() in log.stdout.lower() for reason in NETWORK_ERRORS
    )


def retry(run):
    if (run["path"] not in WORKFLOWS or run["conclusion"] != "failure"
            or not 1 <= run["run_attempt"] <= 3):
        return
    path = f"actions/runs/{int(run['id'])}"
    page = api(f"{path}/jobs?per_page=100")
    if len(page["jobs"]) != page["total_count"]:
        raise RuntimeError("Incomplete job list")
    failed = [j for j in page["jobs"] if j["conclusion"] not in ("success", "skipped")]
    eligible = [j["id"] for j in failed if j["conclusion"] in ("failure", "cancelled") and transient(j)]
    if not eligible:
        print("No confirmed transient failures.")
        return

    # GitHub accepts only one rerun request at a time for the same run.
    target = (f"{path}/rerun-failed-jobs" if len(eligible) == len(failed)
              else f"actions/jobs/{int(eligible[0])}/rerun")
    print(f"Retry {run['run_attempt']}/3 in five minutes: {target}", flush=True)
    time.sleep(300)
    latest = api(path)
    if (latest["status"] == "completed" and latest["conclusion"] == "failure"
            and latest["run_attempt"] == run["run_attempt"] and latest["path"] == run["path"]):
        api(target, post=True)
    else:
        print("Run changed while waiting. Skipping retry.")


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf8"))
    retry(event["workflow_run"])
