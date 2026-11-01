# ynh-auto-merge

Watches YunoHost app repos for `yunohost-bot` version-bump PRs and merges them
once every ci-apps runner is green and GitHub reports the PR clean. Anything
red, pending, or ambiguous is left for a human.

## Add an app

Edit `APPS` in `.github/workflows/auto-merge.yml` (space-separated):

```
APPS: YunoHost-Apps/opengym_ynh YunoHost-Apps/myapp_ynh
```

Requires `push` on the repo (granted by the org to app contributors).

## Rules

- Only PRs authored by `yunohost-bot`.
- Every CI host's latest badge on the PR must be brightgreen.
- `mergeable` true and `mergeable_state` clean, re-checked at merge time.

## Setup

Repo secret `PAT`: a classic PAT with `repo` scope, same account that has push
on the target repos. Runs every 30 min; `workflow_dispatch` for a manual pass;
set `DRY_RUN: "1"` to log decisions without merging.
