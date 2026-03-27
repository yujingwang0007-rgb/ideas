"""Web API 服务器 - FastAPI"""

import asyncio
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, UploadFile, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ..core.engine import KnowledgeEngine
from ..core.models import KnowledgeItem

app = FastAPI(
    title="知识库归集器 API",
    description="收集、分类、归集信息并同步到 NotebookLM",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine: Optional[KnowledgeEngine] = None


def get_engine() -> KnowledgeEngine:
    global engine
    if engine is None:
        engine = KnowledgeEngine(config_path="kb_config.json")
    return engine


# ========== 请求模型 ==========

class TextInput(BaseModel):
    text: str
    title: str = ""
    category: str = ""
    tags: list[str] = []


class URLInput(BaseModel):
    url: str
    category: str = ""
    tags: list[str] = []


class ReclassifyInput(BaseModel):
    category: str
    tags: list[str] = []


class ItemResponse(BaseModel):
    id: str
    title: str
    content: str
    summary: str
    source_type: str
    category: str
    tags: list[str]
    created_at: str
    ai_classified: bool

    @classmethod
    def from_item(cls, item: KnowledgeItem) -> "ItemResponse":
        return cls(
            id=item.id,
            title=item.title,
            content=item.content[:500],
            summary=item.summary,
            source_type=item.source_type.value,
            category=item.category,
            tags=item.tags,
            created_at=item.created_at.isoformat(),
            ai_classified=item.ai_classified,
        )


# ========== API 端点 ==========

@app.post("/api/add/text", response_model=ItemResponse)
async def add_text(input: TextInput):
    """添加纯文本内容"""
    eng = get_engine()
    item = await eng.add_text(input.text, title=input.title, category=input.category, tags=input.tags)
    return ItemResponse.from_item(item)


@app.post("/api/add/url", response_model=ItemResponse)
async def add_url(input: URLInput):
    """添加网页链接（自动抓取）"""
    eng = get_engine()
    try:
        item = await eng.add_url(input.url, category=input.category, tags=input.tags)
        return ItemResponse.from_item(item)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"抓取失败: {e}")


@app.post("/api/add/file", response_model=ItemResponse)
async def add_file(
    file: UploadFile = File(...),
    category: str = Form(""),
    tags: str = Form(""),
):
    """上传文件（图片/PDF/文本）"""
    eng = get_engine()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []

    data = await file.read()
    filename = file.filename or "upload"
    suffix = Path(filename).suffix.lower()

    if suffix in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"):
        item = await eng.add_image_bytes(data, filename, category=category, tags=tag_list)
    elif suffix == ".pdf":
        # 保存临时文件
        tmp_path = Path(eng.config.data_dir) / "tmp" / filename
        tmp_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_bytes(data)
        item = await eng.add_pdf(str(tmp_path), category=category, tags=tag_list)
        tmp_path.unlink(missing_ok=True)
    else:
        text = data.decode("utf-8", errors="ignore")
        item = await eng.add_text(text, title=filename, category=category, tags=tag_list)

    return ItemResponse.from_item(item)


@app.get("/api/items", response_model=list[ItemResponse])
async def list_items(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """列出知识库条目"""
    eng = get_engine()
    items = eng.list_items(category=category, search=search, tag=tag, limit=limit, offset=offset)
    return [ItemResponse.from_item(item) for item in items]


@app.get("/api/items/{item_id}")
async def get_item(item_id: str):
    """获取条目详情"""
    eng = get_engine()
    item = eng.get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="条目不存在")
    return {
        "id": item.id,
        "title": item.title,
        "content": item.content,
        "summary": item.summary,
        "source_type": item.source_type.value,
        "source_url": item.source_url,
        "source_file": item.source_file,
        "category": item.category,
        "tags": item.tags,
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat(),
        "ai_classified": item.ai_classified,
        "markdown": item.to_markdown(),
    }


@app.put("/api/items/{item_id}/reclassify", response_model=ItemResponse)
async def reclassify_item(item_id: str, input: ReclassifyInput):
    """重新分类条目"""
    eng = get_engine()
    item = eng.reclassify_item(item_id, input.category, input.tags if input.tags else None)
    if not item:
        raise HTTPException(status_code=404, detail="条目不存在")
    return ItemResponse.from_item(item)


@app.delete("/api/items/{item_id}")
async def delete_item(item_id: str):
    """删除条目"""
    eng = get_engine()
    if not eng.delete_item(item_id):
        raise HTTPException(status_code=404, detail="条目不存在")
    return {"message": "已删除"}


@app.get("/api/stats")
async def get_stats():
    """获取统计信息"""
    eng = get_engine()
    return eng.get_stats()


@app.post("/api/export")
async def export_items(
    category: Optional[str] = Query(None),
    single: bool = Query(True),
):
    """导出知识库"""
    eng = get_engine()
    if single:
        path = eng.export_single_file(category)
        return {"path": path, "format": "single_markdown"}
    elif category:
        paths = eng.export_category(category)
        return {"paths": paths, "count": len(paths)}
    else:
        result = eng.export_all()
        return result


@app.post("/api/sync/drive")
async def sync_to_drive(category: Optional[str] = Query(None)):
    """同步到 Google Drive"""
    eng = get_engine()
    url = await eng.sync_to_drive(category)
    if url:
        return {"url": url, "status": "success"}
    raise HTTPException(status_code=500, detail="Google Drive 同步失败，请检查配置")


@app.post("/api/sync/github")
async def sync_to_github(category: Optional[str] = Query(None)):
    """同步到 GitHub"""
    eng = get_engine()
    urls = await eng.sync_to_github(category)
    success = sum(1 for u in urls if u)
    return {"synced": success, "total": len(urls), "urls": [u for u in urls if u]}


@app.get("/api/categories")
async def get_categories():
    """获取所有分类"""
    eng = get_engine()
    return [{"name": c.name, "description": c.description, "keywords": c.keywords} for c in eng.config.categories]


def start_server(host: str = "0.0.0.0", port: int = 8000):
    """启动服务器"""
    import uvicorn
    uvicorn.run(app, host=host, port=port)
