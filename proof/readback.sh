#!/usr/bin/env bash
# Independent read-back of the demo's notes folder after the recorded run.
# Uses only grep, awk, sed and git: no code shared with tend. Prints one TSV row per check:
#   name <TAB> expected <TAB> measured <TAB> PASS|FAIL
# Expected values are fixed here, before the run (see git history of this file).
set -u
N="${1:?usage: readback.sh <notes-dir>}"
cd "$N" || exit 2
fails=0

row() {  # name expected measured
  local v=PASS
  [ "$2" = "$3" ] || { v=FAIL; fails=$((fails + 1)); }
  printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$v"
}
count() { grep -cF -- "$1" "$2" 2>/dev/null || true; }
section() {  # file heading-prefix -> body lines of that ## section
  awk -v h="## $2" 'index($0, h) == 1 {on = 1; next} /^## / {on = 0} on' "$1"
}

THU=daily/2026-12-10.md
FRI=daily/2026-12-11.md
TRK=shared/search-revamp.md

row "Thu Top 3: done items" "2" "$(section $THU 'Top 3' | grep -c '^- \[x\]')"
row "Thu Top 3: open item" "- [ ] Draft garden-planner M2 plan" "$(section $THU 'Top 3' | grep '^- \[ \]')"
row "Thu: routed meeting item in Also" "1" "$(count '- [ ] Write ranking-weights proposal (from Design sync, due Fri)' $THU)"
row "Thu: captured item checked off" "1" "$(count '- [x] Ask Lee for staging DB quota' $THU)"
row "Thu Log: 14:32 line" "1" "$(count '- 14:32 — Root cause: tests share one cart id across workers' $THU)"
row "Thu Log: promotion recorded" "1" "$(grep -c 'promoted "Clean up old feature flags"' $THU)"
row "Thu: the ↻3 item left the daily" "0" "$(grep -c '^- \[ \] Clean up old feature flags' $THU)"
row "Promoted project brief: next action" "- Delete the flags nobody reads" "$(section projects/clean-up-old-feature-flags/brief.md 'Next action' | grep '^- ')"
row "garden-planner: Thu log entry fields" "3" "$(section projects/garden-planner/log.md 2026-12-10 | grep -cE '^- (Did|Learned|Next): .+')"
row "garden-planner brief: next action" "- Order 6 tomato starts before the 15th" "$(section projects/garden-planner/brief.md 'Next action' | grep '^- ')"
row "search-revamp log: Learned line from tend ." "1" "$(section projects/search-revamp/log.md 2026-12-10 | grep -c 'Learned: v2 wins on long-tail queries')"
row "home-network archived" "yes" "$( [ -d projects/_archive/home-network ] && [ ! -e projects/home-network ] && echo yes || echo no)"
row "Tracker: task rows" "4" "$(section $TRK 'This week' | grep -v '^| Task |' | grep -c '^| [A-Z]')"
row "Tracker: decisions logged" "8" "$(section $TRK 'Decisions' | grep -cE '^- [0-9]{4}-')"
row "Tracker: decision by Lee" "1" "$(count '- 2026-12-10 — Staging DB: 50 GB — Lee — fits budget' $TRK)"
row "Tracker: nothing left #blocked" "0" "$(section $TRK 'Blocked' | grep -c '#blocked')"
row "Tracker: header after review" "Health: 🟢 green" "$(sed -n 2p $TRK | grep -o 'Health: .*')"
row "Tracker: last updated" "2026-12-11" "$(sed -n 2p $TRK | grep -oE 'Last updated: [0-9-]+' | awk '{print $3}')"
row "Meetings closed" "2" "$(grep -l '^Closed: 2026-12-1' meetings/*.md | wc -l | tr -d ' ')"
row "TILs on disk" "9" "$(ls til/*.md | wc -l | tr -d ' ')"
row "TIL from the title nudge" "1" "$(ls til/ | grep -c '^2026-12-10-partial-indexes-skip-rows-that-fail-the-where-clause.md$')"
row "Scheduled for Mon" "- [ ] 2026-12-14 — Email Priya about Q1 budget" "$(grep '2026-12-14' daily/scheduled.md)"
row "Fri: review item checked" "1" "$(count "- [x] Review Ana's PR #412" $FRI)"
row "Fri: Priya 1:1 item routed" "1" "$(count '- [ ] Send Priya the hiring rubric (from Priya 1:1, due Mon)' $FRI)"
row "Fri Log: review summary" "1" "$(grep -c '^- 16:30 — weekly review: ' $FRI)"
row "git: commits made by tend" "18" "$(git log --format=%s | grep -c '^tend ')"
row "git: working tree clean" "0" "$(git status --porcelain | wc -l | tr -d ' ')"
echo "readback: $fails failed"
exit $(( fails > 0 ))
