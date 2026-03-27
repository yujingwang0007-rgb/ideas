"""配置管理 - 环境变量和配置文件加载"""

import json
import os
from pathlib import Path

from .core.models import AppConfig


def load_config(config_path: str = "kb_config.json") -> AppConfig:
    """加载配置，优先级：环境变量 > 配置文件 > 默认值"""
    config = AppConfig()

    # 从配置文件加载
    if Path(config_path).exists():
        raw = json.loads(Path(config_path).read_text(encoding="utf-8"))
        config = AppConfig(**raw)

    # 环境变量覆盖
    if os.environ.get("ANTHROPIC_API_KEY"):
        config.anthropic_api_key = os.environ["ANTHROPIC_API_KEY"]
    if os.environ.get("GOOGLE_CREDENTIALS_PATH"):
        config.google_credentials_path = os.environ["GOOGLE_CREDENTIALS_PATH"]
    if os.environ.get("GOOGLE_DRIVE_FOLDER_ID"):
        config.google_drive_folder_id = os.environ["GOOGLE_DRIVE_FOLDER_ID"]
    if os.environ.get("KB_GITHUB_REPO"):
        config.github_repo = os.environ["KB_GITHUB_REPO"]
    if os.environ.get("KB_GITHUB_TOKEN"):
        config.github_token = os.environ["KB_GITHUB_TOKEN"]

    return config


def save_config(config: AppConfig, config_path: str = "kb_config.json"):
    """保存配置到文件"""
    Path(config_path).write_text(
        config.model_dump_json(indent=2),
        encoding="utf-8",
    )
