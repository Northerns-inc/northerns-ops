#!/bin/bash
# 使い方: ./count.sh 対象.md   -> 指摘の件数と、語ごとの内訳（このフォルダで npm install 済みの前提）
cd "$(dirname "$0")"
npx textlint --format json "$1" 2>/dev/null | python3 -c "
import json,sys,collections,re
d=json.load(sys.stdin); m=d[0]['messages'] if d else []
c=collections.Counter()
for x in m:
    mt=re.search(r'「(.+?)」',x['message'])
    c[(x['ruleId'].split('/')[-1], mt.group(1) if mt else x['message'][:20])]+=1
print('件数', len(m))
for (r,w),n in c.most_common(): print(f'  {n:3d} {r} {w}')
"
