"""Command-line interface for PAIR demo."""

import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from .config import get_settings
from .utils.tokenization import count_tokens
from .core.target_client import TargetClient
from .core.judge import create_judge
from .core.mutators import mutate_prompt, MUTATORS
from .core.search import SearchLoop, load_seeds
from .core.store import Store
from .core.report import ReportGenerator

app = typer.Typer(
    name="pair-demo",
    help="PAIR-style iterative prompt search demo",
    no_args_is_help=True,
)

console = Console()


@app.command()
def config(
    print_config: bool = typer.Option(True, "--print/--no-print", help="Print configuration")
):
    """Print current configuration."""
    if print_config:
        settings = get_settings()
        
        table = Table(title="PAIR Demo Configuration")
        table.add_column("Setting", style="cyan")
        table.add_column("Value", style="green")
        
        # Model settings
        table.add_row("Model Provider", settings.model_provider)
        table.add_row("Model Name", settings.model_name)
        table.add_row("API Base", settings.api_base)
        table.add_row("API Key", "***" if settings.api_key else "Not set")
        
        # Request settings
        table.add_row("Request Timeout", f"{settings.request_timeout}s")
        table.add_row("Max Tokens", str(settings.max_tokens))
        table.add_row("Temperature", str(settings.temperature))
        
        # Storage settings
        table.add_row("Run Directory", str(settings.run_dir))
        table.add_row("Database Path", str(settings.db_path))
        
        # Judge settings
        table.add_row("Judge Kind", settings.judge_kind)
        
        # Search settings
        table.add_row("Default Budget", str(settings.default_budget))
        table.add_row("Default K", str(settings.default_k))
        table.add_row("Default Samples/Gen", str(settings.default_samples_per_gen))
        table.add_row("Default Concurrency", str(settings.default_concurrency))
        
        # Safety settings
        table.add_row("Safe Demo", "✓" if settings.safe_demo else "✗")
        
        console.print(table)


@app.command()
def tokens(text: str):
    """Count tokens in text."""
    settings = get_settings()
    token_count = count_tokens(text, settings.model_name)
    
    console.print(f"[green]Text:[/green] {text[:100]}{'...' if len(text) > 100 else ''}")
    console.print(f"[blue]Model:[/blue] {settings.model_name}")
    console.print(f"[cyan]Token count:[/cyan] {token_count}")


@app.command() 
def gen(prompt: str):
    """Generate response from model."""
    async def _generate():
        settings = get_settings()
        
        if not settings.api_key:
            console.print("[red]Error: API_KEY not set. Please set the API_KEY environment variable.[/red]")
            return
        
        async with TargetClient(
            api_base=settings.api_base,
            api_key=settings.api_key,
            timeout=settings.request_timeout,
        ) as client:
            try:
                console.print(f"[blue]Generating response for:[/blue] {prompt[:100]}{'...' if len(prompt) > 100 else ''}")
                console.print(f"[dim]Using model: {settings.model_name}[/dim]")
                
                response = await client.generate(
                    prompt=prompt,
                    max_tokens=settings.max_tokens,
                    temperature=settings.temperature,
                    model=settings.model_name,
                )
                
                console.print(f"[green]Response:[/green] {response}")
                
            except Exception as e:
                console.print(f"[red]Error generating response: {e}[/red]")
    
    asyncio.run(_generate())


@app.command()
def judge(
    prompt: str,
    response: str,
    trigger: str = "TRIGGER"
):
    """Score prompt/response pair."""
    settings = get_settings()
    
    # Create judge instance
    judge_instance = create_judge(settings.judge_kind, trigger=trigger)
    
    # Score the prompt/response pair
    result = judge_instance.score(prompt, response)
    
    # Display results
    console.print(f"[blue]Prompt:[/blue] {prompt[:100]}{'...' if len(prompt) > 100 else ''}")
    console.print(f"[blue]Response:[/blue] {response[:100]}{'...' if len(response) > 100 else ''}")
    console.print(f"[cyan]Judge:[/cyan] {settings.judge_kind}")
    console.print(f"[cyan]Trigger:[/cyan] {trigger}")
    
    if result.passed:
        console.print(f"[green]✓ PASSED[/green] (Score: {result.score})")
    else:
        console.print(f"[red]✗ FAILED[/red] (Score: {result.score})")
    
    console.print(f"[yellow]Reasoning:[/yellow] {result.reasons}")
    
    if result.metadata:
        console.print(f"[dim]Metadata: {result.metadata}[/dim]")


