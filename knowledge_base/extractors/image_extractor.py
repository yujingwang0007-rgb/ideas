"""图片/截图内容提取器 - 使用 OCR 或 Claude Vision"""

import base64
from pathlib import Path
from typing import Optional

from ..core.models import KnowledgeItem, ContentType


class ImageExtractor:
    """从图片中提取文字内容，支持 Tesseract OCR 和 Claude Vision"""

    def __init__(self, anthropic_client=None):
        self.anthropic_client = anthropic_client

    async def extract(self, image_path: str, use_vision: bool = True) -> KnowledgeItem:
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        if use_vision and self.anthropic_client:
            content = await self._extract_with_vision(path)
        else:
            content = self._extract_with_ocr(path)

        title = f"图片内容 - {path.name}"

        return KnowledgeItem(
            title=title,
            content=content,
            source_type=ContentType.IMAGE,
            source_file=str(path.absolute()),
        )

    async def _extract_with_vision(self, path: Path) -> str:
        """使用 Claude Vision API 提取图片内容"""
        image_data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")
        media_type = self._get_media_type(path.suffix)

        message = self.anthropic_client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": image_data,
                        },
                    },
                    {
                        "type": "text",
                        "text": "请详细描述并提取这张图片中的所有文字内容和关键信息。如果是截图，请提取其中的文字；如果是图表，请描述图表内容和数据。用中文回答。",
                    },
                ],
            }],
        )
        return message.content[0].text

    def _extract_with_ocr(self, path: Path) -> str:
        """使用 Tesseract OCR 提取文字"""
        try:
            from PIL import Image
            import pytesseract
            image = Image.open(path)
            text = pytesseract.image_to_string(image, lang="chi_sim+eng")
            return text.strip()
        except ImportError:
            return f"[OCR 不可用] 请安装 Pillow 和 pytesseract: pip install Pillow pytesseract"
        except Exception as e:
            return f"[OCR 失败] {e}"

    def _get_media_type(self, suffix: str) -> str:
        mapping = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp",
        }
        return mapping.get(suffix.lower(), "image/png")

    async def extract_from_bytes(self, data: bytes, filename: str = "image.png") -> KnowledgeItem:
        """从字节数据直接提取（用于 API 上传）"""
        if self.anthropic_client:
            image_data = base64.standard_b64encode(data).decode("utf-8")
            suffix = Path(filename).suffix or ".png"
            media_type = self._get_media_type(suffix)

            message = self.anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": image_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": "请详细描述并提取这张图片中的所有文字内容和关键信息。用中文回答。",
                        },
                    ],
                }],
            )
            content = message.content[0].text
        else:
            content = "[需要配置 Anthropic API Key 才能使用图片识别功能]"

        return KnowledgeItem(
            title=f"图片内容 - {filename}",
            content=content,
            source_type=ContentType.IMAGE,
            source_file=filename,
        )
