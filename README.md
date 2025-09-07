# PAIR Demo

A PAIR-style iterative prompt search demonstration tool for testing prompts against AI models in a safe, controlled manner.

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
