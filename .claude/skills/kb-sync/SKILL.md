# 知识库 - 同步到远端

当用户使用 `/kb-sync` 时，将知识库同步到 Google Drive 或 GitHub。

## 同步到 GitHub
```bash
cd /home/user/ideas && python3 -c "
import asyncio, sys; sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
urls = asyncio.get_event_loop().run_until_complete(engine.sync_to_github())
success = sum(1 for u in urls if u)
print(f'✅ 已同步 {success}/{len(urls)} 个文件到 GitHub')
for u in urls:
    if u: print(f'  {u}')
engine.close()
"
```

## 同步到 Google Drive
```bash
cd /home/user/ideas && python3 -c "
import asyncio, sys; sys.path.insert(0, '.')
from knowledge_base.core.engine import KnowledgeEngine
engine = KnowledgeEngine(config_path='kb_config.json')
url = asyncio.get_event_loop().run_until_complete(engine.sync_to_drive())
if url:
    print(f'✅ 已同步到 Google Drive: {url}')
else:
    print('❌ 同步失败，请检查 Google Drive 配置')
engine.close()
"
```

## 配置检查

同步前先检查配置是否存在：
```bash
cd /home/user/ideas && python3 -c "
import json, os
from pathlib import Path
p = Path('kb_config.json')
if p.exists():
    c = json.loads(p.read_text())
    print('📋 当前同步配置:')
    print(f'  GitHub: {c.get(\"github_repo\", \"未配置\")}')
    print(f'  Drive:  {\"已配置\" if c.get(\"google_drive_folder_id\") else \"未配置\"}')
else:
    print('⚠️ 尚未配置，请先运行:')
    print('  kb config --github-repo owner/repo --github-token ghp_xxx')
    print('  kb config --drive-credentials credentials.json --drive-folder FOLDER_ID')
"
```

如果未配置，引导用户完成配置。
