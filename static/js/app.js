// Bryzant CMS - Web Interface JavaScript

let currentContent = [];
let currentFilter = 'all';
let currentPreviewContent = null;
let linkedinContent = null;
let selectedImageUrl = null;  // Track selected image for posting
let generatedVideoUrl = null;  // Track generated video URL
let generatedVideoData = null; // Track generated video base64 data
let isEditMode = false;  // Track if user is editing the LinkedIn text

// AI model selection
let selectedAIModel = 'claude';
let claudeContent = null;
let chatgptContent = null;

// =====================
// DOM helpers (AI preview)
// =====================

function getActiveAIVersionElement() {
    return document.querySelector('.ai-version.active');
}

function getActiveLinkedInContentElement() {
    const active = getActiveAIVersionElement();
    if (active) {
        const el = active.querySelector('.linkedin-content');
        if (el) return el;
    }
    // Fallbacks (older markup / safety)
    return (
        document.getElementById(`linkedin-content-${selectedAIModel}`) ||
        document.getElementById('linkedin-content-claude') ||
        document.getElementById('linkedin-content-chatgpt')
    );
}

function getActiveLinkedInPreviewBoxElement() {
    const active = getActiveAIVersionElement();
    if (active) {
        const box = active.querySelector('.linkedin-preview');
        if (box) return box;
    }
    return document.querySelector('.linkedin-preview');
}

function syncLinkedinContentToSelectedModel(newContent) {
    linkedinContent = newContent;
    if (selectedAIModel === 'claude') {
        claudeContent = newContent;
    } else if (selectedAIModel === 'chatgpt') {
        chatgptContent = newContent;
    }
}

// Generated content arrays
let suggestedImages = [];
let generatedImages = [];
let generatedVideos = [];
let selectedVideoIndex = 0;
let selectedGeneratedImageIndex = -1;

// Media selection for posting
let selectedMediaType = 'none'; // 'none', 'image', 'video'

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Dashboard-only initialization (preview page does not have these elements)
    const contentGrid = document.getElementById('content-grid');
    if (contentGrid) {
        loadContent();
        loadConfig();
        loadServiceStatus();

        // Setup event delegation for preview buttons
        contentGrid.addEventListener('click', function(e) {
            const btn = e.target.closest('.btn-preview');
            if (btn) {
                const index = parseInt(btn.dataset.index, 10);
                if (!isNaN(index) && currentContent[index]) {
                    previewContent(currentContent[index], index);
                }
            }
        });
    }
});

