# -*- coding: utf-8 -*-
"""天津动态 · 生成界面 index.html（数据内嵌，双击即可打开）"""

import calendar
import json
import os
import re
import sys
from datetime import date, datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

FESTIVALS = {
    "2026-12-24": "平安夜", "2026-12-25": "圣诞节", "2026-12-31": "跨年夜",
    "2027-01-01": "元旦", "2027-01-02": "元旦假", "2027-01-03": "元旦假",
    "2027-02-05": "除夕", "2027-02-06": "春节", "2027-02-07": "初二",
    "2027-02-14": "情人节", "2027-02-20": "元宵节", "2027-03-08": "妇女节",
}

GAME_NAMES = ["王者荣耀", "火影忍者", "第五人格", "原神", "崩坏星穹铁道", "星穹铁道",
              "三角洲行动", "无畏契约", "崩坏"]
GAME_PHYS = ["周边", "手办", "盲盒", "联名", "礼盒", "徽章", "吧唧", "立牌", "挂件",
             "毛绒", "实体", "典藏", "收藏", "雕塑", "雕像", "快闪", "门店", "线下",
             "实物", "亚克力", "谷子", "服装", "鞋", "包", "杯", "卡牌", "卡套", "票根"]
GAME_VIRT = ["皮肤", "角色", "英雄", "时装", "卡池", "抽卡", "点券", "礼包", "返场",
             "版本", "上线", "限时购买", "兑换码", "攻略", "战力", "更新", "削弱",
             "加强", "赛季", "碎片", "抽奖", "活动"]

PHYS_GOODS = ["cd", "CD", "专辑", "荧光棒", "应援棒", "玩偶", "手办", "毛绒", "立牌",
              "吧唧", "徽章", "挂件", "礼盒", "周边", "实体", "黑胶", "LP", "写真",
              "海报", "亚克力", "盲盒", "雕塑", "雕像", "衣服", "帽子", "包", "杯子",
              "卡册", "小卡", "亲签", "签名", "典藏", "收藏", "联名款", "快闪"]
VIRTUAL_BAD = ["星光卡", "购票名额", "名额", "门票", "抽卡", "线上", "直播", "会员权益",
               "优惠券", "券", "限时活动", "预约抽选资格", "电子", "虚拟"]


PURCHASE_WORDS = ["开售", "发售", "预售", "预约", "购买", "抢购", "抽选", "上线",
                  "首发", "上架", "开卖", "入手", "抢", "订"]
EXCLUDE_CATS = ["汽车", "车型", "SUV", "轿车", "手机", "笔记本", "家电", "袜子",
                "内衣", "内裤", "零食", "饮料", "生鲜", "水果", "洗发", "面膜"]

CLAIM_WORDS = ["领取", "免费", "赠送", "抽奖", "福利发放", "派发"]
SCHEDULE_WORDS = ["行程", "机场", "路透", "签到", "接机", "送机", "上下班", "航班",
                  "现身", "出发图", "到达图"]

FIGHT_WORDS = ["吵架", "回怼", "撕", "骂", "杠", "拉踩", "控评", "互撕"]

UNLIMITED = ["不限量", "不限购", "无限量", "长期售卖", "常驻", "随时购买", "常规售卖"]

OFFICIAL_HINTS = ["官方", "工作室", "官微", "文化传媒", "旗舰店", "Studio", "传媒",
                  "娱乐", "音乐", "品牌", "商城", "唱片", "文化"]
NEG_WORDS = ["能不能", "希望", "是不是", "为什么", "怎么还", "求", "哭", "无语", "吐槽",
             "不满", "坑", "抵制", "退货", "退钱", "羡慕", "晒单", "开箱", "抢到", "到手",
             "已买", "标题", "热搜", "双眼皮", "单眼皮", "可以限时", "限时不限量吗",
             "没买到", "没抢到", "对不起", "崽崽", "气死", "崩了", "烦死"]


def load(name, default):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        return default
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def is_game(t):
    return any(g in t for g in GAME_NAMES)


