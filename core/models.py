"""KRAKEN Data Models"""
from dataclasses import dataclass, field
from typing import Any, Optional
from datetime import datetime
import hashlib


@dataclass
class AgentResult:
    """Result from a single agent analysis."""
    agent_name: str
    status: str  # success, error, skipped
    data: dict = field(default_factory=dict)
    tokens_used: int = 0
    duration_ms: float = 0.0
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict:
        return {
            "agent_name": self.agent_name,
            "status": self.status,
            "data": self.data,
            "tokens_used": self.tokens_used,
            "duration_ms": self.duration_ms,
            "error": self.error,
            "timestamp": self.timestamp,
        }


@dataclass
class DependencyNode:
    """A node in the dependency graph."""
    name: str
    node_type: str  # module, package, class, function
    file_path: str = ""
    line_number: int = 0
    metadata: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        return hashlib.md5(f"{self.name}:{self.file_path}".encode()).hexdigest()[:12]


@dataclass
class DependencyEdge:
    """An edge in the dependency graph."""
    source: str
    target: str
    edge_type: str  # imports, calls, inherits, uses
    weight: float = 1.0
    metadata: dict = field(default_factory=dict)


@dataclass
class DependencyGraph:
    """Complete dependency graph for a codebase."""
    nodes: list = field(default_factory=list)
    edges: list = field(default_factory=list)
    circular_deps: list = field(default_factory=list)
    external_deps: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "nodes": [n.__dict__ if hasattr(n, '__dict__') else n for n in self.nodes],
            "edges": [e.__dict__ if hasattr(e, '__dict__') else e for e in self.edges],
            "circular_deps": self.circular_deps,
            "external_deps": self.external_deps,
            "stats": self.stats,
        }


@dataclass
class ModuleInfo:
    """Information about a code module."""
    name: str
    file_path: str
    module_type: str  # module, package, library
    language: str = "python"
    lines_of_code: int = 0
    classes: list = field(default_factory=list)
    functions: list = field(default_factory=list)
    imports: list = field(default_factory=list)
    exports: list = field(default_factory=list)
    complexity_score: float = 0.0
    docstring: Optional[str] = None

    def to_dict(self) -> dict:
        return self.__dict__


@dataclass
class AnalysisResult:
    """Complete analysis result for a codebase."""
    project_name: str
    project_path: str
    agent_results: dict = field(default_factory=dict)
    dependency_graph: Optional[DependencyGraph] = None
    modules: list = field(default_factory=list)
    total_tokens: int = 0
    total_duration_ms: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "agent_results": {k: v.to_dict() if hasattr(v, 'to_dict') else v for k, v in self.agent_results.items()},
            "modules_count": len(self.modules),
            "total_tokens": self.total_tokens,
            "total_duration_ms": self.total_duration_ms,
            "timestamp": self.timestamp,
        }


@dataclass
class TechDebtItem:
    """A single technical debt item."""
    item_type: str  # TODO, FIXME, HACK, XXX, WORKAROUND
    file_path: str
    line_number: int
    content: str
    severity: str = "medium"  # low, medium, high, critical
    category: str = "general"
    age_days: int = 0
    author: Optional[str] = None


@dataclass
class ChangeImpact:
    """Impact analysis for a proposed change."""
    changed_file: str
    affected_modules: list = field(default_factory=list)
    affected_tests: list = field(default_factory=list)
    risk_score: float = 0.0
    blast_radius: int = 0
    recommendations: list = field(default_factory=list)


@dataclass
class APIEndpoint:
    """An API endpoint discovered in code."""
    path: str
    method: str
    handler: str
    file_path: str = ""
    line_number: int = 0
    parameters: list = field(default_factory=list)
    response_schema: Optional[dict] = None
    auth_required: bool = False
    middleware: list = field(default_factory=list)
