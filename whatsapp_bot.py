from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import database  # استدعاء ملف قاعدة بيانات المعهد

app = Flask(__name__)

@app.route("/bot", methods=['POST'])
def bot():
    # استقبال رسالة الطالب
    user_msg = request.values.get('Body', '').strip()
    resp = MessagingResponse()
    msg = resp.message()
    
    # القائمة الرئيسية
    if user_msg in ['سلام', '0', 'البداية']:
        reply = (
            "🌿 *مرحباً بك في بوت معهد العلم الشرعي*\n\n"
            "اختر رقماً للمتابعة:\n"
            "1. قائمة المشايخ 🎙\n"
            "2. المستويات الدراسية 🎓\n"
            "3. البحث عن درس 🔍"
        )
        msg.body(reply)
    else:
        # البحث في قاعدة بيانات shari3ah.db
        results = database.search_lessons(user_msg)
        if results:
            reply = f"🔍 *نتائج البحث عن ({user_msg}):*\n\n"
            for res in results[:3]: # عرض أول 3 نتائج
                reply += f"🔹 {res[1]}\n🎙 {res[3]}\n📥 /dl_{res[0]}\n\n"
            msg.body(reply)
        else:
            msg.body("❌ لم أجد نتائج لهذه الكلمة. أرسل '0' للقائمة الرئيسية.")

    return str(resp)

if __name__ == "__main__":
    database.init_db()
    app.run(port=5000)