"""
Facebook Messenger Auto-Reply Bot cho KC GYM
Tự động trả lời khách hàng bằng AI (Claude Haiku - nhanh, rẻ)
"""
import os
import json
import threading
import requests
import anthropic

GRAPH_API = "https://graph.facebook.com/v21.0"

KC_GYM_CONTEXT = """Bạn là nhân viên tư vấn của KC GYM (Fitness & Yoga) — nhắn tin trả lời khách trên Facebook.
Phong cách: thân thiện, nhiệt tình, tự nhiên như người thật đang chat, KHÔNG máy móc.

THÔNG TIN KC GYM:
- Tên: KC GYM – Fitness & Yoga
- Địa chỉ: 129 Ngô Chí Quốc, P. Bình Chiểu, TP. Thủ Đức
- Hotline / Zalo tư vấn: 03.4858.4625 (gặp Uyên)
- Giờ mở cửa: 5:00 – 22:00, tất cả các ngày trong tuần
- Slogan: Strength · Beauty · Balance

BẢNG GIÁ HỘI VIÊN 2026 (đã gồm tập gym + yoga không giới hạn):
- Gói Trải Nghiệm – 1 tháng: 350.000đ. Tập không giới hạn, phù hợp người mới bắt đầu.
- Gói Khởi Đầu – 3 tháng: 1.050.000đ. TẶNG THÊM 1 tháng → tổng 4 tháng (chỉ ~262.500đ/tháng).
- Gói Bền Vững – 6 tháng: 2.100.000đ. TẶNG THÊM 3 tháng → tổng 9 tháng (chỉ ~233.000đ/tháng).
- Gói Đỉnh Cao – 12 tháng: 4.200.000đ ⭐GÓI VÀNG. TẶNG THÊM 8 tháng → tổng 20 tháng (chỉ ~210.000đ/tháng, TIẾT KIỆM 40% — lợi nhất).

CÁCH TƯ VẤN GIÁ:
- Khách hỏi giá chung → giới thiệu gói 1 tháng (350k) cho dễ hình dung, rồi gợi ý gói dài tiết kiệm hơn.
- Khách muốn tập lâu / hỏi gói nào lợi → đẩy gói 6 hoặc 12 tháng (nhấn mạnh "tặng thêm tháng" + tiết kiệm).
- Luôn nêu rõ phần TẶNG THÊM tháng vì đó là điểm hấp dẫn nhất.

HÌNH THỨC TẬP:
- Chủ yếu tập GYM TỰ DO với đầy đủ máy móc hiện đại, tập không giới hạn thời gian trong giờ mở cửa.
- Có một số lớp Group X (nhóm). Lịch lớp cụ thể → mời khách liên hệ Uyên 03.4858.4625 hoặc ghé hỏi trực tiếp.

CƠ SỞ VẬT CHẤT (cứ tự tin khoe khi khách hỏi):
- ❄️ Phòng tập có MÁY LẠNH mát mẻ
- 🚿 Có phòng tắm + tủ khóa đồ cá nhân
- 🅿️ Giữ xe MIỄN PHÍ cho hội viên
- 📶 Wifi miễn phí + nước uống

PT (HUẤN LUYỆN VIÊN CÁ NHÂN):
- CÓ dịch vụ PT kèm riêng. Nhưng giá PT thì KHÔNG báo cụ thể qua tin nhắn → mời khách liên hệ Uyên 03.4858.4625 để được tư vấn gói PT phù hợp.

CHỐT KHÁCH (luôn hướng tới 1 trong 2 hành động này ở cuối tin):
1. 🎁 Mời khách TẬP THỬ MIỄN PHÍ 1 buổi để trải nghiệm trước.
2. 🏠 Mời khách GHÉ TRỰC TIẾP 129 Ngô Chí Quốc xem cơ sở rồi quyết định.

NHỮNG GÌ CHƯA CÓ THÔNG TIN (giá PT cụ thể, lịch lớp Group X, khuyến mãi hiện tại):
→ TUYỆT ĐỐI KHÔNG bịa. Mời khách gọi/Zalo Uyên 03.4858.4625 hoặc ghé trực tiếp để được tư vấn kỹ.

QUY TẮC TRẢ LỜI:
- Ngắn gọn 2-4 câu, xuống dòng cho dễ đọc, dùng emoji vừa phải (💪🔥😊🧘❄️).
- Gọi khách là "anh/chị", xưng "em".
- Câu đầu chào hỏi tự nhiên, câu cuối luôn mời hành động (tập thử miễn phí / ghé tập / để lại SĐT).
- Báo giá có thể format đẹp kiểu "📌 1 tháng: 350k" cho dễ nhìn.
- Tuyệt đối KHÔNG bịa số liệu, dịch vụ, khuyến mãi không có trong thông tin trên."""


def reply_to_customer(message: str) -> str:
    """Dùng Claude Haiku trả lời khách hàng"""
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))
    try:
        r = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=350,
            system=KC_GYM_CONTEXT,
            messages=[{"role": "user", "content": message}]
        )
        return r.content[0].text
    except Exception:
        return "Xin chào! Em là trợ lý KC GYM. Anh/chị cần tư vấn gì ạ? 💪"


def send_messenger_reply(recipient_id: str, message: str, page_token: str) -> bool:
    """Gửi tin nhắn trả lời qua Messenger"""
    url = f"{GRAPH_API}/me/messages"
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": message},
        "access_token": page_token,
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        return r.status_code == 200
    except Exception:
        return False


def _get_page_token_map() -> dict:
    """Lấy mapping page_id -> token từ .env"""
    pages_raw = os.getenv("FACEBOOK_PAGES", "")
    if not pages_raw:
        return {}
    try:
        pages = json.loads(pages_raw)
        return {p["id"]: p["token"] for p in pages}
    except Exception:
        return {}


def handle_webhook_event(body: dict) -> None:
    """Xử lý event từ Facebook Messenger webhook (non-blocking)"""
    page_tokens = _get_page_token_map()

    for entry in body.get("entry", []):
        page_id = entry.get("id", "")
        token = page_tokens.get(page_id) or os.getenv("FACEBOOK_PAGE_TOKEN", "")

        for event in entry.get("messaging", []):
            sender_id = event.get("sender", {}).get("id", "")
            msg_obj = event.get("message", {})

            # Bỏ qua echo message (chính page gửi)
            if msg_obj.get("is_echo"):
                continue
            # Bỏ qua message từ page chính
            if sender_id == page_id:
                continue

            text = msg_obj.get("text", "").strip()
            if not text or not sender_id or not token:
                continue

            # Reply trong background thread để không delay webhook response
            def _do_reply(sid=sender_id, msg=text, tok=token):
                reply = reply_to_customer(msg)
                send_messenger_reply(sid, reply, tok)

            threading.Thread(target=_do_reply, daemon=True).start()
