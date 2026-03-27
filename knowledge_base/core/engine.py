"""核心引擎 - 串联所有模块的主入口"""

import asyncio
import json
from pathlib import Path
from typing import Optional

from .models import AppConfig, KnowledgeItem, ContentType, CategoryConfig
from .database import Database
from ..extractors.text_extractor import TextExtractor
from ..extractors.url_extractor import URLExtractor
from ..extractors.image_extractor import ImageExtractor
from ..extractors.pdf_extractor import PDFExtractor
from ..classifier.ai_classifier import AIClassifier
from ..export.exporter import Exporter
from ..sync.drive_sync import DriveSync
from ..sync.github_sync import GitHubSync


class KnowledgeEngine:
    """知识库归集器核心引擎"""

    def __init__(self, config: Optional[AppConfig] = None, config_path: str = ""):
        if config_path and Path(config_path).exists():
            raw = json.loads(Path(config_path).read_text(encoding="utf-8"))
            self.config = AppConfig(**raw)
        else:
            self.config = config or AppConfig()

        self.db = Database(db_path=str(Path(self.config.data_dir) / "knowledge.db"))
        self.text_extractor = TextExtractor()
        self.url_extractor = URLExtractor()
        self.pdf_extractor = PDFExtractor()
        self.exporter = Exporter(export_dir=self.config.export_dir)

        # 初始化 Anthropic client（如果有 API key）
        self.anthropic_client = None
        if self.config.anthropic_api_key:
            try:
                import anthropic
                self.anthropic_client = anthropic.Anthropic(api_key=self.config.anthropic_api_key)
            except ImportError:
                pass

        self.image_extractor = ImageExtractor(anthropic_client=self.anthropic_client)
        self.classifier = AIClassifier(
            anthropic_client=self.anthropic_client,
            categories=self.config.categories,
        )

        # 同步模块
        self.drive_sync = DriveSync(
            credentials_path=self.config.google_credentials_path,
            folder_id=self.config.google_drive_folder_id,
        )
        self.github_sync = GitHubSync(
            repo=self.config.github_repo,
            token=self.config.github_token,
            branch=self.config.github_branch,
            path=self.config.github_path,
        )

    async def add_text(self, text: str, title: str = "", category: str = "", tags: list[str] = None) -> KnowledgeItem:
        """添加纯文本"""
        item = self.text_extractor.extract(text, title)
        return await self._process_item(item, category, tags)

    async def add_url(self, url: str, category: str = "", tags: list[str] = None) -> KnowledgeItem:
        """添加网页链接"""
        item = await self.url_extractor.extract(url)
        return await self._process_item(item, category, tags)

    async def add_image(self, image_path: str, category: str = "", tags: list[str] = None) -> KnowledgeItem:
        """添加图片/截图"""
        item = await self.image_extractor.extract(image_path)
        return await self._process_item(item, category, tags)

    async def add_image_bytes(self, data: bytes, filename: str, category: str = "", tags: list[str] = None) -> KnowledgeItem:
        """从字节数据添加图片"""
        item = await self.image_extractor.extract_from_bytes(data, filename)
        return await self._process_item(item, category, tags)

    async def add_pdf(self, pdf_path: str, category: str = "", tags: list[str] = None) -> KnowledgeItem:
        """添加 PDF 文件"""
        item = self.pdf_extractor.extract(pdf_path)
        return await self._process_item(item, category, tags)

    async def add_file(self, file_path: str, category: str = "", tags: list[str] = None) -> KnowledgeItem:
        """自动检测文件类型并添加"""
        path = Path(file_path)
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            return await self.add_pdf(file_path, category, tags)
        elif suffix in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"):
            return await self.add_image(file_path, category, tags)
        else:
            # 当作文本文件
            content = path.read_text(encoding="utf-8", errors="ignore")
            return await self.add_text(content, title=path.name, category=category, tags=tags)

    async def _process_item(self, item: KnowledgeItem, category: str = "", tags: list[str] = None) -> KnowledgeItem:
        """处理流程：分类 -> 存储"""
        # 手动指定分类
        if category:
            item.category = category
            item.manual_override = True
        elif self.config.auto_classify:
            if self.anthropic_client:
                item = await self.classifier.classify(item)
            else:
                item = self.classifier.classify_by_keywords(item)

        if tags:
            item.tags.extend(tags)

        # 存储
        item = self.db.add_item(item)
        return item

    def get_item(self, item_id: str) -> Optional[KnowledgeItem]:
        return self.db.get_item(item_id)

    def list_items(self, **kwargs) -> list[KnowledgeItem]:
        return self.db.list_items(**kwargs)

    def update_item(self, item: KnowledgeItem) -> KnowledgeItem:
        return self.db.update_item(item)

    def delete_item(self, item_id: str) -> bool:
        return self.db.delete_item(item_id)

    def reclassify_item(self, item_id: str, category: str, tags: list[str] = None) -> Optional[KnowledgeItem]:
        """手动重新分类"""
        item = self.db.get_item(item_id)
        if not item:
            return None
        item.category = category
        item.manual_override = True
        if tags is not None:
            item.tags = tags
        return self.db.update_item(item)

    def get_stats(self) -> dict:
        return self.db.get_stats()

    def export_all(self) -> dict:
        return self.exporter.export_all(self.db)

    def export_category(self, category: str) -> list[str]:
        return self.exporter.export_category(self.db, category)

    def export_single_file(self, category: Optional[str] = None) -> str:
        return self.exporter.export_as_single_file(self.db, category)

    async def sync_to_drive(self, category: Optional[str] = None) -> Optional[str]:
        """同步到 Google Drive"""
        file_path = self.export_single_file(category)
        return self.drive_sync.upload_file(file_path)

    async def sync_to_github(self, category: Optional[str] = None) -> list[Optional[str]]:
        """同步到 GitHub"""
        if category:
            items = self.db.list_items(category=category, limit=10000)
        else:
            items = self.db.list_items(limit=10000)

        files = []
        for item in items:
            content = item.to_markdown()
            safe_cat = "".join(c if c.isalnum() or c in "._- " else "_" for c in item.category).strip()
            filename = f"{item.id}_{item.title[:30]}.md"
            safe_filename = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
            files.append((content, safe_filename, safe_cat))

        return await self.github_sync.upload_batch(files)

    def save_config(self, config_path: str = "kb_config.json"):
        """保存配置"""
        Path(config_path).write_text(
            self.config.model_dump_json(indent=2),
            encoding="utf-8",
        )

    def close(self):
        self.db.close()
