# Runtime compatibility checks

## Target snapshot (2026-11-05)

- Codex CLI **0.166.0**, the npm `@openai/codex` `latest` tag at verification time.
  The alpha tag was 0.168.0-alpha.3; alpha was not selected or tested.
- DSH **0.2.2-rc.1**, already installed, matched `@deepseek-ai/dsh` `next`
  and the newest upstream release. The npm `latest` tag remained 0.2.1-rc.5;
  do not downgrade an existing next-channel installation merely to match that tag.
- Linux x86_64, Node 22.22.1, Python 3.10.22. Other platforms are not covered.
- Skill **0.2.1** includes the terminal metadata checks described below.

Resolve tags again for a future upgrade; these versions are evidence, not permanent
minimum versions. The installer does not upgrade either CLI.

## DSH terminal events

The current `@deepseek-ai/dsh-headless` projection emits `sessionId` and `reason`
in the terminal `final` event as well as lossless `text`. When present, these
fields must agree with the opening session and the preceding durable turn end.
Malformed or contradictory terminal metadata fails protocol validation. Older
streams without those fields remain supported. Compare reason kinds, not raw
error text that may have been truncated or contain private data.

Continue to require ordered events, completed durable turn, accepted final text,
and a consistent process exit. A completed Harness run with tool errors or
truncated evidence still requires independent task acceptance.

## Repeatable checks

Run the offline suite, then opt into installed-package checks (no model request):

```bash
python3 -m unittest discover -s scripts -p 'test_*.py' -v
python3 scripts/test_run_dsh.py --official-config "$HOME/.dsh-codex/bridge.json" -v
python3 scripts/test_doctor.py --official-config "$HOME/.dsh-codex/bridge.json" -v
python3 scripts/doctor.py --config "$HOME/.dsh-codex/bridge.json" --cwd "$PWD" --network
```

For installation, use a temporary destination and config home with the actual
Node/package command. Verify initialization, second-install idempotence, and
preservation of existing profiles. Before updating a live installation, back up
its skill tree and hash its bridge, profiles, patches and unrelated Codex config.
Afterward, verify the hashes and source/installed file equality.

For Codex, use a fresh `codex app-server` process and `skills/list` with
`forceReload: true`. The intended skill must be enabled without loader errors;
shared/private copies must retain their configured enablement. Verify launcher
TOML identity and inherited settings against the installed version. The native
subagent tool exposed by the current session remains the invocation authority;
a CLI version or a loader PASS alone does not prove native delegation.

Real model acceptance is separate: prepare an owned run, delegate via an ordinary
native launcher, have Harness read a synthetic input and write a small result,
and independently check the result. Resume the same session using a fresh owned
run with identical home/cwd/profile/ordered patches, then verify retained context
and the second result. Preserve errors and unknown outcomes; never replay an
uncertain model request automatically. Finalize only after acceptance/delivery.

## Sources

- [Codex custom agent schema](https://learn.chatgpt.com/docs/agent-configuration/subagents)
- [DSH v0.2.2-rc.1 release](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.2-rc.1)
- Installed `@deepseek-ai/dsh-headless/lib/types/json-stream.d.ts` and its
  `projectJsonRun` implementation, resolved from the selected package installation.
  Bundled JavaScript filenames contain build hashes and are not stable API paths.

Execution results for this update are recorded in
`docs/testing/compatibility-2026-11-05.md` in the source repository. Documentation
of a check is not evidence that it passed.
