# Codex / DSH 升级快速适配清单

本清单用于上游版本变化后的定位、验证与最小修复。先固定版本，再检查受影响的接口；
“版本号最新”“配置合成通过”“真实任务完成”是三个不同结论。
日期化结果见源码仓库 `docs/testing/`；[2026-11-11 记录](https://github.com/kl3574/codex-subagents-dsh/blob/v0.2.3/docs/testing/compatibility-2026-11-11.md) 包含当前验证范围与 PARTIAL 项。

## 1. 先确定实际版本与渠道

在目标环境运行，而不是复用旧报告的版本号：

```bash
codex --version
dsh --version
node --version
python3 --version
npm view @openai/codex dist-tags --json
npm view @deepseek-ai/dsh dist-tags --json
```

同时读取技能 `VERSION`、bridge 中的 `dsh_command`，对这个**实际命令**执行
`--version`。PATH 上的 `dsh` 可能是另一份安装或桌面 shim。

- Codex 稳定目标通常取 npm `latest`；`alpha` 单列，不将稳定版通过写成 alpha 通过。
- DSH 区分 `latest`、`next` 与 `alpha`；`latest` 也可能指向 rc 版本。
- 将敏感配置备份保存在私有目录并限制权限，再记录哈希；只有哈希不能解释后续键级变化。
  检出并发漂移时保留现状、单列保留性状态，不自动归因或回滚。
- 保存版本、时间、技能 Git SHA、已安装文件哈希及测试结果。上游 master 是调查入口，
  接受版本时以固定 tag/已安装包为准。没有自动升级两个 CLI 的步骤。

## 2. 已有适配与变更定位

| 接口/已有适配 | 本地修改入口 | 上游发生什么变化时重查 | 最短验证入口 |
|---|---|---|---|
| 普通 native launcher → DSH；所有角色使用 DeepSeek-V4.1-Flash Max，原生模型只运行启动器 | `SKILL.md`、`examples/global-agents.block.md`、`examples/launchers/*.toml` | 原生 spawn/fork/wait schema、自定义角色加载、父子上下文或权限继承变化 | 当前会话真实工具 schema + 新进程加载 + 原生委派烟测 |
| launcher 有 name/description/developer_instructions；移除旧 model/effort/service_tier pin，保留其它 TOML | `install.py` 的 `_assert_launcher_identity`、`_managed_launcher_text`、`LAUNCHER_MODEL_KEYS` | Codex 角色字段或继承规则变化 | `test_install.InstallerTests` 的 managed-launcher、adopt、TOML、rollback 用例 |
| CLI 参数及 stdin 任务、profile、有序 patch、DSH_HOME | `run_dsh.py:prepare` | `--profile`、`--patch`、`--json`、`--session-id`、stdin `-` 改变 | `SimulatedWrapperTests` 参数传递用例 + `OfficialCompositionTests` |
| NDJSON 顺序、会话身份、工具结果、末轮完成及进程退出一致性 | `run_dsh.py:ProtocolParser` | 新事件类型、turn/step 生命周期、status/tool_result 枚举、终端格式变化 | `SimulatedWrapperTests` 与真实工具读写 |
| v0.2.1 起核对可选 `final.sessionId` / `final.reason`；旧流可缺省；失败不能被 final 改成成功 | `_check_final_fields`、`_valid_turn_reason`、`_valid_llm_failure` | final 字段、TurnEndReasonMap、LlmFailure 变化 | `ProtocolParserTests`；保留旧流、错配、畸形、失败回归 |
| 上游中间文本截断与 lossless final 分开处理；有界日志不保存任务、工具原文、思考或最终回答 | `ProtocolParser`、`BoundedLog` | JSON 字符串/事件限额、截断标记、输出管道变化 | truncated-text、limits、LogRetentionTests；不要把截断审查结果当作验收 |
| 同 session 恢复绑定 home/cwd/profile/有序 patches | `prepare`、`_save_session` | DSH Session 恢复、模型重选、持久化兼容性变化 | session-resume 负例 + 真实两轮记忆/产物核验 |
| bridge schema 1→2 显式迁移；schema 2 默认无总时限；心跳只表示存活 | `install.py:_normalize_bridge`、`run_dsh.py:_hard_timeout/_supervise`、`supervision.py` | 超时、信号、进程树、流关闭、状态协议变化 | `test_supervision.py`；区分 TIMED_OUT、UNKNOWN、cleanup failure |
| 官方 headless 初始化、Node 最低版本检查、真实 npm entry 发现、已有 profile 保留 | `install.py:_discover_command/_official_profile`、`HEADLESS_BUNDLES`、`NODE_MINIMUM` | Node engines、headless bundles、生成文件、桌面 shim 改变 | `test_install.py` + 真实包隔离安装/重复安装 |
| doctor 调用所选包的环境、代理、配置合成和 sandbox 实现 | `doctor.py:NODE_PROBE`、`installation_root` | `dsh-app-boot`、`dsh-http-proxy`、Cordis、`dsh-sandbox-local` 导出/API 改变 | `test_doctor.py` 的 official lane + `doctor --network` |
| owned run、状态身份校验、取消、显式交付收尾与保留期 | `manage_dsh.py`、`supervision.py`、`artifacts.py` | PID/身份、目录/锁、session 存储或清理生命周期变化 | `test_artifacts.py`、CancellationAndStatusSafetyTests |
| 私有安装与共享副本隔离；修改前备份、receipt/hash、事务回滚 | `install.py`、全局 skills.config | Codex 技能发现目录、SKILL schema、重复技能启用规则变化 | isolated install + source/installed equality + fresh skills/list |

终端原因只比较 `kind` 与必要结构，不比较可能被截断或包含敏感内容的原始错误文本。

`*.py:符号` 表示先按符号搜索，不依赖将来会移动的行号：

```bash
rg -n 'class ProtocolParser|def prepare|def _check_final_fields|def _official_profile|LAUNCHER_MODEL_KEYS' scripts
```

## 3. 固定上游契约，避免猜测 API

Codex：先读 [自定义 agent schema](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agent-file-schema)
和 [release notes](https://github.com/openai/codex/releases)。
查看本机 `codex app-server --help`，再生成当前协议：

```bash
codex app-server generate-json-schema --experimental --out /absolute/evidence/codex-schema
```

核对 `InitializeParams`、`SkillsListParams` 以及实际使用的方法。新进程通过
`initialize → initialized → skills/list({cwds:[绝对目录], forceReload:true})`
检查目标私有技能 enabled、共享副本 disabled、loader errors 为 0。仅保存筛选后的
技能元数据，避免导出完整配置或认证信息。大技能清单的读取器需要足够的单行缓冲。
当前会话暴露的 collaboration schema 才是原生委派入口，不能从文档假定工具存在。

DSH：先读 [headless 契约](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/bundle/headless/README.md)
及 [release notes](https://github.com/deepseek-ai/deepseek-harness/releases)，再定位
bridge 所选安装包中的：

- `@deepseek-ai/dsh-headless/lib/types/{index,startup,json-stream}.d.ts` 和实际实现；
- `@deepseek-ai/dsh-session` 的 `TurnEndReasonMap`；`@deepseek-ai/dsh-llm` 的 `LlmFailure`；
- `@deepseek-ai/dsh-llm-deepseek` 的模型 ID/能力映射；
- doctor 依赖的 `dsh-app-boot`、`dsh-http-proxy`、`dsh-sandbox-local` 及 Cordis。

通过包根目录的 Node `createRequire` / `require.resolve` 定位依赖，不硬编码打包后的
`json-stream-<hash>.js` 文件名。检查 headless help 不发送模型任务；`--dump-config`
只做合成，不把原始完整配置写进公共报告。

## 4. 无模型快速回归

在技能源码目录执行以下一次全套调用，包含 8 个 opt-in 官方安装包检查：

```bash
CODEX_DSH_OFFICIAL_CONFIG="$HOME/.dsh-codex/bridge.json" \
  python3 -m unittest discover -s scripts -p 'test_*.py' -v
python3 -m compileall -q scripts
python3 scripts/doctor.py --config "$HOME/.dsh-codex/bridge.json" --cwd "$PWD" --network
python3 scripts/doctor.py --config "$HOME/.dsh-codex/bridge.json" --cwd "$PWD" \
  --profile codex-dsh-review --network
```

不提供 `CODEX_DSH_OFFICIAL_CONFIG` 时，官方安装包检查会跳过；报告实际 PASS/skip 数，
不能将 skips 写成已验证。出现问题再按第 2 节的测试类缩小范围。

两个 profile 的合成选择都应是：

```yaml
provider: deepseek-official
model: deepseek-flash
reasoningEffort: max
```

doctor 的网络 HEAD 只证明端点可达，不能证明认证/模型可用；其 sandbox 检查是
builtin read-only 实际拒写，不等于验证所有业务 profile 权限组合。

另用临时 HOME、dest、config-home 和**显式真实 dsh_command**做首次安装及再次安装。
启用 global routing 时确认只写临时 HOME 下的 `.codex`，检查三个 TOML、模型继承、
幂等性。当前 installer 的 global routing 目标是 `Path.home()/.codex`；自定义
`CODEX_HOME` 场景应单独核对，不能仅凭 `--dest` 正确就声称全套路径均支持。

## 5. 真实原生委派与恢复

在独立测试目录放随机 nonce 和整数数组，保留主 agent 的预期答案。
按照 `SKILL.md` 通过普通 Codex launcher 执行，不把直接 shell 调用写成 native PASS。

1. `manage_dsh.py prepare`；launcher 将受限任务送给 DSH，读输入、求和、写 JSON。
   给会话一个不落盘的记忆口令。主 agent 独立核对 JSON 与工具错误。
2. 同一 home/cwd/profile/patches，重新 prepare **新 run_dir**，传第一轮 `session_id`。
   任务只读上轮输出、写 sum+1 和记忆口令；第二轮提示中不补入口令。
3. 核对 session_id 不变、产物正确、口令保留、natural exit、无工具错误/截断。
   分开记录 Harness 完成与任务验收；通过后 `finalize --disposition accepted --delivered`。

失败/丢失响应时保留原 run/session，不自动重放。模拟测试覆盖的取消、超时、进程树
和 GC 边界，若这轮没有真实重测，明确写为“模拟覆盖 / 本轮真实 NOT_RUN”。
单次小任务的 PASS 不证明任意长任务或所有插件组合都通过。

## 6. 判断是否需要新适配代码

- 版本更新、上述契约不变且实际测试通过：记录“旧适配继续兼容新版本”，更新验证日期；
  不虚构一个版本专属补丁。
- 契约变化导致可重现失败：先补有意义的失败用例，再只修改对应入口；旧行为仍应被测试。
  不用忽略未知事件、放宽失败状态或丢弃错误来制造 PASS。
- 仅 docs/模型显示名变动：区分显示名和真实 model ID；保持用户明确选择。
- 状态不明或证据缺失：保留 NOT_VERIFIED/NOT_RUN，不升级成全链路成功。

测试完成后记录代码 SHA 与证据边界，按 [README 的安装/更新流程](../README.md#install-or-update)
同步到私有目标，再核验 source/installed 一致性与保护文件哈希。冲突文件、schema 迁移
分别按 README 的显式选项处理。提交/tag/push/release 需要用户授权发布。

统一路由由全局/技能/launcher 指令和 profile 检查落实；运行器仍保留 `--profile/--patch`
接口，不是阻止任意手工绕过的强制隔离层。
