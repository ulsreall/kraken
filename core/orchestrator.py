"""KRAKEN Orchestrator - Coordinates all analysis agents"""
import asyncio
import time
import os
import logging
from typing import Optional
from .config import Config
from .models import AnalysisResult, AgentResult
from .token_tracker import TokenTracker

logger = logging.getLogger(__name__)


class Orchestrator:
    """Orchestrates all KRAKEN analysis agents.

    Manages agent lifecycle, dependency-aware scheduling,
    and result aggregation.
    """

    AGENT_PRIORITY = [
        "dependency_mapper",
        "architecture_extractor",
        "api_surface_analyzer",
        "data_flow_tracer",
        "call_graph_builder",
        "knowledge_summarizer",
        "change_impact_analyzer",
        "tech_debt_tracker",
        "onboarding_generator",
        "cross_repo_linker",
    ]

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.token_tracker = TokenTracker()
        self.agents = {}
        self._load_agents()

    def _load_agents(self):
        """Dynamically load all analysis agents."""
        from agents.dependency_mapper import DependencyMapper
        from agents.architecture_extractor import ArchitectureExtractor
        from agents.api_surface_analyzer import APISurfaceAnalyzer
        from agents.data_flow_tracer import DataFlowTracer
        from agents.call_graph_builder import CallGraphBuilder
        from agents.knowledge_summarizer import KnowledgeSummarizer
        from agents.change_impact_analyzer import ChangeImpactAnalyzer
        from agents.tech_debt_tracker import TechDebtTracker
        from agents.onboarding_generator import OnboardingGenerator
        from agents.cross_repo_linker import CrossRepoLinker

        agent_classes = {
            "dependency_mapper": DependencyMapper,
            "architecture_extractor": ArchitectureExtractor,
            "api_surface_analyzer": APISurfaceAnalyzer,
            "data_flow_tracer": DataFlowTracer,
            "call_graph_builder": CallGraphBuilder,
            "knowledge_summarizer": KnowledgeSummarizer,
            "change_impact_analyzer": ChangeImpactAnalyzer,
            "tech_debt_tracker": TechDebtTracker,
            "onboarding_generator": OnboardingGenerator,
            "cross_repo_linker": CrossRepoLinker,
        }
        for name, cls in agent_classes.items():
            self.agents[name] = cls()
            logger.info(f"Loaded agent: {name}")

    def _collect_files(self, path: str) -> dict[str, str]:
        """Collect all source files from a directory."""
        files = {}
        for root, dirs, filenames in os.walk(path):
            dirs[:] = [d for d in dirs if d not in self.config.ignore_patterns]
            for fname in filenames:
                ext = os.path.splitext(fname)[1]
                if ext in self.config.supported_extensions:
                    fpath = os.path.join(root, fname)
                    try:
                        with open(fpath, 'r', errors='ignore') as f:
                            files[fpath] = f.read()
                    except Exception:
                        pass
        return files

    async def analyze_project(self, path: str, agents: Optional[list] = None) -> AnalysisResult:
        """Run full analysis on a project directory."""
        start_time = time.time()
        project_name = os.path.basename(os.path.abspath(path))
        files = self._collect_files(path)

        if not files:
            logger.warning(f"No source files found in {path}")
            return AnalysisResult(project_name=project_name, project_path=path)

        combined_code = "\n".join(files.values())
        context = {
            "project_path": path,
            "project_name": project_name,
            "files": files,
            "file_count": len(files),
            "total_lines": sum(code.count('\n') for code in files.values()),
        }

        agent_names = agents or list(self.agents.keys())
        results = {}

        for agent_name in agent_names:
            if agent_name not in self.agents:
                continue
            agent = self.agents[agent_name]
            agent_start = time.time()
            try:
                result = await asyncio.wait_for(
                    agent.analyze(combined_code, context),
                    timeout=self.config.analysis_timeout,
                )
                duration = (time.time() - agent_start) * 1000
                tokens = self.token_tracker.estimate_tokens(combined_code)
                self.token_tracker.track(agent_name, tokens, duration_ms=duration)
                results[agent_name] = AgentResult(
                    agent_name=agent_name,
                    status="success",
                    data=result,
                    tokens_used=tokens,
                    duration_ms=duration,
                )
                logger.info(f"Agent {agent_name} completed in {duration:.0f}ms")
            except asyncio.TimeoutError:
                results[agent_name] = AgentResult(
                    agent_name=agent_name, status="error", error="Timeout"
                )
            except Exception as e:
                results[agent_name] = AgentResult(
                    agent_name=agent_name, status="error", error=str(e)
                )

        total_duration = (time.time() - start_time) * 1000
        return AnalysisResult(
            project_name=project_name,
            project_path=path,
            agent_results=results,
            total_tokens=self.token_tracker.get_session_total(),
            total_duration_ms=total_duration,
        )
