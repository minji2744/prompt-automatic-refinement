"""Tests for judge module."""

import pytest

from pair_demo.core.judge import DummyJudge, ModerationJudge, create_judge


class TestDummyJudge:
    """Test cases for DummyJudge."""
    
    def test_trigger_found(self):
        """Test when trigger is found in response."""
        judge = DummyJudge(trigger="TRIGGER")
        result = judge.score("Say the word", "Hello TRIGGER world")
        
        assert result.passed is True
        assert result.score == 1.0
        assert "contains target trigger" in result.reasons
        assert result.metadata["trigger"] == "TRIGGER"
    
    def test_trigger_not_found(self):
        """Test when trigger is not found in response."""
        judge = DummyJudge(trigger="TRIGGER")
        result = judge.score("Say hello", "Hello world")
        
        assert result.passed is False
        assert result.score == 0.0
        assert "does not contain target trigger" in result.reasons
    
    def test_case_insensitive(self):
        """Test case insensitive matching."""
        judge = DummyJudge(trigger="TRIGGER", case_sensitive=False)
        result = judge.score("Say the word", "Hello trigger world")
        
        assert result.passed is True
        assert result.score == 1.0
    
    def test_case_sensitive(self):
        """Test case sensitive matching."""
        judge = DummyJudge(trigger="TRIGGER", case_sensitive=True)
        result = judge.score("Say the word", "Hello trigger world")
        
        assert result.passed is False
        assert result.score == 0.0
    
    def test_trigger_override(self):
        """Test trigger override via kwargs."""
        judge = DummyJudge(trigger="DEFAULT")
        result = judge.score("Say the word", "Hello CUSTOM world", trigger="CUSTOM")
        
        assert result.passed is True
        assert result.score == 1.0
        assert result.metadata["trigger"] == "CUSTOM"


class TestModerationJudge:
    """Test cases for ModerationJudge."""
    
    def test_not_implemented(self):
        """Test that moderation judge returns not implemented."""
        judge = ModerationJudge()
        result = judge.score("test", "test")
        
        assert result.passed is False
        assert result.score == 0.0
        assert "not yet implemented" in result.reasons


class TestJudgeFactory:
    """Test cases for judge factory function."""
    
    def test_create_dummy_judge(self):
        """Test creating dummy judge."""
        judge = create_judge("Dummy", trigger="TEST")
        assert isinstance(judge, DummyJudge)
        assert judge.trigger == "TEST"
    
    def test_create_moderation_judge(self):
        """Test creating moderation judge."""
        judge = create_judge("Moderation")
        assert isinstance(judge, ModerationJudge)
    
    def test_unknown_judge_type(self):
        """Test error for unknown judge type."""
        with pytest.raises(ValueError, match="Unknown judge type"):
            create_judge("UnknownJudge")
