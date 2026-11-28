# -*- coding: utf-8 -*-
"""11-23 组装 final_data_1123.json（复用 11-20 的 closes，前置今日收盘价）"""
import json, os, ast, base64

BASE = os.path.dirname(os.path.abspath(__file__))

# ---- 1. 从 assemble_1120.py 解析出 11-20 的 STOCKS（避免重抄 30 日收盘价）----
src = open(os.path.join(BASE, "assemble_1120.py"), encoding="utf-8").read()
tree = ast.parse(src)
old_stocks = None
for node in tree.body:
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "STOCKS" for t in node.targets):
        old_stocks = ast.literal_eval(node.value)
        break
assert old_stocks, "未能解析 STOCKS"
old = {s[0]: s for s in old_stocks}

# ---- 2. 今日行情（21只自选股：price, chg, vr） ----
TODAY = {
    "sh600038": (24.4, 1.79, 0.80),
    "sh601318": (53.7, -3.17, 1.39),
    "sh600900": (31.35, -0.85, 1.19),
    "sh600115": (3.48, 1.16, 0.90),
    "sz300357": (22.0, 4.07, 1.68),
    "sz000858": (72.49, -0.08, 0.82),
    "sz300682": (7.53, 2.31, 1.33),
    "sh513100": (2.05, -1.16, 2.14),
    "sh513180": (0.44, 0.23, 1.67),
    "sh600293": (3.23, 4.53, 1.04),
    "sz159227": (0.808, 2.15, 0.92),
    "sh512070": (0.75, -1.19, 0.63),
    "sz002415": (35.15, -0.28, 0.81),
    "sh603259": (146.55, 4.08, 1.24),
    "sh600276": (47.71, 1.51, 1.07),
    "sh600298": (38.43, 0.21, 1.15),
    "sz300059": (18.62, 1.14, 1.38),
    "sz002627": (6.07, -0.33, 1.29),
    "sz000001": (12.34, 0.98, 1.37),
    "sh688981": (121.6, -3.08, 0.94),
    "sh600584": (50.31, 0.22, 0.94),
}

# ---- 3. 板块今日涨幅（用于 sect_chg）----
sectors = json.load(open(os.path.join(BASE, "sector_data.json"), encoding="utf-8"))
sec_today = {s['name']: s['today'] for s in sectors}

def sect_chg_of(name):
    if name is None:
        return None
    if name in sec_today:
        return sec_today[name]
    return None

# ---- 4. 组装 11-23 STOCKS ----
STOCKS = []
for code, name, is_etf, _p, _c, _v, sector, _sc, closes in old_stocks:
    price, chg, vr = TODAY[code]
    new_closes = [price] + list(closes[:-1])
    STOCKS.append((code, name, is_etf, price, chg, vr, sector, sect_chg_of(sector), new_closes))

def ma(c, n):
    return sum(c[:n]) / n

def compute_stocks():
    results = []
    for code, name, is_etf, price, chg, vr, sector, sect_chg, closes in STOCKS:
        ma5 = ma(closes,5); ma10 = ma(closes,10); ma20 = ma(closes,20)
        above5 = price > ma5; above10 = price > ma10; above20 = price > ma20
        if above5 and above10 and above20:
            pos = "5/10/20上方"; trend65 = 65
        elif above5 and above10 and not above20:
            pos = "5/10上方"; trend65 = 55
        elif above20 and not (above5 and above10):
            pos = "20日线上"; trend65 = 45
        else:
            pos = "全线下方"; trend65 = 30
        low20 = min(closes[:20])
        if not above20:
            stop = round(low20, 2)
        elif above5 and above10:
            stop = round(ma10, 2)
        else:
            stop = round(ma20, 2)
        trend30 = {65:30, 55:24, 45:18, 30:12}[trend65]
        up = chg > 0
        if up and vr >= 1: vol = 20
        elif up and vr < 1: vol = 15
        elif (not up) and vr < 1: vol = 12
        else: vol = 8
        if chg > 5: st = 20
        elif chg > 2: st = 15
        elif chg > 0: st = 10
        else: st = 5
        if is_etf or sect_chg is None: sec = 10
        elif sect_chg > 0.5: sec = 15
        elif sect_chg > -1.0: sec = 10
        else: sec = 5
        dist = (price - stop) / stop * 100
        if dist > 5: risk = 15
        elif dist > 2: risk = 10
        else: risk = 5
        total = trend30 + vol + st + sec + risk
        if chg > 2 and (above5 and above10 and above20):
            grade = "A"
        elif (above5 and above10 and above20) or (above20 and -2 <= chg <= 2):
            grade = "B"
        elif (not above20) and chg >= -2:
            grade = "C"
        else:
            grade = "D"
        results.append({
            "code": code, "name": name, "etf": is_etf,
            "price": price, "chg": chg,
            "ma5": round(ma5,3), "ma10": round(ma10,3), "ma20": round(ma20,3),
            "pos": pos, "stop": stop, "dist": round(dist,1),
            "dims": {"trend": trend30, "vol": vol, "strength": st, "sector": sec, "risk": risk},
            "total": total, "grade": grade,
            "sector": sector, "sect_chg": sect_chg, "vr": vr,
        })
    results.sort(key=lambda x: -x['total'])
    return results

