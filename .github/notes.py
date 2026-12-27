"""Set every GitHub release's notes from its section of CHANGELOG.md."""
import json, os, re, subprocess, sys

REPO = os.environ.get("GITHUB_REPOSITORY", "tmh20447/registryboard")


def sections(text):
    parts = re.split(r"^## \[([^\]]+)\].*$", text, flags=re.M)
    return {v: body.strip() for v, body in zip(parts[1::2], parts[2::2])}


def notes(version, body):
    owner, name = REPO.split("/")
    return f"{body}\n\n---\n**Image:** `ghcr.io/{owner}/{name}:{version}`\n"


if __name__ == "__main__":
    log = sections(open("CHANGELOG.md", encoding="utf-8").read())
    if "--dry" in sys.argv:
        for v, b in log.items():
            print(v, len(notes(v, b)))
        sys.exit()
    for r in json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/releases?per_page=100"])):
        v = r["tag_name"].lstrip("v")
        if not log.get(v):
            print(f"::warning::{r['tag_name']} has no section in CHANGELOG.md")
        elif (r["body"] or "").replace("\r\n", "\n").strip() != notes(v, log[v]).strip():
            subprocess.run(["gh", "release", "edit", r["tag_name"], "--notes-file", "-"], input=notes(v, log[v]), text=True, check=True)
            print("updated", r["tag_name"])
