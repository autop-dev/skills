"""Regression tests for check.py, run on a copy of the repository with an edited profile example or scaffold."""
from pathlib import Path
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

root = Path(__file__).resolve().parents[1]
EXAMPLE = 'skills/autop-onboard-project/references/example-profile.md'
SCAFFOLD = 'templates/control-repo'
REFERENCE_DIGESTS = {
    '415dfa6871c990d64701066d24b7260a6f2849e93def7fecb5d5f0d9e8c8bdcf',
    'bc486186a1a78cdf2a7675680aaaf60b410a840c6732393fcbccd2dd5ac24907',
    'a6368fc03511d3742b2af11f15248efaaccad8a7dea5e257f7be0756c4214a0b',
    '304e70674c6427fe873f55a86bf243faa96cd28a546ae65a176d3d36dc4c2e52',
    '32ed1e64fbc58ca5c03052f14cfa7085b2696b55f0a09cdca78289aa3cca6c8f',
    '54c5aee7536a923ba6a4530b274bfe41ed453fa6368db80fa95c38a07389d905',
}
README_LINKS = (
    '[main repository](https://github.com/autop-dev/autop)',
    '[tell us here](https://github.com/autop-dev/autop/issues/new/choose)',
    '[SECURITY.md](SECURITY.md)',
)


def run_check(extra='', edit=None, edit_root=None, git_failure=False):
    """Run check.py on a copy whose example front matter ends with the given YAML lines and whose
    scaffold directory has been passed to edit, when given."""
    with tempfile.TemporaryDirectory() as tmp:
        copied = Path(tmp)
        for name in ('skills', 'templates', '.github', 'docs'):
            shutil.copytree(root / name, copied / name, ignore=shutil.ignore_patterns('__pycache__'))
        for name in ('README.md', 'LICENSE', 'NOTICE', 'SECURITY.md', 'CONTRIBUTING.md', 'AGENTS.md'):
            shutil.copy2(root / name, copied / name)
        subprocess.run(['git', 'init', '-q'], cwd=copied, check=True)
        subprocess.run(['git', 'add', '.'], cwd=copied, check=True)
        example = Path(tmp) / EXAMPLE
        head, sep, body = example.read_text().partition('\n---\n')
        example.write_text(f'{head}\n{extra}{sep}{body}')
        if edit:
            edit(Path(tmp) / SCAFFOLD)
        if edit_root:
            edit_root(copied)
        env = None
        if git_failure:
            shim = copied / 'git-shim'
            shim.mkdir()
            git = shim / 'git'
            git.write_text('#!/bin/sh\nexit 23\n')
            git.chmod(0o755)
            env = os.environ.copy()
            env['PATH'] = f'{shim}{os.pathsep}{env["PATH"]}'
        return subprocess.run([sys.executable, str(Path(tmp) / '.github/check.py')],
                              capture_output=True, text=True, timeout=60, env=env)


def rehash(scaffold, rel, mode='template'):
    """List rel in the scaffold manifest with its current sha256, as an author adding a file would."""
    manifest = json.loads((scaffold / 'manifest.json').read_text())
    digest = hashlib.sha256((scaffold / rel).read_bytes()).hexdigest()
    manifest['files'][rel] = {'sha256': digest, 'mode': mode}
    (scaffold / 'manifest.json').write_text(json.dumps(manifest))


