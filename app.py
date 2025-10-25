import os
import json
import base64
import hashlib
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
import requests
import pandas as pd
import yfinance as yf
# database module removed - using simple VIP code instead
import google.generativeai as genai
from dotenv import load_dotenv

# تحميل المفاتيح من .env
load_dotenv()

app = Flask(__name__)
# Use fixed secret key from environment or generate once
app.secret_key = os.getenv('SECRET_KEY', 'sbaa-vip-forex-bot-2025-secret-key-permanent')
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=30)
CORS(app, supports_credentials=True)

# Initialize Google Gemini (مجاني 100%!)
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    print(f"✅ تم تفعيل Gemini API بنجاح!")
else:
    print("⚠️ مفتاح Gemini غير موجود!")

# User database (simple JSON file)
USERS_FILE = 'users.json'

# Major Forex pairs
FOREX_PAIRS = {
    'EUR/USD': {'from': 'EUR', 'to': 'USD', 'name': 'يورو/دولار'},
    'GBP/USD': {'from': 'GBP', 'to': 'USD', 'name': 'جنيه/دولار'},
    'USD/JPY': {'from': 'USD', 'to': 'JPY', 'name': 'دولار/ين'},
    'USD/CHF': {'from': 'USD', 'to': 'CHF', 'name': 'دولار/فرنك'},
    'AUD/USD': {'from': 'AUD', 'to': 'USD', 'name': 'دولار أسترالي/دولار'},
    'USD/CAD': {'from': 'USD', 'to': 'CAD', 'name': 'دولار/دولار كندي'},
    'NZD/USD': {'from': 'NZD', 'to': 'USD', 'name': 'دولار نيوزيلندي/دولار'},
    'EUR/GBP': {'from': 'EUR', 'to': 'GBP', 'name': 'يورو/جنيه'},
    'EUR/JPY': {'from': 'EUR', 'to': 'JPY', 'name': 'يورو/ين'},
    'GBP/JPY': {'from': 'GBP', 'to': 'JPY', 'name': 'جنيه/ين'},
    'AUD/JPY': {'from': 'AUD', 'to': 'JPY', 'name': 'دولار أسترالي/ين'},
    'EUR/AUD': {'from': 'EUR', 'to': 'AUD', 'name': 'يورو/دولار أسترالي'},
    'EUR/CAD': {'from': 'EUR', 'to': 'CAD', 'name': 'يورو/دولار كندي'},
    'EUR/CHF': {'from': 'EUR', 'to': 'CHF', 'name': 'يورو/فرنك'},
    'GBP/CHF': {'from': 'GBP', 'to': 'CHF', 'name': 'جنيه/فرنك'},
    'GBP/AUD': {'from': 'GBP', 'to': 'AUD', 'name': 'جنيه/دولار أسترالي'},
    'GBP/CAD': {'from': 'GBP', 'to': 'CAD', 'name': 'جنيه/دولار كندي'},
    'AUD/CAD': {'from': 'AUD', 'to': 'CAD', 'name': 'دولار أسترالي/دولار كندي'},
    'AUD/CHF': {'from': 'AUD', 'to': 'CHF', 'name': 'دولار أسترالي/فرنك'},
    'AUD/NZD': {'from': 'AUD', 'to': 'NZD', 'name': 'دولار أسترالي/دولار نيوزيلندي'},
    'CAD/CHF': {'from': 'CAD', 'to': 'CHF', 'name': 'دولار كندي/فرنك'},
    'CAD/JPY': {'from': 'CAD', 'to': 'JPY', 'name': 'دولار كندي/ين'},
    'CHF/JPY': {'from': 'CHF', 'to': 'JPY', 'name': 'فرنك/ين'},
    'NZD/JPY': {'from': 'NZD', 'to': 'JPY', 'name': 'دولار نيوزيلندي/ين'},
    'NZD/CAD': {'from': 'NZD', 'to': 'CAD', 'name': 'دولار نيوزيلندي/دولار كندي'},
    'NZD/CHF': {'from': 'NZD', 'to': 'CHF', 'name': 'دولار نيوزيلندي/فرنك'},
    'EUR/NZD': {'from': 'EUR', 'to': 'NZD', 'name': 'يورو/دولار نيوزيلندي'},
    'GBP/NZD': {'from': 'GBP', 'to': 'NZD', 'name': 'جنيه/دولار نيوزيلندي'},
}

