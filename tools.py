import subprocess
import os
from pathlib import Path

KCGYM_PATH = "/Volumes/ssd1/file app KC GYM.không xoá/kcgym"
GH_TOKEN_FILE = os.path.expanduser("~/.kcgym/gh_token.txt")

# ─── Tool definitions cho Claude ───────────────────────────────────────────

TOOLS = [
    {
        "name": "read_file",
        "description": "Đọc nội dung một file trong project KC GYM",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Đường dẫn file relative từ root, vd: app/api/members/route.ts"
                }
            },
            "required": ["path"]
        }
    },
    {
        "name": "write_file",
        "description": "Tạo hoặc ghi đè toàn bộ nội dung file trong project KC GYM",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Đường dẫn file relative từ root"
                },
                "content": {
                    "type": "string",
                    "description": "Nội dung mới của file"
                }
            },
            "required": ["path", "content"]
        }
    },
    {
        "name": "list_files",
        "description": "Liệt kê files trong một thư mục của project KC GYM",
        "input_schema": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": "Thư mục cần liệt kê, vd: app/api hoặc components. Dùng '.' để xem root"
                }
            },
            "required": ["directory"]
        }
    },
    {
        "name": "run_command",
        "description": "Chạy lệnh shell trong project KC GYM (git status, git diff, npm run build, v.v.)",
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "Lệnh cần chạy"
                }
            },
            "required": ["command"]
        }
    },
    {
        "name": "git_push",
        "description": "Push code KC GYM lên GitHub và tự động deploy Vercel",
        "input_schema": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "Commit message mô tả thay đổi"
                }
            },
            "required": ["message"]
        }
    },
    {
        "name": "post_facebook",
        "description": "Đăng bài lên Facebook Page KC GYM",
        "input_schema": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "Nội dung bài đăng"
                },
                "image_url": {
                    "type": "string",
                    "description": "URL ảnh đính kèm (không bắt buộc)"
                }
            },
            "required": ["message"]
        }
    },
    {
        "name": "canva_create_design",
        "description": "Tạo design mới trên Canva (poster, facebook_post, instagram_post, story, flyer, v.v.)",
        "input_schema": {
            "type": "object",
            "properties": {
                "design_type": {
                    "type": "string",
                    "description": "Loại design: POSTER, PRESENTATION, INSTAGRAM_POST, FACEBOOK_POST, FLYER, INFOGRAPHIC, v.v."
                },
                "title": {
                    "type": "string",
                    "description": "Tên design"
                }
            },
            "required": ["design_type", "title"]
        }
    },
    {
        "name": "canva_list_designs",
        "description": "Liệt kê các design đã có trong tài khoản Canva",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
]

# ─── Tool executor ──────────────────────────────────────────────────────────

def execute_tool(name: str, inputs: dict) -> str:
    try:
        if name == "read_file":
            return _read_file(inputs["path"])
        elif name == "write_file":
            return _write_file(inputs["path"], inputs["content"])
        elif name == "list_files":
            return _list_files(inputs["directory"])
        elif name == "run_command":
            return _run_command(inputs["command"])
        elif name == "git_push":
            return _git_push(inputs["message"])
        elif name == "post_facebook":
            return _post_facebook(inputs["message"], inputs.get("image_url"))
        elif name == "canva_create_design":
            return _canva_create(inputs["design_type"], inputs.get("title", "KC GYM Design"))
        elif name == "canva_list_designs":
            return _canva_list()
        else:
            return f"❌ Tool không tồn tại: {name}"
    except Exception as e:
        return f"❌ Lỗi khi chạy tool {name}: {str(e)}"


def _read_file(path: str) -> str:
    file_path = Path(KCGYM_PATH) / path
    if not file_path.exists():
        return f"❌ File không tồn tại: {path}"
    content = file_path.read_text(encoding="utf-8", errors="replace")
    if len(content) > 6000:
        content = content[:6000] + "\n\n... [file bị cắt bớt]"
    return content


def _write_file(path: str, content: str) -> str:
    file_path = Path(KCGYM_PATH) / path
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")
    return f"✅ Đã lưu file: {path}"


def _list_files(directory: str) -> str:
    dir_path = Path(KCGYM_PATH) / directory
    if not dir_path.exists():
        return f"❌ Thư mục không tồn tại: {directory}"
    IGNORE = {"node_modules", ".next", ".git", "__pycache__", ".DS_Store"}
    files = []
    for f in sorted(dir_path.rglob("*")):
        if f.is_file() and not any(ig in f.parts for ig in IGNORE) and not f.name.startswith("._"):
            files.append(str(f.relative_to(Path(KCGYM_PATH))))
    if not files:
        return "Thư mục rỗng."
    return "\n".join(files[:80])


def _run_command(command: str) -> str:
    if "git" in command:
        subprocess.run(
            f"find '{KCGYM_PATH}' -name '._*' -type f -delete",
            shell=True, capture_output=True
        )
    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True,
        cwd=KCGYM_PATH,
        timeout=60
    )
    output = (result.stdout + result.stderr).strip()
    return output[:3000] if output else "✅ Lệnh chạy xong"


def _git_push(message: str) -> str:
    try:
        token = Path(GH_TOKEN_FILE).read_text().strip()
    except Exception:
        return "❌ Không đọc được GitHub token từ ~/.kcgym/gh_token.txt"

    subprocess.run(
        f"find '{KCGYM_PATH}' -name '._*' -type f -delete",
        shell=True, capture_output=True
    )

    steps = [
        f"git -C '{KCGYM_PATH}' add -A",
        f'git -C \'{KCGYM_PATH}\' -c user.email=kientran19041988@gmail.com -c user.name=kientran19041988-lgtm commit -m "{message}"',
        f"git -C '{KCGYM_PATH}' push 'https://kientran19041988-lgtm:{token}@github.com/kientran19041988-lgtm/kcgym.git' main"
    ]

    output = []
    for step in steps:
        r = subprocess.run(step, shell=True, capture_output=True, text=True, timeout=60)
        out = (r.stdout + r.stderr).strip()
        if out:
            output.append(out)

    return "\n".join(output) or "✅ Push thành công!"


def _post_facebook(message: str, image_url: str = None) -> str:
    import requests
    token = os.getenv("FACEBOOK_PAGE_TOKEN", "")
    page_id = os.getenv("FACEBOOK_PAGE_ID", "")

    if not token or not page_id:
        return (
            "⚠️ Chưa có Facebook token.\n\n"
            "📋 Nội dung để anh đăng tay:\n\n"
            f"{message}"
        )

    url = f"https://graph.facebook.com/{page_id}/feed"
    data = {"message": message, "access_token": token}
    if image_url:
        data["link"] = image_url

    r = requests.post(url, data=data, timeout=15)
    if r.status_code == 200:
        return f"✅ Đã đăng lên Facebook! Post ID: {r.json().get('id', '')}"
    else:
        return f"❌ Facebook lỗi: {r.text}\n\n📋 Nội dung:\n{message}"


def _canva_create(design_type: str, title: str) -> str:
    from canva_api import create_design
    return create_design(design_type, title)


def _canva_list() -> str:
    from canva_api import list_designs
    return list_designs()
