"""
KRAKEN Call Graph Builder Agent

Builds function call graphs, identifies entry points, finds dead code,
and analyzes call chain complexity.

Estimated tokens: ~18,000 per full analysis
Daily capacity: ~8M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class CallGraphBuilder:
    """Builds and analyzes function call graphs."""

    async def analyze(self, code: str, context: dict) -> dict:
        """Build call graph for the codebase.

        Performs:
        - Function definition extraction
        - Call site identification
        - Call graph construction
        - Entry point detection
        - Dead code identification
        - Recursive call detection
        - Call chain analysis

        Estimated tokens per run: ~18,000
        """
        files = context.get("files", {})

        functions = self._extract_all_functions(files)
        call_graph = self._build_call_graph(files, functions)
        entry_points = self._find_entry_points(files, functions, call_graph)
        dead_code = self._find_dead_code(functions, call_graph, entry_points)
        recursive = self._detect_recursion(call_graph)
        hot_paths = self._find_hot_paths(call_graph, entry_points)
        complexity = self._analyze_call_complexity(call_graph)

        return {
            "functions": functions,
            "call_graph": call_graph,
            "entry_points": entry_points,
            "dead_code": dead_code,
            "recursive_functions": recursive,
            "hot_paths": hot_paths,
            "complexity_metrics": complexity,
            "stats": {
                "total_functions": len(functions),
                "total_call_edges": sum(len(v) for v in call_graph.values()),
                "entry_point_count": len(entry_points),
                "dead_code_count": len(dead_code),
                "recursive_count": len(recursive),
            },
        }

    def _extract_all_functions(self, files: dict) -> list:
        """Extract all function definitions with metadata."""
        functions = []
        for filepath, content in files.items():
            lines = content.split("\n")
            current_class = None
            for i, line in enumerate(lines, 1):
                # Track class context
                class_match = re.match(r'^class\s+(\w+)', line)
                if class_match:
                    current_class = class_match.group(1)

                # Extract function definitions
                func_match = re.match(r'^(\s*)(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)', line)
                if func_match:
                    indent = len(func_match.group(1))
                    name = func_match.group(2)
                    params = func_match.group(3)

                    # Determine scope
                    is_method = indent > 0 and current_class is not None
                    scope = f"{current_class}.{name}" if is_method else name

                    # Extract parameter names
                    param_list = []
                    for p in params.split(","):
                        p = p.strip()
                        if p and p != "self" and p != "cls":
                            param_name = p.split(":")[0].split("=")[0].strip()
                            if param_name.startswith("*"):
                                param_name = param_name[1:]
                            if param_name:
                                param_list.append(param_name)

                    # Count lines in function
                    func_lines = self._count_function_lines(lines, i - 1)

                    # Detect decorators
                    decorators = []
                    for j in range(max(0, i - 5), i - 1):
                        if j < len(lines) and lines[j].strip().startswith("@"):
                            decorators.append(lines[j].strip())

                    functions.append({
                        "name": name,
                        "qualified_name": scope,
                        "file": filepath,
                        "line": i,
                        "params": param_list,
                        "param_count": len(param_list),
                        "is_method": is_method,
                        "class": current_class if is_method else None,
                        "is_async": "async" in line,
                        "decorators": decorators,
                        "lines": func_lines,
                        "is_private": name.startswith("_"),
                        "is_dunder": name.startswith("__") and name.endswith("__"),
                    })

        return functions

    def _count_function_lines(self, lines: list, start_idx: int) -> int:
        """Count lines in a function body."""
        if start_idx >= len(lines):
            return 0
        base_indent = len(lines[start_idx]) - len(lines[start_idx].lstrip())
        count = 1
        for i in range(start_idx + 1, len(lines)):
            line = lines[i]
            if not line.strip():  # Empty line
                count += 1
                continue
            indent = len(line) - len(line.lstrip())
            if indent > base_indent:
                count += 1
            else:
                break
        return count

    def _build_call_graph(self, files: dict, functions: list) -> dict:
        """Build the function call graph."""
        graph = defaultdict(set)
        func_names = {f["name"] for f in functions}
        func_qualified = {f["qualified_name"] for f in functions}

        for filepath, content in files.items():
            lines = content.split("\n")
            current_func = None
            for i, line in enumerate(lines, 1):
                func_match = re.match(r'^\s*(?:async\s+)?def\s+(\w+)', line)
                if func_match:
                    current_func = func_match.group(1)

                if current_func:
                    # Find function calls
                    calls = re.findall(r'(\w+)\s*\(', line)
                    for call in calls:
                        if call in func_names and call != current_func:
                            graph[current_func].add(call)
                        # Also check method calls
                        method_calls = re.findall(r'\.(\w+)\s*\(', line)
                        for mc in method_calls:
                            if mc in func_names and mc != current_func:
                                graph[current_func].add(mc)

        return {k: sorted(v) for k, v in graph.items()}

    def _find_entry_points(self, files: dict, functions: list, call_graph: dict) -> list:
        """Find entry points (functions not called by others)."""
        called = set()
        for callees in call_graph.values():
            called.update(callees)

        entries = []
        for func in functions:
            name = func["name"]
            # Entry points: not called by anyone, or special names
            if name not in called or name in ("main", "run", "start", "init", "setup", "app"):
                entry_type = "main" if name == "main" else "cli" if any(
                    d for d in func.get("decorators", []) if "command" in d or "click" in d
                ) else "web" if any(
                    d for d in func.get("decorators", []) if "route" in d or "get" in d or "post" in d
                ) else "test" if name.startswith("test_") else "unreferenced"

                entries.append({
                    "function": func["qualified_name"],
                    "file": func["file"],
                    "line": func["line"],
                    "type": entry_type,
                    "calls": call_graph.get(name, []),
                })

        return entries

    def _find_dead_code(self, functions: list, call_graph: dict, entry_points: list) -> list:
        """Find potentially dead code (unreachable functions)."""
        # BFS from entry points
        reachable = set()
        queue = [ep["function"].split(".")[-1] for ep in entry_points]

        while queue:
            current = queue.pop(0)
            if current in reachable:
                continue
            reachable.add(current)
            for callee in call_graph.get(current, []):
                if callee not in reachable:
                    queue.append(callee)

        dead = []
        for func in functions:
            name = func["name"]
            if name not in reachable and not name.startswith("__") and not name.startswith("test_"):
                # Skip common framework-required names
                if name not in ("main", "run", "setup", "teardown", "setUp", "tearDown", "configure"):
                    dead.append({
                        "function": func["qualified_name"],
                        "file": func["file"],
                        "line": func["line"],
                        "lines_of_code": func["lines"],
                    })

        return sorted(dead, key=lambda d: -d["lines_of_code"])[:30]

    def _detect_recursion(self, call_graph: dict) -> list:
        """Detect recursive function calls."""
        recursive = []

        for func, callees in call_graph.items():
            if func in callees:
                recursive.append({
                    "function": func,
                    "type": "direct",
                    "risk": "medium",
                })

        # Detect indirect recursion (A -> B -> A)
        for func, callees in call_graph.items():
            for callee in callees:
                if callee in call_graph and func in call_graph[callee]:
                    if func != callee:
                        recursive.append({
                            "function": func,
                            "type": "mutual",
                            "partner": callee,
                            "risk": "high",
                        })

        return recursive[:20]

    def _find_hot_paths(self, call_graph: dict, entry_points: list) -> list:
        """Find most frequently traversed call paths."""
        # Count in-degree for each function
        in_degree = defaultdict(int)
        for callees in call_graph.values():
            for callee in callees:
                in_degree[callee] += 1

        hot = sorted(in_degree.items(), key=lambda x: -x[1])[:15]
        return [{"function": f, "callers": count} for f, count in hot]

    def _analyze_call_complexity(self, call_graph: dict) -> dict:
        """Analyze call graph complexity metrics."""
        if not call_graph:
            return {"max_depth": 0, "avg_fan_out": 0, "max_fan_out": 0}

        fan_outs = [len(callees) for callees in call_graph.values()]
        max_fan_out = max(fan_outs) if fan_outs else 0
        avg_fan_out = sum(fan_outs) / len(fan_outs) if fan_outs else 0

        # Estimate max depth via DFS
        memo = {}
        def dfs_depth(func, visited=None):
            if func in memo:
                return memo[func]
            if visited is None:
                visited = set()
            if func in visited:
                return 0
            visited.add(func)
            max_d = 0
            for callee in call_graph.get(func, []):
                max_d = max(max_d, dfs_depth(callee, visited))
            memo[func] = max_d + 1
            return max_d + 1

        max_depth = 0
        for func in call_graph:
            max_depth = max(max_depth, dfs_depth(func))

        return {
            "max_depth": min(max_depth, 50),  # Cap for display
            "avg_fan_out": round(avg_fan_out, 2),
            "max_fan_out": max_fan_out,
            "total_edges": sum(fan_outs),
            "high_fan_out_functions": [
                {"function": f, "fan_out": len(c)}
                for f, c in sorted(call_graph.items(), key=lambda x: -len(x[1]))[:10]
            ],
        }
