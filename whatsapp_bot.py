from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import database
import os

app = Flask(__name__)

@app.route("/bot", methods=["POST"])
def bot():
    # استقبال رسالة المستخدم
    user_msg = request.values.get("Body", "").strip()

    resp = MessagingResponse()
    msg = resp.message()

    # القائمة الرئيسية
    if user_msg in ["سلام", "0", "البداية", "start"]:
        reply = (
            "🌿 *مرحباً بك في بوت معهد العلم الشرعي*\n\n"
            "اختر رقماً للمتابعة:\n"
            "1️⃣ قائمة المشايخ 🎙\n"
            "2️⃣ المستويات الدراسية 🎓\n"
            "3️⃣ البحث عن درس 🔍\n\n"
            "أرسل كلمة للبحث مباشرة."
        )
        msg.body(reply)

    else:
        # البحث في قاعدة البيانات
        results = database.search_lessons(user_msg)

        if results:
            reply = f"🔍 *نتائج البحث عن ({user_msg}):*\n\n"
            for res in results[:3]:  # عرض أول 3 نتائج فقط
                reply += (
                    f"🔹 {res[1]}\n"
                    f"🎙 {res[3]}\n"
                    f"📥 /dl_{res[0]}\n\n"
                )
            msg.body(reply)
        else:
            msg.body("❌ لم أجد نتائج لهذه الكلمة.\nأرسل *0* للعودة للقائمة الرئيسية.")

    return str(resp)


if __name__ == "__main__":
    database.init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
