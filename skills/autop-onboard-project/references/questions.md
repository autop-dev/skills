# Steps 2 and 3: the questions, the refusal rule, the AGENTS.md section, re-runs

## How to ask

One question per message; wait for the answer before the next. Each
question names the fact, shows the proposed default and, where the evidence
offers more than one value, numbered choices with "other" last:

```text
Release branch: the branch whose head is what production runs.
Default: main (profile), checkout: main
  1. main   2. production   3. other (type the name)
Enter or "yes" keeps the default; a number or a name changes it.
```

- **The default** is the stored profile's value on a re-run, otherwise the
  evidence table's proposed default, otherwise none (the question then has
  no default and needs an answer, or "none" where the key is optional).
- **Stated, not asked.** When the evidence settles a fact beyond doubt,
  state it in one line and move on: "Release and develop branch: `main`
  (the only branch), model `trunk`, releases tagged `v*` (or: no release
  tags). Say *change* to correct it." Every value it fills is named. Settled
  means: one long-lived branch (questions 1–3); the files of exactly one CI
  system (question 4, with its files); a stored value the checkout agrees
  with. Anything else is asked.
- **The answer wins over the evidence.** Record what the person says, even
  when the checkout suggests otherwise; never argue. Outside the three
  `posture` keys, a value outside an enumeration is recorded as `other` and
  the person's words go into the matching prose section. For
  `posture.mode`, `posture.data_changes` and `posture.rollout`, accept only
  the listed enumeration word or its number and re-ask until one is given;
  never record `other`. The person's own posture words go only in
  `## Change posture` as question 10's guidance.
- **A list is one question.** Questions 6 to 8 each show every entry the
  evidence (or the stored profile) gives, numbered, with its proposed
  values, and take one answer for the whole list: Enter or "yes" keeps it;
  a number with a field and a value corrects that entry (`1 trigger tag`);
  `drop 1` drops it; `add` with the fields adds one (`add Sentry errors`).
  Several changes go in one answer, comma-separated. Only a required field
  an answer leaves out is asked after it. There is no per-entry question
  and no separate "another?" question, so a repository with one CI
  workflow and one deploy manifest is asked at most ten questions
  (1–3 and 5–11; question 4 is stated) when the defaults are kept (SC-001).
- Every answer passes the refusal rule below before it is kept.

## The questions, in order

| # | Question | Default rule | Choices | Key |
|---|---|---|---|---|
| — | Default branch | `gh repo view` (stated, never asked) | — | `branches.default` |
| 1 | Release branch: what production runs | the evidence table's proposal (the model rule in [discovery.md](discovery.md) "Branches") | the long-lived branches from `git ls-remote --heads` | `branches.release` |
| 2 | Develop branch: where feature work integrates | the evidence table's proposal (same rule) | the long-lived branches | `branches.develop` |
| 3 | Branching model, release-branch glob, tag glob | the model rule in [discovery.md](discovery.md) "Branches"; `"v*"` when `v*` tags exist | 1. trunk 2. git-flow 3. release-branches 4. other | `branches.model`, `branches.release_pattern` (only for release-branches, default `"release/*"`), `branches.tags` (only when releases are tagged) |
| 4 | CI system and its files | the system whose files were found, else `none` | 1. github-actions 2. gitlab-ci 3. jenkins 4. cloud-build 5. circleci 6. other 7. none | `ci.system`, `ci.config` (the files found; the person may add or drop paths; a system other than `none` with no file found → ask for the paths, required; left out for `none`) |
| 5 | Checks a pull request must pass | the job and required-check names from the evidence | the names, numbered; "all", numbers, or "none" | `ci.gates` (left out for none) |
| 6 | Deploy targets and environments, one list: each target's name, kind, config, trigger and each environment's name, branch it follows, public URL; correct, drop or add in the same answer | the evidence rows: kind from the manifest, trigger from the workflow; environment names from workflow `environment:` keys, branch the release branch for `production`, URL none, never guessed | kind: 1. firebase-hosting 2. cloud-run 3. compute-vm 4. kubernetes 5. docker-compose 6. serverless 7. static-site 8. app-store 9. package-registry 10. other; trigger: 1. push-to-release 2. tag 3. manual 4. other; the long-lived branches for an environment's branch | `deploy[]`: `name`, `kind`, `config`, `trigger` ("nothing is deployed" → `[]`); `environments[]`: `name`, `branch`, `url` (optional keys left out when unanswered) |
| 7 | Service hints, one list: keep, correct or drop each name and purpose, add a missing service with its purpose, in the same answer | the name and purpose from the evidence table | keep, a correction, `drop`, `add` | `services[]`: `name`, `purpose`, `evidence` (the package or key *name* that showed it; none for an added one) |
| 8 | Data stores, one list: keep, correct or drop each name, purpose and managing service, add a missing store, in the same answer | the evidence's name; purpose `primary store` for the first; `managed_by` none | keep, a correction, `drop`, `add` | `data_stores[]`: `name`, `purpose`, `managed_by` |
| 9 | Delivery posture mode: how cautiously should work be specified? | no default on a first run; the stored value on a re-run | 1. careful — established product, smallest safe changes 2. lean — unproven idea, thin first slice 3. fast — speed first, whole features at once | `posture.mode` |
| 10 | Delivery posture refinements and guidance, one list: data changes, rollout and the person's own guidance | defaults for the selected mode: careful → `additive`, `staged`; lean → `versioned`, `direct`; fast → `free`, `direct`; on a re-run the stored values and guidance | data changes: 1. additive 2. versioned 3. free; rollout: 1. staged 2. direct; guidance: free text | `posture.data_changes`, `posture.rollout`, `## Change posture` |
| 11 | Anything else to record (who deploys, release checklist, freeze windows)? | nothing; on a re-run the stored `## Notes` text is kept and an answer is appended below it | free text | `## Notes` |