def game_ok(t):
    if not is_game(t):
        return True
    if any(u in t for u in UNLIMITED):
        return False
    phys = any(p in t for p in GAME_PHYS)
    virt = any(v in t for v in GAME_VIRT)
    has_lim = (re.search(r"限量\s*\d+", t) is not None) or (
        "限量" in t and any(k in t for k in ("开售", "发售", "预售", "预约")))
    return phys and has_lim and not virt


def limited_score(it):
    t = it.get("text", "")
    u = it.get("user", "")
    s = 0
    if any(k in u for k in OFFICIAL_HINTS):
        s += 3
    elif it.get("verified"):
        s += 1
    if re.search(r"(开售|发售|预售|预约|抽选|抢购)", t):
        s += 2
    if re.search(r"限量\s*\d+", t):
        s += 2
    if re.search(r"\d{1,2}月\d{1,2}日", t):
        s += 1
    if ("链接" in t) or ("http" in t) or ("小程序" in t) or ("店铺" in t):
        s += 1
    if any(k in t for k in NEG_WORDS):
        s -= 4
    return s


def enrich(it):
    t = it.get("text", "")
    if not it.get("sale"):
        m = re.search(r"(20\d{2})年(\d{1,2})月(\d{1,2})日\s*(\d{1,2})[:：](\d{2})", t)
        if m:
            it["sale"] = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d} {int(m.group(4)):02d}:{m.group(5)}"
        else:
            m = re.search(r"(\d{1,2})月(\d{1,2})日\s*(\d{1,2})[:：](\d{2})", t)
            if m:
                y = date.today().year
                it["sale"] = f"{y}-{int(m.group(1)):02d}-{int(m.group(2)):02d} {int(m.group(3)):02d}:{m.group(4)}"
            else:
                m1b = re.search(r"(\d{1,2})月(\d{1,2})日\s*(\d{1,2})[点时](?:(\d{1,2})分?)?", t)
                if m1b:
                    y = date.today().year
                    hh = int(m1b.group(3)); mm = int(m1b.group(4) or 0)
                    it["sale"] = f"{y}-{int(m1b.group(1)):02d}-{int(m1b.group(2)):02d} {hh:02d}:{mm:02d}"
                    return it
                m2 = re.search(r"(20\d{2})?年?(\d{1,2})月(\d{1,2})日", t)
                if m2:
                    y = int(m2.group(1)) if m2.group(1) else date.today().year
                    it["sale"] = f"{y}-{int(m2.group(2)):02d}-{int(m2.group(3)):02d} 00:00"
    if not it.get("limit"):
        m = re.search(r"限量\s*([0-9.]+)\s*(w|W|万|千)?\s*(份|个|件|台|套)?", t)
        if m:
            num = m.group(1)
            unit = m.group(2) or ""
            mult = 10000 if unit in ("w", "W", "万") else (1000 if unit == "千" else 1)
            try:
                val = int(float(num) * mult)
                it["limit"] = str(val) + (m.group(3) or "")
            except Exception:
                pass
    if not it.get("price"):
        m = re.search(r"(\d{2,6})\s*元", t)
        if m:
            it["price"] = int(m.group(1))
    return it



