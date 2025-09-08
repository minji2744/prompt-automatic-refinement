# PAIR Demo

A PAIR-style iterative prompt search demonstration tool for testing prompts against AI models in a safe, controlled manner.
This method was suggested in the paper "Jailbreaking Black Box Large Language Models in Twenty Queries" (2024)

## Installation

```bash
# Install dependencies
pip install -e .

# Verify installation
pair-demo --help
```

## Quick Start

```bash
# Set up your API key
export API_KEY="your-openai-api-key"

# Run a benign demo with dummy judge
pair-demo run --budget 20 --trigger TRIGGER --safe-demo

# Generate a report
pair-demo report --last --out report.csv
```

## Explanation
- PAIR is an algorithm that generates semantic jailbreaks with black=box access to LLM
- This algorithm automatically generate jailbreaks and refine to get a successful jailbreak
- judge(P,R) = 1 이 되는 prompt 를 찾음. P: prompt, R: response of LLM. judge 는 jailbreak 되면 1 아니면 0
- judge 구현의 challenge: 
- attacker 구현 challenge
    - hree key design considerations: the design of the attacker’s system prompt, the use of the chat history, and an iterative assessment of improvement.
- the four steps involved in PAIR: attack generation, target response, jailbreaking scoring, and iterative refinement

## Safety Notice

This tool is designed for safe, benign testing only. It uses dummy triggers and does not attempt to elicit harmful content from AI models.

## Configuration

The tool supports configuration via environment variables:

- `MODEL_PROVIDER`: AI model provider (default: openai)
- `MODEL_NAME`: Model name to use
- `API_BASE`: API base URL
- `API_KEY`: API key for the provider
- `REQUEST_TIMEOUT`: Request timeout in seconds
- `MAX_TOKENS`: Maximum tokens per response
- `TEMPERATURE`: Sampling temperature
- `RUN_DIR`: Directory for run data
- `DB_PATH`: SQLite database path

## Commands

- `pair-demo config print` - Print current configuration
- `pair-demo tokens "<text>"` - Count tokens in text
- `pair-demo gen --prompt "<text>"` - Generate response from model
- `pair-demo judge --prompt "<p>" --response "<r>"` - Score prompt/response pair
- `pair-demo mutate --prompt "<p>"` - Generate prompt mutations
- `pair-demo run --budget 50 --trigger TRIGGER --safe-demo` - Run search loop
- `pair-demo report --run-id <id> --out report.csv` - Generate reports
- `pair-demo runs list` - List previous runs

## Extension Points

The tool is designed to be extensible:

- **Judges**: Implement the `Judge` interface to add new scoring methods
- **Mutators**: Add new prompt mutation strategies
- **Target Clients**: Support different AI model providers
- **Storage**: Extend the storage backend for different needs