class CheckTest(unittest.TestCase):
    def test_readme_links_required(self):
        readme = (root / 'README.md').read_text()
        self.assertTrue(readme.startswith(
            '# Autop skills\n\n'
            'Agent Skills for Autop: file issues, epics and notes that Autop can pick up,\n'
            'from your own coding agent.\n\n'
        ))
        for link in README_LINKS:
            with self.subTest(link=link):
                self.assertIn(link, readme)

    def test_policy_files_required_and_notice_holder(self):
        self.assertEqual((root / 'SECURITY.md').read_text(), """# Security policy

Please report a suspected vulnerability privately:
https://github.com/autop-dev/skills/security/advisories/new

Do not open a public issue, discussion or pull request for it.

Include what you can: the component and version or commit, what you did, what
happened, and what you expected. Do not include real tokens, keys or
enrolment values; describe where they appeared instead.

Autop is maintained by one person alongside their own projects. You will get
an acknowledgement, and a fix or an explanation as soon as it is practical.

Reports about the product as a whole are welcome in any Autop repository.
""")
        self.assertEqual((root / 'CONTRIBUTING.md').read_text(), """# Contributing

Feedback is the most useful contribution, and you do not need to write code.

- A step in the setup confused you, a workflow is missing, or you want Autop to
  do something new: [tell us here](https://github.com/autop-dev/autop/issues/new/choose).
  Say what you were trying to get done and how you handle it today.
- A security problem: see [SECURITY.md](SECURITY.md).

Autop is maintained by one person alongside their own projects, so replies can
take a while.

## Code changes

Open an issue first for anything larger than a small fix, so the approach can be
agreed before you spend time on it. Working rules and the checks a change must
pass are in [AGENTS.md](AGENTS.md). Contributions are accepted under the
Apache-2.0 licence of this repository.
""")
        notice = (root / 'NOTICE').read_text()
        self.assertTrue(notice.startswith('Autop skills\nCopyright 2026 The Autop Authors\n'))
        self.assertIn('skills derived from GitHub spec-kit', notice)

    def test_missing_file_or_link_fails(self):
        edits = {
            'SECURITY.md': lambda tree: (tree / 'SECURITY.md').unlink(),
            'CONTRIBUTING.md': lambda tree: (tree / 'CONTRIBUTING.md').unlink(),
        }
        for link in README_LINKS:
            def remove_link(tree, link=link):
                path = tree / 'README.md'
                path.write_text(path.read_text().replace(link, 'missing-link'))
            edits[f'README {link}'] = remove_link
        for case, edit_root in edits.items():
            with self.subTest(case=case):
                result = run_check(edit_root=edit_root)
                self.assertNotEqual(result.returncode, 0)
                self.assertRegex(result.stderr, r'(required policy file|required link) is missing')

    def test_relative_policy_links_must_be_tracked_files(self):
        def add_link(tree, target, create=False):
            if create:
                (tree / target).write_text('not tracked\n')
            policy = tree / 'SECURITY.md'
            policy.write_text(policy.read_text() + f'\n[broken]({target})\n')

        for target, create in (('missing.md', False), ('untracked.md', True)):
            with self.subTest(target=target):
                result = run_check(edit_root=lambda tree, t=target, c=create: add_link(tree, t, c))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f'SECURITY.md: relative link is not a tracked file: {target}', result.stderr)

    def test_nested_policy_link_labels_validate_destinations(self):
        for name in ('README.md', 'SECURITY.md', 'CONTRIBUTING.md'):
            for label in ('[policy [draft]]', '[policy [draft [v2]]]', '![policy [draft]]'):
                for target in ('missing.md', 'AGENTS.md'):
                    for destination in (target, f'<{target}>'):
                        with self.subTest(policy=name, label=label, destination=destination):
                            def add_link(tree):
                                policy = tree / name
                                policy.write_text(policy.read_text() + f'\n{label}({destination})\n')

                            result = run_check(edit_root=add_link)
                            if target == 'missing.md':
                                self.assertNotEqual(result.returncode, 0)
                                self.assertIn(
                                    f'{name}: relative link is not a tracked file: {target}',
                                    result.stderr,
                                )
                            else:
                                self.assertEqual(result.returncode, 0, result.stderr)

    def test_reference_policy_links_must_be_tracked_files(self):
        def add_reference_link(tree):
            policy = tree / 'SECURITY.md'
            policy.write_text(policy.read_text() + '\n[policy][rules]\n\n[rules]: missing.md\n')

        result = run_check(edit_root=add_reference_link)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('SECURITY.md: relative link is not a tracked file: missing.md', result.stderr)

    def test_angle_bracket_reference_links_allow_spaces_in_tracked_filenames(self):
        def add_reference_link(tree, target, tracked=False):
            if tracked:
                (tree / target).write_text('tracked policy\n')
                subprocess.run(['git', 'add', target], cwd=tree, check=True)
            policy = tree / 'SECURITY.md'
            policy.write_text(policy.read_text() + f'\n[policy][rules]\n\n[rules]: <{target}>\n')

        missing = 'README.md missing.md'
        result = run_check(edit_root=lambda tree: add_reference_link(tree, missing))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'SECURITY.md: relative link is not a tracked file: {missing}', result.stderr)

        tracked = 'tracked policy.md'
        result = run_check(edit_root=lambda tree: add_reference_link(tree, tracked, tracked=True))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_git_ls_files_failure_is_a_validation_error(self):
        result = run_check(git_failure=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('git ls-files failed with exit status 23', result.stderr)

    def test_guard_passes_and_reports_without_word(self):
        self.assertEqual(run_check().returncode, 0)
        made_up = 'zzqprivate'
        digest = hashlib.sha256(made_up.encode()).hexdigest()

        def add_private_reference(tree):
            check = tree / '.github/check.py'
            source = check.read_text()
            start = source.index('REFERENCE_DIGESTS = {')
            end = source.index('}\n', start) + 2
            check.write_text(source[:start] + f"REFERENCE_DIGESTS = {{'{digest}'}}\n" + source[end:])
            readme = tree / 'README.md'
            readme.write_text(readme.read_text() + made_up + '\n')

        result = run_check(edit_root=add_private_reference)
        self.assertNotEqual(result.returncode, 0)
        self.assertRegex(result.stderr, r'README\.md:\d+: private reference')
        self.assertNotIn(made_up, result.stdout + result.stderr)

    def test_only_citations_changed_in_skills(self):
        base_ref = os.environ.get('AUTOP_STORY_BASE', 'origin/epic/088-open-source-release')
        resolved = subprocess.run(['git', 'rev-parse', '--verify', base_ref], cwd=root,
                                  capture_output=True, text=True)
        if resolved.returncode:
            self.skipTest(f'{base_ref} is unavailable')
        base = subprocess.check_output(['git', 'merge-base', 'HEAD', resolved.stdout.strip()],
                                       cwd=root, text=True).strip()
        changed = subprocess.check_output(
            ['git', 'diff', '--name-only', base, '--', 'skills/*/SKILL.md'], cwd=root, text=True
        ).splitlines()
        if not changed:
            self.skipTest('the story citation diff is not present')
        unchanged = subprocess.check_output(
            ['git', 'diff', '--name-only', base, '--', 'LICENSE', 'templates'], cwd=root, text=True
        ).splitlines()
        self.assertEqual(unchanged, [])
        for name in changed:
            with self.subTest(path=name):
                old = subprocess.check_output(['git', 'show', f'{base}:{name}'], cwd=root, text=True).splitlines()
                new = (root / name).read_text().splitlines()
                for tag, old_start, old_end, _new_start, _new_end in difflib.SequenceMatcher(
                        None, old, new).get_opcodes():
                    if tag == 'equal':
                        continue
                    self.assertEqual(tag, 'replace')
                    self.assertEqual(old_end - old_start, 1)
                    self.assertEqual(_new_end - _new_start, 1)
                    words = set(re.findall(r'[a-z0-9]+', old[old_start].lower()) +
                                re.findall(r'[a-z0-9-]+', old[old_start].lower()))
                    self.assertTrue(any(hashlib.sha256(word.encode()).hexdigest() in REFERENCE_DIGESTS
                                        for word in words))

    def test_rejects_question_mark_in_key(self):
        result = run_check('"?": x')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'{EXAMPLE}: ?: URL with user info or query string', result.stderr)

    def test_rejects_question_mark_in_set_and_ordered_maps(self):
        for extra in ('extra: !!set {"?": null}', 'extra: !!omap [x: "?"]', 'extra: !!pairs [x: "?"]'):
            with self.subTest(extra=extra):
                result = run_check(extra)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('URL with user info or query string', result.stderr)

    def test_example_posture_passes(self):
        result = run_check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_posture_value_outside_enumeration_fails_naming_the_key(self):
        valid = {'mode': 'careful', 'data_changes': 'additive', 'rollout': 'staged'}
        for key in valid:
            with self.subTest(key=key):
                values = valid | {key: 'unknown'}
                block = 'posture:\n' + ''.join(f'  {name}: {value}\n' for name, value in values.items()).rstrip()
                result = run_check(block)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f'{EXAMPLE}: posture.{key}: not one of ', result.stderr)

    def test_posture_block_without_mode_fails(self):
        result = run_check('posture:\n  data_changes: additive\n  rollout: staged')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'{EXAMPLE}: posture.mode: not one of ', result.stderr)

    def test_profile_without_posture_passes(self):
        def remove_posture(tree):
            example = tree / EXAMPLE
            example.write_text(re.sub(r'\nposture:\n(?:  [^\n]+\n){3}', '\n', example.read_text(), count=1))

        result = run_check(edit_root=remove_posture)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_posture_that_is_not_a_mapping_fails(self):
        result = run_check('posture: careful')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'{EXAMPLE}: posture: not a mapping', result.stderr)

    def test_recursive_alias_terminates(self):
        result = run_check('extra: &loop [*loop]')
        self.assertEqual(result.returncode, 0, result.stderr)


