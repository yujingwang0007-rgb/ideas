"""GitHub 同步模块 - 将知识库数据同步到 GitHub 仓库"""

import base64
from pathlib import Path
from typing import Optional

import httpx


class GitHubSync:
    """将知识库文件同步到 GitHub 仓库"""

    API_BASE = "https://api.github.com"

    def __init__(self, repo: str = "", token: str = "", branch: str = "main", path: str = "knowledge_base_data"):
        self.repo = repo  # "owner/repo" 格式
        self.token = token
        self.branch = branch
        self.base_path = path
        self.headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
        }

    async def upload_file(self, content: str, filename: str, subfolder: str = "") -> Optional[str]:
        """上传文件到 GitHub 仓库"""
        if not self.repo or not self.token:
            return None

        file_path = f"{self.base_path}/{subfolder}/{filename}" if subfolder else f"{self.base_path}/{filename}"
        file_path = file_path.replace("//", "/")

        url = f"{self.API_BASE}/repos/{self.repo}/contents/{file_path}"

        # 检查文件是否已存在（获取 SHA）
        sha = await self._get_file_sha(url)

        data = {
            "message": f"kb: 更新 {filename}",
            "content": base64.b64encode(content.encode("utf-8")).decode("utf-8"),
            "branch": self.branch,
        }
        if sha:
            data["sha"] = sha

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.put(url, json=data, headers=self.headers)
            if response.status_code in (200, 201):
                result = response.json()
                return result.get("content", {}).get("html_url", "")
            else:
                print(f"[GitHub 上传失败] {response.status_code}: {response.text}")
                return None

    async def upload_batch(self, files: list[tuple[str, str, str]]) -> list[Optional[str]]:
        """批量上传文件。files: [(content, filename, subfolder), ...]"""
        results = []
        for content, filename, subfolder in files:
            url = await self.upload_file(content, filename, subfolder)
            results.append(url)
        return results

    async def _get_file_sha(self, url: str) -> Optional[str]:
        """获取已存在文件的 SHA（用于更新）"""
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(url, headers=self.headers, params={"ref": self.branch})
            if response.status_code == 200:
                return response.json().get("sha")
        return None

    async def list_files(self, subfolder: str = "") -> list[dict]:
        """列出仓库中的知识库文件"""
        path = f"{self.base_path}/{subfolder}" if subfolder else self.base_path
        url = f"{self.API_BASE}/repos/{self.repo}/contents/{path}"

        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                url, headers=self.headers, params={"ref": self.branch}
            )
            if response.status_code == 200:
                return [
                    {"name": f["name"], "path": f["path"], "url": f.get("html_url", "")}
                    for f in response.json()
                    if f["type"] == "file"
                ]
        return []
