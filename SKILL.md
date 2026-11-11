---
name: codex-subagents-dsh
description: 把明确、限定范围的子任务通过普通 Codex subagent 交给独立 DeepSeek Harness headless 进程；支持持久/单次 profile、有序 patch、session 恢复、硬预算与可选状态观察。
---

# codex-subagents-dsh

主 agent 定义任务、权限和验收；普通 subagent 只启动本技能的
`scripts/run_dsh.py` 并回传结果。Harness 拥有自己的模型、上下文、工具和 session。
所有角色、技能和插件的 subagent 委派统一使用 DSH **DeepSeek-V4.1-Flash Max**；
原生 launcher 仅负责启动、观察和回传，不直接执行目标任务。
完整操作、进度/错误语义和恢复规则见 [references/usage.md](references/usage.md)。

## 安装与兼容性维护

更新已有安装时显式复用已加载技能目录作为 `--dest`，并复用 bridge 所在的
`--config-home`；Codex 私有安装通常位于 `${CODEX_HOME:-$HOME/.codex}/skills`。
安装器无参数目标仍是共享目录，不能据此覆盖其他 agent 的共享副本。保留已有
profile、模型和有序 patches。升级校验与当前版本边界见
[升级适配清单](references/upgrade-checklist.md)。

## 主 agent

1. 明确任务、绝对 cwd、允许的操作、验收条件，以及可选的 profile、按序 patch、
   session_id、timeout 和状态文件。默认配置 `~/.dsh-codex/bridge.json`，profile
   `codex-dsh`，模型 `deepseek-official / deepseek-flash / max`
   （DeepSeek-V4.1-Flash Max），
   `default_patches=[]`。首次派发或配置/patch 变化后，用 doctor 的合成结果核对
   实际选择；不匹配时报告，除非用户明确另行指定，否则不切换模型。
2. 检查当前会话真实提供的原生 subagent 工具 schema；使用普通 launcher，支持
   `fork_turns="none"` 时使用它。工具名/字段变化时按实际 schema 调整，不依赖自定义
   角色。原生启动器使用 Codex 解析后的默认模型与推理设置，不固定模型名称；
   实际任务模型由 Harness profile 选择。若启动器先报模型不受支持，先检查原生
   角色或全局默认配置；这时尚未进入 Harness。全局安装与旧角色迁移见
   [README](README.md)。
3. 先用 `scripts/manage_dsh.py prepare --config CONFIG --cwd CWD` 创建独立受管运行，
   再把返回的 `run_dir` 和 `status_file` 交给启动器。仓库文件、借用输入和最终交付物
   不属于 scratch；恢复所需材料保留到明确收尾。详见
   [产物收尾](references/artifact-lifecycle.md)。发送完整消息；技能位置取自已加载技能的 base directory，路径按
   `Path.home()` 动态解析：

   ```text
   执行角色：你是普通 Codex subagent，直接执行本任务，不再递归委派。
   先读技能：<skill-dir>/SKILL.md
   配置：<home>/.dsh-codex/bridge.json
   cwd：<绝对工作目录>
   Harness 任务：<完整任务>
   本次 profile：<省略表示默认>
   本次 patches：<按应用顺序列出绝对路径；默认空>
   session_id：<新会话省略；恢复时用上次返回值>
   timeout：<显式硬预算秒数；省略时使用 bridge 的 hard_timeout_seconds（默认 null）>
   run_dir：<prepare 返回的受管目录>
   status_file：<prepare 返回的状态路径>
   允许操作：<具体文件/目录与允许的命令>
   验收条件：<实际产物或可核验结果>
   将任务通过 stdin 或 run_dir/scratch 中 0600 的 UTF-8 文件传入 scripts/run_dsh.py；
   必须传 --run-dir；
   等待结束并返回完整结构化结果，不要代写目标产物。
   ```

4. 有其他独立工作时继续推进，依赖结果时等待同一 subagent。调用工具的等待窗口到期
   只表示本次观察结束，不是任务失败。运行中可用 `scripts/manage_dsh.py status --status-file PATH`
   查询；需要时用 `cancel --status-file PATH --reason user_cancelled` 请求取消。
   状态查询、取消和恢复观察都不重新提交任务；不要启动第二个 session 重跑。
5. 独立检查实际文件、差异或命令结果，分别报告 **Harness 完成状态**、
   **任务验收状态** 和 **未解决的工具错误**。`harness_completed` 只表示执行层完成，
   不证明验收通过；认证或模型请求失败时不要自动重试业务请求。
6. 验收并交付后，由主 agent 执行 `manage_dsh.py finalize --run-dir DIR
   --disposition accepted --delivered`；明确放弃时使用 `--disposition abandoned`。
   这是主 agent 的正常收尾步骤，无需另请用户逐次批准。待验收、失败、取消、超时
   与 UNKNOWN 运行保留恢复材料；UNKNOWN 不能破坏性收尾。检查收尾记录中的清理状态，
   将清理问题与 Harness 执行结果、任务验收分别报告。

没有原生 subagent 工具时，可以安装、诊断和直接运行 Harness，但原生委派验收标为
`NOT_VERIFIED`；直接执行证据不能替代原生 subagent 证据。

## 执行 subagent

1. 读 [references/usage.md](references/usage.md)，保持主 agent 的权限、范围、
   审批、网络代理和环境策略。
2. 使用主 agent 提供的受管目录；若尚未提供，先 prepare 并回报目录。将任务通过
   stdin 或该目录的 scratch 文件传入脚本，不再委派：

   ```bash
   python3 <skill-dir>/scripts/run_dsh.py \
     --config "$HOME/.dsh-codex/bridge.json" \
     --cwd /absolute/task/workspace \
     --run-dir /absolute/owned/run \
     --task-file /absolute/owned/run/scratch/task.txt
   ```

   可选 `--profile NAME`、重复有序的 `--patch /absolute/file.yml`、
   `--session-id ID` 和显式 `--timeout SECONDS`；受管状态路径自动选择，若显式传
   `--status-file`，必须使用 prepare 返回的路径。仅旧的未受管调用可另选新路径。
   默认 profile 与 `default_patches` 来自 bridge；本次覆盖不写回 profile。
3. 返回完整结构化结果及必要摘要，不输出 `.env`、完整环境、认证头或密钥。
   恢复 session 时保持相同 DSH_HOME、cwd、profile 和有序 patches；不自动重跑
   未知状态的模型请求，不自行代写目标产物。
   启动器保留受管文件，交由主 agent 验收后 finalize。
