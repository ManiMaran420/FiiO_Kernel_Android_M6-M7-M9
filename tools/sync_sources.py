#!/usr/bin/env python3
"""Verify and fetch pinned upstream trees; never execute downloaded code."""
import argparse, json, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def read_lock():
    entries = json.loads((ROOT / "sources.lock.json").read_text())["sources"]
    seen = set()
    for e in entries:
        if not re.fullmatch(r"[a-z0-9-]+", e["id"]) or e["id"] in seen or not re.fullmatch(r"[0-9a-f]{40}", e["commit"]) or not re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.git", e["url"]):
            raise ValueError("Invalid source pin")
        seen.add(e["id"])
    return entries
def git(path, *args, capture=False):
    return subprocess.run(["git", "-C", str(path), *args], check=True, text=True, capture_output=capture).stdout
def sync(entry):
    path = ROOT / ".sources" / entry["id"]
    path.mkdir(parents=True, exist_ok=True)
    if not (path / ".git").exists():
        if any(path.iterdir()):
            raise RuntimeError("Refusing nonempty directory")
        git(path, "init")
        git(path, "remote", "add", "origin", entry["url"])
    if git(path, "remote", "get-url", "origin", capture=True).strip() != entry["url"]:
        raise RuntimeError("Unexpected origin")
    if git(path, "status", "--porcelain", capture=True).strip():
        raise RuntimeError("Refusing dirty checkout")
    git(path, "fetch", "--depth=1", "origin", entry["commit"])
    git(path, "checkout", "--detach", "FETCH_HEAD")
    if git(path, "rev-parse", "HEAD", capture=True).strip() != entry["commit"]:
        raise RuntimeError("Commit mismatch")
    print("Verified", entry["id"], entry["commit"])
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--only", action="append", default=[])
    args = parser.parse_args()
    entries = read_lock()
    if set(args.only) - {e["id"] for e in entries}:
        parser.error("Unknown source")
    for e in entries:
        if not args.only or e["id"] in args.only:
            if args.list:
                print(e["id"], e["commit"], e["url"])
            else:
                sync(e)
if __name__ == "__main__":
    main()
