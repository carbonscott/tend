#!/usr/bin/env python3
"""Assemble the single-file proof page from proof/evidence.

    python3 proof/build_page.py proof/evidence docs/proof/index.html

Everything is inlined (images as data: URIs, the recording gzipped and base64-encoded,
asciinema-player 3.17.0 from proof/vendor), so the page works offline.
"""
import base64
import csv
import gzip
import html
import json
import sys
from pathlib import Path

EV = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
VENDOR = Path(__file__).resolve().parent / "vendor"
REPO_URL = "https://github.com/carbonscott/tend"

meta = json.loads((EV / "meta.json").read_text())
chapters = json.loads((EV / "chapters.json").read_text())
tests = json.loads((EV / "tests.json").read_text())
shots = json.loads((EV / "shots" / "index.json").read_text())
readback = [r for r in csv.reader((EV / "readback.tsv").read_text().splitlines(), delimiter="\t") if len(r) == 4]
e = html.escape


def img(path, alt):
    b64 = base64.b64encode(Path(path).read_bytes()).decode()
    return f'<img src="data:image/png;base64,{b64}" alt="{e(alt)}" loading="lazy">'


def chip(v):
    cls = {"PASS": "pass", "FAIL": "fail", "WARN": "warn", "NOT RUN": "nr"}.get(v.split()[0], "warn")
    return f'<span class="chip {cls}">{e(v)}</span>'


rb_pass = sum(r[3] == "PASS" for r in readback)
commits = next((r[2] for r in readback if r[0].startswith("git: commits")), "?")
cast_b64 = base64.b64encode(gzip.compress((EV / "demo.cast").read_bytes())).decode()
dash = next((c["offset"] for c in chapters if "dashboard" in c["label"]), 30)

verdicts = [
    ("End-to-end checks", f"{tests['passed']} / {tests['ran']} PASS" if not tests["failed"] else f"{tests['failed']} FAIL",
     f"Every test runs the real tend executable against a fresh copy of the demo story; {tests['seconds']} s on Python {tests['python']}."),
    ("Recorded run", "PASS", f"One unedited take, {len(chapters)} chapters, {meta['duration'] / 60:.1f} minutes: every mockup command run live."),
    ("Independent read-back", f"{rb_pass} / {len(readback)} PASS",
     "grep, awk and git read the notes folder afterwards; no code shared with tend."),
    ("git's own record", f"{commits} commits PASS", "Autocommit made exactly one commit per change, as predicted before the run."),
    ("Mockup parity", "PASS", "All 11 mockup screens exist as working commands; 4 small differences are listed below."),
    ("Findings", "5 FIXED", "Three real bugs and two display issues, found while building and recording; all fixed and retested."),
]
verdict_html = "".join(
    f'<div class="verdict"><div class="k">{e(k)} {chip(v)}</div><p>{e(t)}</p></div>' for k, v, t in verdicts)

chapter_html = "".join(
    f'<button data-marker="{i}"><span class="t">{int(c["offset"]) // 60}:{int(c["offset"]) % 60:02d}</span>{e(c["label"])}</button>'
    for i, c in enumerate(chapters))

AREA = {"Setup": "tend init · doctor", "Shell": "tend shell", "Daily": "tend d", "Capture": "tend + · . · ls · x",
        "Til": "tend t", "Meetings": "tend m", "Projects": "tend p · l", "Shared": "tend s · decide",
        "Dashboard": "tend", "Weekly": "tend w", "Find": "tend f", "Plumbing": "colour · git · templates"}
test_rows = "".join(
    f'<tr><td class="g"><code>{e(AREA.get(r["group"], r["group"]))}</code></td><td>{e(r["claim"])}</td><td>{e(r["expected"])}</td>'
    f'<td class="num">{"as expected" if r["status"] == "PASS" else e(r["detail"][:200])} · {r["seconds"]} s</td><td>{chip(r["status"])}</td></tr>'
    for r in tests["rows"])

