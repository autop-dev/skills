# Working rules

This repository contains portable Agent Skills, their documentation, and the
control-repository scaffold. It has no runtime application code.

- Keep each skill's frontmatter name equal to its directory name and give it a
  non-empty description.
- Keep GitHub writes behind explicit user confirmation, and never read, print,
  or pass credentials from a skill.
- Update the control-repository manifest whenever its scaffold files change.

Run the same validation commands as CI before submitting a change:

```sh
python .github/check.py
python .github/test_check.py -v
python .github/test_discovery.py -v
python .github/test_questions.py -v
python .github/test_posture.py -v
```
