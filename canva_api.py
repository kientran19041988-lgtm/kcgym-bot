"""
Canva Connect API integration cho KC GYM Agent
"""
import os
import hashlib
import requests
import base64
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv, set_key

CANVA_API    = "https://api.canva.com/rest/v1"
CANVA_AUTH   = "https://www.canva.com/api/oauth/authorize"
ENV_FILE     = str(Path(__file__).parent / ".env")
REDIRECT_URI = "http://127.0.0.1:5678/canva/callback"
SCOPES       = "design:content:read design:content:write asset:read asset:write"

_token_cache = {"access_token": None, "expires_at": None}
_pkce_verifier = None  # stored between get_auth_url() and exchange_code()


def _generate_pkce():
    """Generate PKCE code_verifier and code_challenge (S256)"""
    verifier = secrets.token_urlsafe(43)
    digest = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    return verifier, challenge


def get_auth_url() -> str:
    """Tạo URL để anh đăng nhập Canva (có PKCE)"""
    global _pkce_verifier
    client_id = os.getenv("CANVA_CLIENT_ID", "")
    state = secrets.token_urlsafe(16)
    _pkce_verifier, code_challenge = _generate_pkce()
    return (
        f"{CANVA_AUTH}?response_type=code"
        f"&client_id={client_id}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&scope={SCOPES.replace(' ', '%20')}"
        f"&state={state}"
        f"&code_challenge={code_challenge}"
        f"&code_challenge_method=S256"
    )


def exchange_code(code: str) -> dict:
    """Đổi authorization code lấy access token (có PKCE verifier)"""
    global _pkce_verifier
    client_id     = os.getenv("CANVA_CLIENT_ID", "")
    client_secret = os.getenv("CANVA_CLIENT_SECRET", "")
    creds = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()

    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
    }
    if _pkce_verifier:
        data["code_verifier"] = _pkce_verifier

    r = requests.post(
        f"{CANVA_API}/oauth/token",
        headers={"Authorization": f"Basic {creds}",
                 "Content-Type": "application/x-www-form-urlencoded"},
        data=data,
        timeout=15
    )
    if r.status_code != 200:
        raise Exception(f"Canva token error: {r.status_code} — {r.text[:300]}")
    return r.json()


def _refresh_token_fn() -> str:
    """Refresh access token dùng refresh token"""
    client_id     = os.getenv("CANVA_CLIENT_ID", "")
    client_secret = os.getenv("CANVA_CLIENT_SECRET", "")
    refresh_token = os.getenv("CANVA_REFRESH_TOKEN", "")
    if not refresh_token:
        raise Exception("Chưa kết nối Canva. Anh vào localhost:5678/canva/connect để đăng nhập.")

    creds = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    r = requests.post(
        f"{CANVA_API}/oauth/token",
        headers={"Authorization": f"Basic {creds}",
                 "Content-Type": "application/x-www-form-urlencoded"},
        data={"grant_type": "refresh_token", "refresh_token": refresh_token},
        timeout=15
    )
    if r.status_code != 200:
        raise Exception(f"Canva refresh error: {r.status_code} — {r.text[:200]}")
    data = r.json()
    # Lưu token mới
    set_key(ENV_FILE, "CANVA_ACCESS_TOKEN",  data["access_token"])
    set_key(ENV_FILE, "CANVA_REFRESH_TOKEN", data.get("refresh_token", refresh_token))
    load_dotenv(ENV_FILE, override=True)
    return data["access_token"]


def _get_token() -> str:
    now = datetime.utcnow()
    if _token_cache["access_token"] and _token_cache["expires_at"] and now < _token_cache["expires_at"]:
        return _token_cache["access_token"]

    # Dùng saved access token trước
    saved = os.getenv("CANVA_ACCESS_TOKEN", "")
    if saved:
        _token_cache["access_token"] = saved
        _token_cache["expires_at"] = now + timedelta(hours=1)
        return saved

    # Refresh nếu có refresh token
    token = _refresh_token_fn()
    _token_cache["access_token"] = token
    _token_cache["expires_at"] = now + timedelta(hours=1)
    return token


def _headers() -> dict:
    return {"Authorization": f"Bearer {_get_token()}", "Content-Type": "application/json"}


def list_designs(limit: int = 10) -> str:
    """Liệt kê designs trong Canva"""
    r = requests.get(f"{CANVA_API}/designs?limit={limit}", headers=_headers(), timeout=15)
    if r.status_code != 200:
        return f"❌ Lỗi: {r.status_code} — {r.text[:200]}"
    items = r.json().get("items", [])
    if not items:
        return "Chưa có design nào."
    lines = []
    for d in items:
        lines.append(f"• [{d.get('title','Không tên')}] — ID: {d['id']} — {d.get('urls',{}).get('edit_url','')}")
    return "\n".join(lines)


def create_design(design_type: str, title: str = "KC GYM Design") -> str:
    """Tạo design mới (blank)"""
    body = {"design_type": {"type": design_type}, "title": title}
    r = requests.post(f"{CANVA_API}/designs", headers=_headers(), json=body, timeout=15)
    if r.status_code not in (200, 201):
        return f"❌ Lỗi tạo design: {r.status_code} — {r.text[:300]}"
    d = r.json().get("design", {})
    edit_url = d.get("urls", {}).get("edit_url", "")
    return f"✅ Tạo xong!\n🔗 Mở Canva: {edit_url}\n📋 ID: {d.get('id','')}"


def export_design(design_id: str, fmt: str = "png") -> str:
    """Xuất design ra file"""
    body = {"design_id": design_id, "format": fmt}
    r = requests.post(f"{CANVA_API}/exports", headers=_headers(), json=body, timeout=30)
    if r.status_code not in (200, 201):
        return f"❌ Lỗi export: {r.status_code} — {r.text[:300]}"
    data = r.json()
    job_id = data.get("job", {}).get("id", "")
    return f"✅ Đang xuất file (job: {job_id}). Canva sẽ gửi link tải về."


def get_design_url(design_id: str) -> str:
    """Lấy link edit của design"""
    r = requests.get(f"{CANVA_API}/designs/{design_id}", headers=_headers(), timeout=15)
    if r.status_code != 200:
        return f"❌ Không tìm thấy design: {r.text[:200]}"
    d = r.json().get("design", {})
    return d.get("urls", {}).get("edit_url", "Không có link")


def test_connection() -> str:
    """Test kết nối Canva API"""
    try:
        token = _get_token()
        return f"✅ Canva API kết nối thành công! Token: {token[:20]}..."
    except Exception as e:
        return f"❌ Canva API lỗi: {e}"
