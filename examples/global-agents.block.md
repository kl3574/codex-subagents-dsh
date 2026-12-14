<!-- codex-subagents-dsh:begin (managed block; edit outside these markers) -->
## 子代理路由

- 所有获准的委派都经普通原生 Codex launcher 交给 DeepSeek Harness，包括内置或自定义角色、技能、插件和项目流程。派发前读 `{{SKILL_MD}}`，核对 `{{BRIDGE_JSON}}` 的有效配置。默认 `codex-dsh`、`deepseek-official / deepseek-flash / max`（DeepSeek-V4.1-Flash Max）、`default_patches=[]`。仅按用户明确要求改变路由、执行方式、profile 或补丁。
- 主代理规定任务、绝对工作目录、权限和验收条件。每次用 `manage_dsh.py prepare` 分配独立目录，传入 `run_dir` 和 `status_file`。原生启动器继承 Codex 设置，只负责按角色约束启动 `{{RUN_DSH}}`、观察和回传。探索只读，实现限授权范围。禁止递归委派或由启动器代做任务。
- 保持主模型、权限、审批与代理设置。配置不符、工具缺失、原生启动失败和 Harness 错误分别报告，禁止静默替换模型或自动重放未知请求。缺少原生工具时原生委派标 `NOT_VERIFIED`。
- 主代理独立验收产物，分开报告进程完成、任务验收和清理结果。验收并交付后按技能执行 `finalize`，明确放弃时记录 `abandoned`。待定或 `UNKNOWN` 保留恢复材料。
<!-- codex-subagents-dsh:end -->
