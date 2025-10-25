async function handleAnalyzeQuotex() {
    const pair = document.getElementById('quotex-pair-select').value;
    const duration = document.getElementById('quotex-duration-select').value;
    const strategy = document.getElementById('quotex-strategy-select').value;
    
    if (!pair || !duration) {
        alert('يرجى اختيار زوج العملة ومدة الصفقة');
        return;
    }
    
    const loading = document.getElementById('quotex-loading');
    const results = document.getElementById('quotex-results');
    const analyzeBtn = document.getElementById('analyze-quotex-btn');
    
    loading.classList.add('active');
    results.classList.remove('active');
    analyzeBtn.disabled = true;
    
    try {
        const response = await fetch('/api/analyze_quotex', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ pair, duration, strategy })
        });
        
        const data = await response.json();
        
        if (data.success) {
            displayQuotexResults(data);
        } else {
            alert(data.error || 'حدث خطأ في التحليل');
        }
    } catch (error) {
        alert('حدث خطأ في الاتصال. يرجى المحاولة مرة أخرى.');
        console.error('Quotex analysis error:', error);
    } finally {
        loading.classList.remove('active');
        analyzeBtn.disabled = false;
    }
}

function displayQuotexResults(data) {
    const results = document.getElementById('quotex-results');
    const signal = data.signal;
    const indicators = data.indicators;
    
    let signalClass = 'hold';
    let signalText = signal.signal;
    if (signal.signal === 'UP') {
        signalClass = 'buy';
        signalText = 'UP ⬆️';
    } else if (signal.signal === 'DOWN') {
        signalClass = 'sell';
        signalText = 'DOWN ⬇️';
    }
    
    let keyLevelsHTML = '';
    if (signal.key_levels && signal.key_levels.length > 0) {
        keyLevelsHTML = `
            <div class="key-levels-box">
                <h4 style="margin-bottom: 10px; color: #667eea;">🎯 المستويات المهمة</h4>
                <ul>
                    ${signal.key_levels.map(level => `<li>${escapeHtml(level)}</li>`).join('')}
                </ul>
            </div>
        `;
    }
    
    results.innerHTML = `
        <div class="result-card quotex-result-card">
            <div class="quotex-platform-badge">
                <span class="platform-icon">🎯</span>
                <span class="platform-text">Quotex OTC</span>
            </div>
            
            <div class="result-header">
                <h3>${escapeHtml(data.pair_name)} (OTC)</h3>
                <div class="signal-badge ${signalClass} quotex-signal">${escapeHtml(signalText)}</div>
            </div>
            
            <div class="confidence-bar">
                <div class="confidence-fill" style="width: ${parseFloat(signal.confidence)}%">
                    نسبة الثقة: ${escapeHtml(signal.confidence)}%
                </div>
            </div>
            
            <div class="quotex-trade-info">
                <div class="trade-duration-box">
                    <span class="duration-icon">⏱️</span>
                    <div>
                        <label>مدة الصفقة</label>
                        <div class="duration-value">${escapeHtml(signal.duration)}</div>
                    </div>
                </div>
                <div class="trade-entry-box">
                    <span class="entry-icon">🎯</span>
                    <div>
                        <label>نقطة الدخول</label>
                        <div class="entry-value">${escapeHtml(signal.entry_price)}</div>
                    </div>
                </div>
                ${signal.expected_movement ? `
                <div class="trade-movement-box">
                    <span class="movement-icon">📊</span>
                    <div>
                        <label>الحركة المتوقعة</label>
                        <div class="movement-value">${escapeHtml(signal.expected_movement)}</div>
                    </div>
                </div>
                ` : ''}
            </div>
            
            <div class="indicators-mini-grid">
                <div class="indicator-mini-box">
                    <label>السعر الحالي</label>
                    <div class="value">${indicators.current_price.toFixed(5)}</div>
                </div>
                <div class="indicator-mini-box">
                    <label>RSI</label>
                    <div class="value">${indicators.rsi.toFixed(2)}</div>
                </div>
                <div class="indicator-mini-box">
                    <label>الاتجاه</label>
                    <div class="value">${indicators.current_price > indicators.sma_20 ? 'صاعد ⬆️' : 'هابط ⬇️'}</div>
                </div>
            </div>
            
            ${keyLevelsHTML}
            
            <div class="analysis-text">
                <h4 style="margin-bottom: 15px; color: #667eea;">📝 التحليل التفصيلي</h4>
                <p>${escapeHtml(signal.analysis)}</p>
            </div>
            
            <div class="quotex-action-box">
                <p style="margin-bottom: 10px; font-weight: bold;">🎯 جاهز للتداول على Quotex؟</p>
                <a href="https://broker-qx.pro/sign-up/?lid=1576874" target="_blank" class="btn btn-quotex">
                    <span>ابدأ التداول الآن على Quotex</span>
                    <div class="btn-shine"></div>
                </a>
            </div>
        </div>
    `;
    
    results.classList.add('active');
}

let selectedQuotexImage = null;

