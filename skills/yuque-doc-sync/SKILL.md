---
name: yuque-doc-sync
description: 同步/拉取语雀文档并格式化为本地 Markdown（含图片本地下载、表格转 Markdown 表格、保留标题层级与流程图）。当用户提供语雀文档链接并要求保存、同步、拉取、转 Markdown、归档产品文档/需求文档时使用。触发词：同步语雀、拉取语雀文档、语雀链接、语雀产品文档、语雀转 md、yuque doc to markdown。注意：MCP 的 get_doc_by_url 仅适合快速阅读（纯文本、表格被压平），正式归档必须用本 skill 的脚本。
---

# 语雀文档同步（Cookie 方案）

## 前置条件

- 已全局安装 `yuque-cookie-mcp`（`npm i -g github:dove-yang/yuque-cookie-mcp`），项目 `.mcp.json` 配好 `mcp_server_yuque`（可选，仅快速阅读用）
- Cookie 文件：`~/.yuque-mcp/cookies.json`（Windows 即 `C:\Users\<用户>\.yuque-mcp\cookies.json`），由登录生成，**14 天有效**
- 依赖登录：运行 `node "C:\Users\Administrator\AppData\Roaming\npm\node_modules\yuque-cookie-mcp\login.js"`，自动打开 Chrome 登录语雀（个人 + 公司空间 Cookie 都会抓）

## 标准流程

1. **检查 Cookie**：读取 `~/.yuque-mcp/cookies.json`，`expiresAt` 早于当前时间则先走登录（登录需用户在浏览器完成，属交互操作）。
2. **确认输出路径**：用户指定则用之；未指定时按项目惯例放 `hwmis-doc/项目需求/日常需求/<需求目录>/产品文档/产品文档.md`（参考已有需求目录的命名）。
3. **执行拉取**（脚本在 `scripts/fetch_yuque_doc.js`）：

   ```bash
   # 首次使用先装依赖（仅在 node_modules 缺失时执行一次）
   cd ~/.kimi-code/skills/yuque-doc-sync/scripts && npm install

   # Windows 下 HOME 可能未设置，需显式传入；Git Bash 中自动有 HOME
   HOME="C:/Users/Administrator" node ~/.kimi-code/skills/yuque-doc-sync/scripts/fetch_yuque_doc.js \
     "<语雀文档URL>" "<输出md完整路径>"
   ```

4. **验收**（必须逐项确认后交付）：
   - md 开头有来源/标题/更新时间备注块
   - 所有表格为标准 Markdown 表格（`|...|`，不是 HTML `<table>`）
   - 图片链接全部为本地相对路径 `images/xxx`，且图片文件真实存在
   - 正文无残留 `cdn.nlark.com` 外链
   - 向用户说明丢失的格式：删除线、黄色高亮等 inline 样式在转换后丢失，若文档用其表达「废弃/强调」含义需口头提示

## 格式规范（产品文档归档要求）

- 保留：标题层级（atx）、有序/无序列表、加粗、代码块（语雀流程图/代码段会变成 ``` 代码块，保留）
- 表格：首行作表头生成 `|---|---|` 分隔行；单元格内换行压平为空格，`|` 转义为 `\|`
- 图片：下载至 md 同级 `images/` 目录，文件名取 URL 最后一段；md 内用相对路径引用
- 头部备注块：`> 来源 / > 语雀标题 / > 更新时间` 三行，便于追溯

## 技术要点（排错用）

- 数据源：访问 `{docUrl}/markdown` 页面，从 `window.appData = JSON.parse(decodeURIComponent("..."))` 中取 `doc._cachedContent.body`（lake 渲染 HTML）；普通文档页不内嵌正文
- Windows 编码坑：node 的 stdio 输出经 Git Bash 管道可能出现乱码，**不要让脚本把正文打印到 stdout**，一律直接写文件（本脚本已如此设计）
- 语雀表格首行是 `<td>` 不是 `<th>`，turndown-plugin-gfm 默认不转，脚本内已自定义首行作表头的规则
- MCP `get_doc_by_url` / `yuque_get_doc` 返回纯文本（表格被压平、样式全丢），只用于快速看内容，**不要**用它生成交付文档