# Timeframes
TIMEFRAMES = {
    '1min': {'interval': '1min', 'name': 'دقيقة واحدة'},
    '5min': {'interval': '5min', 'name': '5 دقائق'},
    '15min': {'interval': '15min', 'name': '15 دقيقة'},
    '30min': {'interval': '30min', 'name': '30 دقيقة'},
    '60min': {'interval': '60min', 'name': 'ساعة'},
    'daily': {'interval': 'daily', 'name': 'يومي'},
    'weekly': {'interval': 'weekly', 'name': 'أسبوعي'},
    'monthly': {'interval': 'monthly', 'name': 'شهري'},
}

TRADING_STRATEGIES = {
    'auto': {
        'name_ar': 'تلقائي - اختيار أفضل استراتيجية',
        'name_en': 'Auto - Best Strategy',
        'focus': 'دع AI يختار أفضل استراتيجية حسب السوق'
    },
    'trend_following': {
        'name_ar': 'Trend Following - متابعة الاتجاه',
        'name_en': 'Trend Following',
        'focus': 'تتبع الاتجاه باستخدام المتوسطات المتحركة وMACD. شراء في الاتجاه الصاعد، بيع في الهابط.'
    },
    'mean_reversion': {
        'name_ar': 'Mean Reversion - العودة للمتوسط',
        'name_en': 'Mean Reversion',
        'focus': 'العودة للمتوسط بعد الانحراف. استخدم RSI و Bollinger Bands لتحديد مناطق التشبع.'
    },
    'breakout': {
        'name_ar': 'Breakout - الاختراق',
        'name_en': 'Breakout',
        'focus': 'كسر مستويات الدعم/المقاومة بحجم تداول قوي. دخول بعد تأكيد الاختراق.'
    },
    'swing_trading': {
        'name_ar': 'Swing Trading - التداول المتأرجح',
        'name_en': 'Swing Trading',
        'focus': 'التقاط التأرجحات متوسطة المدى باستخدام فيبوناتشي والأنماط.'
    },
    'price_action': {
        'name_ar': 'Price Action - حركة السعر',
        'name_en': 'Price Action',
        'focus': 'قراءة الشموع اليابانية والأنماط (Pin Bar, Engulfing) بدون مؤشرات.'
    },
    'scalping': {
        'name_ar': 'Scalping - سكالبينج',
        'name_en': 'Scalping',
        'focus': 'صفقات سريعة جداً (دقائق) لأرباح صغيرة متكررة. سبريد منخفض مطلوب.'
    },
    'chart_pattern': {
        'name_ar': 'Chart Patterns - أنماط الشارت',
        'name_en': 'Chart Patterns',
        'focus': 'أنماط كلاسيكية: Head & Shoulders, Double Top/Bottom, Triangles, Flags.'
    },
    'carry_trade': {
        'name_ar': 'Carry Trade - التجارة بالفائدة',
        'name_en': 'Carry Trade',
        'focus': 'الاستفادة من فروق أسعار الفائدة. شراء عملة عالية الفائدة وبيع منخفضة.'
    },
    'global_macro': {
        'name_ar': 'Global Macro - الماكرو العالمية',
        'name_en': 'Global Macro',
        'focus': 'تحليل الاقتصاد الكلي والأحداث الجيوسياسية والبيانات الاقتصادية.'
    },
    'statistical_arbitrage': {
        'name_ar': 'Statistical Arbitrage - المراجحة الإحصائية',
        'name_en': 'Statistical Arbitrage',
        'focus': 'نماذج رياضية وإحصائية للعثور على فرص بناءً على الارتباطات.'
    }
}

def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    hashed_password = hash_password('sbaa123')
    return {'sbaa1': {'password': hashed_password, 'name': 'المستخدم الرئيسي'}}

def save_users(users):
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def get_forex_data(from_currency, to_currency, interval='5min'):
    """Fetch real forex data from Yahoo Finance"""
    try:
        # Map interval to yfinance format
        interval_map = {
            '1min': '1m',
            '5min': '5m',
            '15min': '15m',
            '30min': '30m',
            '60min': '1h',
            'daily': '1d',
            'weekly': '1wk',
            'monthly': '1mo'
        }
        
        yf_interval = interval_map.get(interval, '5m')
        
        # Yahoo Finance uses format like "EURUSD=X" for forex pairs
        symbol = f"{from_currency}{to_currency}=X"
        
        # Determine period based on interval
        if interval in ['1min', '5min', '15min', '30min']:
            period = '5d'  # 5 days for intraday
        elif interval == '60min':
            period = '1mo'  # 1 month for hourly
        elif interval == 'daily':
            period = '6mo'  # 6 months for daily
        else:
            period = '2y'  # 2 years for weekly/monthly
        
        # Fetch data from Yahoo Finance
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=yf_interval)
        
        if df.empty:
            raise ValueError(f"No data available for {symbol}")
        
        # Convert to format similar to Alpha Vantage
        data = {
            'Meta Data': {
                'Information': f'{interval} Forex Data',
                '1. From Symbol': from_currency,
                '2. To Symbol': to_currency,
                '3. Last Refreshed': datetime.now().isoformat(),
                '4. Interval': interval,
                '5. Time Zone': 'UTC'
            },
            f'Time Series FX ({interval})': {}
        }
        
        # Convert DataFrame to time series format
        for timestamp, row in df.iterrows():
            time_str = timestamp.strftime('%Y-%m-%d %H:%M:%S')
            data[f'Time Series FX ({interval})'][time_str] = {
                '1. open': str(row['Open']),
                '2. high': str(row['High']),
                '3. low': str(row['Low']),
                '4. close': str(row['Close'])
            }
        
        return data
        
    except Exception as e:
        print(f"Error fetching forex data from Yahoo Finance: {e}")
        return None

