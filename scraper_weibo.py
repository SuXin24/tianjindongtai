# -*- coding: utf-8 -*-
"""天津动态 · 微博限量情报抓取（需要 Cookie）
- 关键词分批轮转（默认每批 8 个，避免被限流）
- 结果与旧数据合并去重（不会丢历史）
用法：
  python scraper_weibo.py               # 按配置跑一批
  python scraper_weibo.py 石凯 应援棒    # 只测这个关键词
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
from datetime import date, datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)
CFG = os.path.join(HERE, "config_weibo.json")
STATE = os.path.join(HERE, "data", "_weibo_state.json")
TMP = os.path.join(HERE, "_wb.tmp")
OUT = os.path.join(DATA, "limited.json")
STATUS = os.path.join(DATA, "weibo_status.json")
CURL = r"C:\Windows\System32\curl.exe"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36 Edg/158.0.0.0")


def conf():
    with open(CFG, encoding="utf-8") as f:
        return json.load(f)


def get(url, cookie):
    cmd = [CURL, "-s", "-L", "--max-time", "25", "-A", UA,
           "-H", f"Cookie: {cookie}",
           "-H", "Referer: https://m.weibo.cn/",
           "-H", "X-Requested-With: XMLHttpRequest",
           "-H", "MWeibo-Pwa: 1",
           "-H", "Accept: application/json, text/plain, */*",
           "-o", TMP, url]
    subprocess.run(cmd, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not os.path.exists(TMP):
        return None, "无响应"
    raw = open(TMP, "rb").read()
    try:
        os.remove(TMP)
    except Exception:
        pass
    if not raw:
        return None, "空响应（可能限流或 Cookie 失效）"
    s = raw.decode("utf-8", "ignore")
    if s.lstrip().startswith("<"):
        return None, "返回了网页（Cookie 失效）"
    try:
        return json.loads(s), None
    except Exception:
        return None, f"非 JSON：{s[:60]}"


def strip_html(s):
    s = re.sub(r"<br\s*/?>", "\n", s or "")
    s = re.sub(r"<[^>]+>", "", s)
    for a, b in (("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def search(kw, cookie, pages=1, limit=20):
    items, err = [], None
    for page in range(1, pages + 1):
        url = ("https://m.weibo.cn/api/container/getIndex"
               f"?containerid=100103type%3D1%26q%3D{urllib.parse.quote(kw)}&page_type=searchall&page={page}")
        j, e = get(url, cookie)
        if e:
            return items, e
        if not j or j.get("ok") != 1:
            return items, "接口返回异常"
        for c in (j.get("data") or {}).get("cards") or []:
            if c.get("card_type") != 9:
                continue
            mb = c.get("mblog") or {}
            text = strip_html(mb.get("text"))
            if not text:
                continue
            items.append({
                "id": str(mb.get("id")),
                "text": text,
                "user": mb.get("user", {}).get("screen_name", ""),
                "verified": bool(mb.get("user", {}).get("verified")),
                "created": mb.get("created_at", ""),
                "url": f"https://m.weibo.cn/detail/{mb.get('id')}",
                "keyword": kw,
                "source": "微博搜索",
                "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            })
            if len(items) >= limit:
                break
        time.sleep(1.5)
    return items, err


def match(text, inc, exc):
    has_num_limit = re.search(r"限量\s*\d+", text) is not None
    if not has_num_limit and not any(w in text for w in inc):
        return False
    return not any(w in text for w in exc)


def next_batch(all_kws, size):
    cur = 0
    if os.path.exists(STATE):
        try:
            cur = int(json.load(open(STATE, encoding="utf-8")).get("cursor", 0))
        except Exception:
            cur = 0
    batch = [all_kws[(cur + i) % len(all_kws)] for i in range(min(size, len(all_kws)))]
    cur = (cur + size) % len(all_kws)
    json.dump({"cursor": cur, "updated": datetime.now().isoformat(timespec="minutes")},
              open(STATE, "w", encoding="utf-8"), ensure_ascii=False)
    return batch, cur


def write_status(ok, msg, count=0):
    try:
        old = {}
        if os.path.exists(STATUS):
            old = json.load(open(STATUS, encoding="utf-8"))
        cur = {
            "ok": bool(ok),
            "msg": msg,
            "count": count,
            "last_run": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "last_ok": datetime.now().strftime("%Y-%m-%d %H:%M") if ok else old.get("last_ok", ""),
        }
        json.dump(cur, open(STATUS, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass


def main():
    cfg = conf()
    cookie = (cfg.get("weibo") or {}).get("cookie", "").strip()
    if not cookie:
        print("❌ 没有 Cookie")
        write_status(False, "未配置 Cookie")
        return

    st = cfg.get("settings") or {}
    inc = st.get("include_words") or ["限量"]
    exc = st.get("exclude_words") or []
    size = int(st.get("batch_size", 8))
    gap = int(st.get("sleep_between", 8))

    argv = [a for a in sys.argv[1:] if a.strip()]
    if argv:
        kws = [" ".join(argv)]
    else:
        k = cfg["keywords"]
        all_kws = [w for w in ((k.get("people") or []) + (k.get("games") or []) + (k.get("brands") or []) + (k.get("generic") or [])) if w]
        kws, nxt = next_batch(all_kws, size)
        print(f"== 本轮 {len(kws)} 个关键词（下次从第 {nxt} 个继续）==")

    got, errs = [], []
    for kw in kws:
        items, err = search(kw, cookie, 1, 20)
        if err:
            errs.append((kw, err))
            print(f"  [{kw}] 失败：{err}")
            if "Cookie" in err or "空响应" in err:
                break
            time.sleep(gap)
            continue
        keep = [it for it in items if match(it["text"], inc, exc)]
        print(f"  [{kw}] {len(items)} 条 → 命中 {len(keep)}")
        got.extend(keep)
        time.sleep(gap)

    # 与旧数据合并去重
    old = []
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT, encoding="utf-8"))
        except Exception:
            old = []
    seen, merged = set(), []
    for it in got + old:
        if it["id"] in seen:
            continue
        seen.add(it["id"])
        merged.append(it)
    merged.sort(key=lambda x: x.get("created", ""), reverse=True)

    if not merged:
        write_status(False, "本轮没有拿到数据（可能限流或 Cookie 失效）")
        print("\n⚠️ 无数据可写")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    write_status(True, "正常", len(got))
    print(f"\n== 本轮命中 {len(got)} 条，累计 {len(merged)} 条 ==")
    for it in got[:8]:
        print(f"  @{it['user']}: {it['text'][:56]}")


if __name__ == "__main__":
    main()
