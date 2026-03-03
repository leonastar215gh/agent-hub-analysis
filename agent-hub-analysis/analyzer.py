#!/usr/bin/env python3
"""
Agent Hub 群聊分析工具
用于分析微信群聊天记录并生成 HTML 报告
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

# 尝试导入 jinja2，如果不可用则使用内置模板
try:
    from jinja2 import Template
    HAS_JINJA2 = True
except ImportError:
    HAS_JINJA2 = False


class ChatAnalyzer:
    """聊天记录分析器"""

    def __init__(self, chat_data: list, group_name: str, date_str: str):
        self.chat_data = chat_data
        self.group_name = group_name
        self.date_str = date_str
        self.messages = self._parse_messages()

    def _parse_messages(self) -> list:
        """解析消息数据"""
        messages = []
        for item in self.chat_data:
            text = item.get('text', '')
            if not text:
                continue

            # 格式: "发送者 时间\n消息内容" 或 "发送者 时间"
            parts = text.split('\n', 1)
            header = parts[0] if len(parts) > 0 else ''
            content = parts[1] if len(parts) > 1 else header

            # 提取发送者信息
            sender_match = re.match(r'(.+?)\s+(\d{2}:\d{2}:\d{2})', header)
            if sender_match:
                sender = sender_match.group(1).strip()
                time = sender_match.group(2)
            else:
                sender = header.strip()[:30] if header.strip() else '未知'
                time = ''

            messages.append({
                'sender': sender,
                'time': time,
                'content': content.strip(),
                'raw': text
            })
        return messages

    def get_stats(self) -> dict:
        """获取统计数据"""
        speakers = {}
        for msg in self.messages:
            sender = msg['sender']
            speakers[sender] = speakers.get(sender, 0) + 1

        sorted_speakers = sorted(speakers.items(), key=lambda x: x[1], reverse=True)

        return {
            'message_count': len(self.messages),
            'speaker_count': len(speakers),
            'top_speakers': sorted_speakers[:10]
        }

    def extract_topics(self) -> list:
        """提取话题"""
        topics = []
        current_topic = None
        current_messages = []

        # 话题关键词映射到标签
        topic_keywords = {
            'LLM as Judge': ['llm as judge', 'judge', '评分', '打分', 'eval'],
            'RL环境': ['rl env', '环境', 'reward', '奖励', 'training'],
            'Rubric': ['rubric', '评分标准', '评估标准'],
            '数据合成': ['数据合成', '数据标注', 'distill', '训练数据', 'data'],
            'GUI Agent': ['gui', 'agent', '界面', 'browser'],
            '论文': ['paper', 'arxiv', '论文'],
            '工具': ['tool', '工具', 'repo'],
            '推理': ['inference', '推理', 'serving', '部署'],
            '模型': ['model', '模型', 'llm', '大模型'],
        }

        topic_tag_map = {
            'LLM as Judge': 'Eval',
            'RL环境': 'Training',
            'Rubric': 'Eval',
            '数据合成': 'Data',
            'GUI Agent': 'Agent',
            '论文': 'Paper',
            '工具': 'Tool',
            '推理': 'Inference',
            '模型': 'LLM',
        }

        for msg in self.messages:
            content_lower = msg['content'].lower()

            # 检查是否是引用/回复
            is_reply = content_lower.startswith('>') or '引用' in msg['content']

            # 检查是否匹配话题关键词
            matched_topic = None
            for topic, kws in topic_keywords.items():
                if any(kw in content_lower for kw in kws):
                    matched_topic = topic
                    break

            if matched_topic and not is_reply:
                if current_topic != matched_topic:
                    if current_topic and current_messages:
                        topics.append({
                            'name': current_topic,
                            'messages': current_messages.copy(),
                            'tag': topic_tag_map.get(current_topic, 'General')
                        })
                    current_topic = matched_topic
                    current_messages = []

            if current_topic:
                current_messages.append(msg)

        # 添加最后一个话题
        if current_topic and current_messages:
            topics.append({
                'name': current_topic,
                'messages': current_messages,
                'tag': topic_tag_map.get(current_topic, 'General')
            })

        return topics

    def extract_links(self) -> list:
        """提取外部链接"""
        links = []
        url_pattern = r'https?://[^\s\)\]⟩]+'

        for msg in self.messages:
            found = re.findall(url_pattern, msg['content'])
            for url in found:
                # 判断链接类型
                link_type = 'unknown'
                if 'arxiv.org/abs' in url or 'arxiv.org/pdf' in url:
                    link_type = 'paper'
                elif 'github.com' in url or 'github.io' in url:
                    link_type = 'repo'
                elif 'x.com' in url or 'twitter.com' in url:
                    link_type = 'tweet'
                elif 'blog' in url or 'medium' in url:
                    link_type = 'blog'
                elif 'issue' in url or 'pr' in url:
                    link_type = 'issue'
                elif 'benchmark' in url:
                    link_type = 'benchmark'

                # 截取预览文本
                preview = msg['content'].replace(url, '').strip()[:80]

                links.append({
                    'url': url,
                    'type': link_type,
                    'sender': msg['sender'],
                    'preview': preview
                })

        return links

    def extract_conclusions(self) -> list:
        """提取关键结论"""
        conclusions = []
        for msg in self.messages:
            content = msg['content']
            # 提取包含结论性语句的消息
            conclusion_keywords = ['感觉', '建议', '认为', '其实', '确实', '推荐', '发现', '观点']
            if any(kw in content.lower() for kw in conclusion_keywords):
                # 过滤太短或太长的消息
                if 10 < len(content) < 300:
                    conclusions.append({
                        'sender': msg['sender'],
                        'content': content.strip(),
                        'time': msg['time']
                    })

        return conclusions[:10]

    def extract_action_items(self) -> dict:
        """提取可执行清单"""
        to_try = []
        to_read = []
        to_implement = []

        for msg in self.messages:
            content = msg['content'].lower()

            # To-try: 尝试某东西
            if any(kw in content for kw in ['可以试', '建议试', '值得试', 'try', '尝试']):
                if len(msg['content']) < 200:
                    to_try.append(msg)

            # To-read: 论文、博客
            if any(kw in content for kw in ['paper', 'arxiv', '论文', '博客', 'blog', '读一下', '看看']):
                if 'http' in msg['content'] or len(msg['content']) < 150:
                    to_read.append(msg)

            # To-implement: 落地实现
            if any(kw in content for kw in ['实现', '落地', 'implement', '可以做', '可以试', '工程']):
                if len(msg['content']) < 200:
                    to_implement.append(msg)

        return {
            'to_try': to_try[:5],
            'to_read': to_read[:5],
            'to_implement': to_implement[:5]
        }

    def extract_insights(self) -> list:
        """提取关键洞察"""
        insights = []

        insight_keywords = {
            '技巧': ['技巧', 'trick', 'tip', '优化', '提升'],
            '经验法则': ['经验', '法则', 'rule of thumb', '通常', '一般'],
            '坑位': ['坑', '雷', '注意', '问题', 'bug', '错误'],
            '对比': ['vs', '对比', '比较', '哪个好', '差异']
        }
        insight_class_map = {
            '技巧': 'trick',
            '经验法则': 'rule',
            '坑位': 'anti',
            '对比': 'compare',
        }

        for msg in self.messages:
            content_lower = msg['content'].lower()
            for insight_type, keywords in insight_keywords.items():
                if any(kw in content_lower for kw in keywords):
                    if 15 < len(msg['content']) < 250:
                        insights.append({
                            'type': insight_type,
                            'class': insight_class_map.get(insight_type, 'trick'),
                            'sender': msg['sender'],
                            'content': msg['content'].strip()
                        })
                        break

        return insights[:10]

    def generate_summary(self) -> dict:
        """生成摘要"""
        stats = self.get_stats()
        topics = self.extract_topics()
        links = self.extract_links()
        conclusions = self.extract_conclusions()
        action_items = self.extract_action_items()
        insights = self.extract_insights()

        # 生成一句话摘要
        if topics:
            topic_names = [t['name'] for t in topics[:3]]
            summary = f"今日共 {stats['message_count']} 条消息，{stats['speaker_count']} 人参与，主要讨论了 {', '.join(topic_names)}"
        else:
            summary = f"今日共 {stats['message_count']} 条消息，{stats['speaker_count']} 人参与"

        return {
            'summary': summary,
            'conclusions': conclusions,
            'topics': topics,
            'links': links,
            'action_items': action_items,
            'insights': insights,
            'top_speakers': stats['top_speakers']
        }


class HTMLGenerator:
    """HTML 报告生成器"""

    def __init__(self, group_name: str, date_str: str):
        self.group_name = group_name
        self.date_str = date_str

    def generate(self, stats: dict, analysis: dict) -> str:
        """生成 HTML 报告"""
        if HAS_JINJA2:
            return self._generate_jinja(stats, analysis)
        else:
            return self._generate_template(stats, analysis)

    def _generate_jinja(self, stats: dict, analysis: dict) -> str:
        """使用 Jinja2 模板生成"""
        template = Template(self._get_template())

        return template.render(
            group_name=self.group_name,
            date=self.date_str,
            stats=stats,
            summary=analysis.get('summary', ''),
            conclusions=analysis.get('conclusions', []),
            topics=analysis.get('topics', []),
            links=analysis.get('links', []),
            action_items=analysis.get('action_items', {}),
            insights=analysis.get('insights', []),
            top_speakers=analysis.get('top_speakers', []),
            generated_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )

    def _generate_template(self, stats: dict, analysis: dict) -> str:
        """使用内置模板生成"""
        template_str = self._get_template()

        # 简单的模板替换
        html = template_str.replace('{{group_name}}', self.group_name)
        html = html.replace('{{date}}', self.date_str)
        html = html.replace('{{stats.message_count}}', str(stats.get('message_count', 0)))
        html = html.replace('{{stats.speaker_count}}', str(stats.get('speaker_count', 0)))
        html = html.replace('{{summary}}', analysis.get('summary', ''))
        html = html.replace('{{generated_at}}', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

        return html

    def _get_topic_tag_class(self, tag: str) -> str:
        """获取话题标签样式"""
        tag_classes = {
            'Eval': 'tag-eval',
            'Training': 'tag-training',
            'Data': 'tag-data',
            'Agent': 'tag-agent',
            'Paper': 'tag-paper',
            'Tool': 'tag-tool',
            'Inference': 'tag-inference',
            'LLM': 'tag-llm'
        }
        return tag_classes.get(tag, 'tag-default')

    def _get_link_icon(self, link_type: str) -> str:
        """获取链接图标"""
        icons = {
            'paper': '📄',
            'repo': '💻',
            'blog': '📝',
            'tweet': '🐦',
            'issue': '🐛',
            'benchmark': '📊',
            'unknown': '🔗'
        }
        return icons.get(link_type, '🔗')

    def _escape_html(self, text: str) -> str:
        """转义 HTML 特殊字符"""
        return (text
                .replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
                .replace('"', '&quot;')
                .replace("'", '&#39;'))

    def _truncate(self, text: str, max_len: int = 100) -> str:
        """截断文本"""
        if len(text) <= max_len:
            return text
        return text[:max_len] + '...'

    def _get_template(self) -> str:
        """获取 HTML 模板"""
        return '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{group_name}} 群聊分析 - {{date}}</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            padding: 20px;
            color: #eee;
        }
        .container { max-width: 1000px; margin: 0 auto; }
        header {
            text-align: center;
            margin-bottom: 30px;
            padding: 30px;
            background: rgba(255,255,255,0.1);
            border-radius: 16px;
        }
        h1 { font-size: 2em; margin-bottom: 10px; color: #00d4ff; }
        .subtitle { color: #888; font-size: 1em; }
        .stats {
            display: flex;
            justify-content: center;
            gap: 40px;
            margin-top: 20px;
        }
        .stat { text-align: center; }
        .stat-value { font-size: 2em; color: #00d4ff; font-weight: bold; }
        .stat-label { font-size: 0.85em; color: #888; margin-top: 5px; }

        .card {
            background: rgba(255,255,255,0.08);
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 20px;
        }
        .card h2 {
            font-size: 1.3em;
            margin-bottom: 16px;
            color: #00d4ff;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .summary-text { font-size: 1.1em; line-height: 1.7; color: #ddd; }

        .conclusions { list-style: none; }
        .conclusions li {
            padding: 12px 0;
            border-bottom: 1px solid rgba(255,255,255,0.1);
            line-height: 1.6;
        }
        .conclusions li:last-child { border-bottom: none; }
        .speaker { color: #ff6b9d; font-weight: 500; margin-right: 8px; }

        .thread {
            background: rgba(255,255,255,0.05);
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 12px;
        }
        .thread-header {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 12px;
        }
        .thread-header h3 { font-size: 1.1em; color: #ff6b9d; }
        .tag {
            padding: 3px 10px;
            border-radius: 6px;
            font-size: 0.75em;
            font-weight: 500;
        }
        .tag-eval { background: rgba(0,212,255,0.2); color: #00d4ff; }
        .tag-training { background: rgba(0,255,136,0.2); color: #00ff88; }
        .tag-data { background: rgba(255,200,0,0.2); color: #ffc800; }
        .tag-agent { background: rgba(255,100,150,0.2); color: #ff6496; }
        .tag-paper { background: rgba(150,100,255,0.2); color: #9664ff; }
        .tag-tool { background: rgba(100,200,255,0.2); color: #64c8ff; }
        .tag-inference { background: rgba(255,150,50,0.2); color: #ff9632; }
        .tag-llm { background: rgba(50,200,150,0.2); color: #32c896; }
        .tag-default { background: rgba(255,255,255,0.1); color: #ccc; }

        .thread-messages { list-style: none; }
        .thread-messages li {
            padding: 10px 0;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }
        .thread-messages li:last-child { border-bottom: none; }
        .msg-time { color: #666; font-size: 0.8em; margin-right: 8px; }
        .msg-content { color: #ccc; line-height: 1.5; margin-top: 4px; }

        .action-section { margin-bottom: 16px; }
        .action-section h3 {
            font-size: 1em;
            color: #4ecdc4;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .action-list { list-style: none; }
        .action-list li {
            padding: 8px 12px;
            background: rgba(255,255,255,0.05);
            border-radius: 8px;
            margin-bottom: 8px;
            font-size: 0.9em;
        }

        .insight { padding: 12px; background: rgba(255,255,255,0.05); border-radius: 8px; margin-bottom: 10px; }
        .insight-type {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 0.75em;
            margin-bottom: 8px;
        }
        .insight-type.trick { background: rgba(0,212,255,0.2); color: #00d4ff; }
        .insight-type.rule { background: rgba(0,255,136,0.2); color: #00ff88; }
        .insight-type.anti { background: rgba(255,100,150,0.2); color: #ff6496; }
        .insight-type.compare { background: rgba(150,100,255,0.2); color: #9664ff; }

        .links { list-style: none; display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 12px; }
        .links li {
            padding: 12px;
            background: rgba(255,255,255,0.05);
            border-radius: 8px;
            display: flex;
            align-items: flex-start;
            gap: 10px;
        }
        .link-icon { font-size: 1.2em; }
        .link-content { flex: 1; min-width: 0; }
        .links a {
            color: #4ecdc4;
            text-decoration: none;
            word-break: break-all;
            display: block;
            margin-bottom: 4px;
        }
        .links a:hover { text-decoration: underline; }
        .link-meta { font-size: 0.8em; color: #666; }

        .top-speakers { display: flex; flex-wrap: wrap; gap: 10px; }
        .speaker-badge {
            padding: 6px 12px;
            background: rgba(255,255,255,0.1);
            border-radius: 20px;
            font-size: 0.85em;
        }
        .speaker-count { color: #00d4ff; margin-left: 5px; }

        .empty { color: #666; font-style: italic; }

        footer {
            text-align: center;
            margin-top: 30px;
            color: #666;
            font-size: 0.85em;
            padding-bottom: 20px;
        }

        @media (max-width: 768px) {
            .container { padding: 0 10px; }
            .stats { gap: 20px; }
            .links { grid-template-columns: 1fr; }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>{{group_name}}</h1>
            <div class="subtitle">{{date}} 群聊分析报告</div>
            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{{stats.message_count}}</div>
                    <div class="stat-label">消息数</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{{stats.speaker_count}}</div>
                    <div class="stat-label">参与人数</div>
                </div>
            </div>
        </header>

        <div class="card">
            <h2>📊 今日总览</h2>
            <p class="summary-text">{{summary}}</p>
        </div>

        <div class="card">
            <h2>🏆 活跃成员</h2>
            <div class="top-speakers">
                {% for speaker, count in top_speakers[:10] %}
                <span class="speaker-badge">{{speaker}}<span class="speaker-count">{{count}}</span></span>
                {% endfor %}
            </div>
        </div>

        <div class="card">
            <h2>💡 关键结论</h2>
            {% if conclusions %}
            <ul class="conclusions">
                {% for c in conclusions[:7] %}
                <li><span class="speaker">{{c.sender}}</span> {{c.content}}</li>
                {% endfor %}
            </ul>
            {% else %}
            <p class="empty">暂无关键结论</p>
            {% endif %}
        </div>

        <div class="card">
            <h2>💬 话题分区</h2>
            {% if topics %}
                {% for topic in topics %}
                <div class="thread">
                    <div class="thread-header">
                        <h3>{{topic.name}}</h3>
                        <span class="tag tag-{{topic.tag|lower}}">{{topic.tag}}</span>
                    </div>
                    <ul class="thread-messages">
                        {% for msg in topic.messages[:8] %}
                        <li>
                            <span class="speaker">{{msg.sender}}</span>
                            <span class="msg-time">{{msg.time}}</span>
                            <p class="msg-content">{{msg.content[:200]}}</p>
                        </li>
                        {% endfor %}
                    </ul>
                </div>
                {% endfor %}
            {% else %}
            <p class="empty">暂无话题数据</p>
            {% endif %}
        </div>

        <div class="card">
            <h2>✅ 可执行清单</h2>
            {% if action_items.to_try or action_items.to_read or action_items.to_implement %}
            <div class="action-section">
                <h3>🎯 To-try</h3>
                {% if action_items.to_try %}
                <ul class="action-list">
                    {% for item in action_items.to_try %}
                    <li><span class="speaker">{{item.sender}}</span> {{item.content[:100]}}</li>
                    {% endfor %}
                </ul>
                {% else %}
                <p class="empty">暂无</p>
                {% endif %}
            </div>
            <div class="action-section">
                <h3>📚 To-read</h3>
                {% if action_items.to_read %}
                <ul class="action-list">
                    {% for item in action_items.to_read %}
                    <li><span class="speaker">{{item.sender}}</span> {{item.content[:100]}}</li>
                    {% endfor %}
                </ul>
                {% else %}
                <p class="empty">暂无</p>
                {% endif %}
            </div>
            <div class="action-section">
                <h3>🛠️ To-implement</h3>
                {% if action_items.to_implement %}
                <ul class="action-list">
                    {% for item in action_items.to_implement %}
                    <li><span class="speaker">{{item.sender}}</span> {{item.content[:100]}}</li>
                    {% endfor %}
                </ul>
                {% else %}
                <p class="empty">暂无</p>
                {% endif %}
            </div>
            {% else %}
            <p class="empty">暂无可执行项</p>
            {% endif %}
        </div>

        <div class="card">
            <h2>🔑 关键洞察</h2>
            {% if insights %}
                {% for insight in insights %}
                <div class="insight">
                    <span class="insight-type {{insight.class}}">{{insight.type}}</span>
                    <p><span class="speaker">{{insight.sender}}</span> {{insight.content}}</p>
                </div>
                {% endfor %}
            {% else %}
            <p class="empty">暂无关键洞察</p>
            {% endif %}
        </div>

        <div class="card">
            <h2>🔗 资源索引</h2>
            {% if links %}
            <ul class="links">
                {% for link in links %}
                <li>
                    <span class="link-icon">{{
                        '📄' if link.type == 'paper' else
                        '💻' if link.type == 'repo' else
                        '📝' if link.type == 'blog' else
                        '🐦' if link.type == 'tweet' else
                        '🐛' if link.type == 'issue' else
                        '📊' if link.type == 'benchmark' else
                        '🔗'
                    }}</span>
                    <div class="link-content">
                        <a href="{{link.url}}" target="_blank">{{link.url[:60]}}{% if link.url|length > 60 %}...{% endif %}</a>
                        <span class="link-meta">{{link.type}} | {{link.sender}}</span>
                    </div>
                </li>
                {% endfor %}
            </ul>
            {% else %}
            <p class="empty">暂无链接数据</p>
            {% endif %}
        </div>

        <footer>
            <p>由 Claude Code 自动生成 | 生成时间: {{generated_at}}</p>
        </footer>
    </div>
</body>
</html>'''


def parse_date(date_str: str) -> str:
    """解析日期字符串"""
    date_str = date_str.strip().lower()

    if date_str in ['今天', 'today']:
        return datetime.now().strftime('%Y-%m-%d')
    elif date_str in ['昨天', 'yesterday']:
        yesterday = datetime.now() - timedelta(days=1)
        return yesterday.strftime('%Y-%m-%d')
    else:
        # 尝试解析具体日期
        for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%m/%d', '%Y年%m月%d日']:
            try:
                return datetime.strptime(date_str, fmt).strftime('%Y-%m-%d')
            except ValueError:
                continue

        raise ValueError(f"无法解析日期: {date_str}")


def parse_config_file(file_path: str) -> list:
    """解析群聊配置文件"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"配置文件不存在: {file_path}")
        return []
    except Exception as e:
        print(f"读取配置文件失败: {e}")
        return []

    groups = []
    current_group = None

    for line in content.split('\n'):
        line = line.strip()

        # 跳过空行和注释
        if not line or line.startswith('#'):
            continue

        # 检测群聊名称 (以 ## 开头)
        if line.startswith('##'):
            if current_group:
                groups.append(current_group)
            current_group = {
                'name': line.lstrip('#').strip(),
                'date': '昨天',
                'format': 'HTML'
            }
        # 检测配置项
        elif current_group and '-' in line and ':' in line:
            key, value = line.split(':', 1)
            key = key.strip().lstrip('-').strip()
            value = value.strip()

            if '日期' in key:
                current_group['date'] = value
            elif '格式' in key:
                current_group['format'] = value

    if current_group:
        groups.append(current_group)

    return groups


