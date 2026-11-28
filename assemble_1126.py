# -*- coding: utf-8 -*-
"""11-26 组装 final_data_1126.json（自选股评分 + 龙头 + 板块 + 指数 + 叙事）"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))

# ============ 自选股（21只）行情 + 20日收盘(最新在前) ============
# (code, name, is_etf, price, chg, vr, sector, closes)
STOCKS = [
 ("sh600038","中直股份",False,23.70,-1.86,0.90,"航空装备Ⅱ",
  [23.70,24.15,24.66,24.40,23.97,25.00,25.21,26.21,26.22,26.87,27.33,27.59,27.99,28.60,28.77,27.16,26.70,26.60,25.94,25.65]),
 ("sh601318","中国平安",False,54.58,-0.55,0.57,"保险Ⅱ",
  [54.58,54.88,54.88,53.70,55.46,54.66,54.40,54.65,54.65,53.80,53.33,53.41,54.10,54.60,54.50,54.35,54.01,54.59,53.12,52.80]),
 ("sh600900","长江电力",False,31.80,-0.50,0.71,"电力",
  [31.80,31.96,31.64,31.35,31.62,30.88,30.68,30.60,30.49,29.91,29.61,29.48,29.67,29.83,29.91,29.28,29.67,29.86,29.50,29.74]),
 ("sh600115","中国东航",False,3.28,-4.93,1.44,"航空机场",
  [3.28,3.45,3.48,3.48,3.44,3.52,3.44,3.48,3.50,3.49,3.52,3.56,3.67,3.53,3.56,3.61,3.50,3.43,3.32,3.25]),
 ("sz300357","我武生物",False,22.06,-2.22,0.91,"生物制品",
  [22.06,22.56,22.30,21.75,20.89,21.05,20.99,21.33,21.48,21.44,21.65,21.68,21.87,21.84,22.29,22.74,22.13,21.30,21.29,21.21]),
 ("sz000858","五粮液",False,71.20,-0.57,0.76,"白酒Ⅱ",
  [71.20,71.61,71.35,72.49,72.55,73.40,73.36,73.98,73.70,73.38,72.63,72.39,74.25,74.74,75.34,75.82,75.10,75.55,74.25,74.70]),
 ("sz300682","朗新科技",False,7.09,-0.70,0.93,"软件开发",
  [7.09,7.14,7.48,7.53,7.36,7.80,8.03,8.07,8.18,8.26,8.50,8.73,8.78,8.68,8.82,8.87,8.59,8.48,8.50,8.13]),
 ("sh513100","纳指ETF国泰",True,2.073,1.17,1.02,"美股科技",
  [2.073,2.049,2.131,2.050,2.074,2.175,2.167,2.166,2.189,2.230,2.218,2.233,2.210,2.142,2.158,2.229,2.242,2.197,2.244,2.239]),
 ("sh513180","恒生科技ETF华夏",True,0.430,1.42,0.72,"恒生科技",
  [0.430,0.424,0.432,0.440,0.439,0.456,0.467,0.472,0.478,0.478,0.491,0.505,0.510,0.508,0.510,0.517,0.491,0.481,0.479,0.468]),
 ("sh600293","三峡新材",False,2.98,1.71,0.82,"玻璃玻纤",
  [2.98,2.93,3.13,3.23,3.09,3.23,3.45,3.46,3.64,3.92,4.23,4.31,3.92,3.83,3.68,3.90,3.93,4.00,3.64,3.31]),
 ("sz159227","航空航天ETF华夏",True,0.777,-1.65,0.86,"航空航天",
  [0.777,0.790,0.819,0.808,0.791,0.832,0.844,0.881,0.893,0.935,0.956,0.958,0.961,0.966,0.956,0.969,0.958,0.929,0.929,0.911]),
 ("sh512070","证券保险ETF易方达",True,0.735,-1.08,0.75,"证券保险",
  [0.735,0.743,0.751,0.750,0.759,0.757,0.753,0.754,0.756,0.746,0.743,0.752,0.761,0.762,0.763,0.770,0.767,0.770,0.753,0.731]),
 ("sz002415","海康威视",False,33.19,-2.98,1.13,"计算机设备",
  [33.19,34.21,34.85,35.15,35.25,35.71,35.29,35.28,35.30,34.45,33.88,34.25,34.83,34.67,35.25,35.63,35.17,35.30,34.91,34.55]),
 ("sh603259","药明康德",False,147.00,2.95,0.99,"医疗服务",
  [147.00,142.79,144.30,146.55,140.80,144.39,144.11,146.07,144.41,146.30,150.34,148.70,150.30,150.29,147.00,154.46,148.81,135.28,138.65,142.01]),
 ("sh600276","恒瑞医药",False,47.35,-0.73,0.72,"化学制药",
  [47.35,47.70,47.62,47.71,47.00,46.88,46.90,47.66,48.02,48.07,47.93,48.22,48.55,49.23,50.43,50.19,49.05,49.31,48.69,48.46]),
 ("sh600298","安琪酵母",False,37.67,-1.28,0.70,"调味发酵品Ⅱ",
  [37.67,38.16,38.69,38.43,38.35,38.66,37.96,38.01,37.98,36.70,36.62,36.83,37.47,38.02,38.20,38.65,37.80,37.28,37.08,35.56]),
 ("sz300059","东方财富",False,17.53,-1.07,0.80,"证券Ⅱ",
  [17.53,17.72,18.01,18.62,18.41,18.37,18.38,18.37,18.33,18.29,18.23,18.56,18.78,18.78,18.78,18.98,19.20,18.86,18.71,17.60]),
 ("sz002627","三峡旅游",False,5.95,-1.82,1.11,"旅游及景区",
  [5.95,6.06,5.98,6.07,6.09,6.33,6.44,6.51,6.43,6.44,6.38,6.50,6.47,6.31,6.46,6.59,6.46,6.58,6.49,6.49]),
 ("sz000001","平安银行",False,12.45,0.40,0.81,"股份制银行Ⅱ",
  [12.45,12.40,12.30,12.34,12.22,12.04,12.20,12.25,12.30,12.07,11.79,11.71,11.86,11.89,11.81,11.64,11.74,11.77,11.54,11.64]),
 ("sh688981","中芯国际",False,116.50,-4.51,0.73,"半导体",
  [116.50,122.00,126.51,121.60,125.46,122.25,115.10,113.45,106.44,110.50,111.72,109.31,107.75,109.02,110.90,110.69,111.30,102.11,100.00,96.79]),
 ("sh600584","长电科技",False,47.80,1.29,0.68,"半导体",
  [47.80,47.19,51.22,50.31,50.20,55.47,52.96,51.98,50.50,52.70,54.45,54.40,52.78,52.03,52.51,53.63,51.74,47.04,50.30,49.00]),
]

sectors = json.load(open(os.path.join(BASE, "sector_data.json"), encoding="utf-8"))
sec_today = {s['name']: s['today'] for s in sectors}

def sect_chg_of(name):
    if name is None:
        return None
    return sec_today.get(name)

def ma(c, n):
    return sum(c[:n]) / n

def compute_stocks():
    results = []
    for code, name, is_etf, price, chg, vr, sector, closes in STOCKS:
        sc = sect_chg_of(sector)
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
        if is_etf or sc is None: sec = 10
        elif sc > 0.5: sec = 15
        elif sc > -1.0: sec = 10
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
            "sector": sector, "sect_chg": sc, "vr": vr,
        })
    results.sort(key=lambda x: -x['total'])
    return results

stocks_out = compute_stocks()
print("=== 个股评分（按总分降序）===")
for r in stocks_out:
    print(f'{r["name"]:12s} {r["price"]:>7} {r["chg"]:>6}% {r["pos"]:10s} 止损={r["stop"]:>7} 总分={r["total"]} {r["grade"]}级 {r["sector"]}({r["sect_chg"]})')

# ============ 当天领涨股（data_sector ranking leader 字段） ============
today_lead = {
    "渔业": ("中水渔业", 10.05),
    "贵金属": ("招金黄金", 8.41),
    "元件": ("金禄电子", 19.39),
    "装修装饰Ⅱ": ("*ST建艺", 10.06),
    "油服工程": ("中曼石油", 4.84),
    "通信设备": ("楚天龙", 10.04),
    "造纸": ("岳阳林纸", 10.09),
    "煤炭开采": ("昊华能源", 5.77),
    "工业金属": ("盛达资源", 10.00),
    "焦炭Ⅱ": ("宝泰隆", 4.59),
}

leads = json.load(open(os.path.join(BASE, "lead_result_1126.json"), encoding="utf-8"))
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

# ============ 指数 / 国际 / 涨跌分布 / 炸板 ============
INDEX = [
    ("上证指数", "000001", "3476.88", 0.01),
    ("深证成指", "399001", "10084.04", -0.02),
    ("创业板指", "399006", "2189.82", 0.29),
    ("科创50", "000688", "1169.99", -1.36),
    ("北证50", "899050", "752.44", -0.45),
]
INTL = [
    {"market":"美股","items":[
        {"name":"道琼斯","price":"50,182.95","chg":0.33},
        {"name":"标普500","price":"7,182.78","chg":-0.25},
        {"name":"纳斯达克","price":"23,585.80","chg":-0.62}]},
    {"market":"港股","items":[
        {"name":"恒生指数","price":"22,226.88","chg":1.19},
        {"name":"恒生科技","price":"3,417.38","chg":1.16},
        {"name":"国企指数","price":"7,493.34","chg":1.47}]},
    {"market":"日股","items":[{"name":"日经225","price":"57,499.16","chg":0.86}]},
    {"market":"韩股","items":[{"name":"KOSPI","price":"4,711.21","chg":0.29}]},
]
up = 1766; down = 3642; flat = 173; total = up + down + flat
zt = 70; dt = 9; zb = 29
up_ratio = round(up / total * 100, 1)
feng_rate = round(zt / (zt + zb) * 100, 1) if (zt + zb) else 0
DIST = [
    {"tag":"涨停","n":zt,"c":"up"},
    {"tag":"上涨","n":up-zt,"c":"up"},
    {"tag":"平盘","n":flat,"c":"flat"},
    {"tag":"下跌","n":down-dt,"c":"down"},
    {"tag":"跌停","n":dt,"c":"down"},
]
ZB = ["招金黄金","顺钠股份","高新发展","拓山重工","铖昌科技","南矿集团","西部材料","东方新能","普利特","金一文化","钧达股份","奥士康","安达维尔","金百泽","信邦智能","金杨精密","金禄电子","江钨装备","中毅达","金煤科技","杭齿前进","上海沪工","宏辉果蔬","上海港湾","盛合晶微","家家悦","中京电子","九阳股份","北纬科技"]

market_score = 45
emotion = "分化"
emotion_desc = "指数平盘 · 个股普跌 · 题材局部活跃"

NOTES = {
    "plan": "弱势震荡、结构分化日。指数几乎平盘（上证+0.01%/深证-0.02%），但个股普跌（上涨占比仅31%，跌3642家 vs 涨1766家），涨停70家 vs 跌停9家显示资金极度抱团题材妖股（渔业好当家、元件中京电子等），权重蓝筹与多数中小盘阴跌。成交1.32万亿较前日温和缩量，量能不足支撑普涨。操作上维持3成左右仓位、不追高：聚焦有持续性的主线（渔业/养殖、国有大行红利、数字媒体），规避今日领跌且趋势走坏的航空机场/生物制品/厨卫电器等；银行（国有大行/股份制/城商行）仍是资金避风港与中线底仓，可逢低关注。切忌在缩量分化中追涨停，等待量能重新放大或跌停家数收敛的信号。",
    "scenarios": [
        {"t":"乐观","txt":"主线扩散放量：渔业/养殖、数字媒体等题材主线扩散并带动量能回升，涨停维持高位、跌停收敛，指数放量站上3500，可加仓至5成聚焦主线。"},
        {"t":"中性","txt":"缩量震荡延续：指数窄幅整理、题材快速轮动，涨停与跌停均有限，维持3成仓位波段，控制节奏不追高。"},
        {"t":"悲观","txt":"补跌普跌：题材退潮、涨停大幅减少，指数跌破前低（上证3450），银行防御补跌，情绪转弱，需减仓至轻仓防守。"},
    ],
    "insight": "短线（1周）主线是渔业+19.74%/数字媒体+4.58%/国有大行+3.58%/元件+1.01%；中期（1月/3月）强势主线仍是渔业（1月+21.06%）、小家电（1月+15.05%）、白色家电（1月+8.71%）、国有大行（3月+20.19%）、数字媒体（3月+16.42%）、饮料乳品（3月+10.63%）；6月维度国有大行+28.38%/城商行+14.53%/医疗服务+14.36%/股份制银行+14.08%持续走强。当天渔业+6.58%一枝独秀、贵金属+4.22%/元件+3.10%/煤炭+2.39%资源与避险领涨；航空机场-3.43%/文娱用品-3.34%/生物制品-2.80%领跌，消费医药走弱。外围美股涨跌互现（道指+0.33%创高/纳指-0.62%）、港股反弹（恒指+1.19%），A股呈缩量结构分化。",
    "emotion_note": "涨停70家 vs 跌停9家，涨停远超跌停（7.8倍），但上涨1766家/下跌3642家（上涨占比仅31%），是典型「指数平、个股弱、题材抱团」的结构分化；炸板29家、封板率约70.7%（较前日下降，封板意愿转弱）。资金极致抱团渔业（好当家）、贵金属、元件、通信设备等题材与资源避险，航空机场/生物制品/厨卫电器/个护用品等消费医药补跌，情绪中性偏弱，需警惕题材退潮后的补跌风险。",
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
    "date_label": "2026-11-26 周四 收盘快照",
    "amount": "1.32",
    "notes": NOTES,
}
json.dump(final, open(os.path.join(BASE, "final_data_1126.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n已保存 final_data_1126.json")
print("涨跌:", up, down, flat, "上涨占比", up_ratio, "%", "涨停", zt, "跌停", dt, "炸板", zb, "封板率", feng_rate, "%")
print("market_score =", market_score, "emotion =", emotion)
