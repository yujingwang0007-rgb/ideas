"""纯文本内容提取器"""

from ..core.models import KnowledgeItem, ContentType


class TextExtractor:
    """处理纯文本输入"""

    def extract(self, text: str, title: str = "") -> KnowledgeItem:
        if not title:
            # 取第一行或前50字作为标题
            first_line = text.strip().split("\n")[0]
            title = first_line[:50] + ("..." if len(first_line) > 50 else "")

        return KnowledgeItem(
            title=title,
            content=text.strip(),
            source_type=ContentType.TEXT,
        )
