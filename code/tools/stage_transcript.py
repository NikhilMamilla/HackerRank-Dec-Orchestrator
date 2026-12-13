"""Stage the authentic Claude Code session files for agent-trace.zip (redacting credentials and e-mail addresses only).

  python code/tools/stage_transcript.py --session-dir "<~/.claude/projects/<project>>" [--out agent-trace]

Copies every session JSONL of the project with its subagents/ and tool-results/ folders unchanged except for replacing (a) every value of a credential
variable in the repository .env and (b) e-mail addresses with fixed placeholders; unreadable entries are listed, never skipped silently. Re-run it right
before packaging so the archive covers the session up to the moment of submission preparation."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
KEY_PATTERNS = [re.compile(r"nvapi-[A-Za-z0-9_\-]{20,}"), re.compile(r"gsk_[A-Za-z0-9]{20,}"), re.compile(r"sk-or-[A-Za-z0-9_\-]{20,}")]
KEEP_EMAILS = {"noreply@anthropic.com"}


def secrets() -> list:
    out = []
    p = REPO / ".env"
    if p.is_file():
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                v = v.strip().strip("\"'")
                if len(v) >= 12 and re.search(r"KEY|TOKEN|SECRET|PASSWORD|AUTH", k, re.I):
                    out.append(v)
    return out


def redact(text: str, sec: list) -> tuple:
    n = 0
    for s in sec:
        if s in text:
            n += text.count(s)
            text = text.replace(s, "[REDACTED-CREDENTIAL]")
    for pat in KEY_PATTERNS:
        text, k = pat.subn("[REDACTED-CREDENTIAL]", text)
        n += k
    def em(m):
        return m.group(0) if m.group(0) in KEEP_EMAILS else "[REDACTED-EMAIL]"
    text, k = EMAIL.subn(em, text)
    return text, n + k


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--session-dir", required=True)
    ap.add_argument("--out", default=str(REPO / "agent-trace"))
    a = ap.parse_args(argv)
    src, dst = Path(a.session_dir), Path(a.out) / "claude-code"
    sec = secrets()
    files, redactions, skipped = 0, 0, []
    for root, dirs, fs in os.walk(src):
        rel = Path(root).relative_to(src)
        if rel.parts and rel.parts[0] == "memory":
            dirs[:] = []
            continue
        for f in fs:
            p = Path(root) / f
            out = dst / rel / f
            try:
                if p.suffix in (".jsonl", ".json", ".txt", ".md"):
                    t, k = redact(p.read_text(encoding="utf-8", errors="replace"), sec)
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_text(t, encoding="utf-8", newline="\n")
                    redactions += k
                else:
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(p.read_bytes())
                files += 1
            except OSError as e:
                skipped.append(f"{p}: {type(e).__name__}")
    print(json.dumps({"staged_files": files, "redactions": redactions, "skipped_unreadable": skipped, "out": str(dst)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
