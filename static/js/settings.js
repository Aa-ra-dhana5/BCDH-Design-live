// Settings Page JavaScript

let currentFeeds = [];
let currentKeywords = [];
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
    loadXKeywords();
    loadSettings();
    loadXSettings();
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
            currentKeywords = xConfig.search_keywords || ['AI', 'Machine Learning', 'Tech Innovation'];
            renderKeywordsList();
        }
    } catch (error) {
        currentKeywords = ['AI', 'Machine Learning', 'Tech Innovation'];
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
        tech: 'Tech News',
        ai: 'AI & ML',
        business: 'Business',
        programming: 'Programming',
        marketing: 'Marketing',
        design: 'Design',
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
        'Professional, modern, high quality image suitable for LinkedIn. Clean design, business context.';
    const videoPrompt = localStorage.getItem('defaultVideoPrompt') ||
        'Cinematic footage with smooth camera movement, professional lighting, 4K quality.';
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
