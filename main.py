#!/usr/bin/env python3
"""
YouTube Viral Content Automation System
Main entry point - CLI and automated mode.
"""

import asyncio
import sys
import click
from loguru import logger
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from src.config import settings
from src.core.database import db
from src.core.orchestrator import orchestrator
from src.core.scheduler import scheduler
from src.services.trend_monitor import trend_monitor
from src.services.notification import notifier


console = Console()


def setup_logging():
    """Configure logging."""
    logger.remove()
    logger.add(
        sys.stderr,
        level=settings.log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    )
    logger.add(
        settings.log_file,
        level="DEBUG",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
    )


@click.group()
def cli():
    """YouTube Viral Content Automation System"""
    setup_logging()


@cli.command()
@click.option("--topic", "-t", default=None, help="Specific topic to create content about")
@click.option("--manual/--auto", default=False, help="Run in manual mode")
def run(topic, manual):
    """Run the full content pipeline."""
    console.print(Panel("YouTube Content Automation Pipeline", style="bold blue"))

    # Validate config
    missing = settings.validate_critical()
    if missing:
        console.print(f"[red]Missing configuration: {', '.join(missing)}[/red]")
        console.print("Please configure your .env file first.")
        sys.exit(1)

    if manual:
        console.print("[yellow]Running in MANUAL mode[/yellow]")
        if not topic:
            topic = click.prompt("Enter topic for video", type=str)

        result = asyncio.run(orchestrator.run_full_pipeline(topic))
    else:
        console.print("[green]Running in AUTO mode[/green]")
        result = asyncio.run(orchestrator.run_full_pipeline(topic))

    if result.get("success"):
        console.print(f"[bold green]Success! Video URL: {result['steps'].get('upload', {}).get('url', 'N/A')}[/bold green]")
    else:
        console.print(f"[bold red]Failed: {result.get('error', 'Unknown error')}[/bold red]")


@cli.command()
@click.option("--topic", "-t", required=True, help="Topic to generate content for")
@click.option("--output", "-o", default=None, help="Output directory")
def generate(topic, output):
    """Generate content without uploading (review mode)."""
    console.print(f"[bold blue]Generating content for: {topic}[/bold blue]")

    result = asyncio.run(orchestrator.generate_only(topic))

    content = result.get("content", {})
    console.print(Panel(
        f"[bold]Title:[/bold] {content.get('title', 'N/A')}\n\n"
        f"[bold]Script Length:[/bold] {len(content.get('full_script', ''))} chars\n"
        f"[bold]Hashtags:[/bold] {', '.join(content.get('hashtags', [])[:5])}\n"
        f"[bold]Video Path:[/bold] {result.get('video', {}).get('video_path', 'N/A')}",
        title="Content Generated",
        style="green",
    ))


@cli.command()
def trends():
    """Fetch and display current trending videos."""
    console.print("[bold blue]Fetching trending videos...[/bold blue]")

    trends_data = trend_monitor.fetch_all_trends()
    analysis = trend_monitor.extract_keywords(trends_data)

    table = Table(title=f"Trending Videos ({len(trends_data)} found)")
    table.add_column("#", style="cyan")
    table.add_column("Title", style="white")
    table.add_column("Channel", style="green")
    table.add_column("Views", style="yellow")
    table.add_column("Region", style="magenta")

    for i, video in enumerate(trends_data[:20], 1):
        title = video.get("title", "")[:50] + "..." if len(video.get("title", "")) > 50 else video.get("title", "")
        table.add_row(
            str(i),
            title,
            video.get("channel", ""),
            f"{video.get('views', 0):,}",
            video.get("region", ""),
        )

    console.print(table)

    console.print(f"\n[bold]Top Keywords:[/bold] {', '.join(list(analysis.get('top_title_words', {}).keys())[:15])}")


@cli.command()
def status():
    """Show system status and statistics."""
    stats = db.get_stats()

    table = Table(title="System Status")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Total Videos", str(stats["total_videos"]))
    table.add_row("Uploaded", str(stats["uploaded"]))
    table.add_row("Pending", str(stats["pending"]))
    table.add_row("Errors", str(stats["errors"]))
    table.add_row("Queue Pending", str(stats["queue_pending"]))
    table.add_row("Today Uploaded", f"{stats['today_uploaded']}/{stats['max_per_day']}")

    console.print(table)

    # Show scheduled jobs
    jobs = scheduler.get_jobs()
    if jobs:
        job_table = Table(title="Scheduled Jobs")
        job_table.add_column("ID", style="cyan")
        job_table.add_column("Name", style="white")
        job_table.add_column("Next Run", style="yellow")

        for job in jobs:
            job_table.add_row(job["id"], job["name"], job["next_run"])

        console.print(job_table)


@cli.command()
@click.option("--interval", "-i", default=None, type=int, help="Hours between cycles")
def start(interval):
    """Start the automated scheduler."""
    console.print(Panel("Starting Automation Scheduler", style="bold green"))

    if interval:
        settings.schedule_interval_hours = interval

    # Validate
    missing = settings.validate_critical()
    if missing:
        console.print(f"[yellow]Warnings: {', '.join(missing)}[/yellow]")

    async def run_scheduler():
        scheduler.start()
        console.print("[green]Scheduler running. Press Ctrl+C to stop.[/green]")

        # Send initial status
        stats = db.get_stats()
        await notifier.system_status(stats)

        try:
            while True:
                await asyncio.sleep(60)
        except KeyboardInterrupt:
            console.print("\n[yellow]Stopping scheduler...[/yellow]")
            scheduler.stop()

    asyncio.run(run_scheduler())


@cli.command()
def auth():
    """Run YouTube OAuth2 authentication flow."""
    console.print("[bold blue]Starting YouTube OAuth2 authentication...[/bold blue]")
    console.print("A browser window will open. Please authorize the application.")

    from src.services.youtube_uploader import run_auth_flow
    run_auth_flow()

    console.print("[bold green]Authentication complete![/bold green]")


@cli.command()
def config():
    """Show current configuration."""
    table = Table(title="Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("LLM Provider", settings.llm_provider)
    table.add_row("Niche", settings.niche)
    table.add_row("Video Type", settings.video_type)
    table.add_row("Resolution", settings.video_resolution)
    table.add_row("TTS Language", settings.tts_language)
    table.add_row("Schedule Interval", f"{settings.schedule_interval_hours}h")
    table.add_row("Max Videos/Day", str(settings.max_videos_per_day))
    table.add_row("Regions", ", ".join(settings.trend_regions if isinstance(settings.trend_regions, list) else []))

    console.print(table)


@cli.command()
@click.option("--topic", "-t", required=True, help="Topic for the video")
@click.option("--title", "--ti", default=None, help="Custom title")
@click.option("--script", "-s", default=None, help="Custom script")
def manual(topic, title, script):
    """Run manual pipeline with custom inputs."""
    console.print(Panel("Manual Pipeline", style="bold yellow"))

    result = asyncio.run(orchestrator.run_manual_pipeline(topic, title, script))

    if result.get("success"):
        console.print(f"[bold green]Video uploaded: {result['steps'].get('upload', {}).get('url')}[/bold green]")
    else:
        console.print(f"[bold red]Failed: {result.get('error')}[/bold red]")


if __name__ == "__main__":
    cli()