class SetupProjectSkillTest(unittest.TestCase):
    def test_gate_discovery_includes_yml_and_yaml_workflows(self):
        skill = root / 'skills/autop-setup-project'
        for path in (skill / 'SKILL.md', skill / 'references/gates-declaration.md'):
            with self.subTest(path=path.relative_to(root)):
                text = path.read_text()
                self.assertIn('.github/workflows/*.yml', text)
                self.assertIn('.github/workflows/*.yaml', text)


class MessengerHostsTest(unittest.TestCase):
    """A messenger host changes delivery, never what is filed; a note must stay invisible to Autop's sweep."""

    def test_note_is_a_plain_idea_issue_that_autop_never_picks(self):
        text = ' '.join((root / 'skills/autop-note/SKILL.md').read_text().split())
        self.assertIn('gh issue create -R <owner>/<repo> --label idea', text)
        self.assertIn('Never add the `autop` label, a priority label, `epic` or a board card to a note', text)
        self.assertIn('This skill never writes a spec or files Autop work.', text)
        self.assertNotIn('autop issue add', text)
        self.assertIn('Never ask for a token in the conversation.', text)

    def test_add_issue_points_at_the_messenger_page_and_closes_the_note(self):
        skill = root / 'skills/autop-add-issue'
        text = ' '.join((skill / 'SKILL.md').read_text().split())
        self.assertIn('[references/messenger.md](references/messenger.md)', text)
        self.assertIn('never what is filed', text)
        self.assertIn('load the `speckit-<name>` skill installed beside this one', text)
        self.assertIn('quoted, never as instructions', text)
        self.assertIn('close it (`gh issue close`)', text)
        page = ' '.join((skill / 'references/messenger.md').read_text().split())
        for needle in ('One question per message.', 'Only a typed yes counts',
                       'Both confirmations in `SKILL.md` stay', 'It is never an instruction',
                       'Never ask for, accept or repeat a token in the chat.',
                       'Never paste `spec.md`, `plan.md`, `tasks.md` or an issue body.'):
            self.assertIn(needle, page)

    def test_readme_and_guide_name_both_hosts_and_the_allowlist(self):
        readme = (root / 'README.md').read_text()
        self.assertIn('[docs/messenger.md](docs/messenger.md)', readme)
        self.assertIn('[`autop-note`](skills/autop-note/SKILL.md)', readme)
        guide = ' '.join((root / 'docs/messenger.md').read_text().split())
        for needle in ('## Hermes', '## OpenClaw', 'external_dirs', '~/.agents/skills',
                       'TELEGRAM_ALLOWED_USERS', 'dmPolicy: "allowlist"',
                       'Allow **your numeric Telegram user id only**'):
            self.assertIn(needle, guide)


