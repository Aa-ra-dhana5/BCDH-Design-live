// Settings Page JavaScript

let currentFeeds = [];
let currentCategory = 'all';

// Recommended feeds database
const RECOMMENDED_FEEDS = {
    tech: [
        { name: 'TechCrunch', url: 'https://techcrunch.com/feed/' },
        { name: 'The Verge', url: 'https://www.theverge.com/rss/index.xml' },
        { name: 'Ars Technica', url: 'https://arstechnica.com/feed/' },
        { name: 'Wired', url: 'https://www.wired.com/feed/rss' },
        { name: 'MIT Technology Review', url: 'https://www.technologyreview.com/feed/' },
        { name: 'Hacker News', url: 'https://news.ycombinator.com/rss' },
        { name: 'ZDNet', url: 'https://www.zdnet.com/news/rss.xml' },
        { name: 'Engadget', url: 'https://www.engadget.com/rss.xml' },
    ],
    ai: [
        { name: 'OpenAI Blog', url: 'https://blog.openai.com/rss/' },
        { name: 'Google AI Blog', url: 'https://ai.googleblog.com/feeds/posts/default' },
        { name: 'DeepMind Blog', url: 'https://www.deepmind.com/blog/rss.xml' },
        { name: 'Microsoft AI Blog', url: 'https://blogs.microsoft.com/ai/feed/' },
        { name: 'Towards Data Science', url: 'https://towardsdatascience.com/feed' },
        { name: 'AI News', url: 'https://www.artificialintelligence-news.com/feed/' },
    ],
    business: [
        { name: 'Harvard Business Review', url: 'https://hbr.org/feed' },
        { name: 'McKinsey Insights', url: 'https://www.mckinsey.com/feed/articles' },
        { name: 'MIT Sloan Review', url: 'https://sloanreview.mit.edu/feed/' },
        { name: 'Forbes', url: 'https://www.forbes.com/innovation/feed/' },
        { name: 'Business Insider', url: 'https://www.businessinsider.com/rss' },
        { name: 'Entrepreneur', url: 'https://www.entrepreneur.com/latest.rss' },
    ],
    programming: [
        { name: 'GitHub Blog', url: 'https://github.blog/feed/' },
        { name: 'Stack Overflow Blog', url: 'https://stackoverflow.blog/feed/' },
        { name: 'Martin Fowler', url: 'https://martinfowler.com/feed.atom' },
        { name: 'Dev.to', url: 'https://dev.to/feed' },
        { name: 'CSS-Tricks', url: 'https://css-tricks.com/feed/' },
        { name: 'Smashing Magazine', url: 'https://www.smashingmagazine.com/feed/' },
    ],
    marketing: [
        { name: 'Moz Blog', url: 'https://moz.com/blog/feed' },
        { name: 'Neil Patel', url: 'https://neilpatel.com/feed/' },
        { name: 'Content Marketing Institute', url: 'https://contentmarketinginstitute.com/feed/' },
        { name: 'HubSpot Blog', url: 'https://blog.hubspot.com/rss.xml' },
        { name: 'Social Media Examiner', url: 'https://www.socialmediaexaminer.com/feed/' },
    ]
};

// Initialize page
document.addEventListener('DOMContentLoaded', function() {
    loadCurrentFeeds();
    loadSettings();
    checkAPIStatus();
    renderRecommendedFeeds();

    // Range input value display
    const rangeInput = document.getElementById('min-score');
    const rangeValue = document.getElementById('min-score-value');
    if (rangeInput && rangeValue) {
        rangeInput.addEventListener('input', function() {
            rangeValue.textContent = this.value;
        });
    }
});

