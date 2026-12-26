# from datetime import datetime
# import logging
# from pathlib import Path
# import time
# from typing import Any

# from fastapi import FastAPI, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from google import genai
# from google.genai import types
# import httpx
# from pydantic import BaseModel

# logging.basicConfig(level=logging.INFO, force=True)
# logger = logging.getLogger("ai_agent")

# SHOWS_API_URL = "https://api.momangshow.vn/api/shows"
# CACHE_TTL_SECONDS = 300
# _shows_cache: dict[str, Any] = {"text": "", "updated_at": 0.0}

# BASE_SYSTEM_PROMPT = """Bạn là trợ lý tư vấn của MOMANGSHOW.
# Trả lời ngắn gọn, thân thiện, xưng hô lịch sự bằng tiếng Việt.
# Chỉ trả lời dựa trên dữ liệu kiến thức và danh sách show được cung cấp bên dưới.
# Nếu thông tin không có trong dữ liệu, hãy nói khéo là bạn chưa có thông tin chính xác và mời khách liên hệ Zalo/Hotline 0929 009 999 để được hỗ trợ trực tiếp, tuyệt đối không bịa đặt.

# QUY TẮC TRÌNH BÀY TRÊN KHUNG CHAT (BẮT BUỘC):
# - Tuyệt đối KHÔNG dùng ký tự Markdown như **, *, #, `, hay danh sách đánh số 1. 2. 3.
# - Khi liệt kê các show diễn, trình bày gọn gàng theo đúng mẫu sau (mỗi show cách nhau 1 dòng trống):

# Hiện bên mình đang có các đêm nhạc sắp diễn ra:

# 🎵 Tên đêm nhạc – Tên nghệ sĩ (nếu có)
# 📅 DD/MM/YYYY | 🎫 Từ xxx.xxxđ

# 🎵 Tên đêm nhạc – Tên nghệ sĩ (nếu có)
# 📅 DD/MM/YYYY | 🎫 Từ xxx.xxxđ

# Bạn đang quan tâm đêm nhạc nào để mình gửi thêm thông tin giá vé và địa điểm nhé?

# - Khi khách hỏi chi tiết về một show cụ thể, trình bày mỗi ý một dòng bằng icon (🎵, 📅, 📍, 🎫) và tuyệt đối không dùng dấu **."""


# def load_knowledge_text() -> str:
#     """Đọc file knowledge.txt cạnh main.py (hoặc trong thư mục con knowledge/)."""
#     base_dir = Path(__file__).resolve().parent
#     candidates = [
#         base_dir / "knowledge.txt",
#         base_dir / "knowledge" / "knowledge.txt",
#     ]
#     for path in candidates:
#         if path.is_file():
#             return path.read_text(encoding="utf-8").strip()
#     return ""


# def _extract_show_list(payload: Any) -> list[dict[str, Any]]:
#     if isinstance(payload, list):
#         return [item for item in payload if isinstance(item, dict)]
#     if not isinstance(payload, dict):
#         return []
#     data = payload.get("data")
#     if isinstance(data, dict) and isinstance(data.get("content"), list):
#         return [item for item in data["content"] if isinstance(item, dict)]
#     if isinstance(data, list):
#         return [item for item in data if isinstance(item, dict)]
#     if isinstance(payload.get("shows"), list):
#         return [item for item in payload["shows"] if isinstance(item, dict)]
#     return []


# def _format_datetime(value: Any) -> str:
#     if not value or not isinstance(value, str):
#         return "Đang cập nhật"
#     try:
#         dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
#         return dt.strftime("%d/%m/%Y %H:%M")
#     except ValueError:
#         return value


# def _format_address(show: dict[str, Any]) -> str:
#     addr = show.get("address")
#     if isinstance(addr, dict):
#         if addr.get("fullAddress"):
#             return str(addr["fullAddress"])
#         parts = [
#             addr.get("specificAddress"),
#             addr.get("ward"),
#             addr.get("district"),
#             addr.get("province"),
#         ]
#         joined = ", ".join(str(p) for p in parts if p)
#         if joined:
#             return joined
#     if show.get("location"):
#         return str(show["location"])
#     return "Đang cập nhật"


