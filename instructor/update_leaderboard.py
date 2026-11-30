#!/usr/bin/env python3
"""update_leaderboard.py — one command to refresh the live student ladder.

Pipeline: pull every student's private repo -> verify + load passing agents ->
play every new/changed game on the TRAINING boards only (hidden league boards are
never in league_platform/boards/ during the term) -> rebuild the replay site data.

  python update_leaderboard.py             # sync, check, play, build site
  python update_leaderboard.py --no-sync   # skip pulling repos (use what's already staged)
  python update_leaderboard.py --no-play   # refresh the checker report and site without new games

Nothing is pushed to git here — review `git status` / `git diff --stat` in ../.. and
push yourself (or script that step once you're happy with it running unattended).
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLATFORM = os.path.normpath(os.path.join(HERE, "..", "league_platform"))


def run(cmd, cwd):
    print(f"\n$ {' '.join(cmd)}   (in {os.path.relpath(cwd)})")
    p = subprocess.run(cmd, cwd=cwd)
    if p.returncode != 0:
        sys.exit(f"step failed: {' '.join(cmd)} (exit {p.returncode})")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-sync", action="store_true", help="skip pulling student repos")
    ap.add_argument("--no-play", action="store_true", help="skip playing new games")
    args = ap.parse_args(argv)

    if not args.no_sync:
        run([sys.executable, "sync_students.py"], HERE)
    run([sys.executable, "submissions.py"], PLATFORM)
    if not args.no_play:
        run([sys.executable, "results.py", "play"], PLATFORM)
    run([sys.executable, "build_site.py"], PLATFORM)
    print("\ndone — review docs/data, then: git add -A && git commit -m 'update leaderboard' && git push")
    return 0


if __name__ == "__main__":
    sys.exit(main())
