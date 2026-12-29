---
name: dev-execute
description: |
  执行代码编写、设计文档或需求文档落地的开发实施工作。
  当用户需要：(1) 按需求文档写代码；(2) 按设计文档实现功能；(3) 开始编码开发；
  (4) 修改业务逻辑；(5) 新增模块/功能时使用。
  触发词：开发、实现、编码、写代码、执行开发、按需求开发、按设计开发。
---

# 开发执行

严格按照项目规范执行开发任务。本 skill 为编码实施的统一入口，确保所有代码变更都遵守项目分层架构和编码约束。

## 规范加载策略

编码前，按被修改的代码层级加载对应规则文件。规则文件位于 `.agents/rules/`，加载策略如下：

### 必须加载（始终生效）

| 规则文件 | 内容 |
|----------|------|
| `.agents/rules/coding-standards.md` | 强制编码约束：文件头注释、empty 陷阱、路径常量、换行符等 |
| `.agents/rules/naming-conventions.md` | 命名规范：类名 PascalCase、方法 camelCase、表名/字段 snake_case |
| `.agents/rules/project-overview.md` | 分层架构：Controller/Service/Repository/Model/View 职责与红线 |
| `.agents/rules/backend/log.mdc` | 日志规范 |

### 按层加载（按需）

| 修改的层 | 对应规则 |
|----------|----------|
| Model / 模型 / 表结构 | `.agents/rules/backend/model.mdc` |
| Controller / 控制器 | `.agents/rules/backend/controller.mdc` |
| Service / 服务层 | `.agents/rules/backend/service.mdc` |
| Repository / 仓储层 | `.agents/rules/backend/repository.mdc` |
| View / 模板 | `.agents/rules/views/view-template.md` |
| JS / 前端 | `.agents/rules/views/frontend-requirejs.md` |

### 衍生规范

部分模块可能在子目录下有独立的 `AGENTS.md`。

修改某个模块前，先用 Glob 检查该模块目录树是否存在上述文件（搜索 `{模块路径}/**/AGENTS.md`），存在则一并加载。

## 开发流程

### 1. 理解输入

明确当前任务的输入来源：
- **需求文档** → 确认需求范围、验收标准、影响文件清单
- **设计文档**（dev-framework-design 产出）→ 确认调用链和最小类职责，不直接照搬文件数量、DTO 或接口设计
- **口头描述** → 先用 dev-requirements-doc 生成需求文档，确认后再开发

设计文档也需要落地前减法复核：发现单实现接口、纯转发类、无真实调用方的 DTO/Provider 时，先合并或删除并同步设计文档，再编码。禁止为了与设计目录一致而创建没有必要的类。

### 2. 加载规范

按上表加载对应层的规则文件。修改跨层时（如新增 CRUD 功能），先读全部涉及层的规则。

### 3. 定位变更范围

根据需求/设计文档中的「涉及改动点」定位文件和修改方法：
- Controller → `application/{模块}/controller/{路径}/`
- Model → `application/{模块}/model/{路径}/`
- Service → `application/{模块}/service/{路径}/`
- Repository → `application/{模块}/repository/{路径}/`
- View → `application/{模块}/view/{路径}/`
- JS → `public/assets/js/backend/{路径}/`

### 4. 执行编码

按以下优先级实施：
1. 先改 Model（含数据库迁移脚本），再 Repository，再 Service，最后 Controller/View
2. 遵循最小改动原则，不过度设计；每个新增类必须已有真实调用方，禁止纯转发层和为假想扩展预留接口
3. 新增方法超过 10 行时拆分为独立方法；拆分类则必须先证明无法由调用方或既有类合理承载
4. 文件头注释按规范格式填写，日期取当天
5. 涉及外部系统交互（HTTP/RPC/第三方 SDK/消息队列等）时，必须在调用前后预留日志记录点
6. 编码后核对实际新增文件与设计清单；出现计划外抽象时先合并精简，不得让实现持续膨胀

### 5. 日志规范落地

本阶段必须对照 `.agents/rules/backend/log.mdc` 逐条确认并实施。凡本次改动触及外部交互、错误处理、文件日志写入的，均需执行以下检查：

#### 5.1 外部系统交互必须记日志

- **识别交互点**：扫描本次新增或修改的 Service / extend 对接类 / Repository，凡是调用外部 HTTP 接口、RPC、第三方 SDK、消息队列生产者/消费者、SAP 对接等方法，均为交互点。
- **请求与结果分别记录**：
  - 在「发起请求前」记录一次日志，内容至少包含请求参数（可序列化为 JSON 或关键字段）。
  - 在「拿到响应后」记录一次日志，内容至少包含响应结果或错误信息。
  - 禁止只记录请求不记录响应，也不允许把请求和响应合并为单条日志后丢失关键上下文。
- **敏感信息处理**：日志中不得出现明文密码、Token、密钥、银行卡号等敏感字段；如需记录应脱敏或仅记录 ID。

#### 5.2 错误日志级别

- **系统错误**使用 `\think\Log::error` 写入，例如外部接口超时、返回异常状态码、数据库连接失败、关键业务断言失败等。
- **非关键错误信息**（如业务校验提示、可预期分支）不要使用 `\think\Log`，避免污染系统错误日志。

#### 5.3 日志文件位置

- **普通日志**统一写入 `runtime/log/` 目录，通过 ThinkPHP 日志配置或 `\think\Log` 自动落盘。
- **禁止**在代码层直接调用 `file_put_contents`、`fwrite`、`fopen` 等方式向 `runtime/log/` 以外的目录写日志文件。
- **禁止**在 `application/`、`extend/`、`public/`、`vendor/` 等非 `runtime/` 目录下写日志。

#### 5.4 自检动作

- 对每一个外部交互方法，反向检查：是否有「请求前日志」和「响应后日志」两行（或两个明确的记录点）。
- 搜索本次改动中新增的 `Log::` 调用，确认级别使用正确。
- 搜索 `file_put_contents`、`fopen`、`fwrite` 等文件写入函数，确认没有违规写日志。

### 6. 自检

修改完成后，用 dev-review skill 做自检，并特别关注日志规范审查项是否通过。

## Agent 调度规范

当需要并行执行或分发任务时使用 Agent 工具。调度要求：

### 主 Agent

遵守 `AGENTS.md` 和 `.agents/rules/` 中的所有规范。

### 子 Agent

每次派发子 Agent 时，prompt 中必须明确要求：
- 遵守 `.agents/AGENTS.md`（如文件存在）
- 遵守 `.agents/rules/` 中对应层的规范文件
- 中文回复

示例 prompt 模板：
```
任务描述：{具体任务}

规范要求：
- 遵守 .agents/AGENTS.md 中的编码规范
- 本任务涉及 {Model/Controller/Service} 层，遵守 .agents/rules/backend/{xxx}.mdc
- 中文回复
```

## 注意事项

- 临时调试脚本放在 `index/temp/`，结束后删除
- 使用 `??` 代替 `isset` 检查未定义变量
- 数据库操作优先使用模型而非 `think\Db`
- 文件路径使用 `ROOT_PATH`、`APP_PATH` 常量
- 文本换行使用 `PHP_EOL`
- 查询 MySQL 优先使用 MCP 工具而非临时脚本
