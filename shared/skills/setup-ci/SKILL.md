---
name: setup-ci
description: Give a JavaScript or TypeScript repo its merge gate - one `check` script (lint with oxlint, types, tests, build), the shared GitHub workflow that runs it on every PR, and a rule that it must pass before merging. Use when a repo has no CI, when starting a new tool or project that will live on GitHub, or when the user says "set up CI", "add linting", "add oxlint", or "make checks required". Not for deploys, releases, or a check that is failing on an existing PR.
---

# Set up CI

One script, `check`, says whether the repo is good. Agents run it locally and the
shared workflow runs the same script on GitHub, so a local pass means a CI pass.

**Announce at start:** "Using setup-ci to give `<repo>` one `check` script and a gate that runs it."

The files this skill copies are next to it: `templates/oxlintrc.json`,
`templates/ci.yml`, `require-check.py`.

## Step 1: Read the repo

```bash
git status --short --branch; git remote -v
cat package.json; ls *lock* .github/workflows 2>/dev/null
git fetch --quiet; git for-each-ref --sort=-committerdate refs/remotes --format='%(refname:short) %(committerdate:relative)' | head -5
```

In a workspace, read each package's scripts too. Read every existing workflow in full.

Stop and say so when:

- **There's no `package.json`.** The gate is for JavaScript and TypeScript packages.
  When it's only in a subfolder, set up that folder and pass it as `working-directory`.
- **The lockfile is yarn's or bun's.** The shared workflow supports pnpm and npm.
- **Active work is on another branch, far ahead of the default one.** Linting code that's
  about to be replaced is wasted work and a merge conflict. Ask which branch to build on.
- **There are uncommitted changes you didn't make.** Never build on top of them.

Cut a feature branch before changing anything.

## Step 2: Compose `check`

Use the scripts the repo already has, in this order, cheapest first:

1. lint
2. types
3. tests
4. build
5. the repo's own validators (generated files up to date, manifests valid, …)

```json
"check": "oxlint --deny-warnings && turbo run type-check test build"
```

- **Read what each script does, not its name.** `"lint": "tsc --noEmit"` is the type check
  again, and `"lint": "echo nothing to lint"` is nothing. Say so, and don't run the same
  command twice.
- **Include what the old workflows ran.** A step in CI today that isn't in `check` is
  coverage lost, unless it needs a secret or a service. Those stay in their own workflow.
- **Leave out anything that deploys, publishes, or needs credentials.**
- **A `lint` script that can't run** (no config, or a command its framework dropped) gets
  replaced: point it at `oxlint --deny-warnings`.
- A script that exists but that no workflow runs is usually a forgotten test. Add it.

## Step 3: Add the linter

With a lockfile, add oxlint at an exact version and commit the lockfile change:

```bash
pnpm add -D --save-exact oxlint@1.96.0        # -w at the root of a workspace
npm install --save-dev --save-exact oxlint@1.96.0
```

pnpm repos also need a `packageManager` field in `package.json`, like `"pnpm@11.9.0"`. Use the
version the repo already runs (`pnpm --version` there), not the one in this example. The
shared workflow reads it, and fails without it.

With no lockfile and no dependencies, keep it that way and run
`npx -y oxlint@1.96.0 --deny-warnings` inside `check`. Dependencies with no lockfile are a
problem to fix first: commit one.

Copy `templates/oxlintrc.json` to `.oxlintrc.json` at the root. Add `"react"` to `plugins`
when the repo uses React. Add `ignorePatterns` only for generated or vendored code. If the
repo already has a working ESLint or Biome setup, ask whether to replace it.

The config turns on `correctness` only: rules for code that is wrong. Don't add stricter
categories here. On real repos they produce ten times the findings, mostly taste.

## Step 4: Handle what it finds

Read the code at every finding, then sort it into one of three piles.

- **The rule is wrong about this code.** Turn it off for those files only, with an
  `overrides` entry. The common one: "unused" functions that something outside the repo
  calls, like scripts pasted into Figma, snippets read as text, or files loaded by name.
  **Deleting those breaks the product and every test can still pass.** Before removing
  anything unused, search for its name as text, not only as an import. Deliberately empty
  or broken test fixtures go in `ignorePatterns`.
