<!-- codex-subagents-dsh:begin (managed block; edit outside these markers) -->
## Subagent routing: DSH DeepSeek-V4.1-Flash Max

Every subagent task, across built-in/custom roles, skills, plugins and project workflows,
must run through `codex-subagents-dsh` on DSH DeepSeek-V4.1-Flash Max. The main agent
defines the task, permissions, cwd, acceptance criteria, and independently verifies the result.

- Read `{{SKILL_MD}}` before delegating. The launcher runs `{{RUN_DSH}}`.
- Bridge config: `{{BRIDGE_JSON}}`. The defaults are profile `codex-dsh`,
  `deepseek-official / deepseek-flash / max` (DeepSeek-V4.1-Flash Max), and
  `default_patches=[]`. Verify the effective profile/patch selection before delegation;
  report a mismatch rather than silently selecting another model. Change this route,
  execution mode, profile or patches only when the user explicitly requests it.
- Specialized role names describe the Harness task; pass their instructions to an ordinary
  launcher instead of invoking a role that executes work natively.
- Native launchers inherit Codex's resolved model settings; the Harness profile selects
  the actual task model. If a native model is rejected before Harness starts, report
  that startup failure separately and inspect the launcher or global defaults.
- Use an ordinary native Codex subagent launcher. Pass the full task, absolute cwd, allowed
  operations, acceptance criteria, and optional profile, ordered patches, session, timeout,
  and the owned run directory/status file returned by `manage_dsh.py prepare`.
- Keep `explorer` read-only and `worker` limited to authorized changes. The launcher prepares
  the task, starts the process, waits, queries or cancels through the owner entry point, and
  returns evidence. It does not recursively delegate or write the target artifact itself.
- Prepare one owned run per invocation and pass `--run-dir`. Put temporary inputs in its
  scratch directory or use stdin. After independent acceptance and delivery, the main agent
  runs `manage_dsh.py finalize --run-dir DIR --disposition accepted --delivered`; explicit
  abandonment uses `--run-dir DIR --disposition abandoned`. Preserve recovery material while pending or UNKNOWN. Check
  housekeeping warnings separately; ordinary closed-run diagnostics have seven-day retention.
- Report Harness completion separately from task acceptance. Do not automatically replay an
  unknown model request or treat a heartbeat as task progress. Without a native subagent tool,
  native delegation is NOT_VERIFIED.
- This routing applies to all task and agent types. Report missing tools, credentials,
  permissions or Harness failures; never silently replace Harness with GPT execution.
  Preserve the existing main model, permissions, approval and proxy policies.
<!-- codex-subagents-dsh:end -->
