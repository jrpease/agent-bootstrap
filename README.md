# agent-bootstrap

Most agent configs are a pile of rules that contradict each other by month three.
This one is a build system: the instructions, skills, and agent definitions live
once in `shared/`, and a single command projects them into every coding agent on
the machine — Claude Code gets `CLAUDE.md` and `.md` agents, Codex gets
`AGENTS.md` and `.toml` roles. Edit the source, run `./setup.sh config`, and both
agents change together. They cannot drift, because there is only one copy.

It is macOS-only and opinionated on purpose. Take the whole thing, or take the
`shared/` directory and leave the rest.

```bash
git clone https://github.com/jrpease/agent-bootstrap.git ~/Dev/agent-bootstrap
cd ~/Dev/agent-bootstrap && ./setup.sh --list   # look before you run
```

## What's worth stealing

**`shared/instructions/core.md`** is the centerpiece — the operating loop
(Understand → Build → Verify), when to stop and ask, when to just decide, and
the rule that keeps the rest honest: *verification is part of implementation;
code written is not work done.* If you read one file, read that one.

**`shared/agents/`** — four subagents (`scout`, `critic`, `implementer`,
`design-critic`) and, in the README beside them, the routing logic that decides
which one gets the work. The rule that made them useful: dispatch on tedium, not
on difficulty. If describing the change costs less than making it, delegate.

**`shared/skills/`** — the design skills are the deep end.
`studio-design` (18k words) and `product-design` (14k) are methodology, not tips:
build three heroes and kill two, judge the result against named real-world work
rather than your own brief, and prove the thing runs before calling it done.
`product-design/reference/canon/` holds measurements harvested from real
products — type contrast, spacing steps, component reuse ratios — so "make it
good" has numbers behind it.

**`lib/`** — thirteen ordered, idempotent setup steps, each one a file. Re-running
is safe. Read "Before you run it" below before the first run.

## How the projection works

```
shared/instructions/core.md  ──┬─→  claude/CLAUDE.md      → symlinked into each account
                               └─→  $CODEX_HOME/AGENTS.md
shared/skills/<name>/        ──┬─→  ~/.claude*/skills/<name>
                               └─→  ~/.agents/skills/<name>
shared/agents/<name>.md      ──┬─→  claude/agents/<name>.md   (+ model, tools)
                               └─→  $CODEX_HOME/agents/<name>.toml
```

`core.md` carries named slots — `{{> block-name }}` — filled from each agent's
`instructions/addendum.md`. A block absent from an agent leaves its slot empty.
That is how a rule stays Claude-only without a second copy of the whole file.

**Skill and agent bodies must stay variable-free.** Skills are symlinked, so
nothing substitutes between `shared/` and what the agent reads — a placeholder
would ship as literal text.

## Running it

```bash
./setup.sh                   # everything, in order
./setup.sh --list            # the steps, and what each one does
./setup.sh config            # run one
./setup.sh --from config     # that step and everything after
```

| Step | Purpose |
|------|---------|
| `deps` | Homebrew, Oh My Zsh, Node, uv, bun, Claude CLI, Codex CLI, gh, lastpass-cli, ffmpeg |
| `accounts` | Named Claude accounts and Codex homes, aliases, the default |
| `desktop-app` | Point the Dock-launched Claude app at the default account |
| `config` | Generate `CLAUDE.md`, per-account `settings.json`, Codex `AGENTS.md` and roles |
| `memory` | One shared memory store per project, across accounts |
| `skills` | Marketplaces, plugins, vendored skills, `npx skills` sources |
| `git` | git identity, GitHub auth, optional SSH key |
| `studio-gen` | The image/video CLI, plus ffmpeg |
| `blender` | Install the official Blender MCP server (pinned) and its Blender add-on |
| `video` | The video-production toolchain: `ffmpeg-full`, Auto-Editor, parakeet-mlx, ffmpeg-normalize |
| `secrets` | Scaffold `~/.zshrc.local` and wire it into `~/.zshrc` |
| `mcp` | Register local MCP servers in every account |
| `verify` | Health-check summary |
| `health` | Schedule the weekly fleet-health drift check and the daily watch |

