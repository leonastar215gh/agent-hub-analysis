# Agent Hub 群聊分析工具

一个用于分析微信群聊天记录并生成 HTML 报告的 Claude Code 技能。

## 功能概述

1. **默认分析单群**：固定分析群聊 **Agent Hub**
2. **查询聊天记录**：通过 chatlog MCP 获取指定日期的聊天数据
3. **智能分析**：生成今日总览、话题分区、可执行清单、关键洞察、资源索引
4. **生成 HTML 报告**：输出美观的 HTML 报告到按日期命名的目录

## 快速开始

### 执行分析

输入 `/chatlog` 命令即可开始分析（默认：**Agent Hub + 今天**）：

- `/chatlog`：分析 Agent Hub 今天
- `/chatlog 昨天`：分析 Agent Hub 昨天
- `/chatlog 2026-03-02`：分析 Agent Hub 指定日期

## 配置选项

日期支持以下格式：

| 配置项 | 说明 | 示例 |
|--------|------|------|
| 日期 | 查询的日期 | 昨天、今天、2026-03-01 |

## 规范与实现（建议只看这三处）

- **唯一结构规范**：`agent-hub-analysis/SKILL.md`
- **命令入口（Claude Code 运行用）**：`agent-hub-analysis/commands/chatlog.md`
- **HTML 生成逻辑**：`agent-hub-analysis/analyzer.py`

## 文件结构

```
agent-hub-analysis/
├── SKILL.md              # 技能定义
├── README.md             # 说明文档
├── analyzer.py           # Python 分析器
├── commands/
│   └── chatlog.md        # /chatlog 命令
└── references/
    └── skill-usage.md   # 参考资料
```

## 依赖

- chatlog MCP 服务（必须配置）
- Python 环境（用于 HTML 生成辅助）

## 错误处理

- 如果群聊不存在：跳过并记录警告
- 如果日期格式错误：提示用户正确的日期格式
- 如果 MCP 不可用：提示用户检查 chatlog MCP 配置
- 如果没有聊天数据：生成空白报告并说明

## 注意事项

1. 确保 chatlog MCP 已配置并运行在 http://127.0.0.1:5030
2. 群聊名称必须与微信群名称完全匹配
3. 日期支持"昨天"、"今天"或具体日期格式
4. 本技能默认只分析群聊 **Agent Hub**
