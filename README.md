# codex-subagents-dsh

A portable Codex skill that delegates scoped work to a local **DeepSeek Harness**
headless process through an ordinary Codex subagent launcher. The main agent owns
the task boundary and independently verifies the result; the launcher only starts
the process and returns structured evidence.

Version: **v0.2.2**. Ordinary runs have no default total deadline. Quiet periods
produce observations; explicit budgets, cancellation and confirmed execution errors
have separate outcomes.

This release routes every subagent role through DSH **DeepSeek-V4.1-Flash Max**
(`deepseek-official / deepseek-flash / max`), including specialized roles named by
skills, plugins and project workflows. Ordinary native launchers only start and
observe Harness; they do not execute the target task. Check the composed profile
and patches before delegation and report mismatches instead of silently switching
models. Existing profiles remain user-owned and are not rewritten by installation.
The package updates its own skill, global routing block and launcher templates;
separately installed skills retain their own files. Terminal-metadata validation
from v0.2.1 is retained. Compatibility was verified with Codex CLI 0.166.0
and DSH 0.2.2-rc.1. See the [compatibility guide](references/compatibility.md) and
[acceptance record](docs/testing/compatibility-2026-11-05.md). Owned-run closeout
and evidence retention remain described in the [lifecycle guide](references/artifact-lifecycle.md).

## What it provides

- A short delegation workflow in [`SKILL.md`](SKILL.md).
- A bounded Python launcher (`scripts/run_dsh.py`) and readiness diagnostics
  (`scripts/doctor.py`).
- Two independent headless profiles, `codex-dsh` and `codex-dsh-review`, initialized
  from the **real installed `@deepseek-ai/dsh` headless template** only when missing.
- All subagent roles use DSH DeepSeek-V4.1-Flash Max unless the user explicitly
  chooses another route: `deepseek-official / deepseek-flash / max`, with
  `default_patches=[]`.
- A preserve-first installer with source hashes, private receipts, backups, and
  explicit update/migration gates.
- Optional global Codex routing: a managed block in the global `AGENTS.md` plus
  `default`, `explorer`, and `worker` launcher instructions. It is off by default.

Neither the installer nor the launcher installs npm packages or modifies a shell
profile. The installer never downloads anything or copies `.env` files; if an existing
skill destination contains a `.env` file, it refuses to copy it. Move that file out and retry.

## Requirements and support

| Platform | Status |
|---|---|
| Linux/POSIX, Python 3.10+ | Supported and tested with the offline installer suite |
| Node 22.19+ | Required by the supported headless launcher; the installer validates it |
| Codex CLI 0.166.0 | Current stable compatibility target; launcher settings inherit Codex defaults |
| `@deepseek-ai/dsh` 0.2.2-rc.1 | Current candidate compatibility target; see [compatibility checks](references/compatibility.md) for evidence and limits. The installer never installs or upgrades it |
| Windows | Not supported: the current wrapper refuses execution and process-tree cleanup is unverified |
| macOS | Not verified |

You need a working `dsh` installation before installing this skill. The installer
discovers a real `@deepseek-ai/dsh` npm package entry and deliberately skips desktop
shims that force their own `DSH_HOME`. It never downloads or installs a latest
version.

## Install

For an existing Codex-private installation, retain its destination explicitly:

```bash
python3 scripts/install.py \
  --dest "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh" \
  --config-home "$HOME/.dsh-codex" --enable-global-routing
```

The installer performs no network access. The commands below are the only download
steps, so review and run them yourself. Replace the repository URL with the canonical
release URL if you use a fork or mirror.

```bash
git clone --branch v0.2.2 --depth 1 https://github.com/kl3574/codex-subagents-dsh.git
cd codex-subagents-dsh
python3 scripts/install.py \
  --dest "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh" \
  --config-home "$HOME/.dsh-codex"
```

`--migrate-progress` is required when an existing `bridge.json` uses schema 1. It
backs up the old bridge, removes the old default 300-second hard deadline, preserves
other values, and writes schema 2. Fresh installations do not need it.

