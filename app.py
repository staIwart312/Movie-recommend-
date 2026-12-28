"""Chạy:  streamlit run app.py"""
import streamlit as st

import database
from recommender import Recommender, filter_mask, load_data

POSTER = "https://image.tmdb.org/t/p/w342"
FULL_RUNTIME = (0, 240)

st.set_page_config(page_title="Gợi ý phim", page_icon="🎬", layout="wide")


@st.cache_resource(show_spinner="Đang nạp dữ liệu ...")
def get_engine():
    movies, ratings, tags = load_data()
    return movies, Recommender(movies, ratings, tags)


try:
    movies, engine = get_engine()
except FileNotFoundError as error:
    st.error(str(error))
    st.stop()


def text(value):
    return value if isinstance(value, str) else ""


def save(movie_id, field, key):
    database.set_state(movie_id, field, st.session_state[key])


def card(i, states, tab):
    m = movies.iloc[i]
    movie_id = int(m["movieId"])
    state = states.get(movie_id, {"favorite": False, "watched": False, "stars": None})
    with st.container(border=True):
        if text(m["poster_path"]):
            st.image(POSTER + m["poster_path"], width=180)
        st.markdown(f"**{m['title']}**")
        if text(m["title_vi"]) and m["title_vi"] not in m["title"]:
            st.caption(m["title_vi"])
        details = []
        if m["year"] == m["year"]:  # khác NaN
            details.append(str(int(m["year"])))
        if m["runtime"] == m["runtime"]:
            details.append(f"{int(m['runtime'])} phút")
        if m["score10"] == m["score10"]:
            source = "TMDB" if m["vote_average"] == m["vote_average"] else "MovieLens"
            details.append(f"⭐ {m['score10']:.1f}/10 ({source})")
        st.caption(" · ".join(details))
        st.caption(", ".join(m["genre_list"]))
        with st.expander("Mô tả"):
            st.write(text(m["overview_vi"]) or "Chưa có mô tả tiếng Việt.")
            st.write(text(m["overview_en"]) or "No English overview.")

        for field, label in (("favorite", "❤ Yêu thích"), ("watched", "✔ Đã xem")):
            key = f"{tab}-{field}-{movie_id}"
            st.session_state[key] = state[field]
            st.checkbox(label, key=key, on_change=save, args=(movie_id, field, key))
        key = f"{tab}-stars-{movie_id}"
        st.session_state[key] = state["stars"]
        st.selectbox("Đánh giá", [None, 1, 2, 3, 4, 5], key=key, on_change=save,
                     args=(movie_id, "stars", key),
                     format_func=lambda s: "Chưa chấm" if s is None else "★" * s)


def grid(indices, states, tab):
    if not indices:
        st.info("Không có phim phù hợp. Hãy nới bộ lọc hoặc đánh giá thêm phim.")
        return
    for start in range(0, len(indices), 5):
        for column, i in zip(st.columns(5), indices[start:start + 5]):
            with column:
                card(i, states, tab)


with st.sidebar:
    st.header("Bộ lọc")
    all_genres = sorted({g for genres in movies["genre_list"] for g in genres})
    genres = st.multiselect("Thể loại (phải có đủ)", all_genres)
    bounds = (int(movies["year"].min()), int(movies["year"].max()))
    years = st.slider("Năm phát hành", *bounds, bounds)
    min_score = st.slider("Điểm tối thiểu (thang 10)", 0.0, 10.0, 0.0, 0.5)
    has_runtime = movies["runtime"].notna().any()
    runtime = st.slider("Thời lượng (phút, 240 = trở lên)", *FULL_RUNTIME, FULL_RUNTIME, 10,
                        disabled=not has_runtime)
    if not has_runtime:
        st.caption("Chạy fetch_tmdb.py để lọc theo thời lượng và xem poster.")
    with st.expander("Nguồn dữ liệu"):
        st.write("This product uses the TMDB API but is not endorsed or certified by TMDB.")
        st.write("Ratings and tags: MovieLens (GroupLens, University of Minnesota).")

mask = filter_mask(movies, genres, years, min_score, runtime, FULL_RUNTIME)
states = database.get_states()

st.title("🎬 Gợi ý phim")
similar_tab, personal_tab, library_tab = st.tabs(["Phim tương tự", "Dành cho bạn", "Thư viện của tôi"])

with similar_tab:
    chosen = st.selectbox("Bạn thích phim nào? (gõ để tìm)", range(len(movies)), index=None,
                          format_func=lambda i: movies.at[i, "title"],
                          placeholder="Ví dụ: Toy Story")
    if chosen is not None:
        card(chosen, states, "chosen")
        st.subheader("10 phim giống vậy")
        grid(engine.similar(int(movies.at[chosen, "movieId"]), mask), states, "similar")

with personal_tab:
    picks = engine.for_user(states, mask)
    if picks:
        grid(picks, states, "personal")
    else:
        st.info("Chấm sao hoặc đánh dấu yêu thích vài phim để nhận gợi ý.")

with library_tab:
    mine = [engine.index_of[m] for m, s in states.items()
            if m in engine.index_of and (s["favorite"] or s["watched"] or s["stars"])]
    if mine:
        grid(mine[-50:], states, "library")
    else:
        st.info("Thư viện đang trống.")