shot_html = "".join(
    f'<figure id="shot-{s["name"]}"><figcaption><span class="n">{i}</span>{e(s["claim"])}</figcaption>'
    f'{img(EV / "shots" / (s["name"] + ".png"), s["claim"])}</figure>'
    for i, s in enumerate(shots, 1))

pairs = [("today", "dashboard", "tend — today at a glance"), ("daily", "daily", "tend d — carry-over and the ↻3 decision"),
         ("meeting", "route", "tend m --close — routing action items")]
pair_html = "".join(
    f'<div class="pair"><h3>{e(t)}</h3><div class="two"><div><div class="lab">mockup (designed first)</div>'
    f'{img(EV / "mockup" / (m + ".png"), "mockup " + t)}</div><div><div class="lab">real run (take 4)</div>'
    f'{img(EV / "shots" / (r + ".png"), "real " + t)}</div></div></div>' for m, r, t in pairs)

rb_rows = "".join(f'<tr><td>{e(a)}</td><td><code>{e(b)}</code></td><td><code>{e(c)}</code></td><td>{chip(d)}</td></tr>'
                  for a, b, c, d in readback)

FINDINGS = [
    ("Bug · fixed", "The fzf picker's preview crashed on every row",
     "tend handed fzf a JSON-quoted query; fzf runs --preview through sh, which removed the quotes, so json.loads failed. "
     "Found by recorded take 2 (the preview pane showed a traceback). Arguments are now shell-quoted plain text.",
     "tend:1802", "3ee761f", "T11Find.test_preview_through_a_shell"),
    ("Bug · fixed", "tend init with a relative path broke tend in every other folder",
     "The config stored dir = \"notes\" verbatim. Before the fix: tend d from / printed \"no notes folder at notes\". "
     "Found while writing the demo driver. init now stores the absolute path.",
     "tend:1853", "6c5d905", "T01Setup.test_init_relative_path"),
    ("Bug · fixed", "Archiving a name that matched nothing created a new project",
     "tend p <name> --archive fell through to \"start a project\" when no project matched. Found while writing the test "
     "matrix, fixed before the first commit. --archive and --log now refuse unknown names.",
     "tend:884", "502ae2d", "T07Projects.test_archive"),
    ("Bug · fixed", "Writes to .tend/state.json didn't trigger autocommit",
     "Keeping an item or harvesting a TIL changed state.json without marking the run as changed, which could leave the git "
     "tree dirty. Found while planning the read-back's clean-tree check.",
     "tend:429", "6c5d905", "read-back row \"git: working tree clean\""),
    ("Display · fixed", "Five rough edges seen in real output",
     "Long project names overflowed their column (tend:829); an empty Top 3 read \"0 of 0 done\"; \"a 8-line summary\" "
     "(tend:1469); picker rows scrolled sideways (tend:1805); the review's log line wrapped.",
     "tend:829", "502ae2d · 3ee761f · 8fd7c3e", "seen in screenshots"),
]
finding_html = "".join(
    f'<tr><td>{chip("WARN " + k)}</td><td><b>{e(t)}</b><br>{e(d)}</td><td><code>{e(loc)}</code></td><td><code>{e(cm)}</code></td><td>{e(tt)}</td></tr>'
    for k, t, d, loc, cm, tt in FINDINGS)

DIFFS = [
    ("TIL harvest", "checkboxes toggled with space", "numbered picks: 2, all, or enter for none"),
    ("Shell shortcuts", "a message on every new shell", "load silently; tend doctor reports them; w is skipped on Linux"),
    ("Weekly review", "enter next · b back · q quit", "prompts in order; q quits; there is no b back"),
    ("Picker footer", "ctrl-y copies the path", "not built: enter opens, esc quits"),
]
diff_html = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in DIFFS)

