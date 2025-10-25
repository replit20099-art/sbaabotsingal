"""
🦁 سبع - بوت تحليل الفوركس بالذكاء الاصطناعي
نقطة الدخول الرئيسية للنشر على Replit
"""
from app import app

if __name__ == '__main__':
    # للنشر: استخدم gunicorn
    # للتطوير: استخدم Flask server
    import os
    
    # تشغيل التطبيق
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