def calculate_technical_indicators(prices_data):
    """Calculate technical indicators from price data"""
    try:
        if not prices_data:
            return None
        
        # Extract OHLC data
        timestamps = []
        closes = []
        highs = []
        lows = []
        opens = []
        
        for timestamp, values in list(prices_data.items())[:100]:
            timestamps.append(timestamp)
            closes.append(float(values['4. close']))
            highs.append(float(values['2. high']))
            lows.append(float(values['3. low']))
            opens.append(float(values['1. open']))
        
        # Reverse to chronological order
        closes.reverse()
        highs.reverse()
        lows.reverse()
        opens.reverse()
        
        df = pd.DataFrame({
            'close': closes,
            'high': highs,
            'low': lows,
            'open': opens
        })
        
        # Calculate simple indicators
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        # SMA
        sma_20 = df['close'].rolling(window=20).mean()
        sma_50 = df['close'].rolling(window=50).mean()
        
        # EMA
        ema_12 = df['close'].ewm(span=12, adjust=False).mean()
        ema_26 = df['close'].ewm(span=26, adjust=False).mean()
        
        # MACD
        macd = ema_12 - ema_26
        signal = macd.ewm(span=9, adjust=False).mean()
        
        # Get latest values
        rsi_val = rsi.iloc[-1] if hasattr(rsi, 'iloc') else rsi
        sma20_val = sma_20.iloc[-1] if hasattr(sma_20, 'iloc') else sma_20
        sma50_val = sma_50.iloc[-1] if hasattr(sma_50, 'iloc') else sma_50
        macd_val = macd.iloc[-1] if hasattr(macd, 'iloc') else macd
        signal_val = signal.iloc[-1] if hasattr(signal, 'iloc') else signal
        
        indicators = {
            'rsi': float(rsi_val) if not pd.isna(rsi_val) else 50,
            'sma_20': float(sma20_val) if not pd.isna(sma20_val) else closes[-1],
            'sma_50': float(sma50_val) if not pd.isna(sma50_val) else closes[-1],
            'macd': float(macd_val) if not pd.isna(macd_val) else 0,
            'macd_signal': float(signal_val) if not pd.isna(signal_val) else 0,
            'current_price': closes[-1],
            'prev_close': closes[-2] if len(closes) > 1 else closes[-1],
            'high': highs[-1],
            'low': lows[-1],
        }
        
        return indicators
    except Exception as e:
        print(f"Error calculating indicators: {e}")
        return None

def is_market_closed():
    """Check if forex market is closed (Friday 10 PM UTC to Sunday 10 PM UTC)"""
    from datetime import timezone
    now = datetime.now(timezone.utc)
    
    weekday = now.weekday()
    hour = now.hour
    
    # Friday (4) after 22:00 UTC
    if weekday == 4 and hour >= 22:
        return True
    
    # Saturday (5) - all day
    if weekday == 5:
        return True
    
    # Sunday (6) before 22:00 UTC
    if weekday == 6 and hour < 22:
        return True
    
    return False

def get_market_open_time():
    """Calculate when the market will open next"""
    from datetime import timezone
    now = datetime.now(timezone.utc)
    
    weekday = now.weekday()
    hour = now.hour
    
    # If it's Friday after 22:00 or Saturday, market opens Sunday 22:00
    if weekday == 4 and hour >= 22:
        days_to_add = (6 - weekday) % 7
        next_open = now.replace(hour=22, minute=0, second=0, microsecond=0) + timedelta(days=days_to_add)
    elif weekday == 5:
        days_to_add = 1
        next_open = now.replace(hour=22, minute=0, second=0, microsecond=0) + timedelta(days=days_to_add)
    elif weekday == 6 and hour < 22:
        next_open = now.replace(hour=22, minute=0, second=0, microsecond=0)
    else:
        # Market is open, no next open time needed
        return None
    
    return next_open.isoformat()

