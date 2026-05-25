const API_BASE = 'http://localhost:8000/api';
let chartInstance = null;
let allEmails = [];

document.addEventListener('DOMContentLoaded', () => {
    fetchStats();
    fetchEmails();
    setupEventListeners();
});

function setupEventListeners() {
    // Trigger Poll
    document.getElementById('triggerBtn').addEventListener('click', async (e) => {
        const btn = e.currentTarget;
        const text = document.getElementById('triggerText');
        
        btn.disabled = true;
        text.innerText = 'Polling...';
        
        try {
            await fetch(`${API_BASE}/trigger`, { method: 'POST' });
            setTimeout(() => {
                fetchStats();
                fetchEmails();
                btn.disabled = false;
                text.innerText = 'Trigger Poll Now';
            }, 3000); // Wait for background job to start
        } catch (err) {
            console.error(err);
            btn.disabled = false;
            text.innerText = 'Trigger Poll Now';
        }
    });

    // Semantic Search
    let debounceTimer;
    document.getElementById('searchInput').addEventListener('input', (e) => {
        clearTimeout(debounceTimer);
        const query = e.target.value.trim();
        
        debounceTimer = setTimeout(() => {
            if (query.length > 2) {
                performSemanticSearch(query);
            } else if (query.length === 0) {
                renderTable(allEmails);
            }
        }, 500);
    });

    // Category Filter
    document.getElementById('filterSelect').addEventListener('change', (e) => {
        const category = e.target.value;
        if (category) {
            const filtered = allEmails.filter(em => em.category === category);
            renderTable(filtered);
        } else {
            renderTable(allEmails);
        }
    });

    // Modal Close
    document.getElementById('closeModal').addEventListener('click', () => {
        document.getElementById('emailModal').classList.remove('active');
    });
}

async function fetchStats() {
    try {
        const res = await fetch(`${API_BASE}/stats`);
        const stats = await res.json();
        
        document.getElementById('totalEmails').innerText = stats.total;
        document.getElementById('importantEmails').innerText = stats.important;
        
        renderChart(stats.categories);
    } catch (err) {
        console.error("Failed to fetch stats", err);
    }
}

async function fetchEmails() {
    try {
        const res = await fetch(`${API_BASE}/emails?limit=100`);
        allEmails = await res.json();
        renderTable(allEmails);
    } catch (err) {
        console.error("Failed to fetch emails", err);
    }
}

async function performSemanticSearch(query) {
    try {
        const res = await fetch(`${API_BASE}/search`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: query, top_k: 10 })
        });
        const data = await res.json();
        const searchResults = data.results.map(r => r.email);
        renderTable(searchResults);
    } catch (err) {
        console.error("Search failed", err);
    }
}

function renderTable(emails) {
    const tbody = document.getElementById('tableBody');
    tbody.innerHTML = '';
    
    emails.forEach(email => {
        const tr = document.createElement('tr');
        
        const badgeClass = email.is_important || ['internship', 'job', 'interview', 'urgent'].includes(email.category) ? 'important' : 'normal';
        
        tr.innerHTML = `
            <td style="max-width: 300px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: pointer;" onclick='openModal(${JSON.stringify(email).replace(/'/g, "&#39;")})'>
                <strong>${email.subject}</strong>
            </td>
            <td>${email.sender}</td>
            <td>${email.receiver_email}</td>
            <td><span class="badge ${badgeClass}">${email.category || 'unknown'}</span></td>
            <td>${email.notified ? '✅ Notified' : '➖'}</td>
            <td>
                <button class="action-btn" onclick="performAction('archive', '${email.message_id}')">Archive</button>
                <button class="action-btn delete" onclick="performAction('delete', '${email.message_id}')">Delete</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

window.openModal = function(email) {
    document.getElementById('modalSubject').innerText = email.subject;
    document.getElementById('modalSender').innerText = email.sender_email;
    document.getElementById('modalReceiver').innerText = email.receiver_email;
    document.getElementById('modalCategory').innerText = email.category;
    document.getElementById('modalCompany').innerText = email.company || 'N/A';
    document.getElementById('modalDeadline').innerText = email.deadline || 'N/A';
    document.getElementById('modalSummary').innerText = email.summary || 'No summary available.';
    
    // Setup modal action buttons
    const archiveBtn = document.getElementById('modalArchiveBtn');
    const deleteBtn = document.getElementById('modalDeleteBtn');
    
    archiveBtn.onclick = () => performAction('archive', email.message_id, true);
    deleteBtn.onclick = () => performAction('delete', email.message_id, true);
    
    document.getElementById('emailModal').classList.add('active');
}

window.performAction = async function(action, messageId, closeMod = false) {
    try {
        const res = await fetch(`${API_BASE}/actions/${action}/${messageId}`, { method: 'POST' });
        if (res.ok) {
            alert(`Email ${action}d successfully in Gmail.`);
            if (closeMod) {
                document.getElementById('emailModal').classList.remove('active');
            }
        } else {
            alert(`Failed to ${action} email.`);
        }
    } catch (err) {
        console.error(err);
    }
}

function renderChart(categoryData) {
    const ctx = document.getElementById('categoryChart').getContext('2d');
    
    if (chartInstance) {
        chartInstance.destroy();
    }
    
    const labels = Object.keys(categoryData);
    const data = Object.values(categoryData);
    
    chartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: [
                    '#3b82f6', '#10b981', '#f59e0b', '#ef4444', 
                    '#8b5cf6', '#ec4899', '#64748b', '#14b8a6'
                ],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#94a3b8' }
                }
            }
        }
    });
}
