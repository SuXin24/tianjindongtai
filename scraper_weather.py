# -*- coding: utf-8 -*-
"""天津动态 · 天气抓取 v2
数据源：t.weather.itboy.net（中国天气网数据镜像，国内可访问）
城市：天津 101030100
存 data/weather.json
"""

import json
import os
import re
import ssl
import subprocess
import sys
import time
from datetime import date, datetime, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)
TMP = os.path.join(HERE, "_w.json")

URL = "http://t.weather.itboy.net/api/weather/city/101030100"
CURL = r"C:\Windows\System32\curl.exe"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def get_json():
    cmd = [CURL, "-s", "-L", "--max-time", "20",
           "-H", f"User-Agent: {UA}", "-o", TMP, URL]
    subprocess.run(cmd, timeout=25,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not os.path.exists(TMP):
        return None
    raw = open(TMP, "rb").read()
    try:
        os.remove(TMP)
    except Exception:
        pass
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


def num(s):
    m = re.search(r"(-?\d+)", str(s))
    return int(m.group(1)) if m else None


def main():
    j = get_json()
    if not j or j.get("status") != 200:
        print("  ❌ 天气接口无数据")
        return

    fc = (j.get("data") or {}).get("forecast") or []
    today = date.today()
    days = []
    for i, f in enumerate(fc):
        d = today + timedelta(days=i)
        tmax, tmin = num(f.get("high")), num(f.get("low"))
        typ = f.get("type", "")
        days.append({
            "date": d.isoformat(),
            "week": "周" + "一二三四五六日"[d.weekday()],
            "tmax": tmax,
            "tmin": tmin,
            "text": typ,
            "wind": f.get("fx", ""),
            "rain": ("雨" in typ),
            "snow": ("雪" in typ),
        })

    out = {
        "city": "天津",
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "source": "中国天气网(镜像)",
        "days": days,
    }
    p = os.path.join(OUT, "weather.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"  天气已保存 {p}（{len(days)} 天，更新 {out['updated']}）")
    for x in days[:8]:
        flag = "🌧" if x["rain"] else ("❄" if x["snow"] else "")
        print(f"   {x['date']} {x['week']} {x['text']:<4} {x['tmin']}~{x['tmax']}℃ {flag}")


if __name__ == "__main__":
    main()
