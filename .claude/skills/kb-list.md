# 知识库 - 查看与管理

当用户使用 `/kb-list` 时，展示知识库中的内容。

## 功能

支持以下操作（根据用户的自然语言意图判断）：

### 列出条目
```bash
cd /home/user/ideas && python3 -c "
import sys; sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
items = engine.list_items(category=None, search=None, limit=20)
if not items:
    print('📭 知识库为空')
else:
    print(f'📚 共 {len(items)} 条记录\n')
    for item in items:
        tags = ', '.join(item.tags[:3]) if item.tags else ''
        print(f'  [{item.id}] {item.category} | {item.title[:40]}')
        if tags: print(f'         🏷️ {tags}')
engine.close()
"
```

### 按分类筛选
将 `category` 参数改为用户指定的分类名。

### 搜索
将 `search` 参数改为用户的搜索关键词。

### 查看详情
```bash
cd /home/user/ideas && python3 -c "
import sys; sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
item = engine.get_item('<ITEM_ID>')
if item:
    print(item.to_markdown())
else:
    print('❌ 未找到该条目')
engine.close()
"
```

### 统计
```bash
cd /home/user/ideas && python3 -c "
import sys; sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
s = engine.get_stats()
print(f'📊 知识库统计')
print(f'  总条目: {s[\"total\"]}  已导出: {s[\"exported\"]}')
print(f'\n按分类:')
for cat, cnt in s.get('by_category', {}).items():
    print(f'  {cat}: {cnt} 条')
engine.close()
"
```

### 删除条目
```bash
cd /home/user/ideas && python3 -c "
import sys; sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
if engine.delete_item('<ITEM_ID>'):
    print('✅ 已删除')
else:
    print('❌ 未找到该条目')
engine.close()
"
```

### 重新分类
```bash
cd /home/user/ideas && python3 -c "
import sys; sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
item = engine.reclassify_item('<ITEM_ID>', '<NEW_CATEGORY>', <TAGS_OR_NONE>)
if item:
    print(f'✅ 已重新分类: {item.title} → {item.category}')
else:
    print('❌ 未找到该条目')
engine.close()
"
```

## 展示格式
- 用表格或列表清晰展示
- 显示 ID、标题、分类、标签、时间
- 如果用户问"有什么"或"看看"，默认列出最近20条
