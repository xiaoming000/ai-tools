---
name: mis-docs-create
description: 创建 hwmis-doc/项目文档 下的系统现状文档，支持菜单概览、菜单功能、公共模块、专项、单篇或按菜单批量创建、创建计划、证据缓存、中断续做和结构校验。用户说“创建/生成项目文档、系统功能文档、菜单文档、批量建文档、继续上次文档创建计划”时使用。只创建新文档；已有文档更新使用 mis-docs-update，HTML 生成使用 mis-docs-html，需求说明使用 dev-requirements-doc，开发更新说明使用 dev-updated-doc。
---

# MIS 项目文档创建

以代码和其他有效证据生成项目现状文档，同时登记导航与来源映射。AI 负责主要生成，人工直接校正并提交；不区分正文作者，不自动提交 Git。

## 一、固定边界

- 只处理 `hwmis-doc/项目文档/` 的新文档，不修改已有正文，不批量迁移旧目录。
- **不得按菜单项逐个生成文档**。同一套页面逻辑只写一篇主文档；平台、标签、异常类型等仅改变入口参数的菜单项，只在主文档的子入口清单中登记，不单独成文。
- 每篇默认 `status: draft`；AI 完成不等于人工已发布。
- 不生成 HTML，不执行 `mis-docs-update` 的 Git 影响分析，不推进 `_meta/sync-state.yaml`。
- 不创建空壳父级文档；父级 `README.md` 已存在时才更新其内容索引。
- 不自动 commit、checkout 或切换分支。
- 开始前阅读 `hwmis-doc/项目文档/文档管理规范.md`，以该规范为目录、元数据、文档粒度和导航的唯一规则来源；不要在本技能复制一套不同规则。
- 检查工作目录及目标目录的 `AGENTS.md`，遵守项目代码检索和索引覆盖要求。

## 二、模式选择

所有创建都使用计划文件，保证中断后可恢复：

- **单篇创建**：建立只含一个 item 的计划。
- **批量创建**：按一个菜单或子系统建立计划，不以整个 MIS 为一个超长执行任务。一个菜单通常只产出 1 篇概览/主功能文档 + 少量独立功能文档，不是“子菜单有多少就建多少篇”。
- **继续创建**：读取已有计划的 `status/next`，从证据包、当前文件和阶段恢复，不重新全仓检索。
- **已有文档**：停止创建，报告应改用 `mis-docs-update`；不得覆盖。

批量计划先列业务能力清单，再逐项执行。优先安排菜单概览、核心流程、高频使用和高风险能力；通过 `depends_on` 控制顺序。大范围建设拆成多个独立计划，每个计划只承担一个可完成的菜单/子系统范围。

## 二·一、文档粒度判定（创建前强制）

对每一个准备创建的文档，先回答：**这个入口是否有独立于主文档的内容？**

默认不单独成文，只在主文档子入口清单登记的：

- 同一列表页按平台、渠道、店铺、状态等参数切换的入口；
- 同一页面的预置筛选标签；
- 同一处理页按异常类型、问题类型区分的入口；
- 页面逻辑完全一致的跳转、别名或参数入口。

只有满足以下条件之一才创建独立功能文档：

1. 有独立页面、控制器或业务流程，不是复用另一页面；
2. 有该入口独有的业务规则、状态流转、权限或系统副作用；
3. 有独立操作（导入、拦截、取消、审批、上传等）需要向使用者说明；
4. 平台/类型差异多到无法在主文档中用一小节表格说清。

判定结果记录在计划 `discovery.md` 或证据包中：哪些入口合并到哪篇主文档、哪些入口独立成文及理由。平台/类型之间只有少量差异时，在主文档写“差异”小节，不复制整篇。

## 三、创建前检查

1. 明确文档类型、真实系统菜单路径和目标范围。菜单不能只凭 Controller 路径猜测；优先使用用户提供、现有导航或已确认的系统菜单。
2. 按“二·一、文档粒度判定”确认本文档应独立存在，还是并入某篇主文档的子入口清单；存在同逻辑主文档时不得新建重复文档。
3. 通过 `doc_id`、菜单路径、存储路径、标题和来源映射查重。
4. 确定实际代码基线，记录 `code_ref` 和完整 `code_commit`。当前分支不是目标基线时不得伪称 master；需要其他基线时使用用户指定的已有工作区或按项目规范处理。
5. 通过 `git -C hwmis-doc config user.name` 获取文档仓库 Git 用户，将结果写入每篇文档的 `updated_by`；不得填写 AI 名称、代码仓库用户或留空。`owners` 记录维护责任人，与 `updated_by` 分开维护。
6. 检查相关代码是否存在未提交修改。使用未提交代码时只能在证据包中明确记录，并以来源指纹固定实际内容，不得把 HEAD 当作完整事实版本。
7. 不强制使用代码图谱。优先复用当前文档、证据包、来源映射和精确检索；确需图谱定位结构时，每个计划只确认一次索引状态，不为每篇文档重建全量索引。

