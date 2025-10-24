import os
import json
import base64
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
import requests
from openai import OpenAI
import pandas as pd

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

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'sbaa1': {'password': 'sbaa123', 'name': 'المستخدم الرئيسي'}}

def save_users(users):
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def get_forex_data(from_currency, to_currency, interval='5min'):
    """Fetch real forex data from Alpha Vantage"""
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
    
    users = load_users()
    
    if username in users and users[username]['password'] == password:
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
    
    data = request.json
    pair = data.get('pair') if data else None
    timeframe = data.get('timeframe', '5min') if data else '5min'
    
    if pair not in FOREX_PAIRS:
        return jsonify({'error': 'زوج عملات غير صحيح'}), 400
    
    pair_info = FOREX_PAIRS[pair]
    
    # Fetch forex data
    forex_data = get_forex_data(pair_info['from'], pair_info['to'], timeframe)
    
    if not forex_data:
        return jsonify({'error': 'فشل في جلب البيانات'}), 500
    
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

if __name__ == '__main__':
    # Initialize users file if not exists
    if not os.path.exists(USERS_FILE):
        save_users({'sbaa1': {'password': 'sbaa123', 'name': 'المستخدم الرئيسي'}})
    
    app.run(host='0.0.0.0', port=5000, debug=False)
