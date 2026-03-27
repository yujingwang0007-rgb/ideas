"""网页内容提取器 - 自动抓取网页并提取正文"""

import re

import httpx
from bs4 import BeautifulSoup

from ..core.models import KnowledgeItem, ContentType


class URLExtractor:
    """抓取网页内容并提取正文"""

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    async def extract(self, url: str) -> KnowledgeItem:
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            response = await client.get(url, headers=self.HEADERS)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # 提取标题
        title = ""
        if soup.title:
            title = soup.title.string or ""
        if not title:
            h1 = soup.find("h1")
            if h1:
                title = h1.get_text(strip=True)

        # 移除无关元素
        for tag in soup.find_all(["script", "style", "nav", "footer", "header", "aside", "iframe"]):
            tag.decompose()

        # 尝试提取文章正文
        content = self._extract_article(soup)
        if not content:
            content = self._extract_body(soup)

        # 清理多余空行
        content = re.sub(r"\n{3,}", "\n\n", content).strip()

        return KnowledgeItem(
            title=title.strip(),
            content=content,
            source_type=ContentType.URL,
            source_url=url,
        )

    def _extract_article(self, soup: BeautifulSoup) -> str:
        """尝试提取 <article> 或常见正文容器"""
        selectors = [
            "article",
            '[role="main"]',
            ".post-content",
            ".article-content",
            ".entry-content",
            "#content",
            ".content",
            "main",
        ]
        for selector in selectors:
            element = soup.select_one(selector)
            if element and len(element.get_text(strip=True)) > 200:
                return element.get_text(separator="\n", strip=True)
        return ""

    def _extract_body(self, soup: BeautifulSoup) -> str:
        """回退到 body 全文提取"""
        body = soup.find("body")
        if body:
            return body.get_text(separator="\n", strip=True)
        return soup.get_text(separator="\n", strip=True)