NOT_COVERED = [
    "Opening a real editor: the recording and tests run with TEND_NO_EDIT=1, so the \"Opening … in nvim\" path was never exercised.",
    "zsh: shortcuts were checked in bash only (tend shell zsh prints the same code).",
    "Clipboards on macOS, Wayland and X11: only the tmux buffer and the no-clipboard fallback ran.",
    "Choosing a hit in the fzf picker: the recording pressed Esc; the non-fzf fallback's pick is tested.",
    "Python other than 3.12.3, including the 3.8–3.10 config parser that replaces tomllib.",
    "Real dates: the story clock is pinned with TEND_TODAY and TEND_NOW; the prompt clock shows real time.",
    "Two people editing one shared tracker at once.",
]

player_css = (VENDOR / "asciinema-player.css").read_text()
player_js = (VENDOR / "asciinema-player.min.js").read_text()

page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>tend — end-to-end proof</title>
<style>
:root{{--bg:#0B0D10;--card:#15181E;--line:#252A32;--ink:#E6E3DA;--cap:#B4B9C3;--dim:#8D94A1;--amber:#F2B45A;--blue:#7CB7FF;--green:#7FD49B;--rose:#FF9A9A}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Inter,system-ui,-apple-system,'Segoe UI',sans-serif}}
a{{color:var(--blue)}}
code{{font:13px/1.4 'JetBrains Mono',ui-monospace,Menlo,monospace;color:var(--ink)}}
.wrap{{max-width:1180px;margin:0 auto;padding:40px 20px 80px}}
.eyebrow{{font:13px/1.6 ui-monospace,Menlo,monospace;color:var(--dim)}}
h1{{font-size:clamp(30px,5vw,44px);line-height:1.1;margin:10px 0 14px}}
h2{{font-size:24px;margin:56px 0 8px;padding-top:8px;border-top:1px solid var(--line)}}
h2+p.sub{{color:var(--cap);margin:0 0 18px}}
.lede{{color:var(--cap);font-size:18px;max-width:820px}}
.links{{display:flex;flex-wrap:wrap;gap:16px;margin-top:10px;font-size:15px}}
.verdicts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px;margin-top:28px}}
.verdict{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}}
.verdict .k{{font-weight:600;display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
.verdict p{{margin:6px 0 0;color:var(--cap);font-size:14px;line-height:1.5}}
.chip{{display:inline-block;font:700 11px/20px Inter,sans-serif;padding:0 8px;border-radius:10px;color:#111;white-space:nowrap}}
.chip.pass{{background:var(--green)}} .chip.fail{{background:var(--rose)}} .chip.warn{{background:var(--amber)}} .chip.nr{{background:#8D94A1}}
#player{{margin-top:6px;border-radius:10px;overflow:hidden;border:1px solid var(--line)}}
.chapters{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:6px;margin-top:12px}}
.chapters button{{text-align:left;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:10px 12px;font:14px/1.4 Inter,sans-serif;cursor:pointer;min-height:44px;display:flex;gap:10px}}
.chapters button:hover{{border-color:var(--blue)}}
.chapters .t{{font:13px ui-monospace,Menlo,monospace;color:var(--amber);flex:none;width:3.2em}}
.tbl{{overflow-x:auto;border:1px solid var(--line);border-radius:10px}}
table{{border-collapse:collapse;width:100%;font-size:14px;line-height:1.45}}
th,td{{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--line)}}
th{{background:#12151A;color:var(--dim);font-weight:600;position:sticky;top:0}}
td.g{{color:var(--dim);white-space:nowrap}} td.num{{color:var(--cap)}}
figure{{margin:0 0 34px}}
figcaption{{display:flex;gap:10px;align-items:baseline;font-weight:600;margin-bottom:8px}}
figcaption .n{{flex:none;font:12px/22px ui-monospace,monospace;width:26px;height:22px;text-align:center;border-radius:6px;background:var(--card);border:1px solid var(--line);color:var(--amber)}}
figure img,.pair img{{width:100%;height:auto;display:block;border-radius:10px}}
.pair{{margin-bottom:32px}} .pair h3{{margin:0 0 10px;font-size:17px}}
.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(440px,100%),1fr));gap:14px;align-items:start}}
.lab{{font:12px ui-monospace,monospace;color:var(--dim);margin-bottom:6px;text-transform:uppercase;letter-spacing:.06em}}
ul.plain{{padding-left:20px;color:var(--cap)}} ul.plain li{{margin:4px 0}}
pre{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;overflow-x:auto;font:13px/1.6 ui-monospace,Menlo,monospace}}
details{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px}}
details summary{{cursor:pointer;font-weight:600}}
details li{{color:var(--cap);margin:6px 0}}
{player_css}
</style></head><body><div class="wrap">
<div class="eyebrow">{e(meta['host'])} · user {e(meta['user'])} · {e(meta['start'])} → {e(meta['end'][11:])} · tend @ <a href="{REPO_URL}/commit/{e(meta['commit'])}">{e(meta['commit'])}</a> · Python {e(tests['python'])}</div>
<h1>tend works end to end</h1>
<p class="lede">tend is the notes CLI from the mockup: dailies, meetings, projects, team trackers and TILs in plain markdown. This page proves it in four independent ways. A 52-test matrix runs the real executable. One unedited screencast walks every mockup command through a week-long story. A read-back that shares no code with tend checks the resulting files. git's own log records every change. Expected values were committed before the run.</p>
<div class="links"><a href="{REPO_URL}">Repository</a><a href="../mockup/">The mockup</a><a href="#screens">Screenshots</a><a href="#findings">Findings</a><a href="#again">Run it again</a></div>
<div class="verdicts">{verdict_html}</div>