// Load all content
async function loadContent() {
    try {
        const response = await fetch('/api/content');
        const data = await response.json();
        
        if (data.success) {
            currentContent = data.content;
            renderContent();
            updateStats();
        } else {
            showToast('Error loading: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

// Render content cards
function renderContent() {
    const grid = document.getElementById('content-grid');
    const filtered = currentContent.filter(item => {
        if (currentFilter === 'all') return true;
        // Handle X/Twitter filter - match both 'x' and 'twitter' types
        if (currentFilter === 'twitter') {
            return item.type === 'x' || item.type === 'twitter';
        }
        // Handle category-based filters (release, event, chart)
        if (['release', 'event', 'chart'].includes(currentFilter)) {
            return item.category === currentFilter;
        }
        return item.type === currentFilter;
    });
    
    if (filtered.length === 0) {
        grid.innerHTML = `
            <div class="loading">
                <p style="font-size: 48px;">📭</p>
                <p>No content available</p>
                <p style="font-size: 14px; margin-top: 8px;">Add content manually or wait for RSS updates</p>
            </div>
        `;
        return;
    }
    
    grid.innerHTML = filtered.map((item, idx) => {
        // Find the actual index in currentContent array
        const actualIndex = currentContent.indexOf(item);
        // Determine badge type and text
        let badgeType = item.type === 'x' ? 'twitter' : item.type;
        let badgeText = 'Manual';
        if (item.type === 'rss') {
            // Show category for RSS content
            if (item.category === 'release') {
                badgeType = 'release';
                badgeText = 'Release';
            } else if (item.category === 'event') {
                badgeType = 'event';
                badgeText = 'Event';
            } else if (item.category === 'chart') {
                badgeType = 'chart';
                badgeText = 'Chart';
            } else {
                badgeText = 'News';
            }
        } else if (item.type === 'x' || item.type === 'twitter') {
            badgeText = 'X Post';
        } else if (item.type === 'research') {
            badgeText = 'Research';
        }
        return `
        <div class="content-card">
            <div class="content-header">
                <div>
                    <div class="content-title">${escapeHtml(item.title || item.source)}</div>
                    <span class="content-badge badge-${badgeType}">
                        ${badgeText}
                    </span>
                </div>
            </div>

            ${item.image_url ? `<img src="${escapeHtml(item.image_url)}" class="content-image" alt="Content image" onerror="handleImageError(this)">` : ''}

            <div class="content-text">${escapeHtml(item.text)}</div>

            <div class="content-meta">
                <span>${formatDate(item.created_at)}</span>
                <span class="content-score">${(item.score * 100).toFixed(0)}%</span>
            </div>

            ${item.url ? `
                <div style="margin-top: 12px;">
                    <a href="${escapeHtml(item.url)}" target="_blank" class="source-link">Source</a>
                </div>
            ` : ''}

            <div class="content-actions">
                <button class="btn-small btn-preview" data-index="${actualIndex}">
                    Preview
                </button>
            </div>
        </div>
    `;
    }).join('');
}

// Filter content
function filterContent(type) {
    currentFilter = type;
    
    // Update active button
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');
    
    renderContent();
}

// Update statistics
function updateStats() {
    const totalContent = currentContent.length;
    const avgScore = totalContent > 0 
        ? (currentContent.reduce((sum, item) => sum + item.score, 0) / totalContent)
        : 0;
    
    document.getElementById('total-content').textContent = totalContent;
    document.getElementById('avg-score').textContent = avgScore.toFixed(2);
}

// Load configuration
async function loadConfig() {
    try {
        const response = await fetch('/api/config');
        const data = await response.json();
        
        if (data.success) {
            const config = data.config;
            const linkedin = config.linkedin || {};
            const days = linkedin.post_days || ['Tuesday', 'Thursday'];
            const time = linkedin.post_time || '09:00';
            
            document.getElementById('next-post').textContent = 
                `${getDayShort(days[0])}, ${time}`;
        }
    } catch (error) {
        console.error('Error loading config:', error);
    }
}

// Preview content - navigate to preview page or open modal
async function previewContent(item, index) {
    // If on index page, store content in sessionStorage and navigate to preview
    if (window.location.pathname === '/') {
        // Store the item in sessionStorage so preview page loads instantly
        sessionStorage.setItem('previewContent', JSON.stringify(item));
        window.location.href = `/preview`;
        return;
    }

    currentPreviewContent = item;
    linkedinContent = null;
    selectedImageUrl = item.image_url || null;  // Set initial image

    // Reset edit mode
    isEditMode = false;
    const previewBox = getActiveLinkedInPreviewBoxElement();
    if (previewBox) previewBox.classList.remove('edit-mode');
    const editBtn = document.getElementById('edit-toggle-btn');
    if (editBtn) {
        editBtn.classList.remove('editing');
        editBtn.textContent = '✏️ Edit';
    }
    const editor = document.getElementById('linkedin-editor');
    if (editor) editor.style.display = 'none';
    const contentDiv = getActiveLinkedInContentElement();
    if (contentDiv) contentDiv.style.display = 'block';

    // Reset video state (with null checks)
    generatedVideoUrl = null;
    generatedVideoData = null;
    const videoPreviewEl = document.getElementById('video-preview-grid');
    const removeVideoBtnEl = document.getElementById('remove-video-btn');
    const videoPromptEl = document.getElementById('video-prompt');
    if (videoPreviewEl) videoPreviewEl.innerHTML = '<div class="video-preview-placeholder"><p class="no-video-text">No video generated yet</p></div>';
    if (removeVideoBtnEl) removeVideoBtnEl.style.display = 'none';
    if (videoPromptEl) videoPromptEl.value = '';

    // Show modal
    const modal = document.getElementById('preview-modal');
    modal.classList.add('active');

    // Reset media selection
    resetMediaSelection();

    // Build original content HTML
    let originalHtml = '';

    // Add title if different from source
    if (item.title && item.title !== item.source) {
        originalHtml += `<strong style="display:block;margin-bottom:12px;font-size:16px;color:var(--text-primary);">${escapeHtml(item.title)}</strong>`;
    }

    // Check if content contains HTML (images, links, etc.)
    const hasHtml = item.text && /<[a-z][\s\S]*>/i.test(item.text);
    
    if (hasHtml) {
        // Content already contains HTML (with images and links preserved)
        // Render it directly but ensure it's safe
        originalHtml += item.text;
    } else {
        // Plain text content - add image if available and convert newlines
        if (item.image_url) {
            originalHtml += `<img src="${escapeHtml(item.image_url)}" class="original-image" alt="Content image" onerror="this.style.display='none'">`;
        }
        // Add text content with proper line breaks
        originalHtml += escapeHtml(item.text).replace(/\n/g, '<br>');
    }

    // Add URL link if available
    if (item.url) {
        originalHtml += `<br><br><a href="${escapeHtml(item.url)}" target="_blank" style="color:var(--primary);">🔗 View original</a>`;
    }

    document.getElementById('original-content').innerHTML = originalHtml;
    document.getElementById('original-source').textContent = item.source;
    document.getElementById('original-score').textContent = `⭐ ${(item.score * 100).toFixed(0)}%`;

    // Update selected image preview
    updateSelectedImagePreview();

    // Load available images from other posts
    loadAvailableImages(item);

    // Load suggested images based on content
    loadSuggestedImages();

    // Show original post image if available
    showOriginalPostImage();

    // Reset AI model state (with null checks for new elements)
    claudeContent = null;
    chatgptContent = null;
    selectedAIModel = 'claude';
    const aiModelSelect = document.getElementById('ai-model-select');
    if (aiModelSelect) aiModelSelect.value = 'claude';

    // Show only Claude version initially (with null checks)
    const claudeVersionEl = document.getElementById('claude-version');
    const chatgptVersionEl = document.getElementById('chatgpt-version');
    if (claudeVersionEl) {
        claudeVersionEl.style.display = 'block';
        claudeVersionEl.classList.add('active');
    }
    if (chatgptVersionEl) {
        chatgptVersionEl.style.display = 'none';
        chatgptVersionEl.classList.remove('active');
    }

    // Reset generated images/videos (with null checks)
    generatedImages = [];
    generatedVideos = [];
    const genImgSection = document.getElementById('generated-images-section');
    if (genImgSection) genImgSection.style.display = 'none';

    // Disable edit button while loading
    const editBtnEl = document.getElementById('edit-toggle-btn');
    if (editBtnEl) editBtnEl.disabled = true;

    // Show loading for LinkedIn version (Claude)
    const linkedinContentClaude = document.getElementById('linkedin-content-claude');
    if (linkedinContentClaude) {
        linkedinContentClaude.innerHTML = `
            <div class="loading-small">
                <div class="spinner-small"></div>
                <p>AI is rewriting...</p>
            </div>
        `;
    }

    // Fallback for old element ID
    const linkedinContentLegacy = document.getElementById('linkedin-content');
    if (linkedinContentLegacy && !linkedinContentClaude) {
        linkedinContentLegacy.innerHTML = `
            <div class="loading-small">
                <div class="spinner-small"></div>
                <p>AI is rewriting...</p>
            </div>
        `;
    }
    
    // Rewrite content
    try {
        const response = await fetch('/api/rewrite', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content: item, model: 'claude' })
        });

        const data = await response.json();

        if (data.success) {
            linkedinContent = data.content;
            claudeContent = data.content;

            // Format LinkedIn content
            const formattedHtml = formatLinkedInContent(data.content);

            // Update Claude version display
            const claudeContentEl = document.getElementById('linkedin-content-claude');
            const legacyContentEl = document.getElementById('linkedin-content');

            if (claudeContentEl) {
                claudeContentEl.innerHTML = formattedHtml;
            }
            if (legacyContentEl && !claudeContentEl) {
                legacyContentEl.innerHTML = formattedHtml;
            }

            updateCharCount();

            // Enable edit button
            const editBtnEl = document.getElementById('edit-toggle-btn');
            if (editBtnEl) editBtnEl.disabled = false;
        } else {
            const errorHtml = `<p style="color: var(--danger);">❌ Error: ${data.error}</p>`;
            const claudeContentEl = document.getElementById('linkedin-content-claude');
            const legacyContentEl = document.getElementById('linkedin-content');
            if (claudeContentEl) claudeContentEl.innerHTML = errorHtml;
            if (legacyContentEl && !claudeContentEl) legacyContentEl.innerHTML = errorHtml;
        }
    } catch (error) {
        const errorHtml = `<p style="color: var(--danger);">❌ Network error</p>`;
        const claudeContentEl = document.getElementById('linkedin-content-claude');
        const legacyContentEl = document.getElementById('linkedin-content');
        if (claudeContentEl) claudeContentEl.innerHTML = errorHtml;
        if (legacyContentEl && !claudeContentEl) legacyContentEl.innerHTML = errorHtml;
    }
}

function updateCharCount() {
    const charCountEl = document.getElementById('char-count');
    if (charCountEl && linkedinContent) {
        charCountEl.textContent = `${linkedinContent.length} characters`;
    }
}

// Regenerate content with user adjustments
async function regenerateWithAdjustments() {
    if (!currentPreviewContent) {
        showToast('No content available to adjust', 'error');
        return;
    }

    const adjustmentInput = document.getElementById('ai-adjustment');
    const adjustments = adjustmentInput.value.trim();

    if (!adjustments) {
        showToast('Please enter adjustments', 'error');
        adjustmentInput.focus();
        return;
    }

    const btn = document.getElementById('regenerate-btn');
    const linkedinContentDiv = getActiveLinkedInContentElement();
    if (!linkedinContentDiv) {
        showToast('Preview content area not found', 'error');
        return;
    }

    // Show loading state
    btn.disabled = true;
    btn.textContent = 'Generating...';
    linkedinContentDiv.innerHTML = `
        <div class="loading-small">
            <div class="spinner-small"></div>
            <p>AI adjusting text...</p>
        </div>
    `;

    try {
        const response = await fetch('/api/rewrite', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: currentPreviewContent,
                adjustments: adjustments,
                previous_version: linkedinContent  // Send previous version for context
            })
        });

        const data = await response.json();

        if (data.success) {
            syncLinkedinContentToSelectedModel(data.content);
            linkedinContentDiv.innerHTML = formatLinkedInContent(linkedinContent);
            const charCountEl = document.getElementById('char-count');
            if (charCountEl) charCountEl.textContent = `${linkedinContent.length} characters`;

            // Enable edit button
            const editBtnEl = document.getElementById('edit-toggle-btn');
            if (editBtnEl) editBtnEl.disabled = false;

            // Clear adjustment input after successful regeneration
            adjustmentInput.value = '';
            showToast('Text adjusted!', 'success');
        } else {
            linkedinContentDiv.innerHTML = `<p style="color: var(--danger);">Error: ${data.error}</p>`;
            showToast('Error adjusting: ' + data.error, 'error');
        }
    } catch (error) {
        linkedinContentDiv.innerHTML = `<p style="color: var(--danger);">Netzwerkfehler</p>`;
        showToast('Network error: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Apply';
    }
}

// Post to LinkedIn (with AI-rewritten content)
async function postToLinkedIn() {
    if (!linkedinContent) {
        showToast('Please wait until the content is rewritten', 'error');
        return;
    }

    await postContent(linkedinContent, 'post-btn', '🚀 Post Now');
}

