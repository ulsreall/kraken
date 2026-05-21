"""
KRAKEN Dependency Mapper Agent

Analyzes import graphs, detects circular dependencies, identifies version conflicts,
and maps external vs internal dependencies.

Estimated tokens: ~18,000 per full analysis
Daily capacity: ~8M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class DependencyMapper:
    """Maps and analyzes codebase dependencies."""

    # Common import patterns for multiple languages
    IMPORT_PATTERNS = {
        "python": [
            r'^import\s+([\w.]+)',
            r'^from\s+([\w.]+)\s+import',
            r'^from\s+([\w.]+)\s+import\s+\(([^)]+)\)',
        ],
        "javascript": [
            r'import\s+.*?from\s+[\'"]([^\'"]+)[\'"]',
            r'require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)',
            r'import\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)',
        ],
        "typescript": [
            r'import\s+.*?from\s+[\'"]([^\'"]+)[\'"]',
            r'import\s+type\s+.*?from\s+[\'"]([^\'"]+)[\'"]',
            r'require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)',
        ],
        "java": [
            r'^import\s+(static\s+)?([\w.]+)\s*;',
            r'^package\s+([\w.]+)\s*;',
        ],
        "go": [
            r'import\s+"([^"]+)"',
            r'import\s+(\w+)\s+"([^"]+)"',
            r'import\s+\(([^)]+)\)',
        ],
        "rust": [
            r'use\s+([\w:]+)',
            r'extern\s+crate\s+(\w+)',
        ],
    }

    # Standard library modules by language
    STDLIB_MODULES = {
        "python": {
            "os", "sys", "re", "json", "math", "datetime", "collections", "typing",
            "pathlib", "io", "logging", "unittest", "asyncio", "functools", "itertools",
            "abc", "dataclasses", "enum", "copy", "hashlib", "base64", "urllib", "http",
            "socket", "threading", "multiprocessing", "subprocess", "argparse", "csv",
            "sqlite3", "xml", "html", "email", "time", "random", "string", "struct",
            "pickle", "shelve", "gzip", "zipfile", "tarfile", "configparser", "traceback",
            "warnings", "contextlib", "weakref", "types", "operator", "textwrap",
            "pprint", "decimal", "fractions", "statistics", "secrets", "uuid",
            "concurrent", "signal", "mmap", "ctypes", "sysconfig",
        },
        "javascript": {
            "fs", "path", "os", "http", "https", "url", "crypto", "stream", "buffer",
            "events", "child_process", "cluster", "net", "tls", "dns", "readline",
            "util", "assert", "querystring", "zlib", "worker_threads",
        },
    }

    async def analyze(self, code: str, context: dict) -> dict:
        """Analyze dependencies in the codebase.

        Performs:
        - Import statement extraction for all files
        - Dependency graph construction
        - Circular dependency detection
        - External vs internal classification
        - Version conflict detection
        - Unused dependency detection

        Estimated tokens per run: ~18,000
        """
        files = context.get("files", {})
        language = self._detect_language(files)

        all_imports = {}
        for filepath, content in files.items():
            imports = self._extract_imports(content, language)
            if imports:
                all_imports[filepath] = imports

        graph = self._build_graph(all_imports, files)
        circular = self._detect_circular(graph)
        external, internal = self._classify_dependencies(all_imports, files, language)
        version_conflicts = self._detect_version_conflicts(all_imports)
        unused = self._detect_unused(all_imports, code, language)

        return {
            "language": language,
            "total_files": len(files),
            "total_dependencies": len(set().union(*all_imports.values())) if all_imports else 0,
            "import_graph": {k: list(v) for k, v in graph.items()},
            "circular_dependencies": circular,
            "external_dependencies": sorted(external),
            "internal_dependencies": sorted(internal),
            "version_conflicts": version_conflicts,
            "unused_dependencies": unused,
            "dependency_count_by_file": {k: len(v) for k, v in all_imports.items()},
            "most_imported": self._most_imported(graph),
            "orphan_modules": self._find_orphans(graph, files),
        }

    def _detect_language(self, files: dict) -> str:
        """Detect primary language from file extensions."""
        ext_count = defaultdict(int)
        for f in files:
            ext = f.rsplit(".", 1)[-1] if "." in f else ""
            ext_count[ext] += 1
        ext_map = {"py": "python", "js": "javascript", "ts": "typescript", "java": "java", "go": "go", "rs": "rust"}
        if not ext_count:
            return "python"
        primary = max(ext_count, key=ext_count.get)
        return ext_map.get(primary, "python")

    def _extract_imports(self, content: str, language: str) -> set:
        """Extract all import statements from source code."""
        imports = set()
        patterns = self.IMPORT_PATTERNS.get(language, self.IMPORT_PATTERNS.get("python", []))

        for line in content.split("\n"):
            stripped = line.strip()
            if stripped.startswith("#") or stripped.startswith("//"):
                continue
            for pattern in patterns:
                match = re.match(pattern, stripped)
                if match:
                    for g in match.groups():
                        if g and not g.startswith("static"):
                            # Handle multi-imports in parens
                            for imp in g.split(","):
                                imp = imp.strip().split(" as ")[0].strip()
                                if imp and imp[0].isalpha():
                                    imports.add(imp.split(".")[0])

        return imports

    def _build_graph(self, all_imports: dict, files: dict) -> dict:
        """Build dependency graph from imports."""
        graph = defaultdict(set)
        file_modules = {self._filepath_to_module(f): f for f in files}

        for filepath, imports in all_imports.items():
            src_module = self._filepath_to_module(filepath)
            for imp in imports:
                graph[src_module].add(imp)

        return dict(graph)

    def _filepath_to_module(self, filepath: str) -> str:
        """Convert file path to module name."""
        parts = filepath.replace("\\", "/").split("/")
        # Remove common prefixes
        module = parts[-1].rsplit(".", 1)[0]
        return module

    def _detect_circular(self, graph: dict) -> list:
        """Detect circular dependencies using DFS."""
        cycles = []
        visited = set()
        rec_stack = set()

        def dfs(node, path):
            visited.add(node)
            rec_stack.add(node)
            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    dfs(neighbor, path + [neighbor])
                elif neighbor in rec_stack:
                    cycle_start = path.index(neighbor) if neighbor in path else -1
                    if cycle_start >= 0:
                        cycles.append(path[cycle_start:] + [neighbor])
            rec_stack.discard(node)

        for node in graph:
            if node not in visited:
                dfs(node, [node])

        return cycles[:20]  # Limit output

    def _classify_dependencies(self, all_imports: dict, files: dict, language: str) -> tuple:
        """Classify dependencies as external or internal."""
        internal_modules = {self._filepath_to_module(f) for f in files}
        stdlib = self.STDLIB_MODULES.get(language, set())
        all_deps = set()
        for imports in all_imports.values():
            all_deps.update(imports)

        external = set()
        internal = set()
        for dep in all_deps:
            if dep in internal_modules:
                internal.add(dep)
            elif dep in stdlib:
                continue
            else:
                external.add(dep)

        return external, internal

    def _detect_version_conflicts(self, all_imports: dict) -> list:
        """Detect potential version conflicts in dependencies."""
        # Heuristic: if same base package imported differently
        conflicts = []
        dep_variants = defaultdict(set)
        for filepath, imports in all_imports.items():
            for imp in imports:
                base = imp.split(".")[0]
                dep_variants[base].add(imp)

        for base, variants in dep_variants.items():
            if len(variants) > 2:
                conflicts.append({
                    "package": base,
                    "variants": sorted(variants),
                    "risk": "high" if len(variants) > 3 else "medium"
                })

        return conflicts

    def _detect_unused(self, all_imports: dict, code: str, language: str) -> list:
        """Detect potentially unused imports."""
        all_imported = set()
        for imports in all_imports.values():
            all_imported.update(imports)

        unused = []
        for imp in all_imported:
            # Check if the module name appears in code beyond import statements
            pattern = rf'\b{re.escape(imp)}\b'
            occurrences = len(re.findall(pattern, code))
            if occurrences <= 1:  # Only in the import itself
                unused.append(imp)

        return sorted(unused)[:30]

    def _most_imported(self, graph: dict) -> list:
        """Find most frequently imported modules."""
        import_count = defaultdict(int)
        for deps in graph.values():
            for dep in deps:
                import_count[dep] += 1
        return sorted(import_count.items(), key=lambda x: -x[1])[:15]

    def _find_orphans(self, graph: dict, files: dict) -> list:
        """Find modules that nothing imports (potential dead code)."""
        imported = set()
        for deps in graph.values():
            imported.update(deps)
        all_modules = {self._filepath_to_module(f) for f in files}
        return sorted(all_modules - imported - {"__init__", "main", "app", "setup", "conftest"})
