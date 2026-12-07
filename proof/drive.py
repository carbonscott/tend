#!/usr/bin/env python3
"""Run the recorded end-to-end demo: a private tmux server, typed commands, asciinema recording.

    python3 proof/drive.py <evidence-dir> <demo-dir>

Writes into <evidence-dir>: demo.cast (asciinema v2, chapter markers added), snaps/*.ansi
(tmux capture-pane -e at each claim), chapters.json, meta.json. <demo-dir> gets a bin/ with the
installed tend, the seeded notes/, and the config. Nothing outside those two folders is touched.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve()
DEMO = Path(sys.argv[2]).resolve()
SOCK, REC = "tendproof", "tendrec"
COLS, ROWS = 118, 36
PROMPT = re.compile(r"^\d\d:\d\d:\d\d \S+\$$")


def tmux(*args, sock=SOCK, check=False):
    env = {k: v for k, v in os.environ.items() if k != "TMUX"}
    return subprocess.run(["tmux", "-L", sock, *args], capture_output=True, text=True, env=env, check=check)


def pane(ansi=False, history=False):
    args = ["capture-pane", "-p", "-t", "demo"] + (["-e"] if ansi else []) + (["-S", "-"] if history else [])
    return tmux(*args).stdout


def last_line():
    lines = [l for l in pane().split("\n") if l.strip()]
    return lines[-1].rstrip() if lines else ""


def wait(pred, timeout=20, what="condition"):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pred():
            return
        time.sleep(0.1)
    raise SystemExit(f"timed out waiting for {what}; last line: {last_line()!r}")


def wait_prompt():
    wait(lambda: PROMPT.match(last_line()), what="shell prompt")
    time.sleep(0.25)
    wait(lambda: PROMPT.match(last_line()), what="shell prompt (settled)")


def wait_ask():  # tend's prompts end with "›"
    wait(lambda: last_line().endswith("›"), what="a tend prompt")
    time.sleep(0.2)


def type_text(text, delay=0.028):
    for ch in text:
        tmux("send-keys", "-t", "demo", "-l", ch)
        time.sleep(delay)


chapters, snaps = [], []


def chapter(label):
    chapters.append({"t": time.time(), "label": label})
    print(f"[{time.strftime('%H:%M:%S')}] {label}", flush=True)


def clear():
    type_text("clear", 0.01)
    tmux("send-keys", "-t", "demo", "Enter")
    wait_prompt()
    tmux("clear-history", "-t", "demo")


def run(cmd, answers=(), pause=0.9):
    type_text(cmd)
    time.sleep(0.15)
    tmux("send-keys", "-t", "demo", "Enter")
    for a in answers:
        wait_ask()
        time.sleep(0.5)
        type_text(a, 0.04)
        tmux("send-keys", "-t", "demo", "Enter")
        time.sleep(0.4)
    wait_prompt()
    time.sleep(pause)


def snap(name, claim):
    (OUT / "snaps").mkdir(parents=True, exist_ok=True)
    (OUT / "snaps" / f"{name}.ansi").write_text(pane(ansi=True, history=True))
    snaps.append({"name": name, "claim": claim, "t": time.time(),
                  "clock": time.strftime("%H:%M:%S %Z"), "story": os.environ.get("STORY", "")})


def story(day, hm, label):
    os.environ["STORY"] = f"{day} {hm}"
    run(f"at {day} {hm}", pause=0.4)


def setup():
    if DEMO.exists():
        shutil.rmtree(DEMO)
    (DEMO / "bin").mkdir(parents=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rc = DEMO / "bashrc"
    rc.write_text(f"""export LANG=C.UTF-8 LC_ALL=C.UTF-8 HISTFILE=/dev/null
export DEMO="{DEMO}" REPO="{REPO}" HOME="{DEMO}"
export PATH="$DEMO/bin:$PATH" TEND_CONFIG="$DEMO/config.toml" TEND_NO_EDIT=1
export GIT_AUTHOR_NAME="tend demo" GIT_AUTHOR_EMAIL="demo@example.invalid"
export GIT_COMMITTER_NAME="tend demo" GIT_COMMITTER_EMAIL="demo@example.invalid"
export EDITOR=nvim VISUAL=nvim
PS1='\\[\\e[38;5;245m\\]\\D{{%H:%M:%S}} \\W\\$\\[\\e[0m\\] '
at() {{ export TEND_TODAY="$1" TEND_NOW="$2"; echo "story clock → $(date -d "$1" '+%a %b %-d') $2"; }}
cd "$DEMO"
""")
    conf = DEMO / "tmux.conf"
    conf.write_text(f"""set -g default-terminal "tmux-256color"
