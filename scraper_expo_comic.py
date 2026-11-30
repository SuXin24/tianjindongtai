# -*- coding: utf-8 -*-
"""天津动态 · 会展 + 漫展抓取
会展：好展会网 天津频道（日期、名称、场馆）
漫展：B站会员购接口（天津，按名称分类漫展/演出）
输出 data/expo.json, data/comic.json
"""

import json
import os
import re
import subprocess
import sys
from datetime import date, datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)
CURL = r"C:\Windows\System32\curl.exe"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
TODAY = date.today().isoformat()
TMP = os.path.join(HERE, "_x.tmp")


def curl(url, referer=""):
    cmd = [CURL, "-s", "-L", "--max-time", "25", "-A", UA, "-o", TMP, url]
    if referer:
        cmd = [CURL, "-s", "-L", "--max-time", "25", "-A", UA, "-e", referer, "-o", TMP, url]
    subprocess.run(cmd, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not os.path.exists(TMP):
        return ""
    raw = open(TMP, "rb").read()
    try:
        os.remove(TMP)
    except Exception:
        pass
    return raw.decode("utf-8", "ignore")


def expo():
    html = curl("https://www.haozhanhui.com/tianjin/")
    items = []
    if not html:
        print("  ❌ 会展页为空")
        return items
    for m in re.finditer(
            r"(\d{4})年(\d{2})月(\d{2})日[“\"]([^”\"]{4,80})[”\"](?:等)?在(.{4,40}?)(?:举行|举办)", html):
        y, mo, d, name, venue = m.groups()
        ds = f"{y}-{mo}-{d}"
        if ds < TODAY:
            continue
        items.append({"name": name.strip(), "date": ds, "end": ds,
                      "venue": venue.strip(), "type": "会展",
                      "source": "https://www.haozhanhui.com/tianjin/"})
    # 去重
    seen, out = set(), []
    for x in sorted(items, key=lambda z: z["date"]):
        k = (x["name"], x["date"])
        if k in seen:
            continue
        seen.add(k)
        out.append(x)
    return out


def bili_show():
    items = []
    for page in range(1, 6):
        u = (f"https://show.bilibili.com/api/ticket/project/listV2"
             f"?version=134&page={page}&pagesize=20&area=0&filter=0&platform=web")
        raw = curl(u)
        if not raw:
            break
        try:
            j = json.loads(raw)
        except Exception:
            break
        lst = (j.get("data") or {}).get("list") or []
        if not lst:
            break
        for x in lst:
            if x.get("city") != "天津市":
                continue
            ds = str(x.get("start_time", ""))[:10]
            if not ds or ds < TODAY:
                continue
            name = x.get("project_name") or x.get("name") or ""
            comic = any(k in name for k in ("漫展", "only", "Only", "ONLY", "同人", "COMIC", "Comic", "ACG", "漫"))
            items.append({
                "name": name,
                "date": ds,
                "end": ds,
                "venue": x.get("venue", "") or x.get("venue_name", ""),
                "type": "漫展" if comic else "演出/票务",
                "price": x.get("price_low") or x.get("price"),
                "url": f"https://show.bilibili.com/platform/detail.html?id={x.get('id')}",
                "source": "B站会员购",
            })
    return items


def main():
    print("== 会展 ==")
    e = expo()
    p1 = os.path.join(DATA, "expo.json")
    with open(p1, "w", encoding="utf-8") as f:
        json.dump(e, f, ensure_ascii=False, indent=2)
    print(f"  {len(e)} 场，已存 {p1}")
    for x in e[:10]:
        print(f"   {x['date']} | {x['name'][:36]} | {x['venue'][:16]}")

    print("\n== 漫展 / 票务 ==")
    c = bili_show()
    p2 = os.path.join(DATA, "comic.json")
    with open(p2, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=2)
    print(f"  {len(c)} 场，已存 {p2}")
    for x in c[:12]:
        print(f"   {x['date']} | [{x['type']}] {x['name'][:34]}")


if __name__ == "__main__":
    main()