// Post to Metricool platforms (Instagram, TikTok, YouTube, Facebook)
async function postToMetricool(platform) {
    const content = linkedinContent || (currentPreviewContent ? currentPreviewContent.text : null);
    if (!content) {
        showToast('No content to post', 'error');
        return;
    }

    const platformNames = {
        'instagram': { name: 'Instagram', btn: 'post-ig-btn', label: 'IG' },
        'tiktok': { name: 'TikTok', btn: 'post-tt-btn', label: 'TT' },
        'youtube': { name: 'YouTube', btn: 'post-yt-btn', label: 'YT' },
        'facebook': { name: 'Facebook', btn: 'post-fb-btn', label: 'FB' }
    };

    const platformInfo = platformNames[platform];
    if (!platformInfo) {
        showToast('Unknown platform', 'error');
        return;
    }

    const btn = document.getElementById(platformInfo.btn);
    btn.disabled = true;
    btn.textContent = '...';

    try {
        // Build post data based on selected media type
        const postData = {
            content: content,
            platforms: [platform]
        };

        // Add media based on user's selection
        const selectedMedia = getSelectedMediaForPost();
        if (selectedMedia.type === 'image' && selectedMedia.url) {
            postData.media_url = selectedMedia.url;
        } else if (selectedMedia.type === 'video' && selectedMedia.url) {
            postData.media_url = selectedMedia.url;
        }

        // Platform-specific options
        if (platform === 'instagram') {
            postData.instagram_type = selectedMedia.type === 'video' ? 'REEL' : 'FEED';
        }
        if (platform === 'youtube') {
            postData.youtube_short = true;
            postData.youtube_title = currentPreviewContent?.title || content.substring(0, 100);
        }

        const response = await fetch('/api/metricool/post', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(postData)
        });

        const data = await response.json();

        if (data.success) {
            showToast(`✅ Posted to ${platformInfo.name}!`, 'success');
        } else {
            showToast(`❌ ${platformInfo.name}: ${data.error}`, 'error');
        }
    } catch (error) {
        showToast(`❌ Network error: ${error.message}`, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = platformInfo.label;
    }
}

// Post to WordPress
async function postToWordPress() {
    const content = linkedinContent || (currentPreviewContent ? currentPreviewContent.text : null);
    if (!content) {
        showToast('No content to post', 'error');
        return;
    }

    const btn = document.getElementById('post-wp-btn');
    btn.disabled = true;
    btn.textContent = '...';

    try {
        const postData = {
            content: content,
            title: currentPreviewContent?.title || content.substring(0, 60) + '...',
            status: 'draft'  // Default to draft for review
        };

        // Add media based on user's selection
        const selectedMedia = getSelectedMediaForPost();
        if (selectedMedia.type === 'image' && selectedMedia.url) {
            postData.featured_image_url = selectedMedia.url;
        }

        const response = await fetch('/api/wordpress/post', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(postData)
        });

        const data = await response.json();

        if (data.success) {
            showToast(`✅ Created WordPress draft! ID: ${data.post_id}`, 'success');
        } else {
            showToast(`❌ WordPress: ${data.error}`, 'error');
        }
    } catch (error) {
        showToast(`❌ Network error: ${error.message}`, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = 'WP';
    }
}

// Repost original content without AI rewriting
async function repostOriginal() {
    if (!currentPreviewContent) {
        showToast('No content to repost', 'error');
        return;
    }

    const originalText = currentPreviewContent.text;
    await postContent(originalText, 'repost-btn', '📋 Repost Original');
}

// Generic post function
async function postContent(content, btnId, btnLabel) {
    const btn = document.getElementById(btnId);
    btn.disabled = true;
    btn.textContent = 'Posting...';

    try {
        // Build post data based on selected media type
        const postData = {
            content: content
        };

        // Add media based on user's selection
        const selectedMedia = getSelectedMediaForPost();
        if (selectedMedia.type === 'image' && selectedMedia.url) {
            postData.image_url = selectedMedia.url;
        } else if (selectedMedia.type === 'video' && (selectedMedia.url || selectedMedia.data)) {
            postData.video_url = selectedMedia.url;
            if (selectedMedia.data) {
                postData.video_data = selectedMedia.data;
            }
        }

        const response = await fetch('/api/post', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(postData)
        });

        const data = await response.json();

        if (data.success) {
            showToast('✅ Successfully posted to LinkedIn!', 'success');
            closePreviewModal();
            setTimeout(loadContent, 1000);
        } else {
            showToast('❌ Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('❌ Network error: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = btnLabel;
    }
}

// Schedule post for later
async function schedulePost() {
    if (!linkedinContent && !currentPreviewContent) {
        showToast('No content to schedule', 'error');
        return;
    }

    const content = linkedinContent || currentPreviewContent.text;

    // Show schedule modal
    const scheduleTime = prompt(
        'When should the post be published?\n\nFormat: YYYY-MM-DD HH:MM\nExample: 2025-02-01 09:00',
        getDefaultScheduleTime()
    );

    if (!scheduleTime) return;

    // Validate format
    const dateRegex = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/;
    if (!dateRegex.test(scheduleTime)) {
        showToast('Invalid date format. Please use YYYY-MM-DD HH:MM.', 'error');
        return;
    }

    try {
        // Build schedule data based on selected media type
        const scheduleData = {
            content: content,
            scheduled_time: scheduleTime,
            original_id: currentPreviewContent?.id
        };

        // Add media based on user's selection
        const selectedMedia = getSelectedMediaForPost();
        if (selectedMedia.type === 'image' && selectedMedia.url) {
            scheduleData.image_url = selectedMedia.url;
        } else if (selectedMedia.type === 'video' && selectedMedia.url) {
            scheduleData.video_url = selectedMedia.url;
        }

        const response = await fetch('/api/schedule', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(scheduleData)
        });

        const data = await response.json();

        if (data.success) {
            showToast(`✅ Post scheduled for ${scheduleTime}`, 'success');
            closePreviewModal();
        } else {
            showToast('❌ Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('❌ Network error: ' + error.message, 'error');
    }
}

// Get default schedule time (next business day at 9:00)
function getDefaultScheduleTime() {
    const now = new Date();
    now.setDate(now.getDate() + 1);  // Tomorrow
    now.setHours(9, 0, 0, 0);

    // Skip weekends
    while (now.getDay() === 0 || now.getDay() === 6) {
        now.setDate(now.getDate() + 1);
    }

    return now.toISOString().slice(0, 16).replace('T', ' ');
}

// Post to X
async function postToX() {
    const content = linkedinContent || (currentPreviewContent ? currentPreviewContent.text : null);

    if (!content) {
        showToast('No content to post', 'error');
        return;
    }

    // Check character limit for X
    if (content.length > 280) {
        const proceed = confirm(`The text has ${content.length} characters (max 280 for X). It will be truncated. Continue?`);
        if (!proceed) return;
    }

    const btn = document.getElementById('post-x-btn');
    btn.disabled = true;
    btn.textContent = 'Posting...';

    try {
        const response = await fetch('/api/post-x', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: content,
                image_url: selectedImageUrl
            })
        });

        const data = await response.json();

        if (data.success) {
            showToast('Successfully posted to X!', 'success');
            if (data.url) {
                window.open(data.url, '_blank');
            }
        } else {
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '𝕏 Post';
    }
}

// Show add modal
function showAddModal() {
    document.getElementById('add-modal').classList.add('active');
    document.getElementById('manual-source').value = '';
    document.getElementById('manual-url').value = '';
    document.getElementById('manual-image-url').value = '';
    document.getElementById('manual-content').value = '';
}

// Close add modal
function closeAddModal() {
    document.getElementById('add-modal').classList.remove('active');
}

// Close preview modal
function closePreviewModal() {
    document.getElementById('preview-modal').classList.remove('active');
    currentPreviewContent = null;
    linkedinContent = null;
    selectedImageUrl = null;
    generatedVideoUrl = null;
    generatedVideoData = null;

    // Reset edit mode
    isEditMode = false;
    const previewBox = document.querySelector('.linkedin-preview');
    if (previewBox) previewBox.classList.remove('edit-mode');
    const editBtn = document.getElementById('edit-toggle-btn');
    if (editBtn) {
        editBtn.classList.remove('editing');
        editBtn.textContent = '✏️ Edit';
    }
}

