"""End-to-end checks: every test runs the real `tend` executable in a subprocess against a
fresh copy of the demo story (demo/seed.py) and checks its output and the markdown files.

The first line of each docstring is the claim; `expected:` lines are the values written
down before the run. Run: python3 tests/run.py  (or python3 -m unittest -v tests.test_e2e)
"""
import importlib.util
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEND = REPO / "tend"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


seed = _load("seed", REPO / "demo" / "seed.py")
fill = _load("fill", REPO / "demo" / "fill_design_sync.py")


class Case(unittest.TestCase):
    seeded = True

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="tend-e2e-"))
        self.notes = self.tmp / "notes"
        self.cfg = self.tmp / "config.toml"
        if self.seeded:
            seed.seed(self.notes)
        self.cfg.write_text(f'dir = "{self.notes}"\neditor = ""\nautocommit = false\n')
        self.env = {k: v for k, v in os.environ.items()
                    if k not in ("DISPLAY", "WAYLAND_DISPLAY", "TMUX", "NO_COLOR", "TEND_DIR", "EDITOR", "VISUAL")}
        self.env.update(TEND_CONFIG=str(self.cfg), TEND_COLOR="never", TEND_TODAY="2026-12-10",
                        TEND_NOW="09:02", TEND_NO_EDIT="1")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def tend(self, *args, input="", today=None, now=None, rc=0, env=None):
        e = dict(self.env)
        if today:
            e["TEND_TODAY"] = today
        if now:
            e["TEND_NOW"] = now
        e.update(env or {})
        p = subprocess.run([str(TEND), *args], input=input, capture_output=True, text=True, env=e, timeout=30)
        out = p.stdout + p.stderr
        if rc is not None:
            self.assertEqual(p.returncode, rc, f"tend {' '.join(args)} exited {p.returncode}:\n{out}")
        return out

    def file(self, rel):
        return (self.notes / rel).read_text(encoding="utf-8")

    def thursday(self, answer="k\n"):
        """Start Thu Dec 10's daily, answering the ↻3 question."""
        return self.tend("d", "--no-edit", input=answer)

    def design_sync(self):
        """Create the Design sync on Wed, fill it, close it on Thu."""
        self.tend("m", "Design sync", "-p", "search", today="2026-12-09", now="14:00")
        fill.fill(self.notes / "meetings" / "2026-12-09-design-sync.md")


