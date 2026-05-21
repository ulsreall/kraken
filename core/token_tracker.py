"""KRAKEN Token Tracking System"""
import time
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime, timedelta


@dataclass
class TokenUsage:
    """Token usage record for a single operation."""
    agent_name: str
    tokens: int
    operation: str = "analyze"
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    duration_ms: float = 0.0


class TokenTracker:
    """Tracks token consumption across all KRAKEN agents.

    Estimated daily capacity: 76M+ tokens/day with MiMo 100T
    Per-agent estimates:
      - Dependency Mapper: ~8M/day
      - Architecture Extractor: ~10M/day
      - API Surface Analyzer: ~7M/day
      - Data Flow Tracer: ~9M/day
      - Call Graph Builder: ~8M/day
      - Knowledge Summarizer: ~10M/day
      - Change Impact Analyzer: ~7M/day
      - Tech Debt Tracker: ~6M/day
      - Onboarding Generator: ~7M/day
      - Cross-Repo Linker: ~8M/day
    """

    AGENT_DAILY_ESTIMATES = {
        "dependency_mapper": 8_000_000,
        "architecture_extractor": 10_000_000,
        "api_surface_analyzer": 7_000_000,
        "data_flow_tracer": 9_000_000,
        "call_graph_builder": 8_000_000,
        "knowledge_summarizer": 10_000_000,
        "change_impact_analyzer": 7_000_000,
        "tech_debt_tracker": 6_000_000,
        "onboarding_generator": 7_000_000,
        "cross_repo_linker": 8_000_000,
    }

    def __init__(self):
        self.usage_history: list[TokenUsage] = []
        self._session_start = time.time()
        self._session_tokens = 0

    def track(self, agent_name: str, tokens: int, operation: str = "analyze", duration_ms: float = 0.0):
        """Record token usage for an agent operation."""
        usage = TokenUsage(
            agent_name=agent_name,
            tokens=tokens,
            operation=operation,
            duration_ms=duration_ms,
        )
        self.usage_history.append(usage)
        self._session_tokens += tokens

    def get_session_total(self) -> int:
        """Get total tokens used in this session."""
        return self._session_tokens

    def get_agent_totals(self) -> dict[str, int]:
        """Get token totals per agent."""
        totals: dict[str, int] = {}
        for usage in self.usage_history:
            totals[usage.agent_name] = totals.get(usage.agent_name, 0) + usage.tokens
        return totals

    def get_daily_capacity(self) -> int:
        """Get total estimated daily token capacity."""
        return sum(self.AGENT_DAILY_ESTIMATES.values())

    def get_stats(self) -> dict:
        """Get comprehensive token usage statistics."""
        agent_totals = self.get_agent_totals()
        session_duration = time.time() - self._session_start
        return {
            "session_tokens": self._session_tokens,
            "session_duration_seconds": round(session_duration, 2),
            "daily_capacity": self.get_daily_capacity(),
            "agent_totals": agent_totals,
            "operations_count": len(self.usage_history),
            "tokens_per_minute": round(self._session_tokens / max(session_duration / 60, 0.01), 0),
            "daily_estimates": self.AGENT_DAILY_ESTIMATES,
        }

    def estimate_tokens(self, text: str) -> int:
        """Estimate token count for text (rough: ~4 chars per token)."""
        return max(1, len(text) // 4)