// Toggle edit mode for LinkedIn content
function toggleEditMode() {
    const previewBox = getActiveLinkedInPreviewBoxElement();
    const editBtn = document.getElementById('edit-toggle-btn');
    const editor = document.getElementById('linkedin-editor');
    const contentDiv = getActiveLinkedInContentElement();

    if (!previewBox || !editBtn || !editor || !contentDiv) {
        showToast('Edit UI not ready yet', 'error');
        return;
    }

    if (!isEditMode) {
        // Switch to edit mode
        isEditMode = true;
        previewBox.classList.add('edit-mode');
        editBtn.classList.add('editing');
        editBtn.textContent = '✅ Fertig';

        // Put current content into editor
        editor.value = linkedinContent || '';
        editor.style.display = 'block';
        contentDiv.style.display = 'none';
        editor.focus();

        // Update character count on input
        editor.oninput = function() {
            syncLinkedinContentToSelectedModel(editor.value);
            const charCountEl = document.getElementById('char-count');
            if (charCountEl) charCountEl.textContent = `${editor.value.length} characters`;
        };
    } else {
        // Switch back to view mode
        isEditMode = false;
        previewBox.classList.remove('edit-mode');
        editBtn.classList.remove('editing');
        editBtn.textContent = '✏️ Edit';

        // Save edited content
        syncLinkedinContentToSelectedModel(editor.value);
        editor.style.display = 'none';
        contentDiv.style.display = 'block';

        // Re-render the formatted content
        contentDiv.innerHTML = formatLinkedInContent(linkedinContent || '');
        const charCountEl = document.getElementById('char-count');
        if (charCountEl) charCountEl.textContent = `${(linkedinContent || '').length} characters`;

        showToast('Text gespeichert!', 'success');
    }
}

// Update the selected image preview display
function updateSelectedImagePreview() {
    const previewContainer = document.getElementById('selected-image-preview');
    const removeBtn = document.getElementById('remove-image-btn');
    const customUrlInput = document.getElementById('custom-image-url');

    previewContainer.classList.remove('loading');

    if (selectedImageUrl) {
        previewContainer.innerHTML = `<img src="${escapeHtml(selectedImageUrl)}" alt="Selected image" onerror="handleSelectedImageError(this)">`;
        previewContainer.classList.add('has-image');
        if (removeBtn) removeBtn.style.display = 'inline-flex';
        if (customUrlInput) customUrlInput.value = selectedImageUrl;

        // Enable image option in media selection
        enableMediaOption('image');
        // Auto-select image if no media was selected and no video
        if (selectedMediaType === 'none' && !generatedVideoUrl) {
            const imageRadio = document.querySelector('input[name="post-media"][value="image"]');
            if (imageRadio) {
                imageRadio.checked = true;
                selectedMediaType = 'image';
            }
        }
        updateMediaSelectionPreview();
    } else {
        previewContainer.innerHTML = '<p class="no-image-text">No image selected<br><br>Click "Generate Image with AI" or select an existing image below</p>';
        previewContainer.classList.remove('has-image');
        if (removeBtn) removeBtn.style.display = 'none';
        if (customUrlInput) customUrlInput.value = '';

        // Disable image option if no image
        disableMediaOption('image');
    }
}

// Handle error for selected image
function handleSelectedImageError(img) {
    img.parentNode.innerHTML = '<p class="no-image-text">Image could not be loaded</p>';
    document.getElementById('selected-image-preview').classList.remove('has-image');
}

// Load available images from other posts for selection
function loadAvailableImages(currentItem) {
    const imageGrid = document.getElementById('image-grid');

    // Collect all images from content, prioritizing similar topics
    const availableImages = [];
    const currentText = (currentItem.text || '').toLowerCase();
    const currentTitle = (currentItem.title || '').toLowerCase();

    // Extract keywords from current item for relevance matching
    const keywords = extractKeywords(currentText + ' ' + currentTitle);

    currentContent.forEach(item => {
        if (item.image_url) {
            const itemText = (item.text || '').toLowerCase();
            const itemTitle = (item.title || '').toLowerCase();
            const itemKeywords = extractKeywords(itemText + ' ' + itemTitle);

            // Calculate relevance score based on keyword overlap
            const relevanceScore = calculateRelevance(keywords, itemKeywords);

            availableImages.push({
                url: item.image_url,
                source: item.source || item.title || 'Unbekannt',
                relevance: relevanceScore,
                isCurrentItem: item.id === currentItem.id
            });
        }
    });

    // Sort by relevance (higher first), but put current item's image first
    availableImages.sort((a, b) => {
        if (a.isCurrentItem) return -1;
        if (b.isCurrentItem) return 1;
        return b.relevance - a.relevance;
    });

    // Remove duplicates by URL
    const uniqueImages = [];
    const seenUrls = new Set();
    for (const img of availableImages) {
        if (!seenUrls.has(img.url)) {
            seenUrls.add(img.url);
            uniqueImages.push(img);
        }
    }

    if (uniqueImages.length === 0) {
        imageGrid.innerHTML = '<div class="no-images-available">No existing images available.<br>Use "Generate Image with AI" above!</div>';
        return;
    }

    // Render image grid
    imageGrid.innerHTML = uniqueImages.map((img, index) => `
        <div class="image-option ${selectedImageUrl === img.url ? 'selected' : ''}"
             onclick="selectImage('${escapeHtml(img.url)}')"
             title="${escapeHtml(img.source)}${img.isCurrentItem ? ' (Original)' : ''}">
            <img src="${escapeHtml(img.url)}" alt="Image from ${escapeHtml(img.source)}" onerror="this.parentNode.style.display='none'">
            <span class="image-source">${img.isCurrentItem ? '★ ' : ''}${escapeHtml(img.source.substring(0, 20))}</span>
            <span class="check-mark">✓</span>
        </div>
    `).join('');
}

