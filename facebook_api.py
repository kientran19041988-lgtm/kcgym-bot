"""
Facebook Graph API integration cho KC GYM Agent
OAuth flow để lấy Page Access Token cho cả 2 page
"""
import os
import requests
from pathlib import Path
from dotenv import load_dotenv, set_key

GRAPH_API    = "https://graph.facebook.com/v21.0"
REDIRECT_URI = "https://crock-tassel-elective.ngrok-free.dev/facebook/callback"
ENV_FILE     = str(Path(__file__).parent / ".env")
SCOPES       = "pages_manage_posts,pages_read_engagement,pages_show_list,pages_read_user_content"


def get_auth_url() -> str:
    app_id = os.getenv("FACEBOOK_APP_ID", "")
    return (
        f"https://www.facebook.com/dialog/oauth"
        f"?client_id={app_id}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&scope={SCOPES}"
        f"&response_type=code"
    )


def exchange_code(code: str) -> dict:
    """Đổi auth code lấy short-lived user token"""
    app_id     = os.getenv("FACEBOOK_APP_ID", "")
    app_secret = os.getenv("FACEBOOK_APP_SECRET", "")
    r = requests.get(
        f"{GRAPH_API}/oauth/access_token",
        params={
            "client_id": app_id,
            "client_secret": app_secret,
            "redirect_uri": REDIRECT_URI,
            "code": code,
        },
        timeout=15
    )
    if r.status_code != 200:
        raise Exception(f"Facebook token error: {r.status_code} — {r.text[:300]}")
    return r.json()


def get_long_lived_token(short_token: str) -> str:
    """Đổi short-lived token lấy long-lived token (60 ngày)"""
    app_id     = os.getenv("FACEBOOK_APP_ID", "")
    app_secret = os.getenv("FACEBOOK_APP_SECRET", "")
    r = requests.get(
        f"{GRAPH_API}/oauth/access_token",
        params={
            "grant_type": "fb_exchange_token",
            "client_id": app_id,
            "client_secret": app_secret,
            "fb_exchange_token": short_token,
        },
        timeout=15
    )
    if r.status_code != 200:
        raise Exception(f"Long-lived token error: {r.text[:200]}")
    return r.json()["access_token"]


def get_page_tokens(user_token: str) -> list:
    """Lấy danh sách Page + token từ /me/accounts"""
    r = requests.get(
        f"{GRAPH_API}/me/accounts",
        params={"access_token": user_token, "fields": "id,name,access_token,category"},
        timeout=15
    )
    if r.status_code != 200:
        raise Exception(f"Accounts error: {r.text[:200]}")
    return r.json().get("data", [])


def save_pages(pages: list):
    """Lưu page tokens vào .env — page đầu tiên là default"""
    load_dotenv(ENV_FILE)
    if pages:
        # Save first page as default
        set_key(ENV_FILE, "FACEBOOK_PAGE_TOKEN", pages[0]["access_token"])
        set_key(ENV_FILE, "FACEBOOK_PAGE_ID", pages[0]["id"])
        # Save all pages as JSON string
        import json
        pages_json = json.dumps([{"id": p["id"], "name": p["name"], "token": p["access_token"]} for p in pages])
        set_key(ENV_FILE, "FACEBOOK_PAGES", pages_json)
    load_dotenv(ENV_FILE, override=True)


def list_pages() -> str:
    """Liệt kê các page đã kết nối"""
    import json
    pages_raw = os.getenv("FACEBOOK_PAGES", "")
    if not pages_raw:
        return "Chưa kết nối Facebook Page nào."
    try:
        pages = json.loads(pages_raw)
        lines = [f"• {p['name']} (ID: {p['id']})" for p in pages]
        return "Pages đã kết nối:\n" + "\n".join(lines)
    except Exception:
        return "Lỗi đọc pages."


def post_to_page(message: str, page_name: str = None, image_url: str = None) -> str:
    """Đăng bài lên page (theo tên hoặc page mặc định)"""
    import json
    pages_raw = os.getenv("FACEBOOK_PAGES", "")
    token = None
    page_id = None

    if pages_raw and page_name:
        try:
            pages = json.loads(pages_raw)
            for p in pages:
                if page_name.lower() in p["name"].lower():
                    token = p["token"]
                    page_id = p["id"]
                    break
        except Exception:
            pass

    if not token:
        token = os.getenv("FACEBOOK_PAGE_TOKEN", "")
        page_id = os.getenv("FACEBOOK_PAGE_ID", "")

    if not token or not page_id:
        return "⚠️ Chưa có Facebook token. Anh vào 127.0.0.1:5678/facebook/connect để kết nối."

    url = f"{GRAPH_API}/{page_id}/feed"
    data = {"message": message, "access_token": token}
    if image_url:
        data["link"] = image_url

    r = requests.post(url, data=data, timeout=15)
    if r.status_code == 200:
        return f"✅ Đã đăng lên Facebook! Post ID: {r.json().get('id', '')}"
    else:
        return f"❌ Facebook lỗi: {r.text[:200]}\n\n📋 Nội dung:\n{message}"
