# 完善本地 Agents 信息源和工具

> 文档目的：将「本地 AI Agent + 项目知识源」方案推广到项目组其他成员，说明整体组成、各 MCP 服务的名称与安装配置方法、使用规范与安全注意事项。
> 适用工具：Kimi Code、Cursor、Claude Code、Codex 及其他支持 MCP 的 Agent 工具。
> 最近更新：2026-12-07。

## 一、方案概述

通过给本地 AI Agent 接入项目的信息源和工具，形成项目知识与问题解答的"知识库"，让 Agent 可以直接：

- 查询开发环境 / 生产环境数据库（只读）；
- 检索 MIS 系统日志（订单生命周期日志、框架异常日志等）；
- 查询/操作 TAPD 需求、缺陷、迭代。

整体组成：

```
用户 ⇄ 本地 AI Agent
          │
          ├─ 项目代码 + AGENTS.md 开发规范（本地文件）
          ├─ mcp_server_mysql_* ───────── 开发环境 MySQL（172.16.1.20，只读）
          ├─ mcp_server_mysql_production ─ 生产环境 MySQL（阿里云 RDS，只读）
          ├─ mcp_server_mis_log ───────── MIS 日志服务（远程 HTTP MCP）
          └─ mcp_server_tapd ──────────── TAPD 开放平台 API
```

## 二、MCP 服务清单

| MCP 服务名 | 形态 | 用途 | 安装方式 |
|---|---|---|---|
| `mcp_server_mysql_system` | 本地 npm 包 | 开发库 hanvon_system 只读查询 | npm 全局安装（见 3.3） |
| `mcp_server_mysql_agent` | 同上 | 开发库 hanvon_agent | 同上 |
| `mcp_server_mysql_crm` | 同上 | 开发库 hanvon_crm | 同上 |
| `mcp_server_mysql_delivery` | 同上 | 开发库 hanvon_delivery | 同上 |
| `mcp_server_mysql_financial` | 同上 | 开发库 hanvon_financial | 同上 |
| `mcp_server_mysql_sales` | 同上 | 开发库 hanvon_sales | 同上 |
| `mcp_server_mysql_warehouse` | 同上 | 开发库 hanvon_warehouse | 同上 |
| `mcp_server_mysql_production` | 同上 | 生产环境多库只读查询（专用只读账号 `misbi`） | 同上 + 凭证单独申领（见 3.4） |
| `mcp_server_mis_log` | 远程 HTTP MCP | MIS 日志检索（订单日志、ThinkPHP 框架日志、按目录搜索） | 无需安装，配置 URL + Token（见 3.5） |
| `mcp_server_tapd` | uvx（Python 包） | TAPD 需求/缺陷/迭代/工时操作 | 安装 uv 后即用（见 3.6） |

## 三、安装与配置

### 3.1 前置环境

- Node.js（建议 ≥ 18），确认 `node -v` 可用；
- uv（用于运行 TAPD MCP 的 `uvx`），PowerShell 执行：
  ```powershell
  irm https://astral.sh/uv/install.ps1 | iex
  ```
- Kimi Code CLI：`npm install -g @moonshot-ai/kimi-code`。

### 3.2 配置文件位置与工具差异（先读）

**`.agents/mcp.json` 不是各 Agent 工具都会自动读取的通用配置。**它只是本机可选的共享配置源，而且包含密钥、已被 Git 忽略，新成员克隆项目后不会获得该文件。各工具必须从自己的配置入口接入。

