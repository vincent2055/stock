# -*- coding: utf-8 -*-
"""修正 stock_daily 历史均线/评分：重建各日期正确 closes（最新在前）重算，生成 UPDATE SQL。"""
import urllib.request, json, time

UA = {'Referer': 'https://quote.eastmoney.com', 'User-Agent': 'Mozilla/5.0'}

# (date, code, etf, price, chg, vr, sector, sect_chg)  —— 来自云端 stock_daily（price/chg/vr/sect_chg 正确）
ROWS = [
("2026-11-18","sh512070",True,0.753,-0.13,0.37,"证券保险",None),
("2026-11-18","sh513100",True,2.167,0.05,0.35,"美股科技",None),
("2026-11-18","sh513180",True,0.467,-1.06,1.54,"恒生科技",None),
("2026-11-18","sh600038",False,25.210,-3.82,1.15,"航空装备Ⅱ",-4.39),
("2026-11-18","sh600115",False,3.440,-1.15,1.14,"航空机场",-0.64),
("2026-11-18","sh600276",False,46.900,-1.59,1.13,"化学制药",-1.36),
("2026-11-18","sh600293",False,3.450,-0.29,0.81,"玻璃玻纤",1.54),
("2026-11-18","sh600298",False,37.960,-0.13,0.72,"调味发酵品Ⅱ",0.38),
("2026-11-18","sh600584",False,52.960,1.89,0.97,"半导体",1.59),
("2026-11-18","sh600900",False,30.680,0.26,0.96,"电力",0.51),
("2026-11-18","sh601318",False,54.400,-0.46,0.84,"保险Ⅱ",-0.28),
("2026-11-18","sh603259",False,144.110,-1.34,1.03,"医疗服务",-2.30),
("2026-11-18","sh688981",False,115.100,1.45,1.01,"半导体",1.59),
("2026-11-18","sz000001",False,12.200,-0.41,0.83,"股份制银行Ⅱ",-0.61),
("2026-11-18","sz000858",False,73.360,-0.84,0.82,"白酒Ⅱ",-1.11),
("2026-11-18","sz002415",False,35.290,0.03,0.73,"计算机设备",0.46),
("2026-11-18","sz002627",False,6.440,-1.08,1.08,"旅游及景区",-1.77),
("2026-11-18","sz159227",True,0.844,-4.20,1.38,"航空航天",None),
("2026-11-18","sz300059",False,18.380,0.05,0.86,"证券Ⅱ",-0.40),
("2026-11-18","sz300357",False,21.240,-1.58,0.80,"生物制品",-0.48),
("2026-11-18","sz300682",False,8.030,-0.50,0.99,"软件开发",0.09),
("2026-11-20","sh512070",True,0.759,0.26,0.78,"证券保险",None),
("2026-11-20","sh513100",True,2.074,-4.64,2.10,"美股科技",None),
("2026-11-20","sh513180",True,0.439,-3.73,1.27,"恒生科技",None),
("2026-11-20","sh600038",False,23.970,-4.12,1.02,"航空装备Ⅱ",-4.66),
("2026-11-20","sh600115",False,3.440,-2.27,1.02,"航空机场",-1.68),
("2026-11-20","sh600276",False,47.000,0.26,1.35,"化学制药",-3.37),
("2026-11-20","sh600293",False,3.090,-4.33,0.77,"玻璃玻纤",-3.15),
("2026-11-20","sh600298",False,38.350,-0.80,1.21,"调味发酵品Ⅱ",-0.96),
("2026-11-20","sh600584",False,50.200,-9.50,1.25,"半导体",-4.91),
("2026-11-20","sh600900",False,31.620,2.40,1.88,"电力",0.11),
("2026-11-20","sh601318",False,55.460,1.46,2.21,"保险Ⅱ",1.23),
("2026-11-20","sh603259",False,140.800,-2.49,1.50,"医疗服务",-3.39),
("2026-11-20","sh688981",False,125.460,2.63,1.15,"半导体",-4.91),
("2026-11-20","sz000001",False,12.220,1.50,1.19,"股份制银行Ⅱ",1.18),
("2026-11-20","sz000858",False,72.550,-1.16,1.28,"白酒Ⅱ",0.41),
("2026-11-20","sz002415",False,35.250,-1.29,0.88,"计算机设备",-4.62),
("2026-11-20","sz002627",False,6.090,-3.79,1.12,"旅游及景区",-4.35),
("2026-11-20","sz159227",True,0.791,-4.93,0.88,"航空航天",None),
("2026-11-20","sz300059",False,18.410,0.22,1.57,"证券Ⅱ",-0.38),
("2026-11-20","sz300357",False,21.140,-0.75,1.36,"生物制品",-3.96),
("2026-11-20","sz300682",False,7.360,-5.64,1.43,"软件开发",-3.66),
("2026-11-26","sh512070",True,0.735,-1.08,0.75,"证券保险",None),
("2026-11-26","sh513100",True,2.073,1.17,1.02,"美股科技",None),
("2026-11-26","sh513180",True,0.430,1.42,0.72,"恒生科技",None),
("2026-11-26","sh600038",False,23.700,-1.86,0.90,"航空装备Ⅱ",-1.83),
("2026-11-26","sh600115",False,3.280,-4.93,1.44,"航空机场",-3.43),
("2026-11-26","sh600276",False,47.350,-0.73,0.72,"化学制药",-0.92),
("2026-11-26","sh600293",False,2.980,1.71,0.82,"玻璃玻纤",1.14),
("2026-11-26","sh600298",False,37.670,-1.28,0.70,"调味发酵品Ⅱ",-1.30),
("2026-11-26","sh600584",False,47.800,1.29,0.68,"半导体",-1.10),
("2026-11-26","sh600900",False,31.800,-0.50,0.71,"电力",-0.01),
("2026-11-26","sh601318",False,54.580,-0.55,0.57,"保险Ⅱ",-0.61),
("2026-11-26","sh603259",False,147.000,2.95,0.99,"医疗服务",0.98),
("2026-11-26","sh688981",False,116.500,-4.51,0.73,"半导体",-1.10),
("2026-11-26","sz000001",False,12.450,0.40,0.81,"股份制银行Ⅱ",0.47),
("2026-11-26","sz000858",False,71.200,-0.57,0.76,"白酒Ⅱ",-0.66),
("2026-11-26","sz002415",False,33.190,-2.98,1.13,"计算机设备",-1.28),
("2026-11-26","sz002627",False,5.950,-1.82,1.11,"旅游及景区",-0.93),
("2026-11-26","sz159227",True,0.777,-1.65,0.86,"航空航天",None),
("2026-11-26","sz300059",False,17.530,-1.07,0.80,"证券Ⅱ",-1.15),
("2026-11-26","sz300357",False,22.060,-2.22,0.91,"生物制品",-2.80),
("2026-11-26","sz300682",False,7.090,-0.70,0.93,"软件开发",-1.54),
("2026-11-27","sh512070",True,0.769,4.63,1.43,"证券保险",None),
("2026-11-27","sh513100",True,2.108,1.69,0.30,"美股科技",None),
("2026-11-27","sh513180",True,0.454,5.58,1.07,"恒生科技",None),
("2026-11-27","sh600038",False,25.100,5.91,1.38,"航空装备Ⅱ",8.31),
("2026-11-27","sh600115",False,3.310,0.91,1.35,"航空机场",1.27),
("2026-11-27","sh600276",False,48.870,3.21,1.20,"化学制药",5.84),
("2026-11-27","sh600293",False,3.090,3.69,1.03,"玻璃玻纤",6.67),
("2026-11-27","sh600298",False,37.480,-0.50,1.40,"调味发酵品Ⅱ",2.87),
("2026-11-27","sh600584",False,52.580,10.00,1.23,"半导体",15.00),
("2026-11-27","sh600900",False,31.220,-1.82,1.21,"电力",3.89),
("2026-11-27","sh601318",False,55.010,0.79,1.02,"保险Ⅱ",2.50),
("2026-11-27","sh603259",False,153.990,4.76,1.23,"医疗服务",8.20),
("2026-11-27","sh688981",False,134.420,15.38,1.57,"半导体",15.00),
("2026-11-27","sz000001",False,12.230,-1.77,1.12,"股份制银行Ⅱ",-1.06),
("2026-11-27","sz000858",False,72.550,1.90,1.19,"白酒Ⅱ",2.93),
("2026-11-27","sz002415",False,34.260,3.22,1.33,"计算机设备",10.21),
("2026-11-27","sz002627",False,6.310,6.05,1.73,"旅游及景区",2.85),
("2026-11-27","sz159227",True,0.838,7.85,1.83,"航空航天",None),
("2026-11-27","sz300059",False,19.130,9.13,2.35,"证券Ⅱ",6.15),
("2026-11-27","sz300357",False,23.270,5.49,1.08,"生物制品",7.17),
("2026-11-27","sz300682",False,7.990,12.69,1.87,"软件开发",11.46),
]

