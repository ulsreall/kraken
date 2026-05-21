"""
KRAKEN Knowledge Summarizer Agent

Generates natural language summaries of modules, classes, and functions.
Extracts documentation quality, identifies knowledge gaps.

Estimated tokens: ~22,000 per full analysis
Daily capacity: ~10M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class KnowledgeSummarizer:
    """Generates knowledge summaries for code components."""

    async def analyze(self, code: str, context: dict) -> dict:
        """Generate knowledge summaries for the codebase.

        Performs:
        - Module-level summary generation
        - Class purpose identification
        - Function behavior description
        - Documentation quality assessment
        - Knowledge gap identification
        - README/documentation analysis

        Estimated tokens per run: ~22,000
        """
        files = context.get("files", {})

        module_summaries = self._summarize_modules(files)
        class_summaries = self._summarize_classes(files)
        doc_quality = self._assess_documentation(files)
        knowledge_gaps = self._identify_knowledge_gaps(files)
        readme_analysis = self._analyze_readme(files)
        complexity_narrative = self._generate_complexity_narrative(files)

        return {
            "module_summaries": module_summaries,
            "class_summaries": class_summaries,
            "documentation_quality": doc_quality,
            "knowledge_gaps": knowledge_gaps,
            "readme_analysis": readme_analysis,
            "complexity_narrative": complexity_narrative,
            "overall_score": self._compute_knowledge_score(doc_quality, knowledge_gaps),
        }

    def _summarize_modules(self, files: dict) -> list:
        """Generate summaries for each module."""
        summaries = []
        for filepath, content in files.items():
            lines = content.split("\n")
            total_lines = len(lines)
            module_name = filepath.rsplit("/", 1)[-1].rsplit(".", 1)[0]

            # Extract docstring
            docstring = self._extract_module_docstring(content)

            # Count components
            classes = re.findall(r'^class\s+(\w+)', content, re.MULTILINE)
            functions = re.findall(r'^(?:async\s+)?def\s+(\w+)', content, re.MULTILINE)
            public_funcs = [f for f in functions if not f.startswith("_")]
            imports = re.findall(r'^(?:from|import)\s+', content, re.MULTILINE)

            # Identify module purpose from name and content
            purpose = self._infer_purpose(module_name, content, filepath)

            # Key dependencies
            deps = re.findall(r'from\s+([\w.]+)\s+import|import\s+([\w.]+)', content, re.MULTILINE)
            dep_names = list(set(d[0] or d[1] for d in deps))[:10]

            summaries.append({
                "module": module_name,
                "file": filepath,
                "purpose": purpose,
                "docstring": docstring,
                "lines_of_code": total_lines,
                "class_count": len(classes),
                "function_count": len(public_funcs),
                "import_count": len(imports),
                "key_dependencies": dep_names,
                "has_init": "__init__" in filepath or module_name == "__init__",
                "summary": self._generate_module_summary(module_name, purpose, classes, public_funcs, total_lines),
            })

        return sorted(summaries, key=lambda s: -s["lines_of_code"])

    def _summarize_classes(self, files: dict) -> list:
        """Generate summaries for each class."""
        summaries = []
        for filepath, content in files.items():
            # Find class blocks
            class_pattern = re.compile(
                r'^class\s+(\w+)(?:\(([^)]*)\))?\s*(?::[^\n]*)?\n(.*?)(?=\nclass\s|\Z)',
                re.MULTILINE | re.DOTALL
            )
            for match in class_pattern.finditer(content):
                name = match.group(1)
                bases = [b.strip() for b in match.group(2).split(",")] if match.group(2) else []
                body = match.group(3)

                # Extract class docstring
                doc_match = re.search(r'^\s+"""(.*?)"""', body, re.DOTALL)
                docstring = doc_match.group(1).strip() if doc_match else None

                # Methods
                methods = re.findall(r'^\s+def\s+(\w+)\s*\(', body, re.MULTILINE)
                public_methods = [m for m in methods if not m.startswith("_")]
                private_methods = [m for m in methods if m.startswith("_") and not m.startswith("__")]
                dunder_methods = [m for m in methods if m.startswith("__")]

                # Class attributes
                class_attrs = re.findall(r'^\s+(\w+)\s*=\s*', body, re.MULTILINE)

                # Design pattern hints
                pattern = self._detect_class_pattern(name, methods, bases)

                summaries.append({
                    "class_name": name,
                    "file": filepath,
                    "bases": bases,
                    "docstring": docstring,
                    "methods": methods,
                    "public_methods": public_methods,
                    "private_methods": private_methods,
                    "dunder_methods": dunder_methods,
                    "class_attributes": class_attrs[:10],
                    "detected_pattern": pattern,
                    "summary": self._generate_class_summary(name, bases, public_methods, docstring, pattern),
                })

        return summaries

    def _infer_purpose(self, module_name: str, content: str, filepath: str) -> str:
        """Infer the purpose of a module from its name and content."""
        purpose_hints = {
            "config": "Configuration management and settings",
            "models": "Data models and entity definitions",
            "views": "HTTP request handlers and views",
            "routes": "URL routing and endpoint definitions",
            "utils": "Utility functions and helpers",
            "helpers": "Helper functions for common operations",
            "services": "Business logic and service layer",
            "controllers": "Request controllers and orchestration",
            "middleware": "Request/response middleware processing",
            "serializers": "Data serialization and deserialization",
            "validators": "Input validation and verification",
            "auth": "Authentication and authorization",
            "test": "Test suite and test utilities",
            "migration": "Database migration scripts",
            "schema": "Database schema definitions",
            "api": "API endpoint definitions",
            "cli": "Command-line interface",
            "db": "Database operations and queries",
            "cache": "Caching layer implementation",
            "logger": "Logging configuration and utilities",
            "scheduler": "Task scheduling and cron jobs",
            "worker": "Background task processing",
            "client": "External service client wrappers",
            "parser": "Data parsing and processing",
            "encoder": "Data encoding and decoding",
            "manager": "Resource management and lifecycle",
            "factory": "Object creation and factory patterns",
            "repository": "Data access and repository pattern",
            "handler": "Event or request handlers",
            "dispatcher": "Event dispatching and routing",
        }

        for keyword, desc in purpose_hints.items():
            if keyword in module_name.lower():
                return desc

        # Infer from content
        if re.search(r'@app\.route|@router\.', content):
            return "Web API endpoint definitions"
        if re.search(r'class\s+\w+Model\b', content):
            return "Data model definitions"
        if re.search(r'class\s+\w+Test', content):
            return "Test suite"
        if "flask" in content.lower() or "fastapi" in content.lower():
            return "Web application setup and configuration"

        return f"Module: {module_name}"

    def _extract_module_docstring(self, content: str) -> str:
        """Extract module-level docstring."""
        match = re.match(r'^\s*(?:#[^\n]*\n)*\s*"""(.*?)"""', content, re.DOTALL)
        if not match:
            match = re.match(r"^\s*(?:#[^\n]*\n)*\s*'''(.*?)'''", content, re.DOTALL)
        return match.group(1).strip() if match else None

    def _generate_module_summary(self, name, purpose, classes, functions, lines) -> str:
        """Generate a natural language summary for a module."""
        parts = [f"{name}: {purpose}."]
        if classes:
            parts.append(f"Defines {len(classes)} class(es): {', '.join(classes[:5])}.")
        if functions:
            parts.append(f"Contains {len(functions)} public function(s).")
        if lines > 500:
            parts.append("Large module - consider splitting.")
        return " ".join(parts)

    def _generate_class_summary(self, name, bases, methods, docstring, pattern) -> str:
        """Generate a natural language summary for a class."""
        parts = []
        if docstring:
            parts.append(docstring.split("\n")[0][:200])
        else:
            parts.append(f"Class {name}")
            if bases:
                parts.append(f"extends {', '.join(bases)}")
            parts.append(f"with {len(methods)} method(s)")
        if pattern:
            parts.append(f"[Pattern: {pattern}]")
        return ". ".join(parts)

    def _detect_class_pattern(self, name, methods, bases) -> str:
        """Detect design pattern from class characteristics."""
        name_lower = name.lower()
        if "factory" in name_lower:
            return "Factory"
        if "singleton" in name_lower or "_instance" in str(methods):
            return "Singleton"
        if "observer" in name_lower or "listener" in name_lower:
            return "Observer"
        if "strategy" in name_lower:
            return "Strategy"
        if "builder" in name_lower:
            return "Builder"
        if "repository" in name_lower or "repo" in name_lower:
            return "Repository"
        if "adapter" in name_lower:
            return "Adapter"
        if "middleware" in name_lower:
            return "Middleware"
        if "controller" in name_lower:
            return "Controller"
        if "serializer" in name_lower:
            return "Serializer"
        return None

    def _assess_documentation(self, files: dict) -> dict:
        """Assess documentation quality across the codebase."""
        total_modules = 0
        documented_modules = 0
        total_functions = 0
        documented_functions = 0
        total_classes = 0
        documented_classes = 0
        inline_comments = 0
        comment_lines = 0

        for filepath, content in files.items():
            total_modules += 1
            if self._extract_module_docstring(content):
                documented_modules += 1

            lines = content.split("\n")
            for line in lines:
                stripped = line.strip()
                if stripped.startswith("#"):
                    comment_lines += 1

            # Functions
            func_pattern = re.compile(r'^(\s*)(?:async\s+)?def\s+(\w+)\s*\([^)]*\)\s*(?:->[^:]*)?:\s*\n(\s+)(.*?)(?=\n\S|\Z)', re.MULTILINE | re.DOTALL)
            for match in func_pattern.finditer(content):
                total_functions += 1
                body = match.group(4)
                if '"""' in body[:100] or "'''" in body[:100]:
                    documented_functions += 1

            # Classes
            class_pattern = re.compile(r'^class\s+\w+.*?:\s*\n(.*?)(?=\nclass\s|\Z)', re.MULTILINE | re.DOTALL)
            for match in class_pattern.finditer(content):
                total_classes += 1
                body = match.group(1)
                if '"""' in body[:200] or "'''" in body[:200]:
                    documented_classes += 1

        return {
            "module_doc_rate": round(documented_modules / max(total_modules, 1), 3),
            "function_doc_rate": round(documented_functions / max(total_functions, 1), 3),
            "class_doc_rate": round(documented_classes / max(total_classes, 1), 3),
            "comment_density": round(comment_lines / max(sum(c.count("\n") for c in files.values()), 1), 4),
            "total_documented": documented_modules + documented_functions + documented_classes,
            "total_undocumented": (
                (total_modules - documented_modules) +
                (total_functions - documented_functions) +
                (total_classes - documented_classes)
            ),
        }

    def _identify_knowledge_gaps(self, files: dict) -> list:
        """Identify areas lacking documentation or clarity."""
        gaps = []
        for filepath, content in files.items():
            module_name = filepath.rsplit("/", 1)[-1]
            if not self._extract_module_docstring(content) and not filepath.endswith("__init__.py"):
                gaps.append({
                    "type": "missing_module_doc",
                    "file": filepath,
                    "severity": "medium",
                    "suggestion": f"Add module-level docstring to {module_name}",
                })

            # Complex functions without docs
            func_pattern = re.compile(r'^(?:async\s+)?def\s+(\w+)\s*\([^)]*\)\s*:.*?\n(.*?)(?=\n(?:async\s+)?def\s|\nclass\s|\Z)', re.MULTILINE | re.DOTALL)
            for match in func_pattern.finditer(content):
                name = match.group(1)
                body = match.group(2)
                if '"""' not in body[:150] and "'''" not in body[:150]:
                    # Check if complex enough to need docs
                    control_flow = len(re.findall(r'\b(if|for|while|try|except)\b', body))
                    if control_flow > 3:
                        gaps.append({
                            "type": "undocumented_complex_function",
                            "file": filepath,
                            "function": name,
                            "complexity": control_flow,
                            "severity": "high" if control_flow > 6 else "medium",
                            "suggestion": f"Add docstring to complex function {name}()",
                        })

        return sorted(gaps, key=lambda g: 0 if g["severity"] == "high" else 1)[:30]

    def _analyze_readme(self, files: dict) -> dict:
        """Analyze README and documentation files."""
        readme_content = None
        doc_files = []
        for filepath, content in files.items():
            name = filepath.rsplit("/", 1)[-1].upper()
            if name.startswith("README"):
                readme_content = content
            if name.endswith(".MD") or name.endswith(".RST"):
                doc_files.append(filepath)

        analysis = {"has_readme": readme_content is not None, "doc_files": doc_files}

        if readme_content:
            sections = re.findall(r'^#+\s+(.+)', readme_content, re.MULTILINE)
            analysis["sections"] = sections
            analysis["has_installation"] = bool(re.search(r'install|setup|getting.started', readme_content, re.I))
            analysis["has_usage"] = bool(re.search(r'usage|example|quick.start', readme_content, re.I))
            analysis["has_api_docs"] = bool(re.search(r'api|endpoint|reference', readme_content, re.I))
            analysis["has_contributing"] = bool(re.search(r'contribut', readme_content, re.I))
            analysis["length"] = len(readme_content)
            analysis["quality"] = "good" if len(sections) >= 3 and analysis["has_installation"] else "basic"

        return analysis

    def _generate_complexity_narrative(self, files: dict) -> dict:
        """Generate narrative about codebase complexity."""
        hotspots = []
        for filepath, content in files.items():
            lines = content.count("\n") + 1
            classes = len(re.findall(r'^class\s+', content, re.MULTILINE))
            functions = len(re.findall(r'^(?:async\s+)?def\s+', content, re.MULTILINE))
            nesting = max((len(l) - len(l.lstrip())) // 4 for l in content.split("\n") if l.strip()) if content.strip() else 0

            complexity = lines * 0.1 + classes * 5 + functions * 2 + nesting * 10
            if complexity > 50:
                hotspots.append({
                    "file": filepath,
                    "lines": lines,
                    "classes": classes,
                    "functions": functions,
                    "max_nesting": nesting,
                    "complexity_score": round(complexity, 1),
                })

        return {
            "hotspots": sorted(hotspots, key=lambda h: -h["complexity_score"])[:10],
            "total_complexity": sum(h["complexity_score"] for h in hotspots),
            "recommendation": "Consider refactoring top complexity hotspots" if hotspots else "Code complexity is well-managed",
        }

    def _compute_knowledge_score(self, doc_quality: dict, gaps: list) -> dict:
        """Compute overall knowledge documentation score."""
        score = 50
        score += doc_quality["module_doc_rate"] * 20
        score += doc_quality["function_doc_rate"] * 15
        score += doc_quality["class_doc_rate"] * 10
        score -= len(gaps) * 2

        score = min(100, max(0, score))
        return {
            "score": round(score, 1),
            "grade": "A" if score >= 80 else "B" if score >= 60 else "C" if score >= 40 else "D",
        }
