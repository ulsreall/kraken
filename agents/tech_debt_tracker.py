"""
KRAKEN Tech Debt Tracker Agent

Catalogs TODO/FIXME items, scores technical debt, categorizes debt types,
and prioritizes remediation efforts.

Estimated tokens: ~14,000 per full analysis
Daily capacity: ~6M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class TechDebtTracker:
    """Tracks and analyzes technical debt in codebases."""

    DEBT_MARKERS = {
        "TODO": {"weight": 3, "category": "improvement"},
        "FIXME": {"weight": 5, "category": "bug"},
        "HACK": {"weight": 7, "category": "workaround"},
        "XXX": {"weight": 4, "category": "warning"},
        "WORKAROUND": {"weight": 6, "category": "workaround"},
        "TEMPORARY": {"weight": 5, "category": "temporary"},
        "DEPRECATED": {"weight": 4, "category": "deprecation"},
        "BUG": {"weight": 6, "category": "bug"},
        "OPTIMIZE": {"weight": 3, "category": "performance"},
        "REFACTOR": {"weight": 4, "category": "refactor"},
        "NOTE": {"weight": 1, "category": "note"},
        "WARNING": {"weight": 3, "category": "warning"},
    }

    DEBT_PATTERNS = {
        "bare_except": (r'except\s*:', "Bare except clause", "medium", "error_handling"),
        "pass_in_except": (r'except.*?:\s*\n\s*pass', "Silent exception swallowing", "high", "error_handling"),
        "broad_except": (r'except\s+Exception', "Overly broad exception catch", "medium", "error_handling"),
        "print_debug": (r'\bprint\s*\(', "Debug print statement", "low", "debugging"),
        "hardcoded_value": (r'["\'][\w./\\-]+\.(com|org|net|io|json|yaml|yml)["\']', "Hardcoded URL/path", "medium", "configuration"),
        "magic_number": (r'(?<!\w)(?:0x[0-9a-fA-F]{4,}|[2-9]\d{2,})(?!\w)', "Potential magic number", "low", "readability"),
        "empty_block": (r'(if|for|while|try).*?:\s*\n\s*pass\s*$', "Empty control block", "medium", "incomplete"),
        "type_ignore": (r'#\s*type:\s*ignore', "Suppressed type checking", "medium", "type_safety"),
        "noqa": (r'#\s*noqa', "Suppressed linting", "low", "code_quality"),
        "nosec": (r'#\s*nosec', "Suppressed security check", "high", "security"),
        "disable_pylint": (r'#\s*pylint:\s*disable', "Suppressed pylint", "low", "code_quality"),
        "assert_in_prod": (r'^\s+assert\s+', "Assert in non-test code", "medium", "reliability"),
        "global_var": (r'^\s*global\s+\w+', "Global variable usage", "medium", "architecture"),
        "mutable_default": (r'def\s+\w+\(.*?=\s*(\[\]|\{\})', "Mutable default argument", "high", "bug_prone"),
        "star_import": (r'from\s+\w+\s+import\s+\*', "Star import", "medium", "namespace"),
    }

    async def analyze(self, code: str, context: dict) -> dict:
        """Analyze technical debt in the codebase.

        Performs:
        - TODO/FIXME/HACK cataloging
        - Debt scoring by category
        - Code smell detection
        - Debt prioritization
        - Remediation effort estimation
        - Trend analysis preparation

        Estimated tokens per run: ~14,000
        """
        files = context.get("files", {})

        markers = self._catalog_markers(files)
        code_smells = self._detect_code_smells(files)
        debt_by_category = self._categorize_debt(markers, code_smells)
        debt_by_file = self._debt_by_file(markers, code_smells)
        priorities = self._prioritize_debt(markers, code_smells)
        effort = self._estimate_effort(markers, code_smells)
        score = self._calculate_debt_score(markers, code_smells)

        return {
            "debt_markers": markers,
            "code_smells": code_smells,
            "debt_by_category": debt_by_category,
            "debt_by_file": debt_by_file,
            "prioritized_items": priorities,
            "effort_estimation": effort,
            "debt_score": score,
            "summary": {
                "total_markers": len(markers),
                "total_smells": len(code_smells),
                "critical_items": sum(1 for p in priorities if p.get("priority") == "critical"),
                "high_items": sum(1 for p in priorities if p.get("priority") == "high"),
                "estimated_hours": effort.get("total_hours", 0),
            },
        }

    def _catalog_markers(self, files: dict) -> list:
        """Catalog all debt markers (TODO, FIXME, etc.)."""
        markers = []
        for filepath, content in files.items():
            for i, line in enumerate(content.split("\n"), 1):
                stripped = line.strip()
                for marker_name, info in self.DEBT_MARKERS.items():
                    pattern = rf'\b{marker_name}\b[:\s]*(.*)'
                    match = re.search(pattern, stripped, re.IGNORECASE)
                    if match:
                        description = match.group(1).strip().strip("#:/* ")
                        # Try to extract author
                        author_match = re.search(r'@(\w+)', description)
                        author = author_match.group(1) if author_match else None

                        markers.append({
                            "type": marker_name,
                            "file": filepath,
                            "line": i,
                            "description": description[:200] if description else f"{marker_name} marker",
                            "author": author,
                            "weight": info["weight"],
                            "category": info["category"],
                            "code_context": stripped[:150],
                        })

        return markers

    def _detect_code_smells(self, files: dict) -> list:
        """Detect code smells and debt patterns."""
        smells = []
        for filepath, content in files.items():
            lines = content.split("\n")
            for i, line in enumerate(lines, 1):
                for smell_name, (pattern, description, severity, category) in self.DEBT_PATTERNS.items():
                    if re.search(pattern, line):
                        smells.append({
                            "smell": smell_name,
                            "description": description,
                            "file": filepath,
                            "line": i,
                            "severity": severity,
                            "category": category,
                            "code": line.strip()[:150],
                        })

            # Long function detection
            func_starts = [(i, m.group(1)) for i, m in enumerate(
                re.finditer(r'^(\s*)(?:async\s+)?def\s+(\w+)', content, re.MULTILINE), 1
            )]
            for idx, (line_num, func_name) in enumerate(func_starts):
                # Estimate function length
                next_start = func_starts[idx + 1][0] if idx + 1 < len(func_starts) else len(lines)
                func_len = next_start - line_num
                if func_len > 100:
                    smells.append({
                        "smell": "long_function",
                        "description": f"Function {func_name} is {func_len} lines long",
                        "file": filepath,
                        "line": line_num,
                        "severity": "high" if func_len > 200 else "medium",
                        "category": "complexity",
                    })

            # Too many parameters
            for match in re.finditer(r'def\s+(\w+)\s*\(([^)]+)\)', content):
                params = [p.strip() for p in match.group(2).split(",") if p.strip() and p.strip() != "self"]
                if len(params) > 7:
                    smells.append({
                        "smell": "too_many_params",
                        "description": f"Function {match.group(1)} has {len(params)} parameters",
                        "file": filepath,
                        "line": content[:match.start()].count("\n") + 1,
                        "severity": "high" if len(params) > 10 else "medium",
                        "category": "complexity",
                    })

        return smells

    def _categorize_debt(self, markers: list, smells: list) -> dict:
        """Categorize debt by type."""
        categories = defaultdict(lambda: {"count": 0, "weight": 0, "items": []})

        for m in markers:
            cat = m["category"]
            categories[cat]["count"] += 1
            categories[cat]["weight"] += m["weight"]
            categories[cat]["items"].append(m["type"])

        for s in smells:
            cat = s["category"]
            categories[cat]["count"] += 1
            weight_map = {"critical": 10, "high": 7, "medium": 4, "low": 2}
            categories[cat]["weight"] += weight_map.get(s["severity"], 3)

        return dict(categories)

    def _debt_by_file(self, markers: list, smells: list) -> list:
        """Aggregate debt by file."""
        file_debt = defaultdict(lambda: {"markers": 0, "smells": 0, "weight": 0})

        for m in markers:
            file_debt[m["file"]]["markers"] += 1
            file_debt[m["file"]]["weight"] += m["weight"]

        for s in smells:
            file_debt[s["file"]]["smells"] += 1
            weight_map = {"critical": 10, "high": 7, "medium": 4, "low": 2}
            file_debt[s["file"]]["weight"] += weight_map.get(s["severity"], 3)

        result = [
            {"file": f, **d, "total_items": d["markers"] + d["smells"]}
            for f, d in file_debt.items()
        ]
        return sorted(result, key=lambda x: -x["weight"])[:20]

    def _prioritize_debt(self, markers: list, smells: list) -> list:
        """Prioritize debt items for remediation."""
        items = []

        for m in markers:
            priority = "critical" if m["weight"] >= 7 else "high" if m["weight"] >= 5 else "medium" if m["weight"] >= 3 else "low"
            items.append({
                "type": "marker",
                "name": m["type"],
                "file": m["file"],
                "line": m["line"],
                "description": m["description"],
                "priority": priority,
                "weight": m["weight"],
            })

        for s in smells:
            items.append({
                "type": "smell",
                "name": s["smell"],
                "file": s["file"],
                "line": s["line"],
                "description": s["description"],
                "priority": s["severity"],
                "weight": {"critical": 10, "high": 7, "medium": 4, "low": 2}.get(s["severity"], 3),
            })

        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        return sorted(items, key=lambda x: (priority_order.get(x["priority"], 4), -x["weight"]))[:30]

    def _estimate_effort(self, markers: list, smells: list) -> dict:
        """Estimate remediation effort in hours."""
        hours_per_type = {
            "TODO": 0.5, "FIXME": 1.0, "HACK": 2.0, "XXX": 1.0,
            "WORKAROUND": 2.0, "TEMPORARY": 1.5, "DEPRECATED": 3.0,
        }
        hours_per_smell = {
            "bare_except": 0.25, "pass_in_except": 0.5, "broad_except": 0.25,
            "print_debug": 0.1, "hardcoded_value": 0.5, "magic_number": 0.5,
            "empty_block": 0.25, "mutable_default": 0.25, "star_import": 0.25,
            "long_function": 4.0, "too_many_params": 2.0, "nosec": 1.0,
        }

        marker_hours = sum(hours_per_type.get(m["type"], 0.5) for m in markers)
        smell_hours = sum(hours_per_smell.get(s["smell"], 0.5) for s in smells)

        return {
            "marker_hours": round(marker_hours, 1),
            "smell_hours": round(smell_hours, 1),
            "total_hours": round(marker_hours + smell_hours, 1),
            "estimated_days": round((marker_hours + smell_hours) / 8, 1),
        }

    def _calculate_debt_score(self, markers: list, smells: list) -> dict:
        """Calculate overall technical debt score (0-100, lower is better)."""
        marker_score = sum(m["weight"] for m in markers)
        smell_weights = {"critical": 10, "high": 7, "medium": 4, "low": 2}
        smell_score = sum(smell_weights.get(s["severity"], 3) for s in smells)

        raw_score = marker_score + smell_score
        # Normalize to 0-100
        normalized = min(100, raw_score)

        return {
            "score": normalized,
            "grade": "A" if normalized < 20 else "B" if normalized < 40 else "C" if normalized < 60 else "D" if normalized < 80 else "F",
            "marker_score": marker_score,
            "smell_score": smell_score,
            "raw_score": raw_score,
        }