On a re-run, Enter or "yes" at question 10 keeps the displayed stored data
changes, rollout and guidance defaults, and the stored guidance is written
back unchanged. Write "Nothing recorded." only when there is no stored
guidance default and the person gives no new guidance.

The skill writes the four factual prose sections and `## Change posture`
from the answers, one or two sentences each, in the person's terms; a section
with nothing to say carries "Nothing recorded.". The front matter keys follow the order of
[profile-format.md](profile-format.md); a key the person left unanswered
and the contract marks optional is left out, never written as `null`.

## The refusal rule

Question 10's free text guidance passes this rule before it is kept, just
like every other answer.

Before keeping any answer, free text included, refuse it when it would put
into the profile: a credential or a credential-looking string (what the
credential test of the filter in [discovery.md](discovery.md) "Existing
profile" withholds: the prefixes `gh[pousr]_`, `github_pat_`, `sk-`,
`xox[abprs]-`, `AKIA`, `AIza`, `eyJ`; a private key; a long mixed-case or
hex string, tested per `/`-separated part so a file path passes; a
password); a value
from an environment file or a `NAME=value` pair; a URL with user
information (`@` after `://`), a query string (`?`) or a fragment (`#`). A
`?` anywhere in a front matter value fails the skills repository's profile
check (`.github/check.py`, which CI runs on the example only; nothing checks
the control repository), so a question mark in a purpose is rephrased too.
Never repeat the refused value. Say this one line and ask the same
question again:

> That can't go in the profile: no credentials, no environment values, no
> URL with a user, a query string or a fragment. Give a name, or a public
> URL with a path at most.

Internal hostnames and addresses are never proposed as defaults; the
person may volunteer one.

## The `## Branches and delivery` section of AGENTS.md

At most ten lines, heading included, filled from the answers. One deploy
line per target, at most three; more targets → "see the profile". With
`ci.system: none` the CI line reads "CI: none."; with no deploy target the
deploy line reads "Deploy: nothing is deployed.".

```markdown
## Branches and delivery

- Release branch `<release>` (what production runs); develop branch `<develop>` (feature work integrates here); model `<model>`.
- CI: `<ci.system>` (`<ci.config>`); a pull request must pass <gates, or "the CI checks">.
- Deploy: `<name>` (`<kind>`), <trigger>.
- How this repository is delivered: [`profile/<repo>.md`](https://github.com/<AP_REPO>/blob/<AP default branch>/profile/<repo>.md) in the control repository `<AP_REPO>`; edit it there.
```

`AGENTS.md` absent → create it with this section only. A section with this
exact heading outside a code fence → replace it in place, from the heading
to the next `# ` or `## ` heading outside a code fence, or the end of the
file; a second such section is removed; nothing else in the file changes.
Otherwise append it at the end, after one blank line. The link resolves
once the control repository's pull request merges.

## Re-runs

- **Defaults** come from the stored profile through the filter in
  [discovery.md](discovery.md) "Existing profile"; a value it prints as
  `<withheld>` is never a default and is never written back: ask afresh.
- **Rewritten:** the front matter keys this contract names, including the
  three `posture` keys, the four factual prose sections and `## Change posture`,
  from the new answers. The stored posture values and `## Change posture` text
  are proposed as defaults through the same filter as other stored values.
  Unknown keys inside a
  `deploy`, `environments`, `services` or `data_stores` entry stay with the
  entry the person kept or corrected (renamed included); a dropped entry's
  keys go with it, named in the write list.
