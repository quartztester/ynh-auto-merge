#!/usr/bin/env python3
"""Auto-merge yunohost-bot version-bump PRs once every ci-apps runner is green.

Maintainer-side watcher: merges only PRs authored by yunohost-bot on repos
listed in APPS, only when every CI badge reports success and GitHub says the
PR is clean. Everything else is left for a human.

shortcut: trusts the ci-apps badge for the newest job id posted in bot
comments; upgrade if the org ever posts real GitHub check-runs, use them.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request

BADGE_RE = re.compile(r"https://(ci-apps[\w-]*)\.yunohost\.org/ci/api/job/(\d+)/badge")
BOT = "yunohost-bot"


def gh(endpoint, **params):
    if params:
        endpoint += "?" + "&".join(f"{k}={v}" for k, v in params.items())
    out = subprocess.run(["gh", "api", endpoint], capture_output=True, text=True, check=True)
    return json.loads(out.stdout) if out.stdout.strip() else None


def badge(host, job_id):
    url = f"https://{host}.yunohost.org/ci/api/job/{job_id}/badge"
    with urllib.request.urlopen(url, timeout=20) as resp:
        b = json.load(resp)
    # observed truth: green = message "done" + color brightgreen; red = "failure"
    return b.get("message", "") == "done" and b.get("color", "") == "brightgreen"


def latest_jobs(comments):
    """Last job id per CI host across the bot's comments (chronological)."""
    jobs = {}
    for c in comments:
        if c.get("user", {}).get("login") != BOT:
            continue
        for host, jid in BADGE_RE.findall(c.get("body", "")):
            jobs[host] = int(jid)
    return jobs


def process(repo, dry_run):
    merged = []
    prs = gh(f"repos/{repo}/pulls", state="open", per_page=100)
    for pr in prs:
        if pr.get("user", {}).get("login") != BOT:
            continue
        num = pr["number"]
        jobs = latest_jobs(gh(f"repos/{repo}/issues/{num}/comments", per_page=100))
        if not jobs:
            print(f"  PR #{num}: no CI badges yet, skip")
            continue
        results = {host: badge(host, jid) for host, jid in sorted(jobs.items())}
        if not all(results.values()):
            print(f"  PR #{num}: not all green {results}, skip")
            continue
        fresh = gh(f"repos/{repo}/pulls/{num}")
        if not fresh.get("mergeable") or fresh.get("mergeable_state") != "clean":
            print(f"  PR #{num}: green but mergeable_state={fresh.get('mergeable_state')}, skip")
            continue
        if dry_run:
            print(f"  PR #{num}: WOULD MERGE ({pr['title']})")
            merged.append(num)
            continue
        subprocess.run(
            ["gh", "pr", "merge", str(num), "--repo", repo, "--merge"],
            check=True)
        subprocess.run(
            ["gh", "pr", "comment", str(num), "--repo", repo, "--body",
             "Auto-merged: all ci-apps runners green. Watcher: quartztester/ynh-auto-merge"],
            check=False)
        print(f"  PR #{num}: MERGED ({pr['title']})")
        merged.append(num)
    return merged


def main():
    repos = os.environ.get("APPS", "").split()
    dry_run = os.environ.get("DRY_RUN", "0") == "1"
    if not repos:
        sys.exit("APPS env is empty; list repos like 'YunoHost-Apps/opengym_ynh'")
    total = 0
    for repo in repos:
        print(f"{repo}:")
        total += len(process(repo, dry_run))
    print(f"done, {total} merged")


if __name__ == "__main__":
    main()