**Two scheduled checks.** `tools/fleet-health.sh` runs Mondays at 09:00 and checks this
machine's accounts for drift. `tools/watch.py` runs daily at 09:00 and checks what lives
elsewhere: every Vercel site the CLI can see that doesn't answer, sends visitors to the
Vercel login, or whose last production deploy failed, and open PRs in your own repos with failing checks, a conflict, changes
requested, or no activity for a week. Both are silent when clean; watch notifies only for
findings it hasn't seen before, and logs every one to `~/Library/Logs/claude-watch.log`.

`accounts` is the only interactive step, and it aborts when stdin isn't a
terminal — so a bare `./setup.sh` fails inside an agent session, on purpose.

## Before you run it

This provisions a machine. It installs Homebrew, `lastpass-cli`, `pinentry-mac`,
`ffmpeg`, `tomlkit` and global npm packages, appends managed blocks to `~/.zshrc`
and `~/.zprofile`, and symlinks config into `~/.claude*/`. Appends are
marker-based and idempotent, and existing real files are backed up to `.bak`
before being replaced.

Two steps reach past that. `blender` clones the Blender MCP server into
`~/.local/share/`, installs its add-on into Blender, and turns on Blender's *Allow
Online Access* preference, which the add-on needs to start. `health` writes and loads
two LaunchAgents in `~/Library/LaunchAgents/`. The daily one runs your `gh` and
`vercel` CLIs every morning, signed in as you, to read deploy and PR state. It changes nothing.

**Read this part if you already use Claude Code.** `config` *generates*
`~/.claude*/settings.json` rather than merging into it. Only `autoMode` carries
over from your existing file — your `hooks`, `env`, `model`, and your own
`permissions.allow` are replaced by mine. The original is copied to
`settings.json.bak` first, once, so nothing is lost, but the live file becomes
my config and not yours. Diff the two afterward and merge back what you want.
Two other steps also delete without prompting: `skills` prunes stale mirror
symlinks, and `memory` moves memory files between accounts.

Read `lib/` first. It's ~1,600 lines, and it is touching your `$HOME`.

Run one step at a time if you'd rather. `./setup.sh config` alone gets you the
instruction/skill projection, and that is the part most people actually want.
One caveat: if `~/.codex` already exists, `config` also does the Codex half,
which needs `tomlkit` — install it (`pip install tomlkit`) or run `deps` first.
With no `~/.codex`, it warns and skips. `verify` needs Python 3.11+ for
`tomllib`; Apple's system `python3` is 3.9, so use Homebrew's.

**`claude/settings.json` ships `"defaultMode": "auto"`** — Claude runs tools
without prompting you first. I want that; you may not. There is a deny-list
alongside it (`.env`, `secrets/**`, `*.pem`, `~/.ssh`, `~/.aws`, gh config), but a deny-list
is a floor, not a seatbelt. Change it to `"default"` before the `config` step if
you'd rather approve things yourself.

## What this expects, and what you'll want to change

**Multiple agent accounts.** The account plumbing exists because I run separate
Claude logins for personal and client work, each with its own config dir. If you
run one account, the `accounts` step still works — say one — but the
per-account machinery in `studio-gen` will feel like ceremony.

**`studio-gen` resolves API keys through LastPass.** It checks, in order: an
account-specific env var, that account's vault item, the shared env var, then a
shared vault item. `export GEMINI_API_KEY=...` is enough to use it with no vault
at all — LastPass is a rung on the ladder, not a requirement. `studio-gen models`
(`--json` for data) lists each route, what it accepts, and which capability it
currently leads on, from a dated champion table; it needs no key.

**The marketplaces in `claude/settings.json` are mine.** `throughline` and
`brainforge` are public and will install fine, but they're my tools and you
probably want your own list.

**There is no voice skill here.** `core.md` has a Voice section pointing at one,
and the section says plainly that it's inert until you supply it. The original
of this repo has a personal one built from a corpus of my own writing. That is
exactly the thing you cannot borrow — write your own, or delete the section.

## What's not here

This is a subset of a private repo. Left out: the voice skill, per-account
overlays naming real clients, and about 130,000 words of working notes that were
written to be read by me and no one else. Nothing load-bearing is missing, and
every step dry-runs clean, but I have not provisioned a fresh Mac from this
exact tree end to end — if a reference points somewhere that doesn't exist, that
is why. Open an issue and I'll fix it.

## License

MIT. Take it, fork it, strip it for parts.
