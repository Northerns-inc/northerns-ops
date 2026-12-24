// ../terms.tsv から textlint 用の辞書 ai-words-custom.json を作る（形態素解析で語を分解して条件にする）
const fs = require("fs");
const path = require("path");
const { tokenize } = require("kuromojin");
(async () => {
  const lines = fs.readFileSync(path.join(__dirname, "..", "terms.tsv"), "utf8").split("\n")
    .filter((l) => l && !l.startsWith("#"));
  const entries = [];
  for (const l of lines) {
    const [term, kind, rep] = l.split("\t");
    const toks = await tokenize(term);
    const conds = toks.map((t) =>
      ["動詞", "形容詞"].includes(t.pos)
        ? { pos: t.pos, basic_form: t.basic_form }
        : { pos: t.pos, surface_form: t.surface_form });
    const tag = kind === "context" ? "（意味が曖昧なときだけ直す）" : "";
    entries.push({ message: `呼び名・言い換え語「${term}」${tag}。置き換え先: ${rep}`, tokens: conds });
  }
  fs.writeFileSync(path.join(__dirname, "ai-words-custom.json"), JSON.stringify({ entries }, null, 2) + "\n");
  console.log(`${entries.length} entries`);
})();
