let currentUser = null;
let pairs = {};
let timeframes = {};
let selectedImage = null;
let currentLang = localStorage.getItem('language') || 'ar';

document.addEventListener('DOMContentLoaded', function() {
    loadPairs();
    setupEventListeners();
    setupLanguageSwitcher();
    applyTranslations(currentLang);
    checkMarketStatus();
    setInterval(checkMarketStatus, 60000);
});

function setupLanguageSwitcher() {
    document.querySelectorAll('.lang-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const lang = this.dataset.lang;
            switchLanguage(lang);
        });
    });
}

function switchLanguage(lang) {
    currentLang = lang;
    localStorage.setItem('language', lang);
    
    document.querySelectorAll('.lang-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelector(`[data-lang="${lang}"]`).classList.add('active');
    
    const htmlRoot = document.getElementById('html-root');
    if (lang === 'ar') {
        htmlRoot.setAttribute('dir', 'rtl');
        htmlRoot.setAttribute('lang', 'ar');
    } else {
        htmlRoot.setAttribute('dir', 'ltr');
        htmlRoot.setAttribute('lang', lang);
    }
    
    applyTranslations(lang);
}

function applyTranslations(lang) {
    const trans = translations[lang];
    
    document.querySelectorAll('[data-translate]').forEach(element => {
        const key = element.getAttribute('data-translate');
        if (trans[key]) {
            element.textContent = trans[key];
        }
    });
}

function setupEventListeners() {
    document.getElementById('login-form').addEventListener('submit', handleLogin);
    document.getElementById('logout-btn').addEventListener('click', handleLogout);
    document.getElementById('analyze-btn').addEventListener('click', handleAnalyze);
    document.getElementById('analyze-image-btn').addEventListener('click', handleAnalyzeImage);
    document.getElementById('analyze-quotex-btn').addEventListener('click', handleAnalyzeQuotex);
    document.getElementById('analyze-quotex-image-btn').addEventListener('click', handleAnalyzeQuotexImage);
    
    const activateBtn = document.getElementById('activate-btn');
    if (activateBtn) {
        activateBtn.addEventListener('click', handleActivation);
    }
    
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            switchTab(this.dataset.tab);
        });
    });
    
    document.querySelectorAll('.quotex-sub-tab-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            switchQuotexTab(this.dataset.quotexTab);
        });
    });
    
    const uploadArea = document.getElementById('upload-area');
    const imageInput = document.getElementById('image-input');
    
    uploadArea.addEventListener('click', () => imageInput.click());
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('image/')) {
            handleImageSelect(file);
        }
    });
    
    imageInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            handleImageSelect(file);
        }
    });
    
    const quotexUploadArea = document.getElementById('quotex-upload-area');
    const quotexImageInput = document.getElementById('quotex-image-input');
    
    quotexUploadArea.addEventListener('click', () => quotexImageInput.click());
    
    quotexUploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        quotexUploadArea.classList.add('dragover');
    });
    
    quotexUploadArea.addEventListener('dragleave', () => {
        quotexUploadArea.classList.remove('dragover');
    });
    
    quotexUploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        quotexUploadArea.classList.remove('dragover');
        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('image/')) {
            handleQuotexImageSelect(file);
        }
    });
    
    quotexImageInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            handleQuotexImageSelect(file);
        }
    });
}

function switchQuotexTab(tabName) {
    document.querySelectorAll('.quotex-sub-tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelectorAll('.quotex-sub-content').forEach(content => {
        content.classList.remove('active');
    });
    
    document.querySelector(`[data-quotex-tab="${tabName}"]`).classList.add('active');
    document.getElementById(`quotex-${tabName}-tab`).classList.add('active');
}

async function loadPairs() {
    try {
        const response = await fetch('/api/pairs');
        const data = await response.json();
        pairs = data.pairs;
        timeframes = data.timeframes;
        
        const pairSelect = document.getElementById('pair-select');
        const timeframeSelect = document.getElementById('timeframe-select');
        const quotexPairSelect = document.getElementById('quotex-pair-select');
        
        Object.keys(pairs).forEach(key => {
            const option = document.createElement('option');
            option.value = key;
            option.textContent = `${key} - ${pairs[key].name}`;
            pairSelect.appendChild(option);
            
            const quotexOption = document.createElement('option');
            quotexOption.value = key;
            quotexOption.textContent = `${key} (OTC) - ${pairs[key].name}`;
            quotexPairSelect.appendChild(quotexOption);
        });
        
        Object.keys(timeframes).forEach(key => {
            const option = document.createElement('option');
            option.value = key;
            option.textContent = timeframes[key].name;
            timeframeSelect.appendChild(option);
        });
        
        timeframeSelect.value = '5min';
        
    } catch (error) {
        console.error('Error loading pairs:', error);
    }
}

function switchTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
    document.getElementById(`${tabName}-tab`).classList.add('active');
}

async function handleLogin(e) {
    e.preventDefault();
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const errorDiv = document.getElementById('login-error');
    
    try {
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (data.success) {
            currentUser = data.name;
            document.getElementById('user-name').textContent = data.name;
            document.getElementById('login-screen').classList.remove('active');
            document.getElementById('main-screen').classList.add('active');
            
            checkSubscriptionStatus();
        } else {
            errorDiv.textContent = data.message;
        }
    } catch (error) {
        errorDiv.textContent = 'حدث خطأ في الاتصال';
        console.error('Login error:', error);
    }
}

async function handleLogout() {
    try {
        await fetch('/api/logout', { method: 'POST' });
        currentUser = null;
        document.getElementById('main-screen').classList.remove('active');
        document.getElementById('login-screen').classList.add('active');
        document.getElementById('username').value = '';
        document.getElementById('password').value = '';
    } catch (error) {
        console.error('Logout error:', error);
    }
}

async function handleAnalyze() {
    const pair = document.getElementById('pair-select').value;
    const timeframe = document.getElementById('timeframe-select').value;
    const strategy = document.getElementById('strategy-select').value;
    
    if (!pair || !timeframe) {
        alert('يرجى اختيار زوج العملة والفريم الزمني');
        return;
    }
    
    const loading = document.getElementById('loading');
    const results = document.getElementById('results');
    const analyzeBtn = document.getElementById('analyze-btn');
    
    loading.classList.add('active');
    results.classList.remove('active');
    analyzeBtn.disabled = true;
    
    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ pair, timeframe, strategy })
        });
        
        const data = await response.json();
        
        if (data.success) {
            displayResults(data);
        } else {
            alert(data.error || 'حدث خطأ في التحليل');
        }
    } catch (error) {
        alert('حدث خطأ في الاتصال. يرجى المحاولة مرة أخرى.');
        console.error('Analysis error:', error);
    } finally {
        loading.classList.remove('active');
        analyzeBtn.disabled = false;
    }
}