For an explicitly shared installation (the installer's historical default):

```bash
python3 scripts/install.py \
  --dest "$HOME/.agents/skills/codex-subagents-dsh" \
  --config-home "$HOME/.dsh-codex"
```

Pass an explicit Node/package entry when discovery cannot find one:

```bash
python3 scripts/install.py \
  --dest "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh" \
  --config-home "$HOME/.dsh-codex" \
  --dsh-command-json '["/absolute/path/to/node","/absolute/path/to/@deepseek-ai/dsh/lib/bin.js"]'
```

The two array items must be absolute paths. The installer records the resolved
interpreter and entry in the private bridge; it does not reinstall or update `dsh`.

Updating an existing installation is transactional:

```bash
git -C codex-subagents-dsh fetch --tags
git -C codex-subagents-dsh checkout v0.2.2
python3 codex-subagents-dsh/scripts/install.py \
  --dest "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh" \
  --config-home "$HOME/.dsh-codex"
```

If the installer reports that a managed file was modified, review the reported paths
and re-run with `--update`. That flag explicitly authorizes backing up and replacing
those files; it is not needed for a clean source update. A pre-v0.1.0 skill directory
has no installer receipt, so its first upgrade normally also needs `--update` after
you review the conflict list.

### Optional global routing

```bash
python3 scripts/install.py \
  --dest "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh" \
  --config-home "$HOME/.dsh-codex" --enable-global-routing
```

This updates the managed block in `~/.codex/AGENTS.md` and the
`description`/`developer_instructions` of `~/.codex/agents/{default,explorer,worker}.toml`.
Managed launchers have their root-level `model`, `model_reasoning_effort`, and
`service_tier` pins removed, including pins preserved by v0.1.0. The native launcher
uses Codex's resolved defaults: explicit spawn settings, then `[agents]` defaults,
then the parent session. The actual task model remains in the Harness profile,
defaulting to `deepseek-official / deepseek-flash / max`.

A stale native model can be rejected by the signed-in account before the launcher
has a chance to start Harness. Inheriting the launcher settings avoids that stale
per-role dependency; it does not check account model availability or change global
`[agents]` defaults. See the official [Codex subagent configuration](https://learn.chatgpt.com/docs/agent-configuration/subagents).

Every changed file is backed up, and unrelated keys and nested tables are preserved.
Unrecognized custom launchers remain untouched and produce a `PARTIAL` report with
an explicit migration command. To replace their routing instructions and remove
their native model pins after reviewing the existing roles, use:

```bash
python3 scripts/install.py \
  --dest "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh" \
  --config-home "$HOME/.dsh-codex" --enable-global-routing --adopt-existing-launchers
```

This adopts only `default`, `explorer`, and `worker`; their original files are
backed up before replacement. The adoption flag requires `--enable-global-routing`.
It does not relax the checks on unsafe paths or change the main model, credentials,
permissions, or proxy settings. Re-running the installer is idempotent.

A legacy whole-file AGENTS.md with the old title is
migrated only when its old section is fully recognized; unknown instructions abort without
changing the file. Without this flag, the installer does not read or write global Codex
routing files.

If a native launcher still reports an unsupported model, check explicit spawn
overrides, global `[agents]` defaults, and project-scoped agent files. That startup
failure is distinct from Harness authentication or a DeepSeek model-request failure;
do not automatically replay the task as a workaround.

## What the installer writes

| Path | Purpose |
|---|---|
| `~/.agents/skills/codex-subagents-dsh/` (or `--dest`) | Complete skill tree; unknown user files in an existing destination are preserved |
| `~/.dsh-codex/bridge.json` (or `--config-home/bridge.json`) | Private schema-2 bridge; `0600` |
| `~/.dsh-codex/profiles/codex-dsh/` | Headless profile with `deepseek-official / deepseek-flash / max` |
| `~/.dsh-codex/profiles/codex-dsh-review/` | Independent review profile with the same model selection |
| `~/.dsh-codex/patches/max.yml` | Optional explicit max overlay, not referenced by `default_patches` |
| `~/.dsh-codex/install-receipt.json` | Private source/installed hashes and backup metadata; `0600` |
| `~/.dsh-codex/backups/` | Retained installation and global-routing backups |

Existing profiles and patches are never reset. Only missing profile directories are
initialized. `.env` files are neither copied into the skill nor modified in the
private config directory.
Runtime artifacts live under the configured `DSH_HOME/.codex-dsh-wrapper/runs/`.
The installer neither copies nor collects them; upgrading does not trigger historical GC.

## Verification

Run the isolated installer suite first. It uses temporary HOME/dest/config and fake
`dsh` commands; it does not touch daily config and does not require network or a
model:

```bash
python3 scripts/test_install.py -v
```

Readiness checks do not call a model:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh/scripts/doctor.py" \
  --config "$HOME/.dsh-codex/bridge.json" --cwd "$PWD"
```

The wrapper boundary suite includes an optional official `--dump-config` lane:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh/scripts/test_run_dsh.py" \
  --official-config "$HOME/.dsh-codex/bridge.json" -v
```

These checks cover installation, protocol boundaries, and configuration composition.
The lifecycle implementation also received separate real DeepSeek validation through
native Codex launchers: bounded return values, same-session continuation, protected
evidence retention and explicit closeout. An outside-workspace file-writing smoke
was denied by the existing sandbox and was explicitly abandoned; permissions were
not expanded. Fault and concurrency cases use controlled fixtures. See the
[acceptance record](docs/testing/artifact-lifecycle-acceptance.md) for review outcomes,
earlier validation and limits. `harness_completed` does not mean task acceptance.

## Run a task

The full operating guide, progress semantics, error codes, and recovery rules are in
[`references/usage.md`](references/usage.md). First prepare an owned run, then use
the returned `run_dir` in the execution command:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh/scripts/manage_dsh.py" prepare \
  --config "$HOME/.dsh-codex/bridge.json" --cwd /absolute/task/workspace

python3 "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh/scripts/run_dsh.py" \
  --config "$HOME/.dsh-codex/bridge.json" \
  --cwd /absolute/task/workspace \
  --run-dir /absolute/owned/run \
  --task-file /absolute/owned/run/scratch/task.txt
```

Add `--profile`, repeated `--patch`, `--session-id`, `--timeout`, and the
prepare-returned status file as needed. Explicit `--timeout` is a hard budget;
bridge `hard_timeout_seconds` defaults to `null`, so ordinary runs are not silently
killed by a wall-clock deadline.

Harness completion leaves acceptance pending. After independent acceptance and delivery,
the main agent runs `manage_dsh.py finalize --run-dir DIR --disposition accepted --delivered`.
Explicit abandonment uses `--disposition abandoned`; failed or UNKNOWN work retains recovery
material. Finalize reclaims owned scratch. Ordinary diagnostics become eligible seven days
after closeout, with bounded automatic passes and `gc --dry-run` / `gc` commands.
See [artifact lifecycle](references/artifact-lifecycle.md) for protection, retries and
housekeeping warnings. Legacy calls without `--run-dir` remain unmanaged.

## Repository layout

```text
SKILL.md                 short Codex delegation workflow
LICENSE, VERSION         installed with the skill for release identification
references/usage.md      full operation, errors, progress, and support notes
agents/openai.yaml       skill metadata
scripts/install.py       preserve-first installer and migration
scripts/test_install.py  isolated fake-dsh installer tests
scripts/run_dsh.py       headless launcher with schema-2 supervision
scripts/supervision.py   bounded status/control helpers
scripts/manage_dsh.py    prepare, finalize, GC, status and cancellation CLI
scripts/artifacts.py     owned run leases and bounded artifact housekeeping
scripts/doctor.py        readiness checks without a model request
examples/                public managed-block and launcher templates
```

The installer treats a source archive as a plain directory; it does not require
`.git`.