- **Kept verbatim:** the `## Notes` text, never edited (a new answer to
  question 11 is appended below it; a lone "Nothing recorded." gives way to
  it); front matter keys the contract does not name, after the known keys
  of their mapping. Step 3 copies both with one script that re-fetches the
  raw file (the first line of the Step 1 command, `gh api …` or `git show`,
  not the filter: a shell variable does not outlive its call), takes the
  YAML of the unknown keys and the Notes text from it, and writes the new
  file without printing it. When an open pull request's branch is updated
  (below), `git -C <checkout> fetch origin <branch>` runs as soon as the
  person chooses it, before any default is read, and again in Step 3
  before the script re-fetches; the stored file is the one on the fetched
  `origin/<branch>` (`git show` form:
  `p=$(git -C "$AP" show origin/<branch>:profile/<repo>.md) &&`), for the
  defaults as well as for Notes and unknown keys. The profile shown in
  Step 3 prints the Notes as "(kept verbatim, N lines)" and unknown keys
  as the filter prints them, so a value is never shown.
- **Which unknown keys are copied** is decided by the check below, run on
  the same raw file (`p` from the same first line, in the same call). It
  prints one `keep <path>` or `drop <path>` line per unknown key, never a
  value. `drop` means the key or a value under it fails the filter's
  credential test (the same `risky`), or a non-empty value sits under a
  key with a credential word in its name (a word, split at `_`, `-`, `.`
  and case changes, such as `password`, `passwd`, `pwd`, `secret`,
  `token`, `key`, `dsn`, `credentials`, `auth`, alone or after `api`,
  `access`, `secret`, `auth`, `client`, `signing` or `private`:
  `password`, `DB_PASSWORD`, `apiKey`, `deploy_token`): it is left out and
  named in the write list. A key the filter withholds only for a substring
  of its name (`monkey_tests` holds `KEY`) is `keep`: copied verbatim,
  still shown as `<withheld>`, and named in the write list as "kept, value
  not shown". The same check prints `stop change posture` or `stop notes`,
  never a line of either section, when the stored `## Change posture` or
  `## Notes` text fails the credential test (a `?` before a space or the end
  of a line is prose, not a query string). It runs once before the interview,
  right after the branch checks below, and again in Step 3 on the re-fetched
  file. On either `stop` line say that the named stored section holds a
  credential-looking string, never show it, write nothing, and stop; the
  person removes it from `profile/<repo>.md` by hand and runs again.

```sh
printf '%s\n' "$p" | python3 -E -c '
import sys; sys.path[:] = [x for x in sys.path if x not in ("", ".")]
import re, yaml
t = sys.stdin.read().replace("\r\n", "\n").split("\n")
d = yaml.safe_load("\n".join(t[1:t.index("---", 1)]))
KNOWN = {"": "profile repository updated branches ci deploy environments services data_stores posture", "branches": "default release develop model release_pattern tags",
    "ci": "system config gates", "deploy": "name kind config trigger", "environments": "name branch url", "services": "name purpose evidence",
    "data_stores": "name purpose managed_by", "posture": "mode data_changes rollout"}
CRED = re.compile("(api|access|secret|auth|client|signing|private)?(keys?|secrets?|tokens?|pass(words?|wd|phrase)?|pwd|dsn|credentials?|auth)")
def cred(k):
    return any(CRED.fullmatch(w.lower()) for w in re.findall("[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", str(k)))
def risky(s):
    return bool(re.search(r"://[^/\s]*@|://\S*#|\?|-----BEGIN|PRIVATE KEY|[A-Za-z_]\w*=\S|(^|[^A-Za-z0-9])(gh[pousr]_|github_pat_|sk-|xox[abprs]-|AKIA|AIza|eyJ)", s)) or any(
        len(r) >= 24 and re.search("[0-9]", r) and re.search("[a-z]", r) and re.search("[A-Z]", r) or len(r) >= 32 and re.fullmatch("[0-9A-Fa-f]+", r)
        for r in re.findall(r"[A-Za-z0-9+/=_-]+", s))
def bad(v, up=()):
    if id(v) in up: return False
    if isinstance(v, dict): return any(bad(k) or cred(k) and x not in (None, "", [], {}) or bad(x, up + (id(v),)) for k, x in v.items())
    if isinstance(v, list): return any(bad(x, up + (id(v),)) for x in v)
    return v is not None and risky(str(v))
def unknown(path, v, known):
    for k, x in v.items() if isinstance(v, dict) else ():
        if str(k) not in known.split(): print(("drop " if bad({k: x}) else "keep ") + path + ("<withheld>" if risky(str(k)) else str(k)))
unknown("", d, KNOWN[""])
for key in ("branches", "ci", "posture"): unknown(key + ".", d.get(key), KNOWN[key])
for key in ("deploy", "environments", "services", "data_stores"):
    for i, x in enumerate(d.get(key) if isinstance(d.get(key), list) else ()): unknown("%s[%d]." % (key, i), x, KNOWN[key])
b = t[t.index("---", 1) + 1:]
def section(name):
    if name not in b: return None
    start = b.index(name) + 1
    end = next((i for i in range(start, len(b)) if b[i].startswith("## ")), len(b))
    return "\n".join(b[start:end])
guidance = section("## Change posture")
notes = "\n".join(b[b.index("## Notes") + 1:]) if "## Notes" in b else None
if guidance is not None and risky(re.sub(r"\?(?!\S)", "", guidance)): print("stop change posture")
if notes is not None and risky(re.sub(r"\?(?!\S)", "", notes)): print("stop notes")'
```

