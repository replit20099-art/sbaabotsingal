import os
import json
import base64
import hashlib
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
import requests
from openai import OpenAI
import pandas as pd
import database

app = Flask(__name__)
app.secret_key = os.urandom(24)
CORS(app)

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
ALPHA_VANTAGE_API_KEY = os.getenv('ALPHA_VANTAGE_API_KEY')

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
    """Fetch real forex data from Alpha Vantage"""
    if not ALPHA_VANTAGE_API_KEY:
        raise ValueError("Alpha Vantage API key not found. Please configure ALPHA_VANTAGE_API_KEY in environment variables.")
    
    try:
        if interval == 'daily':
            function = 'FX_DAILY'
            url = f'https://www.alphavantage.co/query?function={function}&from_symbol={from_currency}&to_symbol={to_currency}&apikey={ALPHA_VANTAGE_API_KEY}'
        elif interval == 'weekly':
            function = 'FX_WEEKLY'
            url = f'https://www.alphavantage.co/query?function={function}&from_symbol={from_currency}&to_symbol={to_currency}&apikey={ALPHA_VANTAGE_API_KEY}'
        elif interval == 'monthly':
            function = 'FX_MONTHLY'
            url = f'https://www.alphavantage.co/query?function={function}&from_symbol={from_currency}&to_symbol={to_currency}&apikey={ALPHA_VANTAGE_API_KEY}'
        else:
            function = 'FX_INTRADAY'
            url = f'https://www.alphavantage.co/query?function={function}&from_symbol={from_currency}&to_symbol={to_currency}&interval={interval}&apikey={ALPHA_VANTAGE_API_KEY}'
        
        response = requests.get(url, timeout=10)
        data = response.json()
        
        if 'Error Message' in data:
            raise ValueError(f"API Error: {data['Error Message']}")
        if 'Note' in data:
            raise ValueError("API rate limit exceeded. Please wait before making more requests.")
        
        return data
    except Exception as e:
        print(f"Error fetching forex data: {e}")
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

def generate_ai_signal(pair_data, indicators, pair_name):
    """Generate trading signal using OpenAI"""
    if not os.getenv('OPENAI_API_KEY'):
        raise ValueError("OpenAI API key not found. Please configure OPENAI_API_KEY in environment variables.")
    
    try:
        prompt = f"""أنت خبير تحليل فوركس محترف. قم بتحليل البيانات التالية وأعط توصية تداول دقيقة.

زوج العملة: {pair_name}
السعر الحالي: {indicators['current_price']:.5f}
السعر السابق: {indicators['prev_close']:.5f}
أعلى سعر: {indicators['high']:.5f}
أدنى سعر: {indicators['low']:.5f}

المؤشرات الفنية:
- RSI: {indicators['rsi']:.2f}
- SMA 20: {indicators['sma_20']:.5f}
- SMA 50: {indicators['sma_50']:.5f}
- MACD: {indicators['macd']:.5f}
- MACD Signal: {indicators['macd_signal']:.5f}

قم بالرد بصيغة JSON فقط بهذا الشكل:
{{
    "signal": "شراء" أو "بيع" أو "انتظار",
    "confidence": نسبة الثقة من 0 إلى 100,
    "entry_price": سعر الدخول المقترح,
    "stop_loss": سعر وقف الخسارة,
    "take_profit_1": الهدف الأول,
    "take_profit_2": الهدف الثاني,
    "take_profit_3": الهدف الثالث,
    "risk_reward": نسبة المخاطرة إلى العائد,
    "analysis": "تحليل مفصل باللغة العربية"
}}"""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "أنت خبير تحليل فوركس محترف تعطي توصيات دقيقة بناءً على التحليل الفني."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        
        content = response.choices[0].message.content
        if content:
            result = json.loads(content)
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

@app.route('/api/analyze', methods=['POST'])
def analyze():
    if 'username' not in session:
        return jsonify({'error': 'يرجى تسجيل الدخول أولاً'}), 401
    
    username = session['username']
    
    # Check subscription status (admin bypasses)
    if username != 'sbaa1':
        code = session.get('activation_code')
        if not code or not database.check_code_validity(code, username):
            return jsonify({'error': 'يرجى تفعيل الاشتراك أولاً للحصول على التحليلات'}), 403
    
    if not ALPHA_VANTAGE_API_KEY:
        return jsonify({'error': 'مفتاح Alpha Vantage API غير متوفر. يرجى التحقق من إعدادات التطبيق.'}), 500
    
    if not os.getenv('OPENAI_API_KEY'):
        return jsonify({'error': 'مفتاح OpenAI API غير متوفر. يرجى التحقق من إعدادات التطبيق.'}), 500
    
    data = request.json
    pair = data.get('pair') if data else None
    timeframe = data.get('timeframe', '5min') if data else '5min'
    
    if not pair or pair not in FOREX_PAIRS:
        return jsonify({'error': 'زوج عملات غير صحيح'}), 400
    
    pair_info = FOREX_PAIRS[pair]
    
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
    
    # Generate AI signal
    signal = generate_ai_signal(forex_data, indicators, pair_info['name'])
    
    if not signal:
        return jsonify({'error': 'فشل في توليد التوصية'}), 500
    
    return jsonify({
        'success': True,
        'pair': pair,
        'pair_name': pair_info['name'],
        'timeframe': TIMEFRAMES[timeframe]['name'],
        'indicators': indicators,
        'signal': signal
    })

