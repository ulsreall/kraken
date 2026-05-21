"""KRAKEN Web Dashboard - Flask Application"""
import os
import json
import random
import time
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

# Sample data generator
def generate_sample_data():
    """Generate realistic sample data for the dashboard."""
    agents = [
        {"name": "dependency_mapper", "display": "Dependency Mapper", "tokens_day": 8_000_000, "color": "#00d4ff"},
        {"name": "architecture_extractor", "display": "Architecture Extractor", "tokens_day": 10_000_000, "color": "#ff6b6b"},
        {"name": "api_surface_analyzer", "display": "API Surface Analyzer", "tokens_day": 7_000_000, "color": "#ffd93d"},
        {"name": "data_flow_tracer", "display": "Data Flow Tracer", "tokens_day": 9_000_000, "color": "#6bcb77"},
        {"name": "call_graph_builder", "display": "Call Graph Builder", "tokens_day": 8_000_000, "color": "#4d96ff"},
        {"name": "knowledge_summarizer", "display": "Knowledge Summarizer", "tokens_day": 10_000_000, "color": "#ff922b"},
        {"name": "change_impact_analyzer", "display": "Change Impact Analyzer", "tokens_day": 7_000_000, "color": "#cc5de8"},
        {"name": "tech_debt_tracker", "display": "Tech Debt Tracker", "tokens_day": 6_000_000, "color": "#20c997"},
        {"name": "onboarding_generator", "display": "Onboarding Generator", "tokens_day": 7_000_000, "color": "#f06595"},
        {"name": "cross_repo_linker", "display": "Cross-Repo Linker", "tokens_day": 8_000_000, "color": "#ff8787"},
    ]

    # Generate hourly token usage for the past 24 hours
    hourly_data = []
    now = datetime.utcnow()
    for i in range(24):
        t = now - timedelta(hours=23 - i)
        total = random.randint(2_500_000, 4_000_000)
        hourly_data.append({
            "hour": t.strftime("%H:00"),
            "tokens": total,
            "analyses": random.randint(8, 25),
        })

    # Generate recent analyses
    recent_analyses = []
    projects = ["kraken-core", "api-gateway", "data-pipeline", "auth-service", "web-frontend", "ml-engine", "notification-svc"]
    for i in range(10):
        t = now - timedelta(minutes=random.randint(5, 480))
        project = random.choice(projects)
        recent_analyses.append({
            "project": project,
            "timestamp": t.strftime("%Y-%m-%d %H:%M"),
            "duration_ms": random.randint(1200, 8500),
            "tokens": random.randint(50000, 200000),
            "modules": random.randint(5, 45),
            "status": random.choice(["success", "success", "success", "success", "warning"]),
            "debt_score": random.randint(15, 75),
        })

    return {
        "agents": agents,
        "hourly_data": hourly_data,
        "recent_analyses": sorted(recent_analyses, key=lambda a: a["timestamp"], reverse=True),
        "total_tokens_today": sum(h["tokens"] for h in hourly_data),
        "total_analyses_today": sum(h["analyses"] for h in hourly_data),
        "daily_capacity": 76_000_000,
        "active_agents": 10,
    }


SAMPLE_DATA = generate_sample_data()


@app.route("/")
def index():
    return render_template("index.html", data=SAMPLE_DATA)


@app.route("/api/dashboard")
def api_dashboard():
    return jsonify(SAMPLE_DATA)


@app.route("/api/agents")
def api_agents():
    return jsonify({"agents": SAMPLE_DATA["agents"]})


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    path = request.json.get("path", ".") if request.is_json else "."
    return jsonify({
        "status": "started",
        "project": os.path.basename(path),
        "agents_queued": len(SAMPLE_DATA["agents"]),
        "estimated_tokens": random.randint(100000, 300000),
        "message": f"Analysis started for {path}",
    })


@app.route("/api/stats")
def api_stats():
    return jsonify({
        "total_tokens_today": SAMPLE_DATA["total_tokens_today"],
        "total_analyses_today": SAMPLE_DATA["total_analyses_today"],
        "daily_capacity": SAMPLE_DATA["daily_capacity"],
        "utilization": round(SAMPLE_DATA["total_tokens_today"] / SAMPLE_DATA["daily_capacity"] * 100, 1),
        "active_agents": SAMPLE_DATA["active_agents"],
        "avg_analysis_time_ms": 3200,
    })


@app.route("/api/graph")
def api_graph():
    """Return knowledge graph data for visualization."""
    nodes = []
    edges = []
    modules = ["core", "auth", "api", "models", "services", "utils", "db", "cache", "config", "middleware", "routes", "handlers"]
    for i, mod in enumerate(modules):
        nodes.append({
            "id": mod,
            "label": mod,
            "group": random.choice(["core", "data", "presentation", "infrastructure"]),
            "size": random.randint(10, 40),
        })
    for i, src in enumerate(modules):
        for tgt in modules[i+1:]:
            if random.random() > 0.6:
                edges.append({"from": src, "to": tgt, "weight": random.randint(1, 10)})
    return jsonify({"nodes": nodes, "edges": edges})


if __name__ == "__main__":
    port = int(os.getenv("KRAKEN_PORT", "8082"))
    app.run(host="0.0.0.0", port=port, debug=False)
