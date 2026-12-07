#!/usr/bin/env python3
"""Fill a fresh Design sync meeting note the way a person would type it during the meeting.

    python3 demo/fill_design_sync.py <notes>/meetings/2026-12-09-design-sync.md

The demo runs this instead of driving an editor; it only edits the markdown file.
"""
import re
import sys
from pathlib import Path

SECTIONS = {
    "Decisions": [
        "- Ship filters behind a flag — Ana — avoids a big-bang launch",
        "- Keep BM25, tune field boosts — Ana, Marco",
    ],
    "Action items": [
        "- [ ] me — Write ranking-weights proposal — Fri",
        "- [ ] Ana — Sign off on ranking weights — Mon",
        "- [ ] Marco — Mock up filter chips — Dec 16",
        "- [ ] ? — Decide staging DB size",
    ],
    "Notes (raw)": [
        "- filters are ready for staging; ranking weights still need sign-off",
        "- nobody owns the staging DB size yet",
    ],
}


def fill(path):
    p = Path(path)
    lines = p.read_text(encoding="utf-8").split("\n")
    lines = [("Goal of this meeting: ship filters, settle ranking" if l.startswith("Goal of this meeting:") else l)
             for l in lines]
    out, skip = [], False
    for line in lines:
        if line.startswith("## "):
            skip = False
            name = line[3:].strip()
            if name in SECTIONS:
                out += [line] + SECTIONS[name] + [""]
                skip = True
                continue
        if not skip:
            out.append(line)
        elif line.lstrip().startswith("<!--") or re.match(r"^-\s*(\[ \]\s*)?(Owner — task — due date)?$", line):
            continue
    p.write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    fill(sys.argv[1])
    print(f"filled {sys.argv[1]}")
