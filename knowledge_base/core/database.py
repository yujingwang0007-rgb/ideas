"""SQLite 数据库管理"""

import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from .models import KnowledgeItem, ContentType


class Database:
    def __init__(self, db_path: str = "./kb_data/knowledge.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS items (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL DEFAULT '',
                summary TEXT DEFAULT '',
                source_type TEXT DEFAULT 'text',
                source_url TEXT,
                source_file TEXT,
                category TEXT DEFAULT '自定义',
                tags TEXT DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                ai_classified INTEGER DEFAULT 0,
                manual_override INTEGER DEFAULT 0,
                exported INTEGER DEFAULT 0,
                export_path TEXT
            );

            CREATE TABLE IF NOT EXISTS categories (
                name TEXT PRIMARY KEY,
                description TEXT DEFAULT '',
                keywords TEXT DEFAULT '[]',
                parent TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_items_category ON items(category);
            CREATE INDEX IF NOT EXISTS idx_items_created ON items(created_at);
            CREATE INDEX IF NOT EXISTS idx_items_source_type ON items(source_type);
        """)
        self.conn.commit()

    def add_item(self, item: KnowledgeItem) -> KnowledgeItem:
        if not item.id:
            item.id = str(uuid.uuid4())[:8]
        item.updated_at = datetime.now()
        self.conn.execute(
            """INSERT INTO items (id, title, content, summary, source_type, source_url,
               source_file, category, tags, created_at, updated_at, ai_classified,
               manual_override, exported, export_path)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                item.id, item.title, item.content, item.summary,
                item.source_type.value, item.source_url, item.source_file,
                item.category, json.dumps(item.tags, ensure_ascii=False),
                item.created_at.isoformat(), item.updated_at.isoformat(),
                int(item.ai_classified), int(item.manual_override),
                int(item.exported), item.export_path,
            ),
        )
        self.conn.commit()
        return item

    def get_item(self, item_id: str) -> Optional[KnowledgeItem]:
        row = self.conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return None
        return self._row_to_item(row)

    def list_items(
        self,
        category: Optional[str] = None,
        source_type: Optional[str] = None,
        tag: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeItem]:
        query = "SELECT * FROM items WHERE 1=1"
        params: list = []
        if category:
            query += " AND category = ?"
            params.append(category)
        if source_type:
            query += " AND source_type = ?"
            params.append(source_type)
        if tag:
            query += " AND tags LIKE ?"
            params.append(f"%{tag}%")
        if search:
            query += " AND (title LIKE ? OR content LIKE ? OR summary LIKE ?)"
            params.extend([f"%{search}%"] * 3)
        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        rows = self.conn.execute(query, params).fetchall()
        return [self._row_to_item(row) for row in rows]

    def update_item(self, item: KnowledgeItem) -> KnowledgeItem:
        item.updated_at = datetime.now()
        self.conn.execute(
            """UPDATE items SET title=?, content=?, summary=?, source_type=?,
               source_url=?, source_file=?, category=?, tags=?, updated_at=?,
               ai_classified=?, manual_override=?, exported=?, export_path=?
               WHERE id=?""",
            (
                item.title, item.content, item.summary, item.source_type.value,
                item.source_url, item.source_file, item.category,
                json.dumps(item.tags, ensure_ascii=False), item.updated_at.isoformat(),
                int(item.ai_classified), int(item.manual_override),
                int(item.exported), item.export_path, item.id,
            ),
        )
        self.conn.commit()
        return item

    def delete_item(self, item_id: str) -> bool:
        cursor = self.conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def get_stats(self) -> dict:
        stats = {}
        stats["total"] = self.conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        rows = self.conn.execute(
            "SELECT category, COUNT(*) as cnt FROM items GROUP BY category ORDER BY cnt DESC"
        ).fetchall()
        stats["by_category"] = {row["category"]: row["cnt"] for row in rows}
        rows = self.conn.execute(
            "SELECT source_type, COUNT(*) as cnt FROM items GROUP BY source_type ORDER BY cnt DESC"
        ).fetchall()
        stats["by_type"] = {row["source_type"]: row["cnt"] for row in rows}
        stats["exported"] = self.conn.execute(
            "SELECT COUNT(*) FROM items WHERE exported = 1"
        ).fetchone()[0]
        return stats

    def _row_to_item(self, row) -> KnowledgeItem:
        return KnowledgeItem(
            id=row["id"],
            title=row["title"],
            content=row["content"],
            summary=row["summary"],
            source_type=ContentType(row["source_type"]),
            source_url=row["source_url"],
            source_file=row["source_file"],
            category=row["category"],
            tags=json.loads(row["tags"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            ai_classified=bool(row["ai_classified"]),
            manual_override=bool(row["manual_override"]),
            exported=bool(row["exported"]),
            export_path=row["export_path"],
        )

    def close(self):
        self.conn.close()
