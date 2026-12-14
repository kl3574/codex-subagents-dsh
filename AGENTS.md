# Codex subagents DSH

- For execution and acceptance, read [SKILL.md](SKILL.md) and [usage](references/usage.md). For installation or compatibility work, start with the [README](README.md), [upgrade checklist](references/upgrade-checklist.md) and [dated evidence](docs/testing/compatibility.md).
- Before changing a contract, consult the [domain rules](docs/agents/domain.md), [glossary](GLOSSARY.md) and relevant decisions under `docs/adr/`. Keep process cleanup, artifact closeout and acceptance separate. Follow the [owned-run decision](docs/adr/0001-owned-run-closeout.md).
- Run the offline suite with `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s scripts -p 'test_*.py' -v`. Check the [CI matrix](.github/workflows/ci.yml). Report skipped tests. An installed-DSH check does not establish provider authentication.
- Edit installable content and managed templates here first. When syncing an authorized install, check the destination and receipt, preserve user profiles, and compare source with the installed files. Keep private credentials, logs, receipts and task inputs out of the distribution.
- Use GitHub Issues in `kl3574/codex-subagents-dsh` for specs and implementation tickets. See the [issue tracker guide](docs/agents/issue-tracker.md) and [five triage roles](docs/agents/triage-labels.md).
