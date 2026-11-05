# Codex / DSH compatibility acceptance — 2026-11-05

Scope: skill 0.2.1 compatibility on Linux x86_64. This records runtime acceptance;
release commit, CI and downloadable checksums are recorded in the GitHub release.

## Versions and change

Registry queries and local executables agreed on Codex CLI 0.166.0 (`latest`)
and DSH 0.2.2-rc.1 (`next`, latest upstream candidate). DSH `latest` was
0.2.1-rc.5; Codex `alpha` was 0.168.0-alpha.3. Those alternate versions were
not tested. Node was 22.22.1. Existing CLI binaries were already current for the
selected channels and were not replaced.

The runner now validates optional final.sessionId and final.reason against the
opening session and durable turn end, including supported reason structures.
Legacy field-absent finals still work. Failed turns retain failure, and raw error
text is neither compared nor retained in wrapper diagnostics. The compatibility
reference and private-install maintenance instructions were updated.

## Verified checks

| Check | Result | Scope |
|---|---|---|
| Baseline offline suite, Python 3.10.22 | 133 passed, 8 conditional skips | Existing v0.2.0 before edits |
| Updated full suite, Python 3.10.22 | 150 passed, no skips | Includes official configuration/environment lanes |
| Updated full suite, Python 3.14.4 | 150 passed, no skips | Includes the same official lanes |
| Syntax and diff whitespace | PASS | compileall and git diff --check |
| Skill frontmatter validator | PASS | Source and installed skill |
| Real DSH isolated installation | PASS | Initializes both official headless profiles |
| Isolated reinstallation | PASS | Idempotent; bridge and existing profiles preserved |
| doctor --network | PASS | Config/environment, endpoint reachability and actual builtin read-only sandbox denial; not model authentication proof |
| Fresh Codex 0.166.0 skills/list | PASS | Private copy enabled, shared copy disabled, zero loader errors |
| Native launcher → DSH read/write | PASS | One read, one write, no tool errors; independent nonce/sum readback |
| Installed 0.2.1 same-session resume | PASS | Turn 2, remembered token, nonce and sum+1 independently checked; no tool errors |
| Installed/source byte equality | PASS | All 23 distributed files match |
| Protected file preservation | PASS | All 33 hashes unchanged: bridge, profiles, patches, Codex config and shared skill files |

Full-suite command (once for each interpreter):

```bash
CODEX_DSH_OFFICIAL_CONFIG="$HOME/.dsh-codex/bridge.json" \
  python3 -m unittest discover -s scripts -p 'test_*.py' -q
```

## Evidence and boundaries

Private evidence retained on the verification machine contains version queries,
test logs, redacted loader/doctor reports, installation
results, original skill backup, preservation hashes and synthetic smoke artifacts.
Credentials and raw composed configuration were not exported into the report.

The separate read-only broad Harness audit hit its explicit 240-second budget
without a final answer: **TIMED_OUT / NOT_VERIFIED**, not an accepted review.
Its run is retained for recovery; it was not replayed. Main-agent source review and the direct tests above provide the bounded
acceptance evidence. No claim is made about exhaustive compatibility, other
platforms, Codex alpha, or untested permission/profile combinations.

Native execution is observed through this conversation's ordinary launcher tools;
fresh CLI loading is independently verified against codex-cli 0.166.0. Neither
alone is substituted for the other.

The implementation Harness run wrote the patch but reached its 360-second budget before returning a final answer:
**TIMED_OUT**, not Harness completion. The main agent independently reviewed
that patch against the installed DSH type definitions and ran the full suites
above. Its recovery material is retained. A final comment-only line-wrap change
was synchronized after the tests; no executable code changed after those suites.

The read/write and resume runs both completed naturally, with complete
outputs, no tool errors or upstream truncation, and passed independent task
acceptance. Both were finalized as accepted/delivered; finalization returned no
cleanup warning. The resumed session was the exact first session, with unchanged
home, cwd, profile and patches. These two successful smoke runs do not turn the
two timed-out longer runs into successful Harness executions.
