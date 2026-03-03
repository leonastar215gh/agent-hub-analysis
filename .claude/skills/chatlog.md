# 分析微信群聊天记录（Agent Hub），生成 HTML 日报

当用户输入 `/chatlog` 时执行。**本 skill 固定只整理一个群：Agent Hub**。

> 重要：日报栏目结构与写作规范以 `D:\Claude Code\agent-hub-analysis\SKILL.md` 为准。执行时应先读取该文件，并严格按其中 Step 3（智能分析）的结构输出。

## 1) 解析参数

- **群聊**：固定为 `Agent Hub`（用户无需输入群名）
- **日期**：用户可输入：
  - `/chatlog` → 今天
  - `/chatlog 昨天` / `/chatlog 今天` / `/chatlog 2026-03-01`

将“今天/昨天”等相对日期**转换为实际日期字符串** `YYYY-MM-DD`，再用于 MCP 查询。

## 2) 查询聊天记录（MCP）

使用 chatlog MCP 工具：

1. `mcp__chatlog__query_chat_room`
   - 用 `Agent Hub` 查询群聊信息
   - **优先从返回结果中获取 talker 的完整标识**（通常包含 `@chatroom`），不要手写猜测

2. `mcp__chatlog__query_chat_log`
   - 参数：
     - `talker`: 第 1 步返回的 talker 完整标识
     - `time`: 第 1 步解析出的 `YYYY-MM-DD`

## 3) 智能分析（按 SKILL.md）

读取 `D:\Claude Code\agent-hub-analysis\SKILL.md`，严格按其中 Step 3 输出（核心栏目：今日总览、话题分区、可执行清单、关键洞察、资源索引）。**所有分析结果使用中文输出。**

## 4) 生成 HTML 报告并保存

- 输出到：`D:\Claude Code\agent-hub-analysis\output\{群聊名}-{日期}\index.html`
- HTML 样式：深色渐变背景、卡片式布局、响应式设计（细节见 `SKILL.md` / `analyzer.py`）

## 错误处理

- MCP 返回 "not connected"：提示检查 chatlog MCP 服务是否启动、配置是否指向 `127.0.0.1:5030/sse`
- 群聊查询不到：提示先用 `mcp__chatlog__query_recent_chat` 查看可用会话，再确认群聊标识
- 无聊天数据：生成空白报告并说明原因
