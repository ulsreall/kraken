"""
KRAKEN Architecture Extractor Agent

Analyzes module structure, detects architectural layers, identifies design patterns,
and maps the overall system architecture.

Estimated tokens: ~22,000 per full analysis
Daily capacity: ~10M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class ArchitectureExtractor:
    """Extracts and analyzes codebase architecture."""

    # Design pattern signatures
    PATTERN_SIGNATURES = {
        "singleton": [
            r'__instance\s*=\s*None',
            r'_instance\s*=\s*None',
            r'getInstance\s*\(',
            r'_singleton',
        ],
        "factory": [
            r'class\s+\w+Factory',
            r'def\s+create_\w+',
            r'def\s+make_\w+',
            r'@staticmethod\s*\n\s*def\s+create',
        ],
        "observer": [
            r'class\s+\w*(Observer|Listener|Subscriber)',
            r'def\s+(subscribe|register|on_\w+|addEventListener)',
            r'def\s+(notify|emit|publish|broadcast)',
            r'_listeners\s*=',
            r'_observers\s*=',
            r'_callbacks\s*=',
        ],
        "strategy": [
            r'class\s+\w+Strategy',
            r'_strategies\s*=',
            r'def\s+set_strategy',
            r'strategy\s*:\s*\w+',
        ],
        "decorator": [
            r'@\w+\s*\n\s*def\s+\w+',
            r'functools\.wraps',
            r'def\s+\w+_decorator',
            r'wrapper\s*=\s*functools',
        ],
        "adapter": [
            r'class\s+\w+Adapter',
            r'def\s+adapt\(',
            r'def\s+convert\(',
            r'def\s+transform\(',
        ],
        "builder": [
            r'class\s+\w+Builder',
            r'def\s+(build|with_\w+|set_\w+)\(',
            r'return\s+self\s*$',
        ],
        "repository": [
            r'class\s+\w*Repository',
            r'class\s+\w*Repo\b',
            r'def\s+(find_by|save|delete|get_all)\(',
        ],
        "middleware": [
            r'class\s+\w+Middleware',
            r'def\s+process_request',
            r'def\s+process_response',
            r'middleware\s*=\s*\[',
        ],
        "mvc": [
            r'class\s+\w+Controller',
            r'class\s+\w+View',
            r'class\s+\w+Model',
            r'class\s+\w+Serializer',
        ],
    }

    # Architecture layer patterns
    LAYER_PATTERNS = {
        "presentation": ["views", "templates", "components", "pages", "ui", "frontend", "routes", "controllers"],
        "business": ["services", "business", "domain", "logic", "use_cases", "handlers", "interactors"],
        "data_access": ["repositories", "dao", "models", "entities", "dal", "data", "orm", "database"],
        "infrastructure": ["config", "utils", "helpers", "common", "shared", "middleware", "lib", "core"],
        "api": ["api", "endpoints", "rest", "graphql", "grpc", "rpc", "serializers"],
        "testing": ["tests", "test", "spec", "__tests__", "fixtures", "mocks", "conftest"],
    }

    async def analyze(self, code: str, context: dict) -> dict:
        """Analyze codebase architecture.

        Performs:
        - Module structure extraction
        - Architectural layer detection
        - Design pattern recognition
        - Coupling analysis
        - Code organization scoring
        - Naming convention analysis

        Estimated tokens per run: ~22,000
        """
        files = context.get("files", {})

        modules = self._extract_modules(files)
        layers = self._detect_layers(files)
        patterns = self._detect_patterns(code, files)
        coupling = self._analyze_coupling(files)
        organization = self._score_organization(files, layers)
        naming = self._analyze_naming(files)
        entry_points = self._find_entry_points(files)

        return {
            "modules": modules,
            "architectural_layers": layers,
            "detected_patterns": patterns,
            "coupling_metrics": coupling,
            "organization_score": organization,
            "naming_analysis": naming,
            "entry_points": entry_points,
            "architecture_type": self._classify_architecture(layers, modules),
            "layer_violations": self._detect_layer_violations(layers, files),
        }

    def _extract_modules(self, files: dict) -> list:
        """Extract module information from all files."""
        modules = []
        for filepath, content in files.items():
            classes = re.findall(r'^class\s+(\w+)', content, re.MULTILINE)
            functions = re.findall(r'^(?:async\s+)?def\s+(\w+)', content, re.MULTILINE)
            # Filter out dunder methods
            public_functions = [f for f in functions if not f.startswith("__")]
            lines = content.count("\n") + 1
            has_docstring = bool(re.search(r'^\s*"""', content))

            modules.append({
                "path": filepath,
                "name": filepath.rsplit("/", 1)[-1].rsplit(".", 1)[0],
                "classes": classes,
                "functions": public_functions,
                "lines_of_code": lines,
                "has_docstring": has_docstring,
                "complexity": self._estimate_complexity(content),
            })

        return sorted(modules, key=lambda m: -m["lines_of_code"])

    def _estimate_complexity(self, content: str) -> str:
        """Estimate cyclomatic complexity from control flow statements."""
        control_flow = len(re.findall(r'\b(if|elif|for|while|except|with|case)\b', content))
        nesting = 0
        max_nesting = 0
        for line in content.split("\n"):
            stripped = line.lstrip()
            indent = len(line) - len(stripped)
            max_nesting = max(max_nesting, indent // 4)

        if control_flow > 50 or max_nesting > 6:
            return "very_high"
        elif control_flow > 30 or max_nesting > 4:
            return "high"
        elif control_flow > 15 or max_nesting > 3:
            return "medium"
        return "low"

    def _detect_layers(self, files: dict) -> dict:
        """Detect architectural layers from directory structure."""
        layers = defaultdict(list)
        for filepath in files:
            parts = filepath.replace("\\", "/").lower().split("/")
            assigned = False
            for layer, keywords in self.LAYER_PATTERNS.items():
                for part in parts:
                    if part in keywords:
                        layers[layer].append(filepath)
                        assigned = True
                        break
                if assigned:
                    break
            if not assigned:
                layers["unclassified"].append(filepath)

        return {k: {"files": v, "count": len(v)} for k, v in layers.items()}

    def _detect_patterns(self, code: str, files: dict) -> list:
        """Detect design patterns in the codebase."""
        patterns_found = []
        for pattern_name, signatures in self.PATTERN_SIGNATURES.items():
            matches = []
            for sig in signatures:
                found = re.findall(sig, code, re.MULTILINE)
                matches.extend(found)
            if len(matches) >= 2:
                confidence = min(0.95, 0.3 + len(matches) * 0.1)
                patterns_found.append({
                    "pattern": pattern_name,
                    "confidence": round(confidence, 2),
                    "evidence_count": len(matches),
                    "severity": "strong" if confidence > 0.7 else "moderate",
                })

        return sorted(patterns_found, key=lambda p: -p["confidence"])

    def _analyze_coupling(self, files: dict) -> dict:
        """Analyze module coupling metrics."""
        afferent = defaultdict(int)  # incoming dependencies
        efferent = defaultdict(int)  # outgoing dependencies

        for filepath, content in files.items():
            module = filepath.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            imports = re.findall(r'from\s+([\w.]+)\s+import|import\s+([\w.]+)', content, re.MULTILINE)
            for match in imports:
                dep = match[0] or match[1]
                dep_name = dep.split(".")[-1]
                efferent[module] += 1
                afferent[dep_name] += 1

        # Calculate instability (I = Ce / (Ca + Ce))
        instability = {}
        all_modules = set(list(afferent.keys()) + list(efferent.keys()))
        for mod in all_modules:
            ca = afferent.get(mod, 0)
            ce = efferent.get(mod, 0)
            if ca + ce > 0:
                instability[mod] = round(ce / (ca + ce), 3)

        return {
            "afferent_dependencies": dict(afferent),
            "efferent_dependencies": dict(efferent),
            "instability": dict(sorted(instability.items(), key=lambda x: -x[1])[:20]),
            "most_coupled": sorted(instability.items(), key=lambda x: -x[1])[:10],
            "average_instability": round(sum(instability.values()) / max(len(instability), 1), 3),
        }

    def _score_organization(self, files: dict, layers: dict) -> dict:
        """Score code organization quality."""
        score = 50  # Base score

        # Bonus for having clear layers
        if len(layers) >= 3:
            score += 15
        if "presentation" in layers and "data_access" in layers:
            score += 10
        if "testing" in layers:
            score += 10

        # Check for consistent structure
        depths = [f.count("/") for f in files]
        if depths:
            avg_depth = sum(depths) / len(depths)
            if 2 <= avg_depth <= 5:
                score += 10
            elif avg_depth > 8:
                score -= 10

        # Penalty for unclassified files
        unclassified = layers.get("unclassified", {}).get("count", 0)
        total = len(files)
        if total > 0 and unclassified / total > 0.7:
            score -= 15

        return {
            "score": min(100, max(0, score)),
            "grade": "A" if score >= 80 else "B" if score >= 60 else "C" if score >= 40 else "D",
            "layer_count": len(layers),
            "classification_rate": round(1 - (unclassified / max(total, 1)), 2),
        }

    def _analyze_naming(self, files: dict) -> dict:
        """Analyze naming conventions."""
        conventions = {"snake_case": 0, "camelCase": 0, "PascalCase": 0, "kebab-case": 0, "SCREAMING_CASE": 0}
        inconsistencies = []

        for filepath in files:
            filename = filepath.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            if re.match(r'^[a-z][a-z0-9_]*$', filename):
                conventions["snake_case"] += 1
            elif re.match(r'^[a-z][a-zA-Z0-9]*$', filename):
                conventions["camelCase"] += 1
            elif re.match(r'^[A-Z][a-zA-Z0-9]*$', filename):
                conventions["PascalCase"] += 1
            elif re.match(r'^[a-z][a-z0-9-]*$', filename):
                conventions["kebab-case"] += 1

        dominant = max(conventions, key=conventions.get) if any(cons > 0 for cons in conventions.values()) else "unknown"
        for filepath, content in files.items():
            filename = filepath.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            if not re.match(r'^[a-z_][a-z0-9_]*$', filename) and not re.match(r'^[A-Z]', filename):
                if filename not in ("__init__", "README", "LICENSE", "Makefile"):
                    inconsistencies.append(filepath)

        return {
            "conventions": conventions,
            "dominant_convention": dominant,
            "inconsistencies": inconsistencies[:20],
        }

    def _find_entry_points(self, files: dict) -> list:
        """Find application entry points."""
        entry_points = []
        for filepath, content in files.items():
            if re.search(r'if\s+__name__\s*==\s*["\']__main__["\']', content):
                entry_points.append({"file": filepath, "type": "python_main"})
            if re.search(r'app\.run\(|app\.listen\(|server\.start\(', content):
                entry_points.append({"file": filepath, "type": "server_start"})
            if re.search(r'def\s+main\s*\(', content):
                entry_points.append({"file": filepath, "type": "main_function"})
            if re.search(r'@app\.route|@router\.|FastAPI|Flask|Express', content):
                entry_points.append({"file": filepath, "type": "web_app"})

        return entry_points

    def _classify_architecture(self, layers: dict, modules: list) -> str:
        """Classify the overall architecture type."""
        layer_names = set(layers.keys())
        has_api = "api" in layer_names
        has_presentation = "presentation" in layer_names
        has_data = "data_access" in layer_names
        has_business = "business" in layer_names

        if has_api and has_data and has_business:
            return "layered_api"
        elif has_presentation and has_data:
            return "mvc"
        elif len(modules) > 0:
            total_lines = sum(m["lines_of_code"] for m in modules)
            avg_lines = total_lines / max(len(modules), 1)
            if avg_lines > 200:
                return "monolithic"
            elif avg_lines < 50:
                return "microservice"
        return "modular"

    def _detect_layer_violations(self, layers: dict, files: dict) -> list:
        """Detect violations of architectural layer boundaries."""
        violations = []
        # Simple heuristic: presentation layer should not directly import data_access
        presentation_files = layers.get("presentation", {}).get("files", [])
        data_files = set(f.rsplit("/", 1)[-1].rsplit(".", 1)[0] for f in layers.get("data_access", {}).get("files", []))

        for pf in presentation_files:
            content = files.get(pf, "")
            for dep in data_files:
                if re.search(rf'\b{re.escape(dep)}\b', content):
                    violations.append({
                        "file": pf,
                        "violation": "presentation imports data_access directly",
                        "dependency": dep,
                        "severity": "medium",
                    })

        return violations[:20]
