---
name: codex-subagents-dsh
description: 通过原生 Codex 启动器把获准的子任务交给 DeepSeek Harness。用于核对模型路由、启动或续接任务、排查运行异常、验收收尾和升级桥接器。
---

# 用 DeepSeek Harness 执行子任务

先分清自己的角色。**主代理**负责授权、调度、独立验收与交付。**原生启动器**只管理指定进程。**Harness** 在自己的会话中完成目标任务。维护、诊断和查询状态无需发起模型请求。

## 主代理派发前

1. 确定可独立验收的任务，写清绝对工作目录、允许读写的路径、禁做操作、交付物和可复现的验收方法。只读探索与实现分开。并行写入范围不得冲突。
2. 在目标目录核对实际配置。下文使用默认私有安装位置。自定义安装以加载到的本技能目录和配置路径为准。

```bash
scripts="${CODEX_HOME:-$HOME/.codex}/skills/codex-subagents-dsh/scripts"
config="$HOME/.dsh-codex/bridge.json"
workdir="$(pwd -P)"
python3 -B "$scripts/doctor.py" --config "$config" --cwd "$workdir" --profile codex-dsh-review
```

检查 `configurations` 中的默认 `codex-dsh` 和 `codex-dsh-review`。预期为 `deepseek-official / deepseek-flash / max`（DeepSeek-V4.1-Flash Max），默认补丁为空。用户指定其他组合时核对所选 profile 和有序补丁。第一次派发和选择、配置或环境变化后复查。`PARTIAL` 需逐项看 `failures` 与 `unverified`。配置不符或关键检查失败时报告原因，保留用户的模型、权限、审批和代理设置。

3. 仅在准备提交一项已获准的调用时执行一次。已有 Tower 或上级提供的目录时直接沿用。

```bash
python3 -B "$scripts/manage_dsh.py" prepare --config "$config" --cwd "$workdir"
```

4. 保留 `run_id`、`run_dir`、`status_file` 和清理警告。按当前工具的实际参数创建普通原生 launcher。支持时使用 `fork_turns="none"`。把完整任务、专用角色约束、上述路径和本次明确选择的参数写进消息。原生模型继承 Codex 设置，Harness 使用自己的 profile。工具缺失时报告 `NOT_VERIFIED`。原生启动失败时先查角色和 Codex 配置，不切换模型或自行替代委派。

## 原生启动器

- 核对主代理指定的路径与选择。没有受管目录时先按上节准备一次并回传句柄。临时任务写入 `scratch/` 或通过 stdin 传入。不得递归委派、变更权限、修改目标产物或自行验收。
- 按[调用约定](references/usage.md)运行一次 `scripts/run_dsh.py`。用同一个句柄等待、查询或请求取消。只回传任务所需的结果、会话和运行编号、错误、清理状态及证据位置。遇到请求失败或状态未知，保留现场并告知主代理，禁止自动重放。

## 主代理跟进与收尾

- 一次观察到期后查原运行。心跳只证明监督进程存活。上下文压缩或恢复后，按原目标和未完事项继续，核对原任务的状态及产物，再决定下一步。已结束会话的后续任务要重新 `prepare`，只复用经核对的 `session_id`。
- 独立核对文件、差异和测试。分开报告 `harness_completed`、工具错误、任务验收与未验证范围。诊断被截断时回查原始产物。
- 验收并交付后由主代理执行 `manage_dsh.py finalize --run-dir DIR --disposition accepted --delivered`。明确放弃用 `--disposition abandoned`。待定或 `UNKNOWN` 保留恢复材料。核对收尾和清理警告，详见[产物管理](references/artifact-lifecycle.md)。

安装、升级或排查兼容性时读 [README](README.md) 和[升级清单](references/upgrade-checklist.md)。