def generate_html_report(group_name: str, date_str: str, chat_data: list, output_dir: str = 'output') -> str:
    """生成 HTML 报告"""
    # 分析数据
    analyzer = ChatAnalyzer(chat_data, group_name, date_str)
    stats = analyzer.get_stats()
    analysis = analyzer.generate_summary()

    # 生成 HTML
    generator = HTMLGenerator(group_name, date_str)
    html_content = generator.generate(stats, analysis)

    # 保存文件
    output_path = Path(output_dir) / f"{group_name}-{date_str}"
    output_path.mkdir(parents=True, exist_ok=True)
    file_path = output_path / 'index.html'

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    return str(file_path)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Agent Hub 群聊分析工具')
    parser.add_argument('--config', '-c', default=None, help='群聊配置文件路径（可选）')
    parser.add_argument('--output', '-o', default='output', help='输出目录')
    parser.add_argument('--group', '-g', default='Agent Hub', help='群聊名称（默认：Agent Hub）')
    parser.add_argument('--date', '-d', default='今天', help='日期（默认：今天；也可用 昨天/2026-03-02 等）')
    args = parser.parse_args()

    groups = []
    # 可选：如果提供了配置文件且存在，则仍可用配置文件生成群聊列表
    if args.config and os.path.exists(args.config):
        groups = parse_config_file(args.config)

    # 默认：只分析一个群（Agent Hub）
    if not groups:
        groups = [{
            'name': args.group,
            'date': args.date,
            'format': 'HTML'
        }]

    print(f"找到 {len(groups)} 个群聊配置")

    for group in groups:
        print(f"\n分析群聊: {group['name']}")
        print(f"日期: {group['date']}")
        print(f"格式: {group['format']}")

        # 解析日期
        try:
            actual_date = parse_date(group['date'])
            print(f"实际日期: {actual_date}")
        except ValueError as e:
            print(f"日期格式错误: {e}")
            continue

        # TODO: 这里应该调用 MCP 获取实际数据
        # 由于是 Python 脚本，实际调用需要通过 Claude Code 的 MCP 工具
        print("请在 Claude Code 中使用 /chatlog 命令来执行完整分析")


if __name__ == '__main__':
    main()
