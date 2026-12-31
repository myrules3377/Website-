"""Wait for the newest compatible sequential curriculum-training run.

The CI job must never download a hard-coded, stale model artifact. This helper
selects a successful training workflow run on the same branch whose commit is
an ancestor of the current verification commit, then writes its run ID to the
GitHub Actions output file.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
import urllib.parse
import urllib.request
from typing import Any


def list_training_runs(repository: str, branch: str, token: str) -> list[dict[str, Any]]:
    query = urllib.parse.urlencode({"branch": branch, "per_page": 20})
    url = (
        f"https://api.github.com/repos/{repository}/actions/workflows/"
        f"curriculum-training.yml/runs?{query}"
    )
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    runs = payload.get("workflow_runs")
    if not isinstance(runs, list):
        raise ValueError("GitHub API response is missing workflow_runs.")
    return runs


def is_ancestor(candidate_sha: str, current_sha: str) -> bool:
    if not candidate_sha or not current_sha:
        return False
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", candidate_sha, current_sha],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result.returncode == 0


def commits_are_related(candidate_sha: str, current_sha: str) -> bool:
    """Accept training commits on either side of the verification commit.

    A training workflow may finish on a newer commit pushed to the same branch
    after the verification workflow started. Requiring the training commit to
    be an ancestor rejects that valid run and leaves CI polling until timeout.
    Both commits must still be on the requested branch (enforced by the API
    branch filter in list_training_runs).
    """
    return is_ancestor(candidate_sha, current_sha) or is_ancestor(current_sha, candidate_sha)


def choose_compatible_run(runs: list[dict[str, Any]], current_sha: str) -> dict[str, Any] | None:
    for run in runs:
        if run.get("event") not in {"push", "pull_request"}:
            continue
        head_sha = run.get("head_sha")
        if isinstance(head_sha, str) and commits_are_related(head_sha, current_sha):
            return run
    return None


def wait_for_run(
    repository: str,
    branch: str,
    current_sha: str,
    token: str,
    timeout_minutes: int,
    poll_seconds: int = 30,
) -> int:
    deadline = time.monotonic() + timeout_minutes * 60
    last_seen: tuple[int, str, str] | None = None
    while time.monotonic() < deadline:
        runs = list_training_runs(repository, branch, token)
        selected = choose_compatible_run(runs, current_sha)
        if selected is not None:
            run_id = int(selected["id"])
            status = str(selected.get("status", ""))
            conclusion = str(selected.get("conclusion") or "")
            current = (run_id, status, conclusion)
            if current != last_seen:
                print(f"Training workflow run={run_id} status={status} conclusion={conclusion}", flush=True)
                last_seen = current
            if status == "completed":
                if conclusion != "success":
                    raise RuntimeError(
                        f"Matching curriculum training run {run_id} completed with conclusion={conclusion!r}."
                    )
                return run_id
        else:
            print("No compatible curriculum training run found yet; waiting.", flush=True)
        time.sleep(poll_seconds)
    raise TimeoutError(
        f"No successful sequential curriculum-training run appeared within {timeout_minutes} minutes."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY"), required=False)
    parser.add_argument("--branch", default=os.environ.get("CURRENT_BRANCH"), required=False)
    parser.add_argument("--current-sha", default=os.environ.get("CURRENT_SHA"), required=False)
    parser.add_argument("--timeout-minutes", type=int, default=310)
    args = parser.parse_args()
    token = os.environ.get("GH_TOKEN")
    if not args.repository or not args.branch or not args.current_sha or not token:
        parser.error("repository, branch, current SHA, and GH_TOKEN are required.")
    if not 1 <= args.timeout_minutes <= 320:
        parser.error("--timeout-minutes must be between 1 and 320.")
    try:
        run_id = wait_for_run(
            args.repository, args.branch, args.current_sha, token, args.timeout_minutes
        )
    except (OSError, ValueError, RuntimeError, TimeoutError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"training-run selection failed: {type(exc).__name__}: {exc}\n")
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        parser.exit(1, "GITHUB_OUTPUT is not set; cannot pass the training run ID to later steps.\n")
    with open(output_path, "a", encoding="utf-8") as output:
        output.write(f"run_id={run_id}\n")
    print(f"selected_training_run_id={run_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
