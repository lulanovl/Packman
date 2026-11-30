#!/usr/bin/env python3
"""sync_students.py — pull every student's private GitHub repo and stage their agent file
for the league platform, without ever showing students each other's code.

Setup (once):
  1. Each student creates a PRIVATE GitHub repo (their copy of pacman_league_kit) and adds
     you as a collaborator.
  2. Make sure `git` on this machine can clone those private repos without a prompt:
     an SSH key added to your GitHub account, or an HTTPS credential helper / token.
  3. Copy students.json.example to students.json in this folder and fill in name + repo URL
     for every student. students.json is gitignored — it is never pushed anywhere.

Usage:
  python sync_students.py              # clone new / pull existing repos, stage agent files
  python sync_students.py --dry-run    # just report what would happen

What it does, per student:
  * git clone (first time) or git pull (after) into instructor/private_repos/<name>/
  * finds their agent_*.py (anything but agent_template.py; first match if several)
  * copies it to ../Submission/<name>/agent_<name>.py — this is what submissions.py,
    arena.py "Load submissions" and the league pick up next.

Nothing else from a student's repo is copied or looked at.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDENTS_FILE = os.path.join(HERE, "students.json")
REPOS_DIR = os.path.join(HERE, "private_repos")
SUBMISSION = os.path.normpath(os.path.join(HERE, "..", "Submission"))


def clean_name(raw):
    n = re.sub(r"[^a-z0-9_]", "", raw.strip().lower().replace(" ", "_").replace("-", "_"))
    return n or "unknown"


def load_students():
    if not os.path.exists(STUDENTS_FILE):
        sys.exit(f"missing {STUDENTS_FILE}\n"
                 f"copy students.json.example to students.json and fill in each student's repo URL")
    with open(STUDENTS_FILE, encoding="utf-8") as f:
        return json.load(f)


def run_git(args, cwd=None):
    p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=120)
    return p.returncode == 0, (p.stdout + p.stderr).strip()


def sync_repo(name, repo, branch, dry_run):
    dest = os.path.join(REPOS_DIR, name)
    if os.path.isdir(os.path.join(dest, ".git")):
        if dry_run:
            return True, "would pull"
        ok, out = run_git(["fetch", "origin", branch], cwd=dest)
        if not ok:
            return False, out
        ok, out = run_git(["reset", "--hard", f"origin/{branch}"], cwd=dest)
        return ok, out
    if dry_run:
        return True, "would clone"
    os.makedirs(REPOS_DIR, exist_ok=True)
    ok, out = run_git(["clone", "--branch", branch, "--single-branch", repo, dest])
    return ok, out


def find_agent(repo_dir):
    candidates = [p for p in glob.glob(os.path.join(repo_dir, "**", "agent_*.py"), recursive=True)
                  if os.path.basename(p).lower() != "agent_template.py"
                  and ".git" not in p.split(os.sep)]
    return sorted(candidates)[0] if candidates else None


def stage_agent(name, src_path, dry_run):
    dest_dir = os.path.join(SUBMISSION, name)
    dest = os.path.join(dest_dir, f"agent_{name}.py")
    if dry_run:
        return dest
    os.makedirs(dest_dir, exist_ok=True)
    shutil.copy(src_path, dest)
    return dest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    students = load_students()
    print(f"{len(students)} students in {STUDENTS_FILE}")
    problems = []
    for s in students:
        name = clean_name(s["name"])
        repo, branch = s["repo"], s.get("branch", "main")
        ok, out = sync_repo(name, repo, branch, args.dry_run)
        if not ok:
            problems.append(name)
            print(f"[FAIL] {name}: could not sync {repo}\n       {out}")
            continue
        if args.dry_run:
            print(f"[ OK ] {name}: {out}")
            continue
        agent = find_agent(os.path.join(REPOS_DIR, name))
        if agent is None:
            problems.append(name)
            print(f"[FAIL] {name}: no agent_*.py found in {repo}")
            continue
        dest = stage_agent(name, agent, args.dry_run)
        print(f"[ OK ] {name}: {os.path.relpath(agent, os.path.join(REPOS_DIR, name))} -> {os.path.relpath(dest, SUBMISSION)}")

    if problems:
        print(f"\n{len(problems)} student(s) need attention: {', '.join(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
