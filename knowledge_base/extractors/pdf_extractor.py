"""PDF 内容提取器"""

from pathlib import Path

from ..core.models import KnowledgeItem, ContentType


class PDFExtractor:
    """从 PDF 文件中提取文字内容"""

    def extract(self, pdf_path: str) -> KnowledgeItem:
        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF 文件不存在: {pdf_path}")

        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(str(path))
            pages = []
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                if text and text.strip():
                    pages.append(f"--- 第 {i + 1} 页 ---\n{text.strip()}")

            content = "\n\n".join(pages)
            title = f"PDF - {path.stem}"

            # 尝试从 metadata 获取标题
            if reader.metadata and reader.metadata.title:
                title = reader.metadata.title

        except ImportError:
            content = "[PDF 解析不可用] 请安装 PyPDF2: pip install PyPDF2"
            title = path.name
        except Exception as e:
            content = f"[PDF 解析失败] {e}"
            title = path.name

        return KnowledgeItem(
            title=title,
            content=content,
            source_type=ContentType.PDF,
            source_file=str(path.absolute()),
        )
