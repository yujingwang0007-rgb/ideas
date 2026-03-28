# bb-browser - AI 浏览器自动化

当用户使用 `/bb` 时，通过 bb-browser 工具帮助用户获取网页信息或操控浏览器。

## 触发条件

用户想要：
- 搜索网页内容（Google、百度、Bing、DuckDuckGo）
- 获取社交媒体信息（Twitter、微博、小红书、知乎、Reddit）
- 查看视频平台内容（YouTube、Bilibili）
- 查询股票/财经信息（雪球、东方财富、Yahoo Finance）
- 翻译文本（有道）
- 获取新闻（36氪、头条、BBC、Reuters）
- 浏览/操控任意网页

## 使用方式

### 方式一：Site 命令（推荐，直接获取结构化数据）

```bash
bb-browser site <平台>/<命令> [参数] --json
```

常用命令速查：

| 场景 | 命令 |
|------|------|
| 搜索推文 | `bb-browser site twitter/search "关键词"` |
| 获取用户推文 | `bb-browser site twitter/tweets <用户名>` |
| 微博热搜 | `bb-browser site weibo/hot` |
| 小红书搜索 | `bb-browser site xiaohongshu/search "关键词"` |
| 知乎热榜 | `bb-browser site zhihu/hot` |
| B站搜索 | `bb-browser site bilibili/search "关键词"` |
| YouTube搜索 | `bb-browser site youtube/search "关键词"` |
| 雪球热门股 | `bb-browser site xueqiu/hot-stock 10` |
| 股票行情 | `bb-browser site xueqiu/stock "AAPL"` |
| 东方财富行情 | `bb-browser site eastmoney/stock "贵州茅台"` |
| 百度搜索 | `bb-browser site baidu/search "关键词"` |
| Google搜索 | `bb-browser site google/search "关键词"` |
| 豆瓣电影 | `bb-browser site douban/movie "电影名"` |
| 有道翻译 | `bb-browser site youdao/translate "文本"` |
| 36氪快讯 | `bb-browser site 36kr/newsflash` |
| 头条热榜 | `bb-browser site toutiao/hot` |
| GitHub搜索 | `bb-browser site github/search "关键词"` |
| Reddit帖子 | `bb-browser site reddit/thread <url>` |
| 维基百科 | `bb-browser site wikipedia/search "关键词"` |
| arXiv论文 | `bb-browser site arxiv/search "关键词"` |

查看某个命令的详细用法：
```bash
bb-browser site info <平台>/<命令>
```

### 方式二：浏览器直接操控（适合无 adapter 的网站）

```bash
# 打开网页
bb-browser open <url>

# 获取页面快照（查看页面结构）
bb-browser snapshot -i -c

# 点击/填充/操作
bb-browser click <ref>
bb-browser fill <ref> "文本"
bb-browser press Enter

# 截图
bb-browser screenshot

# 获取页面文本
bb-browser get text

# 执行 JS
bb-browser eval "document.title"

# 带登录态请求
bb-browser fetch <url> --json
```

### 方式三：JQ 过滤（精确提取数据）

```bash
bb-browser site twitter/search "AI" --json --jq '.tweets[:5] | .[] | {text, likes}'
```

## 执行步骤

1. **理解用户需求**：确定要获取什么信息、从哪个平台
2. **选择合适命令**：优先用 site 命令，没有 adapter 才用浏览器操控
3. **执行命令**：通过 Bash 工具运行 `bb-browser` 命令
4. **解析结果**：将返回的数据整理成用户易读的格式
5. **追问**：如果结果不够，问用户是否需要更多细节

## 注意事项

- 加 `--json` 可获取结构化 JSON 输出，便于后续处理
- 加 `--jq <expr>` 可直接过滤 JSON 数据
- 某些 adapter 需要浏览器已登录对应平台
- 如果命令失败，先用 `bb-browser status` 检查浏览器连接状态
- 用 `bb-browser site list` 查看所有可用 adapter
- 用 `bb-browser site info <name>` 查看具体参数说明