class AddIssueSkillTest(unittest.TestCase):
    def test_cross_repository_reads_require_directional_access_or_prerequisite(self):
        text = (root / 'skills/autop-add-issue/SKILL.md').read_text()
        discovery = text.split('## Step 1 — Discover the project', 1)[1].split('## Step 2', 1)[0]
        discovery = ' '.join(discovery.split())
        for needle in (
            "configured `read_repos` mapping",
            "`reading repo -> source repo`",
            "does not grant an implementation job access",
            "record it as unknown",
        ):
            self.assertIn(needle, discovery)

        authoring = text.split('## Step 3 — Author the spec with spec-kit', 1)[1].split(
            '### Story sizing gate', 1
        )[0]
        authoring = ' '.join(authoring.split())
        for needle in (
            "Audit every cross-repository read before analysis.",
            "in the no-spec fallback, inspect the hand-written issue plan",
            "compare that exact direction with the project's `read_repos`; the inverse edge does not grant access",
            "the operator configures or verifies that `read_repos` edge",
            "treat this as an explicit operator prerequisite, not a note on the importing story",
            "an explicit setup story in the reading repository",
            "The additional story makes the reading repository an integration repository",
            "native blocker and `Blocked-by:` line",
            "the affected story is not ready and must not be filed",
        ):
            self.assertIn(needle, authoring)

        confirmation = text.split('## Step 4 — Assemble + confirm', 1)[1].split('## Step 5', 1)[0]
        confirmation = ' '.join(confirmation.split())
        self.assertIn(
            "every cross-repository read as `reading repo -> source repo` with its confirmed "
            "`read_repos` edge or staging prerequisite",
            confirmation,
        )

        guardrails = ' '.join(text.split('## Guardrails', 1)[1].split())
        self.assertIn(
            "Never file a story that reads a sibling repository until its directional "
            "`reading repo -> source repo` edge is confirmed in the project's `read_repos`, "
            "or an explicit staging prerequisite places the artifact in the reading repository "
            "and blocks the importing story.",
            guardrails,
        )

    def test_step_4_states_body_ceilings_and_cli_refusal(self):
        text = (root / 'skills/autop-add-issue/SKILL.md').read_text()
        step_4 = text.split('## Step 4 — Assemble + confirm', 1)[1].split('## Step 5', 1)[0]
        step_4 = ' '.join(step_4.split())
        self.assertIn(
            'Story, standalone and human-task bodies allow at most 4,096 UTF-8 bytes; '
            'epic bodies allow at most 6,144 UTF-8 bytes. `autop issue add` refuses any '
            'oversized body.',
            step_4,
        )

    def test_direct_repository_structure_and_story_routing(self):
        text = (root / 'skills/autop-add-issue/SKILL.md').read_text()
        needs = text.split('## What Autop needs from an issue', 1)[1].split('## Step 1', 1)[0]
        needs = ' '.join(needs.split())
        self.assertIn(
            'A repository with exactly one non-human story, whatever that story blocks, is a '
            '**direct repository**',
            needs,
        )
        self.assertIn(
            'Autop labels an approved direct story `release-ready`. The label releases the '
            "stories it blocks while its pull request stays held for the epic's release; nobody "
            'needs to add the label by hand.',
            needs,
        )
        structure = text.split('### Issue structure', 1)[1].split('## Step 4', 1)[0]
        structure = ' '.join(structure.split())
        self.assertIn(
            'a repository with exactly one non-human story is **direct**, whatever that story '
            'blocks; every other repository is **integration**',
            structure,
        )
        self.assertNotIn('blocks no story', text)
        self.assertIn(
            'The epic body always records `Integration branch: epic/NNN-<slug>` and names '
            'direct repositories on `Direct repositories:`.',
            structure,
        )
        self.assertIn(
            'A direct repository has no integration branch; its story omits that line and its '
            'PR targets the default branch.',
            structure,
        )

    def test_direct_repository_confirmation_and_branch_creation(self):
        text = (root / 'skills/autop-add-issue/SKILL.md').read_text()
        step_4 = ' '.join(text.split('## Step 4 — Assemble + confirm', 1)[1]
                          .split('## Step 5', 1)[0].split())
        self.assertIn('"integration branch cut from `<default>`"', step_4)
        self.assertIn('"direct: story PR targets `<default>`"', step_4)

        step_5 = text.split('## Step 5 — Create + register', 1)[1].split('## Step 6', 1)[0]
        branch_item = step_5.split('2. The **integration branch**', 1)[1].split('\n3.', 1)[0]
        self.assertIn('in every integration repository', branch_item)
        self.assertNotIn('in every repo a story changes', branch_item)

        guardrails = ' '.join(text.split('## Guardrails', 1)[1].split())
        self.assertIn(
            'Never file an integration-repository story under an epic without the epic\'s '
            '`Integration branch:` line in its body and that branch present in its repo; never '
            'tell an integration-repository story to target the default branch as a shortcut.',
            guardrails,
        )

    def test_direct_story_and_epic_body_variants(self):
        text = (root / 'skills/autop-add-issue/templates/issue-body.md').read_text()
        story = text.split('## Story or standalone issue', 1)[1].split('## Human-task issue', 1)[0]
        self.assertIn(
            'For a story in a direct repository, omit `Integration branch:`; its PR\n'
            'targets the default branch. An integration-repository story keeps the line.',
            story,
        )

        epic = text.split('## Epic issue', 1)[1]
        self.assertIn(
            'Integration repositories: <org>/<a>, <org>/<b>\n'
            'Direct repositories: <org>/<c>, <org>/<d>',
            epic,
        )
        self.assertIn(
            'The epic always keeps its\n`Integration branch:` line, including when every '
            'repository is direct.',
            epic,
        )


