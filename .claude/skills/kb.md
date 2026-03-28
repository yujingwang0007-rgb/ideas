# 知识库归集器 - 添加内容

当用户使用 `/kb` 时，帮助用户将任何信息归集到知识库中。

## 工作流程

1. **识别输入类型**: 分析用户提供的内容，判断类型：
   - 纯文本/笔记
   - 网页 URL（需要抓取内容）
   - 截图/图片（需要 OCR 提取文字）
   - 文件内容

2. **AI 智能分类**: 根据内容自动归类到以下类别之一：
   - `技术/编程`: 编程、AI、工具、技术文章、代码片段
   - `商业/投资`: 商业想法、投资、财经、市场分析
   - `生活/学习`: 个人笔记、学习资料、生活知识
   - 如果不属于以上类别，创建新的自定义分类

3. **提取关键信息**: 为内容生成：
   - 简洁标题
   - 3-5 个标签
   - 50-100 字摘要

4. **存储到知识库**: 调用 Python 引擎存储

## 执行步骤

收到用户内容后：

### 步骤 1：处理输入
- 如果用户给了 URL，用 `WebFetch` 工具抓取网页内容
- 如果用户给了截图/图片路径，用 `Read` 工具查看图片并提取信息
- 如果是纯文本，直接处理

### 步骤 2：分类并生成元数据
分析内容后，向用户确认：
```
📌 标题: xxx
📂 分类: xxx
🏷️ 标签: xxx, xxx, xxx
📝 摘要: xxx
```
询问用户是否需要调整分类或标签。

### 步骤 3：存储
运行以下 Python 代码将内容存入知识库：

```bash
cd /home/user/ideas && python3 -c "
import asyncio, sys
sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
item = asyncio.get_event_loop().run_until_complete(
    engine.add_text(
        '''<CONTENT>''',
        title='<TITLE>',
        category='<CATEGORY>',
        tags=<TAGS_LIST>
    )
)
print(f'✅ 已保存 | ID: {item.id} | 分类: {item.category}')
engine.close()
"
```

### 步骤 4：确认结果
告诉用户存储成功，显示 ID，并提醒可以用 `/kb-export` 导出或 `/kb-sync` 同步。

## 注意事项
- 如果用户没有指定分类，你来自动判断
- 如果用户给了截图，先描述截图内容再存储
- 内容较长时，自动生成摘要
- 每次存储后显示简洁的确认信息
