#!/usr/bin/env python3
"""Generate one tend-mockup artboard per call: python3 build.py <Name>.

Terminal lines use a tiny markup: {a:text} amber, {b:} blue, {g:} green,
{v:} violet, {r:} rose, {d:} dim, {B:} bold; codes combine ({aB:...}).
pad() and rj() align columns by visible width, ignoring the markup.
"""
import html, json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent / "project"
MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace"
SANS = "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
HEAD = "'Space Grotesk', Inter, system-ui, sans-serif"
INK, DIM, CAP, BG, TERM = "#E6E3DA", "#8D94A1", "#B4B9C3", "#0E1014", "#15181E"
COL = {"a": "#F2B45A", "b": "#7CB7FF", "g": "#7FD49B", "v": "#C3A6FF", "r": "#FF9A9A", "d": DIM}
TOKEN = re.compile(r"\{([abgvrdB]+):([^{}]*)\}")
CUR = "⟦cur⟧"
FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600'
         '&amp;family=JetBrains+Mono:wght@400;500;700&amp;family=Space+Grotesk:wght@500;700&amp;display=swap">')


def vis(s):
    return len(TOKEN.sub(lambda m: m.group(2), s.replace(CUR, " ")))


def pad(s, w):
    return s + " " * max(1, w - vis(s))


def rj(left, right, width=78):
    return left + " " * max(1, width - vis(left) - vis(right)) + right


def cmd(c, cwd="~/notes"):
    return "{d:" + cwd + " $} " + ("{B:" + c + "}" if c else "")


def segments(s):
    out, i = [], 0
    for m in TOKEN.finditer(s):
        if m.start() > i:
            out.append(("", s[i:m.start()]))
        out.append((m.group(1), m.group(2)))
        i = m.end()
    if i < len(s):
        out.append(("", s[i:]))
    # Never leave a whitespace-only text run on its own: fold it into a neighbour.
    merged = []
    for codes, text in out:
        if not text.strip() and codes == "" and merged:
            merged[-1] = (merged[-1][0], merged[-1][1] + text)
        else:
            merged.append((codes, text))
    if len(merged) > 1 and not merged[0][1].strip() and merged[0][0] == "":
        lead = merged.pop(0)[1]
        merged[0] = (merged[0][0], lead + merged[0][1])
    return merged


def span(codes, text):
    st = [f"color: {COL[c]}" for c in codes if c in COL]
    if "B" in codes:
        st.append("font-weight: 700")
    body = html.escape(text, quote=False).replace(CUR, '<span class="cur" aria-hidden="true"></span>')
    return f'<span style="{"; ".join(st)}">{body}</span>' if st else f"<span>{body}</span>"


def line(s, extra=""):
    if not s.strip():
        return '<div style="height: 1.65em"></div>'
    inner = "".join(span(c, t) for c, t in segments(s))
    return f'<div style="white-space: pre; min-height: 1.65em{extra}">{inner}</div>'


def lines(ls):
    return "\n".join(line(s) for s in ls)


def chip(text):
    return (f'<code style="font-family: {MONO}; font-size: 14px; padding: 5px 10px; border: 1px solid #2E343E; '
            f'border-radius: 6px; background: #161A20; color: {INK}; white-space: nowrap">{html.escape(text)}</code>')


def caption(kicker, color, title, body, usage, bullets):
    rows = []
    for full, short in usage:
        parts = [chip(full)]
        if short:
            parts.append(f'<span style="font-size: 13px; color: {DIM}">short</span>{chip(short)}')
        rows.append('<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px">' + "".join(parts) + "</div>")
    items = "\n".join(
        f'<li style="display: flex; gap: 10px"><span aria-hidden="true" style="font-family: {MONO}; color: {color}">›</span>'
        f"<span>{b}</span></li>" for b in bullets)
    return f'''<div style="width: 340px; flex-shrink: 0; display: flex; flex-direction: column; gap: 22px">
<p style="margin: 0; font-family: {MONO}; font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; color: {color}">{kicker}</p>
<h1 style="margin: 0; font-family: {HEAD}; font-size: 34px; line-height: 1.1; font-weight: 700; color: #F4F2EC; text-wrap: balance">{title}</h1>
<p style="margin: 0; font-size: 16px; line-height: 1.6; color: {CAP}; text-wrap: pretty">{body}</p>
<div style="display: flex; flex-direction: column; gap: 10px">{"".join(rows)}</div>
<ul style="margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 12px; font-size: 15px; line-height: 1.5; color: #C9CDD5">
{items}
</ul>
<a href="Main.dc.html" style="margin-top: auto; font-family: {MONO}; font-size: 14px; text-decoration: none">← all screens</a>
</div>'''


def terminal(body, title="~/notes — zsh"):
    dot = '<span aria-hidden="true" style="width: 12px; height: 12px; border-radius: 50%; background: #3A404A"></span>'
    return f'''<div style="flex: 1; min-width: 0; display: flex; flex-direction: column; background: {TERM}; border: 1px solid #2A2F38; border-radius: 14px; box-shadow: 0 32px 80px rgba(0,0,0,0.55); overflow: hidden">
<div style="height: 40px; flex-shrink: 0; display: flex; align-items: center; gap: 8px; padding: 0 16px; background: #1A1D24; border-bottom: 1px solid #252A32">{dot}{dot}{dot}<span style="flex: 1; text-align: center; margin-right: 52px; font-family: {MONO}; font-size: 12px; color: {DIM}">{title}</span></div>
<div style="flex: 1; min-height: 0; padding: 20px 24px; display: flex; flex-direction: column; font-family: {MONO}; font-size: 14px; line-height: 1.65; color: {INK}; overflow: hidden">
{body}
</div>
</div>'''


