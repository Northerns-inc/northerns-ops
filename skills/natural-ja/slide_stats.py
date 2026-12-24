#!/usr/bin/env python3
"""スライド・短い文の資料向けの点検。lint の件数ではなく、呼び名の回数・定型注記の回数・文末の種類を数える。

使い方: python3 slide_stats.py 対象.md [対象2.md ...]
呼び名は同じフォルダの terms.tsv と、組み込みの辞書に載っている語（入口・道具・経路・部品・土台）。
"""
import collections, re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
BUILTIN = ["入口", "道具", "経路", "部品", "土台"]
NOTES = ["AIの仮置き", "架空", "仮置き"]


def terms():
    out = list(BUILTIN)
    for l in open(os.path.join(HERE, "terms.tsv"), encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            out.append(l.split("\t")[0])
    return [w for w in out if not any(o != w and o in w for o in out)]  # 「厚い段」は「段」に含まれるので二重に数えない


def endings(text):
    ends = collections.Counter()
    for s in re.split(r"[。\n]", text):
        s = s.strip(" 　「」（）()")
        if len(s) >= 6:
            ends[s[-2:]] += 1
    return ends


for p in sys.argv[1:]:
    t = open(p, encoding="utf-8").read()
    t2 = t
    for ok in ("値段", "段階", "手段", "階段"):  # 普通の語に含まれる「段」は数えない
        t2 = t2.replace(ok, "")
    tc = {w: t2.count(w) for w in terms() if t2.count(w)}
    print(f"== {p}")
    print("呼び名の合計", sum(tc.values()), dict(sorted(tc.items(), key=lambda x: -x[1])))
    print("定型注記", {w: t.count(w) for w in NOTES})
    e = endings(t)
    print("文末（末尾2字）の種類", len(e), "上位", e.most_common(5))
