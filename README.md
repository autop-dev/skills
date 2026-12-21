# Autop skills

Agent Skills for Autop: file issues, epics and notes that Autop can pick up,
from your own coding agent.

Part of [Autop](https://github.com/autop-dev/autop), the Development Autopilot.
**New here? Start at the [main repository](https://github.com/autop-dev/autop)** for
what Autop does, the architecture and how to get a first run.

- Ideas, missing workflows and setup problems: [tell us here](https://github.com/autop-dev/autop/issues/new/choose). A short description is enough.
- Security reports: see [SECURITY.md](SECURITY.md). Please do not open a public issue.
- Licence: [Apache-2.0](LICENSE).

These skills run in the agent you already use (Claude Code, Codex, Hermes, OpenClaw, or any
host that reads the open Agent Skills layout) and never need Autop's own
credentials: every GitHub write goes through your `gh` login.

| Skill | Use it when |
|---|---|
| [`autop-add-issue`](skills/autop-add-issue/SKILL.md) | you want to add a task, story or epic to an Autop project. Runs the intake survey, writes specs that follow the project's delivery posture, drives spec-kit in the control repo, and files short issue briefs linking to the pinned spec with `autop issue add`, on the board as Todo, with native sub-issue and blocked-by links. The console's "Plan work" chat does the same without a local agent |
| [`autop-note`](skills/autop-note/SKILL.md) | you want to jot down an idea from a phone without specifying it. Files your words as one plain issue labelled `idea`, which Autop never picks, lists open notes, and hands a note to `autop-add-issue` when it is time to specify it |
| [`autop-setup-project`](skills/autop-setup-project/SKILL.md) | you are connecting an organisation, repos or a machine to Autop. Checks what exists, prepares `AGENTS.md`, the control repo and labels, hands over the console-side steps, then hands over to `autop-onboard-project` for the project profile; the console's "Set up" conversation is the no-local-agent counterpart |
| [`autop-onboard-project`](skills/autop-onboard-project/SKILL.md) | you want Autop and your team to share how a repository is released and its delivery posture: branches, CI/CD, deploy targets, environments, third-party services. Discovers read-only, asks what it cannot infer, writes `profile/<repo>.md` to the control repo through a PR |
| [`autop-status`](skills/autop-status/SKILL.md) | you want to know what Autop is working on, why an issue is stuck, or what needs a human. Read-only; explains audit findings |
| `speckit-*` | the seven [GitHub spec-kit](https://github.com/github/spec-kit) authoring skills (`specify`, `clarify`, `plan`, `tasks`, `analyze`, `checklist`, `constitution`) that `autop-add-issue` drives, vendored authoring instructions; the control repo still needs spec-kit's `.specify/` scripts and templates |

## Install

With Autop (requires Git):

```sh
autop skills install
autop skills install --ref <tag-or-commit>  # pin a revision
autop skills list                         # installed managed skills
```

This clones or fast-forward-updates this repository at `~/.autop/skills` and
copies skills to `~/.claude/skills/` and `~/.agents/skills/`. Only copies with
the `.autop-bundled` marker are refreshed; unmarked directories are preserved.
A marked legacy `add-autop-issue` copy is removed during installation.

With the [skills CLI](https://github.com/vercel-labs/skills):

```sh
npx skills add autop-dev/skills
```

By hand, for Claude Code and for Codex and other hosts that read the portable
directory:

```sh
mkdir -p ~/.autop ~/.claude/skills ~/.agents/skills
git clone https://github.com/autop-dev/skills ~/.autop/skills
ln -s ~/.autop/skills/skills/* ~/.claude/skills/
ln -s ~/.autop/skills/skills/* ~/.agents/skills/
```

OpenClaw reads `~/.agents/skills/` itself, so `autop skills install` is
enough. Hermes reads it once it is listed in `~/.hermes/config.yaml`:

```yaml
skills:
  external_dirs:
    - ~/.agents/skills
```

The `autop` command (`curl -fsSL https://autop.dev/install.sh | sh`) is needed
by `autop-add-issue` and `autop-status`; `gh` with the `project` scope
(`gh auth refresh -s project`) is needed by every skill but `autop-note`,
which needs only a `gh` login.

## From a messenger

With Hermes or OpenClaw on a machine that is always on, the same skills
answer in Telegram and the other chat apps those agents connect: note an
idea, ask what Autop is doing, or specify and file work from a phone. Setup,
what works well on a small screen, and the access rules to set first:
[docs/messenger.md](docs/messenger.md).

## Filing work from the console

Without a CLI or coding agent, or when several people are discussing the
work, open the project's page in the console at
[app.autop.dev](https://app.autop.dev) and use **Plan work**. The chat follows
the same rules as `autop-add-issue` and files the same issues through Autop's
plane; nothing needs installing.

## Layout

```text
skills/<name>/SKILL.md        one skill per directory, frontmatter name = directory
skills/<name>/templates/      files the skill reads
skills/<name>/references/     pages the skill reads when a step points at them
docs/                         guides for people, not loaded by any skill
templates/control-repo/       control-repository scaffold, listed with sha256 in manifest.json
```

## Control repository scaffold

`templates/control-repo/` is what the Autop console's "Set up" chat writes
into a customer's control repository: spec-kit's `.specify/` scripts and
templates, copied byte-identical from `autop-dev/control` at the commit named
in `manifest.json`, a generic `specs/README.md`, and the `AGENTS.md.tmpl` and
`.specify/memory/constitution.md.tmpl` templates the setup agent fills (the
`.tmpl` suffix is dropped in the customer's repository). The plane pins one
commit of this repository and copies each `copy` file after checking its hash,
so nothing is installed at job time. `manifest.json` lists every other file in
the directory with its `sha256` and `mode` (`copy` or `template`); a template
may use only `{{org}}`, `{{board_url}}`, `{{control_repo}}`, `{{repos}}`,
`{{source_of_truth}}`, `{{invariants}}`, `{{review_focus}}` and `{{date}}`.
`.github/check.py` fails naming the path when a hash differs, a file is
unlisted or missing, or a template uses another placeholder. Change a file and
its manifest entry in the same commit; refresh the `.specify/` copies only
from control, updating `source.commit`.

## Contributing

Open an issue or a PR. Keep a skill's `description` as the trigger list a host
matches against, keep every GitHub write behind an explicit confirmation, and
never let a skill read, print or pass a token.

## Licence

Apache-2.0 (see `LICENSE`). The `speckit-*` skills are derived from GitHub's
spec-kit, MIT licensed; see `NOTICE`.
