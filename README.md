# App gợi ý phim (Streamlit + MovieLens + TMDB + SQLite)

## Chạy
Mở thư mục này bằng VS Code, rồi trong Terminal:

    pip install -r requirements.txt
    python download_data.py
    python fetch_tmdb.py
    streamlit run app.py

Trên macOS/Linux dùng `python3`. F5 cũng chạy được app.

## Khóa TMDB
1. Đăng ký tại https://www.themoviedb.org , vào Settings > API để xin khóa.
2. Tạo file `tmdb_key.txt` cạnh `app.py`, dán khóa vào (không đưa file này lên GitHub).

Bỏ qua `fetch_tmdb.py` app vẫn chạy, nhưng không có poster, mô tả và bộ lọc thời lượng.

## Dữ liệu
- MovieLens ml-latest-small: 9.742 phim, 100.836 lượt chấm, cập nhật 9/2018, chỉ có phim điện ảnh
  (không có phim bộ). Dùng cho mục đích nghiên cứu, học tập; trích dẫn:
  Harper & Konstan (2015), ACM TiiS 5(4). https://doi.org/10.1145/2827872
- TMDB: poster, mô tả, năm, thời lượng, điểm. Miễn phí cho mục đích phi thương mại, cần ghi nguồn
  (thêm logo TMDB vào mục "Nguồn dữ liệu" trước khi công bố app).
- `data/app.db` (SQLite): yêu thích, đã xem, số sao và bộ đệm TMDB.

## Thuật toán
- Phim tương tự = 0,6 x lọc cộng tác (cosine giữa các phim theo điểm đã trừ trung bình người dùng,
  giảm trọng số khi ít người chấm chung) + 0,4 x nội dung (TF-IDF thể loại và tag).
- Dành cho bạn = tổng độ tương tự với các phim bạn đã tương tác, có trọng số theo sao/yêu thích/đã xem.
- Dữ liệu TMDB không tham gia tính gợi ý, chỉ để hiển thị và lọc (điều khoản TMDB giới hạn
  việc dùng cho machine learning).
- Trọng số do tự chọn, chưa đánh giá độ chính xác.
