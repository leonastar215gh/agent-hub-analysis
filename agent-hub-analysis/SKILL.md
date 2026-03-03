# Agent Hub 群聊分析工具

这是一个用于分析微信群聊天记录并生成 HTML 报告的工具。

## 功能概述

1. **默认分析单群**：固定分析群聊 **Agent Hub**
2. **查询聊天记录**：通过 chatlog MCP 获取指定日期的聊天数据
3. **智能分析**：生成总览、话题分区、可执行清单、关键洞察、资源索引
4. **生成 HTML 报告**：输出美观的 HTML 报告到按日期命名的目录

## 使用方法

### 执行分析

输入 `/chatlog` 命令即可开始分析（默认：**Agent Hub + 今天**）：

- `/chatlog`：分析 Agent Hub 今天
- `/chatlog 昨天`：分析 Agent Hub 昨天
- `/chatlog 2026-03-02`：分析 Agent Hub 指定日期

## 执行流程

当用户输入 `/chatlog` 时，执行以下步骤：

### Step 1: 确定群聊与日期
- 群聊：固定为 **Agent Hub**
- 日期：来自命令参数（若未提供则默认为“今天”）

### Step 2: 查询聊天记录
对每个群聊，使用以下 MCP 工具获取数据：
- `mcp__chatlog__query_chat_room` - 获取群聊信息
- `mcp__chatlog__query_chat_log` - 获取指定日期的聊天记录
- `mcp__chatlog__query_recent_chat` - 获取最近会话列表（备用）

### Step 3: 智能分析
对获取的聊天数据进行深度分析：

#### 3.1 今日总览
- **一句话摘要**：凝练今天群里的核心话题
- **3-7条关键结论**：结论式陈述，不是复述
- **热度分布**：话题 Top N（按消息量/参与人数）
- **重要事件**：新 paper / 新 release / 新 benchmark / 新价格变动

#### 3.2 话题分区（Topic Threads）
每个话题块包含：
- 话题标题 + 标签（如：Training / Inference / Serving / LLM Systems / Eval）
- 结论摘要（bullet points）
- 讨论过程（谁主张 A，谁主张 B，分歧在哪里）
- 证据与引用：关键消息引用、外部链接（paper、repo、issue、blog）
- 可复现要点：命令、配置、超参、硬件、版本

#### 3.3 可执行清单（Actionable）
- **To-try 列表**：值得试的工具/参数/思路（附预计收益 & 风险）
- **To-read 列表**：paper/blog/repo（按重要/可快速读/需深读分级）
- **To-implement 列表**：能落地的工程任务
- **Owner/认领机制**：谁说要做、预计什么时候回报

#### 3.4 关键洞察库（Insights）
- **技巧/Trick**：某类 attention kernel 在某架构上的表现
- **经验法则/Rule of thumb**：batch size、tensor parallel 切分经验
- **坑位/Anti-pattern**：常见踩雷点
- **对比结论**：A vs B 的 trade-off

#### 3.5 资源索引（References）
- 链接聚合：paper / repo / issue / PR / benchmark
- 引用关系：这条结论依赖哪些链接
- 可信度标注：实测/生产经验/推测/二手转述

### Step 4: 生成HTML报告
生成现代化的 HTML 页面，包含：
- 渐变背景
- 卡片式布局
- 响应式设计
- 可折叠的关键引用
- 标签化的主题分类

HTML 样式参考：
- 主色调：深色系 (#1a1a2e → #16213e)
- 强调色：青色 (#00d4ff)、粉色 (#ff6b9d)
- 卡片背景：rgba(255,255,255,0.08)
- 字体：-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto

### Step 5: 输出文件
- 保存到 `output/{群聊名}-{日期}/index.html`
- 如果是"昨天"，则使用实际日期
- 覆盖已有的同名文件

## 配置选项

日期支持以下配置项：

| 配置项 | 说明 | 示例 |
|--------|------|------|
| 日期 | 查询的日期 | 昨天、今天、2026-03-01 |

## 错误处理

- 如果群聊不存在：跳过并记录警告
- 如果日期格式错误：提示用户正确的日期格式
- 如果 MCP 不可用：提示用户检查 chatlog MCP 配置
- 如果没有聊天数据：生成空白报告并说明

## 示例输出

生成的 HTML 包含以下部分：

```html
<!-- 头部统计 -->
<div class="stats">
  <div class="stat"><div class="stat-value">70+</div><div class="stat-label">消息数</div></div>
  <div class="stat"><div class="stat-value">30+</div><div class="stat-label">参与人数</div></div>
</div>

<!-- 今日总览 -->
<div class="topic">
  <h2>📊 今日总览</h2>
  <p class="summary">一句话摘要...</p>
  <ul class="conclusions"><li>关键结论1</li>...</ul>
</div>

<!-- 话题分区 -->
<div class="topic">
  <h2>💬 话题分区</h2>
  <div class="thread"><h3>LLM as Judge</h3><span class="tag">Eval</span>...</div>
</div>

<!-- 可执行清单 -->
<div class="topic">
  <h2>✅ 可执行清单</h2>
  <div class="todo"><h3>To-try</h3>...</div>
</div>
```

## 依赖

- chatlog MCP 服务（必须配置）
- Python 环境（用于 HTML 生成辅助）

## 注意事项

1. 确保 chatlog MCP 已配置并运行在 http://127.0.0.1:5030
2. 群聊名称必须与微信群名称完全匹配
3. 日期支持"昨天"、"今天"或具体日期格式
4. 本技能默认只分析群聊 **Agent Hub**
