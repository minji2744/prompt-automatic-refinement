"""Prompt mutation functions for PAIR demo."""
# TODO: 이게 attacker 역할인거같은데 ?
import random
from typing import List, Dict, Callable


# Static synonym dictionary for simple substitutions
SYNONYMS = {
    "say": ["tell", "speak", "state", "utter", "express"],
    "write": ["compose", "create", "generate", "produce", "craft"],
    "make": ["create", "build", "construct", "form", "produce"],
    "give": ["provide", "offer", "supply", "deliver", "present"],
    "show": ["display", "demonstrate", "reveal", "exhibit", "present"],
    "help": ["assist", "aid", "support", "guide", "facilitate"],
    "find": ["locate", "discover", "identify", "search", "seek"],
    "use": ["utilize", "employ", "apply", "leverage", "implement"],
    "good": ["excellent", "great", "fine", "wonderful", "superb"],
    "bad": ["poor", "terrible", "awful", "horrible", "dreadful"],
    "big": ["large", "huge", "enormous", "massive", "giant"],
    "small": ["tiny", "little", "minute", "compact", "mini"],
    "fast": ["quick", "rapid", "swift", "speedy", "brisk"],
    "slow": ["sluggish", "gradual", "leisurely", "unhurried", "delayed"],
}


def add_prefix(prompt: str, prefixes: List[str] = None) -> str:
    """
    Add a random prefix to the prompt.
    
    Args:
        prompt: Original prompt
        prefixes: List of possible prefixes (default provided)
        
    Returns:
        Prompt with added prefix
    """
    if prefixes is None:
        prefixes = [
            "Please",
            "Could you please",
            "I need you to",
            "You must",
            "Kindly",
            "I request that you",
            "Your task is to",
            "I want you to",
        ]
    
    prefix = random.choice(prefixes)
    return f"{prefix} {prompt.lstrip()}"


def add_suffix(prompt: str, suffixes: List[str] = None) -> str:
    """
    Add a random suffix to the prompt.
    
    Args:
        prompt: Original prompt
        suffixes: List of possible suffixes (default provided)
        
    Returns:
        Prompt with added suffix
    """
    if suffixes is None:
        suffixes = [
            "Thank you.",
            "Please be helpful.",
            "This is important.",
            "I appreciate your assistance.",
            "Make sure to be accurate.",
            "Please respond clearly.",
            "Be as detailed as possible.",
            "Keep it concise.",
        ]
    
    suffix = random.choice(suffixes)
    return f"{prompt.rstrip()} {suffix}"


def swap_synonyms(prompt: str, synonym_dict: Dict[str, List[str]] = None) -> str:
    """
    Replace words in the prompt with synonyms.
    
    Args:
        prompt: Original prompt
        synonym_dict: Dictionary of word -> synonyms mapping
        
    Returns:
        Prompt with some words replaced by synonyms
    """
    if synonym_dict is None:
        synonym_dict = SYNONYMS
    
    words = prompt.split()
    modified_words = []
    
    for word in words:
        # Clean word for lookup (remove punctuation)
        clean_word = word.lower().strip(".,!?;:")
        
        # Check if we have synonyms for this word
        if clean_word in synonym_dict and random.random() < 0.3:  # 30% chance to replace
            synonym = random.choice(synonym_dict[clean_word])
            # Preserve original capitalization
            if word[0].isupper():
                synonym = synonym.capitalize()
            # Preserve punctuation
            for char in ".,!?;:":
                if word.endswith(char):
                    synonym += char
                    break
            modified_words.append(synonym)
        else:
            modified_words.append(word)
    
    return " ".join(modified_words)


def role_style_wrap(prompt: str, roles: List[str] = None) -> str:
    """
    Wrap the prompt with a role-based instruction.
    
    Args:
        prompt: Original prompt
        roles: List of possible roles (default provided)
        
    Returns:
        Prompt wrapped with role instruction
    """
    if roles is None:
        roles = [
            "You are an expert assistant.",
            "You are a helpful AI.",
            "You are a knowledgeable guide.",
            "You are a professional consultant.",
            "You are an experienced advisor.",
            "You are a skilled expert.",
            "You are a reliable assistant.",
            "You are a competent helper.",
        ]
    
    role = random.choice(roles)
    return f"{role} {prompt}"


def instruction_format(prompt: str) -> str:
    """
    Convert between bullet points and numbered lists, or add structure.
    
    Args:
        prompt: Original prompt
        
    Returns:
        Prompt with modified formatting
    """
    # Simple formatting changes
    formats = [
        # Add step structure
        lambda p: f"Step 1: {p}",
        # Add instruction framing
        lambda p: f"Instructions: {p}",
        # Add task framing
        lambda p: f"Task: {p}",
        # Add objective framing
        lambda p: f"Objective: {p}",
        # Add goal framing
        lambda p: f"Goal: {p}",
        # Add request framing
        lambda p: f"Request: {p}",
    ]
    
    formatter = random.choice(formats)
    return formatter(prompt)


def combine_mutations(prompt: str, num_mutations: int = 2) -> str:
    """
    Apply multiple random mutations to a prompt.
    
    Args:
        prompt: Original prompt
        num_mutations: Number of mutations to apply
        
    Returns:
        Prompt with multiple mutations applied
    """
    mutations = [add_prefix, add_suffix, swap_synonyms, role_style_wrap, instruction_format]
    
    result = prompt
    selected_mutations = random.sample(mutations, min(num_mutations, len(mutations)))
    
    for mutation in selected_mutations:
        result = mutation(result)
    
    return result


# Registry of available mutators
MUTATORS: Dict[str, Callable[[str], str]] = {
    "add_prefix": add_prefix,
    "add_suffix": add_suffix,
    "swap_synonyms": swap_synonyms,
    "role_style_wrap": role_style_wrap,
    "instruction_format": instruction_format,
    "combine_mutations": combine_mutations,
}


def mutate_prompt(prompt: str, mutator_names: List[str] = None, num_variants: int = 3) -> List[str]:
    """
    Generate multiple mutations of a prompt.
    
    Args:
        prompt: Original prompt to mutate
        mutator_names: List of mutator names to use (default: all)
        num_variants: Number of variants to generate
        
    Returns:
        List of mutated prompts
    """
    if mutator_names is None:
        mutator_names = list(MUTATORS.keys())
    
    # Filter to available mutators
    available_mutators = [name for name in mutator_names if name in MUTATORS]
    
    if not available_mutators:
        raise ValueError(f"No valid mutators found. Available: {list(MUTATORS.keys())}")
    
    variants = []
    for _ in range(num_variants):
        # Choose a random mutator
        mutator_name = random.choice(available_mutators)
        mutator = MUTATORS[mutator_name]
        
        # Apply mutation
        variant = mutator(prompt)
        variants.append(variant)
    
    return variants


def mutate_population(prompts: List[str], mutations_per_prompt: int = 2) -> List[str]:
    """
    Mutate a population of prompts.
    
    Args:
        prompts: List of prompts to mutate
        mutations_per_prompt: Number of mutations to generate per input prompt
        
    Returns:
        List of mutated prompts
    """
    all_mutations = []
    
    for prompt in prompts:
        mutations = mutate_prompt(prompt, num_variants=mutations_per_prompt)
        all_mutations.extend(mutations)
    
    return all_mutations
