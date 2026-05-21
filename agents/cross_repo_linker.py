"""
KRAKEN Cross-Repo Linker Agent

Analyzes multi-repository dependencies, shared libraries, version synchronization,
and cross-repo impact analysis.

Estimated tokens: ~18,000 per full analysis
Daily capacity: ~8M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class CrossRepoLinker:
    """Links and analyzes cross-repository dependencies."""

    # Common shared library indicators
    SHARED_LIB_PATTERNS = [
        r'shared[_-]?(lib|utils|common|core|types|models|config)',
        r'common[_-]?(lib|utils|core|types|models)',
        r'internal[_-]?(lib|pkg|api)',
        r'(lib|pkg|sdk)[\w]*',
    ]

    # Version specification patterns
    VERSION_PATTERNS = {
        "semver": r'(\d+)\.(\d+)\.(\d+)(?:-[\w.]+)?(?:\+[\w.]+)?',
        "npm_range": r'[\^~>=<]*\d+\.\d+\.\d+',
        "pip_spec": r'[><=!~]+\s*\d+\.\d+',
        "go_module": r'v\d+\.\d+\.\d+',
    }

    async def analyze(self, code: str, context: dict) -> dict:
        """Analyze cross-repository dependencies and linkages.

        Performs:
        - Shared library detection
        - External package analysis
        - Version constraint mapping
        - Cross-repo dependency identification
        - Version sync status checking
        - Monorepo structure detection

        Estimated tokens per run: ~18,000
        """
        files = context.get("files", {})
        project_path = context.get("project_path", "")

        external_deps = self._extract_external_deps(files)
        shared_libs = self._detect_shared_libraries(files)
        version_specs = self._extract_version_specs(files)
        mono_repo = self._detect_monorepo(files, project_path)
        internal_packages = self._find_internal_packages(files)
        dependency_sources = self._analyze_dependency_sources(files)
        ecosystem = self._identify_ecosystem(files)

        return {
            "external_dependencies": external_deps,
            "shared_libraries": shared_libs,
            "version_specifications": version_specs,
            "monorepo_analysis": mono_repo,
            "internal_packages": internal_packages,
            "dependency_sources": dependency_sources,
            "ecosystem": ecosystem,
            "sync_recommendations": self._generate_sync_recommendations(version_specs, external_deps),
            "cross_repo_risks": self._assess_cross_repo_risks(external_deps, version_specs),
        }

    def _extract_external_deps(self, files: dict) -> list:
        """Extract all external dependencies."""
        deps = defaultdict(lambda: {"sources": [], "versions": [], "type": "unknown"})

        for filepath, content in files.items():
            filename = filepath.rsplit("/", 1)[-1].lower()

            # Python requirements
            if "requirements" in filename:
                for match in re.finditer(r'^([\w_-]+)\s*([><=!~]+\s*[\d.]+)?', content, re.MULTILINE):
                    name = match.group(1).strip()
                    version = match.group(2).strip() if match.group(2) else None
                    if name and not name.startswith("#") and not name.startswith("-"):
                        deps[name]["sources"].append(filepath)
                        if version:
                            deps[name]["versions"].append(version)
                        deps[name]["type"] = "pip"

            # pyproject.toml
            if "pyproject" in filename:
                for match in re.finditer(r'"([\w_-]+)(?:\s*([><=!~]+\s*[\d.]+))?"', content):
                    name = match.group(1)
                    version = match.group(2) if match.group(2) else None
                    if name and not name.startswith("-"):
                        deps[name]["sources"].append(filepath)
                        if version:
                            deps[name]["versions"].append(version)
                        deps[name]["type"] = "pip"

            # package.json
            if "package.json" in filename:
                import json
                try:
                    pkg = json.loads(content)
                    for section in ["dependencies", "devDependencies", "peerDependencies"]:
                        for name, version in pkg.get(section, {}).items():
                            deps[name]["sources"].append(filepath)
                            deps[name]["versions"].append(version)
                            deps[name]["type"] = "npm"
                except Exception:
                    pass

            # Go modules
            if "go.mod" in filename:
                for match in re.finditer(r'^\s+([\w./@-]+)\s+(v[\d.]+)', content, re.MULTILINE):
                    name, version = match.groups()
                    deps[name]["sources"].append(filepath)
                    deps[name]["versions"].append(version)
                    deps[name]["type"] = "go"

            # Rust Cargo
            if "cargo.toml" in filename:
                for match in re.finditer(r'(\w[\w-]*)\s*=\s*"([^"]+)"', content):
                    name, version = match.groups()
                    deps[name]["sources"].append(filepath)
                    deps[name]["versions"].append(version)
                    deps[name]["type"] = "cargo"

        result = []
        for name, info in deps.items():
            result.append({
                "name": name,
                "type": info["type"],
                "sources": list(set(info["sources"])),
                "versions": list(set(info["versions"])),
                "version_count": len(set(info["versions"])),
                "has_conflict": len(set(info["versions"])) > 1,
            })

        return sorted(result, key=lambda d: -d["version_count"])[:50]

    def _detect_shared_libraries(self, files: dict) -> list:
        """Detect shared library usage."""
        shared = []
        all_code = "\n".join(files.values())

        for pattern in self.SHARED_LIB_PATTERNS:
            matches = re.findall(pattern, all_code, re.I)
            if matches:
                for match in set(matches):
                    shared.append({
                        "library": match if isinstance(match, str) else match[0],
                        "occurrences": all_code.lower().count(match.lower() if isinstance(match, str) else match[0].lower()),
                    })

        # Deduplicate
        seen = set()
        unique = []
        for s in shared:
            if s["library"] not in seen:
                seen.add(s["library"])
                unique.append(s)

        return sorted(unique, key=lambda s: -s["occurrences"])[:20]

    def _extract_version_specs(self, files: dict) -> list:
        """Extract version specifications from all config files."""
        specs = []
        for filepath, content in files.items():
            filename = filepath.rsplit("/", 1)[-1].lower()
            if any(kw in filename for kw in ["requirements", "package.json", "go.mod", "cargo.toml", "pyproject", "gemfile", "pom.xml"]):
                for name, pattern in self.VERSION_PATTERNS.items():
                    for match in re.finditer(pattern, content):
                        specs.append({
                            "file": filepath,
                            "version_format": name,
                            "raw": match.group(0),
                            "position": match.start(),
                        })

        return specs[:50]

    def _detect_monorepo(self, files: dict, project_path: str) -> dict:
        """Detect if this is a monorepo structure."""
        packages = set()
        workspaces = []

        for filepath in files:
            parts = filepath.replace("\\", "/").split("/")
            # Check for workspace indicators
            if "packages/" in filepath or "apps/" in filepath or "libs/" in filepath:
                for i, part in enumerate(parts):
                    if part in ("packages", "apps", "libs") and i + 1 < len(parts):
                        packages.add(parts[i + 1])

            # Check for nested package.json or setup.py
            if parts[-1] in ("package.json", "setup.py", "pyproject.toml", "Cargo.toml"):
                if len(parts) > 2:
                    workspaces.append("/".join(parts[:-1]))

        is_monorepo = len(packages) > 1 or len(workspaces) > 2

        return {
            "is_monorepo": is_monorepo,
            "packages": sorted(packages)[:20],
            "workspace_count": len(workspaces),
            "workspaces": sorted(workspaces)[:15],
        }

    def _find_internal_packages(self, files: dict) -> list:
        """Find internal packages that might be shared."""
        packages = {}

        for filepath, content in files.items():
            if filepath.endswith("__init__.py"):
                package_dir = filepath.rsplit("/", 1)[0]
                package_name = package_dir.rsplit("/", 1)[-1]
                # Count exports
                alls = re.findall(r'__all__\s*=\s*\[([^\]]+)\]', content)
                exports = []
                if alls:
                    exports = [e.strip().strip("'\"") for e in alls[0].split(",")]
                imports = re.findall(r'from\s+\.\w+\s+import|from\s+\.\s+import', content)

                packages[package_name] = {
                    "path": package_dir,
                    "init_file": filepath,
                    "explicit_exports": len(exports),
                    "internal_imports": len(imports),
                    "submodules": sum(1 for f in files if f.startswith(package_dir + "/") and f != filepath),
                }

        return sorted(
            [{"name": k, **v} for k, v in packages.items()],
            key=lambda p: -p.get("submodules", 0)
        )[:20]

    def _analyze_dependency_sources(self, files: dict) -> dict:
        """Analyze where dependencies come from."""
        sources = {
            "pypi": 0,
            "npm": 0,
            "github": 0,
            "private_registry": 0,
            "local": 0,
            "go_modules": 0,
        }

        for filepath, content in files.items():
            filename = filepath.rsplit("/", 1)[-1].lower()
            if "requirements" in filename or "pyproject" in filename:
                sources["pypi"] += len(re.findall(r'^[\w_-]+', content, re.MULTILINE))
            if "package.json" in filename:
                try:
                    import json
                    pkg = json.loads(content)
                    sources["npm"] += len(pkg.get("dependencies", {}))
                    sources["npm"] += len(pkg.get("devDependencies", {}))
                except Exception:
                    pass
            if "go.mod" in filename:
                sources["go_modules"] += len(re.findall(r'^\s+[\w./@-]+\s+v\d', content, re.MULTILINE))

            # Private registries
            if re.search(r'registry\.npmjs|pypi\.org|crates\.io', content):
                pass  # Public
            if re.search(r'npm\.pkg\.github|gitlab.*packages|private.*registry|artifactory', content, re.I):
                sources["private_registry"] += 1

        return sources

    def _identify_ecosystem(self, files: dict) -> dict:
        """Identify the primary ecosystem(s)."""
        ecosystems = defaultdict(int)

        for filepath in files:
            name = filepath.rsplit("/", 1)[-1].lower()
            if name.endswith(".py") or "requirements" in name or "pyproject" in name or "setup.py" in name:
                ecosystems["python"] += 1
            if name.endswith((".js", ".ts", ".jsx", ".tsx")) or "package.json" in name:
                ecosystems["javascript"] += 1
            if name.endswith(".go") or "go.mod" in name:
                ecosystems["go"] += 1
            if name.endswith(".rs") or "cargo.toml" in name:
                ecosystems["rust"] += 1
            if name.endswith(".java") or "pom.xml" in name or "build.gradle" in name:
                ecosystems["java"] += 1

        primary = max(ecosystems, key=ecosystems.get) if ecosystems else "unknown"
        return {
            "primary": primary,
            "detected": dict(ecosystems),
            "is_polyglot": len(ecosystems) > 1,
        }

    def _generate_sync_recommendations(self, version_specs: list, external_deps: list) -> list:
        """Generate version synchronization recommendations."""
        recs = []
        for dep in external_deps:
            if dep.get("has_conflict"):
                recs.append({
                    "type": "version_conflict",
                    "dependency": dep["name"],
                    "current_versions": dep["versions"],
                    "recommendation": f"Align {dep['name']} to a single version across all manifests",
                    "priority": "high",
                })

        if len(version_specs) > 10:
            recs.append({
                "type": "pin_versions",
                "recommendation": "Consider pinning dependency versions for reproducible builds",
                "priority": "medium",
            })

        return recs[:15]

    def _assess_cross_repo_risks(self, external_deps: list, version_specs: list) -> list:
        """Assess risks in cross-repo dependencies."""
        risks = []
        for dep in external_deps:
            if dep.get("has_conflict"):
                risks.append({
                    "risk": "version_mismatch",
                    "dependency": dep["name"],
                    "severity": "high",
                    "description": f"Multiple versions of {dep['name']} detected: {dep['versions']}",
                })

        # Check for unpinned versions
        unpinned = [d for d in external_deps if not d.get("versions") or any("*" in v or ">=" in v for v in d.get("versions", []))]
        if len(unpinned) > 5:
            risks.append({
                "risk": "unpinned_dependencies",
                "severity": "medium",
                "description": f"{len(unpinned)} dependencies have loose version constraints",
            })

        return risks[:15]
