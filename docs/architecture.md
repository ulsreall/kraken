# KRAKEN Architecture Documentation

## System Overview

KRAKEN is a Codebase Knowledge Graph Platform that uses 10 specialized AI agents to extract and map code architecture, dependencies, and institutional knowledge from software projects.

## Core Components

### 1. Orchestrator (`core/orchestrator.py`)
The central coordinator that manages agent lifecycle, handles dependency-aware scheduling, and aggregates results.

**Key responsibilities:**
- File collection and filtering
- Agent loading and initialization
- Async execution with timeout management
- Result aggregation and token tracking

### 2. Token Tracker (`core/token_tracker.py`)
Monitors token consumption across all agents with per-agent granularity.

**Features:**
- Session-level tracking
- Per-agent daily capacity estimates
- Tokens-per-minute rate calculation
- Historical usage records

### 3. Models (`core/models.py`)
Data models representing all analysis artifacts:
- `DependencyGraph` - Nodes, edges, circular dependencies
- `ModuleInfo` - Module metadata, complexity, exports
- `TechDebtItem` - Debt markers with severity
- `ChangeImpact` - Blast radius and risk scoring
- `APIEndpoint` - Discovered HTTP endpoints

### 4. Config (`core/config.py`)
Centralized configuration with environment variable support.

## Agent Architecture

All agents implement the same interface:

```python
async def analyze(code: str, context: dict) -> dict
```

Where:
- `code` - Combined source code from all files
- `context` - Metadata including `files` dict, `project_path`, `file_count`
- Returns - Agent-specific analysis results as a dictionary

### Agent Pipeline

```
Source Files → File Collection → Agent Selection → Parallel Execution → Result Aggregation
                                                  ↓
                                            Token Tracking
```

## Data Flow

1. **Input**: Project directory path
2. **Collection**: Walk directory tree, filter by extension, read files
3. **Analysis**: Each agent receives combined code + file context
4. **Aggregation**: Results merged into `AnalysisResult`
5. **Output**: JSON, table, or web dashboard visualization

## Web Dashboard

Built with Flask on port 8082:
- Dark theme with professional SaaS aesthetic
- Real-time token usage visualization
- Agent performance metrics
- Knowledge graph visualization
- Recent analysis history

## Token Economics

| Component | Daily Estimate |
|-----------|---------------|
| 10 Analysis Agents | 76M tokens |
| Web Dashboard | Minimal (UI only) |
| CLI | Minimal (commands only) |
| **Total Platform** | **76M+ tokens/day** |

## Security Considerations

- No code is sent to external services (all analysis is local)
- File access is read-only
- Path traversal protection via ignore patterns
- Timeout limits prevent runaway analysis

## Extension Points

### Adding a New Agent

1. Create `agents/new_agent.py`
2. Implement `async def analyze(code, context) -> dict`
3. Add to `agents/__init__.py`
4. Register in `core/orchestrator.py`
5. Update token estimates in `core/token_tracker.py`

### Custom Analysis Pipelines

```python
from core.orchestrator import Orchestrator

orchestrator = Orchestrator()
result = await orchestrator.analyze_project(
    path="/path/to/project",
    agents=["dependency_mapper", "architecture_extractor"]
)
```
