# Codex 与 DeepSeek Harness 兼容性记录

## 0.2.5 · 2026-12-14

[0.2.4 标签的 Python 3.10 检查](https://github.com/kl3574/codex-subagents-dsh/actions/runs/49247676506)在注入状态文件故障时遇到 `FileExistsError`。测试先删除状态文件、随后建立链接，期间后台发布者可能重建同名文件。主分支的同一提交通过了检查。保留 `v0.2.4` 标签供追溯，跳过该版的 GitHub Release。

0.2.5 让模拟 Harness 等待链接替换后才发送首个事件。测试原子替换目录项，并核验 `STATUS_FILE_REPLACED`、应答保留、链接与目标完好。与 0.2.4 相比仅变更该测试、版本号和本页。下表的真实模型调用属于 0.2.4 验证，未在 0.2.5 重放。

## 0.2.4 · 2026-12-14

**适配器 0.2.4 在 Linux x86_64 上通过以下检查。** 升级基线为 `v0.2.3`（`32b1479`）。版本来源和复测命令见[升级清单](../../references/upgrade-checklist.md)。下表仅记录该环境的实测结果。

| 项目 | 实测结果 |
|---|---|
| 主代理 | Codex CLI 0.177.4。新 app-server 的 `config/read` 返回 `gpt-6.3-astra`、`persistent`。新进程只加载一次 AGENTS 受管区块 |
| 技能发现 | `skills/list` 强制刷新后错误为 0。只启用预期的桥接器副本。三个受管 launcher 均无根级模型、推理强度或服务层级固定值 |
| DSH | 测试时 npm `latest` 为 0.3.0-rc.1。旧固定 Node 22.22.1 触发 `NODE_ENGINE_MISMATCH`。改用 26.13.1 后通过。原 DSH 入口、两个 profile、补丁和 Codex 配置保留 |
| 配置与环境 | `codex-dsh` 和 `codex-dsh-review` 均合成为 `deepseek-official / deepseek-flash / max`，补丁为空。实测只读沙箱拒写。无认证网络探测返回 401，仅证明端点可达 |
| 安装 | 用官方包在隔离 HOME 验证首次安装、自定义 CODEX_HOME、从 0.2.3 升级及重复安装。私有安装的 24 个分发文件与源码逐字节相同。重复执行无更新 |
| 回归 | 启用已安装包的 Python 3.10、3.12、3.14 各通过 158 项。另在 Python 3.12 跑纯离线套件，149 项通过，9 项按条件跳过。已安装 headless 的实际 JSON 投影器接受合成输入，测试覆盖可选用量和结构化工具错误 |
| 真实委派 | 两个独立原生启动器分别执行一次调用。第一轮读取合成数据并写入结果。第二轮换用新运行目录，复用同一会话，按要求更新结果并恢复仅在首轮给出的标记。主代理回读文件、复算并核对标记 |
| 运行收尾 | 两轮各发生一次 read 和一次 write。自然退出，工具错误和截断均为零。验收交付后分别 finalize，`inspect` 复核为 `closed / accepted`，清理完成且无警告 |

测试覆盖了真实默认 profile 的短任务与续接。审查 profile 仅验证合成。模型名称根据官方 ID 映射和有效配置判定，未截获请求内容。真实取消、硬超时、进程树和七天回收故障仅有模拟覆盖。Windows、macOS、Codex alpha、其他权限组合和任意长任务未验收。

## 历史结果与未关闭的限制

- **2026-11-11**　Codex 0.167.1、DSH 0.2.2-rc.1、适配器 0.2.2。150 项测试及两轮小任务通过。保护文件中 14/15 一致，全局 `config.toml` 哈希变化来源未确认，保留 `PARTIAL`。当时没有足够快照作归因或回滚。
- **2026-11-05**　Codex 0.166.0、DSH 0.2.2-rc.1、适配器 0.2.1。Python 3.10 和 3.14 各 150 项通过。新增可选 `final.sessionId` 与 `final.reason` 校验，保持旧流兼容。读写与恢复小任务通过，33 个受保护文件哈希不变。另一次只读审查在 240 秒时超时，标记 `TIMED_OUT / NOT_VERIFIED`。另一次实施在 360 秒时超时，补丁由主代理复查，Harness 执行仍为 `TIMED_OUT`。

两份完整旧记录保存在 `v0.2.3` 的 Git 对象中。要恢复精确历史，在源码仓库执行

```bash
git show v0.2.3:docs/testing/compatibility-2026-11-05.md
git show v0.2.3:docs/testing/compatibility-2026-11-11.md
```

历史主机曾使用 Node 22.22.1。既往短任务成功不能替代现版的 `engines.node` 检查。原始运行记录、恢复材料与凭据均不随文档分发。