def get(url, retries=3):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=20).read().decode('utf-8'))
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(0.5 + i * 0.5)

def secid(code):
    return ('1.' if code.startswith('sh') else '0.') + code[2:]

# 拉全量 K 线（升序 [(date, close)]）
cache = {}
def get_closes(code):
    if code in cache:
        return cache[code]
    sid = secid(code)
    d = get(f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={sid}&klt=101&fqt=1&beg=20260401&end=20991231&fields1=f1,f2,f3&fields2=f51,f53')
    out = []
    if d and d.get('data') and d['data'].get('klines'):
        out = [(k.split(',')[0], float(k.split(',')[1])) for k in d['data']['klines']]
    cache[code] = out
    time.sleep(0.05)
    return out

def compute(price, chg, vr, sect_chg, is_etf, closes):
    """closes 最新在前"""
    ma5 = sum(closes[:5])/5; ma10 = sum(closes[:10])/10; ma20 = sum(closes[:20])/20
    a5 = price > ma5; a10 = price > ma10; a20 = price > ma20
    if a5 and a10 and a20: pos = "5/10/20上方"; t65 = 65
    elif a5 and a10 and not a20: pos = "5/10上方"; t65 = 55
    elif a20 and not (a5 and a10): pos = "20日线上"; t65 = 45
    else: pos = "全线下方"; t65 = 30
    low20 = min(closes[:20])
    if not a20: stop = round(low20, 2)
    elif a5 and a10: stop = round(ma10, 2)
    else: stop = round(ma20, 2)
    trend30 = {65:30, 55:24, 45:18, 30:12}[t65]
    up = chg > 0
    if up and vr >= 1: vol = 20
    elif up and vr < 1: vol = 15
    elif (not up) and vr < 1: vol = 12
    else: vol = 8
    if chg > 5: st_ = 20
    elif chg > 2: st_ = 15
    elif chg > 0: st_ = 10
    else: st_ = 5
    if is_etf or sect_chg is None: sec = 10
    elif sect_chg > 0.5: sec = 15
    elif sect_chg > -1.0: sec = 10
    else: sec = 5
    dist = (price - stop)/stop*100
    if dist > 5: risk = 15
    elif dist > 2: risk = 10
    else: risk = 5
    total = trend30 + vol + st_ + sec + risk
    if chg > 2 and (a5 and a10 and a20): grade = "A"
    elif (a5 and a10 and a20) or (a20 and -2 <= chg <= 2): grade = "B"
    elif (not a20) and chg >= -2: grade = "C"
    else: grade = "D"
    dims = {"trend": trend30, "vol": vol, "strength": st_, "sector": sec, "risk": risk}
    return ma5, ma10, ma20, pos, stop, round(dist,1), total, grade, dims

def q(v):
    if v is None: return "NULL"
    if isinstance(v, bool): return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)): return repr(v)
    return "'" + str(v).replace("'", "''") + "'"