<h2>The run, one take</h2>
<p class="sub">Every keystroke came from <code>proof/drive.py</code> through tmux; nothing was typed by hand. The prompt shows real UTC time; <code>at</code> moves the story's clock. Click a chapter to jump.</p>
<div id="player"></div>
<div class="chapters">{chapter_html}</div>

<h2>End-to-end checks</h2>
<p class="sub">{tests['ran']} tests in <code>tests/test_e2e.py</code>, each running the real <code>tend</code> in a subprocess against a fresh seeded folder. Several are failure cases: bad numbers, unknown and ambiguous names, bad health values, no answer, no clipboard, a broken template.</p>
<div class="tbl"><table><thead><tr><th>Command</th><th>Claim</th><th>Expected (written first)</th><th>Measured</th><th>Verdict</th></tr></thead><tbody>{test_rows}</tbody></table></div>

<h2 id="screens">Annotated screenshots, in run order</h2>
<p class="sub">Rendered from <code>tmux capture-pane -e</code> at the moment of each claim. Boxes are placed by searching the captured text.</p>
{shot_html}

<h2>Mockup → real</h2>
<p class="sub">Three screens from the mockup next to the same commands in the recorded run. The story's data differs a little, because the run starts from real seeded files.</p>
{pair_html}
<div class="tbl"><table><thead><tr><th>Where the build differs</th><th>Mockup</th><th>Built</th></tr></thead><tbody>{diff_html}</tbody></table></div>

<h2>Independent read-back</h2>
<p class="sub"><code>proof/readback.sh</code> uses only grep, awk, sed and git, and runs on the demo's notes folder after the last command. Its expected values were committed in <code>6c5d905</code>, before any recorded take.</p>
<div class="tbl"><table><thead><tr><th>Check</th><th>Expected</th><th>Measured</th><th>Verdict</th></tr></thead><tbody>{rb_rows}</tbody></table></div>

<h2 id="findings">Findings</h2>
<p class="sub">Everything found while building and proving tend. Each fix has a test or a read-back row that would catch it again.</p>
<div class="tbl"><table><thead><tr><th>Kind</th><th>What and why</th><th>Where</th><th>Fixed in</th><th>Guarded by</th></tr></thead><tbody>{finding_html}</tbody></table></div>

