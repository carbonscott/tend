#!/usr/bin/env python3
"""Seed a notes folder with the mockup's story: week 50 of 2026, up to the end of Wed Dec 9.

    python3 demo/seed.py /tmp/demo-notes

The files are what a person would have written with tend by Wednesday evening. The demo,
the end-to-end tests and the proof run all start from this exact state.
"""
import sys
from pathlib import Path

FILES = {
    # ---------------------------------------------------------------- dailies
    "daily/2026-12-07.md": """# 2026-12-07

## Top 3
- [x] Kick off the search-revamp sprint
- [x] Write the 1:1 agenda for Priya
- [ ] Clean up old feature flags

## Also
- [x] Book the offsite room

## Log
- 10:15 — sprint goals agreed: filters, ranking v2, staging DB

## Carry over → tomorrow
""",
    "daily/2026-12-08.md": """# 2026-12-08

## Top 3
- [x] Run ranking v1 vs v2 on the eval set
- [x] Get VPN access sorted
- [ ] Clean up old feature flags ↻1

## Also
- [x] Waiting on VPN access from IT #blocked

## Log
- 16:05 — BM25 titles were over-boosted; per-field normalization fixed it

## Carry over → tomorrow
""",
    "daily/2026-12-09.md": """# 2026-12-09

## Top 3
- [x] Prep the design sync
- [x] Finish the filters PR
- [x] Pair with Marco on chips

## Also
- [ ] Reply to Marco about the offsite

## Log
- 17:40 — filters PR merged, staging deploy tomorrow

## Carry over → tomorrow
- [ ] Email Priya about Q1 budget
- [ ] Review Ana's PR #412
- [ ] Clean up old feature flags ↻2
""",
    # ---------------------------------------------------------------- meetings
    "meetings/2026-11-25-design-sync.md": """# Design sync — 2026-11-25
Attendees: Ana, Marco, Lee, me
Goal of this meeting: agree the filter UI
Tags: #meeting
Project: search-revamp
Closed: 2026-11-25 · routed 2 items, 1 decisions

## Decisions
- Filters live in a side panel — Ana — keeps results full width

## Action items
- [ ] Marco — Filter panel sketch — Dec 1
- [ ] me — Draft ranking eval set — Dec 2
""",
    "meetings/2026-12-07-priya-1on1.md": """# Priya 1:1 — 2026-12-07
Attendees: Priya, me
Goal of this meeting: hiring plan for Q1
Tags: #meeting
Project:

## Decisions
-

## Action items
- [ ] me — Send Priya the hiring rubric — Mon

## Notes (raw)
- two openings in Q1, rubric first
""",
    # ---------------------------------------------------------------- projects
    "projects/search-revamp/brief.md": """# Project: Search revamp
Started: 2026-11-02 · Tags: #project

**Why:** people can't find old docs; search ranks by recency only.

**Done looks like:** filters in production and ranking v2 beating v1 on the eval set.

**Not doing:**
- semantic search this quarter

## Milestones
- [x] M1 — filters behind a flag
- [ ] M2 — ranking v2 in production

## Risks / unknowns
- staging DB quota

## Next action
- Get Ana's sign-off on ranking weights
""",
    "projects/search-revamp/log.md": """# Search revamp — log

## 2026-12-08
- Did: ran v1 and v2 on the eval set
- Learned: BM25 needs per-field length normalization
- Stuck on:
- Next: get Ana's sign-off on ranking weights

## 2026-12-09
- Did: merged the filters PR
- Learned:
- Stuck on: staging DB quota
- Next: get Ana's sign-off on ranking weights
""",
    "projects/garden-planner/brief.md": """# Project: Garden planner
Started: 2026-10-18 · Tags: #project

**Why:** last year the tomatoes shaded everything else.

**Done looks like:** a bed-by-bed plan before seed-starting in January.

**Not doing:**
- automated watering

## Milestones
- [x] M1 — measure the beds
- [ ] M2 — planting grid

## Risks / unknowns
- how much sun the south bed really gets

## Next action
- Sketch the bed-layout grid on paper
""",
    "projects/garden-planner/log.md": """# Garden planner — log

## 2026-12-06
- Did: read the spacing chart
- Learned: Tomatoes and basil share a 45 cm spacing
- Stuck on:
- Next: sketch the bed-layout grid on paper
""",
    "projects/home-network/brief.md": """# Project: Home network
Started: 2026-10-30 · Tags: #project

**Why:** the office corner drops video calls.

**Done looks like:** stable calls from every room.

**Not doing:**
- rewiring the house

## Milestones
- [ ] M1 — measure signal in each room

## Risks / unknowns
-

## Next action
<!-- Always exactly one, always concrete. Refresh it at the weekly review. -->
-
""",
    "projects/home-network/log.md": """# Home network — log

## 2026-11-17
- Did: mapped the dead spots
- Learned:
- Stuck on: which mesh system
- Next:
""",
    # ---------------------------------------------------------------- shared tracker
    "shared/search-revamp.md": """# search-revamp — status
Owner: you · Last updated: 2026-12-08 · Health: 🟡 yellow

## This week
| Task | Owner | Status | Due | Notes |
|------|-------|--------|-----|-------|
| Ranking-weights proposal | you | in progress | Fri | |

## Blocked / needs decision
-

## Decisions log
- 2026-11-12 — Scope is filters plus ranking — team — semantic search waits
- 2026-11-16 — Eval set of 50 real queries — Ana — measures what users hit
- 2026-11-19 — Weekly status in this file — team — one place to look
- 2026-11-25 — Filters live in a side panel — Ana — keeps results full width
- 2026-11-30 — Demo every Friday — team — keeps stakeholders close
""",
    # ---------------------------------------------------------------- TILs
    "til/2026-01-20-ssh-agent-forwarding-lets-root-on-the-remote-host-use-your-keys.md":
        "# TIL: SSH agent forwarding lets root on the remote host use your keys\nDate: 2026-01-20 · Tags: #til #security\n",
    "til/2026-03-14-git-worktree-lets-two-branches-be-checked-out-at-once.md":
        "# TIL: git worktree lets two branches be checked out at once\nDate: 2026-03-14 · Tags: #til #git\n",
    "til/2026-05-02-http-308-keeps-the-method-and-body-301-may-not.md":
        "# TIL: HTTP 308 keeps the method and body, 301 may not\nDate: 2026-05-02 · Tags: #til #http\n",
    "til/2026-07-09-sqlite-wal-mode-lets-readers-keep-reading-while-one-writer-writes.md":
        "# TIL: SQLite WAL mode lets readers keep reading while one writer writes\nDate: 2026-07-09 · Tags: #til #sqlite\n",
    "til/2026-10-03-tmux-capture-pane-e-keeps-the-colour-escape-codes.md":
        "# TIL: tmux capture-pane -e keeps the colour escape codes\nDate: 2026-10-03 · Tags: #til #tmux\n",
    "til/2026-11-28-python-s-sort-is-stable-so-multi-key-sorts-can-run-in-passes.md":
        "# TIL: Python's sort is stable, so multi-key sorts can run in passes\nDate: 2026-11-28 · Tags: #til #python\n",
}


def seed(root):
    root = Path(root)
    for rel, text in FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    for d in ("daily", "til", "meetings", "projects", "shared"):
        (root / d).mkdir(parents=True, exist_ok=True)
    return root


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: seed.py <notes-dir>")
    print(f"seeded {seed(sys.argv[1])} with {len(FILES)} files")