function handleQuotexImageSelect(file) {
    selectedQuotexImage = file;
    
    const reader = new FileReader();
    reader.onload = function(e) {
        const preview = document.getElementById('quotex-image-preview');
        preview.innerHTML = `<img src="${e.target.result}" alt="Quotex Chart Image">`;
        preview.classList.add('active');
        document.getElementById('analyze-quotex-image-btn').style.display = 'block';
    };
    reader.readAsDataURL(file);
}

async function handleAnalyzeQuotexImage() {
    if (!selectedQuotexImage) {
        alert('يرجى اختيار صورة أولاً');
        return;
    }
    
    const loading = document.getElementById('quotex-image-loading');
    const results = document.getElementById('quotex-image-results');
    const analyzeBtn = document.getElementById('analyze-quotex-image-btn');
    
    loading.classList.add('active');
    results.classList.remove('active');
    analyzeBtn.disabled = true;
    
    try {
        const formData = new FormData();
        formData.append('image', selectedQuotexImage);
        
        const response = await fetch('/api/analyze_image', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            displayQuotexImageResults(data.analysis);
        } else {
            alert(data.error || 'حدث خطأ في تحليل الصورة');
        }
    } catch (error) {
        alert('حدث خطأ في الاتصال. يرجى المحاولة مرة أخرى.');
        console.error('Quotex image analysis error:', error);
    } finally {
        loading.classList.remove('active');
        analyzeBtn.disabled = false;
    }
}

function displayQuotexImageResults(analysis) {
    const results = document.getElementById('quotex-image-results');
    
    let signalClass = 'hold';
    let signalText = analysis.signal;
    if (analysis.signal === 'شراء' || analysis.signal === 'UP') {
        signalClass = 'buy';
        signalText = 'UP ⬆️';
    } else if (analysis.signal === 'بيع' || analysis.signal === 'DOWN') {
        signalClass = 'sell';
        signalText = 'DOWN ⬇️';
    }
    
    let platformBadgeHTML = `
        <div class="quotex-platform-badge">
            <span class="platform-icon">🎯</span>
            <span class="platform-text">Quotex - تحليل من صورة</span>
        </div>
    `;
    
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
    
    let levelsHTML = '';
    if ((analysis.support_levels && analysis.support_levels.length > 0) || 
        (analysis.resistance_levels && analysis.resistance_levels.length > 0)) {
        levelsHTML = `
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin: 15px 0;">
                ${analysis.support_levels && analysis.support_levels.length > 0 ? `
                <div class="levels-list">
                    <h4>📉 مستويات الدعم</h4>
                    <ul>
                        ${analysis.support_levels.map(l => `<li>${escapeHtml(l)}</li>`).join('')}
                    </ul>
                </div>
                ` : ''}
                ${analysis.resistance_levels && analysis.resistance_levels.length > 0 ? `
                <div class="levels-list">
                    <h4>📈 مستويات المقاومة</h4>
                    <ul>
                        ${analysis.resistance_levels.map(l => `<li>${escapeHtml(l)}</li>`).join('')}
                    </ul>
                </div>
                ` : ''}
            </div>
        `;
    }
    
    results.innerHTML = `
        <div class="result-card quotex-result-card">
            ${platformBadgeHTML}
            
            <div class="result-header">
                <h3>${escapeHtml(analysis.pair || 'تحليل Quotex من صورة')}</h3>
                <div class="signal-badge ${signalClass} quotex-signal">${escapeHtml(signalText)}</div>
            </div>
            
            <div class="confidence-bar">
                <div class="confidence-fill" style="width: ${parseFloat(analysis.confidence)}%">
                    نسبة الثقة: ${escapeHtml(analysis.confidence)}%
                </div>
            </div>
            
            ${analysis.trade_duration ? `
            <div class="quotex-trade-info">
                <div class="trade-duration-box">
                    <span class="duration-icon">⏱️</span>
                    <div>
                        <label>مدة الصفقة المقترحة</label>
                        <div class="duration-value">${escapeHtml(analysis.trade_duration)}</div>
                    </div>
                </div>
            </div>
            ` : ''}
            
            ${patternsHTML}
            ${levelsHTML}
            
            ${analysis.trend ? `
            <div class="indicator-box" style="margin-bottom: 20px;">
                <label>الاتجاه العام</label>
                <div class="value">${escapeHtml(analysis.trend)}</div>
            </div>
            ` : ''}
            
            <div class="analysis-text">
                <h4 style="margin-bottom: 15px; color: #667eea;">📝 التحليل التفصيلي</h4>
                <p>${escapeHtml(analysis.analysis)}</p>
            </div>
            
            <div class="quotex-action-box">
                <p style="margin-bottom: 10px; font-weight: bold;">🎯 جاهز للتداول على Quotex؟</p>
                <a href="https://broker-qx.pro/sign-up/?lid=1576874" target="_blank" class="btn btn-quotex">
                    <span>ابدأ التداول الآن على Quotex</span>
                    <div class="btn-shine"></div>
                </a>
            </div>
        </div>
    `;
    
    setTimeout(() => {
        results.classList.add('active');
    }, 100);
}