// Extract keywords from text for relevance matching
function extractKeywords(text) {
    const stopWords = ['the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'dare', 'ought', 'used', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'what', 'which', 'who', 'whom', 'whose', 'where', 'when', 'why', 'how', 'all', 'each', 'every', 'both', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 'just', 'also', 'now', 'der', 'die', 'das', 'und', 'oder', 'aber', 'in', 'auf', 'an', 'zu', 'für', 'von', 'mit', 'ist', 'sind', 'war', 'waren', 'sein', 'haben', 'hat', 'hatte', 'werden', 'wird', 'wurde', 'ein', 'eine', 'einer', 'eines', 'einem', 'einen', 'ich', 'du', 'er', 'sie', 'es', 'wir', 'ihr'];

    const words = text.toLowerCase()
        .replace(/[^a-z0-9äöüß\s]/g, ' ')
        .split(/\s+/)
        .filter(word => word.length > 3 && !stopWords.includes(word));

    return [...new Set(words)];
}

// Calculate relevance score between two keyword sets
function calculateRelevance(keywords1, keywords2) {
    if (keywords1.length === 0 || keywords2.length === 0) return 0;

    let matches = 0;
    for (const kw of keywords1) {
        if (keywords2.includes(kw)) {
            matches++;
        }
    }

    return matches / Math.max(keywords1.length, keywords2.length);
}

// Select an image from the grid
function selectImage(url) {
    selectedImageUrl = url;
    updateSelectedImagePreview();

    // Update grid selection state
    document.querySelectorAll('.image-option').forEach(el => {
        el.classList.remove('selected');
        if (el.querySelector('img') && el.querySelector('img').src === url) {
            el.classList.add('selected');
        }
    });

    // Also check by onclick attribute
    document.querySelectorAll('.image-option').forEach(el => {
        const onclickAttr = el.getAttribute('onclick') || '';
        if (onclickAttr.includes(url)) {
            el.classList.add('selected');
        }
    });
}

// Remove the selected image
function removeSelectedImage() {
    selectedImageUrl = null;
    updateSelectedImagePreview();

    // Update grid selection state
    document.querySelectorAll('.image-option').forEach(el => {
        el.classList.remove('selected');
    });
}

// Set custom image URL from input
function setCustomImageUrl() {
    const input = document.getElementById('custom-image-url');
    const url = input.value.trim();

    if (url) {
        // Basic URL validation
        if (url.startsWith('http://') || url.startsWith('https://')) {
            selectedImageUrl = url;
            updateSelectedImagePreview();

            // Update grid selection
            document.querySelectorAll('.image-option').forEach(el => {
                el.classList.remove('selected');
            });

            showToast('Image URL applied', 'success');
        } else {
            showToast('Please enter a valid URL (https://...)', 'error');
        }
    }
}

// Generate AI image using DALL-E
async function generateAIImage() {
    if (!currentPreviewContent) {
        showToast('No content available to generate', 'error');
        return;
    }

    const btn = document.getElementById('generate-image-btn');
    const previewContainer = document.getElementById('selected-image-preview');
    const generatedSection = document.getElementById('generated-images-section');
    const generatedGrid = document.getElementById('generated-images-grid');

    // Get settings from UI
    const aspectRatio = document.getElementById('image-aspect-ratio')?.value || '1:1';
    const outputCount = parseInt(document.getElementById('image-output-count')?.value || '1', 10);
    const model = document.getElementById('image-model')?.value || 'dall-e-3';
    const customPrompt = document.getElementById('image-prompt')?.value.trim();

    // Show loading state
    btn.disabled = true;
    btn.textContent = 'Generating images...';
    previewContainer.classList.add('loading');
    previewContainer.innerHTML = `
        <div class="generating-indicator">
            <div class="spinner-small"></div>
            <p>AI is generating ${outputCount} image(s) with ${model}...</p>
            <p style="font-size: 11px;">(This may take up to 30 seconds)</p>
        </div>
    `;

    try {
        const response = await fetch('/api/generate-image', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: currentPreviewContent.text || '',
                title: currentPreviewContent.title || currentPreviewContent.source || '',
                prompt: customPrompt || null,
                aspect_ratio: aspectRatio,
                output_count: outputCount,
                model: model
            })
        });

        const data = await response.json();

        if (data.success) {
            // Handle multiple images
            generatedImages = data.images || (data.image_url ? [data.image_url] : []);

            if (generatedImages.length > 0) {
                selectedImageUrl = generatedImages[0];
                selectedGeneratedImageIndex = 0;

                // Show generated images grid if multiple
                if (generatedImages.length > 1 && generatedSection && generatedGrid) {
                    generatedSection.style.display = 'block';
                    generatedGrid.innerHTML = generatedImages.map((url, idx) => `
                        <div class="generated-image-item ${idx === 0 ? 'selected' : ''}" onclick="selectGeneratedImage(${idx})">
                            <img src="${escapeHtml(url)}" alt="Generated ${idx + 1}">
                            <span class="select-badge">✓</span>
                        </div>
                    `).join('');
                }

                updateSelectedImagePreview();
                showToast(`${generatedImages.length} image(s) generated successfully!`, 'success');
            } else {
                previewContainer.innerHTML = '<p class="no-image-text">No images generated</p>';
                showToast('No images were generated', 'error');
            }

            // Update grid selection
            document.querySelectorAll('.image-option').forEach(el => {
                el.classList.remove('selected');
            });

            console.log('DALL-E prompt used:', data.prompt_used);
        } else {
            previewContainer.classList.remove('loading');
            previewContainer.innerHTML = '<p class="no-image-text">Error generating. Please try again.</p>';
            showToast('Error: ' + (data.error || 'Unknown error'), 'error');
        }
    } catch (error) {
        previewContainer.classList.remove('loading');
        previewContainer.innerHTML = '<p class="no-image-text">Network error. Please try again.</p>';
        showToast('Network error: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Generate Image with AI (DALL-E)';
        previewContainer.classList.remove('loading');
    }
}

// Select a generated image
function selectGeneratedImage(index) {
    selectedGeneratedImageIndex = index;
    selectedImageUrl = generatedImages[index];

    // Update selection state
    document.querySelectorAll('.generated-image-item').forEach((item, idx) => {
        item.classList.toggle('selected', idx === index);
    });

    updateSelectedImagePreview();
}

// Submit manual content
async function submitManualContent() {
    const source = document.getElementById('manual-source').value.trim();
    const url = document.getElementById('manual-url').value.trim();
    const imageUrl = document.getElementById('manual-image-url').value.trim();
    const content = document.getElementById('manual-content').value.trim();

    if (!content) {
        showToast('Please enter content', 'error');
        return;
    }

    try {
        const response = await fetch('/api/add-manual', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: content,
                source: source || 'Manuell',
                url: url || null,
                image_url: imageUrl || null
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast('✅ Content added!', 'success');
            closeAddModal();
            loadContent();
        } else {
            showToast('❌ Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('❌ Network error: ' + error.message, 'error');
    }
}

// Refresh content
function refreshContent() {
    loadContent();
    showToast('🔄 Content aktualisiert', 'success');
}

// Show toast notification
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

// Helper functions
function escapeHtml(text) {
    if (text === null || text === undefined) return '';
    const div = document.createElement('div');
    div.textContent = String(text);
    return div.innerHTML;
}

// Handle image loading errors - show placeholder instead of hiding
function handleImageError(img) {
    img.style.display = 'none';
    // Add a placeholder message after the hidden image
    const placeholder = document.createElement('div');
    placeholder.className = 'image-error-placeholder';
    placeholder.innerHTML = 'Image could not be loaded';
    img.parentNode.insertBefore(placeholder, img.nextSibling);
}

function formatDate(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diffHours = Math.floor((now - date) / (1000 * 60 * 60));
    
    if (diffHours < 1) return 'A few minutes ago';
    if (diffHours < 24) return `${diffHours} hours ago`;
    if (diffHours < 48) return 'Yesterday';
    
    return date.toLocaleDateString('en-US', { 
        day: '2-digit', 
        month: '2-digit',
        year: 'numeric'
    });
}

function getDayShort(day) {
    const days = {
        'Monday': 'Mo',
        'Tuesday': 'Di',
        'Wednesday': 'Mi',
        'Thursday': 'Do',
        'Friday': 'Fr',
        'Saturday': 'Sa',
        'Sunday': 'So'
    };
    return days[day] || day;
}

// =====================
// Video Generation (Veo)
// =====================

// Generate video using Google Veo
async function generateVideo() {
    if (!currentPreviewContent) {
        showToast('No content for video generation', 'error');
        return;
    }

    const btn = document.getElementById('generate-video-btn');
    const videoPreviewGrid = document.getElementById('video-preview-grid');
    const customPrompt = document.getElementById('video-prompt')?.value.trim();

    // Get settings from UI
    const aspectRatio = document.getElementById('video-aspect-ratio')?.value || '16:9';
    const outputCount = parseInt(document.getElementById('video-output-count')?.value || '1', 10);
    const model = document.getElementById('video-model')?.value || 'veo-3.1-generate-preview';
    const hasAudio = model.includes('veo-3');

    // Show loading state
    btn.disabled = true;
    btn.textContent = 'Generating video...';

    if (videoPreviewGrid) {
        videoPreviewGrid.innerHTML = `
            <div class="video-preview-placeholder">
                <div class="generating-indicator">
                    <div class="spinner-small"></div>
                    <p>AI is generating video${hasAudio ? ' with sound' : ''}...</p>
                    <p style="font-size: 11px;">(This may take up to 2 minutes)</p>
                </div>
            </div>
        `;
    }

    try {
        const response = await fetch('/api/generate-video', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: currentPreviewContent.text || '',
                title: currentPreviewContent.title || currentPreviewContent.source || '',
                prompt: customPrompt || null,
                model: model,
                aspect_ratio: aspectRatio,
                output_count: outputCount
            })
        });

        const data = await response.json();

        if (data.success) {
            if (data.video_url) {
                generatedVideoUrl = data.video_url;
                generatedVideoData = null;
                displayVideo(data.video_url);
            } else if (data.video_data) {
                // Handle base64 video data
                generatedVideoData = data.video_data;
                generatedVideoUrl = null;
                const mimeType = data.mime_type || 'video/mp4';
                const videoSrc = `data:${mimeType};base64,${data.video_data}`;
                displayVideo(videoSrc);
            }

            document.getElementById('remove-video-btn').style.display = 'inline-flex';
            showToast('Video generated successfully!', 'success');

            if (data.prompt_used) {
                console.log('Veo prompt used:', data.prompt_used);
            }
        } else {
            if (videoPreviewGrid) videoPreviewGrid.innerHTML = `<div class="video-preview-placeholder"><p class="no-video-text">Error: ${escapeHtml(data.error)}</p></div>`;
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        if (videoPreviewGrid) videoPreviewGrid.innerHTML = '<div class="video-preview-placeholder"><p class="no-video-text">Network error. Please try again.</p></div>';
        showToast('Network error: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Generate Video with AI (Veo)';
    }
}

// Display video in preview container
function displayVideo(src) {
    const videoPreview = document.getElementById('video-preview-grid');

    console.log('Displaying video from:', src);

    if (!videoPreview) {
        console.error('video-preview-grid element not found');
        return;
    }

    videoPreview.innerHTML = `
        <div class="video-preview-item selected" style="width: 100%;">
            <video controls autoplay muted loop style="max-width: 100%; max-height: 300px; border-radius: 8px;">
                <source src="${src}" type="video/mp4">
                Your browser does not support the video.
            </video>
        </div>
    `;

    // Enable video option in media selection
    enableMediaOption('video');
    // Auto-select video if no media was selected
    if (selectedMediaType === 'none') {
        const videoRadio = document.querySelector('input[name="post-media"][value="video"]');
        if (videoRadio) {
            videoRadio.checked = true;
            selectedMediaType = 'video';
        }
    }
    updateMediaSelectionPreview();
}

// Remove generated video
function removeVideo() {
    generatedVideoUrl = null;
    generatedVideoData = null;

    const videoPreview = document.getElementById('video-preview-grid');
    if (videoPreview) {
        videoPreview.innerHTML = '<div class="video-preview-placeholder"><p class="no-video-text">No video generated yet</p></div>';
    }

    const removeBtn = document.getElementById('remove-video-btn');
    if (removeBtn) removeBtn.style.display = 'none';

    const promptEl = document.getElementById('video-prompt');
    if (promptEl) promptEl.value = '';

    showToast('Video removed', 'success');
}

// Get current video for posting (URL or base64)
function getCurrentVideo() {
    if (generatedVideoUrl) {
        return { type: 'url', data: generatedVideoUrl };
    } else if (generatedVideoData) {
        return { type: 'base64', data: generatedVideoData };
    }
    return null;
}

// Close modals on background click
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('active');
    }
});

