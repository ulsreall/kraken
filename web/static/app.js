// KRAKEN Dashboard - JavaScript
console.log('🐙 KRAKEN Dashboard loaded');

function startAnalysis() {
    const path = prompt('Enter project path to analyze:', '/root/kraken');
    if (!path) return;

    fetch('/api/analyze', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({path: path})
    })
    .then(r => r.json())
    .then(data => {
        alert(`✅ ${data.message}\nEstimated tokens: ${data.estimated_tokens?.toLocaleString()}`);
    })
    .catch(err => alert('Error: ' + err));
}

function showGraph() {
    fetch('/api/graph')
    .then(r => r.json())
    .then(data => {
        console.log('Knowledge graph:', data);
        alert(`📊 Knowledge Graph: ${data.nodes.length} nodes, ${data.edges.length} edges\nOpen browser console for full data.`);
    });
}

// Auto-refresh stats
setInterval(() => {
    fetch('/api/stats')
    .then(r => r.json())
    .then(data => {
        const el = document.getElementById('total-tokens');
        if (el) el.textContent = data.total_tokens_today?.toLocaleString();
    })
    .catch(() => {});
}, 30000);

// Animate bars on scroll
const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.animation = 'slideUp 0.5s ease forwards';
        }
    });
}, {threshold: 0.1});

document.querySelectorAll('.agent-card, .chart-card').forEach(el => observer.observe(el));