# --------------------------------------------------------------------------- setup
class T01Setup(Case):
    seeded = False

    def test_init_fresh(self):
        """init creates the five note folders, six templates and a config.
        expected: 'wrote 6 templates'; folders daily til meetings projects shared templates; config dir = notes"""
        out = self.tend("init", str(self.notes))
        self.assertIn("wrote 6 templates", out)
        for f in ("daily", "til", "meetings", "projects", "shared", "templates"):
            self.assertTrue((self.notes / f).is_dir(), f)
        self.assertEqual(len(list((self.notes / "templates").glob("*.md"))), 6)

    def test_init_relative_path(self):
        """init with a relative path stores an absolute one, so tend works from any folder.
        expected: config dir is the absolute notes path"""
        self.cfg.unlink()
        subprocess.run([str(TEND), "init", "notes"], cwd=self.tmp, env=self.env, capture_output=True, check=True)
        self.assertIn(f'dir          = "{self.notes}"', self.cfg.read_text())
        p = subprocess.run([str(TEND), "d", "--no-edit"], cwd="/", env=self.env, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue((self.notes / "daily" / "2026-12-10.md").exists())

    def test_init_keeps_your_templates(self):
        """init on an existing folder keeps templates you edited.
        expected: second run says 'kept your 6 templates'; the edit survives"""
        self.tend("init", str(self.notes))
        t = self.notes / "templates" / "daily.md"
        t.write_text(t.read_text() + "\n## Mood\n")
        out = self.tend("init", str(self.notes))
        self.assertIn("kept your 6 templates", out)
        self.assertIn("## Mood", t.read_text())

    def test_doctor_flags_broken_template(self):
        """doctor notices a template that lost a heading tend needs.
        expected: 'template missing a heading: daily.md'"""
        self.tend("init", str(self.notes))
        t = self.notes / "templates" / "daily.md"
        t.write_text(t.read_text().replace("## Also", "## Other"))
        self.assertIn("template missing a heading: daily.md", self.tend("doctor"))

    def test_missing_notes_folder(self):
        """Every command refuses to run without a notes folder and says how to fix it.
        expected: exit 1, 'no notes folder', 'tend init'"""
        out = self.tend("d", rc=1)
        self.assertIn("no notes folder", out)
        self.assertIn("tend init", out)

    def test_version_help_unknown(self):
        """--version and help work; an unknown command exits 2.
        expected: 'tend 0.1.0'; help lists 'tend w'; 'unknown command: zap' with exit 2"""
        self.assertIn("tend 0.1.0", self.tend("--version"))
        self.assertIn("tend w", self.tend("help"))
        self.assertIn("unknown command: zap", self.tend("zap", rc=2))


class T02Shell(Case):
    def test_shortcuts_skip_taken_names(self):
        """Shell shortcuts define one-letter functions and skip names your shell already uses.
        expected: with alias l set, TEND_SKIPPED has l; d works and creates today's daily"""
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "tend").symlink_to(TEND)
        script = ('shopt -s expand_aliases; alias l="ls -CF"; eval "$(tend shell bash)"; '
                  'echo "ON=$TEND_SHORTCUTS"; echo "SKIP=$TEND_SKIPPED"; d --no-edit </dev/null >/dev/null')
        env = dict(self.env, PATH=f"{bin_dir}:{self.env['PATH']}")
        p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env, timeout=30)
        skip = re.search(r"SKIP=(.*)", p.stdout).group(1).split()
        on = re.search(r"ON=(.*)", p.stdout).group(1).split()
        self.assertIn("l", skip)
        self.assertIn("d", on)
        self.assertTrue((self.notes / "daily" / "2026-12-10.md").exists())


# --------------------------------------------------------------------------- daily
class T03Daily(Case):
    def test_carry_over(self):
        """tend d carries Wednesday's parked items and catches the unparked one, counting moves.
        expected: 'Carried 3 items from Wed Dec 9', 'Caught 1'; ↻1 ↻1 ↻3 ↻1 in Thursday's Also"""
        out = self.thursday()
        self.assertIn("Carried 3 items from Wed Dec 9", out)
        self.assertIn("Caught 1 unchecked item", out)
        d = self.file("daily/2026-12-10.md")
        for line in ("- [ ] Email Priya about Q1 budget ↻1", "- [ ] Review Ana's PR #412 ↻1",
                     "- [ ] Clean up old feature flags ↻3", "- [ ] Reply to Marco about the offsite ↻1"):
            self.assertIn(line, d)

    def test_first_daily(self):
        """The very first daily says there is nothing to carry.
        expected: 'First daily here'"""
        shutil.rmtree(self.notes / "daily")
        (self.notes / "daily").mkdir()
        self.assertIn("First daily here", self.tend("d", "--no-edit"))

    def test_decide_promote(self):
        """At ↻3, p promotes the item to a project with a next action, and takes it off the daily.
        expected: brief Next action set; log Did says 'promoted … after moving 3 times'; daily Log line"""
        out = self.thursday("p\nList every flag older than 90 days\n")
        self.assertIn("projects/clean-up-old-feature-flags/", out)
        brief = self.file("projects/clean-up-old-feature-flags/brief.md")
        self.assertRegex(brief, r"## Next action\n(<!--.*-->\n)?- List every flag older than 90 days")
        self.assertIn("- Did: promoted from daily/2026-12-10.md after moving 3 times",
                      self.file("projects/clean-up-old-feature-flags/log.md"))
        d = self.file("daily/2026-12-10.md")
        self.assertNotIn("- [ ] Clean up old feature flags", d)
        self.assertIn('- 09:02 — promoted "Clean up old feature flags" to projects/clean-up-old-feature-flags/', d)

    def test_decide_schedule_then_it_arrives(self):
        """s schedules the item; on that day tend d puts it in Top 3 with the count reset.
        expected: scheduled.md has 2026-12-14; Mon's Top 3 has the item without ↻"""
        out = self.thursday("s\nmon\n")
        self.assertIn("Scheduled for Mon Dec 14", out)
        self.assertIn("- [ ] 2026-12-14 — Clean up old feature flags", self.file("daily/scheduled.md"))
        out = self.tend("d", "--no-edit", today="2026-12-14", input="k\n")
        self.assertIn("Scheduled for today", out)
        mon = self.file("daily/2026-12-14.md")
        top = mon.split("## Top 3")[1].split("## Also")[0]
        self.assertIn("- [ ] Clean up old feature flags\n", top)
        self.assertNotIn("2026-12-14 — Clean up", self.file("daily/scheduled.md"))

    def test_bad_day_reprompts(self):
        """An answer that isn't a day gets a hint and a second chance.
        expected: hint 'say mon…sun'; 'wed' from Thu Dec 10 lands on Wed Dec 16"""
        out = self.thursday("s\nsomeday\nwed\n")
        self.assertIn("say mon…sun", out)
        self.assertIn("- [ ] 2026-12-16 — Clean up old feature flags", self.file("daily/scheduled.md"))

    def test_decide_drop(self):
        """d drops the item and leaves a log line saying so.
        expected: item gone; Log has 'dropped "Clean up old feature flags" (moved 3×)'"""
        self.thursday("d\n")
        d = self.file("daily/2026-12-10.md")
        self.assertNotIn("- [ ] Clean up old feature flags", d)
        self.assertIn('- 09:02 — dropped "Clean up old feature flags" (moved 3×)', d)

    def test_keep_asks_once_a_day(self):
        """k keeps the item, and tend d doesn't ask again the same day.
        expected: 'Kept at ↻3'; second tend d has no 'has moved 3 times'"""
        self.assertIn("Kept at ↻3", self.thursday("k\n"))
        self.assertNotIn("has moved 3 times", self.tend("d", "--no-edit"))

    def test_no_answer_means_keep(self):
        """With no answer at all (end of input), the item is kept, never dropped.
        expected: 'Kept at ↻3'; item still in the daily"""
        self.assertIn("Kept at ↻3", self.thursday(""))
        self.assertIn("- [ ] Clean up old feature flags ↻3", self.file("daily/2026-12-10.md"))