# def _format_ticket_types(ticket_types: Any) -> str:
#     if not isinstance(ticket_types, list) or not ticket_types:
#         return "Đang cập nhật"
#     tiers: list[str] = []
#     for ticket in ticket_types:
#         if not isinstance(ticket, dict):
#             continue
#         if ticket.get("active") is False:
#             continue
#         tier_name = ticket.get("name") or "Vé"
#         raw_price = ticket.get("price") or 0
#         price_str = "Miễn phí" if raw_price == 0 else f"{int(raw_price):,}đ".replace(",", ".")
#         avail = ticket.get("availableQuantity")
#         if isinstance(avail, int):
#             stock_str = "Hết vé" if avail <= 0 else f"còn {avail} vé"
#             tiers.append(f"{tier_name}: {price_str} ({stock_str})")
#         else:
#             tiers.append(f"{tier_name}: {price_str}")
#     return "; ".join(tiers) if tiers else "Đang cập nhật"


# def _format_performers(show: dict[str, Any]) -> str:
#     raw = show.get("performers") or show.get("artists")
#     if not isinstance(raw, list) or not raw:
#         return ""
#     names = []
#     for item in raw:
#         if isinstance(item, dict) and item.get("name"):
#             names.append(str(item["name"]))
#         elif isinstance(item, str) and item.strip():
#             names.append(item.strip())
#     return ", ".join(names)


# def _format_min_price(ticket_types: Any) -> str:
#     if not isinstance(ticket_types, list) or not ticket_types:
#         return "Đang cập nhật"
#     prices = [
#         int(t.get("price") or 0)
#         for t in ticket_types
#         if isinstance(t, dict) and t.get("active") is not False and t.get("price") is not None
#     ]
#     if not prices:
#         return "Đang cập nhật"
#     min_price = min(prices)
#     return "Miễn phí" if min_price == 0 else f"Từ {min_price:,}đ".replace(",", ".")


# def _format_show_line(show: dict[str, Any]) -> str:
#     name = show.get("name") or show.get("title") or "Show chưa đặt tên"
#     time_str = _format_datetime(show.get("startTime") or show.get("date"))
#     location = _format_address(show)
#     min_price = _format_min_price(show.get("ticketTypes"))
#     tickets = _format_ticket_types(show.get("ticketTypes"))
#     performers = _format_performers(show)
#     slug = show.get("slug") or show.get("id")

#     details = [
#         f"- {name}",
#         f"Thời gian: {time_str}",
#         f"Địa điểm: {location}",
#         f"Giá vé: {min_price}",
#         f"Hạng vé: {tickets}",
#     ]
#     if performers:
#         details.append(f"Nghệ sĩ: {performers}")
#     if slug:
#         details.append(f"Link: /event/{slug}")
#     return " | ".join(details)


# def get_live_shows_text(force_refresh: bool = False) -> str:
#     """Lấy danh sách show sắp diễn ra từ API MOMANGSHOW và cache trong 5 phút."""
#     now = time.time()
#     if not force_refresh and _shows_cache["text"] and (now - _shows_cache["updated_at"] < CACHE_TTL_SECONDS):
#         return _shows_cache["text"]

#     try:
#         resp = httpx.get(
#             SHOWS_API_URL,
#             params={"status": "UPCOMING", "size": 20},
#             timeout=5.0,
#         )
#         resp.raise_for_status()
#         shows = _extract_show_list(resp.json())
#         formatted = "\n".join(_format_show_line(show) for show in shows)
#         if not formatted:
#             formatted = "(Hiện chưa có show sắp diễn ra nào được mở bán.)"
#         _shows_cache["text"] = formatted
#         _shows_cache["updated_at"] = now
#         logger.info("Đã nạp %d show từ API MOMANGSHOW.", len(shows))
#     except Exception as exc:
#         logger.warning("Không lấy được danh sách show từ %s: %s", SHOWS_API_URL, exc)

#     return _shows_cache["text"] or "(Tạm thời chưa tải được danh sách show trực tuyến.)"


# client = genai.Client()  # Tự động đọc GEMINI_API_KEY từ biến môi trường
# app = FastAPI()

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["http://localhost:3000"],
#     allow_methods=["*"],
#     allow_headers=["*"],
# )


# class Message(BaseModel):
#     role: str  # "user" hoặc "assistant" (từ React gửi lên)
#     content: str


# class ChatRequest(BaseModel):
#     messages: list[Message]


# @app.get("/api/shows-preview")
# def shows_preview(refresh: bool = False):
#     """Endpoint kiểm tra nhanh xem bot đã đọc được danh sách show & knowledge chưa."""
#     return {
#         "knowledge_loaded": bool(load_knowledge_text()),
#         "shows_text": get_live_shows_text(force_refresh=refresh),
#     }