function escapeHtml(unsafe) {
    if (unsafe === null || unsafe === undefined) return '';
    return String(unsafe)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function displayResults(data) {
    const results = document.getElementById('results');
    const signal = data.signal;
    const indicators = data.indicators;
    
    let signalClass = 'hold';
    if (signal.signal === 'شراء') signalClass = 'buy';
    else if (signal.signal === 'بيع') signalClass = 'sell';
    
    const otcNotice = data.otc_mode ? `
        <div class="otc-notice">
            <span class="otc-icon">🔄</span>
            <span>${translations[currentLang].otcRecommendation || 'توصية OTC - متاح للتداول 24/7 على Quotex'}</span>
        </div>
    ` : '';
    
    results.innerHTML = `
        <div class="result-card">
            ${otcNotice}
            <div class="result-header">
                <h3>${escapeHtml(data.pair_name)} - ${escapeHtml(data.timeframe)}</h3>
                <div class="signal-badge ${signalClass}">${escapeHtml(signal.signal)}</div>
            </div>
            
            <div class="confidence-bar">
                <div class="confidence-fill" style="width: ${parseFloat(signal.confidence)}%">
                    نسبة الثقة: ${escapeHtml(signal.confidence)}%
                </div>
            </div>
            
            <div class="indicators-grid" style="margin-top: 25px;">
                <div class="indicator-box">
                    <label>السعر الحالي</label>
                    <div class="value">${indicators.current_price.toFixed(5)}</div>
                </div>
                <div class="indicator-box">
                    <label>RSI</label>
                    <div class="value">${indicators.rsi.toFixed(2)}</div>
                </div>
                <div class="indicator-box">
                    <label>SMA 20</label>
                    <div class="value">${indicators.sma_20.toFixed(5)}</div>
                </div>
                <div class="indicator-box">
                    <label>MACD</label>
                    <div class="value">${indicators.macd.toFixed(5)}</div>
                </div>
            </div>
            
            <div class="trade-info">
                <h4 style="margin-bottom: 15px; color: #667eea;">📊 معلومات الصفقة</h4>
                <div class="trade-row">
                    <label>سعر الدخول:</label>
                    <div class="value">${escapeHtml(signal.entry_price)}</div>
                </div>
                <div class="trade-row">
                    <label>وقف الخسارة:</label>
                    <div class="value" style="color: #e74c3c;">${escapeHtml(signal.stop_loss)}</div>
                </div>
                <div class="trade-row">
                    <label>الهدف الأول:</label>
                    <div class="value" style="color: #2ecc71;">${escapeHtml(signal.take_profit_1)}</div>
                </div>
                <div class="trade-row">
                    <label>الهدف الثاني:</label>
                    <div class="value" style="color: #2ecc71;">${escapeHtml(signal.take_profit_2)}</div>
                </div>
                <div class="trade-row">
                    <label>الهدف الثالث:</label>
                    <div class="value" style="color: #2ecc71;">${escapeHtml(signal.take_profit_3)}</div>
                </div>
                <div class="trade-row">
                    <label>نسبة المخاطرة/العائد:</label>
                    <div class="value">${escapeHtml(signal.risk_reward)}</div>
                </div>
            </div>
            
            <div class="analysis-text">
                <h4 style="margin-bottom: 15px; color: #667eea;">📝 التحليل التفصيلي</h4>
                <p>${escapeHtml(signal.analysis)}</p>
            </div>
        </div>
    `;
    
    results.classList.add('active');
}

function handleImageSelect(file) {
    selectedImage = file;
    
    const reader = new FileReader();
    reader.onload = function(e) {
        const preview = document.getElementById('image-preview');
        preview.innerHTML = `<img src="${e.target.result}" alt="Chart Image">`;
        preview.classList.add('active');
        document.getElementById('analyze-image-btn').style.display = 'block';
    };
    reader.readAsDataURL(file);
}

async function handleAnalyzeImage() {
    if (!selectedImage) {
        alert('يرجى اختيار صورة أولاً');
        return;
    }
    
    const loading = document.getElementById('image-loading');
    const results = document.getElementById('image-results');
    const analyzeBtn = document.getElementById('analyze-image-btn');
    
    loading.classList.add('active');
    results.classList.remove('active');
    analyzeBtn.disabled = true;
    
    try {
        const formData = new FormData();
        formData.append('image', selectedImage);
        
        const response = await fetch('/api/analyze_image', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            displayImageResults(data.analysis);
        } else {
            alert(data.error || 'حدث خطأ في تحليل الصورة');
        }
    } catch (error) {
        alert('حدث خطأ في الاتصال. يرجى المحاولة مرة أخرى.');
        console.error('Image analysis error:', error);
    } finally {
        loading.classList.remove('active');
        analyzeBtn.disabled = false;
    }
}

function displayImageResults(analysis) {
    const results = document.getElementById('image-results');
    
    let signalClass = 'hold';
    if (analysis.signal === 'شراء') signalClass = 'buy';
    else if (analysis.signal === 'بيع') signalClass = 'sell';
    
    let platformBadgeHTML = '';
    if (analysis.platform_type) {
        if (analysis.platform_type === 'quotex_otc') {
            platformBadgeHTML = `
                <div class="platform-badge quotex">
                    <span class="platform-icon">🎯</span>
                    <span class="platform-text">Quotex OTC</span>
                </div>
            `;
        } else if (analysis.platform_type === 'forex') {
            platformBadgeHTML = `
                <div class="platform-badge forex">
                    <span class="platform-icon">📊</span>
                    <span class="platform-text">Forex Trading</span>
                </div>
            `;
        }
    }
    
    let platformInfoHTML = '';
    if (analysis.platform_type === 'quotex_otc' && analysis.trade_duration) {
        platformInfoHTML = `
            <div class="platform-info quotex-info">
                <div class="info-item">
                    <span class="info-icon">⏱️</span>
                    <div class="info-content">
                        <label>مدة الصفقة المقترحة</label>
                        <div class="info-value">${escapeHtml(analysis.trade_duration)}</div>
                    </div>
                </div>
            </div>
        `;
    } else if (analysis.platform_type === 'forex' && analysis.platform_name) {
        platformInfoHTML = `
            <div class="platform-info forex-info">
                <div class="info-item">
                    <span class="info-icon">💻</span>
                    <div class="info-content">
                        <label>المنصة المكتشفة</label>
                        <div class="info-value">${escapeHtml(analysis.platform_name)}</div>
                    </div>
                </div>
            </div>
        `;
    }
    
    let patternsHTML = '';
    if (analysis.patterns && analysis.patterns.length > 0) {
        patternsHTML = `
            <div class="patterns-list">
                <h4>🎯 الأنماط المكتشفة</h4>
                <ul>
                    ${analysis.patterns.map(p => `<li>${escapeHtml(p)}</li>`).join('')}
                </ul>
            </div>
        `;
    }
    
    let supportHTML = '';
    if (analysis.support_levels && analysis.support_levels.length > 0) {
        supportHTML = `
            <div class="levels-list">
                <h4>📉 مستويات الدعم</h4>
                <ul>
                    ${analysis.support_levels.map(l => `<li>${escapeHtml(l)}</li>`).join('')}
                </ul>
            </div>
        `;
    }
    
    let resistanceHTML = '';
    if (analysis.resistance_levels && analysis.resistance_levels.length > 0) {
        resistanceHTML = `
            <div class="levels-list">
                <h4>📈 مستويات المقاومة</h4>
                <ul>
                    ${analysis.resistance_levels.map(l => `<li>${escapeHtml(l)}</li>`).join('')}
                </ul>
            </div>
        `;
    }
    
    results.innerHTML = `
        <div class="result-card">
            ${platformBadgeHTML}
            
            <div class="result-header">
                <h3>${escapeHtml(analysis.pair || 'تحليل الصورة')} - ${escapeHtml(analysis.timeframe || 'غير محدد')}</h3>
                <div class="signal-badge ${signalClass}">${escapeHtml(analysis.signal)}</div>
            </div>
            
            <div class="confidence-bar">
                <div class="confidence-fill" style="width: ${parseFloat(analysis.confidence)}%">
                    نسبة الثقة: ${escapeHtml(analysis.confidence)}%
                </div>
            </div>
            
            ${platformInfoHTML}
            
            ${patternsHTML}
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin: 15px 0;">
                ${supportHTML}
                ${resistanceHTML}
            </div>
            
            ${analysis.trend ? `
            <div class="indicator-box" style="margin-bottom: 20px;">
                <label>الاتجاه العام</label>
                <div class="value">${escapeHtml(analysis.trend)}</div>
            </div>
            ` : ''}
            
            <div class="trade-info">
                <h4 style="margin-bottom: 15px; color: #667eea;">📊 معلومات الصفقة</h4>
                <div class="trade-row">
                    <label>سعر الدخول:</label>
                    <div class="value">${escapeHtml(analysis.entry_price)}</div>
                </div>
                <div class="trade-row">
                    <label>وقف الخسارة:</label>
                    <div class="value" style="color: #e74c3c;">${escapeHtml(analysis.stop_loss)}</div>
                </div>
                <div class="trade-row">
                    <label>الهدف الأول:</label>
                    <div class="value" style="color: #2ecc71;">${escapeHtml(analysis.take_profit_1)}</div>
                </div>
                <div class="trade-row">
                    <label>الهدف الثاني:</label>
                    <div class="value" style="color: #2ecc71;">${escapeHtml(analysis.take_profit_2)}</div>
                </div>
                <div class="trade-row">
                    <label>الهدف الثالث:</label>
                    <div class="value" style="color: #2ecc71;">${escapeHtml(analysis.take_profit_3)}</div>
                </div>
                <div class="trade-row">
                    <label>نسبة المخاطرة/العائد:</label>
                    <div class="value">${escapeHtml(analysis.risk_reward)}</div>
                </div>
            </div>
            
            <div class="analysis-text">
                <h4 style="margin-bottom: 15px; color: #667eea;">📝 التحليل التفصيلي</h4>
                <p>${escapeHtml(analysis.analysis)}</p>
            </div>
        </div>
    `;
    
    results.classList.add('active');
}


async function checkSubscriptionStatus() {
    try {
        const response = await fetch('/api/subscription/status');
        const data = await response.json();
        
        const activationPanel = document.getElementById('activation-panel');
        const subscriptionStatus = document.getElementById('subscription-status');
        const adminPanelLink = document.getElementById('admin-panel-link');
        
        // Always hide admin link first (security)
        adminPanelLink.style.display = 'none';
        
        if (data.active) {
            activationPanel.style.display = 'none';
            subscriptionStatus.style.display = 'block';
            
            // Only show admin panel for admin user
            if (data.is_admin === true) {
                adminPanelLink.style.display = 'block';
            }
        } else {
            // User needs to activate subscription
            activationPanel.style.display = 'block';
            subscriptionStatus.style.display = 'none';
        }
    } catch (error) {
        console.error('Error checking subscription:', error);
        // On error, hide everything for security
        document.getElementById('admin-panel-link').style.display = 'none';
    }
}

async function handleActivation() {
    const codeInput = document.getElementById('activation-code-input');
    const code = codeInput.value.trim().toUpperCase();
    const messageDiv = document.getElementById('activation-message');
    const activateBtn = document.getElementById('activate-btn');
    
    if (!code) {
        messageDiv.textContent = 'يرجى إدخال كود التفعيل';
        messageDiv.className = 'activation-message error';
        return;
    }
    
    if (code.length < 10) {
        messageDiv.textContent = 'كود التفعيل غير صحيح';
        messageDiv.className = 'activation-message error';
        return;
    }
    
    activateBtn.disabled = true;
    activateBtn.textContent = 'جاري التفعيل...';
    
    try {
        const response = await fetch('/api/activate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ code })
        });
        
        const data = await response.json();
        
        if (data.success) {
            messageDiv.textContent = `✅ ${data.message}`;
            if (data.expiry_date) {
                messageDiv.textContent += ` - صالح حتى: ${data.expiry_date}`;
            }
            messageDiv.className = 'activation-message success';
            
            setTimeout(() => {
                checkSubscriptionStatus();
                codeInput.value = '';
            }, 2000);
        } else {
            messageDiv.textContent = `❌ ${data.message || data.error}`;
            messageDiv.className = 'activation-message error';
        }
    } catch (error) {
        messageDiv.textContent = '❌ حدث خطأ في الاتصال';
        messageDiv.className = 'activation-message error';
        console.error('Activation error:', error);
    } finally {
        activateBtn.disabled = false;
        activateBtn.textContent = '✨ تفعيل الآن';
    }
}

