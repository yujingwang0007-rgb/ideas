"""CLI 命令行界面 - 使用 Click + Rich"""

import asyncio
import json
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown

from ..core.engine import KnowledgeEngine
from ..core.models import AppConfig

console = Console()
CONFIG_PATH = "kb_config.json"


def get_engine() -> KnowledgeEngine:
    return KnowledgeEngine(config_path=CONFIG_PATH)


def run_async(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


@click.group()
@click.version_option(version="0.1.0", prog_name="知识库归集器")
def cli():
    """📚 知识库归集器 - 收集、分类、归集信息并同步到 NotebookLM"""
    pass


# ========== 添加内容 ==========

@cli.command()
@click.argument("text")
@click.option("-t", "--title", default="", help="标题")
@click.option("-c", "--category", default="", help="手动指定分类")
@click.option("--tags", default="", help="标签，逗号分隔")
def add(text, title, category, tags):
    """添加纯文本内容"""
    engine = get_engine()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    item = run_async(engine.add_text(text, title=title, category=category, tags=tag_list))
    _show_item_result(item)
    engine.close()


@cli.command()
@click.argument("url")
@click.option("-c", "--category", default="", help="手动指定分类")
@click.option("--tags", default="", help="标签，逗号分隔")
def url(url, category, tags):
    """添加网页链接（自动抓取内容）"""
    engine = get_engine()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    with console.status("正在抓取网页内容..."):
        item = run_async(engine.add_url(url, category=category, tags=tag_list))
    _show_item_result(item)
    engine.close()


@cli.command()
@click.argument("file_path", type=click.Path(exists=True))
@click.option("-c", "--category", default="", help="手动指定分类")
@click.option("--tags", default="", help="标签，逗号分隔")
def file(file_path, category, tags):
    """添加文件（自动检测类型：图片/PDF/文本）"""
    engine = get_engine()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    with console.status("正在处理文件..."):
        item = run_async(engine.add_file(file_path, category=category, tags=tag_list))
    _show_item_result(item)
    engine.close()


# ========== 查看与管理 ==========

@cli.command(name="list")
@click.option("-c", "--category", default=None, help="按分类筛选")
@click.option("-s", "--search", default=None, help="搜索关键词")
@click.option("-n", "--limit", default=20, help="显示条数")
def list_items(category, search, limit):
    """列出知识库条目"""
    engine = get_engine()
    items = engine.list_items(category=category, search=search, limit=limit)

    if not items:
        console.print("[yellow]没有找到任何条目[/yellow]")
        engine.close()
        return

    table = Table(title=f"知识库条目 ({len(items)} 条)")
    table.add_column("ID", style="cyan", width=8)
    table.add_column("标题", style="white", max_width=40)
    table.add_column("分类", style="green")
    table.add_column("类型", style="blue")
    table.add_column("标签", style="yellow", max_width=20)
    table.add_column("时间", style="dim")

    for item in items:
        table.add_row(
            item.id,
            item.title[:40],
            item.category,
            item.source_type.value,
            ", ".join(item.tags[:3]),
            item.created_at.strftime("%m-%d %H:%M"),
        )

    console.print(table)
    engine.close()


@cli.command()
@click.argument("item_id")
def show(item_id):
    """查看条目详情"""
    engine = get_engine()
    item = engine.get_item(item_id)
    if not item:
        console.print(f"[red]未找到条目: {item_id}[/red]")
        engine.close()
        return

    console.print(Panel(
        Markdown(item.to_markdown()),
        title=f"[bold]{item.title}[/bold]",
        subtitle=f"ID: {item.id}",
    ))
    engine.close()


@cli.command()
@click.argument("item_id")
@click.argument("category")
@click.option("--tags", default=None, help="新标签，逗号分隔")
def reclassify(item_id, category, tags):
    """手动重新分类条目"""
    engine = get_engine()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None
    item = engine.reclassify_item(item_id, category, tag_list)
    if item:
        console.print(f"[green]已重新分类: {item.title} -> {item.category}[/green]")
    else:
        console.print(f"[red]未找到条目: {item_id}[/red]")
    engine.close()


@cli.command()
@click.argument("item_id")
@click.confirmation_option(prompt="确认删除?")
def delete(item_id):
    """删除条目"""
    engine = get_engine()
    if engine.delete_item(item_id):
        console.print(f"[green]已删除条目: {item_id}[/green]")
    else:
        console.print(f"[red]未找到条目: {item_id}[/red]")
    engine.close()


# ========== 统计 ==========

@cli.command()
def stats():
    """查看知识库统计"""
    engine = get_engine()
    s = engine.get_stats()

    console.print(Panel(f"[bold]总条目数: {s['total']}[/bold]  |  已导出: {s['exported']}", title="知识库统计"))

    if s.get("by_category"):
        table = Table(title="按分类统计")
        table.add_column("分类", style="green")
        table.add_column("数量", style="cyan", justify="right")
        for cat, cnt in s["by_category"].items():
            table.add_row(cat, str(cnt))
        console.print(table)

    if s.get("by_type"):
        table = Table(title="按类型统计")
        table.add_column("类型", style="blue")
        table.add_column("数量", style="cyan", justify="right")
        for t, cnt in s["by_type"].items():
            table.add_row(t, str(cnt))
        console.print(table)

    engine.close()


# ========== 导出与同步 ==========

@cli.command()
@click.option("-c", "--category", default=None, help="只导出指定分类")
@click.option("--single", is_flag=True, help="导出为单个文件（适合上传 NotebookLM）")
def export(category, single):
    """导出知识库为 Markdown 文件"""
    engine = get_engine()
    if single:
        path = engine.export_single_file(category)
        console.print(f"[green]已导出为单文件: {path}[/green]")
    elif category:
        paths = engine.export_category(category)
        console.print(f"[green]已导出 {len(paths)} 个文件[/green]")
    else:
        result = engine.export_all()
        console.print(f"[green]已导出 {result['exported']} 个文件[/green]")
        for cat, cnt in result["by_category"].items():
            console.print(f"  {cat}: {cnt} 条")
    engine.close()


@cli.command(name="sync-drive")
@click.option("-c", "--category", default=None, help="只同步指定分类")
def sync_drive(category):
    """同步到 Google Drive（供 NotebookLM 读取）"""
    engine = get_engine()
    with console.status("正在同步到 Google Drive..."):
        url = run_async(engine.sync_to_drive(category))
    if url:
        console.print(f"[green]同步成功: {url}[/green]")
    else:
        console.print("[red]同步失败，请检查 Google Drive 配置[/red]")
    engine.close()


@cli.command(name="sync-github")
@click.option("-c", "--category", default=None, help="只同步指定分类")
def sync_github(category):
    """同步到 GitHub 仓库"""
    engine = get_engine()
    with console.status("正在同步到 GitHub..."):
        urls = run_async(engine.sync_to_github(category))
    success = sum(1 for u in urls if u)
    console.print(f"[green]已同步 {success}/{len(urls)} 个文件到 GitHub[/green]")
    engine.close()


# ========== 配置 ==========

@cli.command()
@click.option("--anthropic-key", default=None, help="Anthropic API Key")
@click.option("--drive-credentials", default=None, help="Google Drive 凭据文件路径")
@click.option("--drive-folder", default=None, help="Google Drive 文件夹 ID")
@click.option("--github-repo", default=None, help="GitHub 仓库 (owner/repo)")
@click.option("--github-token", default=None, help="GitHub Token")
def config(anthropic_key, drive_credentials, drive_folder, github_repo, github_token):
    """配置知识库归集器"""
    engine = get_engine()

    if anthropic_key:
        engine.config.anthropic_api_key = anthropic_key
    if drive_credentials:
        engine.config.google_credentials_path = drive_credentials
    if drive_folder:
        engine.config.google_drive_folder_id = drive_folder
    if github_repo:
        engine.config.github_repo = github_repo
    if github_token:
        engine.config.github_token = github_token

    engine.save_config(CONFIG_PATH)
    console.print("[green]配置已保存[/green]")

    # 显示当前配置
    table = Table(title="当前配置")
    table.add_column("配置项", style="cyan")
    table.add_column("值", style="white")
    table.add_row("Anthropic API Key", "****" + engine.config.anthropic_api_key[-4:] if engine.config.anthropic_api_key else "[red]未配置[/red]")
    table.add_row("Google Drive 凭据", engine.config.google_credentials_path or "[red]未配置[/red]")
    table.add_row("Google Drive 文件夹", engine.config.google_drive_folder_id or "[red]未配置[/red]")
    table.add_row("GitHub 仓库", engine.config.github_repo or "[red]未配置[/red]")
    table.add_row("GitHub Token", "****" + engine.config.github_token[-4:] if engine.config.github_token else "[red]未配置[/red]")
    table.add_row("数据目录", engine.config.data_dir)
    table.add_row("导出目录", engine.config.export_dir)
    console.print(table)
    engine.close()


def _show_item_result(item):
    console.print(Panel(
        f"[bold]{item.title}[/bold]\n\n"
        f"分类: [green]{item.category}[/green]\n"
        f"标签: [yellow]{', '.join(item.tags) if item.tags else '无'}[/yellow]\n"
        f"摘要: {item.summary[:100] if item.summary else '无'}\n"
        f"类型: [blue]{item.source_type.value}[/blue]",
        title=f"已添加 [cyan]{item.id}[/cyan]",
    ))


if __name__ == "__main__":
    cli()
