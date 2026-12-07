#!/usr/bin/env python3
"""Export the mockup boards (mockup/build.py) as one standalone page for GitHub Pages.

    python3 mockup/export_pages.py docs/mockup/index.html

build.py writes .dc.html boards for the claude.ai design canvas. This turns the same boards
into plain HTML: canvas holes become data attributes, and a 30-line runtime runs each
interactive board's own renderVals() logic.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

BOARDS = [  # id, function, title, width, height
    ("overview", "Main", "Overview", 1200, 1130),
    ("setup", "Setup", "tend init · install and shortcuts", 1280, 880),
    ("today", "Today", "tend · today at a glance", 1280, 880),
    ("daily", "Daily", "tend d · daily with carry-over (clickable)", 1280, 880),
    ("capture", "Capture", "tend + / tend . · quick capture", 1280, 880),
    ("til", "Til", "tend t · TILs", 1280, 880),
    ("meeting", "Meeting", "tend m · meetings", 1280, 880),
    ("projects", "Projects", "tend p · tend l · projects", 1280, 880),
    ("shared", "Shared", "tend s · team tracker", 1280, 880),
    ("weekly", "Weekly", "tend w · weekly review (clickable)", 1280, 880),
    ("find", "Find", "tend f · search", 1280, 880),
]
FILE_TO_ID = {f"{fn}.dc.html": bid for bid, fn, *_ in BOARDS}

RUNTIME = r"""
class DCLogic { constructor() { this.state = null; this.props = {}; }
  setState(p) { this.state = Object.assign({}, this.state || {}, p); this.__render(); } }
