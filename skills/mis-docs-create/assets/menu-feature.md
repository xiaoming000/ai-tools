---
doc_id: {{doc_id}}
doc_type: menu_feature
title: {{title}}
status: draft
menu_id: {{menu_id}}
menu_path: {{menu_path}}
owners:
  product: {{product_owner}}
  developer: {{developer_owner}}
updated_by: {{git_user}}
updated_at: {{date}}
verified_at: {{date}}
code_ref: {{code_ref}}
code_commit: {{code_commit}}
change_refs: {{change_refs}}
---

# {{title}}

> 仅用于有独立业务规则、独立页面或独立操作的功能。若只是主文档页面的平台/标签/异常类型入口，不要创建本文档，改在主文档子入口清单登记。
>
> 本文描述 {{code_ref}}@{{code_commit}} 基线下的系统现状。未确认内容集中在文末，不作为既定规则。

## 一、功能概述

说明用途、适用角色、适用和不适用范围。

## 二、角色与入口

| 项目 | 内容 |
|---|---|
| 系统菜单 | {{menu_path}} |
| 适用角色 | 待核对 |
| 页面/操作入口 | 待核对 |

## 三、前置条件与主流程

列出状态、权限、配置等准入条件，并描述用户操作和系统处理主流程。

## 四、业务规则与状态流转

| 规则/状态 | 当前行为 | 依据 |
|---|---|---|
| 待核对 | 待核对 | 待核对 |

## 五、异常与提示

| 场景 | 系统处理/提示 | 依据 |
|---|---|---|
| 待核对 | 待核对 | 待核对 |

## 六、系统副作用

说明数据、库存、日志、消息、队列、定时任务和第三方系统联动；不涉及的项目明确写“不涉及”。

## 七、配置与环境差异

列出影响行为的配置、环境隔离和未启用能力；没有则写“未发现”。

> 正文到此结束。代码来源登记到 `_meta/doc-sources.yaml`，证据与待确认项写入证据包，不在正文设置“技术附录与来源”“已知限制与待确认项”章节。
