# 知识库归集器 (Knowledge Base Aggregator)

收集、分类、归集任何信息，并同步到 NotebookLM。

## 功能特性

- **多种输入方式**: CLI 命令行 / Web API / 文件上传
- **全类型支持**: 纯文本、网页链接（自动抓取）、图片截图（OCR/Vision）、PDF
- **AI 智能分类**: 使用 Claude API 自动分析内容并归类，支持手动调整
- **预设分类**: 技术/编程、商业/投资、生活/学习，可自定义扩展
- **多端同步**: 本地存储 + Google Drive（对接 NotebookLM）+ GitHub
- **Markdown 导出**: 结构化导出，直接上传 NotebookLM

## 快速开始

### 安装

```bash
pip install -e .
```

### 配置

```bash
# 配置 Anthropic API Key（用于 AI 分类和图片识别）
kb config --anthropic-key sk-ant-xxx

# 配置 Google Drive（用于同步到 NotebookLM）
kb config --drive-credentials credentials.json --drive-folder FOLDER_ID

# 配置 GitHub（用于同步到 GitHub 仓库）
kb config --github-repo owner/repo --github-token ghp_xxx
```

或设置环境变量：
```bash
export ANTHROPIC_API_KEY=sk-ant-xxx
export GOOGLE_CREDENTIALS_PATH=credentials.json
export GOOGLE_DRIVE_FOLDER_ID=xxx
export KB_GITHUB_REPO=owner/repo
export KB_GITHUB_TOKEN=ghp_xxx
```

## CLI 使用

```bash
# 添加文本
kb add "这是一条关于 Python 异步编程的笔记"

# 添加网页（自动抓取内容）
kb url "https://example.com/article"

# 添加文件（自动识别类型）
kb file screenshot.png
kb file document.pdf
kb file notes.txt

# 手动指定分类和标签
kb add "投资笔记" -c "商业/投资" --tags "投资,笔记"

# 查看列表
kb list
kb list -c "技术/编程"
kb list -s "Python"

# 查看详情
kb show <item_id>

# 重新分类
kb reclassify <item_id> "技术/编程"

# 统计
kb stats

# 导出（生成单文件，适合上传 NotebookLM）
kb export --single
kb export --single -c "技术/编程"

# 同步到 Google Drive
kb sync-drive

# 同步到 GitHub
kb sync-github
```

## Web API

```bash
# 启动服务器
python -m uvicorn knowledge_base.api.server:app --reload --port 8000
```

### API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/add/text` | 添加文本 |
| POST | `/api/add/url` | 添加网页链接 |
| POST | `/api/add/file` | 上传文件 |
| GET | `/api/items` | 列出条目 |
| GET | `/api/items/{id}` | 查看详情 |
| PUT | `/api/items/{id}/reclassify` | 重新分类 |
| DELETE | `/api/items/{id}` | 删除条目 |
| GET | `/api/stats` | 统计信息 |
| POST | `/api/export` | 导出 |
| POST | `/api/sync/drive` | 同步到 Drive |
| POST | `/api/sync/github` | 同步到 GitHub |
| GET | `/api/categories` | 获取分类列表 |

### API 示例

```bash
# 添加文本
curl -X POST http://localhost:8000/api/add/text \
  -H "Content-Type: application/json" \
  -d '{"text": "Python 异步编程笔记", "title": "异步编程"}'

# 上传截图
curl -X POST http://localhost:8000/api/add/file \
  -F "file=@screenshot.png" \
  -F "category=技术/编程"

# 查看列表
curl http://localhost:8000/api/items?category=技术/编程

# 导出
curl -X POST http://localhost:8000/api/export?single=true
```

## NotebookLM 集成流程

1. **自动方式**: 配置 Google Drive -> `kb sync-drive` -> NotebookLM 添加 Drive 来源
2. **GitHub 方式**: 配置 GitHub -> `kb sync-github` -> 从 GitHub 获取文件上传到 NotebookLM
3. **手动方式**: `kb export --single` -> 将导出的 Markdown 文件上传到 NotebookLM

## 项目结构

```
knowledge_base/
├── core/
│   ├── models.py        # 数据模型
│   ├── database.py      # SQLite 数据库
│   └── engine.py        # 核心引擎
├── extractors/
│   ├── text_extractor.py    # 文本提取
│   ├── url_extractor.py     # 网页抓取
│   ├── image_extractor.py   # 图片 OCR/Vision
│   └── pdf_extractor.py     # PDF 解析
├── classifier/
│   └── ai_classifier.py    # AI 分类器
├── api/
│   └── server.py        # FastAPI 服务
├── cli/
│   └── main.py          # CLI 命令行
├── sync/
│   ├── drive_sync.py    # Google Drive 同步
│   └── github_sync.py   # GitHub 同步
├── export/
│   └── exporter.py      # Markdown 导出
└── config.py            # 配置管理
```
