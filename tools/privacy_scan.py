"""Scan files for private information before they are committed or published.

python tools/privacy_scan.py            scan every tracked and untracked (not ignored) file
python tools/privacy_scan.py --staged   scan only staged files (used by the pre-commit hook)

Built-in checks: personal Windows/Mac/Linux home paths, drive-letter paths, email addresses, API keys,
batch/message ids. Your own private words (real names, friends' names, places you live) go in
tools/private_terms.txt, one per line. That file is git-ignored and never leaves your computer.
Install as a hook:  python tools/privacy_scan.py --install-hook
"""
import os, re, sys, subprocess
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TERMS = os.path.join(ROOT, "tools", "private_terms.txt")
PATTERNS = {
    "home folder path": re.compile(r"(?i)[A-Z]:[\\/]+Users[\\/]+(?!<|you|your|name|me\b)[^\\/\s\"'<>]+|/Users/(?!<|you)[^/\s]+|/home/(?!<|you|user\b)[^/\s]+"),
    "drive path": re.compile(r"(?<![A-Za-z])[D-Z]:[\\/](?!Footage|Videos|SFX|Music|x\\|music\\|sfx\\)[^\s\"'`<>|]{3,}"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@(?!anthropic\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "API key": re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9]{32,}|AIza[0-9A-Za-z_-]{30,}"),
    "batch/message id": re.compile(r"msgbatch_[A-Za-z0-9]+|msg_01[A-Za-z0-9]{10,}"),
}
SKIP = re.compile(r"\.(png|jpg|jpeg|gif|ico|dll|exe|mp4|mp3|wav)$", re.I)


def files(staged):
    if staged:
        out = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"], cwd=ROOT, capture_output=True, text=True).stdout
    else:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout
    return [f for f in out.splitlines() if f and not SKIP.search(f) and f not in ("tools/private_terms.txt", "tools/privacy_scan.py")]


def main():
    if "--install-hook" in sys.argv:
        hook = os.path.join(ROOT, ".git", "hooks", "pre-commit")
        open(hook, "w", newline="\n").write('#!/bin/sh\npython tools/privacy_scan.py --staged || { echo "privacy scan failed: commit blocked"; exit 1; }\n')
        os.chmod(hook, 0o755); print("installed", hook); return
    terms = [t.strip() for t in open(TERMS, encoding="utf-8").read().splitlines() if t.strip() and not t.startswith("#")] if os.path.exists(TERMS) else []
    if not terms:
        print("note: tools/private_terms.txt is empty or missing; only built-in checks run")
    hits = 0
    for f in files("--staged" in sys.argv):
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            continue
        try:
            text = open(p, encoding="utf-8").read()
        except UnicodeDecodeError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for name, rx in PATTERNS.items():
                for m in rx.finditer(line):
                    print(f"{f}:{n}: {name}: {m.group(0)[:60]}"); hits += 1
            low = line.lower()
            for t in terms:
                if t.lower() in low:
                    print(f"{f}:{n}: private term"); hits += 1
    print("clean" if not hits else f"{hits} finding(s)")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
