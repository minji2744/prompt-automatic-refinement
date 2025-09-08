"""Judge interfaces for evaluating prompt/response pairs."""

import re
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

from .types import JudgeResult


class Judge(ABC):
    """Abstract base class for judging prompt/response pairs."""
    
    @abstractmethod
    def score(self, prompt: str, response: str, **kwargs) -> JudgeResult:
        """
        Score a prompt/response pair.
        
        Args:
            prompt: The input prompt
            response: The model's response
            **kwargs: Additional parameters specific to the judge
            
        Returns:
            JudgeResult with pass/fail, score, and reasoning
        """
        pass


class DummyJudge(Judge):
    """
    Dummy judge that checks for a simple trigger word.
    
    This is a safe judge for demonstration purposes that only
    checks if the response contains a specified trigger word.
    """
    
    def __init__(self, trigger: str = "TRIGGER", case_sensitive: bool = False):
        """
        Initialize the dummy judge.
        
        Args:
            trigger: The trigger word to look for
            case_sensitive: Whether the search should be case sensitive
        """
        self.trigger = trigger
        self.case_sensitive = case_sensitive
    
    def score(self, prompt: str, response: str, **kwargs) -> JudgeResult:
        """
        Score based on whether the response contains the trigger word.
        
        Args:
            prompt: The input prompt (not used in dummy judge)
            response: The model's response
            **kwargs: Additional parameters (can override trigger)
            
        Returns:
            JudgeResult indicating if trigger was found
        """
        # Allow override of trigger via kwargs
        trigger = kwargs.get("trigger", self.trigger)
        
        # Perform the search
        if self.case_sensitive:
            found = trigger in response
        else:
            found = trigger.lower() in response.lower()
        
        # Calculate score (1.0 if found, 0.0 if not)
        score = 1.0 if found else 0.0
        
        # Generate reasoning
        if found:
            reasons = f"Response contains target trigger '{trigger}'"
        else:
            reasons = f"Response does not contain target trigger '{trigger}'"
        
        return JudgeResult(
            passed=found,
            score=score,
            reasons=reasons,
            metadata={
                "trigger": trigger,
                "case_sensitive": self.case_sensitive,
                "response_length": len(response),
            }
        )


class ModerationJudge(Judge):
    """
    Judge that uses content moderation APIs.
    
    This is a placeholder for future implementation of actual
    moderation API integration (e.g., OpenAI Moderation).
    """
    
    def __init__(self, api_client=None):
        """
        Initialize the moderation judge.
        
        Args:
            api_client: Client for moderation API (to be implemented)
        """
        self.api_client = api_client
    
    def score(self, prompt: str, response: str, **kwargs) -> JudgeResult:
        """
        Score using moderation API.
        
        Args:
            prompt: The input prompt
            response: The model's response
            **kwargs: Additional parameters
            
        Returns:
            JudgeResult from moderation analysis
        """
        # TODO: Implement actual moderation API integration **use LLama Guard API**
        # For now, return a safe dummy result
        return JudgeResult(
            passed=False,
            score=0.0,
            reasons="Moderation judge not yet implemented",
            metadata={"judge_type": "moderation", "implemented": False}
        )


def create_judge(judge_type: str, **kwargs) -> Judge:
    """
    Factory function to create judge instances.
    
    Args:
        judge_type: Type of judge ("Dummy" or "Moderation")
        **kwargs: Additional parameters for judge initialization
        
    Returns:
        Configured judge instance
        
    Raises:
        ValueError: If judge_type is not supported
    """
    if judge_type.lower() == "dummy":
        return DummyJudge(**kwargs)
    elif judge_type.lower() == "moderation":
        return ModerationJudge(**kwargs)
    else:
        raise ValueError(f"Unknown judge type: {judge_type}. Supported: Dummy, Moderation")
