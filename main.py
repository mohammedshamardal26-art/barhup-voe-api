import time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import httpx
import re

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

CACHE_SECONDS = int(3.5 * 3600)  # 3.5 ساعة
cache = {}  # هنخزن هنا: { "file_code": {"url": "...", "exp": 123456} }


def extract_stream_url(file_code: str) -> str:
    url = f"https://voe.sx/e/{file_code}"
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = httpx.get(url, headers=headers, follow_redirects=True, timeout=20)
    html = resp.text

    match = re.search(r'https?://[^\s"\'<>\\]+\.(?:m3u8|mp4)[^\s"\'<>\\]*', html)
    if match:
        return match.group(0).replace("\\/", "/")
    return ""


@app.get("/ping")
def ping():
    return {"status": "alive"}


@app.get("/stream/{file_code}")
def get_stream(file_code: str):
    now = time.time()
    item = cache.get(file_code)

    # لو الرابط موجود في الرام ولسه مدته مخلصتش رجعه على طول
    if item and item["exp"] > now:
        return {"file_code": file_code, "stream_url": item["url"], "cached": True}

    # غير كده هات رابط جديد وخزنه 3.5 ساعة
    new_url = extract_stream_url(file_code)
    if new_url:
        cache[file_code] = {"url": new_url, "exp": now + CACHE_SECONDS}

    return {"file_code": file_code, "stream_url": new_url, "cached": False}
