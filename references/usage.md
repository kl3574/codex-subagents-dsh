# 调用、观察和恢复

主代理的派发顺序见[技能入口](../SKILL.md)。下列命令由已获准的原生启动器执行。安装与迁移见 [README](../README.md)。

## 启动一次

从主代理接收 `config`、`workdir` 和 `prepare` 返回的 `run_dir`、`status_file`。将完整 UTF-8 任务写入本次 `scratch/task.txt`，权限设为 0600。先确认目标目录与允许操作，再执行一次。

```bash
scripts="${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh/scripts"
python3 -B "$scripts/run_dsh.py" \
  --config "${config:?}" --cwd "${workdir:?}" --run-dir "${run_dir:?}" \
  --task-file "$run_dir/scratch/task.txt" --status-file "${status_file:?}"
```

也可用 `--task-file -` 从 stdin 传入，或只读借用已有文件。受管运行可省略 `--status-file`。显式指定时必须与本次目录匹配，文件尚未创建且父目录已存在。不要把任务、密钥或自由文本拼成 shell 命令。保留原始工作目录、网络、沙箱和审批策略。

| 可选参数 | 何时使用 |
|---|---|
| `--profile NAME` | 本次明确选择已有 profile。审查角色本身不会切换 profile |
| `--patch /absolute/file.yml` | 可重复，保持传入顺序。先应用 profile 自身配置，再应用 `default_patches`，最后应用本次补丁 |
| `--session-id ID` | 续接一个已停止且选择一致的会话。每轮创建新的受管目录 |
| `--timeout SECONDS` | 明确要求本轮总时限时传入有限正数秒。观察工具的等待窗口不改变这个时限 |

持久模型配置在 `profiles/<profile>/cordis.patch.yml`。同一配置行的 `config` 整块替换，指定覆盖时保留 `provider`、`model`、`reasoningEffort`。更换 profile 仍继承默认补丁。`patches/max.yml` 仅供明确选择。`--from-default-profile` 会替换目标 profile，只用于首次初始化或明确授权的重建。

## 查原运行

```bash
python3 -B "$scripts/manage_dsh.py" status --status-file "${status_file:?}"
```

核对 `run_id`，再读 `state`、`reason`、`identity_verified`、`fresh` 和 `terminal`。

| 观察 | 下一步 |
|---|---|
| `RUNNING`，心跳更新 | 监督进程仍可写入。结合 `last_event_at`、工具或步骤结束时间查看活动，独立检查产物判断进度 |
| `SUSPECTED_STALL` | 超过静默阈值。查询当前工具、实际差异与错误。等待同一次调用，无需单凭静默终止 |
| `UNKNOWN`、缺失、身份不符或观察超时 | 检查原生启动器与该运行目录。保留恢复材料，禁止自动重发或删除。诊断过期后可查[收尾回执](artifact-lifecycle.md) |
| `FAILED`、`CANCELLED`、`TIMED_OUT`、`INTERRUPTED` | 核对原始错误、停止情况及已产生的结果，再决定是否继续获准的工作 |
| `CLEANUP_FAILED` | 分开检查已捕获结果和进程清理异常，保留现场 |
| `COMPLETED` | 回读目标文件、测试和工具错误，再独立验收 |

用户要求取消时，由 owner 请求 `manage_dsh.py cancel --status-file PATH --reason user_cancelled`。只接受身份已验证、心跳新鲜的活动运行。命令写入与本次运行绑定的单次请求，由拥有子进程的 wrapper 执行关停。继续查状态直到确认结果。不要直接向记录的 PID 发信号。

管理命令返回单行 JSON。退出 0 表示命令成功，`state` 仍可能为 `UNKNOWN`。2 表示参数、配置或安全检查拒绝，3 表示状态不可用，4 表示拒绝取消，5 表示取消请求已存在或无法写入，6 表示产物清理部分失败。

## 恢复会话

恢复观察时继续用原来的 `status_file`。续接新任务时使用上次返回的真实 `session_id`，保持 DSH home、工作目录、profile 和有序补丁一致。每次重新 `prepare`。已有 wrapper 记录会先校验选择，外部会话能否续接由 Harness 的来源和 preset 约束决定。新消息不会实时注入正在运行的 headless 调用。

## 读执行结果

- `protocol_completed` 要求同一 session 内的 turn 配对、末轮 `reason.kind=completed`、有效 final 和正常协议顺序。若有 `final.sessionId` 与 `final.reason`，核对身份和原因。旧流允许省略。中间文本被上游截断时，明确标明一致性检查的局限。
- `result_available` 表示已捕获有效末轮结果。即使之后退出或清理失败也要保留 `answer`。分别读取 `process_exit_code`、`wrapper_exit_code`、`harness_completed`、`tool_errors` 和 `artifacts.state`。
- 官方 JSON 流在消息提交后才投影正文。工具结果可携带结构化 `error`，`step_end.usage` 可以省略。缺失用量不能按零计算。工具错误可能与正常 final 并存。执行成功后仍需检查业务验收条件。
- 已有 completed 和 final 但进程或管道未退出时，查看 `finalization.timed_out`、`cleanup.status`、`cleanup.diagnostics` 和 `error.category`。进程清理与验收后的文件清理分开处理。

| wrapper 退出码 | 含义 |
|---|---|
| 0 | Harness 执行完成，待验收 |
| 2 / 3 / 4 | 配置或输入错误 / 启动失败 / 认证错误 |
| 5 / 6 / 7 | 协议错误 / 硬预算到期 / 中断或信号 |
| 8 / 9 / 10 | Harness 失败 / 资源上限 / session 选择不符 |
| 11 / 12 / 13 | 本地 I/O 或监督异常 / owner 取消 / 进程收尾异常 |

## 配置与限制

`bridge.json` 的 schema 2 使用绝对 `dsh_command` 数组、`dsh_home`、`log_dir` 和默认选择。默认 `hard_timeout_seconds=null`。`heartbeat_seconds=5`、`stall_warning_seconds=300`、`shutdown_grace_seconds=10`、`finalization_grace_seconds=10` 分别控制心跳、静默告警、关停和末轮收尾。schema 1 仍使用旧 `timeout_seconds`。升级先审阅原值。

默认任务、stdout、stderr、单行、回答、日志与事件数上限分别是 1 MiB、16 MiB、4 MiB、1 MiB、256 KiB、2 MiB 和 100000。字段为 `max_task_bytes`、`max_stdout_bytes`、`max_stderr_bytes`、`max_line_bytes`、`max_answer_bytes`、`max_log_bytes`、`max_events`。日志超预算会轮转或降级，其他资源超限可终止执行。`log_complete=false`、`log_degraded`、`log_truncated` 或 `upstream_truncated` 时说明缺口。

## 凭据和诊断

先核对桥接器选中的可执行文件与 profile。headless 读取密钥时，启动环境优先于工作目录的 `.env`，然后是 DSH home 的 `.env`。已导出的空值可能遮蔽后备来源。GUI 登录状态无法证明 headless 已认证。仅检查来源和可用性，不打印密钥、认证头、环境、原始 stderr 或私有 session 日志。

日志摘要只保存有界元数据。Harness 自身的历史、最终回答和目标文件仍可能含业务数据。对外只报告所需结果和脱敏的 `error.category`、`error.code`。认证失败或请求状态不明时不要自动重试。
