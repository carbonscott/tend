#!/usr/bin/env python3
"""Render annotated screenshots from the run's tmux captures (proof/evidence/snaps/*.ansi).

    <venv>/bin/python proof/render_shots.py proof/evidence

Each capture's cells and colours become HTML; numbered boxes are placed by searching the
captured text (never by pixel guessing); headless Chromium screenshots it at 2x. Needs
`pip install playwright` and `playwright install chromium`.
"""
import html
import json
import re
import sys
from pathlib import Path

EV = Path(sys.argv[1]).resolve()
OUT = EV / "shots"
BOX = ["#F2B45A", "#7CB7FF", "#FF9A9A", "#7FD49B"]
FONT = "'DejaVu Sans Mono', 'JetBrains Mono', monospace"
LH, CW, FS = 20, 8.43, 14  # line height, cell width (DejaVu Sans Mono at 14px), font size

# claim id -> boxes: (first line containing, last line containing or None, tag, legend[, (col0, col1)])
CALLOUTS = {
    "setup": [
        ("tend init notes", "wrote 6 templates", "adopts the folder",
         "tend init found the seeded note folders and wrote its six templates and a config file."),
        ('eval "$(tend shell bash)"', "shortcuts: d t m", "shortcuts, w skipped",
         "Shell shortcuts turned on d t m p l s f and left w alone, because Linux already has a w command."),
        ("tend doctor", "kept yours: w", "doctor",
         "tend doctor checks the folder, templates, git repo, fzf, editor and shortcuts: all green."),
    ],
    "meeting-new": [
        ('m "Design sync"', "attendees copied", "new note, linked",
         "The m shortcut created the note, linked it to search-revamp, and copied the attendees from the Nov 25 Design sync."),
        ("Attendees: Ana", "Project: search-revamp", "header filled",
         "The file's header: attendees carried over, project linked."),
        ("## Action items", "Decide staging DB size", "4 action items",
         "The notes as typed (by the stand-in script): one item for me, two for teammates, one with no owner."),
    ],
    "daily": [
        ("Carried 3 items", "Clean up old feature flags", "carried, counted",
         "Wednesday's three parked items moved into Thursday with their move counts: two at ↻1, the flags item at ↻3."),
        ("Caught 1 unchecked", "Reply to Marco", "caught",
         "An unchecked item that was never parked is caught and carried too, so it can't silently vanish."),
        ('has moved 3 times', "Moved off today's daily", "↻3 → promoted",
         "At ↻3 tend asks for a decision; p turned the item into a project with a next action and took it off the daily."),
    ],
    "dashboard": [
        ("TODAY", "+ 3 more in Also", "today",
         "Today's Top 3 with progress (1 of 3 done) and the Also count, all carried in from Wednesday."),
        ("NEXT ACTIONS", "search-revamp", "next actions",
         "One next action per project: the promoted project is new today, home-network is flagged stale at 23 days, search-revamp shows its team health."),
        ("WAITING ON YOU", "Design sync (Wed)", "waiting on you",
         "Two meetings still have unrouted action items, each with the command that fixes it."),
        ("FROM YOUR TILs", "SQLite", "a TIL resurfaces",
         "An older TIL comes back, picked by date so it changes every day."),
    ],
    "route": [
        ("ACTION ITEM", "Decide staging DB size", "where each item goes",
         "Each action item's destination: mine to the daily, Ana's and Marco's to the team tracker, the ownerless one to Blocked."),
        ("DECISION", "Keep BM25", "decisions",
         "Both decisions, with who made them, go to the tracker's decisions log."),
        ("route all?", "meeting closed", "routed and closed",
         "One y routes everything and closes the meeting, so the dashboard stops asking about it."),
    ],
    "capture": [
        ('tend + "Ask Lee', "Also #8", "added as #8",
         "tend + adds to Also and reports the number tend ls will use."),
        ('tend . "Root cause', "→ Learned", "log lines",
         "tend . stamps the story time into the daily's Log; with -p and learned: it files the note in the project log."),
        ("tend ls", "8 ○ Ask Lee", "numbered list",
         "tend ls numbers Top 3 then Also, with move counts and where routed items came from."),
        ("tend x 2 8", "Top 3: 2 of 3", "checked off",
         "tend x 2 8 checks off two items by number; Top 3 is now 2 of 3."),
    ],
    "til": [
        ('reads like a topic', "+ til/2026-12-10-partial", "topic → claim",
         "\"postgres indexes\" was flagged as a topic; the claim typed at the prompt became the title and the file name."),
        ("Learned lines", "+ til/2026-12-10-bm25", "harvest",
         "--harvest listed three Learned lines from project logs; picking 2 made the BM25 TIL."),
        ("t -n 5", "3 more", "newest first",
         "The TIL list reads like a list of facts, newest first."),
    ],
    "projects": [
        ("PROJECT", "search-revamp", "every project",
         "Every project with its next action, last log and team health; home-network is 23 days stale."),
        ("garden-planner · log", "brief.md Next action is now", "log with prompts",
         "tend l asked for each field, skipped the empty one, and copied Next into the brief."),
        ("p home --archive", "_archive", "archived",
         "Archiving moved home-network to projects/_archive/, keeping its brief and log."),
    ],
    "shared": [
        ("THIS WEEK", "Decide staging DB size", "the tracker",
         "The team tracker in the terminal: the routed tasks, including the blocked one with no owner."),
        ("tend decide search", "unblocked", "decide → unblock",
         "tend decide logged Lee's decision and unblocked the matching item, setting Lee as its owner."),
        ("--health green --copy", "Latest decision", "copied summary",
         "Health set to green, and the chat summary went to the tmux buffer: show-buffer prints it back."),
    ],
    "weekly": [
        ("1  DAILIES", "Kept at", "step 1 · dailies",
         "Items that moved twice: one scheduled for Monday, one done, one kept."),
        ("2  MEETINGS", "meeting closed", "step 2 · meetings",
         "The Priya 1:1's forgotten action item was found and routed to the daily."),
        ("3  PROJECTS", "search-revamp", "step 3 · projects",
         "Each project's next action was confirmed, and one was replaced."),
        ("Review done", "Next review", "done and logged",
         "The review ends with a summary line written into Friday's daily."),
    ],
    "find": [
        ('f "#blocked"', "Waiting on VPN", "tag search",
         "A tag search across every note type; the staging DB item is no longer blocked, so only Tuesday's line is left."),
        ("f --decisions", "Scope is filters", "decisions, newest first",
         "Every decision across trackers in the last 30 days, newest first."),
    ],
    "picker": [
        ("> ranking", "enter opens", "query", "fzf opened with the query; 17 notes match.", (0, 62)),
        ("mtg Nov 25", None, "selected", "The selected hit: an action item in the Nov 25 Design sync.", (0, 62)),
        ("meetings/2026-11-25-design-sync.md", "Draft ranking eval set", "live preview",
         "The preview pane shows that note around the hit, with the matching line marked.", (62, 118)),
    ],
    "gitlog": [
        ("tend weekly review", "tend meeting$", "18 commits by tend",
         "git's own record: autocommit made one commit per change, 18 in all, newest first, with wall-clock times."),
        ("seed: the week so far", None, "the seed", "The starting state, committed before tend touched anything."),
    ],
    "readback": [
        ("Thu Top 3: done items", "git: working tree clean", "27 checks",
         "proof/readback.sh reads the folder with grep, awk and git only, sharing no code with tend: every row PASS."),
        ("readback: 0 failed", None, "0 failed", "The read-back's own total."),
    ],
}
ORDER = ["setup", "meeting-new", "daily", "dashboard", "route", "capture", "til", "projects", "shared", "weekly",
         "find", "picker", "gitlog", "readback"]