- **`updated`** is set to today. A repository whose file would not change
  is left out of the write list and said so: the same `AGENTS.md` section,
  or a complete assembled profile, `updated` included, byte for byte the
  stored file. A stored `updated` from an
  earlier day is a change, so revisiting an otherwise unchanged profile
  writes it with today's date; nothing changes → nothing to write.
- A stored profile whose version is not `1` or whose front matter does not
  parse is never overwritten (Step 1 stops).
- An existing `## Branches and delivery` section in `AGENTS.md` is replaced
  in place.
- After Step 1 and before the interview, first run included, check each
  branch `onboard/profile-<repo>` and `onboard/agents-<repo>`:
  `git ls-remote --heads origin <branch>` and `gh pr list --repo
  <owner>/<name> --head <branch> --state open`. On `origin` with an open
  pull request → ask now: update that branch and its pull request
  (`git worktree add -B <branch> <tmp> origin/<branch>`, apply the new
  files, commit, push; no new pull request), or a new branch. On `origin`
  without an open pull request (merged or closed), or a new branch chosen
  → the first free name of `<branch>-2`, `<branch>-3`, …. Updating the
  branch fetches it at once (above), before the interview reads defaults.
  The write list then names the branch that will be used; nothing is asked
  after the yes.
  A local branch of that name with commits not on its base (`origin/<branch>`
  when it exists, else `origin/<default>`) → show its commits through the
  mask below (`git log --format='%h %s' <base>..<branch> | mask 1`) and
  ask, also before the interview, before `-B` resets it.
- A worktree left by an interrupted run, checked before the branches
  above: `git worktree list --porcelain` names it. Only a worktree on
  `onboard/profile-<repo>`, `onboard/agents-<repo>` or one of their `-2`,
  `-3`, … names is this skill's; any other is never touched. One with
  nothing in `git -C <path> status --porcelain` → `git worktree remove
  <path>` (never `--force`), then `git worktree prune`. One with
  uncommitted or untracked files → show its path and
  `git -C <path> status --short` through the mask below
  (`git -C <path> status --short | mask 0`) and ask, before the interview, whether
  to discard them. It is kept unless the answer is an explicit yes; only
  then `git worktree remove --force <path>`. A kept worktree's branch
  counts as taken: the run uses the next free name (above).

A commit subject or a file name can hold a credential, so neither is shown
raw. `mask` keeps each line's short hash (`mask 1`) or two-letter status
(`mask 0`) and prints the rest as `<withheld>` when it fails the credential
test of discovery.md (a known token prefix, a long mixed-case or hex string,
a private key, a `NAME=value` pair, a URL with user information, a query
string or a fragment); a file name outside letters, digits, spaces and
`_ . / @ + -` is withheld too, as in discovery.md "Opening files":

```sh
mask() { awk -v c="$1" 'function risky(v,   s, r) { if (v ~ /:\/\/[^\/ ]*@|:\/\/[^ ]*[?#]|-----BEGIN|PRIVATE KEY|[A-Za-z_][A-Za-z0-9_]*=[^ ]|(^|[^A-Za-z0-9])(gh[pousr]_|github_pat_|sk-|xox[abprs]-|AKIA|AIza|eyJ)/) return 1
  for (s = v; match(s, /[A-Za-z0-9+\/=_-]+/); s = substr(s, RSTART + RLENGTH)) { r = substr(s, RSTART, RLENGTH)
    if (length(r) >= 24 && r ~ /[0-9]/ && r ~ /[a-z]/ && r ~ /[A-Z]/ || length(r) >= 32 && r ~ /^[0-9A-Fa-f]+$/) return 1 }
  return 0 }
{ h = c ? substr($0, 1, index($0, " ")) : substr($0, 1, 3); t = substr($0, length(h) + 1)
  print h (risky(t) || !c && t !~ /^[A-Za-z0-9_.\/@+ -]+$/ ? "<withheld>" : t) }'; }
```