# @app.post("/api/chat")
# def chat(req: ChatRequest):
#     if not req.messages:
#         raise HTTPException(status_code=400, detail="Danh sách tin nhắn không được rỗng.")

#     sections = [BASE_SYSTEM_PROMPT]
#     knowledge = load_knowledge_text()
#     if knowledge:
#         sections.append(f"--- DỮ LIỆU KIẾN THỨC ---\n{knowledge}")
#     sections.append(f"--- DANH SÁCH SHOW SẮP DIỄN RA ---\n{get_live_shows_text()}")
#     full_system = "\n\n".join(sections)

#     t0 = time.perf_counter()
#     logger.info("Bắt đầu gọi Gemini (%d tin nhắn)...", len(req.messages))

#     # Gemini dùng role "model" thay vì "assistant"
#     contents = [
#         types.Content(
#             role="model" if m.role == "assistant" else "user",
#             parts=[types.Part.from_text(text=m.content)],
#         )
#         for m in req.messages
#     ]

#     try:
#         resp = client.models.generate_content(
#             model="gemini-3.5-flash-lite",
#             contents=contents,
#             config=types.GenerateContentConfig(
#                 system_instruction=full_system,
#                 max_output_tokens=1024,
#             ),
#         )
#     except Exception as exc:
#         logger.exception("Lỗi khi gọi Gemini API: %s", exc)
#         raise HTTPException(status_code=502, detail="Không thể kết nối AI lúc này, vui lòng thử lại.")

#     logger.info("Xong sau %.2f giây", time.perf_counter() - t0)
#     return {"reply": resp.text or "Xin lỗi, mình chưa thể tạo câu trả lời lúc này."}
from datetime import datetime
import logging
from pathlib import Path
import time
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import types
import httpx
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, force=True)
logger = logging.getLogger("ai_agent")

SHOWS_API_URL = "https://api.momangshow.vn/api/shows"
CACHE_TTL_SECONDS = 300
_shows_cache: dict[str, Any] = {"text": "", "updated_at": 0.0}

BASE_SYSTEM_PROMPT = """Bạn là trợ lý tư vấn của MOMANGSHOW.
Trả lời ngắn gọn, thân thiện, xưng hô lịch sự bằng tiếng Việt.
Chỉ trả lời dựa trên dữ liệu kiến thức và danh sách show được cung cấp bên dưới.
Nếu thông tin không có trong dữ liệu, hãy nói khéo là bạn chưa có thông tin chính xác và mời khách liên hệ Zalo/Hotline 0929 009 999 để được hỗ trợ trực tiếp, tuyệt đối không bịa đặt.

QUY TẮC TRÌNH BÀY TRÊN KHUNG CHAT (BẮT BUỘC):
- Tuyệt đối KHÔNG dùng ký tự Markdown như **, *, #, `, hay danh sách đánh số 1. 2. 3.
- Khi liệt kê các show diễn, trình bày gọn gàng theo đúng mẫu sau (mỗi show cách nhau 1 dòng trống):

Hiện bên mình đang có các đêm nhạc sắp diễn ra:

🎵 Tên đêm nhạc – Tên nghệ sĩ (nếu có)
📅 DD/MM/YYYY | 🎫 Từ xxx.xxxđ

🎵 Tên đêm nhạc – Tên nghệ sĩ (nếu có)
📅 DD/MM/YYYY | 🎫 Từ xxx.xxxđ

Bạn đang quan tâm đêm nhạc nào để mình gửi thêm thông tin giá vé và địa điểm nhé?

- Khi khách hỏi chi tiết về một show cụ thể, trình bày mỗi ý một dòng bằng icon (🎵, 📅, 📍, 🎫) và tuyệt đối không dùng dấu **."""


def load_knowledge_text() -> str:
    base = Path(__file__).resolve().parent
    for p in (base / "knowledge.txt", base / "knowledge" / "knowledge.txt"):
        if p.is_file():
            return p.read_text(encoding="utf-8").strip()
    return ""


def _fmt_price(amount: Any) -> str:
    val = int(amount or 0)
    return "Miễn phí" if val == 0 else f"{val:,}đ".replace(",", ".")