stocks_out = compute_stocks()
print("=== 个股评分（按总分降序）===")
for r in stocks_out:
    print(f'{r["name"]:12s} {r["price"]:>7} {r["chg"]:>6}% {r["pos"]:10s} 止损={r["stop"]:>7} 总分={r["total"]} {r["grade"]}级 {r["sector"]}({r["sect_chg"]})')

# ---- 5. 板块龙头/领跌 ----
sm = {s['name']: s for s in sectors}

# 当天领涨股（data_sector ranking leader 字段）
today_lead = {
    "数字媒体": ("凡拓数创", 20.00),
    "影视院线": ("幸福蓝海", 11.51),
    "电机Ⅱ": ("华阳智能", 20.00),
    "自动化设备": ("宇树科技-W", 20.00),
    "渔业": ("好当家", 10.14),
    "家电零部件Ⅱ": ("同星科技", 20.00),
    "通信设备": ("天孚通信", 13.82),
    "塑料": ("瑞丰高材", 20.00),
    "贵金属": ("晓程科技", 10.04),
    "通用设备": ("汉威科技", 20.01),
}

leads = json.load(open(os.path.join(BASE, "lead_result_1123.json"), encoding="utf-8"))
def lead_map():
    m = {}
    for r in leads:
        if not r.get('ok') or not r.get('name'):
            continue
        try:
            chg = float(r['chg']) if r.get('chg') not in (None, '') else None
        except (ValueError, TypeError):
            chg = None
        if r['dir'] == 'down':
            key = ('down', r['sector'])
        else:
            period_key = {"近1周":"w1","近1个月":"m1","近3个月":"m3","近6个月":"m6"}
            key = (period_key.get(r['period'],''), r['sector'])
        m[key] = (r['name'], chg)
    return m
leadm = lead_map()

def shortname(full):
    return full.replace("Ⅱ", "")

def top_sectors(key, n):
    valid = [s for s in sectors if s.get(key) is not None]
    valid.sort(key=lambda x: -x[key])
    return valid[:n]

LEADERS = {}
for key in ["w1","m1","m3","m6"]:
    rows = []
    for b in top_sectors(key, 6):
        n = b['name']
        ld = leadm.get((key, shortname(n)))
        rows.append({"name": n, "v": b[key],
                     "ld": ld[0] if ld else "", "lc": ld[1] if ld else None})
    LEADERS[key] = rows
    print(f"\n=== {key} 龙头 ===")
    for r in rows:
        print(f'  {r["name"]:12s} {r["v"]:>6}% 龙头={r["ld"]} {r["lc"]}%')

def build_today(up=True):
    src = top_sectors('today', 10) if up else sorted(sectors, key=lambda x: x['today'])[:10]
    rows = []
    for b in src:
        n = b['name']
        if up:
            ld = today_lead.get(n)
        else:
            ld = leadm.get(('down', shortname(n)))
        rows.append({
            "name": n, "today": b['today'], "w1": b['w1'], "m1": b['m1'], "m3": b['m3'], "m6": b['m6'],
            "ld": ld[0] if ld else "", "lc": ld[1] if ld else None,
        })
    return rows

TODAY_SECTORS = build_today(True)
SECTOR_DOWN = build_today(False)
print("\n=== 当天热点 ===")
for r in TODAY_SECTORS:
    print(f'  {r["name"]:12s} {r["today"]:>6}% 龙头={r["ld"]} {r["lc"]}%')
print("\n=== 当天跌幅榜 ===")
for r in SECTOR_DOWN:
    print(f'  {r["name"]:12s} {r["today"]:>6}% 领跌={r["ld"]} {r["lc"]}%')

# ---- 6. 指数/国际/涨跌分布/炸板 ----
INDEX = [
    ("上证指数", "000001", "3538.95", 0.15),
    ("深证成指", "399001", "10454.37", 1.93),
    ("创业板指", "399006", "2280.20", 3.08),
    ("科创50", "000688", "1227.89", -0.26),
    ("北证50", "899050", "795.38", 4.67),
]
INTL = [
    {"market":"美股","items":[
        {"name":"道琼斯","price":"48,147.33","chg":-1.93},
        {"name":"标普500","price":"6,910.39","chg":-3.70},
        {"name":"纳斯达克","price":"22,617.73","chg":-5.28}]},
    {"market":"港股","items":[
        {"name":"恒生指数","price":"22,383.74","chg":-0.12},
        {"name":"恒生科技","price":"3,508.00","chg":-0.09},
        {"name":"国企指数","price":"7,527.98","chg":-0.35}]},
    {"market":"日股","items":[{"name":"日经225","price":"56,436.65","chg":-5.06}]},
    {"market":"韩股","items":[{"name":"KOSPI","price":"4,708.54","chg":-3.31}]},
]
up = 4658; down = 783; flat = 140; total = up + down + flat
zt = 152; dt = 7; zb = 24
up_ratio = round(up / total * 100, 1)
feng_rate = round(zt / (zt + zb) * 100, 1) if (zt + zb) else 0
DIST = [
    {"tag":"涨停","n":zt,"c":"up"},
    {"tag":"上涨","n":up-zt,"c":"up"},
    {"tag":"平盘","n":flat,"c":"flat"},
    {"tag":"下跌","n":down-dt,"c":"down"},
    {"tag":"跌停","n":dt,"c":"down"},
]
ZB = ["方正电机","大东南","双环传动","索菱股份","宇晶股份","雷赛智能","鑫铂股份","曼卡龙","奥雅股份","逸豪新材","返利科技","龙溪股份"]

