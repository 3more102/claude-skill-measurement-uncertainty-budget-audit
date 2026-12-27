# Measurement Uncertainty Budget Audit for Claude Code

An original offline engineering QA skill for a normalized independent linear uncertainty budget. It combines declared standard uncertainties and sensitivities by exact rational variance arithmetic, compares expanded uncertainty against an explicit declared bound, and displays RSS and expanded uncertainty approximately.

Install by copying `.claude/skills/measurement-uncertainty-budget-audit` into your project's `.claude/skills/` or personal `~/.claude/skills/`, including scripts and references. In Claude Code invoke `/measurement-uncertainty-budget-audit examples/clean.json`. See [Claude Code skills documentation](https://code.claude.com/docs/en/skills).

Run independently with Python 3.9+ from repository root:

```sh
python3 .claude/skills/measurement-uncertainty-budget-audit/scripts/audit.py examples/clean.json
python3 .claude/skills/measurement-uncertainty-budget-audit/scripts/audit.py examples/exceeds.json
python3 -m unittest discover -s tests -v
```

0 within declared bound, 1 exceeds declared bound, 2 invalid/unsupported input, 3 review required (zero variance or no limit). [Manifest and limitations](.claude/skills/measurement-uncertainty-budget-audit/references/manifest.md). Caller must confirm independence, normalize coefficients so all products are in the same declared output unit, and provide standard uncertainties, not expanded uncertainties. No actual measurement, covariance, conversion, confidence-level or certification claims. No file mutation/network. Tests use synthetic fixtures and native CLI subprocesses, not live Claude runtime activation.
