# Decisions

## Issue 46 feature design

- Add the repository-level `AGENTS.md` already referenced by `CONTRIBUTING.md`;
  keep the contributor guide unchanged.
- Extend the existing Python validator rather than add a dependency. It will
  inspect Markdown link destinations in `README.md`, `CONTRIBUTING.md`, and
  `SECURITY.md`, ignore external and document-fragment links, and require each
  relative destination to be both a file and present in Git's tracked set.
- Exercise both missing and existing-but-untracked destinations in the validator
  regression suite. No skill content or runtime behavior changes.
- The headless runner forbids pushes to temporary refs, so the discovery fixture
  populates its local bare remote with `git fetch` while preserving the same refs.
