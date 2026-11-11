# 兼容性核验记录：2026-11-11

**功能验证 PASS；配置保留性 PARTIAL。** 被测运行代码为 v0.2.2，基线
`86b679132275c03e2cd92fc264c5da45d1cb2d13`。已有适配继续兼容当前版本，
本轮没有新增运行逻辑补丁；v0.2.3 整理发布本记录和升级清单。

## 被测版本

| 对象 | 本机/被测 | 当日上游查询 |
|---|---|---|
| 技能 | 0.2.2；起始工作区干净，23 个分发文件与安装一致 | 本地 main |
| Codex CLI | 0.167.1 | npm latest=0.167.1；alpha=0.169.0-alpha.10 未测 |
| DSH | 0.2.2-rc.1 | npm latest=next=0.2.2-rc.1；alpha=0.2.2-alpha.3 未测 |
| Node / Python / OS | 22.22.1 / 3.10.22 / Linux | 本地执行环境 |

发布来源：[Codex 0.167.1](https://github.com/openai/codex/releases/tag/rust-v0.167.1)、
[DSH 0.2.2-rc.1](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.2-rc.1)。
这些查询有日期边界；DSH latest 指向 rc，不代表存在正式稳定版 DSH 0.2.2。

## 直接证据

| 检查 | 状态 | 覆盖 |
|---|---|---|
| 已安装技能全套测试 | PASS | 150 项、0 跳过，36.365 秒；启用官方安装包检查 |
| default / review doctor --network | PASS | 两个 profile 均合成为 `deepseek-official / deepseek-flash / max`；环境、代理、HEAD 连通性和 builtin read-only 沙箱实际拒写 |
| 真实 DSH 隔离首次/重复安装 | PASS | 临时 HOME/dest/config；global routing、profile 初始化、幂等性 |
| Codex 协议与新进程 loader | PASS | 当前 InitializeParams / SkillsListParams；skills/list(forceReload=true) 错误 0；私有技能启用、共享副本禁用 |
| 三个 launcher TOML | PASS | 角色身份/说明有效；无原生 model、effort、service_tier pins |
| 原生 launcher → DSH 读写 | PASS | read=1、write=1；随机 nonce 一致；13+29+47=89 |
| 同 session 续接 | PASS | turn=2；写出 90，恢复未落盘且未在第二轮提示重复的口令 |
| 配置保留性 | PARTIAL | 15 个保护文件中 14 个未变；全局 config.toml 哈希变化，来源未确认 |

测试在已安装技能目录运行：

```bash
CODEX_DSH_OFFICIAL_CONFIG="$HOME/.dsh-codex/bridge.json" \
  python3 -m unittest discover -s scripts -p 'test_*.py' -q
```

两轮真实任务均自然退出，输出完整、`answer_consistency=matched`、无工具错误或
上游截断。主 agent 独立读取 JSON 后接受结果，再做 accepted/delivered 收尾；
scratch 清理完成，housekeeping 无警告。当时维护文档同步后 24 个分发文件与源码一致。

## 针对本次升级的判断

Codex 0.167.0 的发布记录涉及子代理关系持久化、host 继承上下文/执行策略及
Code Mode 有界输出，因此重查了实际工具 schema、角色配置、loader 和完整原生返回值。
0.167.0...0.167.1 的 GitHub compare 为 diverged，目标侧 3 个提交涉及
incremental tools/provider 限制等，不应当成简单线性补丁链。

这些检查未发现需要修改当前 launcher/skills-list/DSH 契约的问题。
**0.166.0→0.167.1 是兼容性重验，不是新增版本专属补丁**；DSH 包与上次相同，
但 latest 渠道已指向它。已有适配位置及下次验证流程统一见
[升级清单](../../references/upgrade-checklist.md)。

## 配置变化与验收边界

全局 `config.toml` 在 16:35:02 +08:00 发生变化。起始只保存哈希，没有完整字节快照，
现有私有备份也未匹配基线，因此不能确定改变的键或写入者。installer 报告
`bridge_changed=false`、`global_routing.applied=[]`，其实现没有写 config.toml 的路径；
这仍不足以归因。当前文件保留未回滚，变化后新进程 loader 继续通过。

- 模型身份依据配置/官方 ID 映射，不依据模型自述；未截获含凭据的请求。
- 当前会话原生委派与 Codex CLI 新进程加载分别验证，不证明宿主就是该 CLI 二进制。
- 取消、硬超时、进程树及 GC 故障本轮由模拟覆盖；真实故障注入 NOT_RUN。
- 长期大任务、其它权限/profile 组合、Windows/macOS、Codex alpha 未覆盖。
- 配置合成/网络连通、模型执行、任务验收分别记录；统一路由不是不可手工绕过的硬隔离。

版本查询、日志、筛选后的诊断、schema、安装与烟测产物保留在私有证据目录。
此记录不包含密钥、完整配置或凭据原文。
