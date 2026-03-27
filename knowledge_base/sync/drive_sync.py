"""Google Drive 同步模块 - 用于同步到 NotebookLM"""

import io
from pathlib import Path
from typing import Optional


class DriveSync:
    """将知识库文件同步到 Google Drive，供 NotebookLM 读取"""

    def __init__(self, credentials_path: str = "", folder_id: str = ""):
        self.credentials_path = credentials_path
        self.folder_id = folder_id
        self.service = None

    def authenticate(self):
        """通过 OAuth2 认证 Google Drive API"""
        try:
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build

            SCOPES = ["https://www.googleapis.com/auth/drive.file"]
            creds = None
            token_path = Path(self.credentials_path).parent / "token.json"

            if token_path.exists():
                creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_path, SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                token_path.write_text(creds.to_json())

            self.service = build("drive", "v3", credentials=creds)
            return True
        except Exception as e:
            print(f"[Google Drive 认证失败] {e}")
            return False

    def upload_file(self, file_path: str, folder_id: Optional[str] = None) -> Optional[str]:
        """上传文件到 Google Drive"""
        if not self.service:
            if not self.authenticate():
                return None

        from googleapiclient.http import MediaFileUpload

        target_folder = folder_id or self.folder_id
        path = Path(file_path)

        file_metadata = {"name": path.name}
        if target_folder:
            file_metadata["parents"] = [target_folder]

        media = MediaFileUpload(str(path), resumable=True)
        file = self.service.files().create(
            body=file_metadata, media_body=media, fields="id,webViewLink"
        ).execute()

        return file.get("webViewLink", file.get("id"))

    def upload_content(self, content: str, filename: str, folder_id: Optional[str] = None) -> Optional[str]:
        """直接上传文本内容到 Google Drive"""
        if not self.service:
            if not self.authenticate():
                return None

        from googleapiclient.http import MediaIoBaseUpload

        target_folder = folder_id or self.folder_id

        file_metadata = {"name": filename}
        if target_folder:
            file_metadata["parents"] = [target_folder]

        media = MediaIoBaseUpload(
            io.BytesIO(content.encode("utf-8")),
            mimetype="text/markdown",
            resumable=True,
        )
        file = self.service.files().create(
            body=file_metadata, media_body=media, fields="id,webViewLink"
        ).execute()

        return file.get("webViewLink", file.get("id"))

    def create_folder(self, folder_name: str, parent_id: Optional[str] = None) -> Optional[str]:
        """在 Drive 中创建文件夹"""
        if not self.service:
            if not self.authenticate():
                return None

        file_metadata = {
            "name": folder_name,
            "mimeType": "application/vnd.google-apps.folder",
        }
        if parent_id:
            file_metadata["parents"] = [parent_id]

        folder = self.service.files().create(
            body=file_metadata, fields="id"
        ).execute()

        return folder.get("id")

    def list_files(self, folder_id: Optional[str] = None) -> list[dict]:
        """列出文件夹中的文件"""
        if not self.service:
            if not self.authenticate():
                return []

        target_folder = folder_id or self.folder_id
        query = f"'{target_folder}' in parents" if target_folder else ""

        results = self.service.files().list(
            q=query, fields="files(id, name, modifiedTime, webViewLink)"
        ).execute()

        return results.get("files", [])
