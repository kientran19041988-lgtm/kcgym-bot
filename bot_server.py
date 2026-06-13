"""
KC GYM Messenger Bot — Production Server (Railway / cloud)
Chỉ xử lý Messenger webhook, không có web chat UI
"""
import os
from flask import Flask, request, jsonify, send_file
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

VERIFY_TOKEN = os.getenv("MESSENGER_VERIFY_TOKEN", "kcgym_webhook_2024")


@app.route("/")
def home():
    return "KC GYM Bot đang chạy 💪", 200


@app.route("/logo.png")
def logo():
    """Phục vụ logo KC GYM nền trong suốt (cho Canva, design...)"""
    return send_file(
        os.path.join(os.path.dirname(__file__), "content", "logo_transparent.png"),
        mimetype="image/png",
    )


@app.route("/privacy")
def privacy_policy():
    return """<!DOCTYPE html>
<html lang="vi">
<head><meta charset="UTF-8"><title>Chính sách bảo mật – KC GYM</title>
<style>body{font-family:sans-serif;max-width:700px;margin:40px auto;padding:0 20px;line-height:1.7;color:#333}
h1{color:#c0392b}h2{margin-top:28px}</style></head>
<body>
<h1>Chính sách bảo mật – KC GYM</h1>
<p>Cập nhật: 11/06/2026</p>

<h2>1. Thông tin chúng tôi thu thập</h2>
<p>Khi bạn nhắn tin với trang Facebook KC GYM, chúng tôi tiếp nhận nội dung tin nhắn
và ID tài khoản Facebook của bạn nhằm mục đích trả lời tư vấn.</p>

<h2>2. Mục đích sử dụng</h2>
<p>Thông tin chỉ dùng để cung cấp dịch vụ tư vấn hội viên, giải đáp thắc mắc về
lịch tập, gói tập và các dịch vụ của KC GYM. Không dùng cho mục đích quảng cáo
từ bên thứ ba.</p>

<h2>3. Lưu trữ &amp; bảo mật</h2>
<p>Nội dung hội thoại không được lưu trữ lâu dài. Chúng tôi áp dụng các biện pháp
bảo mật hợp lý để bảo vệ thông tin của bạn.</p>

<h2>4. Chia sẻ thông tin</h2>
<p>Chúng tôi không bán, trao đổi hoặc chia sẻ thông tin cá nhân của bạn với bên
thứ ba, ngoại trừ trường hợp pháp luật yêu cầu.</p>

<h2>5. Quyền của bạn</h2>
<p>Bạn có thể yêu cầu xóa dữ liệu bằng cách liên hệ:<br>
KC GYM – 129 Ngô Chí Quốc, P. Bình Chiểu, TP. Thủ Đức<br>
Hotline: 03.4858.4625</p>

<h2>6. Liên hệ</h2>
<p>Mọi thắc mắc về chính sách bảo mật, vui lòng liên hệ trực tiếp tại phòng tập
hoặc qua Hotline / Zalo: <strong>03.4858.4625</strong></p>
</body></html>"""


@app.route("/webhook", methods=["GET"])
def webhook_verify():
    mode      = request.args.get("hub.mode")
    token     = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def webhook_receive():
    from messenger_bot import handle_webhook_event
    body = request.get_json(silent=True) or {}
    if body.get("object") == "page":
        handle_webhook_event(body)
    return "OK", 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5678))
    app.run(host="0.0.0.0", port=port)