`doc_id` 使用稳定、唯一的小写 ASCII 标识。优先沿用已有业务域和导航命名，不依赖临时拼音库，不在每次创建时重新翻译同一功能。

## 四、建立批量计划

以 `assets/plan-items.yaml` 为输入格式。脚本命令路径相对本技能目录；`DOC_ROOT` 为 `hwmis-doc/项目文档`，`REPO_ROOT` 为代码仓库根目录。

```bash
python scripts/plan.py init \
  --root "$DOC_ROOT" \
  --plan-id "20261120-sales-order" \
  --title "销售订单菜单项目文档" \
  --code-ref "master" \
  --code-commit "<完整SHA>" \
  --items "<任务items.yaml>"
```

计划保存在：

```text
项目文档/_meta/create-plans/{plan_id}/
├── plan.yaml
├── discovery.md          # 可选：本菜单共享的精简发现结果
└── evidence/{doc_id}.md  # 每篇独立证据包
```

`discovery.md` 只保存本计划共享的菜单映射、通用模型和入口索引，不粘贴大段工具输出。各文档的详细事实放在自己的证据包中。

首次从零创建且导航骨架不存在时，按管理规范建立 `_meta/navigation.yaml` 根入口，以及系统菜单、公共模块、专项、技术索引四个仅含空 `children` 的局部片段；不扫描或迁移旧文档。后续创建复用该骨架，不重复初始化。

查看计划：

```bash
python scripts/plan.py status --root "$DOC_ROOT" --plan-id "<计划ID>"
python scripts/plan.py next --root "$DOC_ROOT" --plan-id "<计划ID>" --code-commit "<当前SHA>"
```

`next` 只返回下一篇所需信息，不输出整个计划。阶段为：

```text
pending → evidence_ready → drafted → validated
                 ↘ blocked（记录 resume_stage 和 last_error）
```

## 五、低 Token 证据检索

### 5.1 检索顺序

按以下顺序逐层收窄，前一层已足够时不要继续扩大：

1. **计划缓存**：读取 `discovery.md`、本篇证据包和已登记的来源映射。
2. **菜单与既有资料**：读取导航、关联菜单文档和对应需求，先明确业务问题。
3. **精确定位**：优先使用已有来源映射、文件名和精确文本搜索找 Controller、Service、Model、状态码、提示文案和配置；确需结构辅助时再使用 `search_graph`。
4. **有限调用链**：只有入口关系无法通过源码直接确认时才使用 `trace_path`，默认 `depth=2`、小 `limit`；不要为了“可能有用”追踪整棵调用树。
5. **定点源码**：只读取候选符号的必要行段或小范围 snippet，确认规则、状态、异常和副作用。
6. **覆盖检查**：候选证据路径确定后，按项目规则调用一次 `check_index_coverage`；有缺口时针对范围 Read/Grep。
7. **语义检索兜底**：精确名称和文本搜索无法定位时才使用 `semantic_query`；不把向量相似度当作事实证据。

### 5.2 上下文预算

- 不为每篇调用全量 `get_architecture`，不默认读取完整文件，不复制完整图谱结果到上下文。
- 先回答目标模板需要的问题，再停止检索；避免为了补全“所有代码”持续扩大范围。
- 代码图谱负责定位，源码负责确认。图谱热点、聚类和调用次数不能直接写成业务规则。
- 证据包只保留“事实 + 精确来源 + 适用范围 + 未知项”，不粘贴大段源码或原始工具返回。
- 同一计划共享菜单和通用模型发现结果；后续文档不重复分析这些公共内容。
- 批量执行如使用子代理，按单篇或独立证据任务隔离上下文；主 Agent 只保留计划和摘要。导航、`doc-sources.yaml` 等共享文件必须由主 Agent 串行写入，避免并发覆盖。

## 六、生成并缓存证据包

以 `assets/evidence-pack.md` 为模板，先完成证据包，再生成正文。

计算来源指纹：

```bash
python scripts/source_fingerprint.py --repo-root "$REPO_ROOT" \
  application/sales/service/order/CancelService.php
# 多文件时使用 --stdin 逐行传入，避免超长命令参数
```

将指纹写入证据包和计划：

```bash
python scripts/plan.py set-stage --root "$DOC_ROOT" --plan-id "<计划ID>" \
  --doc-id "<doc_id>" --stage evidence_ready --fingerprint "<指纹>"
```

续做时只有以下条件同时满足才可不再检索：

- 计划代码基线与当前目标基线一致；
- 证据包完整且能回答当前模板所需问题；
- 来源文件指纹一致；
- 没有未解决的覆盖缺口或未知关键规则。

