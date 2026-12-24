#!/usr/bin/env python3
"""書き直しの前後で、数字・日付・金額・固有名詞が一致するかを確かめる。

使い方:
  python3 check_facts.py 前.md 後.md              # 消えた・増えたものを出す
  python3 check_facts.py 前.md 後.md --names 名前.txt   # 固有名詞を足す（1行1語）
  python3 check_facts.py 前.html 後.html          # HTML は読む前にタグを外す

終了コード: 差が無ければ 0、あれば 1。
数字は「数値＋単位」の組（例: 12万円、10/5、66%、18.5時間）で数える。
文字の並びで拾うので、意味の確認は人が行う。差が出たら、わざと変えたのか、消してしまったのかを見る。
"""
import argparse
import collections
import html
import re
import sys

UNITS = (
    "万円|億円|円|ドル|%|％|件|社|人|名|週|日|時間|分|秒|か月|ヶ月|月|年|通|本|枚|倍|回|問|"
    "ページ|段|席|施設|件|校|割|分の\\d+"
)
NUM = re.compile(r"\d{1,2}/\d{1,2}|\d[\d,]*(?:\.\d+)?(?:[〜~\-]\d[\d,]*(?:\.\d+)?)?(?:" + UNITS + ")?")
KATAKANA = re.compile(r"[ァ-ヴー]{3,}")
ASCII = re.compile(r"[A-Za-z][A-Za-z0-9&.\-]{1,}")
ORG = re.compile(r"[一-龥ぁ-んァ-ヴA-Za-z0-9]{1,12}(?:工大|大学|株式会社|協会|商工会議所)|株式会社[一-龥ァ-ヴA-Za-z0-9]{1,12}")
DEFAULT_NAMES = []  # 自社の人名・地名・製品名を入れる


def load(path):
    t = open(path, encoding="utf-8").read()
    if path.endswith((".html", ".htm")):
        t = re.sub(r"<style.*?</style>|<script.*?</script>", "", t, flags=re.S)
        t = re.sub(r"<[^>]+>", " ", t)
        t = html.unescape(t)
    return t


def extract(text, names):
    nums = collections.Counter()
    for m in NUM.finditer(text):
        s = m.group(0).strip(",")
        if s:
            nums[s] += 1
    words = collections.Counter()
    for rx in (KATAKANA, ASCII, ORG):
        for m in rx.finditer(text):
            words[m.group(0)] += 1
    for n in names:
        c = text.count(n)
        if c:
            words[n] += c
    return nums, words


def diff(a, b):
    gone = {k: a[k] - b.get(k, 0) for k in a if a[k] > b.get(k, 0)}
    new = {k: b[k] - a.get(k, 0) for k in b if b[k] > a.get(k, 0)}
    return gone, new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--names", help="固有名詞の追加リスト（1行1語）")
    a = ap.parse_args()
    names = list(DEFAULT_NAMES)
    if a.names:
        names += [l.strip() for l in open(a.names, encoding="utf-8") if l.strip()]
    nb, wb = extract(load(a.before), names)
    na, wa = extract(load(a.after), names)
    bad = 0
    for label, x, y in (("数字・日付・金額", nb, na), ("固有名詞", wb, wa)):
        gone, new = diff(x, y)
        print(f"[{label}] 前 {sum(x.values())} 個 / 後 {sum(y.values())} 個")
        if gone:
            bad = 1
            print("  消えた・減った:", ", ".join(f"{k}×{v}" for k, v in sorted(gone.items())))
        if new:
            bad = 1
            print("  増えた:", ", ".join(f"{k}×{v}" for k, v in sorted(new.items())))
        if not gone and not new:
            print("  一致")
    sys.exit(bad)


if __name__ == "__main__":
    main()
