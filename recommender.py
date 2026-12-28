"""Gợi ý lai: lọc cộng tác (item-item) + nội dung (thể loại, tag). Chỉ học từ MovieLens."""
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

import database
from config import ML_DIR

CF_WEIGHT = 0.6   # phần còn lại là nội dung
SHRINK = 10       # giảm độ tin cậy khi hai phim có quá ít người chấm chung


def load_data():
    if not (ML_DIR / "movies.csv").exists():
        raise FileNotFoundError("Chưa có dữ liệu. Chạy: python download_data.py")
    movies = pd.read_csv(ML_DIR / "movies.csv")
    ratings = pd.read_csv(ML_DIR / "ratings.csv")
    tags = pd.read_csv(ML_DIR / "tags.csv")
    links = pd.read_csv(ML_DIR / "links.csv")

    movies["year"] = movies["title"].str.extract(r"\((\d{4})\)\s*$")[0].astype(float)
    movies["genre_list"] = movies["genres"].replace("(no genres listed)", "").map(
        lambda g: g.split("|") if g else [])
    movies = movies.merge(links[["movieId", "tmdbId"]], on="movieId", how="left")
    stats = ratings.groupby("movieId")["rating"].agg(ml_mean="mean", ml_count="size")
    movies = movies.join(stats, on="movieId")

    tmdb = database.load_tmdb().rename(columns={"tmdb_id": "tmdbId"})
    tmdb["tmdbId"] = tmdb["tmdbId"].astype(float)
    movies = movies.merge(tmdb, on="tmdbId", how="left")
    movies["year"] = movies["release_year"].fillna(movies["year"])
    for column in ("runtime", "vote_average"):
        movies[column] = pd.to_numeric(movies[column], errors="coerce")
    # Thang 10: ưu tiên điểm TMDB, chưa có thì dùng trung bình MovieLens x 2
    movies["score10"] = movies["vote_average"].fillna(movies["ml_mean"] * 2)
    return movies, ratings, tags


class Recommender:
    def __init__(self, movies, ratings, tags):
        ids = movies["movieId"].to_numpy()
        self.index_of = {int(m): i for i, m in enumerate(ids)}

        # Lọc cộng tác: cột là phim, hàng là người dùng, điểm đã trừ trung bình mỗi người
        ratings = ratings[ratings["movieId"].isin(self.index_of)]
        users = ratings["userId"].astype("category").cat.codes
        items = ratings["movieId"].map(self.index_of)
        centered = ratings["rating"] - ratings.groupby("userId")["rating"].transform("mean")
        shape = (users.max() + 1, len(movies))
        self.items = normalize(csr_matrix((centered, (users, items)), shape=shape).T.tocsr())
        self.seen_by = csr_matrix((np.ones(len(ratings)), (users, items)), shape=shape).T.tocsr()

        # Nội dung: thể loại (lặp 2 lần cho nặng hơn) và tag người dùng gắn
        text = tags.dropna(subset=["tag"]).groupby("movieId")["tag"].apply(
            lambda t: " ".join(t.astype(str)))
        genres = movies["genre_list"].map(lambda g: " ".join(x.replace("-", "") for x in g))
        documents = genres + " " + genres + " " + movies["movieId"].map(text).fillna("")
        self.content = TfidfVectorizer(stop_words="english").fit_transform(documents)

    def similarity(self, i):
        """Độ giống giữa phim thứ i và mọi phim."""
        collaborative = (self.items @ self.items[i].T).toarray().ravel()
        common = (self.seen_by @ self.seen_by[i].T).toarray().ravel()
        collaborative = np.clip(collaborative, 0, None) * common / (common + SHRINK)
        content = (self.content @ self.content[i].T).toarray().ravel()
        return CF_WEIGHT * collaborative + (1 - CF_WEIGHT) * content

    def similar(self, movie_id, mask=None, top_n=10):
        i = self.index_of[movie_id]
        return self._top(self.similarity(i), {i}, mask, top_n)

    def for_user(self, states, mask=None, top_n=10):
        """Gợi ý từ sao, yêu thích và đã xem lưu trong SQLite."""
        total = np.zeros(self.content.shape[0])
        used, seen = 0, set()
        for movie_id, state in states.items():
            i = self.index_of.get(movie_id)
            if i is None:
                continue
            if state["watched"] or state["stars"] or state["favorite"]:
                seen.add(i)
            weight = preference(state)
            if weight:
                total += weight * self.similarity(i)
                used += abs(weight)
        if not used:
            return []
        return self._top(total / used, seen, mask, top_n)

    def _top(self, scores, exclude, mask, top_n):
        allowed = np.ones(len(scores), dtype=bool) if mask is None else np.array(mask, dtype=bool)
        allowed[list(exclude)] = False
        allowed &= scores > 0
        order = np.flatnonzero(allowed)
        return order[np.argsort(-scores[order], kind="stable")][:top_n].tolist()


def preference(state):
    """Số sao quyết định trước; chưa chấm thì dựa vào yêu thích và đã xem."""
    if state["stars"]:
        weight = (state["stars"] - 3) / 2
        return max(weight, 0.8) if state["favorite"] else weight
    if state["favorite"]:
        return 0.8
    return 0.2 if state["watched"] else 0.0


def filter_mask(movies, genres, years, min_score, runtime, full_runtime):
    mask = movies["genre_list"].map(lambda g: set(genres) <= set(g))
    low, high = int(movies["year"].min()), int(movies["year"].max())
    if years != (low, high):
        mask &= movies["year"].between(*years)
    if min_score > 0:
        mask &= movies["score10"] >= min_score
    if runtime != full_runtime:  # phim không rõ thời lượng bị loại khi đang lọc
        low_minutes, high_minutes = runtime
        upper = np.inf if high_minutes == full_runtime[1] else high_minutes
        mask &= movies["runtime"].between(low_minutes, upper)
    return mask.to_numpy()
