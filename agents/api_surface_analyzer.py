"""
KRAKEN API Surface Analyzer Agent

Catalogs public APIs, maps HTTP endpoints, extracts schemas, and analyzes
API design patterns and consistency.

Estimated tokens: ~16,000 per full analysis
Daily capacity: ~7M tokens/day
"""
import re
from collections import defaultdict
from typing import Any


class APISurfaceAnalyzer:
    """Analyzes and catalogs API surfaces."""

    # HTTP method patterns across frameworks
    ENDPOINT_PATTERNS = {
        "flask": [
            r'@\w+\.route\(\s*[\'"]([^\'"]+)[\'"].*?methods\s*=\s*\[([^\]]+)\]',
            r'@\w+\.(get|post|put|delete|patch)\(\s*[\'"]([^\'"]+)[\'"]',
        ],
        "fastapi": [
            r'@\w+\.(get|post|put|delete|patch|head|options)\(\s*[\'"]([^\'"]+)[\'"]',
        ],
        "django": [
            r'path\(\s*[\'"]([^\'"]+)[\'"]',
            r'url\(\s*r[\'"]([^\'"]+)[\'"]',
        ],
        "express": [
            r'(app|router)\.(get|post|put|delete|patch|all)\(\s*[\'"]([^\'"]+)[\'"]',
        ],
        "gin": [
            r'(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)\(\s*[\'"]([^\'"]+)[\'"]',
        ],
    }

    # Public API visibility patterns
    VISIBILITY_PATTERNS = {
        "python": {
            "public": r'^\s*(?:async\s+)?def\s+([a-zA-Z]\w*)\s*\(',
            "private": r'^\s*(?:async\s+)?def\s+(_\w+)\s*\(',
            "dunder": r'^\s*(?:async\s+)?def\s+(__\w+__)\s*\(',
            "class_public": r'^\s+def\s+([a-zA-Z]\w*)\s*\(self',
            "class_private": r'^\s+def\s+(_\w+)\s*\(self',
        },
        "javascript": {
            "export_function": r'export\s+(?:async\s+)?function\s+(\w+)',
            "export_const": r'export\s+(?:const|let|var)\s+(\w+)',
            "export_default": r'export\s+default\s+(?:class\s+)?(\w+)',
            "public_method": r'^\s+(?:async\s+)?(\w+)\s*\(',
            "private_method": r'^\s+#(\w+)\s*\(',
        },
    }

    async def analyze(self, code: str, context: dict) -> dict:
        """Analyze API surface of the codebase.

        Performs:
        - HTTP endpoint discovery
        - Public API cataloging
        - Schema extraction
        - Authentication detection
        - API versioning analysis
        - Rate limiting detection

        Estimated tokens per run: ~16,000
        """
        files = context.get("files", {})

        endpoints = self._discover_endpoints(code, files)
        public_api = self._catalog_public_api(code, files)
        schemas = self._extract_schemas(code)
        auth = self._detect_auth_patterns(code)
        versioning = self._detect_versioning(code, endpoints)
        rate_limiting = self._detect_rate_limiting(code)

        return {
            "http_endpoints": endpoints,
            "public_api_surface": public_api,
            "extracted_schemas": schemas,
            "authentication": auth,
            "api_versioning": versioning,
            "rate_limiting": rate_limiting,
            "endpoint_count": len(endpoints),
            "api_summary": self._generate_summary(endpoints, public_api),
        }

    def _discover_endpoints(self, code: str, files: dict) -> list:
        """Discover HTTP endpoints across all frameworks."""
        endpoints = []
        seen = set()

        for framework, patterns in self.ENDPOINT_PATTERNS.items():
            for pattern in patterns:
                for match in re.finditer(pattern, code, re.MULTILINE):
                    groups = match.groups()
                    if framework in ("flask",):
                        if len(groups) >= 2:
                            path = groups[0]
                            methods = [m.strip().strip("'\"") for m in groups[1].split(",")]
                            for method in methods:
                                key = f"{method}:{path}"
                                if key not in seen:
                                    seen.add(key)
                                    endpoints.append({"method": method.upper(), "path": path, "framework": framework})
                        elif len(groups) == 2:
                            method, path = groups
                            key = f"{method}:{path}"
                            if key not in seen:
                                seen.add(key)
                                endpoints.append({"method": method.upper(), "path": path, "framework": framework})
                    elif framework in ("fastapi",):
                        method, path = groups
                        key = f"{method}:{path}"
                        if key not in seen:
                            seen.add(key)
                            endpoints.append({"method": method.upper(), "path": path, "framework": framework})
                    elif framework == "express":
                        method, _, path = groups if len(groups) == 3 else (groups[0], None, groups[1])
                        key = f"{method}:{path}"
                        if key not in seen:
                            seen.add(key)
                            endpoints.append({"method": method.upper(), "path": path, "framework": framework})
                    elif framework == "gin":
                        method, path = groups
                        key = f"{method}:{path}"
                        if key not in seen:
                            seen.add(key)
                            endpoints.append({"method": method, "path": path, "framework": framework})
                    else:
                        path = groups[0]
                        key = f"GET:{path}"
                        if key not in seen:
                            seen.add(key)
                            endpoints.append({"method": "GET", "path": path, "framework": framework})

        return sorted(endpoints, key=lambda e: e["path"])

    def _catalog_public_api(self, code: str, files: dict) -> dict:
        """Catalog public API surface (functions, classes, methods)."""
        catalog = {"functions": [], "classes": [], "methods": [], "constants": []}

        for filepath, content in files.items():
            # Python public functions
            for match in re.finditer(r'^(?:async\s+)?def\s+([a-zA-Z]\w*)\s*\(([^)]*)\)', content, re.MULTILINE):
                name = match.group(1)
                if not name.startswith("_"):
                    params = [p.strip().split(":")[0].strip() for p in match.group(2).split(",") if p.strip()]
                    catalog["functions"].append({
                        "name": name,
                        "file": filepath,
                        "params": params,
                        "param_count": len(params),
                    })

            # Classes
            for match in re.finditer(r'^class\s+(\w+)(?:\(([^)]*)\))?', content, re.MULTILINE):
                name = match.group(1)
                if not name.startswith("_"):
                    bases = [b.strip() for b in match.group(2).split(",")] if match.group(2) else []
                    catalog["classes"].append({
                        "name": name,
                        "file": filepath,
                        "bases": bases,
                    })

            # Module-level constants
            for match in re.finditer(r'^([A-Z_][A-Z0-9_]*)\s*=', content, re.MULTILINE):
                catalog["constants"].append({
                    "name": match.group(1),
                    "file": filepath,
                })

        # Deduplicate
        for key in catalog:
            seen = set()
            unique = []
            for item in catalog[key]:
                if item["name"] not in seen:
                    seen.add(item["name"])
                    unique.append(item)
            catalog[key] = unique

        return catalog

    def _extract_schemas(self, code: str) -> list:
        """Extract data schemas/models."""
        schemas = []

        # Pydantic models
        for match in re.finditer(r'class\s+(\w+)\(.*?(BaseModel|Schema|Serializer)', code, re.MULTILINE):
            schemas.append({"name": match.group(1), "type": "pydantic", "framework": match.group(2)})

        # Dataclasses
        for match in re.finditer(r'@dataclass\s*\nclass\s+(\w+)', code, re.MULTILINE):
            schemas.append({"name": match.group(1), "type": "dataclass"})

        # TypedDict
        for match in re.finditer(r'class\s+(\w+)\(TypedDict', code, re.MULTILINE):
            schemas.append({"name": match.group(1), "type": "typeddict"})

        # Marshmallow
        for match in re.finditer(r'class\s+(\w+)(?:Schema)\(', code, re.MULTILINE):
            schemas.append({"name": match.group(1), "type": "marshmallow"})

        return schemas

    def _detect_auth_patterns(self, code: str) -> dict:
        """Detect authentication and authorization patterns."""
        auth = {
            "has_auth": False,
            "patterns": [],
            "middleware": [],
            "decorators": [],
        }

        auth_indicators = [
            (r'jwt|jsonwebtoken|JSONWebToken', "JWT"),
            (r'oauth|OAuth', "OAuth"),
            (r'@login_required|@auth_required|@requires_auth', "decorator_auth"),
            (r'Bearer\s|Authorization', "bearer_token"),
            (r'api_key|apikey|API_KEY', "api_key"),
            (r'session\[|cookie|set_cookie', "session"),
            (r'passport', "passport"),
            (r'basic_auth|HTTPBasicAuth', "basic_auth"),
        ]

        for pattern, name in auth_indicators:
            if re.search(pattern, code, re.IGNORECASE):
                auth["has_auth"] = True
                auth["patterns"].append(name)

        # Find auth middleware
        middleware_matches = re.findall(r'class\s+(\w*(?:Auth|auth|Middleware)\w*)', code)
        auth["middleware"] = list(set(middleware_matches))

        return auth

    def _detect_versioning(self, code: str, endpoints: list) -> dict:
        """Detect API versioning strategy."""
        versioning = {"strategy": "none", "versions": []}

        # URL versioning (/v1/, /v2/)
        url_versions = set()
        for ep in endpoints:
            match = re.search(r'/v(\d+)', ep.get("path", ""))
            if match:
                url_versions.add(f"v{match.group(1)}")
        if url_versions:
            versioning["strategy"] = "url"
            versioning["versions"] = sorted(url_versions)
            return versioning

        # Header versioning
        if re.search(r'[\'"]Accept-Version[\'"]|[\'"]X-API-Version[\'"]', code):
            versioning["strategy"] = "header"
            return versioning

        # Query param versioning
        if re.search(r'[\'"]version[\'"]\s*:\s*request\.(args|query)', code):
            versioning["strategy"] = "query_param"
            return versioning

        return versioning

    def _detect_rate_limiting(self, code: str) -> dict:
        """Detect rate limiting implementations."""
        limiting = {"has_rate_limiting": False, "mechanisms": []}

        patterns = [
            (r'rate_limit|ratelimit|RateLimit', "rate_limiter"),
            (r'throttle|Throttle', "throttling"),
            (r'limiter\.limit|@limiter', "limiter_decorator"),
            (r'429|TOO_MANY_REQUESTS', "rate_limit_response"),
            (r'quota|Quota', "quota"),
        ]

        for pattern, name in patterns:
            if re.search(pattern, code, re.IGNORECASE):
                limiting["has_rate_limiting"] = True
                limiting["mechanisms"].append(name)

        return limiting

    def _generate_summary(self, endpoints: list, public_api: dict) -> dict:
        """Generate API summary statistics."""
        method_counts = defaultdict(int)
        for ep in endpoints:
            method_counts[ep.get("method", "GET")] += 1

        return {
            "total_endpoints": len(endpoints),
            "methods_distribution": dict(method_counts),
            "public_functions": len(public_api.get("functions", [])),
            "public_classes": len(public_api.get("classes", [])),
            "public_constants": len(public_api.get("constants", [])),
            "api_surface_size": (
                len(public_api.get("functions", [])) +
                len(public_api.get("classes", [])) +
                len(endpoints)
            ),
        }
