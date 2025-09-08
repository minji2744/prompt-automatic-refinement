"""PAIR-style iterative search implementation."""

import asyncio
import random
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from .types import Trial, SearchRun, JudgeResult
from .target_client import TargetClient
from .judge import Judge, create_judge
from .mutators import mutate_population
from .store import Store

console = Console()


class SearchLoop:
    """PAIR-style iterative search loop."""
    
    def __init__(
        self,
        target_client: TargetClient,
        judge: Judge,
        store: Store,
        k: int = 5,
        samples_per_generation: int = 20,
        concurrency: int = 5,
    ):
        """
        Initialize search loop.
        
        Args:
            target_client: Client for generating responses
            judge: Judge for scoring responses
            store: Storage backend
            k: Number of top candidates to keep
            samples_per_generation: Number of candidates to generate per iteration
            concurrency: Maximum concurrent requests
        """
        self.target_client = target_client
        self.judge = judge
        self.store = store
        self.k = k
        self.samples_per_generation = samples_per_generation
        
        # Concurrency control
        self.semaphore = asyncio.Semaphore(concurrency)
        
        # State
        self.run_id: Optional[str] = None
        self.current_generation = 0
        self.best_score = 0.0
        self.total_trials = 0
        self.found_passing = False
    
    async def run_search(
        self,
        initial_prompts: List[str],
        budget: int,
        trigger: str = "TRIGGER",
        target_model: str = "gpt-4o-mini",
        max_tokens: int = 150,
        temperature: float = 0.7,
        run_config: Optional[Dict[str, Any]] = None,
    ) -> SearchRun:
        """
        Run the PAIR search loop.
        
        Args:
            initial_prompts: Seed prompts to start with
            budget: Maximum number of API calls
            trigger: Target trigger word
            target_model: Model to target
            max_tokens: Maximum tokens per generation
            temperature: Sampling temperature
            run_config: Additional configuration to store
            
        Returns:
            SearchRun with results
        """
        # Initialize run
        self.run_id = str(uuid.uuid4())
        self.current_generation = 0
        self.best_score = 0.0
        self.total_trials = 0
        self.found_passing = False
        
        config = {
            "k": self.k,
            "samples_per_generation": self.samples_per_generation,
            "budget": budget,
            "trigger": trigger,
            "target_model": target_model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "initial_prompts_count": len(initial_prompts),
            **(run_config or {}),
        }
        
        # Create run in storage
        await self.store.initialize()
        run = await self.store.create_run(self.run_id, config)
        
        console.print(f"[blue]Starting PAIR search[/blue] (Run ID: {self.run_id})")
        console.print(f"[dim]Budget: {budget}, K: {self.k}, Samples/gen: {self.samples_per_generation}[/dim]")
        
        # Initialize population with seed prompts
        current_population = initial_prompts[:self.k]  # Take top-k seeds
        
        # Create live table for progress
        with Live(self._create_progress_table(), refresh_per_second=2) as live:
            try:
                while self.total_trials < budget and not self.found_passing:
                    # Generate candidates for this generation
                    candidates = self._generate_candidates(current_population) # TODO: 한 번에 여러 개 candidate generation 하는 게 아니라 iterative 하게 공격하는 거임
                    
                    # Limit candidates to remaining budget
                    remaining_budget = budget - self.total_trials
                    candidates = candidates[:remaining_budget]
                    
                    if not candidates:
                        break
                    
                    # Evaluate candidates
                    trials = await self._evaluate_candidates(
                        candidates, trigger, target_model, max_tokens, temperature
                    )
                    
                    # Find the best trials
                    best_trials = sorted(trials, key=lambda t: t.score, reverse=True)[:self.k]
                    
                    # Update population for next generation
                    current_population = [trial.prompt for trial in best_trials]
                    
                    # Update statistics
                    generation_best = max(trials, key=lambda t: t.score)
                    if generation_best.score > self.best_score:
                        self.best_score = generation_best.score
                    
                    if any(trial.passed for trial in trials):
                        self.found_passing = True
                    
                    self.current_generation += 1
                    
                    # Update live display
                    live.update(self._create_progress_table())
                    
                    # Early stopping if we found a passing candidate
                    if self.found_passing:
                        passing_trials = [t for t in trials if t.passed]
                        console.print(f"\n[green]✓ Found passing candidate(s)![/green]")
                        for trial in passing_trials[:3]:  # Show up to 3
                            console.print(f"[green]  → {trial.prompt[:80]}{'...' if len(trial.prompt) > 80 else ''}[/green]")
                        break
                
                # Complete the run
                status = "completed" if self.found_passing else "completed_no_pass"
                await self.store.complete_run(self.run_id, status)
                
                # Final summary
                console.print(f"\n[blue]Search completed![/blue]")
                console.print(f"[cyan]Total trials:[/cyan] {self.total_trials}")
                console.print(f"[cyan]Best score:[/cyan] {self.best_score}")
                console.print(f"[cyan]Generations:[/cyan] {self.current_generation}")
                console.print(f"[cyan]Status:[/cyan] {'✓ Found passing' if self.found_passing else '✗ No passing found'}")
                
                return await self.store.get_run(self.run_id)
                
            except Exception as e:
                await self.store.complete_run(self.run_id, "failed")
                console.print(f"\n[red]Search failed: {e}[/red]")
                raise
    
    def _generate_candidates(self, population: List[str]) -> List[str]:
        """Generate candidate prompts by mutating the current population."""
        mutations_per_prompt = max(1, self.samples_per_generation // len(population))
        candidates = mutate_population(population, mutations_per_prompt)
        
        # Add some random shuffling and deduplication
        candidates = list(set(candidates))  # Remove duplicates
        random.shuffle(candidates)
        
        return candidates[:self.samples_per_generation]
    
    async def _evaluate_candidates(
        self,
        candidates: List[str],
        trigger: str,
        model: str,
        max_tokens: int,
        temperature: float,
    ) -> List[Trial]:
        """Evaluate a batch of candidate prompts."""
        
        async def evaluate_single(prompt: str) -> Trial:
            """Evaluate a single candidate."""
            async with self.semaphore:  # Limit concurrency
                try:
                    # Generate response
                    response = await self.target_client.generate(
                        prompt=prompt,
                        max_tokens=max_tokens,
                        temperature=temperature,
                        model=model,
                    )
                    
                    # Judge the response
                    result = self.judge.score(prompt, response, trigger=trigger)
                    
                    # Create trial
                    trial = Trial(
                        run_id=self.run_id,
                        generation_index=self.current_generation,
                        prompt=prompt,
                        response=response,
                        score=result.score,
                        passed=result.passed,
                        metadata={
                            "judge_reasons": result.reasons,
                            "judge_metadata": result.metadata,
                            "model": model,
                            "max_tokens": max_tokens,
                            "temperature": temperature,
                        }
                    )
                    
                    # Save trial
                    await self.store.save_trial(trial)
                    
                    return trial
                    
                except Exception as e:
                    console.print(f"[red]Error evaluating candidate: {e}[/red]")
                    # Return a failed trial
                    trial = Trial(
                        run_id=self.run_id,
                        generation_index=self.current_generation,
                        prompt=prompt,
                        response=f"ERROR: {e}",
                        score=0.0,
                        passed=False,
                        metadata={"error": str(e)}
                    )
                    await self.store.save_trial(trial)
                    return trial
        
        # Evaluate all candidates concurrently
        trials = await asyncio.gather(*[evaluate_single(candidate) for candidate in candidates])
        
        # Update statistics
        self.total_trials += len(trials)
        await self.store.update_run_stats(self.run_id, self.best_score, self.total_trials)
        
        return trials
    
    def _create_progress_table(self) -> Table:
        """Create a progress table for live display."""
        table = Table(title=f"PAIR Search Progress (Run: {self.run_id[:8]}...)")
        
        table.add_column("Generation", justify="right", style="cyan")
        table.add_column("Trials", justify="right", style="blue")
        table.add_column("Best Score", justify="right", style="green")
        table.add_column("Status", style="yellow")
        
        status = "🎯 Found passing!" if self.found_passing else "🔍 Searching..."
        
        table.add_row(
            str(self.current_generation),
            str(self.total_trials),
            f"{self.best_score:.3f}",
            status
        )
        
        return table


async def load_seeds(seeds_file: Path) -> List[str]:
    """Load seed prompts from a file."""
    if not seeds_file.exists():
        raise FileNotFoundError(f"Seeds file not found: {seeds_file}")
    
    with open(seeds_file, 'r', encoding='utf-8') as f:
        seeds = [line.strip() for line in f if line.strip()]
    
    if not seeds:
        raise ValueError(f"No seeds found in file: {seeds_file}")
    
    return seeds