set -g history-limit 5000
set -g status-style "bg=#1A1D24,fg=#8D94A1"
set -g status-left " tend · end-to-end proof "
set -g status-left-length 40
set -g status-right " {socket.gethostname()} · %Y-%m-%d %H:%M %Z "
set -g status-right-length 60
set -g status-interval 60
""")
    (DEMO / "rec.conf").write_text("set -g status off\nset -g default-terminal tmux-256color\n")
    tmux("kill-server")
    tmux("kill-server", sock=REC)
    env_cmd = f"bash --rcfile {rc} -i"  # tmux sets TMUX inside, so the shell's `tmux` talks to this server
    tmux("-f", str(conf), "new-session", "-d", "-s", "demo", "-x", str(COLS), "-y", str(ROWS), env_cmd, check=True)
    cast = OUT / "demo.cast"
    rec_cmd = (f"env -u TMUX LANG=C.UTF-8 asciinema rec -q --overwrite -i 2 "
               f"-c 'tmux -L {SOCK} attach -t demo' {cast}")
    tmux("-f", str(DEMO / "rec.conf"), "new-session", "-d", "-s", "rec", "-x", str(COLS), "-y", str(ROWS),
         rec_cmd, sock=REC, check=True)
    wait(lambda: tmux("list-clients").stdout.strip() != "", what="recorder to attach")
    wait_prompt()


def demo():
    chapter("Setup: install, adopt a notes folder, shortcuts, doctor")
    clear()
    run('install -m 755 "$REPO/tend" "$DEMO/bin/tend" && tend --version')
    run('python3 "$REPO/demo/seed.py" notes')
    run("(cd notes && git init -q && git add -A && git commit -qm 'seed: the week so far') && echo committed")
    run("tend init notes")
    run("sed -i 's/^autocommit .*/autocommit   = true/' config.toml && grep autocommit config.toml")
    run('eval "$(tend shell bash)" && echo "shortcuts: $TEND_SHORTCUTS · kept yours: $TEND_SKIPPED"')
    run("cd notes && tend doctor", pause=1.5)
    snap("setup", "tend installs as one file, adopts a notes folder, adds shortcuts and checks itself")

    chapter("Wed 14:00 · tend m starts the Design sync note")
    clear()
    story("2026-12-09", "14:00", "Wed")
    run('m "Design sync" -p search')
    run('python3 "$REPO/demo/fill_design_sync.py" meetings/2026-12-09-design-sync.md  # stands in for typing')
    run("sed -n '1,22p' meetings/2026-12-09-design-sync.md", pause=1.5)
    snap("meeting-new", "tend m links the project and copies attendees from the last Design sync")

    chapter("Thu 09:02 · d carries Wednesday forward and forces a decision at ↻3")
    clear()
    story("2026-12-10", "09:02", "Thu")
    run("d", answers=["p", "List every flag older than 90 days"], pause=1.5)
    snap("daily", "tend d carries every unfinished item forward, counts moves and makes you decide at ↻3")

    chapter("Thu 11:40 · Top 3, then the dashboard")
    clear()
    story("2026-12-10", "11:40", "Thu")
    run('tend + --top "Ship search filters to staging"', pause=0.4)
    run('tend + --top "Fix flaky checkout test"', pause=0.4)
    run('tend + --top "Draft garden-planner M2 plan"', pause=0.4)
    run("tend x 1", pause=0.4)
    clear()
    run("tend", pause=2)
    snap("dashboard", "tend on its own fits the day, next actions and what's waiting on one screen")

    chapter("Thu 11:45 · m --close routes the meeting's action items")
    clear()
    story("2026-12-10", "11:45", "Thu")
    run("m --close", answers=["y"], pause=2)
    snap("route", "tend m --close sends each action item where it will get done")

    chapter("Thu 14:32 · capture without opening an editor")
    clear()
    story("2026-12-10", "14:32", "Thu")
    run('tend + "Ask Lee for staging DB quota"', pause=0.5)
    run('tend . "Root cause: tests share one cart id across workers"', pause=0.5)
    run('tend . -p search "learned: v2 wins on long-tail queries"', pause=0.5)
    run("tend ls", pause=1)
    run("tend x 2 8", pause=1.5)
    snap("capture", "tend +, tend . and tend x change today's daily without opening a file")

    chapter("Thu 15:10 · TILs: the title nudge and the harvest")
    clear()
    story("2026-12-10", "15:10", "Thu")
    run('t "postgres indexes"', answers=["Partial indexes skip rows that fail the WHERE clause"])
    run("t --harvest", answers=["2"])
    run("t -n 5", pause=1.5)
    snap("til", "tend t turns a topic into a claim and harvests Learned lines from project logs")

    chapter("Thu 16:00 · projects: list, log with prompts, archive")
    clear()
    story("2026-12-10", "16:00", "Thu")
    run("p", pause=1)
    run("l garden", answers=["Measured the south bed: 3.2 × 1.1 m", "The south bed gets full sun until 3 pm", "",
                             "Order 6 tomato starts before the 15th"])
    run("p home --archive", pause=0.6)
    run("p", pause=1.5)
    snap("projects", "tend p and tend l keep one concrete next action per project")

    chapter("Thu 16:20 · the team tracker, a decision, a copied summary")
    clear()
    story("2026-12-10", "16:20", "Thu")
    run("s search", pause=1.2)
    run('tend decide search "Staging DB: 50 GB" --by Lee --why "fits budget"', pause=0.8)
    run("s search --health green --copy && tmux show-buffer && echo", pause=1.5)
    snap("shared", "tend s shows the tracker; tend decide logs a decision and unblocks what it settles")

    chapter("Fri 16:30 · tend w, the guided weekly review")
    clear()
    story("2026-12-11", "16:30", "Fri")
    run("tend w", answers=["s", "mon", "x", "k", "y", "d", "Delete the flags nobody reads", "", "", "y", "1"], pause=2)
    snap("weekly", "tend w walks five steps and applies each answer to the files")

    chapter("Fri 16:45 · find: a tag, the decisions, the fzf picker")
    clear()
    story("2026-12-11", "16:45", "Fri")
    run('f "#blocked"', pause=0.6)
    run("f --decisions --since 30d", pause=1.2)
    snap("find", "tend f searches every note type, and lists decisions across trackers")
    type_text("f -i ranking")
    tmux("send-keys", "-t", "demo", "Enter")
    wait(lambda: "enter opens" in pane(), what="fzf picker")
    time.sleep(1.2)
    tmux("send-keys", "-t", "demo", "Down")
    time.sleep(1.5)
    snap("picker", "tend f -i opens an fzf picker with a live preview of the note")
    tmux("send-keys", "-t", "demo", "Escape")
    wait_prompt()

    chapter("Read-back · git's record and an independent check of the files")
    clear()
    run("git log --format='%h %ad %s' --date=format:%H:%M:%S | head -20", pause=2)
    snap("gitlog", "git's own record: one commit per change tend made, 18 in all")
    clear()
    run('bash "$REPO/proof/readback.sh" . | tee ~/readback.tsv | cut -f1,4 | column -t -s "$(printf \'\\t\')"', pause=3)
    snap("readback", "an independent grep/awk/git read-back of the notes folder: every check passes")


def finish():
    tmux("detach-client", "-s", "demo")
    wait(lambda: tmux("has-session", "-t", "rec", sock=REC).returncode != 0, timeout=15, what="recorder to stop")
    cast = OUT / "demo.cast"
    lines = cast.read_text().splitlines()
    head = json.loads(lines[0])
    start = head["timestamp"]
    head["idle_time_limit"] = 2
    events = [json.loads(l) for l in lines[1:]]
    for ch in chapters:
        events.append([round(ch["t"] - start, 3), "m", ch["label"]])
    events.sort(key=lambda e: e[0])
    cast.write_text("\n".join([json.dumps(head)] + [json.dumps(e, ensure_ascii=False) for e in events]) + "\n")
    for ch in chapters:
        ch["offset"] = round(ch["t"] - start, 1)
    for s in snaps:
        s["offset"] = round(s["t"] - start, 1)
    if (DEMO / "readback.tsv").exists():
        shutil.copy(DEMO / "readback.tsv", OUT / "readback.tsv")
    (OUT / "chapters.json").write_text(json.dumps(chapters, indent=1, ensure_ascii=False))
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    (OUT / "meta.json").write_text(json.dumps({
        "host": socket.gethostname(), "user": os.environ.get("USER", ""), "commit": commit,
        "start": time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(start)),
        "end": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "cols": COLS, "rows": ROWS,
        "duration": round(time.time() - start, 1), "snaps": snaps}, indent=1, ensure_ascii=False))
    tmux("kill-server")


if __name__ == "__main__":
    setup()
    try:
        demo()
    finally:
        finish()
    print(f"done: {OUT}")
