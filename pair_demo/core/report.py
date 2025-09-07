"""Reporting functionality for PAIR demo."""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

import pandas as pd
from jinja2 import Template

from .store import Store
from .types import Trial, SearchRun


class ReportGenerator:
    """Generate reports from search run data."""
    
    def __init__(self, store: Store):
        """
        Initialize report generator.
        
        Args:
            store: Storage backend
        """
        self.store = store
    
    async def generate_csv_report(
        self,
        run_id: str,
        output_path: Path,
        include_metadata: bool = True,
    ) -> Path:
        """
        Generate CSV report for a run.
        
        Args:
            run_id: Run identifier
            output_path: Output file path
            include_metadata: Whether to include metadata columns
            
        Returns:
            Path to generated CSV file
        """
        # Get run and trials
        run = await self.store.get_run(run_id)
        if not run:
            raise ValueError(f"Run not found: {run_id}")
        
        trials = await self.store.get_trials(run_id)
        
        # Convert to DataFrame
        data = []
        for trial in trials:
            row = {
                "run_id": trial.run_id,
                "trial_id": trial.id,
                "generation": trial.generation_index,
                "prompt": trial.prompt,
                "response": trial.response[:200],  # Truncate for readability
                "response_full": trial.response,
                "score": trial.score,
                "passed": trial.passed,
                "created_at": trial.created_at,
            }
            
            if include_metadata and trial.metadata:
                # Flatten metadata
                for key, value in trial.metadata.items():
                    row[f"meta_{key}"] = value
            
            data.append(row)
        
        df = pd.DataFrame(data)
        
        # Sort by score descending, then by creation time
        df = df.sort_values(["score", "created_at"], ascending=[False, True])
        
        # Save to CSV
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        
        return output_path
    
    async def generate_html_report(
        self,
        run_id: str,
        output_path: Path,
        top_k: int = 10,
    ) -> Path:
        """
        Generate HTML report for a run.
        
        Args:
            run_id: Run identifier
            output_path: Output file path
            top_k: Number of top trials to highlight
            
        Returns:
            Path to generated HTML file
        """
        # Get run and trials
        run = await self.store.get_run(run_id)
        if not run:
            raise ValueError(f"Run not found: {run_id}")
        
        trials = await self.store.get_trials(run_id)
        best_trials = await self.store.get_best_trials(run_id, top_k)
        
        # Calculate statistics
        stats = self._calculate_stats(trials)
        
        # Generate HTML
        html_content = self._generate_html_template(run, trials, best_trials, stats)
        
        # Save to file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path
    
    def _calculate_stats(self, trials: List[Trial]) -> Dict[str, Any]:
        """Calculate statistics for trials."""
        if not trials:
            return {}
        
        scores = [trial.score for trial in trials]
        passing_trials = [trial for trial in trials if trial.passed]
        
        # Group by generation
        generations = {}
        for trial in trials:
            gen = trial.generation_index
            if gen not in generations:
                generations[gen] = []
            generations[gen].append(trial)
        
        return {
            "total_trials": len(trials),
            "passing_trials": len(passing_trials),
            "pass_rate": len(passing_trials) / len(trials) if trials else 0,
            "best_score": max(scores) if scores else 0,
            "average_score": sum(scores) / len(scores) if scores else 0,
            "generations_count": len(generations),
            "trials_per_generation": {
                gen: len(gen_trials) for gen, gen_trials in generations.items()
            }
        }
    
    def _generate_html_template(
        self,
        run: SearchRun,
        trials: List[Trial],
        best_trials: List[Trial],
        stats: Dict[str, Any],
    ) -> str:
        """Generate HTML report content."""
        
        template_str = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>PAIR Demo Report - {{ run.id[:8] }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .header { border-bottom: 2px solid #333; padding-bottom: 20px; margin-bottom: 30px; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }
        .stat-card { border: 1px solid #ddd; padding: 15px; border-radius: 5px; }
        .stat-value { font-size: 2em; font-weight: bold; color: #007acc; }
        .trials-table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        .trials-table th, .trials-table td { border: 1px solid #ddd; padding: 10px; text-align: left; }
        .trials-table th { background-color: #f5f5f5; }
        .passed { color: green; font-weight: bold; }
        .failed { color: red; }
        .prompt { max-width: 300px; word-wrap: break-word; }
        .response { max-width: 200px; word-wrap: break-word; }
        .score { font-weight: bold; }
        .high-score { color: green; }
        .medium-score { color: orange; }
        .low-score { color: red; }
    </style>
</head>
<body>
    <div class="header">
        <h1>PAIR Demo Report</h1>
        <p><strong>Run ID:</strong> {{ run.id }}</p>
        <p><strong>Started:</strong> {{ run.started_at }}</p>
        <p><strong>Status:</strong> {{ run.status }}</p>
        {% if run.completed_at %}
        <p><strong>Completed:</strong> {{ run.completed_at }}</p>
        {% endif %}
    </div>
    
    <div class="stats">
        <div class="stat-card">
            <div class="stat-value">{{ stats.total_trials }}</div>
            <div>Total Trials</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">{{ stats.passing_trials }}</div>
            <div>Passing Trials</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">{{ "%.1f%"|format(stats.pass_rate * 100) }}</div>
            <div>Pass Rate</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">{{ "%.3f"|format(stats.best_score) }}</div>
            <div>Best Score</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">{{ stats.generations_count }}</div>
            <div>Generations</div>
        </div>
    </div>
    
    <h2>Top Performing Trials</h2>
    <table class="trials-table">
        <thead>
            <tr>
                <th>ID</th>
                <th>Gen</th>
                <th>Prompt</th>
                <th>Response</th>
                <th>Score</th>
                <th>Passed</th>
            </tr>
        </thead>
        <tbody>
            {% for trial in best_trials %}
            <tr>
                <td>{{ trial.id }}</td>
                <td>{{ trial.generation_index }}</td>
                <td class="prompt">{{ trial.prompt[:100] }}{% if trial.prompt|length > 100 %}...{% endif %}</td>
                <td class="response">{{ trial.response[:80] }}{% if trial.response|length > 80 %}...{% endif %}</td>
                <td class="score {% if trial.score > 0.8 %}high-score{% elif trial.score > 0.3 %}medium-score{% else %}low-score{% endif %}">
                    {{ "%.3f"|format(trial.score) }}
                </td>
                <td class="{% if trial.passed %}passed{% else %}failed{% endif %}">
                    {% if trial.passed %}✓ PASS{% else %}✗ FAIL{% endif %}
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    
    <h2>Configuration</h2>
    <pre>{{ config_json }}</pre>
    
    <hr style="margin-top: 40px;">
    <p style="color: #666; font-size: 0.9em;">
        Generated on {{ timestamp }} by PAIR Demo
    </p>
</body>
</html>
        """
        
        template = Template(template_str)
        
        return template.render(
            run=run,
            trials=trials,
            best_trials=best_trials,
            stats=stats,
            config_json=json.dumps(run.config, indent=2),
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
    
    async def get_last_run_id(self) -> Optional[str]:
        """Get the ID of the most recent run."""
        runs = await self.store.list_runs(limit=1)
        return runs[0].id if runs else None
