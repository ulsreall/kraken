"""
KRAKEN Onboarding Generator Agent

Generates developer onboarding guides, architecture documentation, quickstart guides,
and codebase navigation maps.

Estimated tokens: ~16,000 per full analysis
Daily capacity: ~7M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class OnboardingGenerator:
    """Generates developer onboarding documentation."""

    async def analyze(self, code: str, context: dict) -> dict:
        """Generate onboarding documentation for the codebase.

        Performs:
        - Project overview generation
        - Architecture guide creation
        - Quickstart guide generation
        - Module map creation
        - Development workflow documentation
        - Common tasks guide

        Estimated tokens per run: ~16,000
        """
        files = context.get("files", {})
        project_name = context.get("project_name", "project")

        overview = self._generate_overview(files, project_name)
        architecture_guide = self._generate_architecture_guide(files)
        quickstart = self._generate_quickstart(files, project_name)
        module_map = self._generate_module_map(files)
        dev_workflow = self._generate_dev_workflow(files)
        common_tasks = self._identify_common_tasks(files)
        glossary = self._build_glossary(files)

        return {
            "project_overview": overview,
            "architecture_guide": architecture_guide,
            "quickstart_guide": quickstart,
            "module_map": module_map,
            "development_workflow": dev_workflow,
            "common_tasks": common_tasks,
            "glossary": glossary,
            "onboarding_checklist": self._generate_checklist(files),
        }

    def _generate_overview(self, files: dict, project_name: str) -> dict:
        """Generate high-level project overview."""
        total_lines = sum(c.count("\n") + 1 for c in files.values())
        total_files = len(files)
        languages = defaultdict(int)
        for f in files:
            ext = f.rsplit(".", 1)[-1] if "." in f else "unknown"
            languages[ext] += 1

        # Detect frameworks
        all_code = "\n".join(files.values())
        frameworks = []
        framework_patterns = {
            "Flask": r'from flask import|import flask',
            "FastAPI": r'from fastapi import|import fastapi',
            "Django": r'from django|import django',
            "Express": r'express\(\)|require\([\'"]express[\'"]\)',
            "React": r'from react|import React|react-dom',
            "Vue": r'from vue|import Vue',
            "Angular": r'@angular|from @angular',
            "SQLAlchemy": r'from sqlalchemy|import sqlalchemy',
            "Celery": r'from celery|import celery',
            "Redis": r'from redis|import redis',
            "pytest": r'import pytest|from pytest',
            "unittest": r'import unittest|from unittest',
        }
        for name, pattern in framework_patterns.items():
            if re.search(pattern, all_code, re.I):
                frameworks.append(name)

        # Detect entry points
        entry_points = []
        for filepath, content in files.items():
            if re.search(r'if\s+__name__\s*==\s*["\']__main__["\']', content):
                entry_points.append(filepath)
            if re.search(r'app\.run\(|uvicorn\.run|gunicorn', content):
                entry_points.append(filepath)

        return {
            "project_name": project_name,
            "description": f"{project_name} - A software project with {total_files} source files",
            "total_files": total_files,
            "total_lines": total_lines,
            "languages": dict(languages),
            "frameworks": frameworks,
            "entry_points": entry_points,
            "estimated_size": "small" if total_lines < 1000 else "medium" if total_lines < 10000 else "large" if total_lines < 50000 else "enterprise",
        }

    def _generate_architecture_guide(self, files: dict) -> dict:
        """Generate architecture documentation."""
        # Detect directory structure
        dirs = set()
        for filepath in files:
            parts = filepath.replace("\\", "/").split("/")
            for i in range(1, len(parts)):
                dirs.add("/".join(parts[:i]))

        # Classify directories
        dir_purposes = {}
        purpose_keywords = {
            "src": "Source code",
            "lib": "Library code",
            "tests": "Test suite",
            "test": "Test suite",
            "api": "API layer",
            "models": "Data models",
            "views": "View layer",
            "controllers": "Controller layer",
            "services": "Service layer",
            "utils": "Utilities",
            "helpers": "Helper functions",
            "config": "Configuration",
            "scripts": "Scripts and automation",
            "docs": "Documentation",
            "static": "Static assets",
            "templates": "Templates",
            "middleware": "Middleware",
            "routes": "Routing",
            "db": "Database layer",
            "migrations": "Database migrations",
        }

        for d in sorted(dirs):
            for keyword, purpose in purpose_keywords.items():
                if keyword in d.lower():
                    dir_purposes[d] = purpose
                    break

        # Identify layers
        layers = {
            "presentation": [d for d, p in dir_purposes.items() if p in ("View layer", "Templates", "Static assets")],
            "business": [d for d, p in dir_purposes.items() if p in ("Service layer", "Controller layer")],
            "data": [d for d, p in dir_purposes.items() if p in ("Data models", "Database layer", "Database migrations")],
            "infrastructure": [d for d, p in dir_purposes.items() if p in ("Configuration", "Utilities", "Helper functions")],
        }

        return {
            "directory_structure": dir_purposes,
            "architectural_layers": {k: v for k, v in layers.items() if v},
            "layer_description": "The project follows a layered architecture pattern with separation of concerns.",
            "data_flow": "Request → Presentation → Business Logic → Data Access → Database",
            "key_directories": sorted(dir_purposes.items())[:15],
        }

    def _generate_quickstart(self, files: dict, project_name: str) -> dict:
        """Generate quickstart guide."""
        # Detect package manager
        has_requirements = any("requirements" in f.lower() for f in files)
        has_package_json = any("package.json" in f.lower() for f in files)
        has_makefile = any(f.endswith("Makefile") for f in files)
        has_docker = any("dockerfile" in f.lower() for f in files)
        has_pyproject = any("pyproject.toml" in f.lower() for f in files)

        steps = []

        if has_requirements:
            steps.append({"step": 1, "action": "Install dependencies", "command": "pip install -r requirements.txt"})
        if has_package_json:
            steps.append({"step": 1, "action": "Install dependencies", "command": "npm install"})
        if has_pyproject:
            steps.append({"step": 1, "action": "Install project", "command": "pip install -e ."})
        if has_docker:
            steps.append({"step": len(steps) + 1, "action": "Build Docker image", "command": "docker build -t {}.".format(project_name)})

        # Find test commands
        if has_makefile:
            steps.append({"step": len(steps) + 1, "action": "Run tests", "command": "make test"})
        else:
            steps.append({"step": len(steps) + 1, "action": "Run tests", "command": "pytest"})

        # Find run command
        for filepath, content in files.items():
            if re.search(r'app\.run\(', content):
                steps.append({"step": len(steps) + 1, "action": "Start the server", "command": f"python {filepath}"})
                break
            if re.search(r'uvicorn\.run', content):
                steps.append({"step": len(steps) + 1, "action": "Start the server", "command": "uvicorn main:app --reload"})
                break

        return {
            "prerequisites": ["Python 3.9+", "pip or poetry"] if has_requirements or has_pyproject else ["Node.js 18+", "npm"],
            "steps": steps,
            "environment_setup": "Copy .env.example to .env and configure your settings.",
        }

    def _generate_module_map(self, files: dict) -> list:
        """Generate a navigable module map."""
        modules = []
        for filepath, content in files.items():
            if filepath.endswith("__init__.py"):
                continue
            module_name = filepath.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            classes = re.findall(r'^class\s+(\w+)', content, re.MULTILINE)
            functions = [f for f in re.findall(r'^(?:async\s+)?def\s+(\w+)', content, re.MULTILINE) if not f.startswith("_")]
            lines = content.count("\n") + 1

            importance = "core" if len(classes) > 2 or lines > 200 else "support" if lines > 50 else "utility"

            modules.append({
                "name": module_name,
                "file": filepath,
                "classes": classes[:5],
                "key_functions": functions[:8],
                "lines": lines,
                "importance": importance,
            })

        return sorted(modules, key=lambda m: -m["lines"])[:30]

    def _generate_dev_workflow(self, files: dict) -> dict:
        """Generate development workflow documentation."""
        workflow = {
            "branching": "Use feature branches, create PRs for review",
            "testing": "Run tests before committing: pytest or make test",
            "linting": "Follow PEP 8 for Python, ESLint for JavaScript",
        }

        has_ci = any(ci in f.lower() for f in files for ci in [".github", "ci.yml", "jenkinsfile", ".gitlab-ci"])
        if has_ci:
            workflow["ci_cd"] = "CI/CD pipeline is configured. Tests run automatically on push."

        has_pre_commit = any("pre-commit" in f.lower() for f in files)
        if has_pre_commit:
            workflow["pre_commit"] = "Pre-commit hooks are configured. Run: pre-commit install"

        return workflow

    def _identify_common_tasks(self, files: dict) -> list:
        """Identify common development tasks from codebase patterns."""
        tasks = []

        # Check for common patterns
        all_code = "\n".join(files.values())
        if re.search(r'migration|migrate', all_code, re.I):
            tasks.append({
                "task": "Run database migrations",
                "command": "python manage.py migrate" if "django" in all_code.lower() else "alembic upgrade head",
            })
        if re.search(r'celery|task\.delay|@shared_task', all_code, re.I):
            tasks.append({
                "task": "Start background worker",
                "command": "celery -A app worker -l info",
            })
        if re.search(r'@app\.route|@router\.', all_code):
            tasks.append({
                "task": "Add a new API endpoint",
                "steps": ["Create handler function", "Add route decorator", "Add tests"],
            })

        return tasks

    def _build_glossary(self, files: dict) -> list:
        """Build a glossary of domain terms found in code."""
        # Extract capitalized identifiers as potential domain terms
        terms = set()
        for content in files.values():
            # Class names as domain terms
            classes = re.findall(r'class\s+([A-Z][a-zA-Z]+)', content)
            terms.update(classes)

        glossary = []
        for term in sorted(terms)[:30]:
            glossary.append({
                "term": term,
                "type": "class/entity",
                "definition": f"See class {term} in source code",
            })

        return glossary

    def _generate_checklist(self, files: dict) -> list:
        """Generate onboarding checklist."""
        checklist = [
            {"item": "Read project README", "priority": "high"},
            {"item": "Set up development environment", "priority": "high"},
            {"item": "Install dependencies", "priority": "high"},
            {"item": "Run test suite", "priority": "high"},
            {"item": "Review architecture documentation", "priority": "medium"},
            {"item": "Explore module map", "priority": "medium"},
            {"item": "Understand data flow", "priority": "medium"},
            {"item": "Review coding standards", "priority": "medium"},
        ]

        has_docker = any("dockerfile" in f.lower() for f in files)
        if has_docker:
            checklist.append({"item": "Set up Docker environment", "priority": "medium"})

        has_ci = any(ci in f.lower() for f in files for ci in [".github", "ci.yml"])
        if has_ci:
            checklist.append({"item": "Understand CI/CD pipeline", "priority": "low"})

        return checklist
