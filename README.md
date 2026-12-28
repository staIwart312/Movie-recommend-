# Film recommendation (Streamlit + MovieLens + TMDB + SQLite)

+ Running process
Open with VScode, then in terminal: 
    pip install -r requirements.txt
    python download_data.py
    python fetch_tmdb.py
    streamlit run app.py

In macOS/Linux use `python3`. or you can just F5 app.
+ Key TMDB
1. Sign at https://www.themoviedb.org , go to Settings > API to get key.
2. Create file `tmdb_key.txt` next to `app.py`, Ctrl C + Ctrl V the key (but dont post it in GitHub tbh).

U can leave `fetch_tmdb.py` and app still running, but it wont have poster, description and the filter stuff.

+ Database
- MovieLens ml-latest-small: 9.742 films, 100.836 rating count, update 9/2018, only feature films (will continue to update data)
  (No TV series). Use for learning and studying 
  Harper & Konstan (2015), ACM TiiS 5(4). https://doi.org/10.1145/2827872
- TMDB: poster, describe, years, times, points. Free for educated
- `data/app.db` (SQLite): fav movies, watched, stars rating.

Algorithm
- Similar movies = 0.6 × collaborative filtering (cosine similarity between movies based on user-mean-centered ratings, with down-weighting for cases with few common raters) + 0.4 × content-based filtering (TF-IDF of genres and tags).
- Recommended for you = the sum of similarity scores relative to movies you have interacted with, weighted by your ratings (stars), favorites, or view history.
- TMDB data is not used for recommendation calculations; it is used solely for display and filtering purposes (as TMDB’s terms of service restrict its use for machine learning).
- The weights were chosen empirically; their accuracy has not yet been evaluated.
