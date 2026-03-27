"""AI 分类器 - 使用 Claude API 自动分类和摘要"""

import json
from typing import Optional

from ..core.models import KnowledgeItem, CategoryConfig


CLASSIFY_PROMPT = """你是一个知识库分类助手。请分析以下内容，并返回 JSON 格式的分类结果。

可用分类类别：
{categories}

内容标题：{title}
内容正文（前2000字）：
{content}

请返回严格的 JSON 格式（不要有其他文字）：
{{
    "category": "最匹配的分类名称",
    "tags": ["标签1", "标签2", "标签3"],
    "summary": "50-100字的中文摘要",
    "title_suggestion": "如果原标题为空或不够好，给出建议标题"
}}"""


class AIClassifier:
    """使用 Claude API 进行内容分类和摘要"""

    def __init__(self, anthropic_client, categories: Optional[list[CategoryConfig]] = None):
        self.client = anthropic_client
        self.categories = categories or []

    async def classify(self, item: KnowledgeItem) -> KnowledgeItem:
        """对知识条目进行 AI 分类"""
        if not self.client:
            return item

        categories_text = "\n".join(
            f"- {c.name}: {c.description} (关键词: {', '.join(c.keywords)})"
            for c in self.categories
        )

        prompt = CLASSIFY_PROMPT.format(
            categories=categories_text,
            title=item.title or "无标题",
            content=item.content[:2000],
        )

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            response_text = message.content[0].text.strip()

            # 尝试提取 JSON
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0]
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0]

            result = json.loads(response_text)

            item.category = result.get("category", item.category)
            item.tags = result.get("tags", item.tags)
            item.summary = result.get("summary", item.summary)
            if not item.title and result.get("title_suggestion"):
                item.title = result["title_suggestion"]
            item.ai_classified = True

        except (json.JSONDecodeError, Exception) as e:
            # 分类失败时保持原样，不中断流程
            item.summary = f"[AI 分类失败: {e}]"

        return item

    def classify_by_keywords(self, item: KnowledgeItem) -> KnowledgeItem:
        """关键词匹配分类（离线备用方案）"""
        text = f"{item.title} {item.content}".lower()
        best_match = ""
        best_score = 0

        for cat in self.categories:
            score = sum(1 for kw in cat.keywords if kw.lower() in text)
            if score > best_score:
                best_score = score
                best_match = cat.name

        if best_match:
            item.category = best_match
        return item
