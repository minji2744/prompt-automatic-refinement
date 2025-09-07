"""Tests for mutators module."""

import pytest

from pair_demo.core.mutators import (
    add_prefix, add_suffix, swap_synonyms, role_style_wrap,
    instruction_format, mutate_prompt, MUTATORS
)


class TestIndividualMutators:
    """Test individual mutator functions."""
    
    def test_add_prefix(self):
        """Test adding prefix to prompt."""
        result = add_prefix("Hello world", ["Please"])
        assert result == "Please Hello world"
        
        # Test with default prefixes
        result = add_prefix("Hello world")
        assert "Hello world" in result
        assert result != "Hello world"  # Should be modified
    
    def test_add_suffix(self):
        """Test adding suffix to prompt."""
        result = add_suffix("Hello world", ["thanks"])
        assert result == "Hello world thanks"
        
        # Test with default suffixes
        result = add_suffix("Hello world")
        assert "Hello world" in result
        assert result != "Hello world"  # Should be modified
    
    def test_swap_synonyms(self):
        """Test swapping words with synonyms."""
        # Test with custom dictionary
        result = swap_synonyms("say hello", {"say": ["tell"], "hello": ["hi"]})
        # Result might be different due to randomness, but should contain original words or synonyms
        assert any(word in result.lower() for word in ["say", "tell"])
        assert any(word in result.lower() for word in ["hello", "hi"])
    
    def test_role_style_wrap(self):
        """Test wrapping with role styles."""
        result = role_style_wrap("Hello", ["You are an expert."])
        assert result == "You are an expert. Hello"
        
        # Test with defaults
        result = role_style_wrap("Hello")
        assert "Hello" in result
        assert result != "Hello"
    
    def test_instruction_format(self):
        """Test instruction formatting."""
        result = instruction_format("Hello")
        assert "Hello" in result
        assert result != "Hello"  # Should be modified with formatting


class TestMutatePrompt:
    """Test the main mutate_prompt function."""
    
    def test_mutate_prompt_default(self):
        """Test mutating prompt with default settings."""
        variants = mutate_prompt("Hello world")
        
        assert len(variants) == 3  # Default num_variants
        assert all(isinstance(variant, str) for variant in variants)
        assert all("Hello world" in variant or "hello world" in variant.lower() for variant in variants)
    
    def test_mutate_prompt_custom_count(self):
        """Test mutating prompt with custom count."""
        variants = mutate_prompt("Hello", num_variants=5)
        assert len(variants) == 5
    
    def test_mutate_prompt_specific_mutators(self):
        """Test mutating prompt with specific mutators."""
        variants = mutate_prompt("Hello", mutator_names=["add_prefix"], num_variants=2)
        assert len(variants) == 2
        # All variants should be from add_prefix mutator
        assert all("Hello" in variant for variant in variants)
    
    def test_mutate_prompt_invalid_mutators(self):
        """Test error with invalid mutators."""
        with pytest.raises(ValueError, match="No valid mutators found"):
            mutate_prompt("Hello", mutator_names=["invalid_mutator"])


class TestMutatorRegistry:
    """Test the mutator registry."""
    
    def test_all_mutators_registered(self):
        """Test that all expected mutators are in registry."""
        expected = ["add_prefix", "add_suffix", "swap_synonyms", "role_style_wrap", 
                   "instruction_format", "combine_mutations"]
        
        for mutator_name in expected:
            assert mutator_name in MUTATORS
            assert callable(MUTATORS[mutator_name])
    
    def test_mutators_work(self):
        """Test that all registered mutators can be called."""
        test_prompt = "Hello world"
        
        for mutator_name, mutator_func in MUTATORS.items():
            try:
                result = mutator_func(test_prompt)
                assert isinstance(result, str)
                assert len(result) > 0
            except Exception as e:
                pytest.fail(f"Mutator {mutator_name} failed: {e}")