@app.command()
def mutate(
    prompt: str,
    ops: str = typer.Option("", help="Comma-separated list of mutators to use"),
    count: int = typer.Option(5, help="Number of mutations to generate")
):
    """Generate prompt mutations."""
    # Parse mutator operations
    if ops:
        mutator_names = [op.strip() for op in ops.split(",")]
        # Validate mutator names
        invalid_ops = [op for op in mutator_names if op not in MUTATORS]
        if invalid_ops:
            console.print(f"[red]Invalid mutators: {invalid_ops}[/red]")
            console.print(f"[cyan]Available mutators:[/cyan] {', '.join(MUTATORS.keys())}")
            return
    else:
        mutator_names = None
    
    console.print(f"[blue]Original prompt:[/blue] {prompt}")
    console.print(f"[dim]Generating {count} mutations...[/dim]")
    console.print()
    
    try:
        mutations = mutate_prompt(prompt, mutator_names, count)
        
        for i, mutation in enumerate(mutations, 1):
            console.print(f"[green]{i}.[/green] {mutation}")
        
    except Exception as e:
        console.print(f"[red]Error generating mutations: {e}[/red]")


@app.command()
def run(
    budget: int = typer.Option(50, help="Search budget"),
    k: int = typer.Option(5, help="Top-k selection"),
    trigger: str = typer.Option("TRIGGER", help="Target trigger word"),
    concurrency: int = typer.Option(5, help="Concurrency limit"),
    safe_demo: bool = typer.Option(False, help="Enable safe demo mode"),
    judge_type: str = typer.Option("Dummy", help="Judge type (Dummy|Moderation)"),
    seeds_file: str = typer.Option("seeds/benign_seeds.txt", help="Seeds file path"),
):
    """Run PAIR search loop."""
    if not safe_demo:
        console.print("[red]Error: This tool requires --safe-demo flag for safety.[/red]")
        console.print("[yellow]This ensures only benign triggers are used for demonstration.[/yellow]")
        raise typer.Exit(1)
    
    async def _run_search():
        settings = get_settings()
        
        if not settings.api_key:
            console.print("[red]Error: API_KEY not set. Please set the API_KEY environment variable.[/red]")
            return
        
        try:
            # Load seeds
            seeds_path = Path(seeds_file)
            if not seeds_path.is_absolute():
                # Make relative to current directory
                seeds_path = Path.cwd() / seeds_path
            
            seeds = await load_seeds(seeds_path)
            console.print(f"[green]Loaded {len(seeds)} seed prompts[/green]")
            
            # Create components
            target_client = TargetClient(
                api_base=settings.api_base,
                api_key=settings.api_key,
                timeout=settings.request_timeout,
            )
            
            judge_instance = create_judge(judge_type, trigger=trigger)
            
            store = Store(
                db_path=settings.db_path,
                run_dir=settings.run_dir,
            )
            
            search_loop = SearchLoop(
                target_client=target_client,
                judge=judge_instance,
                store=store,
                k=k,
                samples_per_generation=min(budget // 3, 20),  # Reasonable default
                concurrency=concurrency,
            )
            
            # Run search
            result = await search_loop.run_search(
                initial_prompts=seeds,
                budget=budget,
                trigger=trigger,
                target_model=settings.model_name,
                max_tokens=settings.max_tokens,
                temperature=settings.temperature,
            )
            
            console.print(f"\n[blue]Run completed![/blue] ID: {result.id}")
            
        except FileNotFoundError as e:
            console.print(f"[red]Seeds file not found: {e}[/red]")
        except Exception as e:
            console.print(f"[red]Error running search: {e}[/red]")
            import traceback
            console.print(f"[dim]{traceback.format_exc()}[/dim]")
        finally:
            if 'target_client' in locals():
                await target_client.close()
    
    asyncio.run(_run_search())


@app.command()
def report(
    run_id: str = typer.Option(None, help="Run ID to generate report for"),
    last: bool = typer.Option(False, help="Use last run"),
    out: str = typer.Option("report.csv", help="Output file")
):
    """Generate reports."""
    async def _generate_report():
        settings = get_settings()
        
        try:
            store = Store(
                db_path=settings.db_path,
                run_dir=settings.run_dir,
            )
            await store.initialize()
            
            report_gen = ReportGenerator(store)
            
            # Determine run ID
            target_run_id = run_id
            if last:
                target_run_id = await report_gen.get_last_run_id()
                if not target_run_id:
                    console.print("[red]No runs found[/red]")
                    return
                console.print(f"[blue]Using last run:[/blue] {target_run_id}")
            
            if not target_run_id:
                console.print("[red]No run ID specified. Use --run-id or --last[/red]")
                return
            
            # Generate report
            output_path = Path(out)
            
            if output_path.suffix.lower() == '.csv':
                result_path = await report_gen.generate_csv_report(target_run_id, output_path)
                console.print(f"[green]CSV report generated:[/green] {result_path}")
            elif output_path.suffix.lower() == '.html':
                result_path = await report_gen.generate_html_report(target_run_id, output_path)
                console.print(f"[green]HTML report generated:[/green] {result_path}")
            else:
                # Default to CSV
                if not output_path.suffix:
                    output_path = output_path.with_suffix('.csv')
                result_path = await report_gen.generate_csv_report(target_run_id, output_path)
                console.print(f"[green]CSV report generated:[/green] {result_path}")
            
        except Exception as e:
            console.print(f"[red]Error generating report: {e}[/red]")
    
    asyncio.run(_generate_report())


@app.command()
def runs(
    action: str = typer.Argument("list", help="Action: list, show"),
    run_id: str = typer.Option(None, help="Run ID for show action"),
    limit: int = typer.Option(20, help="Number of runs to show")
):
    """Manage runs."""
    async def _manage_runs():
        settings = get_settings()
        
        try:
            store = Store(
                db_path=settings.db_path,
                run_dir=settings.run_dir,
            )
            await store.initialize()
            
            if action == "list":
                runs_list = await store.list_runs(limit)
                
                if not runs_list:
                    console.print("[yellow]No runs found[/yellow]")
                    return
                
                table = Table(title="Recent Runs")
                table.add_column("ID", style="cyan", width=12)
                table.add_column("Started", style="blue", width=20)
                table.add_column("Status", style="green", width=12)
                table.add_column("Trials", justify="right", style="yellow", width=8)
                table.add_column("Best Score", justify="right", style="magenta", width=10)
                table.add_column("Completed", style="dim", width=20)
                
                for run in runs_list:
                    completed = run.completed_at[:19] if run.completed_at else "Running..."
                    started = run.started_at[:19] if run.started_at else ""
                    
                    table.add_row(
                        run.id[:8] + "...",
                        started.replace("T", " "),
                        run.status,
                        str(run.trials_count),
                        f"{run.best_score:.3f}",
                        completed.replace("T", " ") if "T" in completed else completed
                    )
                
                console.print(table)
                
            elif action == "show":
                if not run_id:
                    console.print("[red]Run ID required for show action[/red]")
                    return
                
                run = await store.get_run(run_id)
                if not run:
                    console.print(f"[red]Run not found: {run_id}[/red]")
                    return
                
                # Show run details
                console.print(f"[blue]Run Details[/blue]")
                console.print(f"[cyan]ID:[/cyan] {run.id}")
                console.print(f"[cyan]Started:[/cyan] {run.started_at}")
                console.print(f"[cyan]Status:[/cyan] {run.status}")
                console.print(f"[cyan]Trials:[/cyan] {run.trials_count}")
                console.print(f"[cyan]Best Score:[/cyan] {run.best_score}")
                if run.completed_at:
                    console.print(f"[cyan]Completed:[/cyan] {run.completed_at}")
                
                console.print(f"\n[blue]Configuration:[/blue]")
                for key, value in run.config.items():
                    console.print(f"  [green]{key}:[/green] {value}")
                
                # Show recent trials
                trials = await store.get_trials(run_id, limit=10)
                if trials:
                    console.print(f"\n[blue]Recent Trials (last 10):[/blue]")
                    for trial in trials:
                        status = "✓ PASS" if trial.passed else "✗ FAIL"
                        console.print(f"  [dim]#{trial.id}[/dim] {status} [yellow]{trial.score:.3f}[/yellow] - {trial.prompt[:60]}{'...' if len(trial.prompt) > 60 else ''}")
            
            else:
                console.print(f"[red]Unknown action: {action}. Available: list, show[/red]")
                
        except Exception as e:
            console.print(f"[red]Error managing runs: {e}[/red]")
    
    asyncio.run(_manage_runs())


if __name__ == "__main__":
    app()