// =====================
// Service Status
// =====================

async function loadServiceStatus() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();

        if (data.success) {
            updateStatusDot('status-linkedin', data.linkedin);
            updateStatusDot('status-twitter', data.twitter);
            updateStatusDot('status-veo', data.veo);
        }
    } catch (error) {
        console.error('Error loading service status:', error);
    }
}

function updateStatusDot(elementId, isConnected) {
    const element = document.getElementById(elementId);
    if (element) {
        const dot = element.querySelector('.status-dot');
        if (dot) {
            dot.classList.remove('loading', 'connected', 'disconnected');
            dot.classList.add(isConnected ? 'connected' : 'disconnected');
        }
    }
}

// =====================
// X Content Fetching
// =====================

async function fetchXContent() {
    const btn = document.getElementById('fetch-x-btn');
    btn.disabled = true;
    btn.innerHTML = '⏳ Loading...';

    try {
        const response = await fetch('/api/fetch-x', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        const data = await response.json();

        if (data.success) {
            showToast(`✅ ${data.count} posts loaded!`, 'success');
            loadContent();  // Refresh content list
        } else {
            showToast('❌ Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('❌ Network error: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '🔄 Load X';
    }
}

// Clear all X posts from queue
async function clearXPosts() {
    if (!confirm('Clear all X posts from the queue?')) return;

    const btn = document.getElementById('clear-x-btn');
    btn.disabled = true;
    btn.innerHTML = '⏳ Clearing...';

    try {
        const response = await fetch('/api/x-posts/clear', {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            showToast(`Cleared ${data.removed} X posts`, 'success');
            loadContent();  // Refresh content list
        } else {
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '🗑️ Clear X';
    }
}

// ============================================
// AI Model Selection (Claude vs ChatGPT)
// ============================================

function switchAIModel() {
    const select = document.getElementById('ai-model-select');
    selectedAIModel = select.value;

    // Show/hide AI version containers
    const claudeVersion = document.getElementById('claude-version');
    const chatgptVersion = document.getElementById('chatgpt-version');

    if (selectedAIModel === 'claude') {
        claudeVersion.style.display = 'block';
        claudeVersion.classList.add('active');
        chatgptVersion.style.display = 'none';
        chatgptVersion.classList.remove('active');
    } else {
        chatgptVersion.style.display = 'block';
        chatgptVersion.classList.add('active');
        claudeVersion.style.display = 'none';
        claudeVersion.classList.remove('active');
    }

    // Update main linkedinContent variable
    linkedinContent = selectedAIModel === 'claude' ? claudeContent : chatgptContent;
    updateCharCount();
}

async function regenerateBothModels() {
    const claudeVersionEl = document.getElementById('claude-version');
    const chatgptVersionEl = document.getElementById('chatgpt-version');

    // Show both
    claudeVersionEl.style.display = 'block';
    chatgptVersionEl.style.display = 'block';

    // Generate with Claude
    generateWithModel('claude');

    // Generate with ChatGPT
    generateWithModel('chatgpt');
}

async function generateWithModel(model) {
    const contentEl = document.getElementById(`linkedin-content-${model}`);

    contentEl.innerHTML = `
        <div class="loading-small">
            <div class="spinner-small"></div>
            <p>${model === 'claude' ? 'Claude' : 'ChatGPT'} is rewriting...</p>
        </div>
    `;

    try {
        const response = await fetch('/api/rewrite', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: currentPreviewContent,
                model: model
            })
        });

        const data = await response.json();

        if (data.success) {
            if (model === 'claude') {
                claudeContent = data.content;
            } else {
                chatgptContent = data.content;
            }

            // Format and display
            contentEl.innerHTML = formatLinkedInContent(data.content);

            // Update main content if this is the selected model
            if (model === selectedAIModel) {
                linkedinContent = data.content;
                updateCharCount();
            }
        } else {
            contentEl.innerHTML = `<p class="error-text">Error: ${data.error}</p>`;
        }
    } catch (error) {
        contentEl.innerHTML = `<p class="error-text">Error: ${error.message}</p>`;
    }
}

function selectAIVersion(model) {
    selectedAIModel = model;
    linkedinContent = model === 'claude' ? claudeContent : chatgptContent;

    // Update select
    document.getElementById('ai-model-select').value = model;

    // Update active states
    document.querySelectorAll('.ai-version').forEach(el => {
        el.classList.toggle('active', el.dataset.model === model);
    });

    updateCharCount();
    showToast(`Using ${model === 'claude' ? 'Claude' : 'ChatGPT'} version`, 'success');
}

function formatLinkedInContent(content) {
    let lines = content.split('\n');
    let formattedHtml = '';

    for (let line of lines) {
        line = line.trim();
        if (line === '') {
            formattedHtml += '<br>';
        } else if (line.startsWith('🔹') || line.startsWith('•') || line.startsWith('-')) {
            formattedHtml += `<p style="margin-left:16px;">${escapeHtml(line)}</p>`;
        } else if (line.startsWith('#')) {
            formattedHtml += `<p style="color:var(--primary);font-weight:500;">${escapeHtml(line)}</p>`;
        } else {
            formattedHtml += `<p>${escapeHtml(line)}</p>`;
        }
    }

    return formattedHtml;
}

// ============================================
// Image Suggestions from Web
// ============================================

let suggestedImagesPage = 0;

async function loadSuggestedImages(loadMore = false) {
    if (!currentPreviewContent) return;

    const grid = document.getElementById('suggested-images-grid');
    if (!grid) return; // Element doesn't exist yet

    if (!loadMore) {
        suggestedImagesPage = 0;
        grid.innerHTML = `
            <div class="loading-small">
                <div class="spinner-small"></div>
                <p>Loading suggestions...</p>
            </div>
        `;
    }

    try {
        // Extract keywords from content for image search
        const keywords = extractKeywords(currentPreviewContent.text || currentPreviewContent.title);

        const response = await fetch('/api/image-suggestions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                keywords: keywords,
                count: 8,
                page: suggestedImagesPage
            })
        });

        const data = await response.json();

        if (data.success && data.images && data.images.length > 0) {
            if (loadMore) {
                // Append new images to existing grid
                suggestedImages = [...suggestedImages, ...data.images];
                const newHtml = data.images.map((img, idx) => `
                    <div class="image-selection-item" onclick="selectSuggestedImage('${escapeHtml(img.url)}')" title="${escapeHtml(img.title || '')}">
                        <img src="${escapeHtml(img.thumb || img.url)}" alt="${escapeHtml(img.title || 'Suggested image')}" loading="lazy">
                        <span class="select-badge">✓</span>
                        ${img.source === 'Unsplash' ? `
                            <div class="image-attribution">
                                Photo by <a href="${escapeHtml(img.author_url || '#')}?utm_source=bryzant&utm_medium=referral" target="_blank" onclick="event.stopPropagation()">${escapeHtml(img.author || 'Unknown')}</a>
                                on <a href="https://unsplash.com/?utm_source=bryzant&utm_medium=referral" target="_blank" onclick="event.stopPropagation()">Unsplash</a>
                            </div>
                        ` : `<span class="image-source">${escapeHtml(img.source || '')}</span>`}
                    </div>
                `).join('');
                grid.insertAdjacentHTML('beforeend', newHtml);
            } else {
                suggestedImages = data.images;
                renderImageGrid(grid, data.images);
            }
            suggestedImagesPage++;
        } else if (!loadMore) {
            grid.innerHTML = '<p class="no-content-text">No image suggestions found. Configure UNSPLASH_ACCESS_KEY or PEXELS_API_KEY in .env for better results.</p>';
        }
    } catch (error) {
        console.error('Error loading suggested images:', error);
        if (grid && !loadMore) grid.innerHTML = '<p class="no-content-text">Could not load suggestions</p>';
    }
}

