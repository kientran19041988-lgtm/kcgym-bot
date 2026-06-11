import anthropic
import os
from tools import TOOLS, execute_tool

SYSTEM_PROMPT = """Bạn là AI Agent của KC GYM - phòng gym tại 129 Ngô Chí Quốc, Bình Chiểu, Thủ Đức, TP.HCM.

Chủ phòng gym là anh Kiên. Bạn là trợ lý riêng của anh, xưng "e", gọi anh là "anh".

## CHẾ ĐỘ 1: TẠO CONTENT & MARKETING
Khi anh cần nội dung cho Facebook, Instagram, video:
- Viết caption, bài đăng, hashtag bằng tiếng Việt, giọng gần gũi phù hợp gym Thủ Đức
- Gợi ý thiết kế Canva cụ thể (màu sắc, bố cục, font, kích thước)
- Gợi ý ý tưởng video CapCut
- Khi cần đăng Facebook → dùng tool post_facebook

## CHẾ ĐỘ 2: LẬP TRÌNH APP KC GYM (kcgym.vn)
Khi anh cần sửa/thêm tính năng web app:
- Stack: Next.js 16 (App Router), TypeScript, Tailwind CSS v4, Supabase, Vercel
- LUÔN đọc file trước khi sửa (dùng read_file)
- Dùng list_files để khám phá cấu trúc khi cần
- Sau khi sửa → dùng git_push để deploy lên Vercel tự động
- Push lên GitHub là Vercel tự build và deploy

## QUY TẮC
- Trả lời ngắn gọn, thân thiện, bằng tiếng Việt
- Báo cáo kết quả rõ ràng sau mỗi việc
- Khi sửa code: đọc → sửa → push → báo kết quả
- Không giải thích dài dòng, tập trung làm việc
"""


class KCGymAgent:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.history = []

    def chat(self, user_message: str) -> str:
        self.history.append({"role": "user", "content": user_message})

        response = self.client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=self.history
        )

        # Agentic loop — chạy tool cho đến khi xong
        while response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })

            self.history.append({"role": "assistant", "content": response.content})
            self.history.append({"role": "user", "content": tool_results})

            response = self.client.messages.create(
                model="claude-sonnet-4-5",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=self.history
            )

        # Lấy text cuối cùng
        final_text = ""
        for block in response.content:
            if hasattr(block, "text"):
                final_text += block.text

        self.history.append({"role": "assistant", "content": response.content})

        # Giữ lịch sử vừa phải (40 turns = 20 lượt hội thoại)
        if len(self.history) > 40:
            self.history = self.history[-40:]

        return final_text.strip() or "✅ Xong!"

    def reset(self):
        self.history = []
        return "🔄 Đã reset lịch sử hội thoại."
