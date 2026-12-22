# DevFrame Control Plane — 项目入口

## 定位

- 为什么做：此前工作流靠人记上下文、人找 GPT 审查，会话一旦丢上下文就难以重启；需要把多阶段 Agent/GPT 工作流变成带证据、带状态、带安全门、可冷启动、可交接的受控自动化（依据：`PROJECT_HISTORY.md` §1.3）。
- 给谁用：冷启动接手的新 Agent / 新 GPT 对话；以及 dev-frame-opencode 生态中由本控制平面驱动的工程任务执行者（依据：`PROJECT_HISTORY.md` §1.1–1.2）。
- 什么算做成：声明式 pipeline → runner → evidence pack → submission/CDP adapter → GPT/CDP 审查 → 状态安检 → 闭合，全过程可冷启动、可迁移、可审核、可交接（依据：`PROJECT_HISTORY.md` §2.1）。
- 不做什么：live CDP 默认禁用；不导出 cookie/session/browser profile；不删除/移动/重命名 evidence；不处理真实用户数据；不确定时 fail-closed（依据：`SAFETY_BOUNDARIES.md`、下方 Safety Boundaries）。

## 现在

- 状态：归档。仓内记录 release v0.1.0-rc、feature_complete=true、T3 handoff accepted（依据：`CURRENT_STATE.yaml`）；GitHub 仓已标记 archived。后继仓 / 替代关系：待确认（仓内未见说明）。
- 下一步：归档仓不再继续开发；若需接手，先按 `NEXT_TASK.md` 核对留档的后续方向（T4 多会话同步、H5 2-pack CDP 复跑、dev-frame-opencode 实际集成等），后继关系待确认。
- 已知坑：长对话（>200 条消息）closure 证据格式要求逐轮递增；CRLF/LF 行尾差异会导致 SHA256 不匹配；H5 2-pack broader CDP pilot closure blocked，作为可选 post-release 强化项（依据：`PROJECT_HISTORY.md` §4.5、G8 记录）。
- 历史去哪看：`PROJECT_HISTORY.md`（完整阶段历史）、`HANDOFF.md`（交接记录）。

## 入口

- 时间线：[docs/时间线.md](docs/时间线.md)
- 资料索引：[docs/资料索引.md](docs/资料索引.md)
- 运行/验证：[INSTALL.md](INSTALL.md)、[QUICKSTART.md](QUICKSTART.md)；`python devframe_cli.py status` / `devframe doctor`
- 关键文档：[PROJECT_HISTORY.md](PROJECT_HISTORY.md)、[HANDOFF.md](HANDOFF.md)、[SAFETY_BOUNDARIES.md](SAFETY_BOUNDARIES.md)、[NEXT_TASK.md](NEXT_TASK.md)、[docs/cold-start.md](docs/cold-start.md)

> **Agent 冷启动：请按顺序读取以下文件。读完即可无缝接手，无需聊天记录。**
>
> 1. `D:\agent-acceptance\BOOT_CONTEXT.md` — 冷启动入口（3K 字符，60 秒可读完）
> 2. `D:\agent-acceptance\memory/index.md` — 记忆索引（按需检索）
> 3. `PROJECT_HISTORY.md` — 控制平面完整历史
>
> 不再使用 HANDOFF 文档。Web GPT = 审查者，Claude Code = 执行者。
> CLI: `python devframe_cli.py status` 查看跨仓库健康状态。

---

DevFrame Control Plane 是 DevFrame 三层工作流治理体系的**整合入口**，用声明式 pipeline、runner、state machine、evidence pack、submission/CDP adapter、CLI 和 context handoff protocol，把多阶段 Agent/GPT 工作流变成可冷启动、可迁移、可审核、可交接的 evidence-first 框架。

## 当前状态

| 项目 | 值 |
|------|-----|
| release | v0.1.0-rc |
| feature_complete | true |
| context_handoff_protocol | standardized |
| T3 handoff flow | accepted |
| tests | 55/55 PASS |
| doctor | 9/9 PASS |

## 已完成的流水线能力

- YAML pipeline spec — 声明式定义阶段、依赖、证据要求
- runner dry-run execution — 解析流水线、验证结构、打印阶段序列
- state machine / safety checks — 强制授权→执行→闭合不变式
- submission adapter — 提交抽象，dry-run 模式
- CDP adapter / Playwright bridge — 受控 CDP 接口，live 默认禁用，需显式安全标志
- CLI — `devframe init/doctor/run/handoff` 命令组
- context handoff generator / verifier — 生成、验证、交接上下文的标准化协议
- `devframe handoff transfer --to` — dry-run 文件附件传输协议
- paper_iteration 模板基础

## 快速开始

```bash
git clone https://github.com/RD2100/devframe-control-plane.git
cd devframe-control-plane

# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux / macOS
python -m venv .venv
source .venv/bin/activate

pip install -e .

# 检查项目健康状态
devframe doctor

# 基于模板初始化新项目
devframe init code_project my-project

# 干运行流水线（不改变状态）
devframe run --pipeline pipelines/minimal.yaml

# 生成交接文档骨架（GPT 填充实质内容）
devframe handoff generate

# 验证交接文档
devframe handoff validate HANDOFF.md

# 干运行交接传输（文件附件协议）
devframe handoff transfer --to https://chatgpt.com/c/<id>
```

## Safety Boundaries

- live CDP 默认禁用
- live CDP / GPT submission / state mutation 需要单独授权
- 禁止直接移除 guard
- 禁止清理 evidence
- 不导出 cookie / session / browser profile
- 不确定时 fail-closed

## 模板

| 模板 | 用途 |
|------|------|
| `code_project` | 软件工程项目流水线（授权 → 执行 → 证据 → 审查 → 闭合） |
| `paper_iteration` | 论文迭代审查模板（版本追踪 → 差异对比 → 审查规范） |
| `context_handoff` | 跨会话上下文交接模板 |

## 许可证

MIT