# --------------------------------------------------------------------------- capture
class T04Capture(Case):
    def setUp(self):
        super().setUp()
        self.thursday()

    def test_add(self):
        """tend + adds to Also and reports the number tend ls will use.
        expected: '+ Also #5 · daily/2026-12-10.md'"""
        out = self.tend("+", "Ask Lee for staging DB quota")
        self.assertIn("+ Also #5 · daily/2026-12-10.md", out)
        self.assertIn("- [ ] Ask Lee for staging DB quota", self.file("daily/2026-12-10.md"))

    def test_top_three_stays_three(self):
        """--top fills Top 3, and a fourth goes to Also with a notice.
        expected: 'Top 3 is full, so this goes in Also.'"""
        for t in ("Ship search filters to staging", "Fix flaky checkout test", "Draft garden-planner M2 plan"):
            self.assertIn("Top 3 #", self.tend("+", "--top", t))
        out = self.tend("+", "--top", "One more thing")
        self.assertIn("Top 3 is full, so this goes in Also.", out)
        self.assertIn("Also #", out)

    def test_log_line(self):
        """tend . stamps the time and replaces the template's placeholder line.
        expected: '14:32 — logged'; file has '- 14:32 — Root cause…' and no 'HH:MM'"""
        out = self.tend(".", "Root cause: tests share one cart id across workers", now="14:32")
        self.assertIn("14:32 — logged in daily/2026-12-10.md", out)
        d = self.file("daily/2026-12-10.md")
        self.assertIn("- 14:32 — Root cause: tests share one cart id across workers", d)
        self.assertNotIn("HH:MM", d)

    def test_project_note_prefixes(self):
        """learned: and next: file a project note under that heading; next: also updates the brief.
        expected: log 2026-12-10 has Learned line; brief Next action replaced"""
        self.assertIn("→ Learned", self.tend(".", "-p", "search", "learned: v2 wins on long-tail queries"))
        log = self.file("projects/search-revamp/log.md")
        self.assertIn("## 2026-12-10", log)
        self.assertIn("- Learned: v2 wins on long-tail queries", log.split("## 2026-12-10")[1])
        self.tend(".", "-p", "search", "next: Write the ranking-weights proposal")
        self.assertIn("## Next action\n- Write the ranking-weights proposal", self.file("projects/search-revamp/brief.md"))

    def test_ls_and_check(self):
        """ls numbers Top 3 then Also; x checks off by number; bad numbers are refused.
        expected: x 1 3 marks two items; x 99 exits 1 'no item 99 (tend ls shows 1–6)'; -u unchecks"""
        self.tend("+", "--top", "Ship search filters to staging")
        self.tend("+", "Ask Lee for staging DB quota")
        out = self.tend("ls")
        self.assertIn("1 ○ Ship search filters to staging", out)
        self.assertIn("6 ○ Ask Lee for staging DB quota", out)
        self.assertIn("✓ Ship search filters to staging", self.tend("x", "1", "6"))
        d = self.file("daily/2026-12-10.md")
        self.assertIn("- [x] Ship search filters to staging", d)
        self.assertIn("- [x] Ask Lee for staging DB quota", d)
        self.assertIn("no item 99 (tend ls shows 1–6)", self.tend("x", "99", rc=1))
        self.assertIn("item numbers", self.tend("x", "two", rc=1))
        self.tend("x", "-u", "6")
        self.assertIn("- [ ] Ask Lee for staging DB quota", self.file("daily/2026-12-10.md"))

    def test_promote_by_number(self):
        """tend promote N turns daily item N into a project.
        expected: projects/email-priya-about-q1-budget/ exists; item gone from daily"""
        self.tend("promote", "1", input="Draft the budget email\n")
        self.assertTrue((self.notes / "projects" / "email-priya-about-q1-budget" / "brief.md").exists())
        self.assertNotIn("Email Priya about Q1 budget", self.file("daily/2026-12-10.md").split("## Log")[0])


