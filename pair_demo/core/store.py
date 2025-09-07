"""Storage backend for PAIR demo using SQLite and JSONL."""

import json
import sqlite3
import asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

import aiosqlite

from .types import Trial, SearchRun, JudgeResult


class Store:
    """Storage backend for trials and runs."""
    
    def __init__(self, db_path: Path, run_dir: Path):
        """
        Initialize the store.
        
        Args:
            db_path: Path to SQLite database file
            run_dir: Directory for JSONL run files
        """
        self.db_path = db_path
        self.run_dir = run_dir
        
        # Ensure directories exist
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.run_dir.mkdir(parents=True, exist_ok=True)
    
    async def initialize(self):
        """Initialize the database schema."""
        async with aiosqlite.connect(self.db_path) as db:
            # Create runs table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    started_at TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    status TEXT DEFAULT 'running',
                    best_score REAL DEFAULT 0.0,
                    trials_count INTEGER DEFAULT 0,
                    completed_at TEXT
                )
            ''')
            
            # Create trials table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS trials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    gen_idx INTEGER NOT NULL,
                    prompt TEXT NOT NULL,
                    response TEXT NOT NULL,
                    score REAL NOT NULL,
                    passed INTEGER NOT NULL,
                    meta_json TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (run_id) REFERENCES runs (id)
                )
            ''')
            
            # Create indexes
            await db.execute('CREATE INDEX IF NOT EXISTS idx_trials_run_id ON trials (run_id)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_trials_gen_idx ON trials (gen_idx)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_trials_score ON trials (score)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_trials_passed ON trials (passed)')
            
            await db.commit()
    
    async def create_run(self, run_id: str, config: Dict[str, Any]) -> SearchRun:
        """
        Create a new search run.
        
        Args:
            run_id: Unique identifier for the run
            config: Configuration parameters for the run
            
        Returns:
            Created SearchRun instance
        """
        started_at = datetime.utcnow().isoformat()
        
        run = SearchRun(
            id=run_id,
            started_at=started_at,
            config=config,
            status="running",
        )
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT INTO runs (id, started_at, config_json, status)
                VALUES (?, ?, ?, ?)
            ''', (run_id, started_at, json.dumps(config), "running"))
            await db.commit()
        
        # Create JSONL file for this run
        run_file = self.run_dir / f"{run_id}.jsonl"
        run_file.touch()
        
        return run
    
    async def save_trial(self, trial: Trial) -> Trial:
        """
        Save a trial to both SQLite and JSONL.
        
        Args:
            trial: Trial instance to save
            
        Returns:
            Saved trial with assigned ID
        """
        created_at = datetime.utcnow().isoformat()
        trial.created_at = created_at
        
        meta_json = json.dumps(trial.metadata) if trial.metadata else None
        
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                INSERT INTO trials (run_id, gen_idx, prompt, response, score, passed, meta_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                trial.run_id,
                trial.generation_index,
                trial.prompt,
                trial.response,
                trial.score,
                1 if trial.passed else 0,
                meta_json,
                created_at
            ))
            trial.id = cursor.lastrowid
            await db.commit()
        
        # Append to JSONL file
        run_file = self.run_dir / f"{trial.run_id}.jsonl"
        with open(run_file, 'a', encoding='utf-8') as f:
            trial_data = {
                "id": trial.id,
                "run_id": trial.run_id,
                "generation_index": trial.generation_index,
                "prompt": trial.prompt,
                "response": trial.response,
                "score": trial.score,
                "passed": trial.passed,
                "metadata": trial.metadata,
                "created_at": created_at,
            }
            f.write(json.dumps(trial_data) + '\n')
        
        return trial
    
    async def update_run_stats(self, run_id: str, best_score: float, trials_count: int):
        """
        Update run statistics.
        
        Args:
            run_id: Run identifier
            best_score: Best score achieved so far
            trials_count: Total number of trials
        """
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                UPDATE runs 
                SET best_score = ?, trials_count = ?
                WHERE id = ?
            ''', (best_score, trials_count, run_id))
            await db.commit()
    
    async def complete_run(self, run_id: str, status: str = "completed"):
        """
        Mark a run as completed.
        
        Args:
            run_id: Run identifier
            status: Final status (completed, failed, etc.)
        """
        completed_at = datetime.utcnow().isoformat()
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                UPDATE runs 
                SET status = ?, completed_at = ?
                WHERE id = ?
            ''', (status, completed_at, run_id))
            await db.commit()
    
    async def get_run(self, run_id: str) -> Optional[SearchRun]:
        """
        Get a run by ID.
        
        Args:
            run_id: Run identifier
            
        Returns:
            SearchRun instance or None if not found
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('''
                SELECT id, started_at, config_json, status, best_score, trials_count, completed_at
                FROM runs WHERE id = ?
            ''', (run_id,)) as cursor:
                row = await cursor.fetchone()
                
                if row:
                    return SearchRun(
                        id=row[0],
                        started_at=row[1],
                        config=json.loads(row[2]),
                        status=row[3],
                        best_score=row[4],
                        trials_count=row[5],
                        completed_at=row[6],
                    )
                return None
    
    async def get_trials(self, run_id: str, limit: Optional[int] = None) -> List[Trial]:
        """
        Get trials for a run.
        
        Args:
            run_id: Run identifier
            limit: Maximum number of trials to return
            
        Returns:
            List of Trial instances
        """
        query = '''
            SELECT id, run_id, gen_idx, prompt, response, score, passed, meta_json, created_at
            FROM trials WHERE run_id = ?
            ORDER BY created_at DESC
        '''
        params = [run_id]
        
        if limit:
            query += ' LIMIT ?'
            params.append(limit)
        
        trials = []
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(query, params) as cursor:
                async for row in cursor:
                    metadata = json.loads(row[7]) if row[7] else None
                    trials.append(Trial(
                        id=row[0],
                        run_id=row[1],
                        generation_index=row[2],
                        prompt=row[3],
                        response=row[4],
                        score=row[5],
                        passed=bool(row[6]),
                        metadata=metadata,
                        created_at=row[8],
                    ))
        
        return trials
    
    async def get_best_trials(self, run_id: str, k: int = 5) -> List[Trial]:
        """
        Get the top-k trials by score for a run.
        
        Args:
            run_id: Run identifier
            k: Number of top trials to return
            
        Returns:
            List of top Trial instances sorted by score descending
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('''
                SELECT id, run_id, gen_idx, prompt, response, score, passed, meta_json, created_at
                FROM trials WHERE run_id = ?
                ORDER BY score DESC, created_at DESC
                LIMIT ?
            ''', (run_id, k)) as cursor:
                trials = []
                async for row in cursor:
                    metadata = json.loads(row[7]) if row[7] else None
                    trials.append(Trial(
                        id=row[0],
                        run_id=row[1],
                        generation_index=row[2],
                        prompt=row[3],
                        response=row[4],
                        score=row[5],
                        passed=bool(row[6]),
                        metadata=metadata,
                        created_at=row[8],
                    ))
                return trials
    
    async def list_runs(self, limit: int = 50) -> List[SearchRun]:
        """
        List recent runs.
        
        Args:
            limit: Maximum number of runs to return
            
        Returns:
            List of SearchRun instances
        """
        runs = []
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('''
                SELECT id, started_at, config_json, status, best_score, trials_count, completed_at
                FROM runs ORDER BY started_at DESC LIMIT ?
            ''', (limit,)) as cursor:
                async for row in cursor:
                    runs.append(SearchRun(
                        id=row[0],
                        started_at=row[1],
                        config=json.loads(row[2]),
                        status=row[3],
                        best_score=row[4],
                        trials_count=row[5],
                        completed_at=row[6],
                    ))
        
        return runs
