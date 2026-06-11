"""
KC GYM Agent — Web Chat (chạy local, mở trong trình duyệt)
"""
import threading, webbrowser, os, sys
from flask import Flask, request, jsonify, render_template_string
from dotenv import load_dotenv

ENV_FILE = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=ENV_FILE)
sys.path.insert(0, os.path.dirname(__file__))
from agent import KCGymAgent

agent = KCGymAgent()
app = Flask(__name__)

HTML = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>KC GYM Agent</title>
<style>
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
         background:#0f0f0f; color:#f0f0f0; height:100vh; display:flex; flex-direction:column; }

  /* Header */
  .header { background:#c0392b; padding:14px 20px; display:flex;
            align-items:center; justify-content:space-between; flex-shrink:0; }
  .header h1 { font-size:18px; font-weight:700; color:white; }
  .btn-reset { background:rgba(0,0,0,0.25); color:white; border:none;
               padding:6px 14px; border-radius:8px; cursor:pointer;
               font-size:13px; font-family:inherit; }
  .btn-reset:hover { background:rgba(0,0,0,0.4); }

  /* Chat area */
  #chat { flex:1; overflow-y:auto; padding:20px 16px; display:flex;
          flex-direction:column; gap:16px; }

  .msg { display:flex; flex-direction:column; max-width:85%; }
  .msg.user { align-self:flex-end; align-items:flex-end; }
  .msg.bot  { align-self:flex-start; align-items:flex-start; }

  .msg-name { font-size:11px; color:#888; margin-bottom:4px; padding:0 4px; }
  .msg-bubble { padding:10px 14px; border-radius:14px; line-height:1.6;
                font-size:14px; white-space:pre-wrap; word-break:break-word; }
  .msg.user .msg-bubble { background:#c0392b; color:white; border-radius:14px 14px 4px 14px; }
  .msg.bot  .msg-bubble { background:#1e1e2e; color:#f0f0f0; border-radius:14px 14px 14px 4px;
                           border:1px solid #2a2a3e; }

  .thinking .msg-bubble { color:#888; font-style:italic; background:#111; border:1px dashed #333; }

  /* Input */
  .input-area { background:#1a1a1a; border-top:1px solid #2a2a2a;
                padding:14px 16px; display:flex; gap:10px; align-items:flex-end; flex-shrink:0; }
  #inp { flex:1; background:#2a2a2a; color:#f0f0f0; border:1px solid #3a3a3a;
         border-radius:12px; padding:10px 14px; font-size:14px;
         font-family:inherit; resize:none; outline:none; min-height:44px; max-height:120px; }
  #inp:focus { border-color:#c0392b; }
  #inp::placeholder { color:#555; }
  #send-btn { background:#c0392b; color:white; border:none; padding:10px 20px;
              border-radius:12px; cursor:pointer; font-size:14px; font-weight:600;
              font-family:inherit; white-space:nowrap; flex-shrink:0; }
  #send-btn:hover { background:#a93226; }
  #send-btn:disabled { background:#555; cursor:default; }

  .hint { text-align:center; font-size:11px; color:#444; padding:4px 0; flex-shrink:0; }

  /* Scrollbar */
  #chat::-webkit-scrollbar { width:6px; }
  #chat::-webkit-scrollbar-track { background:#0f0f0f; }
  #chat::-webkit-scrollbar-thumb { background:#333; border-radius:3px; }
</style>
</head>
<body>

<div class="header">
  <h1>💪 KC GYM Agent</h1>
  <button class="btn-reset" onclick="resetChat()">↺ Reset</button>
</div>

<div id="chat">
  <div class="msg bot">
    <div class="msg-name">🤖 KC GYM Agent</div>
    <div class="msg-bubble">Xin chào anh Kiên! E sẵn sàng giúp anh:

🎨  Viết content, caption Facebook
🖼️  Tạo design Canva
💻  Sửa / thêm tính năng app KC GYM
📱  Đăng bài Facebook

Anh cứ nhắn tự nhiên là được! 💪</div>
  </div>
</div>

<div class="input-area">
  <textarea id="inp" placeholder="Nhắn lệnh cho e..." rows="1"
    onkeydown="handleKey(event)" oninput="autoResize(this)"></textarea>
  <button id="send-btn" onclick="sendMsg()">Gửi ↵</button>
</div>
<div class="hint">Enter = gửi &nbsp;•&nbsp; Shift+Enter = xuống dòng</div>

<script>
const chat = document.getElementById('chat');
const inp  = document.getElementById('inp');
const btn  = document.getElementById('send-btn');

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 120) + 'px';
}

function handleKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMsg(); }
}

