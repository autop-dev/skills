"""Validate repository policy, skill metadata and shipped examples."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
from urllib.parse import unquote, urlsplit
import yaml

root = Path(__file__).resolve().parents[1]
files = [p for p in root.rglob('*') if p.is_file() and '.git' not in p.parts and '__pycache__' not in p.parts]
errors = []
try:
    tracked_result = subprocess.run(['git', 'ls-files', '-z'], cwd=root, capture_output=True)
except OSError as error:
    tracked = set()
    errors.append(f'git ls-files failed: {error}')
else:
    if tracked_result.returncode:
        tracked = set()
        errors.append(f'git ls-files failed with exit status {tracked_result.returncode}')
    else:
        tracked = {name.decode() for name in tracked_result.stdout.split(b'\0') if name}
patterns = [
    r'\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})\b',
    r'\b(?:sk-[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{35})\b',
    r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
    r'\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b',
]
for name in ('README.md', 'SECURITY.md', 'CONTRIBUTING.md'):
    path = root / name
    if not path.is_file():
        errors.append(f'{name}: required policy file is missing')
        continue
    text = path.read_text()
    # Match the closing label delimiter so nested brackets cannot hide a destination.
    inline_targets = re.findall(r'\]\(\s*(?:<([^>\r\n]+)>|([^\s)]+))', text)
    reference_targets = re.findall(r'^ {0,3}\[[^]]+\]:\s*(?:<([^>\r\n]+)>|(\S+))', text, re.M)
    targets = [bracketed or bare for bracketed, bare in inline_targets + reference_targets]
    for target in targets:
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc or parsed.path.startswith('/') or not parsed.path:
            continue
        candidate = path.parent / unquote(parsed.path)
        relative = Path(os.path.relpath(candidate, root)).as_posix()
        if not candidate.resolve().is_relative_to(root) or not candidate.is_file() or relative not in tracked:
            errors.append(f'{name}: relative link is not a tracked file: {target}')
README_LINKS = (
    '[main repository](https://github.com/autop-dev/autop)',
    '[tell us here](https://github.com/autop-dev/autop/issues/new/choose)',
    '[SECURITY.md](SECURITY.md)',
)
readme = (root / 'README.md').read_text() if (root / 'README.md').is_file() else ''
for link in README_LINKS:
    if link not in readme:
        errors.append(f'README.md: required link is missing: {link}')
skills = sorted((root / 'skills').glob('*/SKILL.md'))
if not skills:
    errors.append('no skills found')
for path in skills:
    match = re.match(r'\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)', path.read_text(), re.S)
    try:
        meta = yaml.safe_load(match[1]) if match else None
        assert isinstance(meta, dict) and meta.get('name') == path.parent.name
        assert isinstance(meta.get('description'), str) and meta['description'].strip()
    except (AssertionError, yaml.YAMLError):
        errors.append(f'{path.relative_to(root)}: invalid name/description frontmatter')
PROFILE_KEYS = ('repository', 'updated', 'branches.default', 'branches.release', 'branches.develop',
                'branches.model', 'ci.system', 'deploy', 'environments', 'services', 'data_stores')
example = root / 'skills/autop-onboard-project/references/example-profile.md'
rel = example.relative_to(root)
match = re.match(r'\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)', example.read_text() if example.is_file() else '', re.S)
try:
    profile = yaml.safe_load(match[1]) if match else None
except (yaml.YAMLError, ValueError):
    profile = None
if not isinstance(profile, dict):
    errors.append(f'{rel}: invalid profile front matter')
    profile = {}
elif type(profile.get('profile')) is not int or profile['profile'] != 1:
    errors.append(f'{rel}: profile version must be 1')
for key in PROFILE_KEYS:
    node = profile
    for part in key.split('.'):
        node = node.get(part) if isinstance(node, dict) else None
    if node is None:
        errors.append(f'{rel}: missing {key}')
posture = profile.get('posture')
if 'posture' in profile:
    if not isinstance(posture, dict):
        errors.append(f'{rel}: posture: not a mapping')
    else:
        posture_values = {'mode': ('careful', 'lean', 'fast'),
                          'data_changes': ('additive', 'versioned', 'free'),
                          'rollout': ('staged', 'direct')}
        for key, allowed in posture_values.items():
            if posture.get(key) not in allowed:
                errors.append(f'{rel}: posture.{key}: not one of {", ".join(allowed)}')
values, seen = [('', profile)], set()
while values:
    key, value = values.pop()
    if isinstance(value, (dict, list, tuple, set, frozenset)):
        if id(value) in seen:  # YAML aliases can share or nest a container in itself
            continue
        seen.add(id(value))
    if isinstance(value, dict):
        for k, v in value.items():
            path = f'{key}.{k}' if key else str(k)
            values.extend(((path, k), (path, v)))
    elif isinstance(value, (list, tuple, set, frozenset)):  # !!omap/!!pairs load as tuples, !!set as a set
        values.extend((f'{key}[{i}]', v) for i, v in enumerate(value))
    elif isinstance(value, str) and (re.search(r'[A-Za-z][A-Za-z0-9+.-]*://\S*@', value) or '?' in value):
        errors.append(f'{rel}: {key}: URL with user info or query string')
# The plane copies templates/control-repo/ into customers' control repositories after checking each sha256, so
# the manifest must list exactly the files present, with current hashes and only the documented placeholders.
SCAFFOLD = 'templates/control-repo'
PLACEHOLDERS = {'org', 'board_url', 'control_repo', 'repos', 'source_of_truth', 'invariants', 'review_focus', 'date'}
PLACEHOLDER = re.compile(r'\{\{([^{}\n]*)\}\}')
scaffold = root / SCAFFOLD
try:
    manifest = json.loads((scaffold / 'manifest.json').read_text())
    listed = manifest['files']
    assert manifest['version'] == 1 and manifest['source']['repo'] == 'autop-dev/control' and isinstance(listed, dict)
    assert re.fullmatch(r'[0-9a-f]{40}', manifest['source']['commit'])
except (OSError, ValueError, KeyError, TypeError, AssertionError):
    errors.append(f'{SCAFFOLD}/manifest.json: missing or invalid manifest (version 1, source, files)')
    listed = {}
present = {p.relative_to(scaffold).as_posix() for p in scaffold.rglob('*') if p.is_file() or p.is_symlink()}
present -= {'manifest.json'}
for item in sorted(present - listed.keys()):
    errors.append(f'{SCAFFOLD}/{item}: not listed in manifest')
for item, entry in sorted(listed.items()):
    path = scaffold / item
    if not isinstance(entry, dict) or entry.get('mode') != ('template' if item.endswith('.tmpl') else 'copy'):
        errors.append(f'{SCAFFOLD}/{item}: manifest entry needs sha256 and mode template for .tmpl files, else copy')
    elif item not in present or path.is_symlink():  # listed paths outside the tree are never read
        errors.append(f'{SCAFFOLD}/{item}: listed in manifest but absent or a symlink')
    elif hashlib.sha256(path.read_bytes()).hexdigest() != entry.get('sha256'):
        errors.append(f'{SCAFFOLD}/{item}: sha256 does not match manifest')
    elif entry['mode'] == 'template':
        text = path.read_text(errors='replace')
        names = PLACEHOLDER.findall(text)
        for name in sorted(set(names) - PLACEHOLDERS):
            errors.append(f'{SCAFFOLD}/{item}: unknown placeholder {{{{{name}}}}}')
        rest = PLACEHOLDER.sub('', text)
        if '{{' in rest or '}}' in rest or re.search(r'\{\{\{|\}\}\}', text):
            errors.append(f'{SCAFFOLD}/{item}: unterminated, nested or stray placeholder braces')
for path in files:
    content = path.read_bytes().decode('utf-8', errors='replace')
    if any(re.search(pattern, content) for pattern in patterns):
        errors.append(f'{path.relative_to(root)}: token-looking content (value withheld)')
REFERENCE_DIGESTS = {
    '415dfa6871c990d64701066d24b7260a6f2849e93def7fecb5d5f0d9e8c8bdcf',
    'bc486186a1a78cdf2a7675680aaaf60b410a840c6732393fcbccd2dd5ac24907',
    'a6368fc03511d3742b2af11f15248efaaccad8a7dea5e257f7be0756c4214a0b',
    '304e70674c6427fe873f55a86bf243faa96cd28a546ae65a176d3d36dc4c2e52',
    '32ed1e64fbc58ca5c03052f14cfa7085b2696b55f0a09cdca78289aa3cca6c8f',
    '54c5aee7536a923ba6a4530b274bfe41ed453fa6368db80fa95c38a07389d905',
}
guard_files = [root / name for name in tracked] if tracked else files
lock_names = {'package-lock.json', 'pnpm-lock.yaml', 'yarn.lock'}
for path in guard_files:
    if path.resolve() == Path(__file__).resolve() or path.suffix == '.lock' or path.name in lock_names:
        continue
    try:
        raw = str(path.readlink()).encode() if path.is_symlink() else path.read_bytes()
    except OSError:
        continue
    if b'\0' in raw[:8192]:
        continue
    for number, line in enumerate(raw.decode('utf-8', errors='replace').lower().splitlines(), 1):
        words = set(re.findall(r'[a-z0-9]+', line) + re.findall(r'[a-z0-9-]+', line))
        if any(hashlib.sha256(word.encode()).hexdigest() in REFERENCE_DIGESTS for word in words):
            errors.append(f'{path.relative_to(root)}:{number}: private reference (value withheld)')
if errors:
    raise SystemExit('\n'.join(errors))
print(f'Checked policy files and links, {len(skills)} skills, {rel}, {len(listed)} scaffold files and '
      f'{len(files)} files: metadata, profile example, scaffold manifest, token and reference scans passed')