- **Can't change behaviour** (an import nothing uses, `...(x || {})` in an object): fix it in
  this PR.
- **Could change behaviour**: don't touch the code. Turn that rule off, and list each finding
  with its file and line for the user to decide. This covers React effect and hook rules, and
  some that look cosmetic:
  - `unicorn/prefer-string-starts-ends-with`: `/^a/.test(x)` is false when `x` is missing,
    while `x.startsWith` throws.
  - `unicorn/no-useless-spread`: `for (const x of [...list])` is safe when the loop changes
    `list`. Without the copy it isn't.

Never run a blanket `--fix`. For one rule you've put in the second pile, this is fine, then
read the diff: `oxlint -A all -D unicorn/no-useless-fallback-in-spread --fix`.
Never silence a finding without listing it. Then regenerate anything the repo builds from the
files you changed; its own validators will say what's stale.

`.oxlintrc.json` accepts comments. Say why a rule is off, next to the rule.

## Step 5: Add the workflow

Copy `templates/ci.yml` to `.github/workflows/ci.yml`. Set the branch under `push` if the
default isn't `main`. Inputs, when needed:

```yaml
    with:
      working-directory: packages/site   # default: the root
      node-version: '22'                 # default: 24
```

- **Pin a commit instead of `@main`** when the repo checks that its runs are pinned, or
  goes through a directory review that does:
  `gh api repos/jrpease/agent-bootstrap/commits/main --jq .sha`.
- **Remove only the old steps `check` now covers.** Keep visual tests, releases and deploys.
  When a release workflow repeats the same list, have it run `check` too.
- **Search the repo for the workflow's filename before editing it.** Tests and scripts sometimes
  read workflows. A test that only kept two workflows running the same list becomes one line:
  both run `check`.
- **If an old check is already required, leave its job alone in this PR.** A required check
  that stops reporting blocks every PR, this one included. See what's required with
  `gh pr checks <n> --required` on any open PR, or
  `gh api repos/<owner/repo>/rules/branches/<default>` when there is none. After Step 8, tell the user what's
  left: remove the old requirement in the repo's Settings → Rules, then drop the old job in
  a second PR. `require-check.py` only adds. Never edit a ruleset by hand with `gh api`.

## Step 6: Prove it in a fresh clone

This comes after the workflow change, because a repo's own tests can read its workflows. A
pass in your working folder proves little: `node_modules` is already there. Ask before the
first commit unless the user has already said to commit. Commit the setup by path, then:

```bash
dir="$(mktemp -d)"; git clone --quiet --branch "$(git branch --show-current)" "$PWD" "$dir/repo"
(cd "$dir/repo" && CI=1 pnpm install --frozen-lockfile && CI=1 pnpm run check)   # pnpm
(cd "$dir/repo" && npm ci && npm run check)                                      # npm
(cd "$dir/repo" && npm run check)                                                # no lockfile
```

Run the line that fits. Fix what fails in the real working folder, commit, and clone again.
Never fix it in the clone.

**An install that fails here would fail on GitHub**, however well it works locally. Fix it
in this PR. A common one: pnpm 11 ignores `onlyBuiltDependencies` and wants `allowBuilds`
in `pnpm-workspace.yaml`:

```yaml
allowBuilds:
  esbuild: true
```

## Step 7: Open the PR

Run `finish-branch` and open a PR. In the body: what `check` runs, what it found, what was
fixed, and which rules are off and why.

## Step 8: Make it required

Wait for the PR's check to pass, then read its real name. Don't guess it:

```bash
gh pr checks <n>
python3 <this skill's folder>/require-check.py <owner/repo> "<check name>"
```

That prints the change and writes nothing. **Show it to the user and ask.** It changes the
repo's settings, and from then on every PR needs this check. Open PRs that branched before
the workflow existed will need the default branch merged in. On a yes, run it again with
`--apply`, then once more without, which should say the check is already required.

## Report

What `check` runs · findings fixed, and findings left with file and line · the fresh-clone
result · the PR · whether the check is required yet.
