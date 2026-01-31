// LinkedIn Automation - Web Interface JavaScript

let currentContent = [];
let currentFilter = 'all';
let currentPreviewContent = null;
let linkedinContent = null;
let selectedImageUrl = null;  // Track selected image for posting

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    loadContent();
    loadConfig();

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
            showToast('Fehler beim Laden: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('Netzwerkfehler: ' + error.message, 'error');
    }
}

// Render content cards
function renderContent() {
    const grid = document.getElementById('content-grid');
    const filtered = currentContent.filter(item => {
        if (currentFilter === 'all') return true;
        return item.type === currentFilter;
    });
    
    if (filtered.length === 0) {
        grid.innerHTML = `
            <div class="loading">
                <p style="font-size: 48px;">📭</p>
                <p>Kein Content verfügbar</p>
                <p style="font-size: 14px; margin-top: 8px;">Füge manuell Content hinzu oder warte auf RSS Updates</p>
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
                    <span class="content-badge badge-${item.type}">
                        ${item.type === 'rss' ? '📰 RSS Feed' : '✍️ Manuell'}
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
                        🔗 Quelle öffnen
                    </a>
                </div>
            ` : ''}

            <div class="content-actions">
                <button class="btn-small btn-preview" data-index="${actualIndex}">
                    👁️ Vorschau & Posten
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

    // Show modal
    const modal = document.getElementById('preview-modal');
    modal.classList.add('active');

    // Show original with image
    let originalHtml = escapeHtml(item.text).replace(/\n/g, '<br>');
    if (item.image_url) {
        originalHtml = `<img src="${escapeHtml(item.image_url)}" class="linkedin-image" alt="Content image" onerror="handleImageError(this)">${originalHtml}`;
    }
    document.getElementById('original-content').innerHTML = originalHtml;
    document.getElementById('original-source').textContent = item.source;
    document.getElementById('original-score').textContent = `⭐ ${(item.score * 100).toFixed(0)}%`;

    // Update selected image preview
    updateSelectedImagePreview();

    // Load available images from other posts
    loadAvailableImages(item);

    // Show loading for LinkedIn version
    document.getElementById('linkedin-content').innerHTML = `
        <div class="loading-small">
            <div class="spinner-small"></div>
            <p>AI schreibt um...</p>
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
                `${linkedinContent.length} Zeichen`;
        } else {
            document.getElementById('linkedin-content').innerHTML = 
                `<p style="color: var(--danger);">❌ Fehler: ${data.error}</p>`;
        }
    } catch (error) {
        document.getElementById('linkedin-content').innerHTML = 
            `<p style="color: var(--danger);">❌ Netzwerkfehler</p>`;
    }
}

// Regenerate content with user adjustments
async function regenerateWithAdjustments() {
    if (!currentPreviewContent) {
        showToast('Kein Content zum Anpassen verfuegbar', 'error');
        return;
    }

    const adjustmentInput = document.getElementById('ai-adjustment');
    const adjustments = adjustmentInput.value.trim();

    if (!adjustments) {
        showToast('Bitte gib Anpassungen ein', 'error');
        adjustmentInput.focus();
        return;
    }

    const btn = document.getElementById('regenerate-btn');
    const linkedinContentDiv = document.getElementById('linkedin-content');

    // Show loading state
    btn.disabled = true;
    btn.textContent = 'Generiere...';
    linkedinContentDiv.innerHTML = `
        <div class="loading-small">
            <div class="spinner-small"></div>
            <p>AI passt Text an...</p>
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
            document.getElementById('char-count').textContent = `${linkedinContent.length} Zeichen`;

            // Clear adjustment input after successful regeneration
            adjustmentInput.value = '';
            showToast('Text angepasst!', 'success');
        } else {
            linkedinContentDiv.innerHTML = `<p style="color: var(--danger);">Fehler: ${data.error}</p>`;
            showToast('Fehler beim Anpassen: ' + data.error, 'error');
        }
    } catch (error) {
        linkedinContentDiv.innerHTML = `<p style="color: var(--danger);">Netzwerkfehler</p>`;
        showToast('Netzwerkfehler: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Neu generieren';
    }
}