let countdownInterval = null;
let marketOpenTime = null;

async function checkMarketStatus() {
    try {
        const response = await fetch('/api/market_status');
        const data = await response.json();
        
        const banner = document.getElementById('market-closed-banner');
        const otcBadge = document.getElementById('otc-mode-badge');
        
        if (data.is_closed) {
            banner.style.display = 'block';
            if (otcBadge) otcBadge.style.display = 'inline-block';
            
            if (data.next_open) {
                marketOpenTime = new Date(data.next_open);
                if (!countdownInterval) {
                    updateCountdown();
                    countdownInterval = setInterval(updateCountdown, 1000);
                }
            }
        } else {
            banner.style.display = 'none';
            if (otcBadge) otcBadge.style.display = 'none';
            
            if (countdownInterval) {
                clearInterval(countdownInterval);
                countdownInterval = null;
            }
        }
    } catch (error) {
        console.error('Error checking market status:', error);
    }
}

function updateCountdown() {
    if (!marketOpenTime) return;
    
    const now = new Date();
    const diff = marketOpenTime - now;
    
    if (diff <= 0) {
        if (countdownInterval) {
            clearInterval(countdownInterval);
            countdownInterval = null;
        }
        checkMarketStatus();
        return;
    }
    
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
    const seconds = Math.floor((diff % (1000 * 60)) / 1000);
    
    const daysEl = document.getElementById('countdown-days');
    const hoursEl = document.getElementById('countdown-hours');
    const minutesEl = document.getElementById('countdown-minutes');
    const secondsEl = document.getElementById('countdown-seconds');
    
    if (daysEl) daysEl.textContent = days;
    if (hoursEl) hoursEl.textContent = hours.toString().padStart(2, '0');
    if (minutesEl) minutesEl.textContent = minutes.toString().padStart(2, '0');
    if (secondsEl) secondsEl.textContent = seconds.toString().padStart(2, '0');
}
