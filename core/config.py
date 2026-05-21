"""KRAKEN Configuration Management"""
import os
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class Config:
    """Central configuration for KRAKEN platform."""
    host: str = "0.0.0.0"
    port: int = 8082
    debug: bool = False
    log_level: str = "INFO"
    max_workers: int = 4
    analysis_timeout: int = 300
    supported_extensions: list = field(default_factory=lambda: [
        ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rs", ".rb", ".cpp", ".c", ".h"
    ])
    ignore_patterns: list = field(default_factory=lambda: [
        "node_modules", "__pycache__", ".git", "venv", ".venv", "dist", "build", "vendor"
    ])
    mimo_api_key: Optional[str] = None
    mimo_model: str = "mimo-100t"

    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables."""
        return cls(
            host=os.getenv("KRAKEN_HOST", "0.0.0.0"),
            port=int(os.getenv("KRAKEN_PORT", "8082")),
            debug=os.getenv("KRAKEN_DEBUG", "false").lower() == "true",
            log_level=os.getenv("KRAKEN_LOG_LEVEL", "INFO"),
            mimo_api_key=os.getenv("MIMO_API_KEY"),
            mimo_model=os.getenv("MIMO_MODEL", "mimo-100t"),
        )
