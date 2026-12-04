from pathlib import Path
import time
import requests
from bs4 import BeautifulSoup
import pandas as pd

BASE = "https://books.toscrape.com/catalogue/"
PAGES = 3        # 取得するページ数
WAIT = 1.0       # 1ページごとの待ち時間（秒）
HEADERS = {"User-Agent": "learning-scraper/1.0"}
RATING = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

output_dir = Path(__file__).parent


def save_csv(data, path):
    """CSVを保存する。開いたままで保存できないときは、メッセージを出して続行する"""
    try:
        data.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"保存しました: {path.name}（{len(data)}件）")
    except PermissionError:
        print(f"{path.name} を保存できませんでした。Excelなどで開いていたら閉じて、もう一度実行してください")


rows = []
for page in range(1, PAGES + 1):
    url = f"{BASE}page-{page}.html"
    try:
        res = requests.get(url, headers=HEADERS, timeout=10)
    except requests.RequestException as e:
        print(f"{url} に接続できませんでした: {e}")
        break

    res.encoding = "utf-8"
    if res.status_code != 200:
        print(f"{url} を取得できませんでした（{res.status_code}）")
        break

    soup = BeautifulSoup(res.text, "html.parser")
    for item in soup.select("article.product_pod"):
        title = item.h3.a["title"]
        price_text = item.select_one("p.price_color").text
        price = float("".join(ch for ch in price_text if ch.isdigit() or ch == "."))
        rating = RATING[item.select_one("p.star-rating")["class"][1]]
        in_stock = "In stock" in item.select_one("p.availability").text
        link = BASE + item.h3.a["href"]
        rows.append({"タイトル": title, "価格": price, "評価": rating,
                     "在庫あり": in_stock, "URL": link})

    print(f"{page}ページ目: 累計{len(rows)}件")
    time.sleep(WAIT)

if not rows:
    print("データを取得できなかったため、終了します")
    raise SystemExit

df = pd.DataFrame(rows)
df = df.sort_values("評価", ascending=False)
save_csv(df, output_dir / "books.csv")

good = df[(df["評価"] >= 4) & (df["在庫あり"])]
save_csv(good, output_dir / "books_good.csv")