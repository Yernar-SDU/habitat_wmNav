#!/usr/bin/env bash
# Build, compile and check the manuscript in one step (PAPER_STYLE_RULES.md rule 15):
# draft_sections.md -> build_tex.py -> tectonic main.tex + supplementary.tex -> check_paper.py (rules 1-14, prose rules E1-E8)
#   bash docs/paper/latex/make_paper.sh              # always rebuild; exit 1 on a build error or any rule violation
#   bash docs/paper/latex/make_paper.sh --if-stale   # only when a source is newer than main.pdf
#   bash docs/paper/latex/make_paper.sh --stop-hook  # Claude Code Stop hook: hook JSON on stdin, rebuild if stale; a failure
#                                                    # blocks the stop once (exit 2, failures on stderr); stop_hook_active
#                                                    # lets the following stop through so the hook cannot loop
set -o pipefail
L="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; P="$(dirname "$L")"
TECTONIC="${TECTONIC:-$HOME/miniconda3/envs/tex/bin/tectonic}"
mode="${1:-}"

if [[ "$mode" == "--stop-hook" ]]; then
  active=$(python3 -c 'import json, sys; print(json.load(sys.stdin).get("stop_hook_active", False))' 2>/dev/null)
  [[ "$active" == "True" ]] && exit 0
fi
if [[ "$mode" == "--if-stale" || "$mode" == "--stop-hook" ]] && [[ -f "$L/main.pdf" ]]; then
  stale=$(find "$P/draft_sections.md" "$P/refs.bib" "$P/tables" "$L/build_tex.py" "$L/check_paper.py" "$L/check_prose.py" \
               "$L/figures" -type f -newer "$L/main.pdf" 2>/dev/null | head -1)
  [[ -z "$stale" ]] && exit 0
fi

run() {
  python3 "$L/build_tex.py" || { echo "build_tex.py failed"; return 1; }
  cd "$L" || return 1
  "$TECTONIC" --keep-logs main.tex > build.log 2>&1 || { echo "tectonic main.tex failed:"; tail -25 build.log; return 1; }
  "$TECTONIC" --keep-logs supplementary.tex > build_supp.log 2>&1 || { echo "tectonic supplementary.tex failed:"; tail -25 build_supp.log; return 1; }
  python3 "$L/check_paper.py"
}

if [[ "$mode" == "--stop-hook" ]]; then
  out=$(run 2>&1) && exit 0
  { echo "make_paper.sh: the rebuilt manuscript violates PAPER_STYLE_RULES.md (fix it or report why not):"
    echo "$out" | grep -E "^RESULT"; echo "$out" | grep -E "^FAIL|failed|^error" | head -30; } >&2
  exit 2
fi
run