def page(title, inner, w=1280, h=880, script=None, root_style=None):
    script = script or "class Component extends DCLogic {\nrenderVals() {\nreturn {};\n}\n}"
    props = json.dumps({"$preview": {"width": w, "height": h}})
    rs = root_style or (f"width: {w}px; height: {h}px; box-sizing: border-box; padding: 56px; display: flex; gap: 48px; "
                        f"background-color: {BG}; background-image: radial-gradient(rgba(255,255,255,0.05) 1px, transparent 1px); "
                        f"background-size: 22px 22px; font-family: {SANS}; color: {INK}")
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{FONTS}
<style>
body{{margin:0;background:{BG}}}
a{{color:#7CB7FF}}a:hover{{color:#B3D4FF}}
.cur{{display:inline-block;width:0.6em;height:1.15em;background:{INK};vertical-align:-0.2em;animation:tend-blink 1.1s steps(1) infinite}}
@keyframes tend-blink{{50%{{opacity:0}}}}
</style>
</helmet>
<div style="{rs}">
{inner}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{props}'>
{script}
</script>
</body>
</html>
'''


def feature(title, cap, body, h=880, script=None, term_title="~/notes — zsh"):
    return page(title, cap + "\n" + terminal(body, term_title), h=h, script=script)


# ---------------------------------------------------------------- screens

def Main():
    W, H = 1200, 1130
    types = [  # key, name, lifespan, bar %, colour
        ("d", "daily", "days", 10, COL["a"]),
        ("m", "meeting", "weeks", 27, COL["b"]),
        ("p", "project", "months", 52, COL["g"]),
        ("s", "shared", "the project's life", 76, COL["r"]),
        ("t", "til", "forever", 100, COL["v"]),
    ]
    bars = []
    for k, name, life, pct, c in types:
        fill = (f"background: linear-gradient(90deg, {c} 70%, rgba(195,166,255,0))" if pct == 100 else f"background: {c}")
        bars.append(f'''<div style="display: grid; grid-template-columns: 32px 76px minmax(0, 1fr); align-items: center; gap: 12px; min-height: 44px">
<span style="width: 32px; height: 32px; display: flex; align-items: center; justify-content: center; border-radius: 7px; border: 1px solid {c}; font-family: {MONO}; font-weight: 700; font-size: 15px; color: {c}">{k}</span>
<span style="font-family: {MONO}; font-size: 15px; color: {INK}">{name}</span>
<div style="display: flex; flex-direction: column; gap: 6px"><div style="height: 8px; width: {pct}%; border-radius: 4px; {fill}"></div><span style="font-size: 13px; color: {DIM}">lives for {life}</span></div>
</div>''')
    screens = [
        ("tend", "Today at a glance", "Today"),
        ("tend d", "Today's daily, with yesterday carried in", "Daily"),
        ('tend + · tend .', "Capture a task or a log line from anywhere", "Capture"),
        ('tend t "…"', "A TIL, with its title checked as a claim", "Til"),
        ('tend m "…"', "Meeting notes that route their action items", "Meeting"),
        ("tend p · tend l", "Projects, next actions and logs", "Projects"),
        ("tend s", "The team tracker, in your terminal", "Shared"),
        ("tend w", "The Friday review, one step at a time", "Weekly"),
        ("tend f", "Search every note by words, type or tag", "Find"),
        ("tend init", "Install, config and one-letter shortcuts", "Setup"),
    ]
    rows = "\n".join(
        f'<a href="{f}.dc.html" style="display: grid; grid-template-columns: 170px minmax(0, 1fr) 20px; align-items: center; gap: 16px; min-height: 46px; border-bottom: 1px solid #23272F; text-decoration: none">'
        f'<span style="font-family: {MONO}; font-size: 15px; font-weight: 700; color: {INK}">{html.escape(c)}</span>'
        f'<span style="font-size: 15px; color: {CAP}">{d}</span><span aria-hidden="true" style="font-family: {MONO}; color: {COL["a"]}">→</span></a>'
        for c, d, f in screens)
    inner = f'''<div style="display: flex; justify-content: space-between; align-items: flex-end; gap: 48px">
<div style="display: flex; flex-direction: column; gap: 16px; max-width: 680px">
<p style="margin: 0; font-family: {MONO}; font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; color: {COL["a"]}">A notes CLI · plain markdown</p>
<h1 style="margin: 0; font-family: {MONO}; font-size: 84px; line-height: 1; font-weight: 700; letter-spacing: -0.03em; color: #F4F2EC"><span style="color: {COL["a"]}">›</span> tend<span class="cur" aria-hidden="true"></span></h1>
<p style="margin: 0; font-family: {HEAD}; font-size: 32px; line-height: 1.2; font-weight: 500; color: #F4F2EC">Notes that sort themselves by how long they live.</p>
<p style="margin: 0; font-size: 17px; line-height: 1.6; color: {CAP}; text-wrap: pretty">One command for your daily list, meetings, projects, team status and the things you learn. Every note is a markdown file in a folder you own.</p>
</div>
<div style="width: 320px; flex-shrink: 0; display: flex; flex-direction: column; gap: 12px; padding: 22px; border: 1px solid #2A2F38; border-radius: 12px; background: {TERM}">
<p style="margin: 0; font-size: 14px; color: {CAP}">Every command has a one-letter form. Turn on shell shortcuts and drop the <code style="font-family: {MONO}; color: {INK}">tend</code> too:</p>
<code style="font-family: {MONO}; font-size: 13px; color: {COL["b"]}">eval "$(tend shell zsh)"</code>
<div style="display: flex; flex-wrap: wrap; gap: 8px">{chip("d")}{chip('t "…"')}{chip('m "…"')}{chip("w")}{chip("f")}</div>
</div>
</div>
<div style="display: grid; grid-template-columns: 430px minmax(0, 1fr); gap: 64px">
<div style="display: flex; flex-direction: column; gap: 14px">
<h2 style="margin: 0 0 4px; font-family: {MONO}; font-size: 13px; font-weight: 500; letter-spacing: 0.08em; text-transform: uppercase; color: {DIM}">Five note types, five lifespans</h2>
{"".join(bars)}
<p style="margin: 10px 0 0; font-size: 15px; line-height: 1.6; color: {CAP}; text-wrap: pretty">Short-lived notes feed long-lived ones. Action items flow into dailies, dailies grow into projects, and surprises become TILs.</p>
</div>
<div style="display: flex; flex-direction: column">
<h2 style="margin: 0 0 8px; font-family: {MONO}; font-size: 13px; font-weight: 500; letter-spacing: 0.08em; text-transform: uppercase; color: {DIM}">Every screen in this mockup</h2>
{rows}
</div>
</div>'''
    rs = (f"width: {W}px; height: {H}px; box-sizing: border-box; padding: 64px; display: flex; flex-direction: column; gap: 44px; "
          f"background-color: {BG}; background-image: radial-gradient(rgba(255,255,255,0.05) 1px, transparent 1px); "
          f"background-size: 22px 22px; font-family: {SANS}; color: {INK}")
    return page("tend — overview", inner, w=W, h=H, root_style=rs)


def Setup():
    cap = caption(
        "setup · about a minute", INK, "One file to install, plain folders to keep",
        "tend is a single script. Point it at a folder and it creates the five note folders and their templates, or adopts the ones you already have.",
        [("tend init ~/notes", None), ("tend doctor", None)],
        ["Shortcuts are opt-in, and tend skips any name your shell already uses.",
         "Templates are plain markdown in templates/. Change one and every new note follows it.",
         "Turn on autocommit and git keeps the history of every note."])
    P = lambda c: cmd(c, "~")
    cfg = lambda k, v, c="": pad(k, 13) + "{d:=} " + (pad("{a:" + v + "}", 11) + "{d:# " + c + "}" if c else "{a:" + v + "}")
    body = lines([
        P("install -m 755 tend ~/.local/bin/"),
        P("tend init ~/notes"),
        "  {d:found ~/notes:} daily/ til/ meetings/ projects/ shared/ templates/",
        "  {g:✓} kept your 6 templates    {g:✓} wrote {b:~/.config/tend/config.toml}",
        "",
        P("echo 'eval \"$(tend shell zsh)\"' >> ~/.zshrc && exec zsh"),
        "  {d:shortcuts on:}  {aB:d} daily    {aB:t} til      {aB:m} meeting   {aB:p} project",
        "                 {aB:s} shared   {aB:w} review   {aB:f} find",
        "  {a:!} {aB:l} is already an alias (ls -CF). Kept yours, and {B:tend l} still works.",
        "",
        P("cat ~/.config/tend/config.toml"),
        cfg("dir", '"~/notes"'),
        cfg("editor", '"nvim"'),
        cfg("review_day", '"friday"'),
        cfg("carry_limit", "3", "↻ count that forces a decision"),
        cfg("stale_after", '"21d"', "no log entry this long = stale"),
        cfg("autocommit", "true", "git commit after every change"),
        "",
        P("tend doctor"),
        "  {g:✓} git repo   {g:✓} fzf found   {g:✓} templates valid   {g:✓} shortcuts loaded",
        P("") + CUR,
    ])
    return feature("tend init — setup and shortcuts", cap, body, term_title="~ — zsh")


def Today():
    cap = caption(
        "tend · no arguments", COL["a"], "Your whole plate on one screen",
        "Run tend on its own. It reads today's daily, every project's next action and anything waiting on you, and fits it all in one screen.",
        [("tend", None)],
        ["Top 3 first, then one next action per project, with stale ones flagged.",
         "Unrouted action items and #blocked tags surface here, so nothing hides in an old file.",
         "One old TIL comes back each day, so what you learned sticks."])
    proj = lambda n, a, st: "  " + pad(n, 17) + pad(a, 46) + st
    body = lines([
        cmd("tend"),
        rj("{B:Thu Dec 10} {d:· 11:40 · week 50}", "{d:weekly review due tomorrow}", 80),
        "",
        rj("{aB:TODAY}  {d:daily/2026-12-10.md}", "{d:Top 3:} {g:1 of 3 done}", 80),
        "  {g:✓} {d:Ship search filters to staging}",
        "  {d:○} Fix flaky checkout test",
        "  {d:○} Draft garden-planner M2 plan",
        "    {d:+ 3 more in Also, all carried in from Wed}",
        "",
        "{gB:NEXT ACTIONS}",
        proj("search-revamp", "Get Ana's sign-off on ranking weights", "{a:●} {d:team · yellow}"),
        proj("garden-planner", "Sketch the bed-layout grid on paper", "{d:last log 4d ago}"),
        proj("feature-flags", "List every flag older than 90 days", "{d:new today}"),
        proj("home-network", "{a:no next action set}", "{a:stale · 23d}"),
        "",
        "{bB:WAITING ON YOU}",
        "  " + pad("{a:!} Design sync (Wed) has 4 action items nobody routed", 63) + "{d:tend m --close}",
        "  " + pad("{a:!} Staging DB size has no owner {d:· search-revamp}", 63) + "{d:#blocked}",
        "",
        "{vB:FROM YOUR TILs} {d:· March 2026}",
        "  git worktree lets two branches be checked out at once",
        "",
        cmd("") + CUR,
    ])
    return feature("tend — today at a glance", cap, body)


def keybtn(key, label, handler, var):
    return (f'<button type="button" onClick="{{{{ {handler} }}}}" style="min-height: 44px; display: inline-flex; align-items: center; gap: 10px; '
            f'padding: 0 14px; border-radius: 8px; border: 1px solid {{{{ {var}Border }}}}; background: {{{{ {var}Bg }}}}; color: {INK}; '
            f'font-family: {MONO}; font-size: 14px; cursor: pointer"><span style="color: {COL["a"]}; font-weight: 700">{key}</span><span>{label}</span></button>')


def sc_if(flag, inner, default=False):
    return f'<sc-if value="{{{{ {flag} }}}}" hint-placeholder-val="{{{{ {"true" if default else "false"} }}}}">\n{inner}\n</sc-if>'


def Daily():
    cap = caption(
        "daily · lives for days", COL["a"], "Yesterday's leftovers, carried in",
        "tend d opens today's daily. Whatever you parked under Carry over moves in by itself, with a count of how many times it has moved.",
        [("tend d", "d")],
        ["At ↻3, tend makes you decide: promote, schedule, keep or drop.",
         "Unchecked items you forgot to park get caught before they vanish.",
         "Pick an answer to see what each one does."])
    item = lambda t, n: "  {d:○} " + pad(t, 64) + n
    head = lines([
        cmd("tend d"),
        "{d:Thu Dec 10 · 09:02}",
        "Carried 3 items from {B:Wed Dec 9} into today's Also",
        item("Email Priya about Q1 budget", "{d:↻1}"),
        item("Review Ana's PR #412", "{d:↻1}"),
        item("Clean up old feature flags", "{aB:↻3}"),
        "",
        "Caught 1 unchecked item you didn't park under Carry over",
        item("Reply to Marco about the offsite", "{d:↻1}"),
        "",
        "{aB:!} {B:\"Clean up old feature flags\"} has moved 3 times. Decide now:",
    ])
    buttons = ('<div style="display: flex; flex-wrap: wrap; gap: 8px; margin: 8px 0 12px">'
               + keybtn("p", "promote to a project", "pickP", "p") + keybtn("s", "schedule a day", "pickS", "s")
               + keybtn("k", "keep one more day", "pickK", "k") + keybtn("d", "drop it", "pickD", "d") + "</div>")
    outcomes = "\n".join([
        sc_if("none", lines(["{aB:›} " + CUR]), True),
        sc_if("isP", lines([
            "{aB:›} p",
            "  {g:+} projects/clean-up-old-feature-flags/   {d:brief.md · log.md}",
            "  next action {a:›} List every flag older than 90 days",
            "  {g:✓} Moved off today's daily. The log starts with where it came from."])),
        sc_if("isS", lines([
            "{aB:›} s",
            "  which day {a:›} mon",
            "  {g:✓} Scheduled for Mon Dec 14. It joins that day's Top 3 with ↻ reset."])),
        sc_if("isK", lines([
            "{aB:›} k",
            "  Kept at ↻3. tend asks again tomorrow, and again in Friday's review."])),
        sc_if("isD", lines([
            "{aB:›} d",
            "  {g:✓} Dropped. Logged: 09:02 — dropped \"Clean up old feature flags\" (moved 3×)"])),
        sc_if("picked", lines(["", "{d:Opening daily/2026-12-10.md in nvim…}"]) +
              f'\n<div style="margin-top: 14px"><button type="button" onClick="{{{{ reset }}}}" style="min-height: 44px; padding: 0 14px; '
              f'border-radius: 8px; border: 1px solid #343A45; background: transparent; color: {COL["b"]}; font-family: {MONO}; '
              f'font-size: 14px; cursor: pointer">↺ try another answer</button></div>'),
    ])
    script = """class Component extends DCLogic {
renderVals() {
const pick = (this.state && this.state.pick) || '';
const set = (k) => () => this.setState({ pick: k });
const vals = { none: !pick, picked: !!pick, reset: set('') };
['p', 's', 'k', 'd'].forEach((k) => {
const on = pick === k;
vals['is' + k.toUpperCase()] = on;
vals['pick' + k.toUpperCase()] = set(k);
vals[k + 'Bg'] = on ? '#2B2415' : '#1C2028';
vals[k + 'Border'] = on ? '#F2B45A' : '#343A45';
});
return vals;
}
}"""
    return feature("tend d — daily with carry-over", cap, head + "\n" + buttons + "\n" + outcomes, script=script)


def Capture():
    cap = caption(
        "daily · from any folder", COL["a"], "Jot it down without leaving the shell",
        "Add a task, log a line or note what you learned on a project from whatever folder you're in. No editor opens, so you keep your place.",
        [('tend + "…"', None), ('tend . "…"', None), ("tend x 2 8", None)],
        ["tend ls numbers every open item, so checking one off is just its number.",
         "A log line gets the time stamped for you.",
         "Start with learned:, stuck: or next: to file a project note under that heading."])
    C = lambda c: cmd(c, "~/code/search")
    item = lambda n, mark, t, extra="": f"  {n} {mark} " + (pad(t, 62) + extra if extra else t)
    body = lines([
        C('tend + "Ask Lee for staging DB quota"'),
        "  {g:+} Also #8 {d:· daily/2026-12-10.md}",
        "",
        C('tend . "Root cause: tests share one cart id across workers"'),
        "  {a:14:32} — logged in {d:daily/2026-12-10.md}",
        "",
        C('tend . -p search "learned: v2 wins on long-tail queries"'),
        "  {g:→} Learned {d:· projects/search-revamp/log.md · 2026-12-10}",
        "",
        C("tend ls"),
        "{aB:TOP 3}",
        item(1, "{g:✓}", "{d:Ship search filters to staging}"),
        item(2, "{d:○}", "Fix flaky checkout test"),
        item(3, "{d:○}", "Draft garden-planner M2 plan"),
        "{aB:ALSO}",
        item(4, "{d:○}", "Email Priya about Q1 budget", "{d:↻1}"),
        item(5, "{d:○}", "Review Ana's PR #412", "{d:↻1}"),
        item(6, "{d:○}", "Reply to Marco about the offsite", "{d:↻1}"),
        item(7, "{d:○}", "Write ranking-weights proposal", "{b:from Design sync}"),
        item(8, "{d:○}", "Ask Lee for staging DB quota", "{g:new}"),
        "",
        C("tend x 2 8"),
        "  {g:✓} Fix flaky checkout test   {g:✓} Ask Lee for staging DB quota   {d:Top 3: 2 of 3}",
        C("") + CUR,
    ])
    return feature("tend + and tend . — quick capture", cap, body, term_title="~/code/search — zsh")


def Til():
    cap = caption(
        "til · lives forever", COL["v"], "Write what's true, not what it's about",
        "A TIL titled as a claim is easy to skim a year later. tend t checks the title, and helps you turn a topic into a fact.",
        [('tend t "…"', 't "…"'), ("tend t --harvest", None)],
        ["Short titles with no verb get flagged as topics.",
         "--harvest turns Learned lines from your project logs into TILs.",
         "tend t on its own lists every TIL, newest first. It reads like a list of facts."])
    h = lambda box, t, proj, d: "  " + box + " " + pad(t, 50) + pad("{d:" + proj + "}", 16) + "{d:" + d + "}"
    li = lambda d, t: "  {d:" + pad(d, 8) + "}" + t
    body = lines([
        cmd('tend t "postgres indexes"'),
        "{vB:?} \"postgres indexes\" reads like a topic {d:(2 words, no verb)}.",
        "  Write the claim you'd want to find later, like \"X does Y when Z\".",
        "  title {v:›} Partial indexes skip rows that fail the WHERE clause",
        "  {g:+} til/2026-12-10-partial-indexes-skip-rows-that-fail-the-where-clause.md",
        "",
        cmd("tend t --harvest"),
        "3 Learned lines in project logs since your last TIL",
        h("{v:[x]}", "BM25 needs per-field length normalization", "search-revamp", "Dec 8"),
        h("{d:[ ]}", "v2 wins on long-tail queries", "search-revamp", "Dec 10"),
        h("{v:[x]}", "Tomatoes and basil share a 45 cm spacing", "garden-planner", "Dec 6"),
        "  {d:space toggles · enter creates 2 TILs} {v:›}",
        "  {g:+} til/2026-12-10-bm25-needs-per-field-length-normalization.md",
        "  {g:+} til/2026-12-10-tomatoes-and-basil-share-a-45-cm-spacing.md",
        "",
        cmd("tend t"),
        li("Dec 10", "Partial indexes skip rows that fail the WHERE clause"),
        li("Dec 10", "BM25 needs per-field length normalization"),
        li("Dec 10", "Tomatoes and basil share a 45 cm spacing"),
        li("Nov 28", "Python's sort is stable, so multi-key sorts can run in passes"),
        li("Mar 14", "git worktree lets two branches be checked out at once"),
        "  {d:… 41 more · tend f --til to search them}",
        cmd("") + CUR,
    ])
    return feature("tend t — TILs", cap, body)


def Meeting():
    cap = caption(
        "meeting · lives for weeks", COL["b"], "Action items leave the meeting",
        "Take notes however you like. When it's over, tend m --close finds every action item and sends it where it will get done.",
        [('tend m "Design sync"', 'm "…"'), ("tend m --close", None)],
        ["Items you own go to your daily. Anyone else's go to the project's tracker.",
         "An item with no owner is tagged #blocked, so it shows up everywhere.",
         "Decisions go to the tracker's decisions log with the date and who decided."])
    row = lambda a, o, d, g: "  " + pad(a, 36) + pad(o, 8) + pad(d, 8) + g
    body = lines([
        "{d:Wed Dec 9 · 14:00}",
        cmd('tend m "Design sync" -p search'),
        "  {g:+} meetings/2026-12-09-design-sync.md {d:· linked to search-revamp}",
        "  {d:attendees copied from the last Design sync · opening in nvim…}",
        "",
        "{d:Thu Dec 10 · 11:45}",
        cmd("tend m --close"),
        "{b:meetings/2026-12-09-design-sync.md} {d:· 4 action items · 2 decisions}",
        "",
        row("{dB:ACTION ITEM}", "{dB:OWNER}", "{dB:DUE}", "{dB:GOES TO}"),
        row("{d:○} Write ranking-weights proposal", "me", "Fri", "{a:daily · Also}"),
        row("{d:○} Sign off on ranking weights", "Ana", "Mon", "{r:shared/search-revamp}"),
        row("{d:○} Mock up filter chips", "Marco", "Dec 16", "{r:shared/search-revamp}"),
        row("{d:○} Decide staging DB size", "{a:none}", "—", "{r:shared} {a:· #blocked}"),
        "",
        "  " + pad("{dB:DECISION}", 44) + "{dB:BY}",
        "  " + pad("Ship filters behind a flag", 44) + "Ana",
        "  " + pad("Keep BM25, tune field boosts", 44) + "Ana, Marco",
        "",
        "  route all? {d:[y] yes  [e] edit} {b:›} y",
        "  {g:✓} 1 to daily/2026-12-10.md {d:·} 3 to shared/search-revamp.md",
        "  {g:✓} 2 decisions added to the decisions log, dated and attributed",
        "  {g:✓} meeting closed {d:· tend won't ask about it again}",
    ])
    return feature("tend m — meetings", cap, body)


def Projects():
    cap = caption(
        "project · lives for months", COL["g"], "Big work moves one next action at a time",
        "tend p lists every project with its next action and when you last touched it. tend l writes today's log entry right in the terminal.",
        [("tend p", "p"), ("tend l garden", "tend l")],
        ["The Next line you write in a log becomes the brief's Next action.",
         "Names match loosely: garden finds garden-planner.",
         "Three weeks with no log marks a project stale until you set a next action or archive it."])
    row = lambda n, a, last, team="": "  " + pad(n, 17) + pad(a, 41) + (pad(last, 11) + team if team else last)
    ask = lambda k, v: "  " + pad("{d:" + k + "}", 10) + "{g:›} " + v
    body = lines([
        cmd("tend p"),
        row("{dB:PROJECT}", "{dB:NEXT ACTION}", "{dB:LAST LOG}", "{dB:TEAM}"),
        row("search-revamp", "Get Ana's sign-off on ranking weights", "today", "{a:●} yellow"),
        row("garden-planner", "Sketch the bed-layout grid on paper", "4d"),
        row("feature-flags", "List every flag older than 90 days", "{g:new}"),
        row("home-network", "{a:no next action}", "{a:23d stale}"),
        "",
        cmd("tend l garden"),
        "{gB:garden-planner} {d:· log · 2026-12-10}",
        ask("Did", "Measured the south bed: 3.2 × 1.1 m"),
        ask("Learned", "The south bed gets full sun until 3 pm"),
        ask("Stuck on", "{d:(enter to skip)}"),
        ask("Next", "Order 6 tomato starts before the 15th"),
        "  {g:✓} appended to projects/garden-planner/log.md",
        "  {g:✓} brief.md Next action is now: Order 6 tomato starts before the 15th",
        "",
        cmd("tend p home-network --archive"),
        "  {g:→} projects/_archive/home-network/ {d:· brief and log kept, off the dashboard}",
        "",
        cmd("tend p garden"),
        "  {d:opens projects/garden-planner/brief.md · tend p garden --log opens the log}",
        cmd("") + CUR,
    ])
    return feature("tend p and tend l — projects", cap, body)


def Shared():
    cap = caption(
        "shared · lives as long as the project", COL["r"], "Team status anyone can read in 30 seconds",
        "A shared tracker is one markdown file per team project. tend s shows it as a dashboard, updates it from the command line and copies it out for chat.",
        [("tend s search", "s search"), ('tend decide …', None)],
        ["tend warns when a tracker hasn't been updated for a week.",
         "tend decide adds to the decisions log with the date, who decided and why.",
         "Keep shared/ in a git repo and the whole team edits the same file."])
    task = lambda t, o, st, d: "  " + pad(t, 32) + pad(o, 9) + pad(st, 14) + d
    dec = lambda d, t: "  " + pad("{d:" + d + "}", 8) + t
    body = lines([
        cmd("tend s search"),
        rj("{rB:search-revamp} {d:· status}", "{d:owner} you {d:· updated} today {d:·} {a:● yellow}", 82),
        "",
        "{rB:THIS WEEK}",
        task("{dB:TASK}", "{dB:OWNER}", "{dB:STATUS}", "{dB:DUE}"),
        task("Ranking-weights proposal", "you", "{b:in progress}", "Fri"),
        task("Sign off on ranking weights", "Ana", "{a:waiting}", "Mon"),
        task("Mock up filter chips", "Marco", "{d:to do}", "Dec 16"),
        task("Decide staging DB size", "{a:none}", "{r:blocked}", "—"),
        "",
        "{rB:BLOCKED / NEEDS DECISION}",
        "  {a:!} Decide staging DB size {d:· no owner · from Design sync, Dec 9}",
        "",
        "{rB:DECISIONS} {d:· last 3 of 7}",
        dec("Dec 9", "Ship filters behind a flag {d:· Ana · avoids a big-bang launch}"),
        dec("Dec 9", "Keep BM25, tune field boosts {d:· Ana, Marco · v2 wins long-tail}"),
        dec("Nov 30", "Demo every Friday {d:· team · keeps stakeholders close}"),
        "",
        cmd('tend decide search "Staging DB: 50 GB" --by Lee --why "fits budget"'),
        "  {g:+} decisions log {d:·} 2026-12-10 — Staging DB: 50 GB — Lee — fits budget",
        "  {g:✓} unblocked \"Decide staging DB size\" {d:· owner set to Lee}",
        "",
        cmd("tend s search --health green --copy"),
        "  {g:✓} health {g:● green} {d:·} copied a 9-line summary for chat",
    ])
    return feature("tend s — team tracker", cap, body)


def Weekly():
    cap = caption(
        "weekly review · fridays, 15 minutes", INK, "A guided Friday review",
        "tend w walks your weekly checklist one step at a time and shows only what needs you. Most fixes take one keystroke.",
        [("tend w", "w")],
        ["Five steps: dailies, meetings, projects, team trackers, TILs.",
         "Fixes happen in place: schedule an item, route it, archive a project.",
         "Step through it with Next."])
    head = lines([cmd("tend w"), "{B:Weekly review} {d:· week 50 · Mon Dec 7 – Fri Dec 11 · Fri 16:30}"])
    progress = (f'<div style="display: flex; align-items: center; gap: 16px; margin: 10px 0 18px">'
                f'<div style="flex: 1; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 6px">'
                f'<sc-for list="{{{{ segs }}}}" as="seg" hint-placeholder-count="5"><div style="height: 6px; border-radius: 3px; background: {{{{ seg.bg }}}}"></div></sc-for></div>'
                f'<span style="font-size: 13px; color: {DIM}; white-space: nowrap">{{{{ label }}}}</span></div>')
    it = lambda t, n, ans: "   {d:○} " + pad(t, 44) + pad("{d:" + n + "}", 5) + ans
    pj = lambda n, a, r: "   " + pad(n, 17) + pad(a, 40) + r
    steps = [
        ["{aB:1  DAILIES} {d:· settle what keeps moving}",
         "   {d:5 dailies this week · 14 of 19 items done}",
         "",
         "   Moved twice or more:",
         it("Email Priya about Q1 budget", "↻2", "{a:›} s mon"),
         "     {g:✓} scheduled for Mon Dec 14",
         it("Reply to Marco about the offsite", "↻2", "{a:›} x"),
         "     {g:✓} done"],
        ["{bB:2  MEETINGS} {d:· action items that never got routed}",
         "   " + pad("meetings/2026-12-09-design-sync.md", 44) + "{g:all routed}",
         "   " + pad("meetings/2026-12-07-priya-1on1.md", 44) + "{a:1 not routed}",
         "",
         "   {d:○} me  Send Priya the hiring rubric  {d:due Mon}   {b:›} y",
         "     {g:✓} added to Monday's daily"],
        ["{gB:3  PROJECTS} {d:· one concrete next action each}",
         pj("search-revamp", "Get Ana's sign-off on ranking weights", "{g:› still right}"),
         pj("garden-planner", "Order 6 tomato starts before the 15th", "{g:› still right}"),
         pj("feature-flags", "List every flag older than 90 days", "{a:› done}"),
         "   " + " " * 17 + "next {g:›} Delete the flags nobody reads",
         pj("home-network", "{d:archived Thursday}", "{d:skipped}")],
        ["{rB:4  TEAM TRACKERS} {d:· still true?}",
         "   " + pad("search-revamp", 17) + "{g:● green}  {d:updated Thu · 0 blocked · 3 open tasks}",
         "",
         "   still right? {r:›} y",
         "   {g:✓} marked updated today {d:·} summary copied for #search-team"],
        ["{vB:5  TILs} {d:· anything surprising this week?}",
         "   Learned lines that aren't TILs yet:",
         "   {v:[x]} " + pad("Lucene caps one index at about 2.1 billion docs", 52) + "{d:search-revamp}",
         "   {d:[ ]} " + pad("The south bed gets full sun until 3 pm", 52) + "{d:garden-planner}",
         "",
         "   {g:+} til/2026-12-11-lucene-caps-one-index-at-about-2-1-billion-docs.md"],
        ["{gB:✓ Review done} {d:in 12 minutes}",
         "   Logged in daily/2026-12-11.md:",
         "   {d:16:42 —} weekly review: 1 scheduled, 1 routed, 1 next action, 1 TIL",
         "",
         "   Next review: {B:Fri Dec 18}. Have a good weekend."],
    ]
    blocks = "\n".join(sc_if(f"s{i}", lines(st), i == 1) for i, st in enumerate(steps, 1))
    btn = (f"min-height: 44px; padding: 0 18px; border-radius: 8px; font-family: {MONO}; font-size: 14px; cursor: pointer")
    nav = (f'<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: auto; padding-top: 16px; border-top: 1px solid #252A32">'
           + sc_if("notFirst", f'<button type="button" onClick="{{{{ back }}}}" style="{btn}; border: 1px solid #343A45; background: #1C2028; color: {INK}">‹ Back</button>')
           + sc_if("notLast", f'<button type="button" onClick="{{{{ next }}}}" style="{btn}; font-weight: 700; border: 1px solid {COL["a"]}; background: {COL["a"]}; color: #14161A">{{{{ nextLabel }}}} ›</button>', True)
           + sc_if("isLast", f'<button type="button" onClick="{{{{ restart }}}}" style="{btn}; border: 1px solid #343A45; background: #1C2028; color: {COL["b"]}">↺ Start over</button>')
           + f'<span style="margin-left: auto; font-size: 13px; color: {DIM}">in the terminal: enter next · b back · q quit</span></div>')
    script = """class Component extends DCLogic {
renderVals() {
const step = (this.state && this.state.step) || 1;
const go = (n) => () => this.setState({ step: Math.min(6, Math.max(1, n)) });
const names = ['dailies', 'meetings', 'projects', 'team trackers', 'TILs'];
const segs = names.map((n, i) => ({ key: n, bg: i + 1 < step ? '#7FD49B' : (i + 1 === step ? '#F2B45A' : '#2A2F38') }));
const vals = {
segs, notFirst: step > 1, notLast: step < 6, isLast: step === 6,
label: step < 6 ? 'step ' + step + ' of 5 · ' + names[step - 1] : 'all 5 steps done',
nextLabel: step === 5 ? 'Finish' : 'Next step',
next: go(step + 1), back: go(step - 1), restart: go(1)
};
for (let i = 1; i <= 6; i++) vals['s' + i] = step === i;
return vals;
}
}"""
    return feature("tend w — weekly review", cap, head + "\n" + progress + "\n" + blocks + "\n" + nav, script=script)


def Find():
    cap = caption(
        "search · every note at once", COL["b"], "Find anything by words, type or tag",
        "tend f searches every note and labels each hit with its type, so a meeting decision and a project log line turn up side by side.",
        [("tend f ranking", "f ranking"), ("tend f -i", None)],
        ["Filters: --til, --decisions, --since 30d, or any #tag.",
         "-i opens a picker with a live preview, using fzf if you have it.",
         "It's grep underneath. Your notes stay plain files."])
    hit = lambda t, f, txt: "  " + pad(t, 9) + pad(f, 24) + txt
    dcs = lambda d, t, who: "  " + pad("{d:" + d + "}", 8) + pad(t, 32) + "{d:" + who + "}"
    top = lines([
        cmd('tend f "#blocked"'),
        hit("{r:shared}", "search-revamp.md:21", "Decide staging DB size {d:· no owner}"),
        hit("{a:daily}", "2026-12-08.md:14", "Waiting on VPN access from IT"),
        "",
        cmd("tend f --decisions --since 30d"),
        dcs("Dec 10", "Staging DB: 50 GB", "Lee · search-revamp"),
        dcs("Dec 9", "Ship filters behind a flag", "Ana · search-revamp"),
        dcs("Dec 9", "Keep BM25, tune field boosts", "Ana, Marco · search-revamp"),
        dcs("Nov 30", "Demo every Friday", "team · search-revamp"),
        "",
        cmd("tend f -i ranking"),
    ])
    row = lambda tag, d, txt, sel=False: line(
        ("{aB:▌}" if sel else " ") + tag + " " + pad("{d:" + d + "}", 7) + txt,
        "; padding: 0 12px 0 4px" + ("; background: #242A35" if sel else ""))
    lst = "\n".join([
        row("{b:mtg}", "Dec 9", "Design sync: {a:ranking} weights need Ana"),
        row("{g:prj}", "Dec 10", "search-revamp: compared v1/v2 {a:ranking}", True),
        row("{r:shr}", "", "search-revamp: sign off on {a:ranking}"),
        row("{a:day}", "Dec 10", "Write {a:ranking}-weights proposal"),
        row("{r:shr}", "Dec 9", "Decision: keep BM25 for {a:ranking}"),
    ])
    prev = lines([
        "{d:projects/search-revamp/log.md}",
        "",
        "{gB:## 2026-12-10}",
        "- Did: compared v1 and v2",
        "  {a:ranking} on the eval set",
        "- Learned: v2 wins on",
        "  long-tail queries",
        "- Stuck on: staging DB quota",
        "- Next: write the {a:ranking}-",
        "  weights proposal",
    ])
    picker = f'''<div style="margin-top: 6px; border: 1px solid #2A2F38; border-radius: 8px; overflow: hidden; font-size: 13px; background: #121519">
<div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 12px; border-bottom: 1px solid #252A32; background: #1A1D24">{line("{aB:>} ranking" + CUR)}{line("{d:5/212}")}</div>
<div style="display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr)">
<div style="padding: 8px 0">
{lst}
</div>
<div style="padding: 8px 12px; border-left: 1px solid #252A32">
{prev}
</div>
</div>
<div style="padding: 6px 12px; border-top: 1px solid #252A32; background: #1A1D24">{line("{d:enter opens in nvim · ctrl-y copies the path · esc quits}")}</div>
</div>'''
    return feature("tend f — search", cap, top + "\n" + picker)


def canvas_json():
    feat = {"w": 1280, "h": 880}
    boards = {
        "Main.dc.html": {"x": 0, "y": -190, "w": 1200, "h": 1130, "title": "Overview"},
        "Setup.dc.html": {"x": 1280, "y": -190, **feat, "title": "tend init · install and shortcuts"},
        "Today.dc.html": {"x": 0, "y": 1360, **feat, "title": "tend · today at a glance"},
        "Daily.dc.html": {"x": 1360, "y": 1360, **feat, "title": "tend d · daily with carry-over", "is_interactive": True},
        "Capture.dc.html": {"x": 2720, "y": 1360, **feat, "title": "tend + / tend . · quick capture"},
        "Til.dc.html": {"x": 0, "y": 2660, **feat, "title": "tend t · TILs"},
        "Meeting.dc.html": {"x": 1360, "y": 2660, **feat, "title": "tend m · meetings"},
        "Projects.dc.html": {"x": 2720, "y": 2660, **feat, "title": "tend p · tend l · projects"},
        "Shared.dc.html": {"x": 4080, "y": 2660, **feat, "title": "tend s · team tracker"},
        "Weekly.dc.html": {"x": 0, "y": 3960, **feat, "title": "tend w · weekly review", "is_interactive": True},
        "Find.dc.html": {"x": 1360, "y": 3960, **feat, "title": "tend f · search"},
    }
    notes = {
        "row-start": {"x": 0, "y": -490, "text": "Start here", "kind": "title1", "maxW": 2560},
        "row-daily": {"x": 0, "y": 1060, "text": "Every day", "kind": "title1", "maxW": 4000},
        "row-connect": {"x": 0, "y": 2360, "text": "Notes that connect", "kind": "title1", "maxW": 5360},
        "row-weekly": {"x": 0, "y": 3660, "text": "Every week", "kind": "title1", "maxW": 2640},
    }
    return json.dumps({"v": 3, "createdOnFiles": {"v": 1, "at": "2026-12-07T00:05:00Z"},
                       "title": "tend — notes CLI mockup", "launch": {"view": "canvas"}, "pages": [],
                       "boards": boards, "order": list(boards), "notes": notes, "designSystems": []}, indent=1)


if __name__ == "__main__":
    name = sys.argv[1]
    if name == "canvas":
        (ROOT / "canvas.json").write_text(canvas_json())
        print("wrote canvas.json")
    else:
        out = ROOT / f"{name}.dc.html"
        out.write_text(globals()[name]())
        print(f"wrote {out.name} ({out.stat().st_size} bytes)")