function loadMoreSuggestedImages() {
    loadSuggestedImages(true);
}

function extractKeywords(text) {
    if (!text) return [];

    // Remove common words and extract important terms
    const stopWords = ['the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'dare', 'ought', 'used', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by', 'from', 'as', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 'between', 'under', 'again', 'further', 'then', 'once', 'and', 'but', 'or', 'nor', 'so', 'yet', 'both', 'either', 'neither', 'not', 'only', 'own', 'same', 'than', 'too', 'very', 'just', 'also'];

    const words = text.toLowerCase()
        .replace(/[^\w\s]/g, '')
        .split(/\s+/)
        .filter(word => word.length > 3 && !stopWords.includes(word));

    // Get unique words and return top 5
    const unique = [...new Set(words)];
    return unique.slice(0, 5);
}

function renderImageGrid(container, images) {
    container.innerHTML = images.map((img, idx) => `
        <div class="image-selection-item" onclick="selectSuggestedImage('${escapeHtml(img.url)}')" title="${escapeHtml(img.title || '')}">
            <img src="${escapeHtml(img.thumb || img.url)}" alt="${escapeHtml(img.title || 'Suggested image')}" onerror="this.parentElement.style.display='none'">
            <span class="select-badge">✓</span>
            ${img.source === 'Unsplash' ? `
                <div class="image-attribution">
                    Photo by <a href="${escapeHtml(img.author_url || '#')}?utm_source=bryzant&utm_medium=referral" target="_blank" onclick="event.stopPropagation()">${escapeHtml(img.author || 'Unknown')}</a>
                    on <a href="https://unsplash.com/?utm_source=bryzant&utm_medium=referral" target="_blank" onclick="event.stopPropagation()">Unsplash</a>
                </div>
            ` : (img.source ? `<span class="image-source">${escapeHtml(img.source)}</span>` : '')}
        </div>
    `).join('');
}

function selectSuggestedImage(url) {
    selectedImageUrl = url;
    updateSelectedImagePreview();

    // Update selection state
    document.querySelectorAll('.image-selection-item').forEach(item => {
        item.classList.remove('selected');
    });
    event.currentTarget.classList.add('selected');

    // Trigger Unsplash download if this is an Unsplash image (required by API guidelines)
    const selectedImage = suggestedImages.find(img => img.url === url);
    if (selectedImage && selectedImage.source === 'Unsplash' && selectedImage.download_location) {
        triggerUnsplashDownload(selectedImage.download_location);
    }

    showToast('Image selected', 'success');
}

async function triggerUnsplashDownload(downloadLocation) {
    // Required by Unsplash API guidelines - tracks usage for photographers
    try {
        await fetch('/api/unsplash/download', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ download_location: downloadLocation })
        });
        console.log('Unsplash download triggered');
    } catch (e) {
        console.warn('Failed to trigger Unsplash download:', e);
    }
}

// ============================================
// Original Post Image
// ============================================

function showOriginalPostImage() {
    const section = document.getElementById('original-image-section');
    const grid = document.getElementById('original-image-grid');

    if (!section || !grid) return; // Elements don't exist yet

    if (currentPreviewContent && currentPreviewContent.image_url) {
        section.style.display = 'block';
        grid.innerHTML = `
            <div class="image-selection-item" onclick="selectSuggestedImage('${escapeHtml(currentPreviewContent.image_url)}')">
                <img src="${escapeHtml(currentPreviewContent.image_url)}" alt="Original post image">
                <span class="select-badge">✓</span>
            </div>
        `;
    } else {
        section.style.display = 'none';
    }
}

// ============================================
// Repost Menu
// ============================================

function toggleRepostMenu() {
    const menu = document.getElementById('repost-menu');
    menu.style.display = menu.style.display === 'none' ? 'block' : 'none';
}

async function repostOriginal(withImage = false) {
    // Close menu
    document.getElementById('repost-menu').style.display = 'none';

    if (!currentPreviewContent) {
        showToast('No content selected', 'error');
        return;
    }

    // Use original text
    linkedinContent = currentPreviewContent.text;

    // Handle image
    if (withImage) {
        if (!selectedImageUrl && currentPreviewContent.image_url) {
            selectedImageUrl = currentPreviewContent.image_url;
        }

        if (!selectedImageUrl) {
            showToast('No image available. Select an image first.', 'error');
            return;
        }
    } else {
        // Clear image for text-only repost
        selectedImageUrl = null;
    }

    // Post to LinkedIn
    await postToLinkedIn();
}

// Close repost menu when clicking outside
document.addEventListener('click', function(e) {
    const dropdown = document.querySelector('.repost-dropdown');
    const menu = document.getElementById('repost-menu');
    if (dropdown && menu && !dropdown.contains(e.target)) {
        menu.style.display = 'none';
    }
});

// ============================================
// Video Generation with Settings
// ============================================

async function generateVideoPromptFromContent() {
    if (!currentPreviewContent) return;

    const promptEl = document.getElementById('video-prompt');
    promptEl.value = 'Generating prompt...';

    try {
        const response = await fetch('/api/generate-prompt', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: linkedinContent || currentPreviewContent.text,
                type: 'video'
            })
        });

        const data = await response.json();
        if (data.success) {
            promptEl.value = data.prompt;
        } else {
            promptEl.value = '';
            showToast('Could not generate prompt', 'error');
        }
    } catch (error) {
        promptEl.value = '';
        showToast('Error generating prompt', 'error');
    }
}

function loadDefaultVideoPrompt() {
    const promptEl = document.getElementById('video-prompt');
    // Load from settings or use default
    const defaultPrompt = localStorage.getItem('defaultVideoPrompt') ||
        'Cinematic footage with smooth camera movement, professional lighting, 4K quality';
    promptEl.value = defaultPrompt;
}

// ============================================
// Image Generation with Settings
// ============================================

