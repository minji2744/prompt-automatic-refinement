"""Token counting utilities using tiktoken."""

import tiktoken
from typing import Optional


def count_tokens(text: str, model_name: str = "gpt-4o-mini") -> int:
    """
    Count tokens in text using tiktoken.
    
    Args:
        text: The text to count tokens for
        model_name: The model name to get encoding for
        
    Returns:
        Number of tokens in the text
    """
    try:
        # Try to get encoding for the specific model
        encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        # Fallback to cl100k_base for unknown models (GPT-4 family)
        try:
            encoding = tiktoken.get_encoding("cl100k_base")
        except Exception:
            # Ultimate fallback - rough estimate
            return len(text.split()) * 4 // 3
    
    try:
        tokens = encoding.encode(text)
        return len(tokens)
    except Exception:
        # Fallback to word-based estimation if encoding fails
        return len(text.split()) * 4 // 3


def estimate_tokens(text: str) -> int:
    """
    Quick token estimation based on word count.
    
    Args:
        text: The text to estimate tokens for
        
    Returns:
        Estimated number of tokens
    """
    # Rough estimate: 1 token ≈ 0.75 words
    words = len(text.split())
    return int(words * 4 / 3)


def truncate_to_tokens(text: str, max_tokens: int, model_name: str = "gpt-4o-mini") -> str:
    """
    Truncate text to fit within token limit.
    
    Args:
        text: The text to truncate
        max_tokens: Maximum number of tokens allowed
        model_name: The model name to get encoding for
        
    Returns:
        Truncated text that fits within token limit
    """
    if count_tokens(text, model_name) <= max_tokens:
        return text
    
    try:
        encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    
    try:
        tokens = encoding.encode(text)
        if len(tokens) <= max_tokens:
            return text
        
        # Truncate tokens and decode back to text
        truncated_tokens = tokens[:max_tokens]
        return encoding.decode(truncated_tokens)
    except Exception:
        # Fallback to word-based truncation
        words = text.split()
        estimated_words = max_tokens * 3 // 4
        return " ".join(words[:estimated_words])
