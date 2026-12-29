---
name: dev-test
description: |
  代码改动后的系统测试流程：函数级验证、数据库验证、浏览器 E2E 模拟用户操作验证。
  当用户需要：(1) 开发完成后自测/验证改动；(2) 模拟用户操作系统页面验证功能；
  (3) 复现线上/本地页面问题；(4) 对列表、搜索、导入等功能做端到端验证时使用。
  触发词：系统测试、自测、验证、E2E、模拟用户操作、页面验证、功能验证、自动化测试。
---

# 系统测试流程（dev-test）

代码改动完成后的标准验证流程。**核心原则：被改动的方法必须真实执行验证，禁止仅以语法检查（php -l）或纯函数测试作为通过依据**——框架行为（如 `column($field, $field)` 键塌陷）、PHP 类型陷阱（如数字字符串数组键转 int 导致 `stripos` 失效）只有真实执行才能暴露。

## 验证分层（按改动范围选择，触库改动三层都要）

### 1. 函数级验证

- 一次性脚本放 `.agents/temp/`（禁止放业务目录），验证完主动删除。
- 纯逻辑函数用最小 bootstrap（不连库）：

```php
define('ROOT_PATH', $root . '/');
define('APP_PATH', $root . '/application/');
require $root . '/thinkphp/base.php';
\think\Loader::addNamespace('app', APP_PATH);
// protected 方法用 ReflectionMethod + setAccessible(true) 调用
```

- 触库方法用完整 bootstrap（仅限本地或测试数据库；不得读取 `.env.product` 或连接生产库）：

```php
require $root . '/thinkphp/base.php';
\think\App::initCommon();
```

- 只读数据核对优先使用 MySQL MCP。需要构造、更新或清理测试数据时，可在本地或测试库通过项目模型或测试脚本执行，限定本次测试数据并优先使用事务回滚或明确清理，不得用于生产库。

### 2. 数据层验证（MySQL MCP）

- 用 MCP 查询验证代码假设是否匹配真实数据形态（字段是否为空、编码形态、填充规则等）。
- 测试输入必须覆盖真实数据形态：数字字符串、`000000000` 前导填充、空值、多值拼接等。
- 生产库查询前先 `information_schema` 评估表量级，遵守 AGENTS.md 的生产查询代价规范。

### 3. 浏览器 E2E 验证（模拟用户完整操作）

工具位置：`.agents/tools/browser/`（Playwright + 系统 Chrome，无头执行；整个 `.agents/tools/` 已 gitignore，不入库）。

**登录态管理（e2e.js）**：

```javascript
const { ensureLogin, newPage, closeBrowser, BASE_URL } = require('../../.agents/tools/browser/e2e.js');
await ensureLogin();        // 首次自动无头登录并保存登录态到 .auth-state.json；失效自动重登
const page = await newPage(); // 带登录态的新页面
```

- 本地站点：`http://xxm.mis.com`；测试凭据通过环境变量 `MIS_TEST_USERNAME` / `MIS_TEST_PASSWORD`，或本地受控文件 `.agents/tools/browser/test-credentials.json` 注入，不得硬编码在代码、规则或提示词中。
- 本地登录验证码已通过 `.env` 的 `login_captcha = false` 关闭（只影响本地）。

**FastAdmin 页面结构要点（本项目实测）**：

- 后台页面在 iframe 中：主页面 URL 带 `?ref=addtabs`，业务内容在 `?addtabs=1` 的子 frame，用 `page.frames().find(f => f.url().includes('xxx?addtabs'))` 定位后再操作。
- 列表搜索面板默认折叠，`input` 不可见，Playwright `fill()` 会超时。用 JS 赋值模拟用户输入：

```javascript
await frame.evaluate((fields) => {
  for (const [name, value] of Object.entries(fields)) {
    const el = document.querySelector(`form input[name="${name}"]`);
    if (el) { el.value = value; el.dispatchEvent(new Event('change', { bubbles: true })); }
  }
  [...document.querySelectorAll('form button')].find(b => b.innerText.trim() === '提交')?.click();
}, { sap_no: 'xxx' });
await page.waitForResponse(r => r.url().includes('filter'), { timeout: 15000 }).catch(() => null);
```

- 列表断言：`$$eval('table tbody tr', ...)` 读单元格文本；空结果行为 "没有找到匹配的记录" 单行，需过滤。
- 每个关键场景截图留证（`page.screenshot`），用完随脚本一起删除。

**业务动作允许清单**：

- 默认允许：列表查询、搜索、查看详情、只读字段核对。
- 任务级确认：新增、编辑、审核、删除、导入、导出、推送等写操作，仅限本次构造的测试数据。
- 禁止：生产域名自动化、真实客户账号、共享超级管理员账号、非本次测试数据的批量操作、权限或系统配置修改。

**验证清单要求**：

- 正常场景 + 边界场景（空结果、无匹配、多值、特殊字符）都要有断言。
- 断言失败的截图保留并附在结论中。
- 验证结论要写明：通过项、未覆盖项（如需 SAP/队列等外部依赖的部分）、建议人工补测项。

## 注意事项

- E2E 依赖页面代码部署到本地站点：本地站点服务的是主仓库工作目录，验证前确认目标分支已签出（或站点指向对应代码），否则验证的是旧代码。
- JS 改动注意浏览器/服务端缓存：无头浏览器每次是新会话无缓存，但仍需确认服务端版本号（上线检查清单要求更新系统版号）。
- 浏览器自动化只用于本地/测试环境，禁止对生产环境执行自动化操作。
