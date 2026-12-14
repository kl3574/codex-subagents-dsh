# codex-subagents-dsh

Run an authorized Codex subtask in DeepSeek Harness. Codex coordinates the work and verifies the output. An ordinary native launcher starts the headless process, watches it, and reports the result. Each invocation has a private run directory. A follow-up can reuse the Harness session.

[Run a task](SKILL.md) · [Options and errors](references/usage.md) · [Keep or remove artifacts](references/artifact-lifecycle.md) · [Check an upgrade](references/upgrade-checklist.md)

## Install or update

Use Linux, Python 3.10+ and an installed [DeepSeek Harness CLI](https://github.com/deepseek-ai/deepseek-harness). Check the Node executable **recorded in the bridge** against the chosen CLI's `package.json`. The current compatibility baseline is in the [upgrade checklist](references/upgrade-checklist.md). Windows and macOS are unverified.

From a reviewed checkout or extracted archive, check `VERSION` and run

```bash
python3 -B scripts/install.py --json
```

The default skill directory is `${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh`. The private bridge defaults to `$HOME/.dsh-codex/bridge.json`. Use `--dest` and `--config-home` for other locations. Older installs may live in `~/.agents/skills`. Check the existing receipt and enabled copies first. A private install leaves the shared tree intact. Avoid enabling two copies with the same name.

| Situation | Install option |
|---|---|
| Apply the managed routing instructions and three native launchers | `--enable-global-routing` |
| The pinned Node or CLI is missing or incompatible | `--dsh-command-json '["/absolute/node","/absolute/dsh/lib/bin.js"]'` |
| Upgrade a schema-1 bridge after checking its deadline | `--migrate-progress` removes the old 300-second default, preserving custom time limits |
| Replace locally edited managed files after reviewing the conflict | `--update` |
| Adopt a reviewed custom launcher | `--enable-global-routing --adopt-existing-launchers` |

The installer uses the standard library. It does not download packages, copy credentials, invoke a model, run historical cleanup or edit shell settings. Inspect `status`, `warnings` and `global_routing` in its JSON report. Unrecognized roles stay intact and can yield `PARTIAL` even with exit code 0. Repeating an unchanged installation is safe.

## Global routing and model inheritance

With `--enable-global-routing` the installer updates the marked section of the effective Codex home's `AGENTS.md` and manages `agents/{default,explorer,worker}.toml`. Edit the source templates in `examples/` to change managed text. Personal instructions outside the markers stay in place. Ambiguous legacy blocks require review.

Managed launchers inherit Codex settings. Upgrades remove root-level `model`, `model_reasoning_effort` and `service_tier` pins from managed roles and preserve unrelated fields. GPT-6.3 Astra Persistent can coordinate a task without imposing its reasoning setting on DeepSeek. The DSH profile selects the task model. Report a native startup rejection separately from Harness errors. This route relies on the current session's tools and permissions.

## Verify the installation

```bash
scripts="${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh/scripts"
python3 -B "$scripts/doctor.py" --config "$HOME/.dsh-codex/bridge.json" \
  --cwd "$(pwd -P)" --profile codex-dsh-review
```

Check both effective model selections and each readiness result. The optional `--network` probe tests reachability. Neither check authenticates a model request. Reload Codex in a fresh process and confirm it resolves the intended skill. See the [upgrade checklist](references/upgrade-checklist.md) for tests and acceptance limits.

## What persists

- The private configuration directory holds `bridge.json` (0600), user-owned `profiles/`, optional `patches/max.yml`, `install-receipt.json` and replacement `backups/`. Missing profiles are created from the official headless template. Existing selections and patches are preserved.
- The configured DSH home holds session history and `.codex-dsh-wrapper/runs/`. Keep task input in the run's scratch directory or pass it through stdin. Store deliverables in the authorized project or retained evidence.
- The source repository records verification in `docs/testing/compatibility.md`. A local `VERSION` identifies the adapter revision and does not establish publication.