def generate_ai_signal(pair_data, indicators, pair_name, otc_mode=False, strategy='auto'):
    """Generate trading signal using Google Gemini (مجاني 100%!)"""
    if not GEMINI_API_KEY:
        raise ValueError("مفتاح Gemini API غير متوفر. احصل عليه مجاناً من: https://aistudio.google.com/app/apikey")
    
    try:
        # Calculate additional analysis metrics
        current = indicators['current_price']
        prev = indicators['prev_close']
        price_change_pct = ((current - prev) / prev) * 100
        
        # Determine trend based on moving averages
        trend = "صاعد" if current > indicators['sma_20'] > indicators['sma_50'] else "هابط" if current < indicators['sma_20'] < indicators['sma_50'] else "عرضي"
        
        # RSI zones
        rsi_zone = "تشبع بيعي قوي" if indicators['rsi'] < 30 else "تشبع شرائي قوي" if indicators['rsi'] > 70 else "محايد"
        
        # MACD momentum
        macd_momentum = "إيجابي قوي" if indicators['macd'] > indicators['macd_signal'] else "سلبي قوي"
        
        # OTC mode notice
        otc_notice = ""
        if otc_mode:
            otc_notice = "\n\n🔄 **وضع OTC نشط** - هذا التحليل لتداول OTC على منصة Quotex (متاح 24/7)\n• السوق العادي مغلق، لكن أزواج OTC متاحة\n• نفس الاستراتيجيات والتحليل الاحترافي\n• يمكن التداول في أي وقت على Quotex\n"
        
        # Strategy guidance
        strategy_guidance = ""
        if strategy != 'auto':
            if strategy in TRADING_STRATEGIES:
                strategy_guidance = f"\n\n🎯 **الاستراتيجية المطلوبة**: {TRADING_STRATEGIES[strategy]['name_ar']}\n{TRADING_STRATEGIES[strategy]['focus']}\nركز التحليل على هذه الاستراتيجية فقط!"
        else:
            strategy_guidance = "\n\n🎯 اختر أفضل استراتيجية من القائمة حسب ظروف السوق"
        
        prompt = f"""أنت خبير تحليل فوركس محترف وخبير استراتيجيات تداول. استخدم أقوى الاستراتيجيات لتحليل هذه البيانات وإعطاء صفقة جبارة.{otc_notice}{strategy_guidance}

🔍 **بيانات السوق الحالية:**
━━━━━━━━━━━━━━━━━━━━━━━━━━
• زوج العملة: {pair_name}
• السعر الحالي: {current:.5f}
• السعر السابق: {prev:.5f}
• التغير: {price_change_pct:+.2f}%
• أعلى سعر: {indicators['high']:.5f}
• أدنى سعر: {indicators['low']:.5f}

📊 **المؤشرات الفنية المتقدمة:**
━━━━━━━━━━━━━━━━━━━━━━━━━━
• RSI (14): {indicators['rsi']:.2f} - {rsi_zone}
• SMA 20: {indicators['sma_20']:.5f}
• SMA 50: {indicators['sma_50']:.5f}
• MACD: {indicators['macd']:.6f}
• MACD Signal: {indicators['macd_signal']:.6f}
• زخم MACD: {macd_momentum}
• الاتجاه العام: {trend}

⚡ **استراتيجيات التحليل المطلوبة:**
━━━━━━━━━━━━━━━━━━━━━━━━━━
1. **Price Action**: تحليل حركة السعر والأنماط
2. **Smart Money Concepts**: مناطق العرض والطلب
3. **Fibonacci Retracement**: مستويات الارتداد (23.6%, 38.2%, 50%, 61.8%)
4. **Support & Resistance**: مناطق الدعم والمقاومة القوية
5. **Candlestick Patterns**: أنماط الشموع اليابانية
6. **Trend Following**: متابعة الاتجاه القوي
7. **Breakout Strategy**: استراتيجية الكسر
8. **Risk Management**: إدارة مخاطر احترافية (1:3 على الأقل)

💎 **المطلوب منك:**
━━━━━━━━━━━━━━━━━━━━━━━━━━
- حلل بدقة عالية واستخدم كل الاستراتيجيات
- أعط صفقة **قوية** و**دقيقة** مع نقاط واضحة
- حدد نسبة مخاطرة/عائد ممتازة (1:3 أو أعلى)
- اشرح السبب بالتفصيل مع الاستراتيجية المستخدمة

🎯 **صيغة الرد (JSON فقط):**
{{
    "signal": "شراء" أو "بيع" أو "انتظار",
    "confidence": نسبة الثقة من 0 إلى 100 (كن دقيقاً),
    "entry_price": سعر الدخول الدقيق,
    "stop_loss": وقف الخسارة المحسوب بدقة,
    "take_profit_1": الهدف الأول (قريب),
    "take_profit_2": الهدف الثاني (متوسط),
    "take_profit_3": الهدف الثالث (بعيد),
    "risk_reward": "نسبة المخاطرة إلى العائد (مثال: 1:3.5)",
    "strategy": "الاستراتيجية الرئيسية المستخدمة",
    "key_levels": ["مستويات مهمة للمراقبة"],
    "analysis": "تحليل شامل ومفصل باللغة العربية يشرح: لماذا هذا القرار؟ ما هي الإشارات القوية؟ كيف ندير الصفقة؟"
}}"""

        # استخدام Google Gemini 2.5 Flash (مجاني 100%!)
        model = genai.GenerativeModel(
            model_name='gemini-2.0-flash-exp',
            generation_config={
                "temperature": 0.2,
                "response_mime_type": "application/json",
            },
            system_instruction="""أنت خبير فوركس محترف بخبرة 15+ سنة. تجيد:
- التحليل الفني المتقدم (Price Action, SMC, ICT)
- استراتيجيات التداول الناجحة
- إدارة المخاطر الاحترافية
- قراءة نفسية السوق

مهمتك: إعطاء صفقات دقيقة وقوية مع تحليل شامل."""
        )
        
        response = model.generate_content(prompt)
        
        if response.text:
            result = json.loads(response.text)
        else:
            return None
        return result
    except Exception as e:
        print(f"Error generating AI signal: {e}")
        return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username') if data else None
    password = data.get('password') if data else None
    
    if not username or not password:
        return jsonify({'success': False, 'message': 'يرجى إدخال اسم المستخدم وكلمة المرور'})
    
    users = load_users()
    hashed_password = hash_password(password)
    
    if username in users and users[username]['password'] == hashed_password:
        session.permanent = True
        session['username'] = username
        return jsonify({'success': True, 'message': 'تم تسجيل الدخول بنجاح', 'name': users[username]['name']})
    else:
        return jsonify({'success': False, 'message': 'اسم المستخدم أو كلمة المرور غير صحيحة'})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.pop('username', None)
    return jsonify({'success': True})

