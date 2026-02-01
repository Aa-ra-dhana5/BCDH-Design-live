// Settings Page JavaScript

let currentFeeds = [];
let currentKeywords = [];
let currentCategory = 'all';

// Recommended feeds database - Electronic Music focused
const RECOMMENDED_FEEDS = {
    electronic_music: [
        { name: 'Resident Advisor', url: 'https://ra.co/feed' },
        { name: 'DJ Mag', url: 'https://djmag.com/feed' },
        { name: 'Mixmag', url: 'https://mixmag.net/feed' },
        { name: 'EDM.com', url: 'https://www.edm.com/feed/' },
        { name: 'Dancing Astronaut', url: 'https://dancingastronaut.com/feed/' },
        { name: 'Your EDM', url: 'https://www.youredm.com/feed/' },
        { name: 'Beatport News', url: 'https://news.beatport.com/feed/' },
        { name: 'Data Transmission', url: 'https://datatransmission.co/feed/' },
        { name: 'Magnetic Magazine', url: 'https://magneticmag.com/feed/' },
        { name: 'Electronic Beats', url: 'https://electronicbeats.net/feed/' },
    ],
    house_techno: [
        { name: 'Deep House Amsterdam', url: 'https://deephouse.amsterdam/feed/' },
        { name: 'When We Dip', url: 'https://whenwedip.com/feed/' },
        { name: 'Decoded Magazine', url: 'https://www.decodedmagazine.com/feed/' },
        { name: 'Attack Magazine', url: 'https://attackmagazine.com/feed/' },
    ],
    festivals_events: [
        { name: 'Festicket', url: 'https://www.festicket.com/magazine/feed/' },
        { name: 'EDM Identity', url: 'https://edmidentity.com/feed/' },
    ],
    music_production: [
        { name: 'Attack Magazine', url: 'https://www.attackmagazine.com/feed/' },
        { name: 'MusicRadar', url: 'https://www.musicradar.com/feeds/all' },
        { name: 'Sound on Sound', url: 'https://www.soundonsound.com/news/feed' },
        { name: 'DJ TechTools', url: 'https://djtechtools.com/feed/' },
    ],
    tech_news: [
        { name: 'TechCrunch', url: 'https://techcrunch.com/feed/' },
        { name: 'The Verge', url: 'https://www.theverge.com/rss/index.xml' },
        { name: 'Wired', url: 'https://www.wired.com/feed/rss' },
        { name: 'Hacker News', url: 'https://news.ycombinator.com/rss' },
    ]
};

// Initialize page
document.addEventListener('DOMContentLoaded', async function() {
    loadCurrentFeeds();
    loadXKeywords();
    loadSettings();
    loadXSettings();
    renderRecommendedFeeds();
    checkMetricoolStatus();
    checkApifyStatus();
    loadWebsiteSources();

    // Load API keys last - this is the authoritative source for all API status badges
    await loadApiKeys();

    // Range input value display
    const rangeInput = document.getElementById('min-score');
    const rangeValue = document.getElementById('min-score-value');
    if (rangeInput && rangeValue) {
        rangeInput.addEventListener('input', function() {
            rangeValue.textContent = this.value;
        });
    }
});

// =====================
// X Keywords Management
// =====================

async function loadXKeywords() {
    try {
        const response = await fetch('/api/x-keywords');
        const data = await response.json();

        if (data.success) {
            currentKeywords = data.keywords || [];
            renderKeywordsList();
        } else {
            // If endpoint doesn't exist yet, load from config
            loadKeywordsFromConfig();
        }
    } catch (error) {
        loadKeywordsFromConfig();
    }
}

async function loadKeywordsFromConfig() {
    try {
        const response = await fetch('/api/config');
        const data = await response.json();

        if (data.success && data.config) {
            const xConfig = data.config.x || data.config.twitter || {};
            currentKeywords = xConfig.search_keywords || ['electronic music', 'techno', 'house music', 'DJ'];
            renderKeywordsList();
        }
    } catch (error) {
        currentKeywords = ['electronic music', 'techno', 'house music', 'DJ'];
        renderKeywordsList();
    }
}

