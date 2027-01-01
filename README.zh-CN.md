<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg" />
    <img alt="ThinkShift · Review drafts and fix only failing items in your agent" src="./assets/banner-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <a href="https://github.com/zh683/thinkshift/actions/workflows/ci.yml">
    <img alt="CI" src="https://github.com/zh683/thinkshift/actions/workflows/ci.yml/badge.svg" />
  </a>
  <a href="https://github.com/zh683/thinkshift/releases/latest">
    <img alt="Latest Release" src="https://img.shields.io/github/v/release/zh683/thinkshift?style=flat-square&amp;color=18181b&amp;labelColor=27272a" />
  </a>
  <a href="https://zh683.github.io/thinkshift">
    <img alt="Live Demo" src="https://img.shields.io/badge/Interactive_Demo-Live-18181b?style=flat-square" />
  </a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-18181b?style=flat-square&amp;logo=python&amp;logoColor=fafafa" />
  <img alt="Pydantic v2" src="https://img.shields.io/badge/Pydantic-v2-18181b?style=flat-square&amp;logo=pydantic&amp;logoColor=fafafa" />
  <img alt="mypy strict" src="https://img.shields.io/badge/mypy-strict-18181b?style=flat-square" />
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-fafafa?style=flat-square&amp;labelColor=18181b" />
  <a href="https://www.tensorblock.co/mcp/servers/github-zh683-thinkshift-6be200a2"><img src="https://mcp-index.tensorblock.co/v1/servers/github-zh683-thinkshift-6be200a2/badge.svg" alt="Indexed on TensorBlock MCP Index" /></a>
</p>

<p align="center"><a href="./README.md">English</a> · <a href="./README.zh-CN.md">简体中文</a></p>

## 让正在用的 Agent 按要求逐条检查，只改出错的地方

**ThinkShift** 把起草、核对、局部修订和复查放进当前对话。给它一份草稿和几条规则，已经确认的内容就能原样保留。使用 [Agent Skill](./.agents/skills/thinkshift/SKILL.md) 无需另配模型 API Key，也不用运行 Python 或 MCP 服务。

### 直接描述任务，让 Codex 判断是否分工

