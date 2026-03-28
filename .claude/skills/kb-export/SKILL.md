# 知识库 - 导出与同步

当用户使用 `/kb-export` 时，导出知识库内容。

## 导出为 Markdown（上传 NotebookLM）

### 导出单文件（推荐，最适合 NotebookLM）
```bash
cd /home/user/ideas && python3 -c "
import sys; sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
path = engine.export_single_file(category=None)
print(f'✅ 已导出: {path}')
engine.close()
"
```

### 按分类导出
将 `category` 改为指定分类名，如 `'技术/编程'`。

### 导出所有（按分类分文件夹）
```bash
cd /home/user/ideas && python3 -c "
import sys; sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
result = engine.export_all()
print(f'✅ 已导出 {result[\"exported\"]} 个文件')
for cat, cnt in result['by_category'].items():
    print(f'  {cat}: {cnt} 条')
engine.close()
"
```

## 导出后提醒用户

导出完成后告诉用户：
1. 文件保存在 `kb_export/` 目录下
2. 可以直接将 `.md` 文件上传到 NotebookLM
3. 如果需要同步到 Google Drive 或 GitHub，使用 `/kb-sync`