// Load current feeds from config
async function loadCurrentFeeds() {
    try {
        const response = await fetch('/api/feeds');
        const data = await response.json();

        if (data.success) {
            currentFeeds = data.feeds || [];
            renderFeedsList();
            renderRecommendedFeeds();
        } else {
            showToast('Fehler beim Laden der Feeds: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Netzwerkfehler: ' + error.message, 'error');
    }
}

// Render feeds list
function renderFeedsList() {
    const container = document.getElementById('feeds-list');

    if (currentFeeds.length === 0) {
        container.innerHTML = `
            <div class="no-feeds">
                <p>Noch keine Feeds konfiguriert.</p>
                <p>Fuege einen Feed hinzu oder waehle aus den Empfehlungen unten.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = currentFeeds.map((feed, index) => `
        <div class="feed-item" data-index="${index}">
            <div class="feed-info">
                <div class="feed-name">
                    ${escapeHtml(feed.name || 'Unbenannt')}
                    ${feed.category ? `<span class="feed-category-badge">${escapeHtml(feed.category)}</span>` : ''}
                </div>
                <div class="feed-url">${escapeHtml(feed.url)}</div>
                <div class="feed-status" id="feed-status-${index}"></div>
            </div>
            <div class="feed-actions">
                <button class="btn-test" onclick="testFeed(${index})">Testen</button>
                <button class="btn-delete" onclick="deleteFeed(${index})">Loeschen</button>
            </div>
        </div>
    `).join('');
}

// Render recommended feeds
function renderRecommendedFeeds() {
    const container = document.getElementById('recommended-feeds');
    let allFeeds = [];

    // Collect feeds based on category filter
    if (currentCategory === 'all') {
        for (const [category, feeds] of Object.entries(RECOMMENDED_FEEDS)) {
            feeds.forEach(feed => {
                allFeeds.push({ ...feed, category });
            });
        }
    } else if (RECOMMENDED_FEEDS[currentCategory]) {
        RECOMMENDED_FEEDS[currentCategory].forEach(feed => {
            allFeeds.push({ ...feed, category: currentCategory });
        });
    }

    // Check which feeds are already added
    const existingUrls = currentFeeds.map(f => f.url.toLowerCase());

    container.innerHTML = allFeeds.map(feed => {
        const isAdded = existingUrls.includes(feed.url.toLowerCase());
        return `
            <div class="recommended-feed ${isAdded ? 'added' : ''}"
                 onclick="${isAdded ? '' : `addRecommendedFeed('${escapeHtml(feed.name)}', '${escapeHtml(feed.url)}', '${feed.category}')`}">
                <div class="recommended-feed-info">
                    <div class="recommended-feed-name">${escapeHtml(feed.name)}</div>
                    <div class="recommended-feed-category">${getCategoryLabel(feed.category)}</div>
                </div>
                <span class="recommended-feed-add">${isAdded ? '✓' : '+'}</span>
            </div>
        `;
    }).join('');
}

// Filter recommended feeds by category
function filterCategory(category) {
    currentCategory = category;

    // Update active tab
    document.querySelectorAll('.category-tab').forEach(tab => {
        tab.classList.remove('active');
    });
    event.target.classList.add('active');

    renderRecommendedFeeds();
}

// Get category label
function getCategoryLabel(category) {
    const labels = {
        tech: 'Tech News',
        ai: 'KI & ML',
        business: 'Business',
        programming: 'Programming',
        marketing: 'Marketing',
        design: 'Design',
        other: 'Sonstiges'
    };
    return labels[category] || category;
}

// Show add feed modal
function showAddFeedModal() {
    document.getElementById('add-feed-modal').classList.add('active');
    document.getElementById('feed-name').value = '';
    document.getElementById('feed-url').value = '';
    document.getElementById('feed-category').value = '';
}

// Close add feed modal
function closeAddFeedModal() {
    document.getElementById('add-feed-modal').classList.remove('active');
}

// Add new feed
async function addNewFeed() {
    const name = document.getElementById('feed-name').value.trim();
    const url = document.getElementById('feed-url').value.trim();
    const category = document.getElementById('feed-category').value;

    if (!name || !url) {
        showToast('Bitte Name und URL eingeben', 'error');
        return;
    }

    if (!url.startsWith('http://') && !url.startsWith('https://')) {
        showToast('Bitte eine gueltige URL eingeben', 'error');
        return;
    }

    try {
        const response = await fetch('/api/feeds', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, url, category })
        });

        const data = await response.json();

        if (data.success) {
            showToast('Feed erfolgreich hinzugefuegt!', 'success');
            closeAddFeedModal();
            loadCurrentFeeds();
        } else {
            showToast('Fehler: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Netzwerkfehler: ' + error.message, 'error');
    }
}

// Add recommended feed
async function addRecommendedFeed(name, url, category) {
    try {
        const response = await fetch('/api/feeds', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, url, category })
        });

        const data = await response.json();

        if (data.success) {
            showToast(`"${name}" hinzugefuegt!`, 'success');
            loadCurrentFeeds();
        } else {
            showToast('Fehler: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Netzwerkfehler: ' + error.message, 'error');
    }
}

// Delete feed
async function deleteFeed(index) {
    const feed = currentFeeds[index];
    if (!confirm(`Feed "${feed.name}" wirklich loeschen?`)) {
        return;
    }

    try {
        const response = await fetch('/api/feeds', {
            method: 'DELETE',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: feed.url })
        });

        const data = await response.json();

        if (data.success) {
            showToast('Feed geloescht', 'success');
            loadCurrentFeeds();
        } else {
            showToast('Fehler: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Netzwerkfehler: ' + error.message, 'error');
    }
}

// Test feed
async function testFeed(index) {
    const feed = currentFeeds[index];
    const statusEl = document.getElementById(`feed-status-${index}`);

    statusEl.innerHTML = '<span class="checking">Teste...</span>';

    try {
        const response = await fetch('/api/feeds/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: feed.url })
        });

        const data = await response.json();

        if (data.success) {
            statusEl.innerHTML = `<span class="ok">OK - ${data.entries} Eintraege gefunden</span>`;
        } else {
            statusEl.innerHTML = `<span class="error">Fehler: ${data.error}</span>`;
        }
    } catch (error) {
        statusEl.innerHTML = `<span class="error">Netzwerkfehler</span>`;
    }
}

// Load settings
async function loadSettings() {
    try {
        const response = await fetch('/api/config');
        const data = await response.json();

        if (data.success) {
            const config = data.config;

            // RSS settings
            if (config.rss) {
                document.getElementById('days-back').value = config.rss.days_back || 7;
                document.getElementById('min-score').value = config.rss.min_trending_score || 0.5;
                document.getElementById('min-score-value').textContent = config.rss.min_trending_score || 0.5;
            }

            // Content settings
            if (config.content) {
                document.getElementById('max-hashtags').value = config.content.max_hashtags || 5;
                document.getElementById('add-hashtags').checked = config.content.add_hashtags !== false;
                document.getElementById('add-source-credit').checked = config.content.add_source_credit || false;
            }

            // LinkedIn settings (fallback)
            if (config.linkedin) {
                document.getElementById('max-hashtags').value = config.linkedin.max_hashtags || 5;
                document.getElementById('add-hashtags').checked = config.linkedin.add_hashtags !== false;
                document.getElementById('add-source-credit').checked = config.linkedin.add_source_credit || false;
            }
        }
    } catch (error) {
        console.error('Error loading settings:', error);
    }
}

// Save content settings
async function saveContentSettings() {
    const settings = {
        rss: {
            days_back: parseInt(document.getElementById('days-back').value) || 7,
            min_trending_score: parseFloat(document.getElementById('min-score').value) || 0.5
        },
        content: {
            max_hashtags: parseInt(document.getElementById('max-hashtags').value) || 5,
            add_hashtags: document.getElementById('add-hashtags').checked,
            add_source_credit: document.getElementById('add-source-credit').checked
        }
    };

    try {
        const response = await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(settings)
        });

        const data = await response.json();

        if (data.success) {
            showToast('Einstellungen gespeichert!', 'success');
        } else {
            showToast('Fehler: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Netzwerkfehler: ' + error.message, 'error');
    }
}

// Check API status
async function checkAPIStatus() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();

        if (data.success) {
            updateAPIBadge('openai-status', data.openai);
            updateAPIBadge('anthropic-status', data.anthropic);
            updateAPIBadge('linkedin-status', data.linkedin);
        }
    } catch (error) {
        console.error('Error checking API status:', error);
    }
}

function updateAPIBadge(elementId, connected) {
    const el = document.getElementById(elementId);
    if (el) {
        el.textContent = connected ? 'Verbunden' : 'Nicht konfiguriert';
        el.className = 'api-badge ' + (connected ? 'connected' : 'disconnected');
    }
}

// Helper functions
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = 'toast show';

    if (type === 'error') {
        toast.classList.add('error');
    }

    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Close modals on background click
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('active');
    }
});
