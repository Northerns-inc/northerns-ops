#!/usr/bin/env python3
"""記事（note など散文）向けの点検。上限・下限を超えた所を行番号つきで出す。

使い方:
  python3 prose_stats.py 記事.md                    # 既定は Northerns の記事で使っている値
  python3 prose_stats.py 記事.md --max-sentence 60 --max-para 3 --min-chars 0 --max-chars 3000

見る物（既定の値）:
  1文の字数        80字まで（--max-sentence）
  1段落の文の数    4文まで（--max-para）
  文末の同じ形     3回続いたら出す（--max-repeat）。文末は句点の前の2字で比べる
  全体の字数       1,500〜2,000字（--min-chars・--max-chars）

数え方: 空白・改行・URL・Markdown の記号（# - > * ` [ ] ( ) の書式）は字数に入れない。
見出しは全体の字数に入れ、文と段落には入れない。箇条書きと引用は1項目を1段落として数える。
「」（）の中の句点では文を切らない。コードの囲み（```）の中は見ない。

終了コード: 超えた所が無ければ 0、あれば 1。
上限・下限は実際の記事の直しから決めた。直しすぎて文が極端に短く・長くなったら、ここの値を変えて点検に入れる。
"""
import argparse
import re
import sys

URL = re.compile(r"https?://\S+")
LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
MARK = re.compile(r"\*\*|__|`")
OPEN, CLOSE = "「『（(【", "」』）)】"
STOP = "。！？!?"


def plain(s):
    """字数を数える前に、リンクは文字だけ残し、URL・書式の記号・空白を外す。"""
    s = LINK.sub(r"\1", s)
    s = URL.sub("", s)
    s = MARK.sub("", s)
    return re.sub(r"\s", "", s)


def blocks(lines):
    """(種類, 始まりの行番号, 本文) を順に返す。種類は h（見出し）・p（段落）・li（箇条書き・引用の1項目）。"""
    fence, buf, start = False, [], 0
    for n, raw in enumerate(lines, 1):
        line = raw.rstrip("\n")
        s = line.strip()
        if s.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        item = re.match(r"^(?:[-*+]|\d+[.)]|>+)\s*(.*)$", s)
        if not s or s.startswith("#") or re.fullmatch(r"[-*_]{3,}", s) or item:
            if buf:
                yield "p", start, buf
                buf = []
            if s.startswith("#"):
                yield "h", n, [(n, s.lstrip("#").strip())]
            elif item and item.group(1).strip():
                yield "li", n, [(n, item.group(1))]
            continue
        if not buf:
            start = n
        buf.append((n, s))
    if buf:
        yield "p", start, buf


def sentences(parts):
    """段落の (行番号, 文) を返す。行番号は文の始まりの行。"""
    out, cur, cur_n, depth = [], "", None, 0
    for n, text in parts:
        text = URL.sub("", LINK.sub(r"\1", text))
        for ch in text:
            if cur_n is None and not ch.isspace():
                cur_n = n
            cur += ch
            if ch in OPEN:
                depth += 1
            elif ch in CLOSE and depth:
                depth -= 1
            elif ch in STOP and depth == 0:
                out.append((cur_n, cur.strip()))
                cur, cur_n = "", None
    if plain(cur):
        out.append((cur_n, cur.strip()))
    return out


def ending(sent):
    s = plain(sent).rstrip(STOP + CLOSE + "…")
    return s[-2:] if len(s) >= 2 else s


def main():
    ap = argparse.ArgumentParser(description="記事の文の長さ・段落の文の数・文末の続き・全体の字数を見る")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--max-sentence", type=int, default=80, help="1文の字数の上限（既定 80）")
    ap.add_argument("--max-para", type=int, default=4, help="1段落の文の数の上限（既定 4）")
    ap.add_argument("--max-repeat", type=int, default=2, help="同じ文末が続いてよい回数（既定 2。3回続いたら出す）")
    ap.add_argument("--min-chars", type=int, default=1500, help="全体の字数の下限（既定 1500。0 で見ない）")
    ap.add_argument("--max-chars", type=int, default=2000, help="全体の字数の上限（既定 2000。0 で見ない）")
    a = ap.parse_args()

    bad_total = 0
    for path in a.files:
        lines = open(path, encoding="utf-8").readlines()
        total, n_sent, n_para, issues = 0, 0, 0, []
        run, run_end, run_start = 0, None, None
        for kind, start, parts in blocks(lines):
            total += sum(len(plain(t)) for _, t in parts)
            if kind == "h":
                run, run_end = 0, None  # 見出しをまたいで文末の続きは数えない
                continue
            sents = sentences(parts)
            n_sent += len(sents)
            if kind == "p":
                n_para += 1
                if len(sents) > a.max_para:
                    issues.append((start, f"段落の文の数 {len(sents)}（上限 {a.max_para}）"))
            for n, s in sents:
                c = len(plain(s))
                if c > a.max_sentence:
                    issues.append((n, f"1文 {c}字（上限 {a.max_sentence}）: {s[:30]}…"))
                e = ending(s)
                if e and e == run_end:
                    run += 1
                else:
                    run, run_end, run_start = 1, e, n
                if run == a.max_repeat + 1:
                    issues.append((run_start, f"文末「{e}」が {run} 回続く（{run_start}行目から）"))
        if a.min_chars and total < a.min_chars:
            issues.append((0, f"全体 {total:,}字（下限 {a.min_chars:,}）"))
        if a.max_chars and total > a.max_chars:
            issues.append((0, f"全体 {total:,}字（上限 {a.max_chars:,}）"))

        print(f"== {path}")
        print(f"全体 {total:,}字・段落 {n_para}・文 {n_sent}（平均 {total // max(n_sent, 1)}字）")
        for n, msg in sorted(issues):
            print(f"{n:>4}: {msg}" if n else f"   -: {msg}")
        if not issues:
            print("超えた所はありません")
        bad_total += len(issues)
    sys.exit(1 if bad_total else 0)


if __name__ == "__main__":
    main()
