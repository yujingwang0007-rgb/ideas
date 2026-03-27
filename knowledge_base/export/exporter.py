"""知识库导出模块 - 导出为 Markdown 文件，按分类组织"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..core.models import KnowledgeItem
from ..core.database import Database


class Exporter:
    """将知识库内容导出为结构化的 Markdown 文件"""

    def __init__(self, export_dir: str = "./kb_export"):
        self.export_dir = Path(export_dir)
        self.export_dir.mkdir(parents=True, exist_ok=True)

    def export_item(self, item: KnowledgeItem) -> str:
        """导出单个条目为 Markdown 文件"""
        category_dir = self.export_dir / self._safe_dirname(item.category)
        category_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{item.id}_{self._safe_filename(item.title)}.md"
        file_path = category_dir / filename

        file_path.write_text(item.to_markdown(), encoding="utf-8")
        return str(file_path)

    def export_all(self, db: Database) -> dict:
        """导出所有条目，按分类组织到文件夹"""
        items = db.list_items(limit=10000)
        results = {"exported": 0, "files": [], "by_category": {}}

        for item in items:
            path = self.export_item(item)
            item.exported = True
            item.export_path = path
            db.update_item(item)
            results["exported"] += 1
            results["files"].append(path)
            results["by_category"].setdefault(item.category, 0)
            results["by_category"][item.category] += 1

        # 生成索引文件
        self._generate_index(items)

        return results

    def export_category(self, db: Database, category: str) -> list[str]:
        """导出指定分类的所有条目"""
        items = db.list_items(category=category, limit=10000)
        paths = []
        for item in items:
            path = self.export_item(item)
            item.exported = True
            item.export_path = path
            db.update_item(item)
            paths.append(path)
        return paths

    def export_as_single_file(self, db: Database, category: Optional[str] = None) -> str:
        """将所有内容合并导出为单个 Markdown 文件（适合上传 NotebookLM）"""
        if category:
            items = db.list_items(category=category, limit=10000)
            filename = f"知识库_{self._safe_filename(category)}_{datetime.now().strftime('%Y%m%d')}.md"
        else:
            items = db.list_items(limit=10000)
            filename = f"知识库_全部_{datetime.now().strftime('%Y%m%d')}.md"

        lines = [
            f"# 知识库归集 - {category or '全部'}",
            f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"条目总数: {len(items)}",
            "",
            "---",
            "",
        ]

        # 按分类分组
        by_category: dict[str, list[KnowledgeItem]] = {}
        for item in items:
            by_category.setdefault(item.category, []).append(item)

        for cat, cat_items in sorted(by_category.items()):
            lines.append(f"## {cat} ({len(cat_items)} 条)")
            lines.append("")
            for item in cat_items:
                lines.extend([
                    f"### {item.title}",
                    f"*标签: {', '.join(item.tags) if item.tags else '无'} | "
                    f"来源: {item.source_type.value} | "
                    f"时间: {item.created_at.strftime('%Y-%m-%d')}*",
                    "",
                    item.summary if item.summary else "",
                    "",
                    item.content[:500] + ("..." if len(item.content) > 500 else ""),
                    "",
                    "---",
                    "",
                ])

        file_path = self.export_dir / filename
        file_path.write_text("\n".join(lines), encoding="utf-8")
        return str(file_path)

    def _generate_index(self, items: list[KnowledgeItem]):
        """生成索引文件"""
        lines = [
            "# 知识库索引",
            f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"总条目数: {len(items)}",
            "",
        ]

        by_category: dict[str, list[KnowledgeItem]] = {}
        for item in items:
            by_category.setdefault(item.category, []).append(item)

        for cat, cat_items in sorted(by_category.items()):
            lines.append(f"## {cat} ({len(cat_items)} 条)")
            for item in cat_items:
                lines.append(f"- [{item.title}](./{self._safe_dirname(cat)}/{item.id}_{self._safe_filename(item.title)}.md)")
            lines.append("")

        index_path = self.export_dir / "INDEX.md"
        index_path.write_text("\n".join(lines), encoding="utf-8")

    def _safe_filename(self, name: str) -> str:
        safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
        return safe[:60] or "untitled"

    def _safe_dirname(self, name: str) -> str:
        safe = "".join(c if c.isalnum() or c in "._- " else "_" for c in name)
        return safe.strip() or "其他"