否则只重新检查受影响的来源和未知项，不默认重做整篇证据包。证据不足时标记 `blocked`，不得用代码命名或常见业务习惯补写确定规则。

## 七、创建正文并登记

1. 按类型选择模板：
   - `assets/menu-overview.md`
   - `assets/menu-feature.md`
   - `assets/common-module.md`
   - `assets/topic.md`
2. 基于证据包撰写，保留明确待确认项，不粘贴证据包中的全部技术细节。
3. 正文使用业务语言：给谁用、解决什么、怎么操作、规则是什么。正文不写代码路径、类名、参数名、数据库字段、状态码等实现细节，也不设“技术附录与来源”“已知限制与待确认项”章节；代码关联登记到 `_meta/doc-sources.yaml`，证据与待确认项写入证据包。
4. 删除没有实质内容的模板章节和“待核对”空表，不为凑模板保留；与主文档一致的内容写“与主文档一致”并链接，不复述。
5. 菜单概览或主功能文档中，用子入口清单表登记所有不独立成文的平台/标签/异常类型入口（菜单名、入口参数或路由、用途、差异）；导航中保留这些菜单节点但不挂 `doc_id`。
6. 写入计划指定的 `document`，默认 `status: draft`。
7. 如果导航和来源映射尚未登记，使用：

```bash
python scripts/register_doc.py --root "$DOC_ROOT" --doc "<文档相对路径>" \
  --nav-file "<最近导航片段>" --node-id "<导航节点ID>" \
  --parent-id "<同一片段内的父节点ID；根级节点省略>" \
  --code-path "<代码相对路径>" --symbol "<关键符号>" \
  --requirement-path "<可选需求路径>"
```

脚本只向目标片段根部或 `--parent-id` 指定的同级 `children` 追加节点并登记 `_meta/doc-sources.yaml`，不跨 `ref` 修改其他片段。菜单概览需要挂载已有分组节点时，使用 `--attach-existing` 替代新增节点。需要跨三级边界时，先按规范在最近父节点添加 `ref`；不要修改无关节点，不默认重写根导航。中断后如已登记，检查并复用，不重复执行。

8. 父级内容索引已存在时补充链接；不存在时记录待补，不自动生成空壳。
9. 正文完成后标记：

```bash
python scripts/plan.py set-stage --root "$DOC_ROOT" --plan-id "<计划ID>" \
  --doc-id "<doc_id>" --stage drafted
```

## 八、校验与完成

```bash
python scripts/validate_create.py --root "$DOC_ROOT" --repo-root "$REPO_ROOT" \
  --doc "<文档相对路径>"

python scripts/plan.py set-stage --root "$DOC_ROOT" --plan-id "<计划ID>" \
  --doc-id "<doc_id>" --stage validated
```

校验覆盖 Front Matter、完整代码 SHA、文档与导航互相引用、`menu_path`、三级片段、`ref` 循环、来源文件和内链。旧文档未纳入新体系时只报告，不顺带修复。

校验失败或关键事实未确认：

```bash
python scripts/plan.py set-stage --root "$DOC_ROOT" --plan-id "<计划ID>" \
  --doc-id "<doc_id>" --stage blocked --error "<具体原因和下一步>"

# 问题解决后恢复原阶段
python scripts/plan.py retry --root "$DOC_ROOT" --plan-id "<计划ID>" --doc-id "<doc_id>"
```

`validated` 表示创建流程和结构校验完成，不表示人工已审核发布。

## 九、中断与续做

续做时严格执行：

1. `status` 查看计数、blocked 和 ready。
2. `next` 获取一个任务，不读取整个仓库历史。
3. 检查该文档、证据包、导航和来源映射的实际状态；文件已存在就先复用，避免阶段记录落后于文件时重复创建。
4. 基线一致且指纹一致时直接复用证据包；只处理当前阶段之后的工作。
5. blocked 先阅读 `last_error`，解决后 `retry`，不把所有失败项重置为 pending。

代码基线不一致时 `next` 会停止。确需将未完成项切换到新基线时，显式执行：

```bash
python scripts/plan.py rebaseline --root "$DOC_ROOT" --plan-id "<计划ID>" \
  --code-ref "<新基线>" --code-commit "<新完整SHA>"
```

`rebaseline` 保留已 `validated` 项，其他项回到 `pending` 并清除旧指纹。已有草案先按新证据局部核对，不得直接删除重写。

## 十、创建报告

每篇或每批完成后报告：

- 计划 ID、完成/待处理/blocked 数量及下一篇；
- 新建文档、证据包、导航和来源映射路径；
- 实际代码基线和校验结果；
- 已知限制、待人工确认项和未验证内容；
- 明确声明结果由 `mis-docs-create` 生成。

## 依赖

脚本需要 Python 3 和 PyYAML。脚本只处理计划、登记、指纹和结构校验；业务事实提取与正文生成由 Agent 完成。