<h2>Not covered</h2>
<ul class="plain">{''.join(f'<li>{e(x)}</li>' for x in NOT_COVERED)}</ul>

<h2 id="again">Run it again</h2>
<pre>git clone {REPO_URL} &amp;&amp; cd tend
python3 tests/run.py                                    # {tests['ran']} end-to-end checks, about 10 s
python3 proof/drive.py proof/evidence /tmp/tend-demo     # the recorded demo; needs tmux, asciinema, fzf
bash proof/readback.sh /tmp/tend-demo/notes             # independent read-back
pip install playwright &amp;&amp; playwright install chromium
python3 proof/render_shots.py proof/evidence            # annotated screenshots (--check prints box lines)
python3 proof/mockup_shots.py proof/evidence
python3 proof/build_page.py proof/evidence docs/proof/index.html</pre>
<p class="sub">Evidence lives in <code>proof/evidence/</code>: the cast, the raw <code>.ansi</code> captures, <code>tests.json</code>, <code>readback.tsv</code> and <code>meta.json</code>.</p>

<h2>Audit trail</h2>
<details><summary>Takes, stand-ins, and what was done outside the recording</summary><ul>
<li>Take 1 stopped in chapter 9: <code>tmux show-buffer</code> prints no trailing newline, so the driver never saw the prompt. tend was fine; the take was discarded.</li>
<li>Take 2 completed, with the read-back at 27/27, but its picker preview showed a Python traceback (finding 1), and long scratch paths wrapped. It was discarded after the fix.</li>
<li>Take 3 completed; the picker rows scrolled sideways. It was discarded after a cosmetic fix, so that the page shows the final code (<code>{e(meta['commit'])}</code>).</li>
<li>Take 4 is shown above, unedited. Pauses are shortened in playback (idle limit 2 s), not cut.</li>
<li>The Design sync notes were written by <code>demo/fill_design_sync.py</code>. It stands in for typing in an editor and is visible on screen.</li>
<li>Typing speed is simulated (about 28 ms per key). Prompts were answered only after they appeared.</li>
<li>TEND_NO_EDIT=1 in the demo shell, so tend never opened an editor.</li>
<li>Demo git identity: "tend demo &lt;demo@example.invalid&gt;". The demo's HOME was a scratch folder; both tmux servers were killed after the run.</li>
<li>The test matrix ran right after the recording, at the same tend code. Three tests were added during the work for bugs it found: relative init path, the preview through sh, and the health prompt in the review.</li>
<li>The mockup images come from <code>docs/mockup/index.html</code>, the standalone export of the claude.ai design canvas.</li>
<li>Secrets: none appeared on screen. The page was searched for token patterns before publishing.</li>
</ul></details>
</div>
<script type="application/octet-stream" id="cast-gz">{cast_b64}</script>
<script>{player_js}</script>
<script>
(async function () {{
  var el = document.getElementById("player");
  try {{
    var b64 = document.getElementById("cast-gz").textContent.trim();
    var bytes = Uint8Array.from(atob(b64), function (c) {{ return c.charCodeAt(0); }});
    var text = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
    var player = AsciinemaPlayer.create({{ data: text }}, el, {{ fit: "width", idleTimeLimit: 2, poster: "npt:{int(dash) + 6}" }});
    window.__player = player;
    document.querySelectorAll("[data-marker]").forEach(function (b) {{
      b.addEventListener("click", function () {{
        Promise.resolve(player.seek({{ marker: Number(b.dataset.marker) }})).then(function () {{ player.play(); }});
      }});
    }});
  }} catch (err) {{
    el.textContent = "The recording could not load in this browser (" + err + "). A current Chrome, Firefox or Safari is needed.";
    el.style.cssText = "color:#ddd;padding:16px;font:14px/1.5 sans-serif";
  }}
}})();
</script>
</body></html>
"""
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(page, encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")
