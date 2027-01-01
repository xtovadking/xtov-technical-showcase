# Technical review and feedback

[Back to the showcase](README.md)

The XTOV Engineering showcase welcomes independent, reproducible technical
criticism. No purchase is needed to inspect the public examples or run the
public acceptance lab.

## Review the lab

1. Use a disposable copy of this public repository and Python 3.10 or newer.
2. Record the revision, operating system and runtime versions:
   ```bash
   git rev-parse HEAD
   python -c "import sys, sqlite3; print(sys.version); print(sqlite3.sqlite_version)"
   python examples/acceptance_smoke.py
   python -m unittest discover -s examples/xtov-002-reliable-follow-up -v
   python examples/xtov-002-reliable-follow-up/scenario.py
   ```
3. Select a case study and describe a concrete invariant, boundary condition,
   or counterexample. Include expected and observed behavior and a small
   synthetic reproduction if possible.
4. Submit a [technical feedback issue](https://github.com/xtovadking/xtov-technical-showcase/issues/new/choose).
   A failed test or missing guarantee is just as useful as a passing result.

Use synthetic or already-public data only. Do not include credentials,
customer records, personal information, payment details or private source
code. For a concern involving confidential data, do not post the details
publicly; request a suitable private reporting channel without sharing them.

## What the public checks establish

[Public acceptance CI](https://github.com/xtovadking/xtov-technical-showcase/actions/workflows/public-acceptance.yml)
executes the original 18 small guard-lab tests plus the separate 19-test
[XTOV #002 newsletter companion](examples/xtov-002-reliable-follow-up/README.md)
and its synthetic workload exercise on the configured Python versions.
A green CI run confirms those checks at that revision only.
The 122 internal prototype results in [evidence](evidence/README.md) are
separate recorded local executions, not rerun by this workflow. Neither set
establishes live integration behavior or external exactly-once guarantees.

## Public and commercial material

This repository contains public technical briefs, synthetic examples and
selected test code. The proprietary commercial XTOV Automation Workflow
Architect package and complete internal prototypes are not part of it.
Reviewing the showcase is not access to the commercial product. No new
software license or commercial redistribution permission is granted by this
guide.