@app.route('/api/pairs', methods=['GET'])
def get_pairs():
    return jsonify({'pairs': FOREX_PAIRS, 'timeframes': TIMEFRAMES})

@app.route('/api/market_status', methods=['GET'])
def market_status():
    """Get current market status and next opening time"""
    is_closed = is_market_closed()
    next_open = get_market_open_time() if is_closed else None
    
    return jsonify({
        'is_closed': is_closed,
        'next_open': next_open
    })

@app.route('/api/analyze', methods=['POST'])
def analyze():
    if 'username' not in session:
        return jsonify({'error': 'يرجى تسجيل الدخول أولاً'}), 401
    
    username = session['username']
    
    # Check activation code (admin bypasses)
    if username != 'sbaa1':
        if not session.get('vip_activated'):
            return jsonify({'error': 'يرجى تفعيل الاشتراك أولاً للحصول على التحليلات'}), 403
    
    if not GEMINI_API_KEY:
        return jsonify({'error': 'مفتاح Gemini API غير متوفر. يرجى التحقق من إعدادات التطبيق.'}), 500
    
    data = request.json
    pair = data.get('pair') if data else None
    timeframe = data.get('timeframe', '5min') if data else '5min'
    strategy = data.get('strategy', 'auto') if data else 'auto'
    
    if not pair or pair not in FOREX_PAIRS:
        return jsonify({'error': 'زوج عملات غير صحيح'}), 400
    
    pair_info = FOREX_PAIRS[pair]
    
    # Check if market is closed (OTC Mode)
    market_closed = is_market_closed()
    
    # Fetch forex data
    try:
        forex_data = get_forex_data(pair_info['from'], pair_info['to'], timeframe)
    except ValueError as e:
        return jsonify({'error': str(e)}), 500
    except Exception as e:
        return jsonify({'error': f'فشل في جلب البيانات من Alpha Vantage: {str(e)}'}), 500
    
    if not forex_data:
        return jsonify({'error': 'لم يتم استلام بيانات من Alpha Vantage'}), 500
    
    # Extract time series data
    time_series_key = None
    for key in forex_data.keys():
        if 'Time Series' in key:
            time_series_key = key
            break
    
    if not time_series_key or time_series_key not in forex_data:
        return jsonify({'error': 'بيانات غير متوفرة. يرجى المحاولة لاحقاً'}), 500
    
    prices_data = forex_data[time_series_key]
    
    # Calculate indicators
    indicators = calculate_technical_indicators(prices_data)
    
    if not indicators:
        return jsonify({'error': 'فشل في حساب المؤشرات'}), 500
    
    # Generate AI signal with OTC mode if market is closed
    try:
        signal = generate_ai_signal(forex_data, indicators, pair_info['name'], otc_mode=market_closed, strategy=strategy)
        
        if not signal:
            return jsonify({'error': '⚠️ فشل في توليد التوصية. يرجى المحاولة لاحقاً.'}), 500
    except Exception as e:
        error_msg = str(e)
        if 'quota' in error_msg or '429' in error_msg:
            return jsonify({
                'error': '⏰ وصلت للحد اليومي المجاني!\n\nGoogle Gemini مجاني:\n• 15 تحليل كل دقيقة 🔥\n• 1,500 تحليل كل يوم 💎\n\nانتظر دقيقة أو جرّب لاحقاً.\nالبيانات والمؤشرات حقيقية 100%!'
            }), 402
        else:
            return jsonify({'error': f'⚠️ خطأ في التحليل: {error_msg}'}), 500
    
    return jsonify({
        'success': True,
        'pair': pair,
        'pair_name': pair_info['name'],
        'timeframe': TIMEFRAMES[timeframe]['name'],
        'indicators': indicators,
        'signal': signal,
        'otc_mode': market_closed
    })

