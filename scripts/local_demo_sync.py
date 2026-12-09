"""Run the local mock documentation-sync workflow for a Git commit."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


DEFAULT_API_URL = "http://127.0.0.1:8002"
DEFAULT_SECRET = "test-local-webhook-secret"


def request_json(
    api_url: str,
    method: str,
    path: str,
    payload: dict | None = None,
) -> dict:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        f"{api_url.rstrip('/')}{path}",
        data=body,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8")
        raise RuntimeError(f"{method} {path} failed ({exc.code}): {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the local API at {api_url}") from exc


def git_output(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def start_api(repo_root: Path, api_url: str) -> subprocess.Popen | None:
    try:
        request_json(api_url, "GET", "/health")
        return None
    except RuntimeError:
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "docsync.api.app:app",
                "--host",
                "127.0.0.1",
                "--port",
                api_url.rsplit(":", 1)[1],
            ],
            cwd=repo_root,
            env={
                **__import__("os").environ,
                "DOCSYNC_GITHUB_WEBHOOK_SECRET": DEFAULT_SECRET,
            },
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(30):
            try:
                request_json(api_url, "GET", "/health")
                return process
            except RuntimeError:
                time.sleep(0.2)
        process.terminate()
        raise RuntimeError("The local API did not become ready.")


def changed_files(commit: str) -> list[dict]:
    result = subprocess.run(
        ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit],
        check=True,
        capture_output=True,
        text=True,
    )
    return [
        {"path": path, "status": "modified"}
        for path in result.stdout.splitlines()
        if path
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default=DEFAULT_API_URL)
    parser.add_argument("--commit", default=None)
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()

    repo_root = Path(git_output("rev-parse", "--show-toplevel"))
    api_process = start_api(repo_root, args.api_url)

    try:
        commit = args.commit or git_output("rev-parse", "HEAD")
        branch = git_output("branch", "--show-current")
        try:
            before = git_output("rev-parse", f"{commit}^")
        except subprocess.CalledProcessError:
            before = "1" * 40
        after = commit
        files = changed_files(commit)

        payload = {
            "repository": {"full_name": "local/repository"},
            "ref": f"refs/heads/{branch}",
            "before": before,
            "after": after,
            "changed_files": files,
        }
        payload_bytes = json.dumps(payload).encode("utf-8")
        signature = hmac.new(
            DEFAULT_SECRET.encode("utf-8"),
            payload_bytes,
            hashlib.sha256,
        ).hexdigest()

        webhook_request = Request(
            f"{args.api_url.rstrip('/')}/webhooks/github",
            data=payload_bytes,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-GitHub-Event": "push",
                "X-GitHub-Delivery": f"local-{commit[:12]}",
                "X-Hub-Signature-256": f"sha256={signature}",
            },
        )
        with urlopen(webhook_request, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))

        print(json.dumps(result, indent=2))
        proposal_id = result.get("proposal_id")
        if result.get("status") == "duplicate":
            proposals = request_json(args.api_url, "GET", "/proposals")
            matching = [
                proposal
                for proposal in proposals.get("proposals", [])
                if proposal.get("base_commit_sha") == after
            ]
            if matching:
                proposal_id = matching[-1]["proposal_id"]
        if not proposal_id:
            return 0

        if args.approve:
            approved = request_json(
                args.api_url,
                "POST",
                f"/proposals/{proposal_id}/approve",
                {
                    "reviewer_identity": "maintainer",
                    "current_commit_sha": after,
                },
            )
            print(json.dumps(approved, indent=2))

        if args.publish:
            published = request_json(
                args.api_url,
                "POST",
                f"/proposals/{proposal_id}/publish",
                {
                    "branch_name": f"docs/local-{commit[:12]}",
                    "triggering_ref": f"refs/heads/{branch}",
                    "current_commit_sha": after,
                },
            )
            print(json.dumps(published, indent=2))

            docs_dir = repo_root / "docs" / "demo-updates"
            docs_dir.mkdir(parents=True, exist_ok=True)
            update_file = docs_dir / f"{commit[:12]}.md"
            update_file.write_text(
                "# Local Documentation Update\n\n"
                f"- Source commit: `{commit}`\n"
                f"- Branch: `{branch}`\n"
                "- Changed files:\n"
                + "".join(f"  - `{item['path']}`\n" for item in files),
                encoding="utf-8",
            )
            print(f"Documentation demo output: {update_file}")
        return 0
    finally:
        # Keep a newly started local API running so proposals can be reviewed.
        del api_process


if __name__ == "__main__":
    raise SystemExit(main())
