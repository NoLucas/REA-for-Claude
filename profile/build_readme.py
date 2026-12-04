#!/usr/bin/env python3
"""Rebuild README.md: fill the marker blocks with live data from the GitHub REST API.

Usage: GITHUB_TOKEN=... python build_readme.py [--user NoLucas] [--readme README.md]
Standard library only. No token also works (lower rate limit)."""
import argparse, json, os, pathlib, re, urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://api.github.com"


def get(path):
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json", "User-Agent": "build-readme"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def day(ts):
    return ts[:10]


def releases(user, repos, limit=8):
    def latest(repo):
        try:
            rel = get(f"/repos/{user}/{repo['name']}/releases?per_page=1")
        except Exception:
            return None
        return (repo, rel[0]) if rel else None

    with ThreadPoolExecutor(8) as ex:
        found = [x for x in ex.map(latest, repos[:30]) if x]
    found.sort(key=lambda x: x[1]["published_at"] or x[1]["created_at"], reverse=True)
    return [
        f"[{r['name']} {rel['tag_name']}]({rel['html_url']}) - {day(rel['published_at'] or rel['created_at'])}"
        for r, rel in found[:limit]
    ] or ["_No releases yet_"]


def updated(repos, limit=8):
    return [f"[{r['name']}]({r['html_url']}) - {day(r['pushed_at'])}" for r in repos[:limit]] or ["_Nothing yet_"]


def commits(user, limit=8):
    out, seen = [], set()
    for ev in get(f"/users/{user}/events/public?per_page=100"):
        if ev["type"] != "PushEvent":
            continue
        for c in reversed(ev["payload"].get("commits", [])):
            if c["sha"] in seen:
                continue
            seen.add(c["sha"])
            msg = c["message"].splitlines()[0].replace("[", "\\[").replace("]", "\\]")
            if len(msg) > 60:
                msg = msg[:57] + "..."
            url = f"https://github.com/{ev['repo']['name']}/commit/{c['sha']}"
            out.append(f"[{msg}]({url}) - {day(ev['created_at'])}")
    return out[:limit] or ["_No recent commits_"]


def replace(text, name, lines):
    body = "\n\n".join(lines)
    pat = re.compile(rf"(<!-- {name} starts -->).*?(<!-- {name} ends -->)", re.S)
    return pat.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(2)}", text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="NoLucas")
    ap.add_argument("--readme", default=str(pathlib.Path(__file__).with_name("README.md")))
    a = ap.parse_args()
    repos = [r for r in get(f"/users/{a.user}/repos?sort=pushed&per_page=100&type=owner") if not r["fork"] and not r["private"]]
    path = pathlib.Path(a.readme)
    text = path.read_text(encoding="utf-8")
    text = replace(text, "releases", releases(a.user, repos))
    text = replace(text, "repos", updated(repos))
    text = replace(text, "commits", commits(a.user))
    path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