# --------------------------------------------------------------------------- TIL
class T05Til(Case):
    def test_topic_gets_rewritten(self):
        """A topic-like title is flagged and the claim you type becomes the title and file name.
        expected: '(2 words, no verb)'; til/2026-12-10-partial-indexes-skip-rows-that-fail-the-where-clause.md"""
        out = self.tend("t", "postgres indexes", input="Partial indexes skip rows that fail the WHERE clause\n")
        self.assertIn("(2 words, no verb)", out)
        self.assertIn("# TIL: Partial indexes skip rows that fail the WHERE clause",
                      self.file("til/2026-12-10-partial-indexes-skip-rows-that-fail-the-where-clause.md"))

    def test_enter_keeps_title(self):
        """Pressing enter at the title prompt keeps your original title.
        expected: til/2026-12-10-postgres-indexes.md"""
        self.tend("t", "postgres indexes", input="\n")
        self.assertTrue((self.notes / "til" / "2026-12-10-postgres-indexes.md").exists())

    def test_claim_passes(self):
        """A title written as a claim is not questioned.
        expected: no 'reads like a topic'"""
        self.assertNotIn("reads like a topic", self.tend("t", "Lucene caps one index at about 2.1 billion docs"))

    def test_list(self):
        """tend t lists TILs newest first and counts the rest.
        expected: first is the Nov 28 Python TIL; '… 3 more'"""
        out = self.tend("t", "-n", "3").splitlines()
        self.assertIn("Python's sort is stable", out[0])
        self.assertIn("… 3 more", out[-1])

    def test_harvest(self):
        """--harvest offers Learned lines from project logs once; picked ones become TILs with their source.
        expected: '2 Learned lines'; pick 1 makes the tomatoes TIL; next run offers only BM25"""
        out = self.tend("t", "--harvest", input="1\n")
        self.assertIn("2 Learned lines", out)
        til = self.file("til/2026-12-10-tomatoes-and-basil-share-a-45-cm-spacing.md")
        self.assertIn("**Source:** projects/garden-planner/log.md", til)
        out = self.tend("t", "--harvest", input="\n")
        self.assertIn("1 Learned line in project logs that is not a TIL yet", out)
        self.assertIn("BM25", out)
        self.assertNotIn("Tomatoes", out)