| 工具 | 推荐配置位置 | 配置格式与注意事项 |
|---|---|---|
| Kimi Code | 项目内 `.kimi-code/mcp.json` | 使用本文的 `mcpServers` JSON；该文件已忽略 |
| Cursor | 项目内 `.cursor/mcp.json` | 使用本文的 `mcpServers` JSON；该文件已忽略，不要只创建 `.agents/mcp.json` 后等待 Cursor 自动识别 |
| Claude Code | 用户目录 `~/.claude.json` 的 local scope（推荐） | 通过 `claude mcp add` / `claude mcp add-json` 配置；也可使用项目内已忽略的 `.mcp.json`，但其远程 HTTP 服务必须显式写 `"type": "http"` |
| Codex | 用户目录 `~/.codex/config.toml` | 使用 TOML，不能直接读取上述 JSON，见 3.7；用户级配置位于项目外，不会进入本项目 Git |
| 其他 Agent | 以该工具官方文档为准 | 必须支持本地 stdio、Streamable HTTP 和自定义请求头才能完整接入；配置路径必须位于项目外或已确认被 Git 忽略 |

官方配置说明：[Cursor MCP](https://cursor.com/docs/context/mcp)、[Claude Code MCP](https://code.claude.com/docs/en/mcp)、[Codex MCP](https://developers.openai.com/codex/mcp)。

#### 方式一：各工具独立配置（新成员推荐）

1. 根据上表确定当前工具的配置文件，按 3.3～3.7 添加所需服务，先保留 `<...>` 占位符，不要覆盖该工具已有的其他 MCP 服务。
2. 如果配置文件位于项目内，写入真实密钥前，必须在项目根目录检查忽略规则：

   ```bash
   git check-ignore -v .agents/mcp.json .kimi-code/mcp.json .cursor/mcp.json .mcp.json
   ```

   **实际要写入密钥的每个项目内文件都必须有匹配结果；没有输出就停止配置，不得先写密钥再处理。**不要为了让配置入库而删除忽略规则，也不要使用 `git add -f` 强制添加。
3. 用户在本机编辑器中填写真实密钥，重启或重新加载 Agent 会话后按 3.8 验证。
4. Codex 推荐使用项目外的 `~/.codex/config.toml`。如坚持使用项目级 `.codex/config.toml`，必须先在本地排除该路径并确认 `git check-ignore` 有匹配结果，不能直接写入密钥。

#### 方式二：JSON 工具通过硬链接共用（可选）

Kimi Code、Cursor 等兼容 `mcpServers` JSON 的工具，可以通过 **NTFS 硬链接**共用本机 `.agents/mcp.json`，实现“改一处、多工具生效”。先在 `.agents/mcp.json` 按本文示例完成配置，再在项目根目录执行：

```bat
cmd /c "mklink /H .kimi-code\mcp.json .agents\mcp.json"
cmd /c "mklink /H .cursor\mcp.json .agents\mcp.json"
cmd /c "mklink /H .mcp.json .agents\mcp.json"
```

注意事项：

- 目标文件已存在时命令会失败；先备份并确认其中配置已合并，不要直接覆盖或删除已有配置。
- **采用此方式时只编辑 `.agents/mcp.json`**；若某个工具用“写临时文件再替换”的方式重写配置，硬链接会断开，需要备份合并后重新建立。
- Claude Code 共用此文件时，远程日志服务需补充 `"type": "http"`；首次使用项目级 `.mcp.json` 时还需按 Claude Code 提示批准。
- Codex 使用 TOML，不能通过此方式共用。
- 硬链接只解决“工具读取同一份内容”，不改变 Git 行为；所有链接路径仍须逐一通过 `git check-ignore` 检查。

#### 密钥提供方式与 Agent 操作边界

Agent 可以先完成依赖检查、配置骨架和忽略规则验证，然后向用户列出**缺失密钥项及本地文件位置**。真实密钥由用户从管理员或对应平台取得后，直接填写到本机配置文件，**不要在聊天中粘贴给 Agent**。

| 所需服务 | 用户需要取得并本机填写的信息 |
|---|---|
| 开发环境 MySQL | 开发库账号、开发库密码 |
| 生产环境 MySQL（可选，需审批） | 生产 RDS 地址、生产只读账号密码 |
| MIS 日志 | 日志服务 Token |
| TAPD（可选） | 个人 TAPD API Token、TAPD 昵称 |

安全要求：

- 密码、Token 只能写入项目外配置或已确认忽略的本地配置；不得进入 Git、文档、聊天记录、工单、群聊、日志或临时脚本。
- Agent 不得复述、打印或提交真实密钥；排障时只展示脱敏后的配置。
- 不得把密钥放入 URL 查询参数，也不得使用 `mischeck` 绕过认证。
- 可将下面的指令交给当前 Agent，让它协助完成无密钥部分：

  ```text
  请按本文档第 3 节为我当前使用的 Agent 工具接入所需的 MCP 服务。
  先识别工具对应的配置路径，检查依赖并保留已有 MCP 配置，再生成带 <...> 占位符的配置骨架。
  如果配置文件在项目内，必须先用 git check-ignore 验证；未被忽略时停止，不得写入密钥。
  完成后暂停，只告诉我需要补充的密钥项和应填写的本地文件路径，不要求我在聊天中发送真实密码或 Token。
  等我本机填写并重启后，再验证工具是否可用；全程不得输出、记录或提交真实密钥。
  ```

### 3.3 MySQL MCP（开发环境）

1. 全局安装 npm 包：
   ```bash
   npm install -g @benborla29/mcp-server-mysql
   ```
2. 在 3.2 确定的当前工具配置文件中添加（每个业务库一个服务，以 warehouse 为例，其余复制改名即可；共用硬链接时编辑 `.agents/mcp.json`）：

```json
{
  "mcpServers": {
    "mcp_server_mysql_warehouse": {
      "command": "C:\\Program Files\\nodejs\\node.exe",
      "args": [
        "C:\\Users\\<你的用户名>\\AppData\\Roaming\\npm\\node_modules\\@benborla29\\mcp-server-mysql\\dist\\index.js"
      ],
      "env": {
        "MYSQL_HOST": "172.16.1.20",
        "MYSQL_PORT": "3306",
        "MYSQL_USER": "<开发库账号>",
        "MYSQL_PASS": "<开发库密码>",
        "MYSQL_DB": "hanvon_warehouse",
        "ALLOW_INSERT_OPERATION": "false",
        "ALLOW_UPDATE_OPERATION": "false",
        "ALLOW_DELETE_OPERATION": "false",
        "NODE_PATH": "C:\\Users\\<你的用户名>\\AppData\\Roaming\\npm\\node_modules"
      }
    }
  }
}
```

- 服务命名约定：`mcp_server_mysql_<模块名>`，`MYSQL_DB` 对应 `hanvon_<模块名>`（system / agent / crm / delivery / financial / sales / warehouse）；
- `ALLOW_*_OPERATION` 全部置 `false`，在 MCP 层禁用写操作；
- 路径中的 node、npm 全局目录按本机实际安装位置调整。

### 3.4 MySQL MCP（生产环境，需审批）

生产配置与开发环境类似，差异如下：

```json
"mcp_server_mysql_production": {
  "command": "C:\\Program Files\\nodejs\\node.exe",
  "args": ["...\\mcp-server-mysql\\dist\\index.js"],
  "cwd": "<项目根目录>\\.agents\\secrets\\prod-mysql",
  "env": {
    "MYSQL_HOST": "<生产 RDS 地址，向管理员申领>",
    "MYSQL_PORT": "3306",
    "MYSQL_USER": "misbi",
    "MYSQL_DB": "",
    "MYSQL_SSL": "true",
    "ALLOW_INSERT_OPERATION": "false",
    "ALLOW_UPDATE_OPERATION": "false",
    "ALLOW_DELETE_OPERATION": "false",
    "NODE_PATH": "..."
  }
}
```

要点：

- **多库模式**：`MYSQL_DB` 留空，查询时表名须带库名全限定，如 `hanvon_sales.hw_order`（库名 = `hanvon_` + 模块名）；
- **密码不落配置文件**：密码写在 `cwd` 指向目录下的 `.env` 文件中（`MYSQL_PASS=<密码>`），该目录（`.agents/secrets/`）**禁止提交 Git、禁止通过群/文档传播**，密码单独向管理员申领；
- 生产账号 `misbi` 为数据库层只读账号（仅 SELECT / SHOW VIEW），即使 MCP 层和提示词规则全部失效也无法写库；
- 使用规则见「四、使用规范」，**生产查询须先读规范再用**。

### 3.5 MIS 日志 MCP（远程 HTTP）

无需安装，在 3.2 确定的当前工具配置文件中添加（共用硬链接时编辑 `.agents/mcp.json`）：

```json
"mcp_server_mis_log": {
  "url": "https://mis.ugee.com.cn/api/logmcp/index",
  "headers": {
    "X-Mcp-Token": "<日志服务 Token，向管理员申领>",
    "Accept-Language": "zh-CN"
  }
}
```

提供能力：按订单号获取订单生命周期日志（`get_order_log`）、按日期/级别读取 ThinkPHP 框架日志（`read_think_log`）、日志目录浏览（`list_log_dirs` / `list_log_files`）、关键字检索（`search_logs`）、文件尾部读取（`tail_log`）。

### 3.6 TAPD MCP

```json
"mcp_server_tapd": {
  "command": "C:\\Users\\<你的用户名>\\.local\\bin\\uvx.exe",
  "args": ["mcp-server-tapd"],
  "env": {
    "TAPD_ACCESS_TOKEN": "<个人 TAPD API Token，自行在 TAPD 个人设置中申请>",
    "TAPD_API_BASE_URL": "https://api.tapd.cn",
    "TAPD_BASE_URL": "https://www.tapd.cn",
    "CURRENT_USER_NICK": "<你的 TAPD 昵称>"
  }
}
```

### 3.7 Codex TOML 配置

Codex 不能直接使用上述 JSON。推荐编辑用户目录下的 `~/.codex/config.toml`（Windows 通常为 `C:\Users\<你的用户名>\.codex\config.toml`），该文件位于项目外。以下以 warehouse 和日志服务为例，其余 MySQL 服务按 3.3 复制并修改服务名、库名：

```toml
[mcp_servers.mcp_server_mysql_warehouse]
command = "C:\\Program Files\\nodejs\\node.exe"
args = ["C:\\Users\\<你的用户名>\\AppData\\Roaming\\npm\\node_modules\\@benborla29\\mcp-server-mysql\\dist\\index.js"]

[mcp_servers.mcp_server_mysql_warehouse.env]
MYSQL_HOST = "172.16.1.20"
MYSQL_PORT = "3306"
MYSQL_USER = "<开发库账号>"
MYSQL_PASS = "<开发库密码>"
MYSQL_DB = "hanvon_warehouse"
ALLOW_INSERT_OPERATION = "false"
ALLOW_UPDATE_OPERATION = "false"
ALLOW_DELETE_OPERATION = "false"
NODE_PATH = "C:\\Users\\<你的用户名>\\AppData\\Roaming\\npm\\node_modules"

[mcp_servers.mcp_server_mis_log]
url = "https://mis.ugee.com.cn/api/logmcp/index"
http_headers = { "Accept-Language" = "zh-CN" }
env_http_headers = { "X-Mcp-Token" = "MIS_LOG_MCP_TOKEN" }
```

- 开发库账号、密码由用户按 3.2 的安全流程直接填写到用户级 `config.toml`；生产服务和 TAPD 服务分别按 3.4、3.6 的字段转换为 TOML。
- 日志示例通过 `MIS_LOG_MCP_TOKEN` 环境变量传递 Token，避免把 Token 写进配置。用户需通过 Windows“环境变量”界面设置该用户变量，然后重启 Codex；不要在聊天或命令历史中发送真实 Token。
- Codex 的远程服务也可以使用 `bearer_token_env_var`，但 MIS 日志服务要求 `X-Mcp-Token`，因此这里使用 `env_http_headers`，不能改成 URL 参数。
- 可执行 `codex mcp list` 检查服务是否加载，在 Codex TUI 中用 `/mcp` 查看状态。

### 3.8 验证安装

配置完成后重启 Agent 会话，进入项目目录后确认：

1. 让 Agent 列出可用的 MCP 工具，应能看到 `mysql_query`、`get_order_log`、`get_stories_or_tasks` 等；
2. 试跑一条开发库查询，如：「查一下 hanvon_warehouse 库里有哪些订单相关的表」；
3. 试跑日志查询，如提供一个订单号让 Agent「查一下这个订单的生命周期日志」；
4. 最后执行 `git status --short`，不得出现任何包含真实密钥的配置文件；需要进一步确认时运行 `git check-ignore -v <实际配置文件路径>`，但不要在输出中展示文件内容。

## 四、使用规范（安全红线）

以下规范已写入项目 `AGENTS.md`，Agent 会自动加载，**全体成员必须知晓**：

1. **生产环境只读**：`mcp_server_mysql_production` 禁止任何写操作；所有 MySQL MCP 均已在配置层禁用 INSERT/UPDATE/DELETE。
2. **控制生产查询代价**：优先按主键/索引字段（`order_no`、`id`）等值查询；可能导致大表全表扫描的查询（无前导列 `LIKE '%xx'`、无索引过滤/排序、无 `LIMIT` 的全表聚合），必须先说明风险并人工确认后才执行。
3. **先确认表名再查询**：表名通过模型类确认（`$connection` + `$name`，真实表名 = `hw_` + `$name`），不确定时用 `SHOW TABLES LIKE` 兜底。
4. **禁止 Agent 执行带 `mischeck` 参数的 MIS 请求**（`mis.ugee.com.cn` / `mis-uat.ugee.com.cn` 下带 `mischeck=` 的 URL 可绕过登录执行临时脚本）：Agent 只能生成此类 URL，必须由本人在浏览器执行；已配置 hook 硬拦截。
5. **凭证管理**：所有密码、Token 只存在于本机配置文件、用户环境变量或 `.agents/secrets/` 目录，不进 Git、不进文档、不进聊天记录和群聊。

## 五、安全设计说明与待办

已落实的安全措施（推广前已验证）：

- 生产账号 `misbi` 在数据库层仅授予 SELECT / SHOW VIEW，无 DML/DDL/FILE/SUPER/GRANT 权限，只读由数据库兜底而非仅靠提示词约束；
- 所有 MCP 写操作开关关闭；`mischeck` 请求由 hook 硬拦截，规则与 hook 双重兜底。

推广后需持续跟进的加固项（管理员侧）：

| 优先级 | 事项 | 说明 |
|---|---|---|
| P0 | 收回 `misbi` 的 `LOCK TABLES` 权限 | 该权限对查询无用，但可被用来锁表阻塞线上写入 |
| ~~P0~~ | `.agents/secrets/` 已在 `.gitignore` | ✅ 已确认：`.agents/.gitignore` 整体忽略该目录，凭证不会随仓库外泄 |
| P1 | 配置 `max_execution_time` / 切只读实例 | 服务端兜底慢查询，隔离分析流量与线上主库 |
| P1 | 评估生产数据进入 LLM 上下文的合规性 | 查询结果会发送给模型服务商，涉及客户信息的表建议脱敏视图替代 |
| P2 | 每人独立只读账号 | 目前共享 `misbi`，审计无法区分到个人 |
| P2 | 开启 SSL 证书校验 | 当前 `REJECT_UNAUTHORIZED=false`，存在中间人攻击面 |

## 六、常见问题

- **改了 mcp.json 没生效**：需重启 Agent 会话；若改的是 `.agents/mcp.json` 但工具未生效，检查硬链接是否断开（见 3.2）。
- **查询报 "SELECT command denied"**：正常，说明账号无该库/表权限，按业务库名换对应的 MCP 服务查询。
- **生产查询报错或超时**：先检查是否走了索引、是否缺 `LIMIT`；大表分析需求优先找管理员导出或在只读实例执行。
