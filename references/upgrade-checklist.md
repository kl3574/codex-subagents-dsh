# 升级 Codex 或 DeepSeek Harness 后如何复查

## 确认实际运行的版本

2026-12-14 在 Linux 上核对的组合是 [Codex CLI 0.177.4](https://github.com/openai/codex/releases/tag/rust-v0.177.4)、[GPT-6.3 Astra](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra) 的 [Persistent 模式](https://learn.chatgpt.com/docs/long-running-work)、[DSH 0.3.0-rc.1](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.3.0-rc.1) 和 DeepSeek-V4.1-Flash Max。DSH 的 npm `latest` 当天指向候选版。适配器版本见 `VERSION`，实测与缺口见源码仓库 `docs/testing/compatibility.md`。以后升级要重新取证。

```bash
codex --version
dsh --version
node --version
python3 --version
npm view @openai/codex dist-tags --json
npm view @deepseek-ai/dsh dist-tags --json
```

1. 用 `doctor.py` 检查实际 `bridge.json` 中的 `dsh_command`、可执行文件版本、profile 和补丁。终端的 PATH 可能指向另一套 Node 或 DSH。检查安装包的 `engines.node`。当前 [CLI 包清单](https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/dsh-v0.3.0-rc.1/apps/cli/package.json) 要求 `^24.22.3 || >=26.13.1`，已验证 Node 26.13.1。旧包缺少声明时安装器才使用历史下限 22.19.0。
2. 拒绝 `NODE_ENGINE_MISMATCH` 的组合。确认同一 DSH 入口与兼容解释器后，按 [README](../README.md) 显式修正命令。若为 `NODE_ENGINE_UNSUPPORTED`，先确认新范围语义并补边界测试。不要靠降低最低版本、切模型或放宽权限绕过。
3. 从新进程读取 Codex 的有效模型和推理设置。此组合的值为 `gpt-6.3-astra`、`persistent`。保持 launcher 继承。独立查看 DSH 合成的 `deepseek-official / deepseek-flash / max`，并以[官方更新记录](https://api-docs.deepseek.com/updates/)和已安装模型映射解释模型 ID。角色、模型自述和进程心跳都不足以证实 API 实际调用。
4. 改动前记录源码版本、工作区改动、私有与共享安装路径、分发清单、配置和 profile 哈希。只在私有位置保留必要备份。禁止把凭据、原始会话或完整配置写入公开报告。

## 变更定位

| 改变的接口 | 查哪里 | 复验重点 |
|---|---|---|
| Codex 的技能加载、原生角色和工具参数 | `examples/`、`install.py`、当前会话 schema | 实际私有路径、唯一启用副本、角色身份、无模型硬编码、独立上下文 |
| npm 布局、Node 依赖、headless 初始化 | `dsh_runtime.py`、`install.py`、`doctor.py` | 固定命令与自动发现均验证，首次安装、重复安装、冲突保护、回滚 |
| 模型、环境、代理、沙箱 | `doctor.py` 的 `NODE_PROBE` 和选中包的官方实现 | 默认和指定组合、真实拒写、网络可达性分别记录 |
| [headless CLI](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.3.0-rc.1/packages/bundle/headless/README.md) 与 [JSON 事件](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.3.0-rc.1/packages/bundle/headless/src/json-stream.ts) | `run_dsh.py` 的 `prepare`、`ProtocolParser`、`BoundedLog` | stdin、profile、补丁顺序、session、可选 usage、工具错误、截断、末轮原因和进程退出一致性 |
| 状态、取消、预算和恢复 | `supervision.py`、`run_dsh.py`、`manage_dsh.py` | 进程身份、等待到期、硬截止、未知状态不重放、已捕获回答保留 |
| 受管目录与清理 | `artifacts.py`、`test_artifacts.py` | 同会话新目录、交付、放弃、保留期、缺失状态与 `inspect` 回执 |

若协议变化，先从选定 CLI 通过 Node `createRequire` 定位依赖。核对 `TurnEndReasonMap`、`LlmFailure`、`final.sessionId` 和 `final.reason`。校验必要结构，避免比较会截断的原始错误文本。保留旧流、矛盾字段、错误末轮和提前退出用例。只在复现差异后调整实现。

## 不调用模型的回归

在源码根目录或完整安装目录执行。第一组可以没有 DSH。第二组用安装包检查官方配置合成、环境、沙箱和用合成输入生成的真实 JSON 事件。

```bash
unset CODEX_DSH_OFFICIAL_CONFIG
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s scripts -p 'test_*.py' -v
CODEX_DSH_OFFICIAL_CONFIG="$HOME/.dsh-codex/bridge.json" PYTHONDONTWRITEBYTECODE=1 \
  python3 -B -m unittest discover -s scripts -p 'test_*.py' -v
python3 -B scripts/doctor.py --config "$HOME/.dsh-codex/bridge.json" \
  --cwd "$(pwd -P)" --profile codex-dsh-review
```

- 记录通过、失败、跳过和未测项。需要探测端点且允许联网时再加 `--network`。HTTP 响应只能证明可达，不能证明密钥有效。
- 另用临时 HOME、自定义 CODEX_HOME 和真实 npm 入口做全新安装、旧版升级和幂等复装。对照原始快照，核对配置保留、三个角色、受管标记和共享文件。安装后比较所有分发文件字节。
- 用 `codex app-server generate-json-schema --experimental --out DIR` 核对当前协议。新进程按 `initialize → initialized → config/read → skills/list` 检查目标目录、`forceReload=true`、启用副本与加载错误。只保存必要字段。CLI 加载和当前宿主的委派能力分别检查。

## 获准后验证原生委派与恢复

在独立目录用合成数据做两轮验证。模型请求可能消耗额度。用[技能入口](../SKILL.md)规定的原生启动器执行。

1. 提供随机标识、整数数组和只在首轮提示出现的测试口令。要求读取输入、写出标识与总和，并记住口令。主代理从磁盘复算，检查工具错误、截断和自然退出。
2. 同一 home、cwd、profile 和有序补丁下，重新 `prepare`，只复用返回的 `session_id`。第二轮读取首轮结果，写出总和加一及口令。提示中不重复口令，禁止从日志或历史文件检索。
3. 比较两轮会话、不同运行编号和独立回读结果。执行、验收与[收尾](artifact-lifecycle.md)分开记录。失败或未知时保留原运行，不自动重发。未运行写 `NOT_RUN`，未能确认的能力写 `NOT_VERIFIED`。小样本无法证明长任务、全部权限组合或其他平台均可用。
