# 知识库 - 配置

当用户使用 `/kb-config` 时，配置知识库归集器。

## 初始化配置

```bash
cd /home/user/ideas && python3 -c "
import json
from pathlib import Path

config_path = Path('kb_config.json')
if config_path.exists():
    c = json.loads(config_path.read_text())
    print('📋 当前配置:')
    ak = c.get('anthropic_api_key', '')
    print(f'  Anthropic Key: {\"****\" + ak[-4:] if ak else \"❌ 未配置\"}')
    print(f'  GitHub 仓库:   {c.get(\"github_repo\") or \"❌ 未配置\"}')
    gt = c.get('github_token', '')
    print(f'  GitHub Token:  {\"****\" + gt[-4:] if gt else \"❌ 未配置\"}')
    print(f'  Drive 凭据:    {c.get(\"google_credentials_path\") or \"❌ 未配置\"}')
    print(f'  Drive 文件夹:  {c.get(\"google_drive_folder_id\") or \"❌ 未配置\"}')
    print(f'  数据目录:      {c.get(\"data_dir\", \"./kb_data\")}')
    print(f'  导出目录:      {c.get(\"export_dir\", \"./kb_export\")}')
else:
    print('⚠️ 配置文件不存在，将创建默认配置')
"
```

## 更新配置

根据用户提供的信息，更新对应字段：

```bash
cd /home/user/ideas && python3 -c "
import json
from pathlib import Path

config_path = Path('kb_config.json')
if config_path.exists():
    c = json.loads(config_path.read_text())
else:
    c = {}

# 根据用户输入更新对应字段
# c['anthropic_api_key'] = 'xxx'
# c['github_repo'] = 'owner/repo'
# c['github_token'] = 'ghp_xxx'
# c['google_credentials_path'] = 'credentials.json'
# c['google_drive_folder_id'] = 'xxx'

config_path.write_text(json.dumps(c, indent=2, ensure_ascii=False))
print('✅ 配置已更新')
"
```

## 注意事项
- API Key 和 Token 等敏感信息不要显示完整值
- kb_config.json 已在 .gitignore 中，不会被提交
- 引导用户按需配置，不需要一次性全配好
- 最低配置：只需要 Anthropic API Key 就能使用 AI 分类
- 没有任何配置也能用，只是用关键词匹配代替 AI 分类
