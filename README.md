# codex-subagents-dsh

A Codex skill that routes scoped subagent tasks through an ordinary native launcher
to **DSH DeepSeek-V4.1-Flash Max** (`deepseek-official / deepseek-flash / max`).
The launcher starts and observes Harness; the main agent independently accepts the result.

Version: **v0.2.3**. This release consolidates upgrade guidance and records the
2026-11-11 compatibility recheck. Runtime behavior is unchanged from v0.2.2.

| Need | Read |
|---|---|
| Delegate a task | [SKILL.md](SKILL.md) |
| Profiles, sessions, status, cancellation and errors | [Operating guide](references/usage.md) |
| Upgrade Codex or DSH | [Adaptation checklist and contract map](references/upgrade-checklist.md) |
| Accept results and reclaim owned artifacts | [Artifact lifecycle](references/artifact-lifecycle.md) |
| Latest dated validation | [2026-11-11 acceptance record](https://github.com/kl3574/codex-subagents-dsh/blob/v0.2.3/docs/testing/compatibility-2026-11-11.md) |

## Requirements and verified scope

- Linux/POSIX, Python 3.10+, Node 22.19+ and an existing real `@deepseek-ai/dsh` npm installation.
- Verified on 2026-11-11: Codex CLI **0.167.1**, DSH **0.2.2-rc.1**. Resolve release
  channels again for later upgrades; these are tested targets, not permanent minimum versions.
- Windows execution is refused; macOS is unverified.
- The dated functional check passed. Its global `config.toml` preservation check is
  **PARTIAL** because a hash change could not be attributed; the record retains that limitation.

The installer discovers the real npm entry and skips desktop shims that force their
own `DSH_HOME`. It does not download/upgrade either CLI, edit shell profiles, copy
`.env` files or call a model. A destination containing `.env` is rejected.

## Install or update

For a new source checkout:

```bash
git clone --branch v0.2.3 --depth 1 https://github.com/kl3574/codex-subagents-dsh.git
cd codex-subagents-dsh
```

For an existing checkout, first save local changes, then fetch and select the release:

```bash
git fetch --tags
git checkout v0.2.3
```

From that checkout, or the extracted release archive, install to the explicit
Codex-private destination:

```bash
python3 scripts/install.py \
  --dest "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh" \
  --config-home "$HOME/.dsh-codex"
```

Keep an existing installation's destination explicit. The installer's historical
no-argument destination is `~/.agents/skills/codex-subagents-dsh`, which may be shared
with other agents. Source archives need no `.git` directory.

| Option | When to use |
|---|---|
| `--enable-global-routing` | Install/update the managed global instructions and `default`, `explorer`, `worker` launchers |
| `--migrate-progress` | Existing schema-1 bridge: back it up and migrate to schema 2; the old default 300-second deadline is removed, custom deadlines retained |
| `--update` | After reviewing a managed-file conflict; backs up and replaces the conflicting files |
| `--adopt-existing-launchers` | With global routing enabled, after reviewing unrecognized custom roles that were otherwise preserved |
| `--dsh-command-json '["/absolute/node","/absolute/dsh/lib/bin.js"]'` | Automatic discovery cannot find the intended installation |

Fresh installations need no migration flag. A pre-receipt skill installation may
need `--update` after its conflicts are reviewed. Repeating an unchanged install is idempotent.

### Global routing and model inheritance

Add the global-routing flag to the installation command:

```bash
python3 scripts/install.py \
  --dest "${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh" \
  --config-home "$HOME/.dsh-codex" --enable-global-routing
```

This updates a managed block in `~/.codex/AGENTS.md` and the role instructions in
`~/.codex/agents/{default,explorer,worker}.toml`. These global paths currently use
`Path.home()/.codex`; a custom `CODEX_HOME` deployment needs separate path verification.

Managed role files shed root-level `model`, `model_reasoning_effort` and `service_tier`
pins while preserving unrelated fields. Native launchers inherit Codex settings;
the actual task model comes from the DSH profile. A native-model startup rejection
occurs before Harness and must be reported separately.

Specialist names describe Harness tasks, not native workers that execute them directly.
Check the effective profile/patch selection before delegation; only an explicit user
choice changes the prescribed route. Existing profiles remain user-owned, so installation
does not silently rewrite a mismatched model. The routing is an instruction/configuration
contract, not a hard barrier against manual CLI overrides.

Unrecognized launchers produce `PARTIAL` and remain untouched unless explicitly adopted.
Changed files are backed up; unsafe or ambiguous legacy instructions are not overwritten.
Without the routing flag, global Codex instruction/role files are not read or written.
Separately installed skills retain their own files. Start a new Codex session to reload instructions.

## Installation state

| Location | Contents |
|---|---|
| Explicit `--dest` | Skill, references, examples and scripts; unknown user files are retained |
| `config-home/bridge.json` | Private schema-2 bridge (`0600`) with the resolved Node/DSH command |
| `config-home/profiles/` | Missing `codex-dsh` / `codex-dsh-review` initialized from the official headless template; existing profiles retained |
| `config-home/patches/max.yml` | Optional max overlay; not added to `default_patches=[]` |
| `config-home/install-receipt.json`, `backups/` | File hashes, install metadata and replacement backups |

Existing credentials, profiles and patches are preserved. Runtime artifacts live under
`DSH_HOME/.codex-dsh-wrapper/runs/`; installation performs no historical GC.

## Verify and run

Offline regression (no credentials/model required):

```bash
python3 -m unittest discover -s scripts -p 'test_*.py' -v
```

This skips optional installed-DSH checks. The [upgrade checklist](references/upgrade-checklist.md)
provides the full configuration, loader, isolated-install and real-session validation sequence.
Readiness alone is not model authentication or task acceptance.

Prepare one owned run and pass the returned directory to the launcher:

```bash
python3 scripts/manage_dsh.py prepare \
  --config "$HOME/.dsh-codex/bridge.json" --cwd /absolute/task/workspace

python3 scripts/run_dsh.py \
  --config "$HOME/.dsh-codex/bridge.json" --cwd /absolute/task/workspace \
  --run-dir /absolute/owned/run --task-file /absolute/owned/run/scratch/task.txt
```

The ordinary Codex subagent performs the second command as described in `SKILL.md`.
A direct shell call does not establish native-delegation acceptance. After independent
acceptance and delivery, the main agent closes the run:

```bash
python3 scripts/manage_dsh.py finalize \
  --run-dir /absolute/owned/run --disposition accepted --delivered
```

For failures, recovery, explicit abandonment and diagnostic retention, follow the
[artifact lifecycle](references/artifact-lifecycle.md). The operating guide owns the
remaining CLI options and error semantics.