function renderKeywordsList() {
    const container = document.getElementById('x-keywords-list');

    if (currentKeywords.length === 0) {
        container.innerHTML = `
            <div class="no-feeds">
                <p>No keywords configured.</p>
                <p>Add keywords to search for content on X.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="keywords-container">
            ${currentKeywords.map((keyword, index) => `
                <div class="keyword-tag">
                    <span>${escapeHtml(keyword)}</span>
                    <button class="keyword-delete" onclick="deleteKeyword(${index})">&times;</button>
                </div>
            `).join('')}
        </div>
    `;
}

function showAddKeywordModal() {
    document.getElementById('add-keyword-modal').classList.add('active');
    document.getElementById('keyword-text').value = '';
    document.getElementById('keyword-text').focus();
}

function closeAddKeywordModal() {
    document.getElementById('add-keyword-modal').classList.remove('active');
}

async function addNewKeyword() {
    const keyword = document.getElementById('keyword-text').value.trim();

    if (!keyword) {
        showToast('Please enter a keyword', 'error');
        return;
    }

    if (currentKeywords.includes(keyword)) {
        showToast('Keyword already exists', 'error');
        return;
    }

    currentKeywords.push(keyword);
    await saveXKeywords();
    closeAddKeywordModal();
    renderKeywordsList();
}

async function deleteKeyword(index) {
    const keyword = currentKeywords[index];
    if (!confirm(`Delete keyword "${keyword}"?`)) {
        return;
    }

    currentKeywords.splice(index, 1);
    await saveXKeywords();
    renderKeywordsList();
}

async function saveXKeywords() {
    try {
        const response = await fetch('/api/x-keywords', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ keywords: currentKeywords })
        });

        const data = await response.json();

        if (data.success) {
            showToast('Keywords saved!', 'success');
        } else {
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

// =====================
// X Settings Management
// =====================

async function loadXSettings() {
    try {
        const response = await fetch('/api/config');
        const data = await response.json();

        if (data.success && data.config) {
            const xConfig = data.config.x || data.config.twitter || {};

            // Min engagement
            const minEngagement = document.getElementById('x-min-engagement');
            if (minEngagement) {
                minEngagement.value = xConfig.min_engagement || 100;
            }

            // Languages
            const languages = xConfig.languages || ['en'];
            const langEn = document.getElementById('x-lang-en');
            const langDe = document.getElementById('x-lang-de');
            const langEs = document.getElementById('x-lang-es');
            const langFr = document.getElementById('x-lang-fr');

            if (langEn) langEn.checked = languages.includes('en');
            if (langDe) langDe.checked = languages.includes('de');
            if (langEs) langEs.checked = languages.includes('es');
            if (langFr) langFr.checked = languages.includes('fr');

            // Exclude retweets
            const excludeRetweets = document.getElementById('x-exclude-retweets');
            if (excludeRetweets) {
                excludeRetweets.checked = xConfig.exclude_retweets !== false;
            }
        }
    } catch (error) {
        console.error('Error loading X settings:', error);
    }
}

async function saveXSettings() {
    const languages = [];
    if (document.getElementById('x-lang-en')?.checked) languages.push('en');
    if (document.getElementById('x-lang-de')?.checked) languages.push('de');
    if (document.getElementById('x-lang-es')?.checked) languages.push('es');
    if (document.getElementById('x-lang-fr')?.checked) languages.push('fr');

    const settings = {
        x: {
            min_engagement: parseInt(document.getElementById('x-min-engagement')?.value) || 100,
            languages: languages,
            exclude_retweets: document.getElementById('x-exclude-retweets')?.checked ?? true,
            search_keywords: currentKeywords
        }
    };

    try {
        const response = await fetch('/api/x-settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(settings)
        });

        const data = await response.json();

        if (data.success) {
            showToast('X settings saved!', 'success');
        } else {
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

// =====================
// RSS Feeds Management
// =====================

async function loadCurrentFeeds() {
    try {
        const response = await fetch('/api/feeds');
        const data = await response.json();

        if (data.success) {
            currentFeeds = data.feeds || [];
            renderFeedsList();
            renderRecommendedFeeds();
        } else {
            showToast('Error loading feeds: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

function renderFeedsList() {
    const container = document.getElementById('feeds-list');

    if (currentFeeds.length === 0) {
        container.innerHTML = `
            <div class="no-feeds">
                <p>No feeds configured yet.</p>
                <p>Add a feed or choose from the recommendations below.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = currentFeeds.map((feed, index) => `
        <div class="feed-item" data-index="${index}">
            <div class="feed-info">
                <div class="feed-name">
                    ${escapeHtml(feed.name || 'Unnamed')}
                    ${feed.category ? `<span class="feed-category-badge">${escapeHtml(feed.category)}</span>` : ''}
                </div>
                <div class="feed-url">${escapeHtml(feed.url)}</div>
                <div class="feed-status" id="feed-status-${index}"></div>
            </div>
            <div class="feed-actions">
                <button class="btn-test" onclick="testFeed(${index})">Test</button>
                <button class="btn-delete" onclick="deleteFeed(${index})">Delete</button>
            </div>
        </div>
    `).join('');
}

function renderRecommendedFeeds() {
    const container = document.getElementById('recommended-feeds');
    let allFeeds = [];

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

function filterCategory(category) {
    currentCategory = category;

    document.querySelectorAll('.category-tab').forEach(tab => {
        tab.classList.remove('active');
    });
    event.target.classList.add('active');

    renderRecommendedFeeds();
}

function getCategoryLabel(category) {
    const labels = {
        electronic_music: 'Electronic Music',
        house_techno: 'House & Techno',
        festivals_events: 'Festivals & Events',
        music_production: 'Music Production',
        releases: 'New Releases',
        charts: 'Charts & Playlists',
        tech_news: 'Tech News',
        other: 'Other'
    };
    return labels[category] || category;
}

function showAddFeedModal() {
    document.getElementById('add-feed-modal').classList.add('active');
    document.getElementById('feed-name').value = '';
    document.getElementById('feed-url').value = '';
    document.getElementById('feed-category').value = '';
}

function closeAddFeedModal() {
    document.getElementById('add-feed-modal').classList.remove('active');
}

async function addNewFeed() {
    const name = document.getElementById('feed-name').value.trim();
    const url = document.getElementById('feed-url').value.trim();
    const category = document.getElementById('feed-category').value;

    if (!name || !url) {
        showToast('Please enter name and URL', 'error');
        return;
    }

    if (!url.startsWith('http://') && !url.startsWith('https://')) {
        showToast('Please enter a valid URL', 'error');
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
            showToast('Feed added successfully!', 'success');
            closeAddFeedModal();
            loadCurrentFeeds();
        } else {
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

async function addRecommendedFeed(name, url, category) {
    try {
        const response = await fetch('/api/feeds', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, url, category })
        });

        const data = await response.json();

        if (data.success) {
            showToast(`"${name}" added!`, 'success');
            loadCurrentFeeds();
        } else {
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

async function deleteFeed(index) {
    const feed = currentFeeds[index];
    if (!confirm(`Delete feed "${feed.name}"?`)) {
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
            showToast('Feed deleted', 'success');
            loadCurrentFeeds();
        } else {
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

async function testFeed(index) {
    const feed = currentFeeds[index];
    const statusEl = document.getElementById(`feed-status-${index}`);

    statusEl.innerHTML = '<span class="checking">Testing...</span>';

    try {
        const response = await fetch('/api/feeds/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: feed.url })
        });

        const data = await response.json();

        if (data.success) {
            statusEl.innerHTML = `<span class="ok">OK - ${data.entries} entries found</span>`;
        } else {
            statusEl.innerHTML = `<span class="error">Error: ${data.error}</span>`;
        }
    } catch (error) {
        statusEl.innerHTML = `<span class="error">Network error</span>`;
    }
}

// =====================
// Content Settings
// =====================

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
            showToast('Settings saved!', 'success');
        } else {
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

// =====================
// API Status
// =====================

async function checkAPIStatus() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();

        if (data.success) {
            updateAPIBadge('openai-status', data.openai);
            updateAPIBadge('anthropic-status', data.anthropic);
            updateAPIBadge('linkedin-status', data.linkedin);
            updateAPIBadge('x-status', data.twitter);
            updateAPIBadge('veo-status', data.veo);
        }
    } catch (error) {
        console.error('Error checking API status:', error);
    }

    // Check Metricool status
    try {
        const metricoolResponse = await fetch('/api/metricool/status');
        const metricoolData = await metricoolResponse.json();
        updateAPIBadge('metricool-api-status', metricoolData.connected);
    } catch (error) {
        updateAPIBadge('metricool-api-status', false);
    }

    // Check Apify status
    try {
        const apifyResponse = await fetch('/api/apify/status');
        const apifyData = await apifyResponse.json();
        updateAPIBadge('apify-api-status', apifyData.connected);
    } catch (error) {
        updateAPIBadge('apify-api-status', false);
    }
}

function updateAPIBadge(elementId, connected) {
    const el = document.getElementById(elementId);
    if (el) {
        el.textContent = connected ? 'Connected' : 'Not configured';
        el.className = 'api-badge ' + (connected ? 'connected' : 'disconnected');
    }
}

// =====================
// Helper Functions
// =====================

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

// Handle Enter key in keyword input
document.addEventListener('keypress', function(e) {
    if (e.key === 'Enter' && e.target.id === 'keyword-text') {
        addNewKeyword();
    }
});

// ============================================
// Default Prompts Management
// ============================================

function loadDefaultPrompts() {
    // Load from localStorage
    const imagePrompt = localStorage.getItem('defaultImagePrompt') ||
        'Professional, high quality image for electronic music industry. Vibrant colors, modern aesthetic, DJ/club atmosphere, suitable for social media.';
    const videoPrompt = localStorage.getItem('defaultVideoPrompt') ||
        'Cinematic footage of electronic music scene - club atmosphere, DJ performance, festival vibes. Smooth camera movement, professional lighting, 4K quality.';
    const aiModel = localStorage.getItem('defaultAIModel') || 'claude';

    const imageEl = document.getElementById('default-image-prompt');
    const videoEl = document.getElementById('default-video-prompt');
    const modelEl = document.getElementById('default-ai-model');

    if (imageEl) imageEl.value = imagePrompt;
    if (videoEl) videoEl.value = videoPrompt;
    if (modelEl) modelEl.value = aiModel;
}

function saveDefaultPrompts() {
    const imagePrompt = document.getElementById('default-image-prompt')?.value || '';
    const videoPrompt = document.getElementById('default-video-prompt')?.value || '';
    const aiModel = document.getElementById('default-ai-model')?.value || 'claude';

    // Save to localStorage
    localStorage.setItem('defaultImagePrompt', imagePrompt);
    localStorage.setItem('defaultVideoPrompt', videoPrompt);
    localStorage.setItem('defaultAIModel', aiModel);

    // Also save to server config
    savePromptsToServer(imagePrompt, videoPrompt, aiModel);

    showToast('Default prompts saved!', 'success');
}

async function savePromptsToServer(imagePrompt, videoPrompt, aiModel) {
    try {
        const response = await fetch('/api/prompts', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                default_image_prompt: imagePrompt,
                default_video_prompt: videoPrompt,
                default_ai_model: aiModel
            })
        });

        const data = await response.json();
        if (!data.success) {
            console.warn('Could not save prompts to server:', data.error);
        }
    } catch (error) {
        console.warn('Could not save prompts to server:', error);
    }
}

// Load default prompts when page loads
document.addEventListener('DOMContentLoaded', function() {
    loadDefaultPrompts();
});

// =====================
// METRICOOL FUNCTIONS
// =====================

let metricoolConnected = false;

async function checkMetricoolStatus() {
    const indicator = document.getElementById('metricool-indicator');
    if (!indicator) return;

    try {
        const response = await fetch('/api/metricool/status');
        const data = await response.json();

        if (data.connected) {
            indicator.textContent = 'Connected';
            indicator.classList.remove('loading', 'disconnected');
            indicator.classList.add('connected');
            metricoolConnected = true;
        } else {
            indicator.textContent = 'Not configured';
            indicator.classList.remove('loading', 'connected');
            indicator.classList.add('disconnected');
            metricoolConnected = false;
        }
    } catch (error) {
        indicator.textContent = 'Error';
        indicator.classList.remove('loading', 'connected');
        indicator.classList.add('disconnected');
        metricoolConnected = false;
    }
}

async function testMetricoolConnection() {
    const indicator = document.getElementById('metricool-indicator');
    indicator.textContent = 'Testing...';
    indicator.classList.add('loading');

    try {
        const response = await fetch('/api/metricool/status');
        const data = await response.json();

        if (data.connected) {
            showToast('Metricool connected successfully!', 'success');
            indicator.textContent = 'Connected';
            indicator.classList.remove('loading', 'disconnected');
            indicator.classList.add('connected');
        } else {
            showToast('Metricool not configured: ' + (data.error || 'Check API credentials'), 'error');
            indicator.textContent = 'Not connected';
            indicator.classList.remove('loading', 'connected');
            indicator.classList.add('disconnected');
        }
    } catch (error) {
        showToast('Connection error: ' + error.message, 'error');
        indicator.textContent = 'Error';
        indicator.classList.remove('loading', 'connected');
        indicator.classList.add('disconnected');
    }
}

async function showMetricoolBestTimes() {
    if (!metricoolConnected) {
        showToast('Metricool not connected', 'error');
        return;
    }

    try {
        const response = await fetch('/api/metricool/best-times/instagram');
        const data = await response.json();

        if (data.success) {
            showToast('Best times loaded - check console for details', 'success');
            console.log('Best posting times:', data);
        } else {
            showToast('Could not load best times', 'error');
        }
    } catch (error) {
        showToast('Error loading best times', 'error');
    }
}

function getSelectedMetricoolPlatforms() {
    const platforms = [];
    if (document.getElementById('metricool-instagram')?.checked) platforms.push('instagram');
    if (document.getElementById('metricool-tiktok')?.checked) platforms.push('tiktok');
    if (document.getElementById('metricool-youtube')?.checked) platforms.push('youtube');
    return platforms;
}

function getMetricoolInstaType() {
    return document.getElementById('metricool-insta-type')?.value || 'FEED';
}

// =====================
// APIFY / WEBSITE SOURCES FUNCTIONS
// =====================

let apifyConnected = false;
let websiteSources = [];

async function checkApifyStatus() {
    const indicator = document.getElementById('apify-indicator');
    if (!indicator) return;

    try {
        const response = await fetch('/api/apify/status');
        const data = await response.json();

        if (data.connected) {
            indicator.textContent = `Connected (${data.username || 'user'})`;
            indicator.classList.remove('loading', 'disconnected');
            indicator.classList.add('connected');
            apifyConnected = true;
        } else {
            indicator.textContent = 'Not configured';
            indicator.classList.remove('loading', 'connected');
            indicator.classList.add('disconnected');
            apifyConnected = false;
        }
    } catch (error) {
        indicator.textContent = 'Error';
        indicator.classList.remove('loading', 'connected');
        indicator.classList.add('disconnected');
        apifyConnected = false;
    }
}

async function loadWebsiteSources() {
    const container = document.getElementById('website-sources-list');
    if (!container) return;

    try {
        const response = await fetch('/api/website-sources');
        const data = await response.json();

        if (data.success) {
            websiteSources = data.sources || [];
            renderWebsiteSources();
        } else {
            container.innerHTML = '<p class="no-feeds">Could not load sources</p>';
        }
    } catch (error) {
        container.innerHTML = '<p class="no-feeds">Error loading sources</p>';
    }
}

function renderWebsiteSources() {
    const container = document.getElementById('website-sources-list');

    if (websiteSources.length === 0) {
        container.innerHTML = `
            <div class="no-feeds">
                <p>No website sources configured.</p>
                <p>Add websites to scrape for content without RSS.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = websiteSources.map(source => `
        <div class="feed-item">
            <div class="feed-info">
                <div class="feed-name">${escapeHtml(source.name)}</div>
                <div class="feed-url">${escapeHtml(source.url)}</div>
                <div class="feed-meta">
                    <span class="feed-category">${source.type}</span>
                    <span class="feed-schedule">${source.schedule}</span>
                    ${source.last_scraped ? `<span>Last: ${new Date(source.last_scraped).toLocaleDateString()}</span>` : ''}
                </div>
            </div>
            <div class="feed-actions">
                <button class="btn btn-small" onclick="scrapeWebsiteSource('${source.id}')">Scrape Now</button>
                <button class="btn btn-small btn-danger" onclick="deleteWebsiteSource('${source.id}')">Delete</button>
            </div>
        </div>
    `).join('');
}

function showAddWebsiteModal() {
    document.getElementById('add-website-modal').classList.add('active');
    document.getElementById('website-name').value = '';
    document.getElementById('website-url').value = '';
    document.getElementById('website-name').focus();
}

function closeAddWebsiteModal() {
    document.getElementById('add-website-modal').classList.remove('active');
}

async function addNewWebsite() {
    const name = document.getElementById('website-name').value.trim();
    const url = document.getElementById('website-url').value.trim();
    const type = document.getElementById('website-type').value;
    const schedule = document.getElementById('website-schedule').value;

    if (!url) {
        showToast('Please enter a URL', 'error');
        return;
    }

    try {
        const response = await fetch('/api/website-sources', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url, name: name || url, type, schedule })
        });

        const data = await response.json();

        if (data.success) {
            showToast('Website source added!', 'success');
            closeAddWebsiteModal();
            loadWebsiteSources();
        } else {
            showToast(data.error || 'Failed to add source', 'error');
        }
    } catch (error) {
        showToast('Error adding source', 'error');
    }
}

async function deleteWebsiteSource(sourceId) {
    if (!confirm('Delete this website source?')) return;

    try {
        const response = await fetch(`/api/website-sources/${sourceId}`, {
            method: 'DELETE'
        });

        const data = await response.json();

        if (data.success) {
            showToast('Source deleted', 'success');
            loadWebsiteSources();
        } else {
            showToast('Failed to delete', 'error');
        }
    } catch (error) {
        showToast('Error deleting source', 'error');
    }
}

async function scrapeWebsiteSource(sourceId) {
    if (!apifyConnected) {
        showToast('Apify not configured', 'error');
        return;
    }

    showToast('Starting scrape...', 'info');

    try {
        const response = await fetch(`/api/website-sources/${sourceId}/scrape`, {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            showToast(`Scraped ${data.items_found} items, added ${data.items_added} to queue`, 'success');
            loadWebsiteSources();
        } else {
            showToast(data.error || 'Scrape failed', 'error');
        }
    } catch (error) {
        showToast('Scrape error: ' + error.message, 'error');
    }
}

// =====================
// METRICOOL CONFIG MODAL
// =====================

function showMetricoolConfigModal() {
    document.getElementById('metricool-config-modal').classList.add('active');
    loadMetricoolConfig();
}

function closeMetricoolConfigModal() {
    document.getElementById('metricool-config-modal').classList.remove('active');
}

async function loadMetricoolConfig() {
    try {
        const response = await fetch('/api/config/metricool');
        const data = await response.json();
        if (data.success && data.config) {
            document.getElementById('metricool-token').value = data.config.token || '';
            document.getElementById('metricool-user-id').value = data.config.user_id || '';
            document.getElementById('metricool-blog-id').value = data.config.blog_id || '';
        }
    } catch (error) {
        // Config not loaded yet, that's fine
    }
}

async function saveMetricoolConfig() {
    const token = document.getElementById('metricool-token').value.trim();
    const userId = document.getElementById('metricool-user-id').value.trim();
    const blogId = document.getElementById('metricool-blog-id').value.trim();

    if (!token) {
        showToast('API Token is required', 'error');
        return;
    }

    try {
        const response = await fetch('/api/config/metricool', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token, user_id: userId, blog_id: blogId })
        });

        const data = await response.json();

        if (data.success) {
            showToast('Metricool connected!', 'success');
            closeMetricoolConfigModal();
            // Wait a moment then refresh status
            setTimeout(() => {
                checkAPIStatus();
                checkMetricoolStatus();
            }, 500);
        } else {
            showToast(data.error || 'Failed to save', 'error');
        }
    } catch (error) {
        showToast('Error saving config', 'error');
    }
}

async function testMetricoolConfig() {
    const token = document.getElementById('metricool-token').value.trim();
    const userId = document.getElementById('metricool-user-id').value.trim();
    const blogId = document.getElementById('metricool-blog-id').value.trim();

    if (!token) {
        showToast('Enter API Token first', 'error');
        return;
    }

    showToast('Testing connection...', 'info');

    try {
        const response = await fetch('/api/config/metricool/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token, user_id: userId, blog_id: blogId })
        });

        const data = await response.json();

        if (data.success) {
            showToast('Connection successful!', 'success');
        } else {
            showToast('Connection failed: ' + (data.error || 'Check credentials'), 'error');
        }
    } catch (error) {
        showToast('Test failed: ' + error.message, 'error');
    }
}

// =====================
// APIFY CONFIG MODAL
// =====================

function showApifyConfigModal() {
    document.getElementById('apify-config-modal').classList.add('active');
    loadApifyConfig();
}

function closeApifyConfigModal() {
    document.getElementById('apify-config-modal').classList.remove('active');
}

async function loadApifyConfig() {
    try {
        const response = await fetch('/api/config/apify');
        const data = await response.json();
        if (data.success && data.config) {
            document.getElementById('apify-token').value = data.config.token || '';
        }
    } catch (error) {
        // Config not loaded yet
    }
}

async function saveApifyConfig() {
    const token = document.getElementById('apify-token').value.trim();

    if (!token) {
        showToast('API Token is required', 'error');
        return;
    }

    console.log('[Apify] Saving config...');

    try {
        const response = await fetch('/api/config/apify', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token })
        });

        const data = await response.json();
        console.log('[Apify] Save response:', data);

        if (data.success) {
            showToast('Apify connected!', 'success');
            closeApifyConfigModal();
            // Wait a moment then refresh status
            setTimeout(async () => {
                console.log('[Apify] Checking status...');
                const statusResp = await fetch('/api/apify/status');
                const statusData = await statusResp.json();
                console.log('[Apify] Status response:', statusData);
                checkAPIStatus();
                checkApifyStatus();
            }, 500);
        } else {
            showToast(data.error || 'Failed to save', 'error');
        }
    } catch (error) {
        console.error('[Apify] Save error:', error);
        showToast('Error saving config', 'error');
    }
}

