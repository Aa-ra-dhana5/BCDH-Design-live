// LinkedIn Automation - Web Interface JavaScript

let currentContent = [];
let currentFilter = 'all';
let currentPreviewContent = null;
let linkedinContent = null;
let selectedImageUrl = null;  // Track selected image for posting
let generatedVideoUrl = null;  // Track generated video URL
let generatedVideoData = null; // Track generated video base64 data
let isEditMode = false;  // Track if user is editing the LinkedIn text

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    loadContent();
    loadConfig();
    loadServiceStatus();

    // Setup event delegation for preview buttons
    document.getElementById('content-grid').addEventListener('click', function(e) {
        const btn = e.target.closest('.btn-preview');
        if (btn) {
            const index = parseInt(btn.dataset.index, 10);
            if (!isNaN(index) && currentContent[index]) {
                previewContent(currentContent[index]);
            }
        }
    });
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
        return `
        <div class="content-card">
            <div class="content-header">
                <div>
                    <div class="content-title">${escapeHtml(item.title || item.source)}</div>
                    <span class="content-badge badge-${item.type === 'x' ? 'twitter' : item.type}">
                        ${item.type === 'rss' ? '📰 RSS Feed' : (item.type === 'x' || item.type === 'twitter') ? '𝕏 X' : '✍️ Manual'}
                    </span>
                </div>
            </div>

            ${item.image_url ? `<img src="${escapeHtml(item.image_url)}" class="content-image" alt="Content image" onerror="handleImageError(this)">` : ''}

            <div class="content-text">${escapeHtml(item.text)}</div>

            <div class="content-meta">
                <span>📅 ${formatDate(item.created_at)}</span>
                <span class="content-score">
                    ⭐ ${(item.score * 100).toFixed(0)}%
                </span>
            </div>

            ${item.url ? `
                <div style="margin-top: 12px;">
                    <a href="${escapeHtml(item.url)}" target="_blank" style="color: var(--primary); text-decoration: none; font-size: 13px;">
                        🔗 Open source
                    </a>
                </div>
            ` : ''}

            <div class="content-actions">
                <button class="btn-small btn-preview" data-index="${actualIndex}">
                    👁️ Preview & Post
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

// Preview content
async function previewContent(item) {
    currentPreviewContent = item;
    linkedinContent = null;
    selectedImageUrl = item.image_url || null;  // Set initial image

    // Reset edit mode
    isEditMode = false;
    const previewBox = document.querySelector('.linkedin-preview');
    if (previewBox) previewBox.classList.remove('edit-mode');
    const editBtn = document.getElementById('edit-toggle-btn');
    if (editBtn) {
        editBtn.classList.remove('editing');
        editBtn.textContent = '✏️ Edit';
    }
    const editor = document.getElementById('linkedin-editor');
    if (editor) editor.style.display = 'none';
    const contentDiv = document.getElementById('linkedin-content');
    if (contentDiv) contentDiv.style.display = 'block';

    // Reset video state (with null checks)
    generatedVideoUrl = null;
    generatedVideoData = null;
    const videoPreviewEl = document.getElementById('video-preview');
    const removeVideoBtnEl = document.getElementById('remove-video-btn');
    const videoPromptEl = document.getElementById('video-prompt');
    if (videoPreviewEl) videoPreviewEl.innerHTML = '<p class="no-video-text">No video generated</p>';
    if (removeVideoBtnEl) removeVideoBtnEl.style.display = 'none';
    if (videoPromptEl) videoPromptEl.value = '';

    // Show modal
    const modal = document.getElementById('preview-modal');
    modal.classList.add('active');

    // Build original content HTML
    let originalHtml = '';

    // Add image if available
    if (item.image_url) {
        originalHtml += `<img src="${escapeHtml(item.image_url)}" class="original-image" alt="Content image" onerror="this.style.display='none'">`;
    }

    // Add title if different from source
    if (item.title && item.title !== item.source) {
        originalHtml += `<strong style="display:block;margin-bottom:12px;font-size:16px;color:var(--text-primary);">${escapeHtml(item.title)}</strong>`;
    }

    // Add text content with proper line breaks
    originalHtml += escapeHtml(item.text).replace(/\n/g, '<br>');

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

    // Disable edit button while loading
    const editBtnEl = document.getElementById('edit-toggle-btn');
    if (editBtnEl) editBtnEl.disabled = true;

    // Show loading for LinkedIn version
    document.getElementById('linkedin-content').innerHTML = `
        <div class="loading-small">
            <div class="spinner-small"></div>
            <p>AI is rewriting...</p>
        </div>
    `;
    
    // Rewrite content
    try {
        const response = await fetch('/api/rewrite', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content: item })
        });
        
        const data = await response.json();
        
        if (data.success) {
            linkedinContent = data.content;
            
            // Format LinkedIn content beautifully
            let lines = linkedinContent.split('\n');
            let formattedHtml = '';
            let inParagraph = false;
            
            for (let line of lines) {
                line = line.trim();
                if (line === '') {
                    if (inParagraph) {
                        formattedHtml += '</p>';
                        inParagraph = false;
                    }
                } else {
                    if (!inParagraph) {
                        formattedHtml += '<p>';
                        inParagraph = true;
                    } else {
                        formattedHtml += '<br>';
                    }
                    formattedHtml += escapeHtml(line);
                }
            }
            if (inParagraph) {
                formattedHtml += '</p>';
            }
            
            // Note: Image is shown in the dedicated image selection section below
            // Don't add image here to avoid confusion - user selects image separately

            document.getElementById('linkedin-content').innerHTML = formattedHtml;
            document.getElementById('char-count').textContent =
                `${linkedinContent.length} characters`;

            // Enable edit button
            const editBtnEl = document.getElementById('edit-toggle-btn');
            if (editBtnEl) editBtnEl.disabled = false;
        } else {
            document.getElementById('linkedin-content').innerHTML =
                `<p style="color: var(--danger);">❌ Error: ${data.error}</p>`;
        }
    } catch (error) {
        document.getElementById('linkedin-content').innerHTML =
            `<p style="color: var(--danger);">❌ Network error</p>`;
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
    const linkedinContentDiv = document.getElementById('linkedin-content');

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
            linkedinContent = data.content;

            // Format LinkedIn content
            let lines = linkedinContent.split('\n');
            let formattedHtml = '';
            let inParagraph = false;

            for (let line of lines) {
                line = line.trim();
                if (line === '') {
                    if (inParagraph) {
                        formattedHtml += '</p>';
                        inParagraph = false;
                    }
                } else {
                    if (!inParagraph) {
                        formattedHtml += '<p>';
                        inParagraph = true;
                    } else {
                        formattedHtml += '<br>';
                    }
                    formattedHtml += escapeHtml(line);
                }
            }
            if (inParagraph) {
                formattedHtml += '</p>';
            }

            linkedinContentDiv.innerHTML = formattedHtml;
            document.getElementById('char-count').textContent = `${linkedinContent.length} characters`;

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
        btn.textContent = 'Regenerate';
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
        // Build post data with optional video
        const postData = {
            content: content,
            image_url: selectedImageUrl
        };

        // Add video if generated
        if (generatedVideoUrl) {
            postData.video_url = generatedVideoUrl;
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
        const response = await fetch('/api/schedule', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: content,
                image_url: selectedImageUrl,
                scheduled_time: scheduleTime,
                original_id: currentPreviewContent?.id
            })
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
    const previewBox = document.querySelector('.linkedin-preview');
    const editBtn = document.getElementById('edit-toggle-btn');
    const editor = document.getElementById('linkedin-editor');
    const contentDiv = document.getElementById('linkedin-content');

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
            linkedinContent = editor.value;
            document.getElementById('char-count').textContent = `${editor.value.length} characters`;
        };
    } else {
        // Switch back to view mode
        isEditMode = false;
        previewBox.classList.remove('edit-mode');
        editBtn.classList.remove('editing');
        editBtn.textContent = '✏️ Edit';

        // Save edited content
        linkedinContent = editor.value;
        editor.style.display = 'none';
        contentDiv.style.display = 'block';

        // Re-render the formatted content
        let lines = linkedinContent.split('\n');
        let formattedHtml = '';
        let inParagraph = false;

        for (let line of lines) {
            line = line.trim();
            if (line === '') {
                if (inParagraph) {
                    formattedHtml += '</p>';
                    inParagraph = false;
                }
            } else {
                if (!inParagraph) {
                    formattedHtml += '<p>';
                    inParagraph = true;
                } else {
                    formattedHtml += '<br>';
                }
                formattedHtml += escapeHtml(line);
            }
        }
        if (inParagraph) {
            formattedHtml += '</p>';
        }

        contentDiv.innerHTML = formattedHtml;
        document.getElementById('char-count').textContent = `${linkedinContent.length} characters`;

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
    } else {
        previewContainer.innerHTML = '<p class="no-image-text">No image selected<br><br>Click "Generate Image with AI" or select an existing image below</p>';
        previewContainer.classList.remove('has-image');
        if (removeBtn) removeBtn.style.display = 'none';
        if (customUrlInput) customUrlInput.value = '';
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

    // Show loading state
    btn.disabled = true;
    btn.textContent = 'Generating image...';
    previewContainer.classList.add('loading');
    previewContainer.innerHTML = `
        <div class="generating-indicator">
            <div class="spinner-small"></div>
            <p>AI is generating an image matching your topic...</p>
            <p style="font-size: 11px;">(Das kann bis zu 30 Sekunden dauern)</p>
        </div>
    `;

    try {
        const response = await fetch('/api/generate-image', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: currentPreviewContent.text || '',
                title: currentPreviewContent.title || currentPreviewContent.source || ''
            })
        });

        const data = await response.json();

        if (data.success && data.image_url) {
            selectedImageUrl = data.image_url;
            updateSelectedImagePreview();

            // Update grid selection
            document.querySelectorAll('.image-option').forEach(el => {
                el.classList.remove('selected');
            });

            showToast('Image generated successfully!', 'success');

            // Show the prompt used (for transparency)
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
    const videoPreview = document.getElementById('video-preview');
    const customPrompt = document.getElementById('video-prompt').value.trim();

    // Show loading state
    btn.disabled = true;
    btn.textContent = 'Generating video...';
    videoPreview.innerHTML = `
        <div class="generating-indicator">
            <div class="spinner-small"></div>
            <p>AI is generating video...</p>
            <p style="font-size: 11px;">(This may take up to 2 minutes)</p>
        </div>
    `;

    try {
        const response = await fetch('/api/generate-video', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: currentPreviewContent.text || '',
                title: currentPreviewContent.title || currentPreviewContent.source || '',
                prompt: customPrompt || null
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
            videoPreview.innerHTML = `<p class="no-video-text">Error: ${escapeHtml(data.error)}</p>`;
            showToast('Error: ' + data.error, 'error');
        }
    } catch (error) {
        videoPreview.innerHTML = '<p class="no-video-text">Network error. Please try again.</p>';
        showToast('Network error: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Generate Video with AI (Veo)';
    }
}

// Display video in preview container
function displayVideo(src) {
    const videoPreview = document.getElementById('video-preview');
    videoPreview.innerHTML = `
        <video controls autoplay muted loop style="max-width: 100%; max-height: 300px; border-radius: 8px;">
            <source src="${src}" type="video/mp4">
            Your browser does not support the video.
        </video>
    `;
}

// Remove generated video
function removeVideo() {
    generatedVideoUrl = null;
    generatedVideoData = null;

    const videoPreview = document.getElementById('video-preview');
    videoPreview.innerHTML = '<p class="no-video-text">No video generated</p>';

    document.getElementById('remove-video-btn').style.display = 'none';
    document.getElementById('video-prompt').value = '';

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