# --------------------------------------------------------------------------- meetings
class T06Meetings(Case):
    def test_new_meeting(self):
        """tend m links the project and copies attendees from the last meeting with that name.
        expected: 'Attendees: Ana, Marco, Lee, me'; 'Project: search-revamp'"""
        out = self.tend("m", "Design sync", "-p", "search", today="2026-12-09")
        self.assertIn("attendees copied from the last Design sync", out)
        m = self.file("meetings/2026-12-09-design-sync.md")
        self.assertIn("Attendees: Ana, Marco, Lee, me", m)
        self.assertIn("Project: search-revamp", m)

    def test_close_routes_everything(self):
        """--close sends mine to the daily, others to the tracker, ownerless to Blocked, decisions to the log.
        expected: daily item with '(from Design sync, due Fri)'; 3 tracker rows; #blocked bullet; 2 decisions; Closed line"""
        self.design_sync()
        out = self.tend("m", "--close", input="y\n")
        self.assertIn("4 action items · 2 decisions", out)
        self.assertIn("- [ ] Write ranking-weights proposal (from Design sync, due Fri)", self.file("daily/2026-12-10.md"))
        t = self.file("shared/search-revamp.md")
        self.assertIn("| Sign off on ranking weights | Ana | to do | Mon | from Design sync |", t)
        self.assertIn("| Mock up filter chips | Marco | to do | Dec 16 | from Design sync |", t)
        self.assertIn("| Decide staging DB size | — | blocked | — | from Design sync |", t)
        self.assertIn("- Decide staging DB size · no owner · from Design sync, Dec 9 #blocked", t)
        self.assertIn("- 2026-12-10 — Ship filters behind a flag — Ana — avoids a big-bang launch", t)
        self.assertIn("- 2026-12-10 — Keep BM25, tune field boosts — Ana, Marco — from Design sync", t)
        self.assertIn("Closed: 2026-12-10 · routed 4 items, 2 decisions", self.file("meetings/2026-12-09-design-sync.md"))
        self.assertNotIn("Design sync", self.tend())

    def test_close_declined(self):
        """Answering n routes nothing and leaves the meeting open.
        expected: 'Nothing routed.'; no Closed line"""
        self.design_sync()
        self.assertIn("Nothing routed.", self.tend("m", "--close", input="n\n"))
        self.assertNotIn("Closed:", self.file("meetings/2026-12-09-design-sync.md"))

    def test_close_when_nothing_open(self):
        """With every meeting routed, --close says so.
        expected: 'No open meetings with action items to route.'"""
        self.tend("m", "--close", input="y\n")  # the Priya 1:1
        self.assertIn("No open meetings with action items to route.", self.tend("m", "--close"))

    def test_close_asks_which_tracker(self):
        """A meeting with team items but no project asks which tracker to use.
        expected: prompt answered 'search' puts Ana's item in shared/search-revamp.md"""
        p = self.notes / "meetings" / "2026-12-10-hallway-chat.md"
        p.write_text("# Hallway chat — 2026-12-10\nAttendees: Ana, me\nTags: #meeting\n\n"
                     "## Action items\n- [ ] Ana — Share the eval queries — Fri\n")
        out = self.tend("m", "--close", "hallway", input="search\ny\n")
        self.assertIn("which project's tracker", out)
        self.assertIn("| Share the eval queries | Ana | to do | Fri | from Hallway chat |", self.file("shared/search-revamp.md"))