def jl(obj):
    return "'" + json.dumps(obj, ensure_ascii=False) + "'::jsonb"

# 计算所有修正结果
results = []  # (date, code, ma5, ma10, ma20, pos, stop, dist, total, grade, dims)
for date, code, etf, price, chg, vr, sector, sect_chg in ROWS:
    k = get_closes(code)
    # 截至 date 的 closes（升序），反转最新在前，取最近30
    closes_asc = [(dt, c) for dt, c in k if dt <= date]
    closes = [c for dt, c in reversed(closes_asc)][:30]
    if len(closes) < 5:
        print(f"SKIP {date} {code}: closes不足 {len(closes)}")
        continue
    ma5, ma10, ma20, pos, stop, dist, total, grade, dims = compute(price, chg, vr, sect_chg, etf, closes)
    results.append((date, code, round(ma5,3), round(ma10,3), round(ma20,3), pos, stop, dist, total, grade, dims))

print(f"计算 {len(results)} 条修正结果")

# 生成批量 UPDATE（每天一条 FROM VALUES）
def batch_sql(rows):
    vals = ",\n".join(
        "(" + q(r[0]) + "::date," + q(r[1]) + "," + q(r[2]) + "," + q(r[3]) + "," + q(r[4]) + "," +
        q(r[5]) + "," + q(r[6]) + "," + q(r[7]) + "," + q(r[8]) + "," + q(r[9]) + "," + jl(r[10]) + ")"
        for r in rows
    )
    return ("UPDATE stock_daily AS s SET ma5=v.ma5, ma10=v.ma10, ma20=v.ma20, pos=v.pos, stop=v.stop, "
            "dist=v.dist, total_score=v.total_score, grade=v.grade, dims_json=v.dims_json "
            "FROM (VALUES\n" + vals +
            "\n) AS v(trade_date, code, ma5, ma10, ma20, pos, stop, dist, total_score, grade, dims_json) "
            "WHERE s.trade_date=v.trade_date AND s.code=v.code")

by_date = {}
for r in results:
    by_date.setdefault(r[0], []).append(r)

batch = {d: batch_sql(rows) for d, rows in sorted(by_date.items())}
json.dump(batch, open("fix_stock_batch.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)

print("批量 UPDATE（每天一条）:")
for d, sql in batch.items():
    print(f"  {d}: {len(sql)} chars")

# 预览中直股份各日期修正结果
print("\n=== 预览 中直股份(sh600038) 修正结果 ===")
for r in results:
    if r[1] == "sh600038":
        print(f"[{r[0]}] ma5={r[2]} ma10={r[3]} ma20={r[4]} pos={r[5]} stop={r[6]} total={r[8]} grade={r[9]}")