@app.route('/api/analyze_image', methods=['POST'])
def analyze_image():
    if 'username' not in session:
        return jsonify({'error': 'يرجى تسجيل الدخول أولاً'}), 401
    
    username = session['username']
    
    # Check activation code (admin bypasses)
    if username != 'sbaa1':
        if not session.get('vip_activated'):
            return jsonify({'error': 'يرجى تفعيل الاشتراك أولاً للحصول على التحليلات'}), 403
    
    if not GEMINI_API_KEY:
        return jsonify({'error': 'مفتاح Gemini API غير متوفر. يرجى التحقق من إعدادات التطبيق.'}), 500
    
    try:
        # Get image from request
        if 'image' not in request.files:
            return jsonify({'error': 'لم يتم إرسال صورة'}), 400
        
        image_file = request.files['image']
        
        # Read image data
        image_data = image_file.read()
        
        # تحليل الصورة باستخدام Google Gemini Vision (مجاني!)
        import PIL.Image
        import io
        
        image = PIL.Image.open(io.BytesIO(image_data))
        
        model = genai.GenerativeModel(
            model_name='gemini-2.0-flash-exp',
            generation_config={
                "temperature": 0.2,
                "response_mime_type": "application/json",
            },
            system_instruction="""أنت خبير تحليل فني محترف للفوركس بخبرة 15+ سنة. 

**مهمتك الأولى:** حدد نوع المنصة في الصورة:
- هل هي منصة Quotex OTC؟ (تحتوي على أزرار Up/Down، timer للعد التنازلي، واجهة بسيطة بألوان مميزة)
- أم منصة فوركس عادية؟ (مثل MetaTrader 4/5 أو TradingView - charts احترافية، مؤشرات كثيرة، toolbar معقد)

**ثم:** قدم التحليل المناسب:
- إذا كانت Quotex OTC: توصيات قصيرة المدى (1-5 دقائق) مع ملاحظة "🔄 منصة Quotex OTC مكتشفة"
- إذا كانت فوركس عادي: توصيات طويلة المدى (ساعات/أيام) مع ملاحظة "📊 منصة فوركس عادية"

قم بتحليل شارت التداول وأعط توصية تداول دقيقة."""
        )
        
        prompt = """قم بتحليل شارت التداول هذا بدقة عالية وأعطني توصية تداول. 

**خطوات التحليل:**
1. اكتشف نوع المنصة من الواجهة (Quotex OTC vs Forex العادي)
2. حلل الشارت حسب نوع المنصة
3. أعط توصيات مناسبة لنوع التداول

يجب أن يكون الرد بصيغة JSON فقط:
{
    "platform_type": "forex" أو "quotex_otc",
    "platform_name": "اسم المنصة المكتشفة (مثال: MetaTrader 4, TradingView, Quotex)",
    "pair": "اسم زوج العملة المكتشف",
    "timeframe": "الفريم المكتشف",
    "signal": "شراء" أو "بيع" أو "انتظار",
    "trade_duration": "مدة الصفقة المقترحة (مثال: '1-3 دقائق' للOTC أو 'ساعات/أيام' للفوركس)",
    "confidence": نسبة الثقة من 0 إلى 100,
    "entry_price": "سعر الدخول المقترح",
    "stop_loss": "سعر وقف الخسارة",
    "take_profit_1": "الهدف الأول",
    "take_profit_2": "الهدف الثاني",
    "take_profit_3": "الهدف الثالث",
    "risk_reward": "نسبة المخاطرة إلى العائد",
    "patterns": ["الأنماط المكتشفة في الشارت"],
    "support_levels": ["مستويات الدعم"],
    "resistance_levels": ["مستويات المقاومة"],
    "trend": "الاتجاه العام (صاعد/هابط/عرضي)",
    "analysis": "تحليل تفصيلي باللغة العربية يذكر نوع المنصة والتوصيات المناسبة"
}

ملاحظات مهمة:
- للـ OTC: التوصيات تكون قصيرة المدى (1-5 دقائق)
- للفوركس العادي: التوصيات تكون طويلة المدى (ساعات/أيام)
- اذكر نوع المنصة بوضوح في التحليل"""
        
        response = model.generate_content([prompt, image])
        
        if response.text:
            result = json.loads(response.text)
        else:
            return jsonify({'error': 'فشل في تحليل الصورة'}), 500
        
        return jsonify({
            'success': True,
            'analysis': result
        })
    except Exception as e:
        print(f"Error analyzing image: {e}")
        return jsonify({'error': f'فشل في تحليل الصورة: {str(e)}'}), 500

