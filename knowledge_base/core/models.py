"""数据模型定义"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ContentType(str, Enum):
    TEXT = "text"
    URL = "url"
    FILE = "file"
    IMAGE = "image"
    PDF = "pdf"


class Category(str, Enum):
    TECH = "技术/编程"
    BUSINESS = "商业/投资"
    LIFE = "生活/学习"
    CUSTOM = "自定义"


class KnowledgeItem(BaseModel):
    """知识条目"""
    id: Optional[str] = None
    title: str = ""
    content: str = ""
    summary: str = ""
    source_type: ContentType = ContentType.TEXT
    source_url: Optional[str] = None
    source_file: Optional[str] = None
    category: str = Category.CUSTOM
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    ai_classified: bool = False
    manual_override: bool = False
    exported: bool = False
    export_path: Optional[str] = None

    def to_markdown(self) -> str:
        """导出为 Markdown 格式"""
        lines = [
            f"# {self.title}",
            "",
            f"**分类**: {self.category}",
            f"**标签**: {', '.join(self.tags) if self.tags else '无'}",
            f"**来源类型**: {self.source_type.value}",
        ]
        if self.source_url:
            lines.append(f"**来源链接**: {self.source_url}")
        lines.extend([
            f"**创建时间**: {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 摘要",
            self.summary if self.summary else "无摘要",
            "",
            "## 内容",
            self.content,
        ])
        return "\n".join(lines)


class CategoryConfig(BaseModel):
    """分类配置"""
    name: str
    description: str = ""
    keywords: list[str] = Field(default_factory=list)
    parent: Optional[str] = None


class AppConfig(BaseModel):
    """应用配置"""
    anthropic_api_key: str = ""
    google_credentials_path: str = ""
    google_drive_folder_id: str = ""
    github_repo: str = ""
    github_token: str = ""
    github_branch: str = "main"
    github_path: str = "knowledge_base_data"
    data_dir: str = "./kb_data"
    export_dir: str = "./kb_export"
    categories: list[CategoryConfig] = Field(default_factory=lambda: [
        CategoryConfig(
            name="技术/编程",
            description="编程、AI、工具、技术文章、代码片段",
            keywords=["python", "javascript", "api", "代码", "编程", "算法", "AI", "机器学习", "开发", "框架"],
        ),
        CategoryConfig(
            name="商业/投资",
            description="商业想法、投资、财经、市场分析",
            keywords=["投资", "股票", "创业", "商业模式", "融资", "市场", "收入", "利润", "经济"],
        ),
        CategoryConfig(
            name="生活/学习",
            description="个人笔记、学习资料、生活知识、健康、旅行",
            keywords=["学习", "笔记", "健康", "旅行", "读书", "生活", "技巧", "效率"],
        ),
    ])
    auto_classify: bool = True
    default_export_format: str = "markdown"