def xterm(n):
    base = ["#1c1f24", "#ff8787", "#87d787", "#ffd787", "#87afff", "#d7afff", "#87d7d7", "#d0d0d0",
            "#6c6c6c", "#ff8787", "#87d787", "#ffd787", "#87afff", "#d7afff", "#87d7d7", "#ffffff"]
    if n < 16:
        return base[n]
    if n < 232:
        n -= 16
        v = [0, 95, 135, 175, 215, 255]
        return "#%02x%02x%02x" % (v[n // 36], v[(n // 6) % 6], v[n % 6])
    g = 8 + (n - 232) * 10
    return "#%02x%02x%02x" % (g, g, g)


def parse(text):
    """ANSI text -> list of lines, each a list of (char, style dict)."""
    lines, cur = [], []
    st = {}
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\x1b" and i + 1 < len(text) and text[i + 1] == "[":
            m = re.match(r"\x1b\[([0-9;:]*)([A-Za-z])", text[i:])
            if m:
                if m.group(2) == "m":
                    codes = [int(x) if x.isdigit() else 0 for x in re.split(r"[;:]", m.group(1) or "0")]
                    k = 0
                    while k < len(codes):
                        cd = codes[k]
                        if cd == 0:
                            st = {}
                        elif cd == 1:
                            st["b"] = True
                        elif cd == 2:
                            st["dim"] = True
                        elif cd == 3:
                            st["i"] = True
                        elif cd == 4:
                            st["u"] = True
                        elif cd == 7:
                            st["rev"] = True
                        elif cd == 22:
                            st.pop("b", None)
                            st.pop("dim", None)
                        elif cd == 23:
                            st.pop("i", None)
                        elif cd == 24:
                            st.pop("u", None)
                        elif cd == 27:
                            st.pop("rev", None)
                        elif 30 <= cd <= 37:
                            st["fg"] = xterm(cd - 30)
                        elif 90 <= cd <= 97:
                            st["fg"] = xterm(cd - 90 + 8)
                        elif 40 <= cd <= 47:
                            st["bg"] = xterm(cd - 40)
                        elif 100 <= cd <= 107:
                            st["bg"] = xterm(cd - 100 + 8)
                        elif cd == 39:
                            st.pop("fg", None)
                        elif cd == 49:
                            st.pop("bg", None)
                        elif cd in (38, 48) and k + 1 < len(codes):
                            key = "fg" if cd == 38 else "bg"
                            if codes[k + 1] == 5 and k + 2 < len(codes):
                                st[key] = xterm(codes[k + 2])
                                k += 2
                            elif codes[k + 1] == 2 and k + 4 < len(codes):
                                st[key] = "#%02x%02x%02x" % tuple(codes[k + 2:k + 5])
                                k += 4
                        k += 1
                i += len(m.group(0))
                continue
        if ch == "\n":
            lines.append(cur)
            cur = []
        else:
            cur.append((ch, dict(st)))
        i += 1
    if cur:
        lines.append(cur)
    while lines and not "".join(c for c, _ in lines[-1]).strip():
        lines.pop()
    return lines


def line_html(cells):
    out, run, run_st = [], "", None

    def flush():
        if not run:
            return
        s = run_st or {}
        fg, bg = s.get("fg", "#E6E3DA"), s.get("bg")
        if s.get("rev"):
            fg, bg = (bg or "#15181E"), fg
        css = [f"color:{fg}"]
        if bg:
            css.append(f"background:{bg}")
        if s.get("b"):
            css.append("font-weight:700")
        if s.get("dim"):
            css.append("opacity:.6")
        if s.get("i"):
            css.append("font-style:italic")
        if s.get("u"):
            css.append("text-decoration:underline")
        out.append(f'<span style="{";".join(css)}">{html.escape(run)}</span>')

    for ch, st in cells:
        if st != run_st:
            flush()
            run, run_st = "", st
        run += ch
    flush()
    return "".join(out) or " "


def locate(plain, start, end, after=0, cols=None):
    if cols:  # search only inside this column range (split panes)
        plain = [p[cols[0]:cols[1]] for p in plain]
    a = next((i for i in range(after, len(plain)) if start in plain[i]), None)
    if a is None:
        raise SystemExit(f"callout text not found: {start!r}")
    if end is None:
        return a, a
    hit = (lambda t: t.rstrip().endswith(end[:-1])) if end.endswith("$") else (lambda t: end in t)
    b = next((i for i in range(a, len(plain)) if hit(plain[i])), None)
    if b is None:
        raise SystemExit(f"callout end not found: {end!r}")
    return a, b


def render_one(name, meta, page):
    lines = parse((EV / "snaps" / f"{name}.ansi").read_text())
    plain = ["".join(c for c, _ in l) for l in lines]
    snap = next(s for s in meta["snaps"] if s["name"] == name)
    cols = max(meta["cols"], max((len(p) for p in plain), default=0))
    width = int(cols * CW) + 70
    boxes, legend = [], []
    for k, spec in enumerate(CALLOUTS[name]):
        start, end, tag, text = spec[:4]
        c0, c1 = spec[4] if len(spec) > 4 else (0, cols)
        a, b = locate(plain, start, end, cols=(c0, c1) if len(spec) > 4 else None)
        color = BOX[k % len(BOX)]
        left = 52 + c0 * CW - 5
        w = (c1 - c0) * CW + 10
        boxes.append(f'<div class="box" style="top:{a * LH + 14}px;left:{left:.0f}px;width:{w:.0f}px;height:{(b - a + 1) * LH + 4}px;border-color:{color}">'
                     f'<span class="tag" style="background:{color}">{html.escape(tag)}</span></div>'
                     + (f'<div class="dot" style="top:{a * LH + 14}px;background:{color}">{k + 1}</div>' if c0 == 0 else
                      f'<div class="dot" style="top:{a * LH + 3}px;left:{left + 8:.0f}px;background:{color}">{k + 1}</div>'))
        legend.append(f'<li><b style="background:{color}">{k + 1}</b>{html.escape(text)}</li>')
    body = "\n".join(f'<div class="ln">{line_html(l)}</div>' for l in lines)
    story = f" · story {snap['story']}" if snap.get("story") else ""
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;background:#0B0D10;font-family:Inter,'DejaVu Sans',sans-serif}}
.card{{width:{width}px;background:#15181E;border:1px solid #2A2F38;border-radius:12px;overflow:hidden}}
.bar{{display:flex;justify-content:space-between;gap:24px;align-items:center;padding:12px 18px;background:#1A1D24;border-bottom:1px solid #252A32}}
.claim{{color:#F4F2EC;font-size:16px;font-weight:600}}
.prov{{color:#8D94A1;font:12px {FONT};white-space:nowrap}}
.term{{position:relative;padding:14px 18px 18px 52px;font:{FS}px/{LH}px {FONT};color:#E6E3DA}}
.ln{{white-space:pre;height:{LH}px}}
.box{{position:absolute;border:2px solid;border-radius:6px;box-sizing:border-box}}
.tag{{position:absolute;top:-11px;right:10px;color:#111;font:700 11px/18px Inter,'DejaVu Sans',sans-serif;padding:0 8px;border-radius:9px}}
.dot{{position:absolute;left:14px;width:22px;height:22px;border-radius:50%;color:#111;font:700 12px/22px Inter,'DejaVu Sans',sans-serif;text-align:center}}
ol{{list-style:none;margin:0;padding:14px 18px 16px;border-top:1px solid #252A32;display:flex;flex-direction:column;gap:8px}}
li{{color:#C9CDD5;font-size:14px;line-height:1.45;display:flex;gap:10px}}
li b{{flex:none;width:20px;height:20px;border-radius:50%;color:#111;font-size:12px;line-height:20px;text-align:center}}
</style></head><body><div class="card" id="card">
<div class="bar"><span class="claim">{html.escape(snap['claim'])}</span><span class="prov">{html.escape(meta['host'])} · {snap['clock']}{html.escape(story)} · tmux demo</span></div>
<div class="term">{body}{''.join(boxes)}</div>
<ol>{''.join(legend)}</ol></div></body></html>"""
    page.set_content(doc)
    page.wait_for_timeout(150)
    OUT.mkdir(exist_ok=True)
    page.locator("#card").screenshot(path=str(OUT / f"{name}.png"))
    return {"name": name, "claim": snap["claim"], "legend": [c[3] for c in CALLOUTS[name]]}


def check(ev):
    """Print the first and last line each box covers, for a text check of every callout."""
    for name in ORDER:
        lines = parse((ev / "snaps" / f"{name}.ansi").read_text())
        plain = ["".join(ch for ch, _ in l) for l in lines]
        for spec in CALLOUTS[name]:
            cols = spec[4] if len(spec) > 4 else None
            a, b = locate(plain, spec[0], spec[1], cols=cols)
            v = [p[cols[0]:cols[1]] if cols else p for p in plain]
            print(f"{name:12} {spec[2]:22} L{a}-L{b}  {v[a].strip()[:44]!r} … {v[b].strip()[:44]!r}")


if __name__ == "__main__":
    if sys.argv[2:] == ["--check"]:
        check(EV)
        sys.exit(0)
    from playwright.sync_api import sync_playwright
    meta = json.loads((EV / "meta.json").read_text())
    done = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1300, "height": 900}, device_scale_factor=2)
        for name in ORDER:
            done.append(render_one(name, meta, page))
            print("rendered", name)
        b.close()
    (OUT / "index.json").write_text(json.dumps(done, indent=1, ensure_ascii=False))