async function testApifyConfig() {
    const token = document.getElementById('apify-token').value.trim();

    if (!token) {
        showToast('Enter API Token first', 'error');
        return;
    }

    showToast('Testing connection...', 'info');

    try {
        const response = await fetch('/api/config/apify/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token })
        });

        const data = await response.json();

        if (data.success) {
            showToast(`Connected as: ${data.username || 'user'}`, 'success');
        } else {
            showToast('Connection failed: ' + (data.error || 'Invalid token'), 'error');
        }
    } catch (error) {
        showToast('Test failed: ' + error.message, 'error');
    }
}

// =====================
// API KEYS MANAGEMENT
// =====================

async function loadApiKeys() {
    try {
        const response = await fetch('/api/keys/status');
        const data = await response.json();

        if (data.success) {
            // Update status badges for all services
            updateAPIBadge('openai-status', data.openai);
            updateAPIBadge('anthropic-status', data.anthropic);
            updateAPIBadge('veo-status', data.google);
            updateAPIBadge('linkedin-status', data.linkedin);
            updateAPIBadge('x-status', data.twitter);
            updateAPIBadge('unsplash-status', data.unsplash);
            updateAPIBadge('pexels-status', data.pexels);
            updateAPIBadge('pixabay-status', data.pixabay);
            updateAPIBadge('replicate-status', data.replicate);
            updateAPIBadge('metricool-status', data.metricool);
            updateAPIBadge('apify-status', data.apify);

            // Fill in masked values to show keys are configured
            if (data.values) {
                const fieldMap = {
                    'openai': 'api-openai',
                    'anthropic': 'api-anthropic',
                    'google': 'api-google',
                    'linkedin_client_id': 'api-linkedin-client-id',
                    'linkedin_client_secret': 'api-linkedin-client-secret',
                    'linkedin_access_token': 'api-linkedin-access-token',
                    'twitter_api_key': 'api-twitter-key',
                    'twitter_api_secret': 'api-twitter-secret',
                    'twitter_access_token': 'api-twitter-access-token',
                    'twitter_access_secret': 'api-twitter-access-secret',
                    'twitter_bearer': 'api-twitter-bearer',
                    'unsplash': 'api-unsplash',
                    'pexels': 'api-pexels',
                    'pixabay': 'api-pixabay',
                    'replicate': 'api-replicate'
                };

                for (const [key, fieldId] of Object.entries(fieldMap)) {
                    const el = document.getElementById(fieldId);
                    if (el && data.values[key]) {
                        el.placeholder = data.values[key] + ' (configured)';
                        el.classList.add('has-value');
                    }
                }
            }
        }
    } catch (error) {
        console.error('Error loading API keys status:', error);
    }
}

