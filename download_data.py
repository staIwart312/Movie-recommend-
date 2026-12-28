"""Tải MovieLens ml-latest-small (khoảng 1 MB). Chạy một lần."""
import ssl

ssl._create_default_https_context = ssl._create_unverified_context
import urllib.request
import zipfile

from config import DATA_DIR, ML_DIR

URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"

if __name__ == "__main__":
    DATA_DIR.mkdir(exist_ok=True)
    archive = DATA_DIR / "ml-latest-small.zip"
    print("Đang tải MovieLens ...")
    urllib.request.urlretrieve(URL, archive)
    with zipfile.ZipFile(archive) as z:
        z.extractall(DATA_DIR)
    archive.unlink()
    print(f"Xong: {ML_DIR}")