# --------------------------------------------------------------------------- projects
class T07Projects(Case):
    def test_list(self):
        """tend p shows each project's next action, last log, staleness and team health.
        expected: search-revamp yellow; garden-planner 4d; home-network 'no next action' and '23d stale'"""
        out = self.tend("p")
        rows = {l.split()[0]: l for l in out.splitlines()[1:]}
        self.assertIn("Get Ana's sign-off on ranking weights", rows["search-revamp"])
        self.assertIn("● yellow", rows["search-revamp"])
        self.assertRegex(rows["garden-planner"], r"Sketch the bed-layout grid on paper\s+4d")
        self.assertIn("no next action", rows["home-network"])
        self.assertIn("23d stale", rows["home-network"])

    def test_log_with_flags(self):
        """tend l writes today's entry; its Next becomes the brief's Next action.
        expected: entry 2026-12-10 with Did and Next; brief Next replaced"""
        out = self.tend("l", "garden", "--did", "Measured the south bed: 3.2 × 1.1 m",
                        "--next", "Order 6 tomato starts before the 15th")
        self.assertIn("brief.md Next action is now: Order 6 tomato starts before the 15th", out)
        entry = self.file("projects/garden-planner/log.md").split("## 2026-12-10")[1]
        self.assertIn("- Did: Measured the south bed: 3.2 × 1.1 m", entry)
        self.assertIn("- Next: Order 6 tomato starts before the 15th", entry)
        self.assertIn("## Next action\n- Order 6 tomato starts before the 15th", self.file("projects/garden-planner/brief.md"))

    def test_log_prompts(self):
        """Without flags tend l asks for each field and skips the empty ones.
        expected: Did and Next filled, Learned and Stuck on left empty"""
        self.tend("l", "garden", input="Read the seed catalogue\n\n\nPick tomato varieties\n")
        entry = self.file("projects/garden-planner/log.md").split("## 2026-12-10")[1]
        self.assertIn("- Did: Read the seed catalogue", entry)
        self.assertIn("- Learned:\n", entry)
        self.assertIn("- Next: Pick tomato varieties", entry)

    def test_unknown_and_ambiguous(self):
        """Unknown names are refused; names that match two projects are too.
        expected: 'no project matches "nope"'; 'matches garden-planner, garden-shed'"""
        self.assertIn('no project matches "nope"', self.tend("l", "nope", rc=1))
        self.tend("p", "--new", "Garden shed")
        self.assertIn("matches garden-planner, garden-shed", self.tend("l", "garden", rc=1))

    def test_archive(self):
        """--archive moves a project to projects/_archive/ and off the list; archiving it again is refused.
        expected: projects/_archive/home-network/brief.md exists; tend p no longer lists it; second archive exits 1"""
        self.assertIn("projects/_archive/home-network/", self.tend("p", "home", "--archive"))
        self.assertTrue((self.notes / "projects" / "_archive" / "home-network" / "brief.md").exists())
        self.assertNotIn("home-network", self.tend("p"))
        self.assertIn('no project matches "home-network"', self.tend("p", "home-network", "--archive", rc=1))
        self.assertFalse((self.notes / "projects" / "home-network").exists(), "a failed archive must not create a project")


# --------------------------------------------------------------------------- shared
class T08Shared(Case):
    def test_show(self):
        """tend s renders the tracker: header, this week, blocked, the last three decisions.
        expected: 'owner you', '● yellow', 'DECISIONS · last 3 of 5', newest first 'Nov 30  Demo every Friday'"""
        out = self.tend("s", "search")
        self.assertIn("search-revamp · status", out)
        self.assertIn("owner you", out)
        self.assertIn("● yellow", out)
        self.assertIn("Ranking-weights proposal", out)
        self.assertIn("DECISIONS · last 3 of 5", out)
        self.assertIn("Nov 30  Demo every Friday", out.split("DECISIONS")[1].splitlines()[1])

    def test_decide_unblocks(self):
        """tend decide logs the decision and unblocks the matching blocked item.
        expected: 'unblocked "Decide staging DB size"'; row owner Lee, status 'to do'; no #blocked left"""
        self.design_sync()
        self.tend("m", "--close", input="y\n")
        out = self.tend("decide", "search", "Staging DB: 50 GB", "--by", "Lee", "--why", "fits budget")
        self.assertIn('unblocked "Decide staging DB size"', out)
        t = self.file("shared/search-revamp.md")
        self.assertIn("- 2026-12-10 — Staging DB: 50 GB — Lee — fits budget", t)
        self.assertIn("| Decide staging DB size | Lee | to do | — | from Design sync |", t)
        self.assertNotIn("#blocked", t.split("## Blocked")[1].split("## Decisions")[0])

    def test_health(self):
        """--health updates the header and the date; a bad value is refused.
        expected: 'Health: 🟢 green', 'Last updated: 2026-12-10'; purple exits 1"""
        self.tend("s", "search", "--health", "green")
        head = self.file("shared/search-revamp.md").splitlines()[1]
        self.assertIn("Health: 🟢 green", head)
        self.assertIn("Last updated: 2026-12-10", head)
        self.assertIn("--health takes green, yellow or red", self.tend("s", "search", "--health", "purple", rc=1))

    def test_copy_without_clipboard(self):
        """--copy with no clipboard available prints the summary instead of failing.
        expected: 'no clipboard here'; summary starts '*search-revamp*'"""
        out = self.tend("s", "search", "--copy")
        self.assertIn("no clipboard here", out)
        self.assertIn("*search-revamp* — yellow", out)

    def test_stale_warning(self):
        """A tracker not updated for over a week says so.
        expected: on Dec 17, '! not updated for 9 days'"""
        self.assertIn("! not updated for 9 days", self.tend("s", "search", today="2026-12-17"))


