"""Unit tests for setup-ci's require-check.py. No network: only the ruleset editing."""
import copy
import importlib.util
import os
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location(
    "require_check", os.path.join(REPO, "shared", "skills", "setup-ci", "require-check.py"))
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


def ruleset(*rules, include=("~DEFAULT_BRANCH",), exclude=(), **extra):
    return {"id": 7, "name": "Protect main", "target": "branch", "enforcement": "active",
            "conditions": {"ref_name": {"include": list(include), "exclude": list(exclude)}},
            "bypass_actors": [{"actor_id": 1}], "rules": list(rules), **extra}


def checks(*names, strict=True):
    return {"type": "required_status_checks", "parameters": {
        "strict_required_status_checks_policy": strict,
        "required_status_checks": [{"context": n, "integration_id": 1} for n in names]}}


class WithCheck(unittest.TestCase):
    def test_adds_a_rule_and_keeps_the_others(self):
        before = ruleset({"type": "deletion"}, {"type": "non_fast_forward"})
        original = copy.deepcopy(before)
        out = rc.with_check(before, "ci / check", 15368)
        self.assertEqual([r["type"] for r in out["rules"]],
                         ["deletion", "non_fast_forward", "required_status_checks"])
        self.assertEqual(rc.status_rule(out)["parameters"]["required_status_checks"],
                         [{"context": "ci / check", "integration_id": 15368}])
        self.assertEqual(out["bypass_actors"], [{"actor_id": 1}])
        self.assertNotIn("id", out)             # the API rejects read-only fields
        self.assertEqual(before, original)      # the input isn't edited in place

    def test_keeps_checks_already_there(self):
        out = rc.with_check(ruleset(checks("checks")), "ci / check", 15368)
        params = rc.status_rule(out)["parameters"]
        self.assertEqual([c["context"] for c in params["required_status_checks"]], ["checks", "ci / check"])
        self.assertTrue(params["strict_required_status_checks_policy"])

    def test_twice_changes_nothing(self):
        once = rc.with_check(ruleset(checks("checks")), "ci / check", 15368)
        self.assertEqual(rc.with_check(once, "ci / check", 15368), once)
        self.assertTrue(rc.is_required(once, "ci / check"))

    def test_no_ruleset_makes_one(self):
        out = rc.with_check(None, "ci / check", 15368)
        self.assertEqual([r["type"] for r in out["rules"]],
                         ["deletion", "non_fast_forward", "required_status_checks"])
        self.assertTrue(rc.covers(out, "main"))


class Covers(unittest.TestCase):
    def test_only_active_branch_rulesets_on_the_default_branch(self):
        self.assertTrue(rc.covers(ruleset(include=["refs/heads/main"]), "main"))
        self.assertTrue(rc.covers(ruleset(include=["refs/heads/*"]), "main"))
        self.assertFalse(rc.covers(ruleset(include=["refs/heads/*"], exclude=["refs/heads/ma*"]), "main"))
        self.assertFalse(rc.covers(ruleset(include=["refs/heads/dev"]), "main"))
        self.assertFalse(rc.covers(ruleset(include=["~ALL"], exclude=["refs/heads/main"]), "main"))
        self.assertFalse(rc.covers(ruleset(enforcement="disabled"), "main"))
        self.assertFalse(rc.covers(ruleset(target="tag"), "main"))


if __name__ == "__main__":
    unittest.main()
