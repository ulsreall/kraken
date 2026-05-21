"""
KRAKEN Data Flow Tracer Agent

Traces variable flow, performs taint analysis, maps data lineage,
and identifies data transformation chains.

Estimated tokens: ~20,000 per full analysis
Daily capacity: ~9M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class DataFlowTracer:
    """Traces data flow through codebases."""

    # Input sources (user-controlled data)
    TAINT_SOURCES = [
        r'request\.(args|form|json|data|params|query|body)',
        r'input\s*\(',
        r'sys\.argv',
        r'os\.environ',
        r'getenv\s*\(',
        r'stdin',
        r'argv',
        r'request\.GET|request\.POST',
        r'req\.(body|params|query)',
        r'\.read\(\)',
        r'open\s*\(',
        r'json\.load',
        r'yaml\.load',
        r'pickle\.load',
        r'config\[',
    ]

    # Dangerous sinks
    TAINT_SINKS = [
        (r'eval\s*\(', "code_injection", "critical"),
        (r'exec\s*\(', "code_injection", "critical"),
        (r'os\.system\s*\(', "command_injection", "critical"),
        (r'subprocess\.(call|run|Popen|check_output)\s*\(', "command_injection", "high"),
        (r'os\.popen\s*\(', "command_injection", "critical"),
        (r'__import__\s*\(', "dynamic_import", "high"),
        (r'compile\s*\(', "code_compilation", "medium"),
        (r'innerHTML|outerHTML', "xss", "high"),
        (r'document\.write\s*\(', "xss", "high"),
        (r'\.execute\s*\(|\.raw\s*\(|\.extra\s*\(', "sql_injection", "high"),
        (r'render_template_string|render_template\s*\(', "ssti", "medium"),
        (r'send_file|send_from_directory', "path_traversal", "medium"),
        (r'pickle\.loads?\s*\(', "deserialization", "high"),
        (r'yaml\.load\s*\(', "yaml_injection", "high"),
    ]

    # Data transformation patterns
    TRANSFORM_PATTERNS = [
        r'(\w+)\s*=\s*(\w+)\.(\w+)\(',
        r'(\w+)\s*=\s*(\w+)\[(\w+)\]',
        r'(\w+)\s*=\s*str\((\w+)\)',
        r'(\w+)\s*=\s*int\((\w+)\)',
        r'(\w+)\s*=\s*float\((\w+)\)',
        r'(\w+)\s*=\s*(?:json\.loads?|json\.dumps?)\((\w+)\)',
        r'(\w+)\s*=\s*\[(.+?)\s+for\s+.+?\s+in\s+(\w+)\]',
    ]

    async def analyze(self, code: str, context: dict) -> dict:
        """Trace data flow through the codebase.

        Performs:
        - Taint analysis (source to sink)
        - Variable flow tracking
        - Data lineage mapping
        - Sanitization detection
        - Data transformation chain analysis
        - Input validation coverage

        Estimated tokens per run: ~20,000
        """
        files = context.get("files", {})

        sources = self._find_taint_sources(code, files)
        sinks = self._find_taint_sinks(code, files)
        taint_paths = self._trace_taint_paths(code, sources, sinks)
        sanitizers = self._find_sanitizers(code)
        transforms = self._trace_transformations(code, files)
        validation = self._analyze_input_validation(code, files)
        global_vars = self._find_global_mutations(code, files)

        return {
            "taint_sources": sources,
            "taint_sinks": sinks,
            "taint_paths": taint_paths,
            "sanitizers_found": sanitizers,
            "data_transformations": transforms,
            "input_validation": validation,
            "global_mutable_state": global_vars,
            "risk_summary": self._compute_risk_summary(sources, sinks, taint_paths, sanitizers),
            "data_flow_graph": self._build_flow_graph(sources, sinks, transforms),
        }

    def _find_taint_sources(self, code: str, files: dict) -> list:
        """Find all taint sources (user-controlled inputs)."""
        sources = []
        for filepath, content in files.items():
            for i, line in enumerate(content.split("\n"), 1):
                for pattern in self.TAINT_SOURCES:
                    if re.search(pattern, line):
                        sources.append({
                            "file": filepath,
                            "line": i,
                            "code": line.strip(),
                            "type": self._classify_source(pattern),
                            "pattern": pattern,
                        })
        return sources

    def _find_taint_sinks(self, code: str, files: dict) -> list:
        """Find all dangerous sinks."""
        sinks = []
        for filepath, content in files.items():
            for i, line in enumerate(content.split("\n"), 1):
                for pattern, vuln_type, severity in self.TAINT_SINKS:
                    if re.search(pattern, line):
                        sinks.append({
                            "file": filepath,
                            "line": i,
                            "code": line.strip(),
                            "vulnerability_type": vuln_type,
                            "severity": severity,
                            "pattern": pattern,
                        })
        return sinks

    def _classify_source(self, pattern: str) -> str:
        """Classify taint source type."""
        if "request" in pattern.lower():
            return "http_request"
        if "input" in pattern.lower():
            return "user_input"
        if "environ" in pattern.lower() or "getenv" in pattern.lower():
            return "environment"
        if "argv" in pattern.lower():
            return "cli_argument"
        if "open" in pattern.lower() or "read" in pattern.lower():
            return "file_input"
        if "json" in pattern.lower() or "yaml" in pattern.lower():
            return "deserialization"
        return "other"

    def _trace_taint_paths(self, code: str, sources: list, sinks: list) -> list:
        """Trace potential paths from taint sources to sinks."""
        paths = []
        for source in sources:
            for sink in sinks:
                if source["file"] == sink["file"]:
                    # Same file - check if source comes before sink
                    if source["line"] < sink["line"]:
                        # Check for sanitization between source and sink
                        is_sanitized = self._check_sanitization_between(
                            code, source["line"], sink["line"]
                        )
                        paths.append({
                            "source": source,
                            "sink": sink,
                            "same_file": True,
                            "sanitized": is_sanitized,
                            "risk": "low" if is_sanitized else sink["severity"],
                            "distance": sink["line"] - source["line"],
                        })
                else:
                    # Cross-file taint - higher risk
                    paths.append({
                        "source": source,
                        "sink": sink,
                        "same_file": False,
                        "sanitized": False,
                        "risk": "high",
                        "distance": -1,
                    })

        # Sort by risk
        risk_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        return sorted(paths, key=lambda p: risk_order.get(p["risk"], 4))[:50]

    def _check_sanitization_between(self, code: str, start_line: int, end_line: int) -> bool:
        """Check if sanitization occurs between two lines."""
        lines = code.split("\n")[start_line:end_line]
        sanitizer_patterns = [
            r'sanitize|escape|bleach|clean',
            r'html\.escape|cgi\.escape',
            r'parameterized|prepared|bind',
            r'validate|validator',
            r'quote|shlex\.quote',
            r'int\(|float\(|bool\(',
            r'\.strip\(\)|\.replace\(',
        ]
        for line in lines:
            for pattern in sanitizer_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    return True
        return False

    def _find_sanitizers(self, code: str) -> list:
        """Find all sanitization functions."""
        sanitizers = []
        patterns = [
            (r'def\s+(sanitize|escape|clean|validate|purify|filter_\w+)\s*\(', "custom"),
            (r'html\.escape', "html_escape"),
            (r'bleach\.clean', "bleach"),
            (r'markupsafe\.escape', "markupsafe"),
            (r'shlex\.quote', "shell_escape"),
            (r'cgi\.escape', "cgi_escape"),
            (r'quote_plus|urlencode', "url_encode"),
            (r're\.escape', "regex_escape"),
            (r'int\(\s*\w+', "type_cast"),
        ]
        for pattern, name in patterns:
            if re.search(pattern, code):
                sanitizers.append(name)
        return list(set(sanitizers))

    def _trace_transformations(self, code: str, files: dict) -> list:
        """Trace data transformation chains."""
        transforms = []
        for filepath, content in files.items():
            for i, line in enumerate(content.split("\n"), 1):
                for pattern in self.TRANSFORM_PATTERNS:
                    match = re.search(pattern, line)
                    if match:
                        groups = match.groups()
                        transforms.append({
                            "file": filepath,
                            "line": i,
                            "target": groups[0] if groups else None,
                            "source": groups[1] if len(groups) > 1 else None,
                            "operation": groups[2] if len(groups) > 2 else "transform",
                            "code": line.strip(),
                        })
        return transforms[:100]

    def _analyze_input_validation(self, code: str, files: dict) -> dict:
        """Analyze input validation coverage."""
        validation = {
            "validated_inputs": 0,
            "unvalidated_inputs": 0,
            "validation_patterns": [],
            "coverage_ratio": 0.0,
        }

        validation_patterns = [
            r'validate|validator|is_valid|check_|assert_',
            r'isinstance\s*\(',
            r'type\(\s*\w+\s*\)\s*==',
            r'\.isdigit\(\)|\.isalpha\(\)|\.isalnum\(\)',
            r're\.match|re\.fullmatch',
            r'schema\.load|Schema\(\)\.load',
            r'@validate|@validator',
        ]

        for filepath, content in files.items():
            inputs = len(re.findall(r'request\.(args|form|json|data|params)', content))
            validates = 0
            for pattern in validation_patterns:
                validates += len(re.findall(pattern, content))
            validation["validated_inputs"] += validates
            validation["unvalidated_inputs"] += max(0, inputs - validates)

        total = validation["validated_inputs"] + validation["unvalidated_inputs"]
        if total > 0:
            validation["coverage_ratio"] = round(validation["validated_inputs"] / total, 3)

        return validation

    def _find_global_mutations(self, code: str, files: dict) -> list:
        """Find global mutable state."""
        globals_found = []
        for filepath, content in files.items():
            in_function = False
            for i, line in enumerate(content.split("\n"), 1):
                stripped = line.strip()
                if re.match(r'^(?:async\s+)?def\s+', stripped):
                    in_function = True
                if in_function and re.match(r'^global\s+', stripped):
                    var = re.match(r'global\s+(\w+)', stripped)
                    if var:
                        globals_found.append({
                            "file": filepath,
                            "line": i,
                            "variable": var.group(1),
                        })
                # Module-level mutable assignments
                if not in_function and re.match(r'^[a-zA-Z_]\w*\s*[+\-]?=\s*(\[|\{|\d+|""|\'\')', stripped):
                    match = re.match(r'^([a-zA-Z_]\w*)', stripped)
                    if match and not match.group(1).isupper():
                        globals_found.append({
                            "file": filepath,
                            "line": i,
                            "variable": match.group(1),
                            "type": "module_mutable",
                        })
        return globals_found[:30]

    def _compute_risk_summary(self, sources, sinks, paths, sanitizers) -> dict:
        """Compute overall data flow risk summary."""
        critical_paths = sum(1 for p in paths if p.get("risk") == "critical")
        high_paths = sum(1 for p in paths if p.get("risk") == "high")
        unsanitized = sum(1 for p in paths if not p.get("sanitized"))

        risk_score = min(100, critical_paths * 20 + high_paths * 10 + unsanitized * 5)

        return {
            "risk_score": risk_score,
            "critical_paths": critical_paths,
            "high_risk_paths": high_paths,
            "unsanitized_paths": unsanitized,
            "sanitizer_count": len(sanitizers),
            "source_count": len(sources),
            "sink_count": len(sinks),
            "grade": "A" if risk_score < 20 else "B" if risk_score < 40 else "C" if risk_score < 60 else "D" if risk_score < 80 else "F",
        }

    def _build_flow_graph(self, sources, sinks, transforms) -> dict:
        """Build a data flow graph."""
        nodes = []
        edges = []
        for s in sources:
            nodes.append({"id": f"src_{s['line']}", "type": "source", "label": s["type"]})
        for s in sinks:
            nodes.append({"id": f"sink_{s['line']}", "type": "sink", "label": s["vulnerability_type"]})
        for t in transforms[:30]:
            nodes.append({"id": f"t_{t['line']}", "type": "transform", "label": t.get("operation", "")})
            if t.get("source"):
                edges.append({"from": t["source"], "to": t["target"], "type": "transforms"})

        return {"nodes": nodes[:50], "edges": edges[:50]}