# --------------------------------------------------------------------------- dashboard
class T09Dashboard(Case):
    def test_dashboard(self):
        """tend alone shows today, next actions, what's waiting and a TIL, in one screen.
        expected: 'Thu Dec 10 · 11:40 · week 50', 'due tomorrow', 'Top 3: 1 of 3 done', Priya 1:1 waiting, stale home-network"""
        self.thursday()
        for t in ("Ship search filters to staging", "Fix flaky checkout test", "Draft garden-planner M2 plan"):
            self.tend("+", "--top", t)
        self.tend("x", "1")
        out = self.tend(now="11:40")
        self.assertIn("Thu Dec 10 · 11:40 · week 50", out)
        self.assertIn("weekly review due tomorrow", out)
        self.assertIn("Top 3: 1 of 3 done", out)
        self.assertIn("+ 4 more in Also, all carried in from Wed", out)
        self.assertIn("Priya 1:1 (Mon) has 1 action item nobody routed", out)
        self.assertRegex(out, r"home-network\s+no next action set\s+stale · 23d")
        self.assertIn("FROM YOUR TILs", out)
        self.assertLessEqual(len(out.splitlines()), 30, "fits one screen")


# --------------------------------------------------------------------------- weekly review
class T10Weekly(Case):
    def test_full_review(self):
        """tend w walks five steps and applies every answer to the files.
        expected: Email scheduled Mon; Review done; flags dropped; Priya item routed; home-network archived;
        tracker updated Fri; tomatoes TIL; Friday Log line with the summary; 'Next review: Fri Dec 18'"""
        self.thursday()
        self.design_sync()
        self.tend("m", "--close", "design", input="y\n")
        answers = "s\nmon\nx\nd\nk\n" + "y\n" + "\na\n\n" + "h\ngreen\n" + "1\n"
        out = self.tend("w", input=answers, today="2026-12-11", now="16:30")
        self.assertIn("Review done", out)
        self.assertIn("Next review: Fri Dec 18", out)
        self.assertIn("- [ ] 2026-12-14 — Email Priya about Q1 budget", self.file("daily/scheduled.md"))
        fri = self.file("daily/2026-12-11.md")
        self.assertIn("- [x] Review Ana's PR #412", fri)
        self.assertIn("- [ ] Send Priya the hiring rubric (from Priya 1:1, due Mon)", fri)
        self.assertIn('dropped "Clean up old feature flags"', fri)
        self.assertTrue((self.notes / "projects" / "_archive" / "home-network").exists())
        self.assertIn("Last updated: 2026-12-11", self.file("shared/search-revamp.md"))
        self.assertIn("Health: 🟢 green", self.file("shared/search-revamp.md"))
        self.assertTrue((self.notes / "til" / "2026-12-11-tomatoes-and-basil-share-a-45-cm-spacing.md").exists())
        self.assertIn("- 16:30 — weekly review: 1 scheduled, 1 dropped, 1 done, 1 item routed, "
                      "1 project archived, 1 TIL, 1 tracker updated", fri)

    def test_quit_early(self):
        """q stops the review without finishing it.
        expected: no 'Review done'"""
        self.thursday()
        out = self.tend("w", input="q\n", today="2026-12-11")
        self.assertNotIn("Review done", out)