async function saveAllApiKeys() {
    const keys = {
        // AI Services
        openai: document.getElementById('api-openai')?.value.trim(),
        anthropic: document.getElementById('api-anthropic')?.value.trim(),
        google: document.getElementById('api-google')?.value.trim(),

        // LinkedIn
        linkedin_client_id: document.getElementById('api-linkedin-client-id')?.value.trim(),
        linkedin_client_secret: document.getElementById('api-linkedin-client-secret')?.value.trim(),
        linkedin_access_token: document.getElementById('api-linkedin-access-token')?.value.trim(),

        // X/Twitter
        twitter_api_key: document.getElementById('api-twitter-key')?.value.trim(),
        twitter_api_secret: document.getElementById('api-twitter-secret')?.value.trim(),
        twitter_access_token: document.getElementById('api-twitter-access-token')?.value.trim(),
        twitter_access_secret: document.getElementById('api-twitter-access-secret')?.value.trim(),
        twitter_bearer: document.getElementById('api-twitter-bearer')?.value.trim(),

        // Image Services
        unsplash: document.getElementById('api-unsplash')?.value.trim(),
        pexels: document.getElementById('api-pexels')?.value.trim(),
        pixabay: document.getElementById('api-pixabay')?.value.trim(),

        // Utilities
        replicate: document.getElementById('api-replicate')?.value.trim()
    };

    // Only include non-empty values
    const filteredKeys = {};
    for (const [key, value] of Object.entries(keys)) {
        if (value) {
            filteredKeys[key] = value;
        }
    }

    if (Object.keys(filteredKeys).length === 0) {
        showToast('No API keys to save', 'error');
        return;
    }

    try {
        const response = await fetch('/api/keys/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(filteredKeys)
        });

        const data = await response.json();

        if (data.success) {
            showToast(`Saved ${data.count} API keys`, 'success');
            // Refresh status
            setTimeout(() => {
                checkAPIStatus();
                loadApiKeys();
            }, 500);
        } else {
            showToast(data.error || 'Failed to save', 'error');
        }
    } catch (error) {
        showToast('Error saving API keys: ' + error.message, 'error');
    }
}