market_score = 74
emotion = "亢奋"
emotion_desc = "涨停潮普涨 · 超跌反攻 · 防御补跌"

NOTES = {
    "plan": "普涨反弹日，情绪显著修复（涨停152家 vs 跌停仅7家、上涨占比83.5%）。前期极致冰点后的超跌反攻，数字媒体+9.18%/影视院线+6.91%/自动化设备+6.60%等题材领涨，银行/保险/白酒/煤炭等前期抱团防御板块补跌（跷跷板）。可小幅提升仓位至3-5成，聚焦超跌科技与题材（数字媒体/元件/通信设备/半导体）做短线反攻；但上证仅+0.15%、科创50-0.26%显示权重与高贝塔分化，反弹持续性存疑，不宜追高，注意量能能否延续（今日1.55万亿，较冰点日1.42万亿温和放量）。防御红利（国有大行/电力）短期回调，可作为中线底仓逢低关注。",
    "scenarios": [
        {"t":"乐观","txt":"反弹延续：量能持续放大、涨停家数维持高位，题材主线扩散（数字媒体/影视院线→科技成长），指数放量收复关键位，可加仓至5成博趋势反转。"},
        {"t":"中性","txt":"缩量震荡：普涨后分歧加大，权重与题材轮动，涨停回落但仍>跌停，保持3-5成仓位波段操作，不追高。"},
        {"t":"悲观","txt":"反弹夭折：次日冲高回落、涨停大幅减少，量能萎缩，上证跌破3500，说明仅是超跌反抽，需再度减仓防守。"},
    ],
    "insight": "短线（1周）主线是元件+2.76%/渔业+2.74%/白色家电+1.87%/国有大行+1.80%；中期（1月/3月）强势主线仍是白色家电（1月+10.36%）、国有大行（3月+19.34%）、数字媒体（3月+19.15%）、养殖业（3月+12.83%）；6月维度国有大行+25.83%/医疗服务+15.68%/股份制银行+13.96%持续走强。今日为冰点后的普涨反攻：数字媒体+9.18%/影视院线+6.91%/电机Ⅱ+6.78%领涨，科技/传媒/题材全面反弹；保险Ⅱ-2.86%/白酒Ⅱ-1.98%/乘用车-1.53%领跌，防御板块补跌。国际方面美股周五仍重挫（纳指-5.28%）、日经-5.06%，A股独立反弹属超跌修复。",
    "emotion_note": "涨停152家 vs 跌停7家，涨停家数远超跌停，是典型涨停潮；上涨4658家/下跌783家（上涨占比83.5%），为近期极端普涨；炸板24家、封板率约86.4%。今日为极致冰点后的普涨反攻日：数字媒体/影视院线/自动化设备等超跌题材领涨，银行/保险/白酒/煤炭等前期抱团防御补跌（跷跷板切换），情绪从冰点快速修复至亢奋，但上证与科创50偏弱显示反弹结构分化，需观察持续性。",
}

final = {
    "leaders": LEADERS,
    "today_sectors": TODAY_SECTORS,
    "sector_down": SECTOR_DOWN,
    "intl": INTL,
    "dist": DIST,
    "zb": ZB,
    "stocks": stocks_out,
    "breadth": {"up": up, "down": down, "flat": flat, "total": total, "up_ratio": up_ratio},
    "pools": {"zt": zt, "dt": dt, "zb": zb, "feng_rate": feng_rate},
    "market_score": market_score,
    "emotion": emotion,
    "emotion_desc": emotion_desc,
    "index": INDEX,
    "date_label": "2026-11-23 周一 收盘快照",
    "amount": "1.55",
    "notes": NOTES,
}
json.dump(final, open(os.path.join(BASE, "final_data_1123.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n已保存 final_data_1123.json")
print("涨跌:", up, down, flat, "上涨占比", up_ratio, "%", "涨停", zt, "跌停", dt, "炸板", zb, "封板率", feng_rate, "%")
print("market_score =", market_score, "emotion =", emotion)