function addMsg(role, text) {
  const div = document.createElement('div');
  div.className = 'msg ' + role;
  const name = role === 'user' ? '🧑 Anh Kiên' : '🤖 KC GYM Agent';
  div.innerHTML = `<div class="msg-name">${name}</div><div class="msg-bubble">${escHtml(text)}</div>`;
  if (role === 'thinking') {
    div.className = 'msg bot thinking';
    div.id = 'thinking-msg';
    div.innerHTML = `<div class="msg-bubble">⏳ Đang xử lý...</div>`;
  }
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

function escHtml(t) {
  return t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
           .replace(/\\n/g,'<br>');
}

async function sendMsg() {
  const msg = inp.value.trim();
  if (!msg) return;
  inp.value = ''; inp.style.height = 'auto';
  btn.disabled = true;
  addMsg('user', msg);
  addMsg('thinking', '');
  try {
    const r = await fetch('/chat', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({message: msg})
    });
    const data = await r.json();
    const t = document.getElementById('thinking-msg');
    if (t) t.remove();
    addMsg('bot', data.reply);
  } catch(e) {
    const t = document.getElementById('thinking-msg');
    if (t) t.remove();
    addMsg('bot', '❌ Lỗi kết nối. Anh thử lại nhé!');
  }
  btn.disabled = false;
  inp.focus();
}

async function resetChat() {
  await fetch('/reset', {method:'POST'});
  chat.innerHTML = '';
  addMsg('bot', '🔄 Đã reset! Anh muốn làm gì tiếp theo?');
}

inp.focus();
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat_api():
    msg = request.json.get("message", "")
    reply = agent.chat(msg)
    return jsonify({"reply": reply})

@app.route("/reset", methods=["POST"])
def reset_api():
    agent.reset()
    return jsonify({"ok": True})

# ── Canva OAuth ──────────────────────────────────────────────────
@app.route("/canva/connect")
def canva_connect():
    from canva_api import get_auth_url
    url = get_auth_url()
    return f'<meta http-equiv="refresh" content="0;url={url}">'

@app.route("/canva/callback")
def canva_callback():
    from canva_api import exchange_code
    from dotenv import set_key
    code = request.args.get("code", "")
    if not code:
        return "<h2>❌ Không có code từ Canva</h2>"
    try:
        data = exchange_code(code)
        set_key(ENV_FILE, "CANVA_ACCESS_TOKEN",  data["access_token"])
        set_key(ENV_FILE, "CANVA_REFRESH_TOKEN", data.get("refresh_token", ""))
        load_dotenv(ENV_FILE, override=True)
        return """<h2 style='font-family:sans-serif;color:green;text-align:center;margin-top:100px'>
        ✅ Canva đã kết nối thành công!<br><br>
        <a href='/' style='color:#c0392b'>← Quay lại chat</a></h2>"""
    except Exception as e:
        return f"<h2>❌ Lỗi: {e}</h2>"

# ── Facebook OAuth ───────────────────────────────────────────────
@app.route("/facebook/connect")
def facebook_connect():
    from facebook_api import get_auth_url
    url = get_auth_url()
    return f'<meta http-equiv="refresh" content="0;url={url}">'

@app.route("/facebook/callback")
def facebook_callback():
    from facebook_api import exchange_code, get_long_lived_token, get_page_tokens, save_pages
    code = request.args.get("code", "")
    if not code:
        return "<h2>❌ Không có code từ Facebook</h2>"
    try:
        data = exchange_code(code)
        short_token = data["access_token"]
        long_token = get_long_lived_token(short_token)
        pages = get_page_tokens(long_token)
        if pages:
            save_pages(pages)
            page_list = "".join([f"<li>✅ {p['name']}</li>" for p in pages])
            return f"""<h2 style='font-family:sans-serif;color:green;text-align:center;margin-top:80px'>
            ✅ Facebook đã kết nối thành công!<br><br>
            <ul style='list-style:none;font-size:18px'>{page_list}</ul><br>
            <a href='/' style='color:#c0392b'>← Quay lại chat</a></h2>"""
        return "<h2>⚠️ Kết nối OK nhưng không tìm thấy Page nào!</h2>"
    except Exception as e:
        return f"<h2>❌ Lỗi: {e}</h2>"

@app.route("/facebook/save_token", methods=["POST"])
def facebook_save_token():
    from facebook_api import get_long_lived_token, get_page_tokens, save_pages
    token = (request.get_json(silent=True) or {}).get("token", "") or request.data.decode().strip()
    if not token.startswith("EAA"):
        return jsonify({"ok": False, "error": "invalid token"}), 400
    try:
        long_token = get_long_lived_token(token)
        pages = get_page_tokens(long_token)
        if not pages:
            return jsonify({"ok": False, "error": "no pages"}), 400
        save_pages(pages)
        return jsonify({"ok": True, "pages": [p["name"] for p in pages]})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

# ── Messenger Webhook ─────────────────────────────────────────────
VERIFY_TOKEN = os.getenv("MESSENGER_VERIFY_TOKEN", "kcgym_webhook_2024")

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

# ─────────────────────────────────────────────────────────────────
def open_browser():
    webbrowser.open("http://127.0.0.1:5678")

if __name__ == "__main__":
    threading.Timer(1.0, open_browser).start()
    app.run(host="127.0.0.1", port=5678, debug=False, use_reloader=False)