# ============ SIMPLE VIP ACTIVATION SYSTEM ============

# VIP Access Code (same for everyone)
VIP_ACCESS_CODE = 'SBAA_VIP_SINGALS'

@app.route('/api/activate', methods=['POST'])
def activate_user_code():
    """User: Activate VIP access with fixed code"""
    if 'username' not in session:
        return jsonify({'error': 'يجب تسجيل الدخول أولاً'}), 401
    
    try:
        data = request.json
        code = data.get('code', '').strip().upper()
        
        if code == VIP_ACCESS_CODE:
            session.permanent = True
            session['vip_activated'] = True
            return jsonify({
                'success': True,
                'message': 'تم تفعيل الاشتراك بنجاح! 🎉'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'كود التفعيل غير صحيح'
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analyze_quotex', methods=['POST'])
def analyze_quotex():
    """Analyze Quotex Binary Options with specialized signals"""
    if 'username' not in session:
        return jsonify({'error': 'يرجى تسجيل الدخول أولاً'}), 401
    
    username = session['username']
    
    if username != 'sbaa1':
        if not session.get('vip_activated'):
            return jsonify({'error': 'يرجى تفعيل الاشتراك أولاً للحصول على التحليلات'}), 403
    
    if not GEMINI_API_KEY:
        return jsonify({'error': 'مفتاح Gemini API غير متوفر.'}), 500
    
    data = request.json
    pair = data.get('pair') if data else None
    duration = data.get('duration', '5') if data else '5'
    strategy = data.get('strategy', 'auto') if data else 'auto'
    
    if not pair or pair not in FOREX_PAIRS:
        return jsonify({'error': 'زوج عملات غير صحيح'}), 400
    
    pair_info = FOREX_PAIRS[pair]
    
    try:
        forex_data = get_forex_data(pair_info['from'], pair_info['to'], '1min')
    except Exception as e:
        return jsonify({'error': f'فشل في جلب البيانات: {str(e)}'}), 500
    
    if not forex_data:
        return jsonify({'error': 'لم يتم استلام بيانات'}), 500
    
    time_series_key = None
    for key in forex_data.keys():
        if 'Time Series' in key:
            time_series_key = key
            break
    
    if not time_series_key or time_series_key not in forex_data:
        return jsonify({'error': 'بيانات غير متوفرة'}), 500
    
    prices_data = forex_data[time_series_key]
    indicators = calculate_technical_indicators(prices_data)
    
    if not indicators:
        return jsonify({'error': 'فشل في حساب المؤشرات'}), 500
    
    try:
        current = indicators['current_price']
        prev = indicators['prev_close']
        price_change_pct = ((current - prev) / prev) * 100
        
        trend = "صاعد" if current > indicators['sma_20'] > indicators['sma_50'] else "هابط" if current < indicators['sma_20'] < indicators['sma_50'] else "عرضي"
        rsi_zone = "تشبع بيعي" if indicators['rsi'] < 30 else "تشبع شرائي" if indicators['rsi'] > 70 else "محايد"
        
        # Strategy guidance for Quotex
        strategy_guidance = ""
        if strategy != 'auto':
            if strategy in TRADING_STRATEGIES:
                strategy_guidance = f"\n\n🎯 **الاستراتيجية المطلوبة**: {TRADING_STRATEGIES[strategy]['name_ar']}\n{TRADING_STRATEGIES[strategy]['focus']}\nركز التحليل على هذه الاستراتيجية فقط!"
        else:
            strategy_guidance = "\n\n🎯 اختر أفضل استراتيجية من القائمة حسب ظروف السوق"
        
        prompt = f"""أنت خبير تداول الخيارات الثنائية على منصة Quotex. قدم توصية دقيقة للتداول.{strategy_guidance}

🎯 **بيانات السوق OTC:**
• زوج العملة: {pair_info['name']} (OTC)
• السعر الحالي: {current:.5f}
• التغير: {price_change_pct:+.2f}%
• مدة الصفقة المطلوبة: {duration} دقيقة

📊 **المؤشرات الفنية:**
• RSI: {indicators['rsi']:.2f} - {rsi_zone}
• SMA 20: {indicators['sma_20']:.5f}
• MACD: {indicators['macd']:.6f}
• الاتجاه: {trend}

💎 **المطلوب:**
توصية للخيارات الثنائية على Quotex:
- إشارة واضحة: UP أو DOWN أو انتظار
- مناسبة لمدة {duration} دقيقة
- نقطة دخول دقيقة
- نسبة ثقة عالية

🎯 **صيغة الرد (JSON فقط):**
{{
    "signal": "UP" أو "DOWN" أو "انتظار",
    "confidence": نسبة الثقة من 0 إلى 100,
    "entry_price": سعر الدخول الدقيق,
    "duration": "{duration} دقيقة",
    "expected_movement": "الحركة المتوقعة بالنقاط",
    "key_levels": ["المستويات المهمة"],
    "analysis": "تحليل مفصل باللغة العربية لماذا UP أو DOWN، مع ذكر المؤشرات الداعمة"
}}"""

        model = genai.GenerativeModel(
            model_name='gemini-2.0-flash-exp',
            generation_config={
                "temperature": 0.2,
                "response_mime_type": "application/json",
            },
            system_instruction="""أنت خبير الخيارات الثنائية على Quotex بخبرة 10+ سنوات.
مهمتك: إعطاء إشارات UP/DOWN دقيقة للصفقات القصيرة (1-15 دقيقة).
تجيد قراءة حركة السعر السريعة وتحديد نقاط الدخول المثالية."""
        )
        
        response = model.generate_content(prompt)
        
        if response.text:
            result = json.loads(response.text)
        else:
            return jsonify({'error': 'فشل في توليد التوصية'}), 500
        
        return jsonify({
            'success': True,
            'pair': pair,
            'pair_name': pair_info['name'],
            'duration': duration,
            'indicators': indicators,
            'signal': result
        })
    except Exception as e:
        error_msg = str(e)
        if 'quota' in error_msg or '429' in error_msg:
            return jsonify({
                'error': '⏰ وصلت للحد اليومي المجاني! انتظر دقيقة.'
            }), 402
        else:
            return jsonify({'error': f'خطأ في التحليل: {error_msg}'}), 500

@app.route('/api/subscription/status', methods=['GET'])
def check_subscription_status():
    """Check user's VIP activation status"""
    if 'username' not in session:
        return jsonify({'active': False}), 200
    
    try:
        username = session['username']
        
        # Admin always has access
        if username == 'sbaa1':
            return jsonify({
                'active': True,
                'is_admin': True,
                'message': 'حساب المدير'
            })
        
        # Check if user activated VIP code
        if session.get('vip_activated'):
            return jsonify({
                'active': True,
                'message': 'اشتراك VIP فعال'
            })
        
        return jsonify({
            'active': False,
            'message': 'يرجى تفعيل الاشتراك'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Initialize users file if not exists with hashed password (runs on import)
if not os.path.exists(USERS_FILE):
    hashed_password = hash_password('sbaa123')
    save_users({'sbaa1': {'password': hashed_password, 'name': 'المستخدم الرئيسي'}})

# Verify Gemini API key is configured
if not GEMINI_API_KEY:
    print("⚠️ تحذير: مفتاح Gemini API غير متوفر!")
    print("📥 احصل عليه مجاناً من: https://aistudio.google.com/app/apikey")

print("=" * 60)
print("🦁 سبع - بوت تحليل الفوركس بالذكاء الاصطناعي")
print("=" * 60)
print(f"✓ {len(FOREX_PAIRS)} زوج فوركس متاح")
print("✓ بيانات حقيقية 100% من Yahoo Finance")
print("✓ تحليل بالذكاء الاصطناعي Google Gemini (مجاني!)")
print("✓ نظام اشتراكات محمي")
print("✓ تحليل الصور متاح")
print("=" * 60)

if __name__ == '__main__':
    # Development server only
    app.run(host='0.0.0.0', port=5000, debug=False)
