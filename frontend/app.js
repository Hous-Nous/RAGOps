// Configuration
const API_URL = 'http://localhost:8000';

// DOM Elements
const navLinks = document.querySelectorAll('.nav-links li');
const views = document.querySelectorAll('.view-section');
const chatForm = document.getElementById('chat-form');
const queryInput = document.getElementById('query-input');
const chatHistory = document.getElementById('chat-history');
const sendBtn = document.querySelector('.send-btn');
const refreshMetricsBtn = document.getElementById('refresh-metrics-btn');

// Charts Instances
let latencyChart, costChart;

// Setup Chart.js Defaults for Dark Theme
Chart.defaults.color = '#adb5bd';
Chart.defaults.borderColor = 'rgba(255, 255, 255, 0.05)';
Chart.defaults.font.family = "'Inter', sans-serif";

// Tab Switching Logic
navLinks.forEach(link => {
    link.addEventListener('click', () => {
        // Remove active class from all
        navLinks.forEach(l => l.classList.remove('active'));
        views.forEach(v => v.classList.add('hidden'));

        // Add active to clicked
        link.classList.add('active');
        const targetTab = document.getElementById(link.dataset.tab);
        targetTab.classList.remove('hidden');

        // Fetch metrics if dashboard tab selected
        if (link.dataset.tab === 'dashboard-tab') {
            fetchMetricsData();
        }
    });
});

// Chat Interface Logic
function appendMessage(text, isUser = false, traceData = null) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${isUser ? 'user' : 'system'}`;

    // Convert markdown basic formatting (bold and linebreaks)
    const formattedText = text.replace(/\\n/g, '<br>').replace(/\\*\\*(.*?)\\*\\*/g, '<strong>$1</strong>');

    let innerHTML = `
        <div class="message-bubble">
            <p>${formattedText}</p>
        </div>
    `;

    // Inject Observability trace pills
    if (!isUser && traceData) {
        innerHTML += `
            <div class="trace-meta">
                <span class="trace-pill" title="Latency">
                    <svg viewBox="0 0 24 24" width="12" height="12" stroke="currentColor" fill="none" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>
                    ${traceData.latency.toFixed(2)}s
                </span>
                <span class="trace-pill" title="Cost">
                    <svg viewBox="0 0 24 24" width="12" height="12" stroke="currentColor" fill="none" stroke-width="2"><line x1="12" y1="1" x2="12" y2="23"></line><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>
                    $${traceData.cost.toFixed(5)}
                </span>
                <span class="trace-pill" title="Trace ID">
                     <span style="opacity: 0.6">ID:</span> ${traceData.id.slice(0, 8)}
                </span>
            </div>
        `;
    }

    msgDiv.innerHTML = innerHTML;
    chatHistory.appendChild(msgDiv);
    chatHistory.scrollTop = chatHistory.scrollHeight;
}

function appendTypingIndicator() {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message system typing-msg`;
    msgDiv.innerHTML = `
        <div class="message-bubble typing-indicator">
            <span></span><span></span><span></span>
        </div>
    `;
    chatHistory.appendChild(msgDiv);
    chatHistory.scrollTop = chatHistory.scrollHeight;
    return msgDiv;
}

chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const query = queryInput.value.trim();
    if (!query) return;

    // Send visual message
    appendMessage(query, true);
    queryInput.value = '';
    sendBtn.disabled = true;

    // Append loading indicator
    const typingIndicator = appendTypingIndicator();

    try {
        const response = await fetch(`${API_URL}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query })
        });

        if (!response.ok) throw new Error('API Error');

        const data = await response.json();

        // Remove typing
        typingIndicator.remove();

        // format trace data
        const trace = {
            latency: data.latencies.latency_total,
            cost: data.cost.total_cost,
            id: data.run_id
        };

        appendMessage(data.response, false, trace);

    } catch (err) {
        typingIndicator.remove();
        appendMessage('⚠️ Error communicating with the RAG engine server. Is FastAPI running on port 8000?', false);
    } finally {
        sendBtn.disabled = false;
        queryInput.focus();
    }
});


// Dashboard Observability Logic
refreshMetricsBtn.addEventListener('click', fetchMetricsData);

async function fetchMetricsData() {
    try {
        refreshMetricsBtn.innerHTML = 'Refreshing...';
        const response = await fetch(`${API_URL}/metrics`);
        const data = await response.json();

        if (data.error) {
            console.error(data.error);
            refreshMetricsBtn.innerHTML = 'Refreshed';
            return;
        }

        updateMetricCards(data.aggregate);
        renderCharts(data.runs);

    } catch (err) {
        console.error("Failed fetching metrics:", err);
    } finally {
        refreshMetricsBtn.innerHTML = 'Refresh Data';
    }
}

function updateMetricCards(agg) {
    if (!agg) return;
    document.getElementById('metric-avg-latency').innerText = agg.avg_latency ? agg.avg_latency.toFixed(2) + 's' : '0s';
    document.getElementById('metric-lifetime-cost').innerText = agg.lifetime_cost ? '$' + agg.lifetime_cost.toFixed(4) : '$0';
    document.getElementById('metric-failure-rate').innerText = agg.failure_rate ? (agg.failure_rate * 100).toFixed(1) + '%' : '0%';
}

function renderCharts(runs) {
    if (!runs || runs.length === 0) return;

    // Sort runs chronologically for charts
    runs.sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));

    const labels = runs.map(r => {
        const d = new Date(r.timestamp);
        return `${d.getHours()}:${d.getMinutes().toString().padStart(2, '0')}`;
    });

    const latencyData = runs.map(r => r.latency_total);
    const costData = runs.map(r => r.total_cost);

    // Setup Latency Chart
    const ctxLat = document.getElementById('latencyChart').getContext('2d');
    if (latencyChart) latencyChart.destroy();

    latencyChart = new Chart(ctxLat, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Total Pipeline Latency (s)',
                data: latencyData,
                borderColor: '#6366f1',
                backgroundColor: 'rgba(99, 102, 241, 0.1)',
                borderWidth: 2,
                tension: 0.4,
                fill: true,
                pointBackgroundColor: '#a855f7',
                pointRadius: 3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true } }
        }
    });

    // Setup Cost Chart
    const ctxCost = document.getElementById('costChart').getContext('2d');
    if (costChart) costChart.destroy();

    costChart = new Chart(ctxCost, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Cost per Run (USD)',
                data: costData,
                backgroundColor: 'rgba(16, 185, 129, 0.7)',
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true } }
        }
    });
}