# --------------------------------------------------------------------------- find
class T11Find(Case):
    def test_tag(self):
        """tend f finds a tag across note types and labels each hit.
        expected: a shared hit in search-revamp.md and a daily hit in 2026-12-08.md"""
        self.design_sync()
        self.tend("m", "--close", "design", input="y\n")
        out = self.tend("f", "#blocked")
        self.assertRegex(out, r"shared\s+search-revamp\.md:\d+\s+Decide staging DB size")
        self.assertRegex(out, r"daily\s+2026-12-08\.md:\d+\s+Waiting on VPN access from IT")

    def test_decisions_since(self):
        """--decisions --since lists recent decisions newest first and drops older ones.
        expected: with --since 14d on Dec 10, 'Demo every Friday' first, no 'side panel' (Nov 25)"""
        out = self.tend("f", "--decisions", "--since", "14d").splitlines()
        self.assertIn("Demo every Friday", out[0])
        self.assertFalse(any("side panel" in l for l in out))

    def test_til_only(self):
        """--til searches only TILs.
        expected: exactly one hit, labelled til"""
        out = [l for l in self.tend("f", "--til", "worktree").splitlines() if l.strip()]
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0].strip().startswith("til"))

    def test_preview_through_a_shell(self):
        """The picker's preview command survives the shell fzf runs it through, quotes and spaces included.
        expected: exit 0, the path printed, the matching line marked"""
        line = next(i for i, l in enumerate(self.file("shared/search-revamp.md").splitlines(), 1) if "Demo every Friday" in l)
        q = "demo every friday's"
        cmd = f"{shlex.quote(str(TEND))} _preview shared/search-revamp.md:{line} {shlex.quote(q)}"
        p = subprocess.run(["sh", "-c", cmd], capture_output=True, text=True, env=self.env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        self.assertIn("shared/search-revamp.md", p.stdout)
        self.assertIn("▌- 2026-11-30 — Demo every Friday", p.stdout)

    def test_picker_without_fzf_tty(self):
        """-i without a terminal falls back to a numbered list and prints the pick.
        expected: picking 1 prints a path:line"""
        out = self.tend("f", "-i", "ranking", input="1\n")
        self.assertRegex(out, r"\n\S+\.md:\d+\n")


# --------------------------------------------------------------------------- output, config, git
class T12Plumbing(Case):
    def test_colour_switch(self):
        """Colour follows TEND_COLOR and NO_COLOR.
        expected: always → ANSI codes; never → none"""
        self.assertIn("\x1b[38;5;", self.tend("p", env={"TEND_COLOR": "always"}))
        self.assertNotIn("\x1b[", self.tend("p", env={"TEND_COLOR": "never"}))

    def test_autocommit(self):
        """With autocommit on and a git repo, every change becomes a commit.
        expected: last commit subject 'tend add'"""
        subprocess.run(["git", "init", "-q", str(self.notes)], check=True)
        subprocess.run(["git", "-C", str(self.notes), "-c", "user.name=t", "-c", "user.email=t@t", "commit",
                        "-qm", "seed", "--allow-empty"], check=True)
        self.cfg.write_text(self.cfg.read_text().replace("autocommit = false", "autocommit = true"))
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        self.tend("+", "Ask Lee for staging DB quota", env=env)
        log = subprocess.run(["git", "-C", str(self.notes), "log", "-1", "--format=%s"], capture_output=True, text=True)
        self.assertEqual(log.stdout.strip(), "tend add")

    def test_template_override(self):
        """A template in templates/ wins over the built-in one.
        expected: new TIL contains the custom line"""
        (self.notes / "templates").mkdir(exist_ok=True)
        (self.notes / "templates" / "til.md").write_text("# TIL: {{title}}\nCustom line {{date}}\n")
        self.tend("t", "Custom templates win over built-in ones")
        self.assertIn("Custom line 2026-12-10",
                      self.file("til/2026-12-10-custom-templates-win-over-built-in-ones.md"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
