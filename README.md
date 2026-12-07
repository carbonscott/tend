# tend

**Notes that sort themselves by how long they live.**

`tend` is a small command-line tool for five kinds of markdown notes. Each kind has one job,
and they feed each other instead of overlapping.

| Type | Folder | Lives for | Answers |
|---|---|---|---|
| Daily log | `daily/` | days | What's on my plate today? |
| Meeting note | `meetings/` | weeks | What was decided, and who does what? |
| Project brief + log | `projects/<name>/` | months | Why am I doing this, and what does done look like? |
| Shared tracker | `shared/` | the project's life | Where does everything stand, and who owns it? |
| TIL | `til/` | forever | What did I learn? |

Short-lived notes feed long-lived ones: meeting action items flow into dailies and team
trackers, dailies grow into projects, and surprises become TILs.

- **Mockup:** https://carbonscott.github.io/tend/mockup/
- **End-to-end proof:** https://carbonscott.github.io/tend/proof/

## Install

`tend` is one Python file with no dependencies (Python 3.8 or newer).

```sh
install -m 755 tend ~/.local/bin/
tend init ~/notes                      # creates the folders and templates, or adopts yours
echo 'eval "$(tend shell bash)"' >> ~/.bashrc   # optional one-letter shortcuts (zsh: tend shell zsh)
```

## Commands

| Command | What it does |
|---|---|
| `tend` | Today at a glance: Top 3, each project's next action, what's waiting on you, an old TIL |
| `tend d` | Opens today's daily and carries yesterday's unfinished items forward, counting moves (↻1, ↻2…). At ↻3 you decide: promote, schedule, keep or drop |
| `tend + "…"` | Adds a task to today's daily (`--top` for Top 3) |
| `tend . "…"` | Logs a timestamped line. With `-p project`, `learned:`, `stuck:` or `next:` files it under that heading in the project log |
| `tend ls` · `tend x 2 8` | Lists today's items with numbers · checks them off (`-u` unchecks) |
| `tend t "…"` | New TIL. Titles that read like topics get a nudge to write a claim. `tend t` lists them; `--harvest` turns Learned lines from project logs into TILs |
| `tend m "…"` | New meeting note (`-p project` links it; attendees carry over from the last one with that name). `--close` routes its action items: yours to your daily, others' to the team tracker, ownerless ones to Blocked |
| `tend p [name]` | Lists projects with next action, last log and staleness. Opens or starts one (`--new`, `--log`, `--archive`) |
| `tend l <project>` | Writes today's log entry with prompts (or `--did --learned --stuck --next`). Next becomes the brief's Next action |
| `tend promote N` | Turns daily item N into a project |
| `tend s [name]` | Shows a team tracker. `--health green\|yellow\|red`, `--owner`, `--copy` for a chat-ready summary |
| `tend decide <project> "…"` | Adds to the decisions log (`--by`, `--why`) and unblocks the item it settles |
| `tend w` | Guided weekly review: dailies, meetings, projects, trackers, TILs |
| `tend f "…"` | Searches every note (`--til`, `--decisions`, `--since 30d`, `-i` picker with fzf) |
| `tend init` · `tend shell bash` · `tend doctor` | Setup, shortcuts, checks |

**Even shorter.** With shortcuts on, drop the `tend`: `d`, `t "…"`, `m "…"`, `p`, `l`, `s`, `f`.
tend skips any name your shell already uses: on Linux `w` is a system command, so the review stays `tend w`.

Long names work too, if you prefer them in scripts: `tend daily`, `til`, `meeting`, `project`, `log`,
`shared`, `week`, `find`.

## Config

`~/.config/tend/config.toml` (or `$TEND_CONFIG`):

```toml
dir          = "~/notes"
editor       = "nvim"
review_day   = "friday"
carry_limit  = 3        # ↻ count that forces a decision
stale_after  = "21d"    # no log entry this long = stale
autocommit   = false    # git commit after every change
me           = ["me"]   # owner names that mean you in meeting action items
```

Templates live in `templates/` inside your notes folder; edit them freely. `tend doctor`
checks that the headings tend relies on are still there.

Everything is plain markdown. tend keeps one small file of its own, `.tend/state.json`
(items you chose to keep today, Learned lines already turned into TILs).

## Tests and demo

```sh
python3 tests/run.py                  # 52 end-to-end checks against the real executable
python3 demo/seed.py /tmp/demo-notes  # the mockup's story as real files
```

`TEND_TODAY=2026-12-10` and `TEND_NOW=09:02` pin the clock, which the tests and demo use.

## License

MIT