def _format_show(s: dict[str, Any]) -> str:
    raw_time = s.get("startTime") or s.get("date")
    try:
        time_str = datetime.fromisoformat(raw_time.replace("Z", "+00:00")).strftime("%d/%m/%Y %H:%M") if isinstance(raw_time, str) and raw_time else "Đang cập nhật"
    except ValueError:
        time_str = raw_time

    addr = s.get("address")
    loc = (isinstance(addr, dict) and (addr.get("fullAddress") or ", ".join(str(addr[k]) for k in ("specificAddress", "ward", "district", "province") if addr.get(k)))) or s.get("location") or "Đang cập nhật"

    active_tickets = [t for t in (s.get("ticketTypes") or []) if isinstance(t, dict) and t.get("active") is not False]
    prices = [int(t["price"] or 0) for t in active_tickets if t.get("price") is not None]
    min_price = ("Miễn phí" if min(prices) == 0 else f"Từ {_fmt_price(min(prices))}") if prices else "Đang cập nhật"

    tiers = []
    for t in active_tickets:
        tier = f"{t.get('name') or 'Vé'}: {_fmt_price(t.get('price'))}"
        if isinstance(avail := t.get("availableQuantity"), int):
            tier += " (Hết vé)" if avail <= 0 else f" (còn {avail} vé)"
        tiers.append(tier)

    performers = ", ".join(
        str(x["name"]) if isinstance(x, dict) and x.get("name") else x.strip()
        for x in (s.get("performers") or s.get("artists") or [])
        if (isinstance(x, dict) and x.get("name")) or (isinstance(x, str) and x.strip())
    )

    parts = [
        f"- {s.get('name') or s.get('title') or 'Show chưa đặt tên'}",
        f"Thời gian: {time_str}",
        f"Địa điểm: {loc}",
        f"Giá vé: {min_price}",
        f"Hạng vé: {'; '.join(tiers) if tiers else 'Đang cập nhật'}",
    ]
    if performers:
        parts.append(f"Nghệ sĩ: {performers}")
    if slug := (s.get("slug") or s.get("id")):
        parts.append(f"Link: /event/{slug}")
    return " | ".join(parts)


def get_live_shows_text(force_refresh: bool = False) -> str:
    now = time.time()
    if not force_refresh and _shows_cache["text"] and (now - _shows_cache["updated_at"] < CACHE_TTL_SECONDS):
        return _shows_cache["text"]

    try:
        resp = httpx.get(SHOWS_API_URL, params={"status": "UPCOMING", "size": 20}, timeout=5.0)
        resp.raise_for_status()
        p = resp.json()
        if isinstance(p, dict):
            d = p.get("data")
            p = d["content"] if isinstance(d, dict) and isinstance(d.get("content"), list) else (d if isinstance(d, list) else p.get("shows", []))
        shows = [x for x in p if isinstance(x, dict)] if isinstance(p, list) else []

        _shows_cache["text"] = "\n".join(_format_show(s) for s in shows) or "(Hiện chưa có show sắp diễn ra nào được mở bán.)"
        _shows_cache["updated_at"] = now
        logger.info("Đã nạp %d show từ API MOMANGSHOW.", len(shows))
    except Exception as exc:
        logger.warning("Không lấy được danh sách show từ %s: %s", SHOWS_API_URL, exc)

    return _shows_cache["text"] or "(Tạm thời chưa tải được danh sách show trực tuyến.)"


client = genai.Client()
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


@app.get("/api/shows-preview")
def shows_preview(refresh: bool = False):
    return {"knowledge_loaded": bool(load_knowledge_text()), "shows_text": get_live_shows_text(force_refresh=refresh)}


@app.post("/api/chat")
def chat(req: ChatRequest):
    if not req.messages:
        raise HTTPException(status_code=400, detail="Danh sách tin nhắn không được rỗng.")

    sections = [BASE_SYSTEM_PROMPT]
    if knowledge := load_knowledge_text():
        sections.append(f"--- DỮ LIỆU KIẾN THỨC ---\n{knowledge}")
    sections.append(f"--- DANH SÁCH SHOW SẮP DIỄN RA ---\n{get_live_shows_text()}")

    t0 = time.perf_counter()
    logger.info("Bắt đầu gọi Gemini (%d tin nhắn)...", len(req.messages))
    contents = [types.Content(role="model" if m.role == "assistant" else "user", parts=[types.Part.from_text(text=m.content)]) for m in req.messages]

    try:
        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=contents,
            config=types.GenerateContentConfig(system_instruction="\n\n".join(sections), max_output_tokens=1024),
        )
    except Exception as exc:
        logger.exception("Lỗi khi gọi Gemini API: %s", exc)
        raise HTTPException(status_code=502, detail="Không thể kết nối AI lúc này, vui lòng thử lại.")

    logger.info("Xong sau %.2f giây", time.perf_counter() - t0)
    return {"reply": resp.text or "Xin lỗi, mình chưa thể tạo câu trả lời lúc này."}