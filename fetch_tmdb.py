"""Lấy poster, mô tả Việt/Anh, năm, thời lượng, điểm từ TMDB và lưu vào SQLite.

Cần khóa API: đặt biến môi trường TMDB_API_KEY hoặc ghi vào file tmdb_key.txt.
Chạy lại được nhiều lần: phim đã lấy trong 180 ngày qua sẽ được bỏ qua.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta

import pandas as pd

import database
from config import ML_DIR, ROOT

API = "https://api.themoviedb.org/3/movie/"


def read_key():
    key_file = ROOT / "tmdb_key.txt"
    key = os.environ.get("TMDB_API_KEY") or (
        key_file.read_text(encoding="utf-8-sig") if key_file.exists() else "")
    if not key.strip():
        raise SystemExit("Chưa có khóa TMDB. Xem README.md.")
    return key.strip()


def get_json(tmdb_id, language, key):
    params, headers = {"language": language}, {"Accept": "application/json"}
    if len(key) > 40:  # "API Read Access Token"
        headers["Authorization"] = f"Bearer {key}"
    else:              # "API Key" 32 ký tự
        params["api_key"] = key
    request = urllib.request.Request(f"{API}{tmdb_id}?{urllib.parse.urlencode(params)}",
                                     headers=headers)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            if error.code != 429 and error.code < 500 or attempt == 3:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
        time.sleep(2 ** attempt)


def fetch_movie(tmdb_id, key):
    record = {"tmdb_id": tmdb_id, "fetched_at": date.today().isoformat()}
    vi = get_json(tmdb_id, "vi-VN", key)
    if vi is None:  # TMDB không còn phim này
        return record
    en = get_json(tmdb_id, "en-US", key) or {}
    year = (vi.get("release_date") or "")[:4]
    record.update(
        title_vi=vi.get("title"), overview_vi=vi.get("overview"), overview_en=en.get("overview"),
        poster_path=vi.get("poster_path") or en.get("poster_path"),
        release_year=int(year) if year.isdigit() else None,
        runtime=vi.get("runtime") or None,
        vote_average=vi.get("vote_average") if vi.get("vote_count") else None,
        vote_count=vi.get("vote_count"))
    return record


def main():
    key = read_key()
    links = pd.read_csv(ML_DIR / "links.csv").dropna(subset=["tmdbId"])
    cached = database.load_tmdb()
    limit = (date.today() - timedelta(days=180)).isoformat()
    fresh = set(cached.loc[cached["fetched_at"] >= limit, "tmdb_id"])
    todo = [int(i) for i in links["tmdbId"].unique() if int(i) not in fresh]
    print(f"Cần lấy {len(todo)} phim.")
    if not todo:
        return
    # Thử một phim trước để báo lỗi sớm nếu khóa sai hoặc mất mạng
    try:
        database.save_tmdb(fetch_movie(todo[0], key))
    except urllib.error.HTTPError as error:
        raise SystemExit(f"TMDB từ chối (mã {error.code}). Kiểm tra lại khóa API.")

    failed = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [pool.submit(fetch_movie, i, key) for i in todo[1:]]
        for done, job in enumerate(as_completed(jobs), start=2):
            try:
                database.save_tmdb(job.result())
            except Exception:
                failed += 1  # không in lỗi để tránh lộ khóa trong URL
            if done % 500 == 0:
                print(f"  {done}/{len(todo)}")
    print(f"Xong. Lỗi: {failed} phim (chạy lại để lấy tiếp).")


if __name__ == "__main__":
    main()