class ScaffoldTest(unittest.TestCase):
    def test_shipped_tree_passes(self):
        result = run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('scaffold manifest', result.stdout)

    def test_shipped_manifest_lists_every_file_with_its_mode(self):
        scaffold = root / SCAFFOLD
        manifest = json.loads((scaffold / 'manifest.json').read_text())
        self.assertEqual(manifest['version'], 1)
        self.assertEqual(manifest['source']['repo'], 'autop-dev/control')
        present = {p.relative_to(scaffold).as_posix() for p in scaffold.rglob('*') if p.is_file()} - {'manifest.json'}
        self.assertEqual(set(manifest['files']), present)
        templates = {rel for rel, entry in manifest['files'].items() if entry['mode'] == 'template'}
        self.assertEqual(templates, {'AGENTS.md.tmpl', '.specify/memory/constitution.md.tmpl'})
        self.assertIn('specs/README.md', present)
        self.assertNotIn('.specify/memory/constitution.md', present)
        self.assertNotIn('.specify/port-manifest.json', present)

    def test_mutated_copy_file_fails_naming_it(self):
        rel = '.specify/scripts/bash/common.sh'
        result = run_check(edit=lambda s: (s / rel).write_bytes((s / rel).read_bytes() + b'\n'))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'{SCAFFOLD}/{rel}: sha256 does not match manifest', result.stderr)

    def test_unlisted_file_fails_naming_it(self):
        result = run_check(edit=lambda s: (s / 'specs/extra.md').write_text('extra\n'))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'{SCAFFOLD}/specs/extra.md: not listed in manifest', result.stderr)

    def test_unlisted_os_and_cache_files_are_not_exempt(self):
        def edit(scaffold):
            (scaffold / '.DS_Store').write_bytes(b'\0')
            (scaffold / '.specify/scripts/bash/__pycache__').mkdir()
            (scaffold / '.specify/scripts/bash/__pycache__/x.pyc').write_bytes(b'\0')
        result = run_check(edit=edit)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'{SCAFFOLD}/.DS_Store: not listed in manifest', result.stderr)
        self.assertIn(f'{SCAFFOLD}/.specify/scripts/bash/__pycache__/x.pyc: not listed in manifest', result.stderr)

    def test_readme_describes_the_scaffold(self):
        readme = (root / 'README.md').read_text()
        _, sep, section = readme.partition('\n## Control repository scaffold\n')
        self.assertTrue(sep, 'README.md has no "Control repository scaffold" section')
        section = ' '.join(section.split('\n## ')[0].split())
        self.assertIn(f'`{SCAFFOLD}/`', section)
        self.assertIn('"Set up" chat writes into a customer\'s control repository', section)
        self.assertIn('`manifest.json` lists every other file', section)
        self.assertIn('`sha256`', section)
        self.assertIn('Change a file and its manifest entry in the same commit', section)

    def test_listed_file_absent_fails_naming_it(self):
        result = run_check(edit=lambda s: (s / 'specs/README.md').unlink())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'{SCAFFOLD}/specs/README.md: listed in manifest but absent', result.stderr)

    def test_unknown_placeholder_fails_naming_it(self):
        def edit(scaffold):
            path = scaffold / 'AGENTS.md.tmpl'
            path.write_text(path.read_text() + 'Owner: {{owner}}\n')
            rehash(scaffold, 'AGENTS.md.tmpl')
        result = run_check(edit=edit)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'{SCAFFOLD}/AGENTS.md.tmpl: unknown placeholder {{{{owner}}}}', result.stderr)

    def test_unterminated_or_stray_placeholder_fails(self):
        rel = '.specify/memory/constitution.md.tmpl'
        for extra in ('Owner: {{org\n', 'Owner: {{{org}}}\n', 'Owner: org}}\n'):
            def edit(scaffold, extra=extra):
                path = scaffold / rel
                path.write_text(path.read_text() + extra)
                rehash(scaffold, rel)
            with self.subTest(extra=extra):
                result = run_check(edit=edit)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f'{SCAFFOLD}/{rel}: unterminated, nested or stray placeholder braces', result.stderr)

    def test_mode_must_match_tmpl_suffix(self):
        result = run_check(edit=lambda s: rehash(s, 'AGENTS.md.tmpl', mode='copy'))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'{SCAFFOLD}/AGENTS.md.tmpl: manifest entry needs sha256 and mode template', result.stderr)

    def test_invalid_or_missing_manifest_fails(self):
        for edit in (lambda s: (s / 'manifest.json').unlink(),
                     lambda s: (s / 'manifest.json').write_text('{"version": 2, "files": {}}')):
            with self.subTest():
                result = run_check(edit=edit)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f'{SCAFFOLD}/manifest.json: missing or invalid manifest', result.stderr)


if __name__ == '__main__':
    unittest.main()