// Post to LinkedIn
async function postToLinkedIn() {
    if (!linkedinContent) {
        showToast('Bitte warte bis der Content umgeschrieben wurde', 'error');
        return;
    }

    const btn = document.getElementById('post-btn');
    btn.disabled = true;
    btn.textContent = 'Poste...';

    try {
        // Use the selected image (user can change it in preview)
        const response = await fetch('/api/post', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: linkedinContent,
                image_url: selectedImageUrl  // Use selected image
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast('✅ Erfolgreich auf LinkedIn gepostet!', 'success');
            closePreviewModal();
            
            // Refresh content
            setTimeout(loadContent, 1000);
        } else {
            showToast('❌ Fehler: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('❌ Netzwerkfehler: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '🚀 Auf LinkedIn Posten';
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
}

// Update the selected image preview display
function updateSelectedImagePreview() {
    const previewContainer = document.getElementById('selected-image-preview');
    const removeBtn = document.getElementById('remove-image-btn');
    const customUrlInput = document.getElementById('custom-image-url');

    previewContainer.classList.remove('loading');

    if (selectedImageUrl) {
        previewContainer.innerHTML = `<img src="${escapeHtml(selectedImageUrl)}" alt="Ausgewaehltes Bild" onerror="handleSelectedImageError(this)">`;
        previewContainer.classList.add('has-image');
        if (removeBtn) removeBtn.style.display = 'inline-flex';
        if (customUrlInput) customUrlInput.value = selectedImageUrl;
    } else {
        previewContainer.innerHTML = '<p class="no-image-text">Kein Bild ausgewaehlt<br><br>Klicke "Bild mit KI erstellen" oder waehle ein vorhandenes Bild unten</p>';
        previewContainer.classList.remove('has-image');
        if (removeBtn) removeBtn.style.display = 'none';
        if (customUrlInput) customUrlInput.value = '';
    }
}

// Handle error for selected image
function handleSelectedImageError(img) {
    img.parentNode.innerHTML = '<p class="no-image-text">Bild konnte nicht geladen werden</p>';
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
        imageGrid.innerHTML = '<div class="no-images-available">Keine vorhandenen Bilder verfuegbar.<br>Nutze "Bild mit KI erstellen" oben!</div>';
        return;
    }

    // Render image grid
    imageGrid.innerHTML = uniqueImages.map((img, index) => `
        <div class="image-option ${selectedImageUrl === img.url ? 'selected' : ''}"
             onclick="selectImage('${escapeHtml(img.url)}')"
             title="${escapeHtml(img.source)}${img.isCurrentItem ? ' (Original)' : ''}">
            <img src="${escapeHtml(img.url)}" alt="Bild von ${escapeHtml(img.source)}" onerror="this.parentNode.style.display='none'">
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

            showToast('Bild-URL uebernommen', 'success');
        } else {
            showToast('Bitte eine gueltige URL eingeben (https://...)', 'error');
        }
    }
}

// Generate AI image using DALL-E
async function generateAIImage() {
    if (!currentPreviewContent) {
        showToast('Kein Content zum Generieren verfuegbar', 'error');
        return;
    }

    const btn = document.getElementById('generate-image-btn');
    const previewContainer = document.getElementById('selected-image-preview');

    // Show loading state
    btn.disabled = true;
    btn.textContent = 'Generiere Bild...';
    previewContainer.classList.add('loading');
    previewContainer.innerHTML = `
        <div class="generating-indicator">
            <div class="spinner-small"></div>
            <p>KI erstellt Bild passend zum Thema...</p>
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

            showToast('Bild erfolgreich generiert!', 'success');

            // Show the prompt used (for transparency)
            console.log('DALL-E prompt used:', data.prompt_used);
        } else {
            previewContainer.classList.remove('loading');
            previewContainer.innerHTML = '<p class="no-image-text">Fehler beim Generieren. Bitte versuche es erneut.</p>';
            showToast('Fehler: ' + (data.error || 'Unbekannter Fehler'), 'error');
        }
    } catch (error) {
        previewContainer.classList.remove('loading');
        previewContainer.innerHTML = '<p class="no-image-text">Netzwerkfehler. Bitte versuche es erneut.</p>';
        showToast('Netzwerkfehler: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Bild mit KI erstellen (DALL-E)';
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
        showToast('Bitte Content eingeben', 'error');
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
            showToast('✅ Content hinzugefügt!', 'success');
            closeAddModal();
            loadContent();
        } else {
            showToast('❌ Fehler: ' + data.error, 'error');
        }
    } catch (error) {
        showToast('❌ Netzwerkfehler: ' + error.message, 'error');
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
    placeholder.innerHTML = 'Bild konnte nicht geladen werden';
    img.parentNode.insertBefore(placeholder, img.nextSibling);
}

function formatDate(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diffHours = Math.floor((now - date) / (1000 * 60 * 60));
    
    if (diffHours < 1) return 'Vor wenigen Minuten';
    if (diffHours < 24) return `Vor ${diffHours} Stunden`;
    if (diffHours < 48) return 'Gestern';
    
    return date.toLocaleDateString('de-DE', { 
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

// Close modals on background click
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('active');
    }
});