async function generateImagePromptFromContent() {
    if (!currentPreviewContent) return;

    const promptEl = document.getElementById('image-prompt');
    promptEl.value = 'Generating prompt...';

    try {
        const response = await fetch('/api/generate-prompt', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: linkedinContent || currentPreviewContent.text,
                type: 'image'
            })
        });

        const data = await response.json();
        if (data.success) {
            promptEl.value = data.prompt;
        } else {
            promptEl.value = '';
            showToast('Could not generate prompt', 'error');
        }
    } catch (error) {
        promptEl.value = '';
        showToast('Error generating prompt', 'error');
    }
}

function loadDefaultImagePrompt() {
    const promptEl = document.getElementById('image-prompt');
    const defaultPrompt = localStorage.getItem('defaultImagePrompt') ||
        'Professional, modern, high quality image suitable for social media';
    promptEl.value = defaultPrompt;
}

function selectGeneratedImage(index) {
    selectedGeneratedImageIndex = index;
    selectedImageUrl = generatedImages[index];
    updateSelectedImagePreview();

    // Update selection state
    document.querySelectorAll('#generated-images-grid .image-selection-item').forEach((item, idx) => {
        item.classList.toggle('selected', idx === index);
    });

    showToast('Image selected', 'success');
}

function renderGeneratedImages() {
    const section = document.getElementById('generated-images-section');
    const grid = document.getElementById('generated-images-grid');

    if (generatedImages.length > 0) {
        section.style.display = 'block';
        grid.innerHTML = generatedImages.map((url, idx) => `
            <div class="image-selection-item ${idx === selectedGeneratedImageIndex ? 'selected' : ''}"
                 onclick="selectGeneratedImage(${idx})">
                <img src="${escapeHtml(url)}" alt="Generated image ${idx + 1}">
                <span class="select-badge">✓</span>
            </div>
        `).join('');
    } else {
        section.style.display = 'none';
    }
}

// ============================================
// Video Selection
// ============================================

function selectVideo(index) {
    selectedVideoIndex = index;
    generatedVideoUrl = generatedVideos[index];

    // Update selection state
    document.querySelectorAll('.video-preview-item').forEach((item, idx) => {
        item.classList.toggle('selected', idx === index);
    });

    showToast('Video selected', 'success');
}

function renderGeneratedVideos() {
    const grid = document.getElementById('video-preview-grid');

    if (generatedVideos.length > 0) {
        grid.innerHTML = generatedVideos.map((url, idx) => `
            <div class="video-preview-item ${idx === selectedVideoIndex ? 'selected' : ''}"
                 onclick="selectVideo(${idx})">
                <video src="${escapeHtml(url)}" muted loop onmouseenter="this.play()" onmouseleave="this.pause()"></video>
                <span class="select-badge">✓</span>
            </div>
        `).join('');

        document.getElementById('remove-video-btn').style.display = 'inline-block';
    } else {
        grid.innerHTML = `
            <div class="video-preview-placeholder">
                <p class="no-video-text">No video generated yet</p>
            </div>
        `;
    }
}

// ============================================
// Deep Research Pro
// ============================================

function showDeepResearchModal() {
    const modal = document.getElementById('deep-research-modal');
    if (modal) {
        modal.classList.add('active');
        document.getElementById('research-topic').value = '';
        document.getElementById('research-focus').value = '';
        document.getElementById('research-status').style.display = 'none';
        document.getElementById('start-research-btn').disabled = false;
    }
}

function closeDeepResearchModal() {
    const modal = document.getElementById('deep-research-modal');
    if (modal) {
        modal.classList.remove('active');
    }
}

async function startDeepResearch() {
    const topic = document.getElementById('research-topic').value.trim();
    const focus = document.getElementById('research-focus').value.trim();

    if (!topic) {
        showToast('Please enter a research topic', 'error');
        return;
    }

    const btn = document.getElementById('start-research-btn');
    const statusDiv = document.getElementById('research-status');
    const statusText = document.getElementById('research-status-text');

    btn.disabled = true;
    statusDiv.style.display = 'block';
    statusText.textContent = 'Starting Deep Research... This may take 2-5 minutes.';

    try {
        const response = await fetch('/api/deep-research', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                topic: topic,
                focus: focus
            })
        });

        const data = await response.json();

        if (data.success) {
            // Research started, now poll for results
            if (data.interaction_id) {
                await pollResearchResults(data.interaction_id, statusText);
            } else if (data.results) {
                // Immediate results (for simple mode)
                handleResearchResults(data.results);
                closeDeepResearchModal();
            }
        } else {
            showToast('Error: ' + data.error, 'error');
            statusDiv.style.display = 'none';
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
        statusDiv.style.display = 'none';
    } finally {
        btn.disabled = false;
    }
}

async function pollResearchResults(interactionId, statusText) {
    const maxAttempts = 60; // 5 minutes max (5 second intervals)

    for (let i = 0; i < maxAttempts; i++) {
        statusText.textContent = `Researching... (${i * 5}s elapsed)`;

        try {
            const response = await fetch(`/api/deep-research/status?id=${interactionId}`);
            const data = await response.json();

            if (data.done) {
                if (data.success && data.results) {
                    handleResearchResults(data.results);
                    showToast('Research completed! Content added.', 'success');
                } else {
                    showToast('Research completed but no results found', 'error');
                }
                closeDeepResearchModal();
                return;
            }

            // Wait 5 seconds before next poll
            await new Promise(resolve => setTimeout(resolve, 5000));
        } catch (error) {
            console.error('Error polling research:', error);
        }
    }

    showToast('Research timed out. Please try again.', 'error');
    closeDeepResearchModal();
}

function handleResearchResults(results) {
    // Add research results as content items
    if (Array.isArray(results)) {
        results.forEach(item => {
            addResearchToContent(item);
        });
    } else if (results.content) {
        addResearchToContent(results);
    }

    // Reload content to show new items
    loadContent();
}

function addResearchToContent(item) {
    // This will be handled by the backend which adds to the content store
    console.log('Research result:', item);
}

// ============================================
// Media Selection for Posting
// ============================================

function updateMediaSelection() {
    const selected = document.querySelector('input[name="post-media"]:checked');
    if (selected) {
        selectedMediaType = selected.value;
        updateMediaSelectionPreview();
    }
}

function updateMediaSelectionPreview() {
    const preview = document.getElementById('media-selection-preview');
    if (!preview) return;

    switch (selectedMediaType) {
        case 'image':
            preview.textContent = selectedImageUrl ? '✓ Image ready' : '⚠ No image selected';
            break;
        case 'video':
            preview.textContent = generatedVideoUrl ? '✓ Video ready' : '⚠ No video generated';
            break;
        default:
            preview.textContent = 'Text only post';
    }
}

function enableMediaOption(type) {
    const option = document.getElementById(`media-option-${type}`);
    if (option) {
        option.style.opacity = '1';
        const input = option.querySelector('input');
        if (input) {
            input.disabled = false;
        }
    }
}

function disableMediaOption(type) {
    const option = document.getElementById(`media-option-${type}`);
    if (option) {
        option.style.opacity = '0.5';
        const input = option.querySelector('input');
        if (input) {
            input.disabled = true;
            // If this was selected, switch to none
            if (input.checked) {
                const noneOption = document.querySelector('input[name="post-media"][value="none"]');
                if (noneOption) {
                    noneOption.checked = true;
                    selectedMediaType = 'none';
                }
            }
        }
    }
}

function resetMediaSelection() {
    // Reset to text only
    const noneOption = document.querySelector('input[name="post-media"][value="none"]');
    if (noneOption) {
        noneOption.checked = true;
    }
    selectedMediaType = 'none';

    // Disable image and video options
    disableMediaOption('image');
    disableMediaOption('video');

    updateMediaSelectionPreview();
}

function getSelectedMediaForPost() {
    // Returns the URL/data for the selected media type
    switch (selectedMediaType) {
        case 'image':
            return { type: 'image', url: selectedImageUrl };
        case 'video':
            return { type: 'video', url: generatedVideoUrl, data: generatedVideoData };
        default:
            return { type: 'none', url: null };
    }
}
