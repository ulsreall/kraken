```
 ██╗  ██╗██████╗  █████╗ ██╗  ██╗███████╗███╗   ██╗
 ██║ ██╔╝██╔══██╗██╔══██╗██║ ██╔╝██╔════╝████╗  ██║
 █████╔╝ ██████╔╝████████║█████╔╝ █████╗  ██╔██╗ ██║
 ██╔═██╗ ██╔══██╗██╔══██║██╔═██╗ ██╔══╝  ██║╚██╗██║
 ██║  ██╗██║  ██║██║  ██║██║  ██╗███████╗██║ ╚████║
 ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═══╝
```

# 🐙 KRAKEN — Codebase Knowledge Graph Platform

> Extract architecture, dependencies, and knowledge from codebases using 10 specialized AI analysis agents.

**Powered by MiMo 100T | 76M+ tokens/day processing capacity**

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    KRAKEN Platform                           │
│                                                             │
│  ┌──────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │  CLI     │───▶│ Orchestrator │───▶│ Web Dashboard    │  │
│  │ (click)  │    │              │    │ (Flask:8082)     │  │
│  └──────────┘    └──────┬───────┘    └──────────────────┘  │
│                         │                                    │
│         ┌───────────────┼───────────────┐                   │
│         ▼               ▼               ▼                   │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐          │
│  │ Token       │ │ Agent       │ │ Knowledge   │          │
│  │ Tracker     │ │ Registry    │ │ Graph       │          │
│  └─────────────┘ └──────┬──────┘ └─────────────┘          │
│                         │                                    │
│    ┌────┬────┬────┬────┼────┬────┬────┬────┬────┐         │
│    ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼         │
│   [DM] [AE] [ASA][DFT][CGB][KS] [CIA][TDT][OG] [CRL]     │
│                                                             │
│   DM  = Dependency Mapper       (8M tokens/day)             │
│   AE  = Architecture Extractor  (10M tokens/day)            │
│   ASA = API Surface Analyzer    (7M tokens/day)             │
│   DFT = Data Flow Tracer        (9M tokens/day)             │
│   CGB = Call Graph Builder      (8M tokens/day)             │
│   KS  = Knowledge Summarizer    (10M tokens/day)            │
│   CIA = Change Impact Analyzer  (7M tokens/day)             │
│   TDT = Tech Debt Tracker       (6M tokens/day)             │
│   OG  = Onboarding Generator    (7M tokens/day)             │
│   CRL = Cross-Repo Linker       (8M tokens/day)             │
│                                                             │
│              Total: 76M+ tokens/day                         │
└─────────────────────────────────────────────────────────────┘
```

---

## Token Processing Capacity

| Agent | Daily Tokens | Capability |
|-------|-------------|------------|
| Dependency Mapper | 8M | Import graphs, circular deps, version conflicts |
| Architecture Extractor | 10M | Module structure, layer detection, pattern recognition |
| API Surface Analyzer | 7M | Public API catalog, endpoint mapping, schema extraction |
| Data Flow Tracer | 9M | Variable flow, taint analysis, data lineage |
| Call Graph Builder | 8M | Function call chains, entry points, dead code |
| Knowledge Summarizer | 10M | Natural language summaries of modules/classes |
| Change Impact Analyzer | 7M | Blast radius, affected modules, risk scoring |
| Tech Debt Tracker | 6M | TODO/FIXME catalog, debt scoring, prioritization |
| Onboarding Generator | 7M | Developer guides, architecture docs, quickstart |
| Cross-Repo Linker | 8M | Multi-repo dependencies, shared libraries |
| **Total** | **76M+/day** | |

---

## Installation

```bash
# Clone the repository
git clone https://github.com/nousresearch/kraken.git
cd kraken

# Install dependencies
pip install -r requirements.txt

# Copy environment config
cp .env.example .env
```

---

## Usage

### CLI Commands

```bash
# Analyze a codebase
python cli.py analyze /path/to/project

# Analyze with specific agents
python cli.py analyze /path/to/project --agents dependency_mapper --agents architecture_extractor

# Output as JSON
python cli.py analyze . --output json

# Launch web dashboard
python cli.py dashboard --port 8082

# List all agents
python cli.py agents

# View token statistics
python cli.py stats
```

### Web Dashboard

```bash
python cli.py dashboard
# Open http://localhost:8082
```

---

## Agents

### 1. Dependency Mapper
Maps import graphs, detects circular dependencies, identifies version conflicts, and classifies external vs internal dependencies.

### 2. Architecture Extractor
Analyzes module structure, detects architectural layers (presentation, business, data), identifies design patterns (Singleton, Factory, Observer, etc.).

### 3. API Surface Analyzer
Catalogs public APIs, discovers HTTP endpoints across frameworks (Flask, FastAPI, Express, Django), extracts schemas, detects auth patterns.

### 4. Data Flow Tracer
Traces variable flow, performs taint analysis (source-to-sink), identifies sanitization gaps, maps data transformation chains.

### 5. Call Graph Builder
Builds function call graphs, identifies entry points, detects dead code and recursive calls, analyzes call complexity.

### 6. Knowledge Summarizer
Generates natural language summaries of modules and classes, assesses documentation quality, identifies knowledge gaps.

### 7. Change Impact Analyzer
Calculates blast radius of changes, detects code hotspots, identifies risk zones, finds test coverage gaps.

### 8. Tech Debt Tracker
Catalogs TODO/FIXME/HACK markers, detects code smells (bare excepts, mutable defaults, magic numbers), scores debt severity.

### 9. Onboarding Generator
Creates developer onboarding guides, architecture documentation, quickstart guides, and module navigation maps.

### 10. Cross-Repo Linker
Analyzes multi-repo dependencies, detects shared libraries, maps version specifications, identifies monorepo structures.

---

## Project Structure

```
kraken/
├── cli.py              # Click CLI with rich output
├── core/
│   ├── config.py       # Configuration management
│   ├── models.py       # Data models (DependencyGraph, ModuleInfo, etc.)
│   ├── orchestrator.py # Agent orchestration and scheduling
│   └── token_tracker.py # Token consumption tracking
├── agents/
│   ├── dependency_mapper.py
│   ├── architecture_extractor.py
│   ├── api_surface_analyzer.py
│   ├── data_flow_tracer.py
│   ├── call_graph_builder.py
│   ├── knowledge_summarizer.py
│   ├── change_impact_analyzer.py
│   ├── tech_debt_tracker.py
│   ├── onboarding_generator.py
│   └── cross_repo_linker.py
├── web/
│   ├── app.py          # Flask web dashboard (port 8082)
│   ├── templates/      # 6 HTML templates
│   └── static/         # CSS + JS
└── docs/
    └── architecture.md # Architecture documentation
```

---

## License

MIT © Nous Research