@app.route('/api/analyze_image', methods=['POST'])
def analyze_image():
    if 'username' not in session:
        return jsonify({'error': 'يرجى تسجيل الدخول أولاً'}), 401
    
    if not os.getenv('OPENAI_API_KEY'):
        return jsonify({'error': 'مفتاح OpenAI API غير متوفر. يرجى التحقق من إعدادات التطبيق.'}), 500
    
    try:
        # Get image from request
        if 'image' not in request.files:
            return jsonify({'error': 'لم يتم إرسال صورة'}), 400
        
        image_file = request.files['image']
        
        # Read and encode image
        image_data = image_file.read()
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        # Analyze with OpenAI Vision
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": "أنت خبير تحليل فني محترف للفوركس. قم بتحليل شارت التداول في الصورة وأعط توصية تداول دقيقة."
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """قم بتحليل شارت التداول هذا بدقة عالية وأعطني توصية تداول. يجب أن يكون الرد بصيغة JSON فقط:
{
    "pair": "اسم زوج العملة المكتشف",
    "timeframe": "الفريم المكتشف",
    "signal": "شراء" أو "بيع" أو "انتظار",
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
    "analysis": "تحليل تفصيلي باللغة العربية"
}"""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            response_format={"type": "json_object"},
            max_tokens=2000
        )
        
        content = response.choices[0].message.content
        if content:
            result = json.loads(content)
        else:
            return jsonify({'error': 'فشل في تحليل الصورة'}), 500
        
        return jsonify({
            'success': True,
            'analysis': result
        })
    except Exception as e:
        print(f"Error analyzing image: {e}")
        return jsonify({'error': f'فشل في تحليل الصورة: {str(e)}'}), 500

# ============ SUBSCRIPTION SYSTEM ENDPOINTS ============

@app.route('/api/admin/codes', methods=['GET'])
def get_all_codes():
    """Admin: Get all activation codes"""
    if 'username' not in session or session['username'] != 'sbaa1':
        return jsonify({'error': 'غير مصرح'}), 403
    
    try:
        codes = database.get_all_codes()
        stats = database.get_usage_stats()
        return jsonify({
            'success': True,
            'codes': codes,
            'stats': stats
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/codes/create', methods=['POST'])
def create_code():
    """Admin: Create new activation code"""
    if 'username' not in session or session['username'] != 'sbaa1':
        return jsonify({'error': 'غير مصرح'}), 403
    
    try:
        data = request.json
        duration_days = int(data.get('duration_days', 30))
        max_uses = int(data.get('max_uses', 1))
        notes = data.get('notes', '')
        
        code = database.create_activation_code(duration_days, max_uses, notes)
        
        return jsonify({
            'success': True,
            'code': code,
            'message': 'تم إنشاء الكود بنجاح'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/codes/toggle', methods=['POST'])
def toggle_code():
    """Admin: Enable/Disable a code"""
    if 'username' not in session or session['username'] != 'sbaa1':
        return jsonify({'error': 'غير مصرح'}), 403
    
    try:
        data = request.json
        code = data.get('code')
        
        database.toggle_code_status(code)
        
        return jsonify({
            'success': True,
            'message': 'تم تغيير حالة الكود'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/codes/delete', methods=['POST'])
def delete_code_admin():
    """Admin: Delete a code"""
    if 'username' not in session or session['username'] != 'sbaa1':
        return jsonify({'error': 'غير مصرح'}), 403
    
    try:
        data = request.json
        code = data.get('code')
        
        database.delete_code(code)
        
        return jsonify({
            'success': True,
            'message': 'تم حذف الكود'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/activate', methods=['POST'])
def activate_user_code():
    """User: Activate subscription code"""
    if 'username' not in session:
        return jsonify({'error': 'يجب تسجيل الدخول أولاً'}), 401
    
    try:
        data = request.json
        code = data.get('code', '').strip().upper()
        username = session['username']
        
        result = database.activate_code(code, username)
        
        if result['success']:
            session['subscription_active'] = True
            session['activation_code'] = code
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/subscription/status', methods=['GET'])
def check_subscription_status():
    """Check user's subscription status"""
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
        
        # Check if user has activation code in session
        code = session.get('activation_code')
        if code and database.check_code_validity(code, username):
            return jsonify({
                'active': True,
                'code': code,
                'message': 'اشتراك فعال'
            })
        
        return jsonify({
            'active': False,
            'message': 'يرجى تفعيل الاشتراك'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/admin')
def admin_panel():
    """Admin panel page"""
    if 'username' not in session or session['username'] != 'sbaa1':
        return render_template('index.html')
    return render_template('admin.html')

if __name__ == '__main__':
    # Verify API keys are configured
    if not ALPHA_VANTAGE_API_KEY:
        print("WARNING: ALPHA_VANTAGE_API_KEY not found in environment variables!")
    if not os.getenv('OPENAI_API_KEY'):
        print("WARNING: OPENAI_API_KEY not found in environment variables!")
    
    # Initialize users file if not exists with hashed password
    if not os.path.exists(USERS_FILE):
        hashed_password = hash_password('sbaa123')
        save_users({'sbaa1': {'password': hashed_password, 'name': 'المستخدم الرئيسي'}})
    
    print(f"✓ Application started with {len(FOREX_PAIRS)} forex pairs available")
    print("✓ Passwords are securely hashed")
    print("✓ API keys validation enabled")
    print("✓ Subscription system enabled")
    
    app.run(host='0.0.0.0', port=5000, debug=False)