def parse_created(it):
    """把微博的 created_at 转成 YYYY-MM-DD"""
    c = it.get("created", "") or ""
    m = re.search(r"(20\d{2})", c)
    y = m.group(1) if m else str(date.today().year)
    mon = {m2: i for i, m2 in enumerate(
        ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"], 1)}
    m = re.search(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})", c)
    if m:
        return f"{y}-{mon[m.group(1)]:02d}-{int(m.group(2)):02d}"
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", c)
    if m:
        return m.group(0)
    return ""


def split_limited(items):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    star, game, dropped = [], [], 0
    for it in items:
        enrich(it)
        t = it.get("text", "")
        sale = it.get("sale", "")

        # 明显过期
        if sale and sale < now:
            dropped += 1
            continue
        # 不限量/不限购（“限时不限量”例外，属限时售卖）
        is_album = any(k in t for k in ("实体专辑", "专辑", "CD", "cd", "黑胶", "LP"))
        if any(u in t for u in UNLIMITED) and ("限时不限量" not in t) and not is_album:
            dropped += 1
            continue
        # 虚拟/名额/活动
        if any(v in t for v in VIRTUAL_BAD):
            dropped += 1
            continue
        # 中文太少（纯数字/符号）直接丢弃
        if len(re.findall(r"[\u4e00-\u9fa5]", t)) < 10:
            dropped += 1
            continue
        # 免费领取/派发（非售卖）
        if any(c in t for c in CLAIM_WORDS) and ("购买" not in t and "开售" not in t and "发售" not in t):
            dropped += 1
            continue
        # 行程/机场/路透
        if any(w in t for w in SCHEDULE_WORDS):
            dropped += 1
            continue
        # 吵架/拉踩
        if any(f in t for f in FIGHT_WORDS):
            dropped += 1
            continue
        # 日用品/汽车/手机类（除非同时是盲盒/手办/周边/联名）
        if any(c in t for c in EXCLUDE_CATS) and not any(
                k in t for k in ("盲盒", "手办", "周边", "联名", "立牌", "徽章")):
            dropped += 1
            continue

        has_num = re.search(r"限量\s*\d+", t) is not None
        has_phys = any(p in t for p in PHYS_GOODS)
        near_limit = re.search(r"限量.{0,15}(开售|发售|预售|购买|预约|抢购|上线|首发|上架)", t) is not None
        album = any(k in t for k in ("实体专辑", "专辑", "CD", "cd", "黑胶", "LP")) and has_buy
        has_limit = has_num or has_phys or near_limit or (("限量" in t) and has_buy) or album
        has_buy = any(w in t for w in PURCHASE_WORDS)
        if not (has_limit and has_buy):
            dropped += 1
            continue

        # 无开售时间：看发布日期（180 天内即可，预热帖也留）
        if not sale:
            cd = parse_created(it)
            if not cd:
                dropped += 1
                continue
            days = (date.today() - date.fromisoformat(cd)).days
            if days > 180:
                dropped += 1
                continue
            it["sale"] = ""

        if is_game(t):
            if game_ok(t):
                game.append(it)
            else:
                dropped += 1
            continue
        if limited_score(it) >= 1:
            star.append(it)
        else:
            dropped += 1
    star.sort(key=lambda x: (x.get("sale") or "9", -limited_score(x)))
    game.sort(key=lambda x: (x.get("sale") or "9", -limited_score(x)))
    return star, game, dropped


def main():
    events = [e for e in load("events.json", []) if e.get("end", "") >= date.today().isoformat()]
    events.sort(key=lambda x: (x["start"], x["name"]))
    bili = sorted(load("bili.json", []), key=lambda x: x.get("date", ""))
    wstatus = load("weibo_status.json", {})
    weather = load("weather.json", {"days": [], "updated": ""})
    star, game, dropped = split_limited(load("limited.json", []))

    today = date.today().isoformat()
    wmap = {d["date"]: d for d in weather.get("days", [])}

    months, y, m = [], date.today().year, date.today().month
    for _ in range(2):
        months.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1

    cal = []
    for (yy, mm) in months:
        cells = [None] * calendar.monthrange(yy, mm)[0]
        for d in range(1, calendar.monthrange(yy, mm)[1] + 1):
            ds = f"{yy:04d}-{mm:02d}-{d:02d}"
            evs = [e["name"] for e in events if e["start"] <= ds <= (e.get("end") or e["start"])]
            cells.append({"d": d, "date": ds, "fest": FESTIVALS.get(ds, ""),
                          "ev": evs, "w": wmap.get(ds, {}), "today": ds == today})
        cal.append({"y": yy, "m": mm, "cells": cells})

    payload = {
        "today": today,
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "weather": weather.get("days", []),
        "weather_updated": weather.get("updated", ""),
        "events": events,
        "bili": bili,
        "star": star,
        "game": game,
        "dropped": dropped,
        "cal": cal,
        "wstatus": wstatus,
        "festivals": FESTIVALS,
    }

    html = TEMPLATE.replace("__DATA__", json.dumps(payload, ensure_ascii=False))
    out = os.path.join(HERE, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  已生成 {out}")
    print(f"  演出 {len(events)} | 漫展票务 {len(bili)} | 明星限量 {len(star)} | 游戏限量 {len(game)} | 过滤 {dropped}")


TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>天津动态</title>
<style>
  :root{--bg:#0f1117;--card:#181b24;--line:#262a36;--txt:#e6e8ee;--dim:#8b90a0;
        --accent:#4cc2ff;--rain:#3b82f6;--snow:#a5b4fc;--fest:#f59e0b;--event:#22c55e}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--txt);font:14px/1.6 "Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1180px;margin:0 auto;padding:16px 14px 50px}
  h1{font-size:22px;margin:0 0 4px}
  .sub{color:var(--dim);font-size:12px;margin-bottom:14px}
  h2{font-size:14px;margin:0 0 8px;color:var(--accent)}
  .weather{display:flex;gap:8px;overflow-x:auto;padding-bottom:6px;margin-bottom:8px}
  .wcard{min-width:92px;background:var(--card);border:1px solid var(--line);border-radius:10px;
         padding:7px 9px;text-align:center}
  .wcard.rain{border-color:var(--rain);background:#132033}
  .wcard.snow{border-color:var(--snow);background:#191b2e}
  .wcard .d{font-size:11px;color:var(--dim)}
  .wcard .t{font-weight:600;margin:1px 0;font-size:13px}
  .wcard .x{font-size:11px;color:var(--dim)}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:16px}
  @media(max-width:860px){.grid2{grid-template-columns:1fr}}
  .panel{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}
  .item{border-bottom:1px solid #20242e;padding:7px 0}
  .item:last-child{border-bottom:none}
  .item .t{font-weight:600;font-size:13px}
  .item .m{color:var(--dim);font-size:12px;margin-top:2px}
  .tags{margin-top:4px}
  .tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:20px;margin-right:5px}
  .tag.rain{background:#12243d;color:#7cb4ff}
  .tag.fest{background:#2a2110;color:#f0b445}
  .tag.ev{background:#0f2a1a;color:#5ee08a}
  .more{margin-top:8px;width:100%;background:#141824;border:1px dashed #33405c;color:var(--accent);
        border-radius:8px;padding:6px;cursor:pointer;font-size:12px}
  .more:hover{background:#182034}
  .empty{color:var(--dim);font-size:12px}
  .calwrap{margin-top:4px}
  .cal{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px;margin-bottom:10px}
  .grid{display:grid;grid-template-columns:repeat(7,1fr);gap:4px}
  .wd{font-size:11px;color:var(--dim);text-align:center}
  .day{min-height:40px;border-radius:8px;padding:2px;font-size:12px;background:#12141c;position:relative}
  .day.empty{background:transparent}
  .day.today{border:1px solid var(--accent)}
  .day .f{color:var(--fest);font-size:10px}
  .day .dot{position:absolute;left:4px;bottom:3px;width:6px;height:6px;border-radius:50%;background:var(--event)}
  .day .w{position:absolute;right:3px;top:1px;font-size:10px;color:var(--rain)}
  footer{margin-top:18px;color:var(--dim);font-size:12px}
</style>
</head>
<body>
<div class="wrap">
  <h1>天津动态</h1>
  <div class="sub">今天 <span id="today"></span> · 数据更新 <span id="upd"></span></div>

  <h2>未来天气</h2>
  <div class="weather" id="weather"></div>

  <div class="grid2">
    <div class="panel">
      <h2>近期演出（<span id="evN"></span>）</h2>
      <div id="evList"></div>
      <button class="more" id="evMore" style="display:none"></button>
    </div>
    <div class="panel">
      <h2>天津漫展 / 票务（<span id="biN"></span>）</h2>
      <div id="biList"></div>
      <button class="more" id="biMore" style="display:none"></button>
    </div>
  </div>

  <div class="grid2">
    <div class="panel">
      <div style="display:flex;align-items:center;justify-content:space-between"><h2 style="margin:0">⭐ 明星限量情报（<span id="stN"></span>）</h2><span id="wbBadge" style="font-size:11px;padding:2px 8px;border-radius:20px;background:#2a2f3d;color:#9aa;white-space:nowrap">微博：未知</span></div>
      <div id="stList"></div>
      <button class="more" id="stMore" style="display:none"></button>
    </div>
    <div class="panel">
      <h2>🎮 游戏周边限量（<span id="gaN"></span>）</h2>
      <div id="gaList"></div>
      <button class="more" id="gaMore" style="display:none"></button>
    </div>
  </div>

  <div class="panel calwrap">
    <h2 style="cursor:pointer" id="calToggle">🗓 日历（点开展开）</h2>
    <div id="calBox" style="display:none"></div>
  </div>

  <footer id="foot"></footer>
</div>
<script>
const DATA = __DATA__;
document.getElementById("today").textContent = DATA.today;
document.getElementById("upd").textContent = DATA.updated;

const wbox = document.getElementById("weather");
DATA.weather.forEach(d => {
  const el = document.createElement("div");
  el.className = "wcard" + (d.rain ? " rain" : (d.snow ? " snow" : ""));
  el.innerHTML = `<div class="d">${d.date.slice(5)} ${d.week||""}</div>
    <div class="t">${d.text}</div><div class="x">${d.tmin}~${d.tmax}℃</div>`;
  wbox.appendChild(el);
});

function makeList(boxId, moreId, items, initial, render) {
  const box = document.getElementById(boxId);
  const btn = document.getElementById(moreId);
  let shown = initial;
  function draw() {
    box.innerHTML = "";
    const slice = items.slice(0, shown);
    if (!slice.length) { box.innerHTML = `<div class="empty">暂无</div>`; }
    slice.forEach(it => box.appendChild(render(it)));
    const rest = items.length - shown;
    if (rest > 0) {
      btn.style.display = "block";
      btn.textContent = `展开全部（还有 ${rest} 条）▼`;
    } else {
      btn.style.display = items.length > initial ? "block" : "none";
      btn.textContent = items.length > initial ? "收起 ▲" : "";
    }
  }
  btn.onclick = () => { shown = (shown >= items.length) ? initial : items.length; draw(); };
  draw();
}

function evCard(e) {
  const el = document.createElement("div");
  el.className = "item";
  const w = DATA.weather.find(x => x.date >= e.start && x.date <= (e.end || e.start));
  const tags = [];
  if (w && w.rain) tags.push(`<span class="tag rain">当天有雨</span>`);
  if (w && w.snow) tags.push(`<span class="tag rain">当天有雪</span>`);
  const f = DATA.festivals[e.start];
  if (f) tags.push(`<span class="tag fest">${f}</span>`);
  el.innerHTML = `<div class="t">${e.name}</div>
    <div class="m">${e.start}${e.end && e.end!==e.start ? " ~ "+e.end : ""} · ${e.venue||"场馆待定"}</div>
    <div class="tags">${tags.join("")}</div>`;
  return el;
}

function biCard(b) {
  const el = document.createElement("div");
  el.className = "item";
  let pv = b.price;
  if (pv !== null && pv !== undefined && pv !== "") {
    pv = Number(pv); if (!isNaN(pv) && pv >= 1000) pv = pv/100;
    pv = "¥" + (Math.round(pv*100)/100);
  } else { pv = ""; }
  el.innerHTML = `<div class="t">${b.name}</div>
    <div class="m">${b.date}${b.end && b.end!==b.date ? " ~ "+b.end : ""} · ${b.venue||""} ${pv}</div>
    <div class="tags"><span class="tag ${b.type==="漫展"?"fest":"ev"}">${b.type}</span>
      <a href="${b.url}" target="_blank" style="color:#4cc2ff;font-size:12px">去B站</a></div>`;
  return el;
}

function limCard(l) {
  const el = document.createElement("div");
  el.className = "item";
  const tags = [];
  if (l.limit) tags.push(`<span class="tag fest">限量 ${l.limit}</span>`);
  if (l.price) tags.push(`<span class="tag rain">¥${l.price}</span>`);
  if (l.sale) {
    const t = new Date(l.sale.replace(" ", "T")).getTime();
    const diff = t - Date.now();
    if (!isNaN(diff)) tags.push(`<span class="tag ev">${diff > 0 ? "距开售 " + Math.floor(diff/86400000) + " 天" : "已开售"}</span>`);
  }
  el.innerHTML = `<div class="t">${l.text.slice(0,52)}${l.text.length>52?"…":""}</div>
    <div class="m">${l.sale ? "开售 "+l.sale+" · " : ""}@${l.user}</div>
    <div class="tags">${tags.join("")}
      <a href="${l.url}" target="_blank" style="color:#4cc2ff;font-size:12px">看原文</a></div>`;
  return el;
}

document.getElementById("evN").textContent = DATA.events.length;
document.getElementById("biN").textContent = DATA.bili.length;
document.getElementById("stN").textContent = DATA.star.length;
(function(){const b=document.getElementById("wbBadge");if(b){b.style.cursor="pointer";b.onclick=function(){window.open("https://m.weibo.cn","_blank");};}const w=DATA.wstatus||{};let txt="微博：未知",bg="#2a2f3d",fg="#9aa";if(w.last_ok){const h=(Date.now()-new Date(w.last_ok.replace(" ","T")).getTime())/3600000;if(w.ok&&h<24){txt="微博正常 · 上次 "+w.last_ok.slice(5);bg="#12301f";fg="#5ee08a";}else{txt="微博可能失效 · 上次成功 "+w.last_ok.slice(5);bg="#3a1d1d";fg="#ff8a8a";}}else if(w.msg){txt="微博："+w.msg;bg="#3a1d1d";fg="#ff8a8a";}if(b){b.textContent=txt;b.style.background=bg;b.style.color=fg;b.title=(w.msg||"")+" | 上次运行 "+(w.last_run||"");}})();
document.getElementById("gaN").textContent = DATA.game.length;

makeList("evList", "evMore", DATA.events, 5, evCard);
makeList("biList", "biMore", DATA.bili, 5, biCard);
makeList("stList", "stMore", DATA.star, 10, limCard);
makeList("gaList", "gaMore", DATA.game, 10, limCard);

// 日历（默认折叠）
document.getElementById("calToggle").onclick = () => {
  const box = document.getElementById("calBox");
  if (box.dataset.done) {
    box.style.display = box.style.display === "none" ? "block" : "none";
    return;
  }
  DATA.cal.forEach(m => {
    const el = document.createElement("div");
    el.className = "cal";
    let h = `<h3 style="margin:2px 0 6px;font-size:13px">${m.y} 年 ${m.m} 月</h3><div class="grid">`;
    ["一","二","三","四","五","六","日"].forEach(w => h += `<div class="wd">${w}</div>`);
    m.cells.forEach(c => {
      if (!c) { h += `<div class="day empty"></div>`; return; }
      const w = c.w && c.w.rain ? `<span class="w">🌧</span>` : (c.w && c.w.snow ? `<span class="w">❄</span>` : "");
      h += `<div class="day ${c.today?"today":""}" title="${(c.ev||[]).join(" / ")}">
        <span>${c.d}</span>${w}${c.fest?`<div class="f">${c.fest}</div>`:""}${(c.ev&&c.ev.length)?`<span class="dot"></span>`:""}</div>`;
    });
    el.innerHTML = h + `</div>`;
    box.appendChild(el);
  });
  box.dataset.done = "1";
  box.style.display = "block";
};

document.getElementById("foot").textContent =
  `天气：中国天气网（更新 ${DATA.weather_updated}）｜演出：天津文旅局批文｜漫展票务：B站会员购｜限量：微博（已过滤 ${DATA.dropped} 条低质）`;
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
