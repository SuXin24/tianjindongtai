# -*- coding: utf-8 -*-
"""天津动态 · B站会员购（只看天津）
输出 data/bili.json：漫展 / 演出票务
"""

import json
import os
import subprocess
import sys
from datetime import date

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)
TMP = os.path.join(HERE, "_bili.tmp")
CURL = r"C:\Windows\System32\curl.exe"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
TODAY = date.today().isoformat()

COMIC_KEYS = ("漫展", "only", "Only", "ONLY", "同人", "COMIC", "Comic", "ACG", "漫", "谷")


def get(url):
    subprocess.run([CURL, "-s", "-L", "--max-time", "25", "-A", UA, "-o", TMP, url],
                   timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not os.path.exists(TMP):
        return None
    raw = open(TMP, "rb").read()
    try:
        os.remove(TMP)
    except Exception:
        pass
    try:
        return json.loads(raw.decode("utf-8", "ignore"))
    except Exception:
        return None


def main():
    items, seen = [], set()
    for page in range(1, 6):
        u = ("https://show.bilibili.com/api/ticket/project/listV2"
             f"?version=134&page={page}&pagesize=20&area=120100&filter=0&platform=web")
        j = get(u)
        if not j:
            break
        _d = j.get("data") or {}
        lst = _d.get("result") or _d.get("list") or []
        if not lst:
            break
        print(f"  第 {page} 页：{len(lst)} 条")
        for x in lst:
            if x.get("city") not in ("天津市", "天津"):
                continue
            ds = str(x.get("start_time", ""))[:10]
            if not ds or ds < TODAY:
                continue
            name = x.get("project_name") or x.get("name") or ""
            if not name:
                continue
            pid = x.get("id") or x.get("project_id")
            if pid in seen:
                continue
            seen.add(pid)
            is_comic = any(k in name for k in COMIC_KEYS)
            items.append({
                "name": name,
                "date": ds,
                "end": str(x.get("end_time", ds))[:10],
                "venue": x.get("venue", "") or x.get("venue_name", ""),
                "type": "漫展" if is_comic else "演出/票务",
                "price": x.get("price_low") or x.get("price"),
                "url": f"https://show.bilibili.com/platform/detail.html?id={pid}",
                "source": "B站会员购",
            })

    items.sort(key=lambda z: z["date"])
    out = os.path.join(DATA, "bili.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"\n  天津共 {len(items)} 条，已存 {out}")
    for x in items[:20]:
        print(f"   {x['date']} | [{x['type']}] {x['name'][:40]}")


if __name__ == "__main__":
    main()
