# -*- coding: utf-8 -*-
"""11-27 组装 final_data_1127.json（自选股评分 + 龙头 + 板块 + 指数 + 叙事）"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))

# ============ 读取采集结果 ============
sectors = json.load(open(os.path.join(BASE, "sector_data.json"), encoding="utf-8"))  # 124板块
leads = json.load(open(os.path.join(BASE, "leads_1127.json"), encoding="utf-8"))
stocks_raw = json.load(open(os.path.join(BASE, "stocks_1127.json"), encoding="utf-8"))

sec_today = {s['name']: s['today'] for s in sectors}

def sect_chg_of(name):
    if name is None:
        return None
    return sec_today.get(name)

def ma(c, n):
    return sum(c[:n]) / n

# ============ 个股评分 ============
def compute_stocks():
    results = []
    for st in stocks_raw:
        code, name, is_etf, sector = st['code'], st['name'], st['etf'], st['sector']
        closes = st['closes'] or []
        price = st['price']
        chg = st['chg']
        vr = st['vr'] if st['vr'] is not None else 1.0
        if price is None or chg is None or len(closes) < 5:
            continue
        sc = sect_chg_of(sector)
        ma5 = ma(closes, 5); ma10 = ma(closes, 10); ma20 = ma(closes, 20)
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
        trend30 = {65: 30, 55: 24, 45: 18, 30: 12}[trend65]
        up = chg > 0
        if up and vr >= 1: vol = 20
        elif up and vr < 1: vol = 15
        elif (not up) and vr < 1: vol = 12
        else: vol = 8
        if chg > 5: st_ = 20
        elif chg > 2: st_ = 15
        elif chg > 0: st_ = 10
        else: st_ = 5
        if is_etf or sc is None: sec = 10
        elif sc > 0.5: sec = 15
        elif sc > -1.0: sec = 10
        else: sec = 5
        dist = (price - stop) / stop * 100
        if dist > 5: risk = 15
        elif dist > 2: risk = 10
        else: risk = 5
        total = trend30 + vol + st_ + sec + risk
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
            "ma5": round(ma5, 3), "ma10": round(ma10, 3), "ma20": round(ma20, 3),
            "pos": pos, "stop": stop, "dist": round(dist, 1),
            "dims": {"trend": trend30, "vol": vol, "strength": st_, "sector": sec, "risk": risk},
            "total": total, "grade": grade,
            "sector": sector, "sect_chg": sc, "vr": vr,
        })
    results.sort(key=lambda x: -x['total'])
    return results

stocks_out = compute_stocks()
print("=== 个股评分（按总分降序）===")
for r in stocks_out:
    print(f'{r["name"]:12s} {r["price"]:>7} {r["chg"]:>6}% {r["pos"]:12s} 止损={r["stop"]:>7} 总分={r["total"]:>3} {r["grade"]}级 {r["sector"]}({r["sect_chg"]})')

# ============ 龙头/领跌映射 ============
def lmap(key):
    m = {}
    for name, v in leads.get(key, {}).items():
        if v and v[0]:
            m[name] = (v[0], v[1])
    return m

today_lead_map = lmap('today_leads')
today_down_map = lmap('today_downs')
period_map = {p: lmap(p) for p in ['w1', 'm1', 'm3', 'm6']}

def top_sectors(key, n):
    valid = [s for s in sectors if s.get(key) is not None]
    valid.sort(key=lambda x: -x[key])
    return valid[:n]

# ============ 周期龙头（1周/1月/3月/6月） ============
LEADERS = {}
for key in ["w1", "m1", "m3", "m6"]:
    rows = []
    for b in top_sectors(key, 6):
        n = b['name']
        ld = period_map[key].get(n, ('', None))
        rows.append({"name": n, "v": b[key],
                     "ld": ld[0] if ld[0] else "", "lc": ld[1] if ld[1] is not None else None})
    LEADERS[key] = rows
    print(f"\n=== {key} 龙头 ===")
    for r in rows:
        print(f'  {r["name"]:14s} {r["v"]:>7}% 龙头={r["ld"]} {r["lc"]}%')

def build_today(up=True):
    src = top_sectors('today', 10) if up else sorted([s for s in sectors if s.get('today') is not None], key=lambda x: x['today'])[:10]
    rows = []
    for b in src:
        n = b['name']
        if up:
            ld = today_lead_map.get(n, ('', None))
        else:
            ld = today_down_map.get(n, ('', None))
        rows.append({
            "name": n, "today": b['today'], "w1": b['w1'], "m1": b['m1'], "m3": b['m3'], "m6": b['m6'],
            "ld": ld[0] if ld[0] else "", "lc": ld[1] if ld[1] is not None else None,
        })
    return rows

TODAY_SECTORS = build_today(True)
SECTOR_DOWN = build_today(False)
print("\n=== 当天热点 ===")
for r in TODAY_SECTORS:
    print(f'  {r["name"]:14s} {r["today"]:>7}% 领涨={r["ld"]} {r["lc"]}%')
print("\n=== 当天跌幅榜 ===")
for r in SECTOR_DOWN:
    print(f'  {r["name"]:14s} {r["today"]:>7}% 领跌={r["ld"]} {r["lc"]}%')

# ============ 指数 / 国际 / 涨跌分布 / 炸板 ============
INDEX = [
    ("上证指数", "000001", "3606.49", 3.73),
    ("深证成指", "399001", "10814.02", 7.24),
    ("创业板指", "399006", "2443.96", 11.61),
    ("科创50", "000688", "1346.25", 15.07),
    ("北证50", "899050", "851.79", 13.20),
]
INTL = [
    {"market": "美股", "items": [
        {"name": "道琼斯", "price": "50,182.95", "chg": 0.33},
        {"name": "标普500", "price": "7,182.78", "chg": -0.25},
        {"name": "纳斯达克", "price": "23,585.80", "chg": -0.62}]},
    {"market": "港股", "items": [
        {"name": "恒生指数", "price": "22,694.77", "chg": 2.11},
        {"name": "恒生科技", "price": "3,637.88", "chg": 6.45},
        {"name": "国企指数", "price": "7,644.18", "chg": 2.01}]},
    {"market": "日股", "items": [{"name": "日经225", "price": "58,711.11", "chg": 2.11}]},
    {"market": "韩股", "items": [{"name": "KOSPI", "price": "4,915.68", "chg": 4.34}]},
]
up = 5382; down = 181; flat = 15; total = up + down + flat
zt = 417; dt = 0; zb = 42
up_ratio = round(up / total * 100, 1)
feng_rate = round(zt / (zt + zb) * 100, 1) if (zt + zb) else 0
DIST = [
    {"tag": "涨停", "n": zt, "c": "up"},
    {"tag": "上涨", "n": up - zt, "c": "up"},
    {"tag": "平盘", "n": flat, "c": "flat"},
    {"tag": "下跌", "n": down - dt, "c": "down"},
    {"tag": "跌停", "n": dt, "c": "down"},
]
ZB = ["大亚圣象","永泰运","联合精密","楚环科技","宝鹰股份","中材科技","新里程","启明信息","建设工业","高乐股份","凯撒文化","西子洁能","威星智能","三晖电气","祥鑫科技","瑞玛精密","大洋生物","阿石创","朗特智能","通用电梯","宁波方正","正强股份","鸿富诚","华升股份","江西长运","江苏有线","奥康国际","合锻智能","恒银科技","海星股份","海鸥股份","亿嘉和","火炬电子","雪龙集团","艾华集团","正和生态","宏柏新材","高凯技术","宇树科技-W","大业股份","城市传媒","中京电子"]

market_score = 88
emotion = "亢奋"
emotion_desc = "全线大涨 · 涨停417 · 普涨96%"

NOTES = {
    "plan": "全线放量大涨、普涨亢奋日。上证+3.73%收复3600、深证+7.24%、创业板+11.61%、科创50+15.07%、北证50+13.20%，五大指数集体大涨，上涨5382家/下跌181家（上涨占比96.5%），涨停417家vs跌停0家，题材与科技全面爆发。成交2.00万亿较前日1.32万亿大幅放量，量价齐升。操作上可顺势提升仓位至5-6成、聚焦主线：半导体/元件/通信设备/软件开发等科技成长（今日+11%~15%）与数字媒体/影视院线等传媒是当前最强主线，可逢分歧低吸；银行（国有大行/股份制/城商行）今日逆势回调（-1%~-2%），属强势板块的获利回吐，仍是中线底仓、回调是加仓机会。切忌在普涨亢奋中盲目追高涨停，注意涨停417家后高位分歧风险，保留部分现金应对回踩。",
    "scenarios": [
        {"t": "乐观", "txt": "主线延续放量：半导体/通信设备/软件开发等科技主线继续扩散、量能维持2万亿以上，涨停维持高位、跌停仍稀少，指数再创新高，可持股待涨、聚焦龙头。"},
        {"t": "中性", "txt": "高位震荡分化：普涨后进入分化，涨停家数回落、炸板增多，科技主线内部轮动，维持5成仓位波段、去弱留强。"},
        {"t": "悲观", "txt": "亢奋见顶回调：涨停高位后快速退潮、炸板激增，创业板/科创50放量滞涨或冲高回落，前期大涨的题材补跌，需减仓锁定利润、防范回撤。"},
    ],
    "insight": "短线（1周）主线是元件+14.61%/通信设备+12.60%/数字媒体+11.67%/渔业+11.31%/自动化设备+10.54%；中期（1月）主线仍是渔业+10.81%/黑色家电+9.48%/数字媒体+9.06%/影视院线+5.86%/小家电+5.71%；3月维度国有大行+19.82%/出版+17.47%/影视院线+14.40%/数字媒体+11.95%；6月维度国有大行+28.39%/股份制银行+14.98%/城商行+12.49%/出版+10.28%。当天半导体+15.00%/电子化学品+14.74%/软件开发+11.46%/元件+11.35%/通信设备+11.35%科技全面爆发，国有大型银行-2.17%/渔业-1.59%/股份制银行-1.06%逆势回调（前期强势板块获利回吐）。外围美股感恩节休市（道指+0.33%/标普-0.25%/纳指-0.62%为前收），港股大涨（恒指+2.11%/恒生科技+6.45%）、日经+2.11%/KOSPI+4.34%，全球风险偏好回暖，A股放量普涨。",
    "emotion_note": "涨停417家vs跌停0家，涨停数量创近期天量、跌停罕见清零，上涨5382家/下跌181家（上涨占比96.5%），是典型的「放量普涨、情绪亢奋」高潮日；炸板42家、封板率约90.9%（封板意愿强）。资金全面涌入半导体（凯德石英+21.65%）、软件开发（艾融软件+30%）、通信设备、元件等科技成长，银行/渔业等前期强势防御板块逆势回调，情绪处于亢奋高潮期，需警惕涨停天量后的高位分歧与获利回吐风险。",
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
    "date_label": "2026-11-27 周五 收盘快照",
    "amount": "2.00",
    "notes": NOTES,
}
json.dump(final, open(os.path.join(BASE, "final_data_1127.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n已保存 final_data_1127.json")
print("涨跌:", up, down, flat, "上涨占比", up_ratio, "%", "涨停", zt, "跌停", dt, "炸板", zb, "封板率", feng_rate, "%")
print("market_score =", market_score, "emotion =", emotion, "amount =", final["amount"], "万亿")
print("自选股评分条数:", len(stocks_out))