用 [uv](https://docs.astral.sh/uv/) 启用一次，之后新开对话即可，无需输入 `$thinkshift`。

```sh
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup codex --install --auto
```

> 为社区活动中心写首页短标题、前台预约清单和边界验收表。会员每天最多预约两小时，断网只登记意向。请核对三份材料，纠正“断网也能锁定名额”的旧文案。

简单改写由主模型直接完成。多项交付或约束相互影响时，主模型按职责分配原生子代理，合并结果后独立复核。可用档位由当前模型和宿主决定，最高可到 `xhigh`、`max`、`ultra`。无法确认档位时使用宿主默认值。宿主用量照常计算。[查看无口令实测](./examples/auto-routing/) · [查看五次调用的定向返工示例](./examples/native-review/)

`--auto` 会向 Codex 用户级指令文件添加可移除的规则，影响新对话。把命令末尾的 `--install --auto` 换成 `--auto-status` 可查看配置，换成 `--no-auto` 可移除规则并保留 Skill。仅安装 ZIP 或省略 `--auto` 时，自动匹配取决于宿主。[配置范围和限制](./integrations/codex/README.md#automatic-routing-in-codex)

**局部修订示例**

| 原稿 | 核对结果 |
| --- | --- |
| 所有用户的搜索速度都有提升。 | 原样保留 |
| 所有用户均可离线使用。 | **仅 Pro 用户可离线使用。** |
| CSV 导出方式不变。 | 原样保留 |

[在线查看修改前后对比](https://zh683.github.io/thinkshift) · [查看 Skill](./.agents/skills/thinkshift/SKILL.md) · [了解 Python 和 MCP](#工作原理)

### 在现有 Agent 里使用

**下载即用** · [下载 v0.5.0 Skill 压缩包](https://github.com/zh683/thinkshift/releases/download/v0.5.0/thinkshift-skill-v0.5.0.zip)，解压后将整个 `thinkshift` 文件夹放进 [Agent 的技能目录](./integrations/codex/README.md)，再新开对话。直接使用无需 Python 或 uv。可选的文本任务调度脚本使用 Python 3.11+ 标准库。

**临时用一次**，把下面这句话连同草稿和规则发给能读取 GitHub 的 Agent。若无法打开链接，可直接粘贴 [Skill 正文](./.agents/skills/thinkshift/SKILL.md)。

> 请读取 https://github.com/zh683/thinkshift/blob/main/.agents/skills/thinkshift/SKILL.md ，在当前对话里按它的流程核对草稿，只改不符合要求的条目，最后告诉我改了哪里。

**经常使用**，可直接用 Codex 打开本仓库，或把 [Skill 文件夹](./.agents/skills/thinkshift/) 复制进常用 Agent 的技能目录。装有 [uv](https://docs.astral.sh/uv/) 时，按所用 Agent 选一行执行，即可跨项目使用。

```sh
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup codex --install
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup claude --install
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup cursor --install
uvx --from git+https://github.com/zh683/thinkshift thinkshift setup antigravity --install --skill-only
```

新开对话，直接描述需求，或在 Codex 输入 `$thinkshift`、Claude Code 输入 `/thinkshift`。自动匹配由宿主决定。原版 v0.3.0 和 v0.4.0 可重复执行安装命令升级。请先备份自定义修改。[安装位置与排查方法](./integrations/codex/README.md)

### 还可以拿它检查什么？

| 任务 | 可以直接对 Agent 说 |
| --- | --- |
| 迁移方案 | 找出缺少回滚说明的步骤，已确认的负责人和日期不要动。 |
| 调研报告 | 对照给定资料逐条核对结论，缺证据的标出来，不要编引用。 |
| 产品需求 | 每条需求都要有可验证的验收条件，只改含糊的条目。 |
| 短片分镜 | 检查每个镜头里是否都有黄铜灯，保留已确认的对白。 |

### 看看 Python 流程怎么运行

以下命令默认使用预设数据，展示局部修订过程和模拟用量。要核对自己的草稿，直接用上面的 Skill 即可。

```sh
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo release-notes
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo api-spec --async
uvx --from git+https://github.com/zh683/thinkshift thinkshift demo storyboard --async
```

<details>
<summary>展开分镜终端录屏和可选模型配置</summary>

<p align="center">
  <img alt="ThinkShift CLI 演示：分级强度瀑布、隔离主审阻断项、并行 MED->HIGH 升级与外科式镜头修补 diff" src="./assets/demo-terminal.gif" width="820" />
</p>

接真实云端或本地模型运行：

```bash
# Google Gemini（Interactions API thinking_level）
GEMINI_API_KEY=... uvx --from "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo release-notes --provider gemini --async

# DeepSeek（NONE/LOW/MED -> deepseek-flash，HIGH/MAX -> deepseek-v4-pro）
DEEPSEEK_API_KEY=... uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo release-notes --provider deepseek --async

# 本地 Ollama（零 API 成本：qwen3:8b -> deepseek-r1:14b）
uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git" thinkshift demo release-notes --provider ollama --async
```

或安装到你的 Python 项目：

```bash
pip install "thinkshift @ git+https://github.com/zh683/thinkshift.git"             # 核心运行时 + CLI + MCP 服务器 + mock
pip install "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git"     # Google Gemini（google-genai）
pip install "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git"     # OpenAI / DeepSeek / Ollama / OpenRouter
pip install "thinkshift[anthropic] @ git+https://github.com/zh683/thinkshift.git"  # Anthropic Claude adaptive thinking + effort
```

</details>

## 研究基础：为什么不全程高强度？

ThinkShift 的架构建立在近期关于推理模型、创意与自纠错的实证与理论发现之上（完整拆解见 [`docs/research.md`](./docs/research.md)）：

| 发现 | 论文（标题/作者/链接已核对；结论为作者自述） | 对 ThinkShift 的启示 |
| --- | --- | --- |
| **以正确为导向的推理导致多样性塌缩** | Luyten & van der Schaar（Cambridge, 2026），[*The Reasoning-Creativity Trade-off*](https://arxiv.org/abs/2601.00747)（`arXiv:2601.00747`） | 证明了 *Diversity Decay Theorem*：RL/推理循环把语义熵压成 **“推理单一文化”**。构思阶段保持 `LOW` 强度（`mode: divergent`）。 |
| **推理收窄多路径探索（`Pass@k`）** | Dang, Baek, Kolter & Raghunathan（CMU, ICLR 2025 SSI-FM workshop），[*Assessing Diversity Collapse in Reasoning*](https://openreview.net/forum?id=AMiKsHLjQh)（OpenReview） · [*When Reasoning Narrows the Move*](https://arxiv.org/abs/2607.19523) | 高推理后训练提升单路径收敛，同时压塌其他创意轨迹。 |
| **发散与收敛解耦，多样性提升约 1.6×（教育任务生成领域）** | Nguyen, Tschiatschek & Singla（MPI-SWS / 维也纳大学, 2025），[*Enhancing Diversity of LLM-Generated Educational Tasks*](https://arxiv.org/abs/2512.23601)（`arXiv:2512.23601`；方法名 CreativeDC） | 在 Python 编程教育任务生成中，把发散探索与收敛约束满足分开，产出**约 1.6× 更多**有区分度、高效用的任务。证据来自该领域，不泛化为对所有创意产出的宣称。 |
| **过度思考损害 agent 任务** | Cuadron, Li, Gonzalez et al.（UC Berkeley / ETH / CMU, 2025），[*The Danger of Overthinking*](https://arxiv.org/abs/2502.08235) · Chen et al.（ICML 2025），[*Do NOT Think That Much for 2+3=?*](https://arxiv.org/abs/2412.21187) | 抑制 agent 工作流中的不必要推理，任务表现提升**约 30%**，算力降低 **43%**。 |
| **无外部验证时同线程自纠错失效** | Huang et al.（DeepMind, ICLR 2024），[*LLMs Cannot Self-Correct Reasoning Yet*](https://arxiv.org/abs/2310.01798) · Kamoi et al.（TACL 2024），[*Critical Survey*](https://arxiv.org/abs/2406.01297) | 支撑 ThinkShift 的**零泄漏上下文隔离主审**，并以显式 `ChecklistRule` 与 `global_invariants` 为据。 |

---

## 工作原理

起草时先快速探索几种写法，复核时再投入更多精力检查约束，发现问题后只重做对应条目。在原生 Skill 中，这是一套工作方法。需要为每一步指定模型强度、记录用量或导出运行轨迹时，可以选用 Python 运行时。

```mermaid
flowchart LR
    A["Explore · LOW"] --> B["Draft items · MEDIUM"]
    B --> C["Check rules · HIGH"]
    C -->|Pass| D["Deliver"]
    C -->|"Flag item 2"| E["Repair item 2 only"]
    E --> C
```

1. **跨 provider 统一思考强度** — 一次声明 `none | low | medium | high | max`，通用于 Gemini、OpenAI、Anthropic、DeepSeek、Ollama 与 OpenRouter。
2. **零泄漏主审门 + 全局不变量** — `ProviderRequest` 在结构上**不携带**作者与评审之间的聊天历史。可选的 `global_invariants` 贯穿每个阶段、评审与局部修补，修第 `k` 项不会破坏全局规则。
3. **异步 DAG 波次 + 并行外科式条目返工** — `await pipeline.arun(..., parallel_patches=True)` 并发运行独立 DAG 分支，并把被拒的 `item_field` 条目按下一升级档（`escalate_to: [high, max]`）并行分发，未动条目逐字保留。
4. **零 Python 独立 YAML、安全加固 MCP 服务器与免 Key Antigravity 插件** — 直接运行内置 YAML 示例（`thinkshift run --example storyboard`）、接入安全加固的 stdio MCP 评审门（`thinkshift mcp`），或在 Antigravity 中开箱零 API Key 运行原生子代理闭环。
5. **生产级重试与并发弹性层（`thinkshift.resilience`）** — 内置 `RetryPolicy`（结构化校验反馈重试 + 累计用量记账 + 指数退避 + 异步超时）、`Pipeline(max_concurrency=...)` 并发限流，以及 `context_window` 内相邻修补分组，避免并发脏读。

---

交互式 `thinkshift demo` 与 `thinkshift run` 命令会显示实时状态，
包含当前波次、effort 档位与评审/返工轮次。重定向输出与 `--json-out`
运行不显示实时指示。Python 调用方也可向 `Pipeline.run` 或
`Pipeline.arun` 传入 `on_event=callback`；每个不可变的
`PipelineEvent` 只含阶段 ID 与 effort 档位、波次与轮次编号，
不含任务提示词或产物。回调在对应 provider 调用之前同步执行，
包括返工后重跑的下游阶段。回调抛出的异常会中断本次运行。

## 零 Python 独立 YAML（`thinkshift run`）

不用写 Pydantic 样板——直接在 YAML 里声明 `global_invariants` 与内联 `output_schema`（[`examples/short_film_storyboard/standalone.yaml`](./examples/short_film_storyboard/standalone.yaml)）：

```yaml
name: short-film-storyboard

global_invariants:
  - Setting stays strictly in a stormy blackout night harbor.
  - Protagonist Mina wears a drenched yellow raincoat and carries a dented brass lantern.

stages:
  - id: beat_sheet
    role: Story Architect
    effort: low
    mode: divergent            # preserves broad, non-cliché ideation
    prompt: "Break the premise into 4 tight dramatic beats."
    output_schema:
      title: str
      logline: str
      beats:
        type: list
        item: { beat_number: int, name: str, summary: str }

  - id: storyboard
    role: Cinematographer
    effort: medium
    depends_on: [beat_sheet]
    prompt: "Translate beats into a 6-shot shootable storyboard."
    item_field: shots          # enables surgical item-level rework
    escalate_to: [high, max]   # auto-upshift only rejected shots
    context_window: 1          # pass neighboring shots read-only
    output_schema:
      title: str
      shots:
        type: list
        item: { shot_number: int, framing: str, visual: str, wardrobe_props: str }

review:
  id: director_gate
  role: Lead Film Director
  target_stage: storyboard
  effort: high
  isolate_context: true
  max_reworks: 2
  min_score: 8.5
  checklist:
    - id: continuity
      description: "Props, wardrobe, lighting, and time-of-day stay consistent."
```

在任意目录运行内置示例（无需克隆）、你自己的 YAML 文件，或在 Python 里运行（`await pipeline.arun(...)` / `pipeline.run(...)`）：

```bash
thinkshift run --example storyboard --task "Harbor blackout rescue" --async
thinkshift run path/to/your-pipeline.yaml --task "Harbor blackout rescue" --async
```

---

## 原生 Agent 集成（Codex CLI 与 Google Antigravity）

ThinkShift 与 **OpenAI Codex CLI** 和 **Google Antigravity** **双向**工作：

### 1. 用 Codex CLI 或 Antigravity Managed Agent 作 ThinkShift 后端
```bash
# 编排非交互式 `codex exec` 阶段（`--output-schema`、只读评审沙盒）
thinkshift demo release-notes --provider codex --async

# 编排 Google Antigravity Managed Agent（v1beta 上的 `antigravity-preview-09-2026`）
GEMINI_API_KEY=... thinkshift demo release-notes --provider antigravity --async
```

### 2. 原生 Skill 和可选 MCP 服务

默认的 [Skill](./.agents/skills/thinkshift/) 在当前 Agent 中运行。只有需要外部模型或 YAML 流水线时才需另配服务。[Antigravity 插件](./.agents/plugins/thinkshift/) 也包含这套流程。

  ```bash
  thinkshift setup codex --install
  thinkshift setup antigravity --install --skill-only               # 仅安装原生 Skill
  thinkshift setup antigravity --provider gemini --local --install  # 完整插件 + 本地 Python MCP 服务
  thinkshift setup codex --provider openai                          # codex mcp add + ~/.codex/config.toml
  ```
- 完整指南与即插即用配置：[`integrations/codex/`](./integrations/codex/) · [`integrations/antigravity/`](./integrations/antigravity/)

---

## MCP 评审门服务器（Claude Code / Cursor / Codex / Antigravity）

ThinkShift 内置零依赖 stdio MCP 服务器（`thinkshift mcp`），暴露三个工具：
- `isolated_lead_review` — 零作者聊天历史的黑盒主模型评审
- `run_yaml_pipeline` — 以内联 YAML 文本端到端执行独立 YAML 流水线
- `list_effort_tiers` — 查看跨 provider 强度映射

MCP 服务器默认使用真实 provider（`--provider gemini`），评审门不会用脚本化的 mock 裁决悄悄放行；`--provider mock` 仅供本地演示，其裁决会标 `"mock": true` 并附警告。`run_yaml_pipeline` 只接受内联 YAML——本地文件路径会被拒绝，除非服务器运营者设置 `THINKSHIFT_MCP_YAML_ROOT` 为包含流水线文件的白名单目录。

加入你的 MCP 配置（例如 Claude Code / Cursor）：

```json
{
  "mcpServers": {
    "thinkshift": {
      "command": "uvx",
      "args": [
        "--from",
        "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git",
        "thinkshift",
        "mcp",
        "--provider",
        "gemini"
      ]
    }
  }
}
```

---

## 跨 Provider 强度映射

| ThinkShift `Effort` | Gemini 模型（`thinking_level`） | Antigravity Agent（`agent_config.model`） | Codex CLI 模型（`model_reasoning_effort`） | OpenAI 模型（`reasoning_effort`） | Anthropic 模型（`thinking` / `output_config.effort`） | DeepSeek 模型（thinking / `reasoning_effort`）/ Ollama |
| --- | --- | --- | --- | --- | --- | --- |
| `none` | `gemini-3.5-flash-lite`（`minimal`） | `gemini-3.5-flash-lite` | `gpt-6.1-terra`（`none`） | `gpt-6.1-terra`（`none`） | `claude-haiku-5-5`（`disabled` / `low`） | `deepseek-flash`（`disabled`）/ `qwen3:8b` |
| `low` | `gemini-helium`（`low`） | `gemini-3.5-flash-lite` | `gpt-6.1-terra`（`low`） | `gpt-6.1-terra`（`low`） | `claude-haiku-5-5`（`adaptive` / `low`） | `deepseek-flash`（`low`）/ `qwen3:8b` |
| `medium` | `gemini-helium`（`medium`） | `gemini-4-hydrogen` | `gpt-6.1-terra`（`medium`） | `gpt-6.1-terra`（`medium`） | `claude-sonnet-5-6`（`adaptive` / `medium`） | `deepseek-flash`（`high`）/ `qwen3:8b` |
| `high` | `gemini-4-neon`（`high`） | `gemini-4-neon` | `gpt-6.2-sol`（`high`） | `gpt-6.2-sol`（`high`） | `claude-sonnet-5-6`（`adaptive` / `high`） | `deepseek-v4-pro`（`high`）/ `deepseek-r1:14b` |
| `max` | `gemini-4-carbon`（`high`，已钳制） | `gemini-4-carbon` | `gpt-6.2-sol`（`xhigh`） | `gpt-6.2-sol`（`xhigh`） | `claude-opus-5-6`（`adaptive` / `max`） | `deepseek-v4-pro`（`max`）/ `deepseek-r1:14b` |

注：`gemini-4-carbon` 只支持 `low`/`medium`/`high`，MAX 把 `xhigh` 钳制为 `high`，避免 HTTP 400（按模型钳制，用户 override 同样生效）。`gpt-6.2-sol` 拒绝 `reasoning_effort=none`，所以 `none`/`low`/`medium` 用接受显式 `none` 的 `gpt-6.1-terra`（省略该参数会默认 `medium`）。DeepSeek thinking 只有 `low`/`high`/`max` 三档，`medium` 在 `deepseek-flash` 上发 `high`，`high` 升级模型到 `deepseek-v4-pro`。

所有 provider 都接受单个模型覆盖（`--model ...`）或按强度路由映射（`model_by_effort={...}`）。

---

## CLI 参考与示例 Benchmark

```bash
thinkshift list                                                       # 查看演示与跨 provider 强度映射
thinkshift demo release-notes --async                                 # 零 key 瀑布 + 外科式修补 diff
thinkshift run --example storyboard --task "..." --async              # 运行内置 YAML 示例（无需克隆）
thinkshift run pipeline.yaml --task "..." --async --html-out out.html # 运行自己的独立 YAML 并导出 HTML 报告
thinkshift bench storyboard --md-out bench.md                         # 对比 all-low / all-high / thinkshift
thinkshift mcp --provider gemini                                      # 启动 stdio MCP 评审门服务器
thinkshift setup codex                                                # 打印可复制的 MCP + Skill 配置片段
```

### 示例 Benchmark 输出（`thinkshift bench storyboard`）

> ⚠️ **这是 mock 自检，不是真实模型成绩。** 下表由内置的确定性零 key `MockProvider` 生成，仅用于端到端验证 harness 与遥测管道。分数、延迟与成本（包括 `-40%` 这个数字）都来自脚本化的 mock 行为——**不**衡量真实模型质量或真实节省，不应作为 benchmark 结果引用。加 `--provider gemini|openai|anthropic|deepseek|ollama` 可测真实模型，或[提议一个真实世界 benchmark 工作负载](https://github.com/zh683/thinkshift/issues/new?template=benchmark_workload.yml)。多模型真实世界 benchmark 包已在路线图上。

| 策略 | QA 门 | 分数 | 阻断项 | 返工 | Tokens（思考） | 延迟 | 成本 | 相对 All-High |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| all-low | FAIL | 5.0/10 | 3 | 0 | 5,760 (780) | 4.7s | $0.0038 | -98% |
| all-high | PASS | 9.0/10 | 0 | 0 | 27,540 (13,800) | 29.4s | $0.2095 | baseline |
| **thinkshift** | PASS | **9.4/10** | **0** | **1** | **27,053 (8,997)** | **24.2s** | **$0.1254** | **-40%** |

---

## 开发

```bash
uv sync --extra dev
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

## 路线图

- [x] 异步并行 DAG 波次与并发外科式条目修补（`v0.2.0`）
- [x] 跨阶段、评审与局部返工的全局不变量锚点（`v0.2.0`）
- [x] 零 Python 内联 YAML schema（`thinkshift run`）与本地 Ollama / DeepSeek preset（`v0.2.0`）
- [x] 暴露隔离主审门的 stdio MCP 服务器（`v0.2.0`）
- [x] 原生 Codex CLI 与 Google Antigravity 适配器及 `thinkshift setup`（`v0.2.1`）
- [x] 阶段认知模式（`divergent | balanced | convergent`）、9 篇论文研究基础与中英双语文档（`v0.2.2`）
- [x] 免 Key Antigravity 自动发现工作区插件（`--skill-only` / `--local --install`）、安全加固 MCP 评审门与 `RetryPolicy` / 并发弹性层（`v0.2.2`）
- [x] 通用 Agent Skill、产品公告示例和流水线实时进度（`v0.3.0`）
- [x] 原生子代理按任务分配思考强度、隔离复核、定向返工及本地回执校验（`v0.4.0`）
- [x] Codex 自动分工、按当前模型能力分配推理强度（`v0.5.0`）
- [ ] 发布多模型真实世界 benchmark 包（Gemini / OpenAI / Anthropic / DeepSeek / Ollama）
- [ ] 跨 prompt/模型版本的 trace 回放与回归 diff

## 许可证

MIT — 见 [LICENSE](./LICENSE)。