function mountBoard(root, Klass) {
  const comp = new Klass();
  const fill = (s, v) => s.replace(/\{\{\s*([\w.]+)\s*\}\}/g, (m, k) => (v[k] ?? ''));
  comp.__render = () => {
    const v = comp.renderVals();
    root.querySelectorAll('[data-if]').forEach(el => { el.style.display = v[el.dataset.if] ? 'contents' : 'none'; });
    root.querySelectorAll('[data-on]').forEach(el => { el.onclick = v[el.dataset.on]; });
    root.querySelectorAll('[data-tpl-style]').forEach(el => el.setAttribute('style', fill(el.dataset.tplStyle, v)));
    root.querySelectorAll('[data-text]').forEach(el => { el.textContent = v[el.dataset.text] ?? ''; });
    root.querySelectorAll('[data-for]').forEach(el => {
      const tpl = el.querySelector('template').innerHTML, as = el.dataset.as;
      const re = new RegExp('\\{\\{\\s*' + as + '\\.(\\w+)\\s*\\}\\}', 'g');
      el.querySelector('[data-out]').innerHTML = (v[el.dataset.for] || []).map(it => tpl.replace(re, (m, k) => it[k] ?? '')).join('');
    });
  };
  comp.__render();
}
function fitBoards() {
  document.querySelectorAll('.frame').forEach(f => {
    const w = +f.dataset.w, h = +f.dataset.h, s = Math.min(1, f.parentElement.clientWidth / w);
    f.style.height = (h * s) + 'px';
    f.firstElementChild.style.transform = 'scale(' + s + ')';
  });
}
window.addEventListener('resize', fitBoards);
"""


def convert(html_doc):
    body = html_doc.split("<x-dc>", 1)[1].split("</x-dc>", 1)[0]
    body = re.sub(r"<helmet>.*?</helmet>", "", body, flags=re.S).strip()
    script = re.search(r"<script type=\"text/x-dc\"[^>]*>(.*?)</script>", html_doc, re.S).group(1)
    loops = []

    def keep_loop(m):
        loops.append(m.group(3))
        return (f'<div data-for="{m.group(1)}" data-as="{m.group(2)}" style="display: contents">'
                f'<template>@@LOOP{len(loops) - 1}@@</template><div data-out style="display: contents"></div></div>')

    body = re.sub(r'<sc-for list="\{\{ (\w+) \}\}" as="(\w+)"[^>]*>(.*?)</sc-for>', keep_loop, body, flags=re.S)
    body = re.sub(r'<sc-if value="\{\{ (\w+) \}\}" hint-placeholder-val="\{\{ (true|false) \}\}">',
                  lambda m: f'<div data-if="{m.group(1)}" style="display: {"contents" if m.group(2) == "true" else "none"}">', body)
    body = body.replace("</sc-if>", "</div>")
    body = re.sub(r'onClick="\{\{ (\w+) \}\}"', r'data-on="\1"', body)
    body = re.sub(r'style="([^"]*\{\{[^"]*)"', r'data-tpl-style="\1"', body)
    body = re.sub(r"\{\{ (\w+) \}\}", r'<span data-text="\1"></span>', body)
    for i, inner in enumerate(loops):
        body = body.replace(f"@@LOOP{i}@@", inner)
    body = re.sub(r'href="(\w+\.dc\.html)"', lambda m: f'href="#{FILE_TO_ID.get(m.group(1), "overview")}"', body)
    interactive = "renderVals() {\nreturn {};" not in script
    return body, (script if interactive else None)


def page():
    sections, mounts = [], []
    for bid, fn, title, w, h in BOARDS:
        body, script = convert(getattr(build, fn)())
        sections.append(f'<section id="{bid}"><h2><a href="#{bid}">{title}</a></h2>'
                        f'<div class="frame" data-w="{w}" data-h="{h}"><div class="board" style="width: {w}px">{body}</div></div></section>')
        if script:
            mounts.append(f"mountBoard(document.querySelector('#{bid} .board'), (function () {{\n{script}\nreturn Component;\n}})());")
    nav = " · ".join(f'<a href="#{bid}">{fn.lower() if fn != "Main" else "overview"}</a>' for bid, fn, *_ in BOARDS)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>tend — mockup</title>
{build.FONTS}
<style>
body{{margin:0;background:#0B0D10;color:#E6E3DA;font-family:{build.SANS}}}
a{{color:#7CB7FF}}a:hover{{color:#B3D4FF}}
.cur{{display:inline-block;width:0.6em;height:1.15em;background:#E6E3DA;vertical-align:-0.2em;animation:tend-blink 1.1s steps(1) infinite}}
@keyframes tend-blink{{50%{{opacity:0}}}}
.wrap{{max-width:1320px;margin:0 auto;padding:40px 20px 80px}}
header h1{{font-family:{build.HEAD};font-size:40px;margin:0 0 8px}}
header p{{color:#B4B9C3;font-size:17px;line-height:1.6;max-width:760px;margin:0 0 14px}}
nav{{font-family:{build.MONO};font-size:14px;line-height:2;color:#8D94A1}}
section{{margin-top:56px}}
section h2{{font-family:{build.MONO};font-size:14px;font-weight:500;letter-spacing:.06em;text-transform:uppercase;margin:0 0 14px}}
section h2 a{{color:#8D94A1;text-decoration:none}}
.frame{{position:relative;overflow:hidden;border-radius:12px;border:1px solid #1E2229}}
.frame>.board{{position:absolute;top:0;left:0;transform-origin:0 0}}
</style>
</head>
<body>
<div class="wrap">
<header>
<h1>tend — mockup</h1>
<p>The 11 screens designed before tend was built. The tool now exists and does what they show: see the <a href="../proof/">end-to-end proof</a> and the <a href="https://github.com/carbonscott/tend">repo</a>. Two screens are clickable: the daily carry-over and the weekly review.</p>
<nav>{nav}</nav>
</header>
{"".join(sections)}
</div>
<script>
{RUNTIME}
{"".join(mounts)}
fitBoards();
</script>
</body>
</html>
'''


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/mockup/index.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size // 1024} KB)")
