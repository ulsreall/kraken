#!/usr/bin/env python3
"""KRAKEN CLI - Codebase Knowledge Graph Platform"""
import os
import sys
import json
import asyncio
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

console = Console()


BANNER = """
[bold cyan]
 ██╗  ██╗██████╗  █████╗ ██╗  ██╗███████╗███╗   ██╗
 ██║ ██╔╝██╔══██╗██╔══██╗██║ ██╔╝██╔════╝████╗  ██║
 █████╔╝ ██████╔╝███████║█████╔╝ █████╗  ██╔██╗ ██║
 ██╔═██╗ ██╔══██╗██╔══██║██╔═██╗ ██╔══╝  ██║╚██╗██║
 ██║  ██╗██║  ██║██║  ██║██║  ██╗███████╗██║ ╚████║
 ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═══╝
[/bold cyan]
[dim]Codebase Knowledge Graph Platform v1.0.0 | MiMo 100T[/dim]
"""


@click.group()
@click.version_option(version="1.0.0", prog_name="KRAKEN")
def cli():
    """🐙 KRAKEN - Codebase Knowledge Graph Platform

    Extract architecture, dependencies, and knowledge from codebases
    using 10 specialized AI analysis agents.
    """
    pass


@cli.command()
@click.argument("path", default=".")
@click.option("--agents", "-a", multiple=True, help="Specific agents to run")
@click.option("--output", "-o", type=click.Choice(["json", "table", "summary"]), default="table")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
def analyze(path, agents, output, verbose):
    """Analyze a codebase at the given PATH."""
    console.print(BANNER)
    console.print(f"[bold]Analyzing:[/bold] {os.path.abspath(path)}\n")

    if not os.path.exists(path):
        console.print(f"[red]Error: Path '{path}' does not exist[/red]")
        sys.exit(1)

    from core.orchestrator import Orchestrator
    from core.config import Config

    config = Config()
    orchestrator = Orchestrator(config)
    agent_list = list(agents) if agents else None

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    ) as progress:
        task = progress.add_task("Running analysis agents...", total=10)

        async def run():
            result = await orchestrator.analyze_project(path, agent_list)
            progress.update(task, completed=10)
            return result

        result = asyncio.run(run())

    if output == "json":
        click.echo(json.dumps(result.to_dict(), indent=2, default=str))
    elif output == "table":
        _print_results_table(result)
    else:
        _print_summary(result)


def _print_results_table(result):
    """Print results as a rich table."""
    table = Table(title=f"Analysis Results: {result.project_name}", show_lines=True)
    table.add_column("Agent", style="cyan", width=25)
    table.add_column("Status", width=10)
    table.add_column("Tokens", justify="right", width=12)
    table.add_column("Duration", justify="right", width=10)
    table.add_column("Key Findings", width=50)

    for name, agent_result in result.agent_results.items():
        status = "[green]✓[/green]" if agent_result.status == "success" else "[red]✗[/red]"
        tokens = f"{agent_result.tokens_used:,}"
        duration = f"{agent_result.duration_ms:.0f}ms"

        findings = ""
        if agent_result.data:
            keys = list(agent_result.data.keys())[:3]
            findings = ", ".join(keys)

        table.add_row(name, status, tokens, duration, findings)

    console.print(table)
    console.print(f"\n[bold]Total tokens:[/bold] {result.total_tokens:,}")
    console.print(f"[bold]Total duration:[/bold] {result.total_duration_ms:.0f}ms")


def _print_summary(result):
    """Print a brief summary."""
    console.print(Panel(
        f"[bold]{result.project_name}[/bold]\n"
        f"Path: {result.project_path}\n"
        f"Agents: {len(result.agent_results)}\n"
        f"Tokens: {result.total_tokens:,}\n"
        f"Duration: {result.total_duration_ms:.0f}ms",
        title="Analysis Summary",
        border_style="cyan",
    ))


@cli.command()
@click.option("--port", "-p", default=8082, help="Dashboard port")
@click.option("--host", "-h", default="0.0.0.0", help="Dashboard host")
def dashboard(port, host):
    """Launch the web dashboard."""
    console.print(BANNER)
    console.print(f"[bold green]Starting KRAKEN Dashboard on {host}:{port}[/bold green]")
    console.print(f"[dim]Open http://localhost:{port} in your browser[/dim]\n")

    from web.app import app
    app.run(host=host, port=port, debug=False)


@cli.command()
def agents():
    """List all available analysis agents."""
    console.print(BANNER)

    table = Table(title="KRAKEN Analysis Agents", show_lines=True)
    table.add_column("Agent", style="cyan", width=28)
    table.add_column("Daily Capacity", justify="right", width=15)
    table.add_column("Description", width=45)

    agent_info = [
        ("dependency_mapper", "8M/day", "Import graphs, circular deps, version conflicts"),
        ("architecture_extractor", "10M/day", "Module structure, layer detection, patterns"),
        ("api_surface_analyzer", "7M/day", "Public API catalog, endpoints, schemas"),
        ("data_flow_tracer", "9M/day", "Variable flow, taint analysis, data lineage"),
        ("call_graph_builder", "8M/day", "Function chains, entry points, dead code"),
        ("knowledge_summarizer", "10M/day", "NL summaries of modules, classes, functions"),
        ("change_impact_analyzer", "7M/day", "Blast radius, risk scoring, affected modules"),
        ("tech_debt_tracker", "6M/day", "TODO/FIXME catalog, debt scoring"),
        ("onboarding_generator", "7M/day", "Developer guides, architecture docs"),
        ("cross_repo_linker", "8M/day", "Multi-repo deps, shared libs, version sync"),
    ]

    for name, capacity, desc in agent_info:
        table.add_row(name, capacity, desc)

    console.print(table)
    console.print(f"\n[bold]Total daily capacity:[/bold] 76M+ tokens/day")


@cli.command()
def stats():
    """Show token usage statistics."""
    from core.token_tracker import TokenTracker

    tracker = TokenTracker()
    stats = tracker.get_stats()

    console.print(BANNER)
    table = Table(title="Token Usage Statistics")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right")

    table.add_row("Session Tokens", f"{stats['session_tokens']:,}")
    table.add_row("Daily Capacity", f"{stats['daily_capacity']:,}")
    table.add_row("Operations", str(stats['operations_count']))

    for agent, tokens in stats.get("daily_estimates", {}).items():
        table.add_row(f"  {agent}", f"{tokens:,}/day")

    console.print(table)


if __name__ == "__main__":
    cli()
