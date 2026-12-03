#!/usr/bin/env python3
"""Make a GitHub check required before merging to a repo's default branch.

  require-check.py <owner/repo> <check name>           show the change, write nothing
  require-check.py <owner/repo> <check name> --apply   make it

Edits the active ruleset that covers the default branch, or creates one. Refuses a
check that has never passed: requiring a name GitHub doesn't report blocks every PR.
"""
import argparse
import copy
import fnmatch
import json
import subprocess
import sys


def gh(*args, body=None):
    cmd = ["gh", "api", *args] + (["--input", "-"] if body is not None else [])
    r = subprocess.run(cmd, input=None if body is None else json.dumps(body),
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"gh api {args[0]} failed: {r.stderr.strip() or r.stdout.strip()}")
    return json.loads(r.stdout)


def covers(ruleset, branch):
    """True when an active branch ruleset applies to the default branch."""
    if ruleset.get("target") != "branch" or ruleset.get("enforcement") != "active":
        return False
    ref = ruleset.get("conditions", {}).get("ref_name", {})

    def hit(patterns):
        return any(p in ("~ALL", "~DEFAULT_BRANCH") or fnmatch.fnmatchcase(f"refs/heads/{branch}", p)
                   for p in patterns)
    return hit(ref.get("include", [])) and not hit(ref.get("exclude", []))


def status_rule(ruleset):
    return next((r for r in ruleset["rules"] if r["type"] == "required_status_checks"), None)


def is_required(ruleset, name):
    rule = status_rule(ruleset)
    return bool(rule) and any(c["context"] == name for c in rule["parameters"]["required_status_checks"])


def with_check(ruleset, name, app_id):
    """The ruleset to send: ruleset plus the check. None starts a new one."""
    if ruleset is None:
        ruleset = {"name": "Protect main", "target": "branch", "enforcement": "active",
                   "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
                   "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}]}
    keep = ("name", "target", "enforcement", "bypass_actors", "conditions", "rules")
    out = copy.deepcopy({k: ruleset[k] for k in keep if k in ruleset})
    rule = status_rule(out)
    if rule is None:
        rule = {"type": "required_status_checks",
                "parameters": {"strict_required_status_checks_policy": False, "required_status_checks": []}}
        out["rules"].append(rule)
    if not is_required(out, name):
        rule["parameters"]["required_status_checks"].append({"context": name, "integration_id": app_id})
    return out


def passing_app(repo, branch, name):
    """The id of the app whose check of this name passed on the branch or an open PR."""
    prs = gh(f"repos/{repo}/pulls?state=open&per_page=30")
    for sha in [branch] + [p["head"]["sha"] for p in prs]:
        runs = gh(f"repos/{repo}/commits/{sha}/check-runs", "--method", "GET", "-f", f"check_name={name}")
        for run in runs["check_runs"]:
            if run["conclusion"] == "success":
                return run["app"]["id"]
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("check")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    branch = gh(f"repos/{a.repo}")["default_branch"]
    listed = gh(f"repos/{a.repo}/rulesets?includes_parents=false&per_page=100")
    found = [r for r in (gh(f"repos/{a.repo}/rulesets/{x['id']}") for x in listed) if covers(r, branch)]
    if any(is_required(r, a.check) for r in found):
        print(f"{a.check} is already required on {a.repo} {branch}")
        return
    app_id = passing_app(a.repo, branch, a.check)
    if app_id is None:
        sys.exit(f"No passing check named '{a.check}' on {branch} or an open PR in {a.repo}. "
                 "Requiring it would block every PR.")

    target = next((r for r in found if status_rule(r)), found[0] if found else None)
    body = with_check(target, a.check, app_id)
    where = f"ruleset '{target['name']}'" if target else "a new ruleset 'Protect main'"
    print(f"{a.repo} {branch}: require '{a.check}' through {where}")
    print("rules after: " + ", ".join(r["type"] for r in body["rules"]))
    if not a.apply:
        print("nothing written; add --apply to make the change")
        return
    if target:
        gh(f"repos/{a.repo}/rulesets/{target['id']}", "--method", "PUT", body=body)
    else:
        gh(f"repos/{a.repo}/rulesets", "--method", "POST", body=body)
    print("done")


if __name__ == "__main__":
    main()
