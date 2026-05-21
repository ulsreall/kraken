"""
KRAKEN Change Impact Analyzer Agent

Analyzes blast radius of changes, identifies affected modules, scores risk,
and provides change recommendations.

Estimated tokens: ~16,000 per full analysis
Daily capacity: ~7M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class ChangeImpactAnalyzer:
    """Analyzes impact of code changes across the codebase."""

    async def analyze(self, code: str, context: dict) -> dict:
        """Analyze change impact across the codebase.

        Performs:
        - Blast radius calculation
        - Affected module identification
        - Risk scoring
        - Test coverage gap detection
        - Change coupling analysis
        - Hotspot detection

        Estimated tokens per run: ~16,000
        """
        files = context.get("files", {})

        module_deps = self._build_module_dependencies(files)
        hotspots = self._detect_hotspots(files, module_deps)
        coupling = self._analyze_change_coupling(files)
        risk_zones = self._identify_risk_zones(files, module_deps)
        test_coverage_gaps = self._detect_test_gaps(files)
        stability = self._calculate_stability(files, module_deps)

        return {
            "module_dependencies": module_deps,
            "hotspots": hotspots,
            "change_coupling": coupling,
            "risk_zones": risk_zones,
            "test_coverage_gaps": test_coverage_gaps,
            "stability_metrics": stability,
            "recommendations": self._generate_recommendations(hotspots, risk_zones, test_coverage_gaps),
        }

    def _build_module_dependencies(self, files: dict) -> dict:
        """Build module-level dependency map."""
        deps = defaultdict(set)
        file_modules = {}

        for filepath in files:
            parts = filepath.replace("\\", "/").split("/")
            module = parts[-1].rsplit(".", 1)[0]
            file_modules[module] = filepath

        for filepath, content in files.items():
            src_module = filepath.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            imports = re.findall(r'from\s+([\w.]+)\s+import|import\s+([\w.]+)', content, re.MULTILINE)
            for match in imports:
                dep = (match[0] or match[1]).split(".")[0]
                if dep in file_modules:
                    deps[src_module].add(dep)

        return {k: sorted(v) for k, v in deps.items()}

    def _detect_hotspots(self, files: dict, module_deps: dict) -> list:
        """Detect code hotspots (frequently changed, high complexity)."""
        hotspots = []
        for filepath, content in files.items():
            module = filepath.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            lines = content.count("\n") + 1

            # Count churn indicators
            todo_count = len(re.findall(r'TODO|FIXME|HACK|XXX|WORKAROUND', content))
            change_markers = len(re.findall(r'CHANGED|UPDATED|MODIFIED|TEMPORARY|DEPRECATED', content, re.I))
            complexity = self._estimate_complexity(content)

            # Incoming dependencies (how many things depend on this)
            incoming = sum(1 for deps in module_deps.values() if module in deps)
            outgoing = len(module_deps.get(module, set()))

            hotspot_score = (
                lines * 0.01 +
                complexity * 2 +
                todo_count * 5 +
                change_markers * 3 +
                incoming * 8 +
                outgoing * 2
            )

            if hotspot_score > 15:
                hotspots.append({
                    "module": module,
                    "file": filepath,
                    "hotspot_score": round(hotspot_score, 1),
                    "lines_of_code": lines,
                    "complexity": complexity,
                    "todo_count": todo_count,
                    "incoming_deps": incoming,
                    "outgoing_deps": outgoing,
                    "risk": "critical" if hotspot_score > 60 else "high" if hotspot_score > 35 else "medium",
                })

        return sorted(hotspots, key=lambda h: -h["hotspot_score"])[:20]

    def _estimate_complexity(self, content: str) -> int:
        """Estimate cyclomatic complexity."""
        control = len(re.findall(r'\b(if|elif|for|while|except|with|case|and|or)\b', content))
        nesting = max((len(l) - len(l.lstrip())) // 4 for l in content.split("\n") if l.strip()) if content.strip() else 0
        return control + nesting * 2

    def _analyze_change_coupling(self, files: dict) -> list:
        """Analyze which files tend to change together."""
        # Heuristic: files that import each other or share dependencies
        coupling = []
        file_list = list(files.keys())

        for i, (f1, c1) in enumerate(files.items()):
            m1 = f1.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            imports1 = set(re.findall(r'from\s+([\w.]+)\s+import|import\s+([\w.]+)', c1, re.MULTILINE))
            imports1 = set(imp[0] or imp[1] for imp in imports1)

            for f2, c2 in list(files.items())[i+1:]:
                m2 = f2.rsplit("/", 1)[-1].rsplit(".", 1)[0]
                imports2 = set(re.findall(r'from\s+([\w.]+)\s+import|import\s+([\w.]+)', c2, re.MULTILINE))
                imports2 = set(imp[0] or imp[1] for imp in imports2)

                common = imports1 & imports2
                if len(common) >= 3:
                    coupling.append({
                        "files": [m1, m2],
                        "shared_dependencies": sorted(common)[:10],
                        "coupling_strength": len(common),
                    })

        return sorted(coupling, key=lambda c: -c["coupling_strength"])[:15]

    def _identify_risk_zones(self, files: dict, module_deps: dict) -> list:
        """Identify high-risk code zones."""
        zones = []
        for filepath, content in files.items():
            module = filepath.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            risks = []

            # Check for dangerous patterns
            if re.search(r'eval\s*\(|exec\s*\(', content):
                risks.append(("code_execution", "critical"))
            if re.search(r'pickle\.loads?\s*\(', content):
                risks.append(("unsafe_deserialization", "high"))
            if re.search(r'os\.system\s*\(|subprocess.*shell=True', content):
                risks.append(("shell_injection", "critical"))
            if re.search(r'#\s*type:\s*ignore|#\s*nosec|#\s*noqa', content):
                risks.append(("suppressed_warnings", "medium"))
            if re.search(r'global\s+\w+', content, re.MULTILINE):
                risks.append(("global_state", "medium"))
            if re.search(r'time\.sleep|threading\.sleep', content):
                risks.append(("blocking_call", "medium"))

            if risks:
                max_severity = max(risks, key=lambda r: {"critical": 4, "high": 3, "medium": 2, "low": 1}.get(r[1], 0))
                zones.append({
                    "module": module,
                    "file": filepath,
                    "risks": [{"type": r[0], "severity": r[1]} for r in risks],
                    "max_severity": max_severity[1],
                    "risk_count": len(risks),
                })

        return sorted(zones, key=lambda z: -z["risk_count"])[:20]

    def _detect_test_gaps(self, files: dict) -> list:
        """Detect modules without corresponding tests."""
        test_files = set()
        source_files = set()

        for filepath in files:
            name = filepath.rsplit("/", 1)[-1]
            if name.startswith("test_") or name.endswith("_test.py") or "/test" in filepath.lower():
                test_files.add(name.replace("test_", "").replace("_test.py", ".py"))
            elif name.endswith(".py") and not name.startswith("__"):
                source_files.add(name)

        gaps = []
        for src in source_files:
            test_name = f"test_{src}"
            test_name2 = src.replace(".py", "_test.py")
            if test_name not in test_files and test_name2 not in test_files:
                gaps.append({
                    "module": src,
                    "missing_test": test_name,
                    "severity": "high" if src not in ("__init__.py", "setup.py", "config.py") else "low",
                })

        return sorted(gaps, key=lambda g: 0 if g["severity"] == "high" else 1)[:20]

    def _calculate_stability(self, files: dict, module_deps: dict) -> dict:
        """Calculate module stability metrics."""
        stability = {}
        for module, deps in module_deps.items():
            ca = sum(1 for d in module_deps.values() if module in d)  # afferent
            ce = len(deps)  # efferent
            if ca + ce > 0:
                stability[module] = {
                    "instability": round(ce / (ca + ce), 3),
                    "afferent": ca,
                    "efferent": ce,
                    "stable": ca > ce,
                }

        return {
            "modules": dict(sorted(stability.items(), key=lambda x: x[1]["instability"])[:20]),
            "most_stable": sorted(stability.items(), key=lambda x: x[1]["instability"])[:5],
            "least_stable": sorted(stability.items(), key=lambda x: -x[1]["instability"])[:5],
        }

    def _generate_recommendations(self, hotspots, risk_zones, test_gaps) -> list:
        """Generate change impact recommendations."""
        recs = []
        critical_hotspots = [h for h in hotspots if h.get("risk") == "critical"]
        if critical_hotspots:
            recs.append({
                "priority": "high",
                "action": "Refactor critical hotspots",
                "details": f"{len(critical_hotspots)} modules are critical hotspots",
                "modules": [h["module"] for h in critical_hotspots[:3]],
            })

        critical_risks = [z for z in risk_zones if z.get("max_severity") == "critical"]
        if critical_risks:
            recs.append({
                "priority": "critical",
                "action": "Address critical security risks",
                "details": f"{len(critical_risks)} modules have critical risk patterns",
            })

        high_gaps = [g for g in test_gaps if g.get("severity") == "high"]
        if len(high_gaps) > 3:
            recs.append({
                "priority": "medium",
                "action": "Add missing tests",
                "details": f"{len(high_gaps)} source modules lack test coverage",
            })

        return recs
