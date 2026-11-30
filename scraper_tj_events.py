# -*- coding: utf-8 -*-
"""
天津动态 · 演出抓取 v2
- 翻到更多分页（最多 25 页）
- 一页多场：按"演出名称"切分，逐条解析
- 只保留今天及以后（按结束日期）
存到 data/events.json
"""

import json
import os
import re
import ssl
import subprocess
import sys
import time
from datetime import date, datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = "https://whly.tj.gov.cn"
LIST = BASE + "/WSBSYZXBS4230/ZXBS9097/SPGS4525/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "data")
os.makedirs(OUT_DIR, exist_ok=True)
TMP = os.path.join(HERE, "_tmp.html")

CURL = r"C:\Windows\System32\curl.exe"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
TODAY = date.today().isoformat()
MAX_PAGES = 6


def fetch(url, retries=4):
    for i in range(retries):
        try:
            if "t20" in url:
                hdrs = ["-H", f"User-Agent: {UA}",
                        "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
                        "-H", "Accept-Language: zh-CN,zh;q=0.9,en;q=0.8",
                        "-H", f"Referer: {LIST}",
                        "-H", "Upgrade-Insecure-Requests: 1",
                        "-H", "Sec-Fetch-Dest: document",
                        "-H", "Sec-Fetch-Mode: navigate",
                        "-H", "Sec-Fetch-Site: same-origin"]
            else:
                hdrs = ["-H", f"User-Agent: {UA}", "-H", f"Referer: {BASE}/"]
            cmd = [CURL, "-s", "-L", "--max-time", "25"] + hdrs + ["-o", TMP, url]
            subprocess.run(cmd, timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if os.path.exists(TMP):
                raw = open(TMP, "rb").read()
                try:
                    os.remove(TMP)
                except Exception:
                    pass
                text = ""
                for enc in ("utf-8", "gbk"):
                    try:
                        text = raw.decode(enc)
                        break
                    except Exception:
                        continue
                if not text:
                    text = raw.decode("utf-8", "ignore")
                if "Please enable JavaScript" in text or len(text) < 2000:
                    time.sleep(8)
                    continue
                return text
        except Exception:
            if i == retries - 1:
                return ""
            time.sleep(2 + i * 2)
    return ""


def list_pages():
    urls = []
    candidates = [LIST] + [f"{LIST}index_{i}.html" for i in range(1, MAX_PAGES)]
    for idx, u in enumerate(candidates):
        html = fetch(u)
        if not html:
            continue
        found = (re.findall(r'href="(\./20\d{4}/t\d{8}_\d+\.html)"', html)
                 or re.findall(r'href="(20\d{4}/t\d{8}_\d+\.html)"', html)
                 or re.findall(r'href="([^"]*/t\d{8}_\d+\.html)"', html))
        page_urls = []
        for f in found:
            if f.startswith("./"):
                full = LIST + f[2:]
            elif f.startswith("http"):
                full = f
            elif f.startswith("/"):
                full = BASE + f
            else:
                full = LIST + f
            if full not in page_urls:
                page_urls.append(full)
        print(f"  列表第 {idx + 1} 页: {len(page_urls)} 条")
        if not page_urls:
            break
        for p in page_urls:
            if p not in urls:
                urls.append(p)
        time.sleep(0.25)
    return urls


def cells_of(html):
    text = re.sub(r"<script[\s\S]*?</script>", " ", html)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text)
    text = re.sub(r"<[^>]+>", "|", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    text = re.sub(r"[ \t\r\n]+", " ", text)
    return [c.strip() for c in text.split("|") if c.strip()]


def parse_events(html, url):
    """一页可能有多场：按"演出名称"切块"""
    cells = cells_of(html)
    idxs = [i for i, c in enumerate(cells) if c.startswith("演出名称")]
    out = []
    if idxs:
        for k, i in enumerate(idxs):
            end = idxs[k + 1] if k + 1 < len(idxs) else len(cells)
            block = cells[i:end]
            item = pick(block)
            if item:
                item["source"] = url
                out.append(item)
    else:
        # 没有"演出名称"字段：退回按标题抓
        m = re.search(r"《([^》]{4,60})》", html)
        dm = re.search(r"(20\d{2}-\d{2}-\d{2})\s*至\s*(20\d{2}-\d{2}-\d{2})", " ".join(cells))
        if m and dm:
            out.append({"name": m.group(1), "date_raw": f"{dm.group(1)}至{dm.group(2)}",
                        "venue": "", "shows": "", "source": url})
    return out


def pick(block):
    def val(label):
        for i, c in enumerate(block):
            if c.startswith(label):
                for j in range(i + 1, min(i + 4, len(block))):
                    v = block[j].strip()
                    if v and len(v) < 220 and not v.startswith("许可"):
                        return v
        return ""
    name = val("演出名称")
    draw = val("本地演出日期")
    if not name or not draw:
        return None
    return {"name": name, "date_raw": draw, "venue": val("演出场所"), "shows": val("演出场次")}


def dates_of(s):
    ds = re.findall(r"(20\d{2})-(\d{2})-(\d{2})", s)
    if not ds:
        return None, None
    f = lambda t: f"{t[0]}-{t[1]}-{t[2]}"
    return f(ds[0]), f(ds[-1])


def clean_name(n):
    for w in ("审批公示", "（变更）", "(变更)", "演出取消公告"):
        n = n.replace(w, "")
    return n.strip()


def main():
    print(f"== 抓取文旅局批文 (今天={TODAY}) ==")
    urls = list_pages()
    print(f"  共 {len(urls)} 个详情页\n")

    events, seen = [], set()
    for i, u in enumerate(urls, 1):
        html = fetch(u)
        if not html:
            continue
        for e in parse_events(html, u):
            s, t = dates_of(e["date_raw"])
            if not s:
                continue
            e["name"] = clean_name(e["name"])
            e["start"], e["end"] = s, t
            key = (e["name"], s, e.get("venue", ""))
            if key in seen:
                continue
            seen.add(key)
            events.append(e)
        if i % 25 == 0:
            print(f"  进度 {i}/{len(urls)}，已收 {len(events)} 场")
        time.sleep(1.2)

    events.sort(key=lambda x: x["start"])
    future = [e for e in events if e["end"] >= TODAY]

    out = os.path.join(OUT_DIR, "events.json")
    if len(events) < 10:
        print("  ⚠️ 本次结果过少，保留旧数据不覆盖")
        return
    with open(out, "w", encoding="utf-8") as f:
        json.dump(events, f, ensure_ascii=False, indent=2)

    print(f"\n== 共 {len(events)} 场（去重后），其中未来 {len(future)} 场 ==")
    for e in future[:80]:
        print(f"  {e['start']} ~ {e['end']} | {e['name'][:36]:38s} | {e['venue'][:20]}")

    print("\n== 校验 ==")
    for kw in ("林志炫", "叶世荣"):
        hit = [e for e in events if kw in e["name"]]
        print(("  OK  " if hit else "  MISS ") + kw + (f": {hit[0]['start']}~{hit[0]['end']}" if hit else ""))


if __name__ == "__main__":
    main()
