# -*- coding: utf-8 -*-
"""pipeline.py — A股复盘数据采集入库统一流水线

完整流程（一条命令跑完）：
  1. 采集：collect_fast.py（板块多周期 + 龙头/领跌 + 自选股21只）
           + 指数 + 涨跌家数 + 涨停/跌停/炸板 + 国际指数 + 成交额
  2. 拆分转换：collect_result.json → sector_data 更新 / leads / stocks
  3. 计算：个股五维评分/分级/止损、板块多周期龙头、当天热点/跌幅榜
  4. 组装：final_data_{MMDD}.json（市场评分/情绪/叙事由规则生成，AI 可后续覆盖）
  5. 生成 SQL：daily_snapshot / sector_daily / stock_daily 的 DELETE + INSERT

用法：python pipeline.py [交易日 YYYY-MM-DD]
  不传日期自动回退到最近交易日（周末/节假日，以上证指数日K线为准）。
"""
import json, os, sys, time, urllib.request, subprocess
from datetime import datetime, date, timedelta
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.abspath(__file__))
UA = {'Referer': 'https://quote.eastmoney.com', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
UT = 'bd1d9ddb04089700cf9c27f6f7426281'

def get(url, retries=3, timeout=20):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode('utf-8'))
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(0.5 + i * 0.5)

def latest_trade_date():
    """推断最近交易日：优先用上证指数日K线最后一天（自动覆盖周末/节假日），
    请求失败时兜底回退到最近工作日（周五）。返回 YYYY-MM-DD。"""
    try:
        end = date.today().strftime('%Y%m%d')
        beg = (date.today() - timedelta(days=20)).strftime('%Y%m%d')  # 20 天足够覆盖最长长假
        url = (f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=1.000001'
               f'&klt=101&fqt=1&beg={beg}&end={end}&fields1=f1,f2,f3&fields2=f51')
        d = get(url)
        if d and d.get('data') and d['data'].get('klines'):
            return d['data']['klines'][-1].split(',')[0]  # 形如 "2026-11-27"
    except Exception:
        pass
    # 兜底：周末回退到周五
    dt = date.today()
    while dt.weekday() >= 5:
        dt -= timedelta(days=1)
    return dt.isoformat()

# ============================================================
# 市场级数据采集
# ============================================================
def collect_index():
    """五大指数点位/涨跌幅/上证成交额（并发）"""
    idx = [
        ("上证指数", "000001", "1.000001"),
        ("深证成指", "399001", "0.399001"),
        ("创业板指", "399006", "0.399006"),
        ("科创50", "000688", "1.000688"),
        ("北证50", "899050", "0.899050"),
    ]
    def one(item):
        name, code, secid = item
        d = get(f'http://push2.eastmoney.com/api/qt/stock/get?secid={secid}&fields=f43,f170,f48&invt=2&fltt=2')
        price = chg = amt = None
        if d and d.get('data'):
            dd = d['data']
            price, chg, amt = dd.get('f43'), dd.get('f170'), dd.get('f48')
        if price is not None:
            price = round(price, 2)
        if chg is not None:
            chg = round(chg, 2)
        return name, code, str(price) if price is not None else "0", chg, amt
    out, amount = [], None
    with ThreadPoolExecutor(max_workers=5) as ex:
        for name, code, price, chg, amt in ex.map(one, idx):
            out.append((name, code, price, chg))
            if name == "上证指数" and amt is not None:
                amount = round(amt / 1e12, 2)  # 元 → 万亿
    return out, amount

def collect_breadth():
    """涨跌家数（并发分页全 A 股，pz 上限 100 由接口硬性限制）"""
    fs = 'm:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23'
    def page(pn):
        url = (f'http://push2.eastmoney.com/api/qt/clist/get?pn={pn}&pz=100&po=1&np=1&ut={UT}&fltt=2&invt=2&fid=f3'
               f'&fs={fs}&fields=f3,f12,f14')
        d = get(url)
        if not d or 'data' not in d or not d['data']:
            return [], 0
        return (d['data'].get('diff') or []), d['data'].get('total', 0)
    first, total = page(1)
    allrows = list(first)
    if total > 100:
        last_pn = (total + 99) // 100  # 向上取整
        with ThreadPoolExecutor(max_workers=10) as ex:
            for diff, _ in ex.map(page, range(2, last_pn + 1)):
                allrows.extend(diff)
    up = down = flat = 0
    for r in allrows:
        f3 = r.get('f3')
        try:
            f3 = float(f3)
        except (TypeError, ValueError):
            flat += 1  # 停牌等无涨跌幅的股票，暂计入平盘（口径待定）
            continue
        if f3 > 0:
            up += 1
        elif f3 < 0:
            down += 1
        else:
            flat += 1
    return {'up': up, 'down': down, 'flat': flat, 'total': len(allrows)}

def collect_pools(datestr):
    """涨停/跌停/炸板池（date=YYYYMMDD，周末回退；三池并发）"""
    def pool(url):
        d = get(url)
        if not d or 'data' not in d or not d['data']:
            return {'count': 0, 'list': []}
        dd = d['data']
        lst = [(x.get('n'), x.get('c')) for x in (dd.get('pool') or [])]
        return {'count': dd.get('tc', 0), 'list': lst}
    base = 'http://push2ex.eastmoney.com/getTopic'
    urls = [
        f'{base}ZTPool?ut=7eea3edcaed734bea9cbfc24409ed989&dpt=wz.ztzt&Pageindex=0&pagesize=500&sort=fund:asc&date={datestr}',
        f'{base}DTPool?ut=7eea3edcaed734bea9cbfc24409ed989&dpt=wz.ztzt&Pageindex=0&pagesize=500&sort=fund:asc&date={datestr}',
        f'{base}ZBPool?ut=7eea3edcaed734bea9cbfc24409ed989&dpt=wz.ztzt&Pageindex=0&pagesize=500&sort=zttj:asc&date={datestr}',
    ]
    with ThreadPoolExecutor(max_workers=3) as ex:
        zt, dt, zb = list(ex.map(pool, urls))
    return zt, dt, zb

def collect_intl():
    """国际指数（东财 ulist）"""
    url = ('http://push2.eastmoney.com/api/qt/ulist.np/get?secids=100.DJIA,100.SPX,100.NDAQ,100.HSI,124.HSTECH,100.HSCEI,100.N225,100.KS11'
           '&fields=f2,f3,f4,f12,f13,f14&fltt=2&invt=2&ut=fa5fd1943c7b386f172d6893dbfba10b')
    d = get(url)
    items = []
    if d and 'data' in d and d['data'] and d['data'].get('diff'):
        for r in d['data']['diff']:
            items.append({'name': r.get('f14'), 'price': r.get('f2'), 'chg': r.get('f3')})
    return items

# ============================================================
# 计算
# ============================================================
def ma(c, n):
    # 次新股/数据不足 n 天时，用实际天数求均值，避免除以固定 n 导致结果偏小
    k = c[:n]
    return sum(k) / len(k) if k else 0.0

def compute_stocks(stocks_raw, sec_today):
    """个股五维评分（closes 最新在前）"""
    results = []
    for st in stocks_raw:
        code, name, is_etf, sector = st['code'], st['name'], st['etf'], st['sector']
        closes = st['closes'] or []
        price, chg, vr = st['price'], st['chg'], st['vr'] if st['vr'] is not None else 1.0
        if price is None or chg is None or len(closes) < 5:
            continue
        sc = sec_today.get(sector)
        ma5, ma10, ma20 = ma(closes, 5), ma(closes, 10), ma(closes, 20)
        a5, a10, a20 = price > ma5, price > ma10, price > ma20
        if a5 and a10 and a20:
            pos, t65 = "5/10/20上方", 65
        elif a5 and a10 and not a20:
            pos, t65 = "5/10上方", 55
        elif a20 and not (a5 and a10):
            pos, t65 = "20日线上", 45
        else:
            pos, t65 = "全线下方", 30
        low20 = min(closes[:20])
        if not a20:
            stop = round(low20, 2)
        elif a5 and a10:
            stop = round(ma10, 2)
        else:
            stop = round(ma20, 2)
        trend30 = {65: 30, 55: 24, 45: 18, 30: 12}[t65]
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
        if chg > 2 and (a5 and a10 and a20): grade = "A"
        elif (a5 and a10 and a20) or (a20 and -2 <= chg <= 2): grade = "B"
        elif (not a20) and chg >= -2: grade = "C"
        else: grade = "D"
        results.append({
            "code": code, "name": name, "etf": is_etf,
            "price": price, "chg": chg,
            "ma5": round(ma5, 3), "ma10": round(ma10, 3), "ma20": round(ma20, 3),
            "pos": pos, "stop": stop, "dist": round(dist, 1),
            "dims": {"trend": trend30, "vol": vol, "strength": st_, "sector": sec, "risk": risk},
            "total": total, "grade": grade, "sector": sector, "sect_chg": sc, "vr": vr,
        })
    results.sort(key=lambda x: -x['total'])
    return results

def build_leaders_and_sectors(sectors, leads):
    """板块多周期龙头 + 当天热点/跌幅榜"""
    def lmap(key):
        m = {}
        for name, v in (leads.get(key) or {}).items():
            if v and v[0]:
                m[name] = (v[0], v[1])
        return m
    today_lead = lmap('today_leads')
    today_down = lmap('today_downs')
    period_map = {p: lmap(p) for p in ['w1', 'm1', 'm3', 'm6']}

    def top(key, n):
        valid = [s for s in sectors if s.get(key) is not None]
        valid.sort(key=lambda x: -x[key])
        return valid[:n]

    LEADERS = {}
    for key in ["w1", "m1", "m3", "m6"]:
        rows = []
        for b in top(key, 6):
            n = b['name']
            ld = period_map[key].get(n, ('', None))
            rows.append({"name": n, "v": b[key], "ld": ld[0] if ld[0] else "", "lc": ld[1] if ld[1] is not None else None})
        LEADERS[key] = rows

    def build_today(up=True):
        src = top('today', 10) if up else sorted([s for s in sectors if s.get('today') is not None], key=lambda x: x['today'])[:10]
        rows = []
        for b in src:
            n = b['name']
            ld = (today_lead if up else today_down).get(n, ('', None))
            rows.append({"name": n, "today": b['today'], "w1": b['w1'], "m1": b['m1'], "m3": b['m3'], "m6": b['m6'],
                         "ld": ld[0] if ld[0] else "", "lc": ld[1] if ld[1] is not None else None})
        return rows
    return LEADERS, build_today(True), build_today(False)

# ============================================================
# 叙事规则生成（AI 可覆盖）
# ============================================================
def calc_emotion(zt, dt, up_ratio):
    if zt >= 100 and dt <= 10:
        return "亢奋", f"全线大涨 · 涨停{zt} · 普涨{up_ratio:.0f}%"
    if zt >= 40 and dt <= 30:
        return "回暖", f"涨停{zt} · 跌停{dt} · 赚钱效应回升"
    if dt >= 50 and zt <= 30:
        return "冰点", f"跌停潮 · 跌停{dt} · 涨停仅{zt}"
    if dt >= 20:
        return "退潮", f"跌停{dt} · 分化加剧"
    return "震荡", "多空均衡"

def calc_market_score(zt, dt, up_ratio, feng_rate):
    """up_ratio / feng_rate 均为百分数"""
    score = 50.0
    score += (up_ratio / 100 - 0.5) * 60
    if zt + dt:
        score += (zt / (zt + dt) - 0.5) * 30
    score += (feng_rate / 100 - 0.7) * 20
    return max(0, min(100, round(score)))

def build_notes(zt, dt, up_ratio, leaders, today_sectors, market_score, emotion):
    hot = "、".join([s['name'].replace('Ⅱ', '') for s in today_sectors[:5]]) or "无明显热点"
    w1 = "、".join([r['name'].replace('Ⅱ', '') + f" {r['v']}%" for r in leaders['w1'][:5]])
    plan = f"涨停{zt}家/跌停{dt}家，上涨占比{up_ratio:.1f}%，市场评分{market_score}（{emotion}）。热点集中在{hot}；1周强势板块：{w1}。"
    return {
        "plan": plan,
        "scenarios": [
            {"t": "乐观", "txt": "主线延续放量，涨停维持高位、跌停收敛，可持股待涨、聚焦龙头。"},
            {"t": "中性", "txt": "高位震荡分化，涨停回落、炸板增多，主线内部轮动，维持仓位波段操作。"},
            {"t": "悲观", "txt": "退潮补跌，涨停快速回落、跌停扩散，需减仓锁定利润、防范回撤。"},
        ],
        "insight": f"短线热点：{hot}；1周强势：{w1}。",
        "emotion_note": f"涨停{zt}家 vs 跌停{dt}家，上涨占比{up_ratio:.1f}%，情绪处于{emotion}期。",
    }

# ============================================================
# SQL 生成
# ============================================================
def q(v):
    if v is None: return "NULL"
    if isinstance(v, bool): return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)): return repr(v)
    return "'" + str(v).replace("'", "''") + "'"

def jl(obj):
    return "'" + json.dumps(obj, ensure_ascii=False) + "'::jsonb"

def gen_sql(final, D):
    """生成三表 SQL（DELETE + INSERT），返回 {key: sql}"""
    stmts = {}
    stmts["del_snapshot"] = f"DELETE FROM daily_snapshot WHERE trade_date = '{D}'"
    stmts["del_sector"] = f"DELETE FROM sector_daily WHERE trade_date = '{D}'"
    stmts["del_stock"] = f"DELETE FROM stock_daily WHERE trade_date = '{D}'"

    # daily_snapshot 核心
    core_cols = ["trade_date","date_label","market_score","emotion","emotion_desc","zt","dt","zb","feng_rate",
                 "up_cnt","down_cnt","flat_cnt","total_cnt","up_ratio","amount",
                 "index_json","intl_json","dist_json","zb_list_json"]
    core_vals = [q(D), q(final["date_label"]), q(final["market_score"]), q(final["emotion"]), q(final["emotion_desc"]),
                 q(final["pools"]["zt"]), q(final["pools"]["dt"]), q(final["pools"]["zb"]), q(final["pools"]["feng_rate"]),
                 q(final["breadth"]["up"]), q(final["breadth"]["down"]), q(final["breadth"]["flat"]), q(final["breadth"]["total"]),
                 q(final["breadth"]["up_ratio"]), q(final["amount"]),
                 jl(final["index"]), jl(final["intl"]), jl(final["dist"]), jl(final["zb"])]
    stmts["snap_core"] = "INSERT INTO daily_snapshot (" + ",".join(core_cols) + ") VALUES (" + ",".join(core_vals) + ")"
    stmts["snap_boards"] = ("UPDATE daily_snapshot SET leaders_json=" + jl(final["leaders"]) +
                            ", today_sectors_json=" + jl(final["today_sectors"]) +
                            ", sector_down_json=" + jl(final["sector_down"]) +
                            " WHERE trade_date='" + D + "'")
    stmts["snap_notes"] = "UPDATE daily_snapshot SET notes_json=" + jl(final["notes"]) + " WHERE trade_date='" + D + "'"

    # sector_daily
    rows = []
    for s in final["today_sectors"]:
        rows.append("(" + ",".join([q(D), q(s["name"]), q(s["today"]), q(s["w1"]), q(s["m1"]), q(s["m3"]), q(s["m6"]),
                                    q(s["ld"] or None), q(s["lc"]), q("hot")]) + ")")
    for s in final["sector_down"]:
        rows.append("(" + ",".join([q(D), q(s["name"]), q(s["today"]), q(s["w1"]), q(s["m1"]), q(s["m3"]), q(s["m6"]),
                                    q(s["ld"] or None), q(s["lc"]), q("down")]) + ")")
    stmts["sector"] = "INSERT INTO sector_daily (trade_date,sector_name,today,w1,m1,m3,m6,leader_stock,leader_chg,kind) VALUES\n" + ",\n".join(rows)

    # stock_daily（分3条，每7只）
    stocks = final["stocks"]
    for gi in range(3):
        chunk = stocks[gi*7:(gi+1)*7]
        if not chunk:
            continue
        sr = []
        for st in chunk:
            sr.append("(" + ",".join([q(D), q(st["code"]), q(st["name"]), q(st["etf"]), q(st["price"]), q(st["chg"]),
                                      q(st["ma5"]), q(st["ma10"]), q(st["ma20"]), q(st["pos"]), q(st["stop"]), q(st["dist"]),
                                      q(st["total"]), q(st["grade"]), q(st["sector"]), q(st["sect_chg"]), q(st["vr"]), jl(st["dims"])]) + ")")
        stmts[f"stock_{gi+1}"] = "INSERT INTO stock_daily (trade_date,code,name,etf,price,chg,ma5,ma10,ma20,pos,stop,dist,total_score,grade,sector,sect_chg,vr,dims_json) VALUES\n" + ",\n".join(sr)
    return stmts

# ============================================================
# 主流程
# ============================================================
def main():
    t0 = time.time()
    # 交易日确定
    if len(sys.argv) >= 2:
        D = sys.argv[1]
    else:
        D = latest_trade_date()
    print(f"目标交易日：{D}")

    # 1. 采集板块/龙头/自选股
    print("== [1/6] 采集板块/龙头/自选股（collect_fast.py）==")
    subprocess.run([sys.executable, os.path.join(BASE, 'collect_fast.py')], cwd=BASE, check=True)
    col = json.load(open(os.path.join(BASE, 'collect_result.json'), encoding='utf-8'))

    # 2. 市场级采集
    print("== [2/6] 采集指数/涨跌/涨停跌停/国际 ==")
    index, amount = collect_index()
    print("  指数:", [(x[0], x[2], x[3]) for x in index])
    breadth = collect_breadth()
    print("  涨跌家数:", breadth)
    datestr = D.replace('-', '')
    zt, dt, zb = collect_pools(datestr)
    print(f"  涨停{zt['count']} 跌停{dt['count']} 炸板{zb['count']}")
    intl_raw = collect_intl()
    print("  国际指数:", len(intl_raw), "条")

    # 3. 拆分转换
    print("== [3/6] 拆分转换 ==")
    sectors = col['sectors']
    sec_today = {s['name']: s['today'] for s in sectors}
    # 更新 sector_data.json（保留 code/bk/ytd，更新多周期）
    old_sector = json.load(open(os.path.join(BASE, 'sector_data.json'), encoding='utf-8'))
    old_map = {s['name']: s for s in old_sector}
    for s in sectors:
        o = old_map.get(s['name'])
        if o:
            s['code'] = o.get('code'); s['ytd'] = o.get('ytd')
    json.dump(sectors, open(os.path.join(BASE, 'sector_data.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    leads = {'today_leads': col['today_leads'], 'today_downs': col['today_downs']}
    leads.update(col['leads'])
    stocks_raw = col['stocks']

    # 4. 计算
    print("== [4/6] 计算评分/龙头/板块 ==")
    stocks_out = compute_stocks(stocks_raw, sec_today)
    LEADERS, TODAY_SECTORS, SECTOR_DOWN = build_leaders_and_sectors(sectors, leads)
    print(f"  个股评分 {len(stocks_out)} 只，龙头 w1/m1/m3/m6，热点 {len(TODAY_SECTORS)}，跌幅 {len(SECTOR_DOWN)}")

    # 5. 组装 final_data
    print("== [5/6] 组装 final_data ==")
    up, down, flat, total = breadth['up'], breadth['down'], breadth['flat'], breadth['total']
    up_ratio = round(up / total * 100, 1) if total else 0
    ztc, dtc, zbc = zt['count'], dt['count'], zb['count']
    feng_rate = round(ztc / (ztc + zbc) * 100, 1) if (ztc + zbc) else 0
    emotion, emotion_desc = calc_emotion(ztc, dtc, up_ratio)
    market_score = calc_market_score(ztc, dtc, up_ratio, feng_rate)

    DIST = [
        {"tag": "涨停", "n": ztc, "c": "up"},
        {"tag": "上涨", "n": max(0, up - ztc), "c": "up"},
        {"tag": "平盘", "n": flat, "c": "flat"},
        {"tag": "下跌", "n": max(0, down - dtc), "c": "down"},
        {"tag": "跌停", "n": dtc, "c": "down"},
    ]
    ZB = [n for n, c in zb['list']]
    INTL = []
    m = {it['name']: it for it in intl_raw}
    def grp(nm): return m.get(nm)
    def fmt(x):
        if not x: return None
        return {"name": x['name'], "price": "{:,.2f}".format(x['price']), "chg": x['chg']}
    us = [grp("道琼斯"), grp("标普500"), grp("纳斯达克")]
    hk = [grp("恒生指数"), grp("恒生科技指数"), grp("国企指数")]
    jp = [grp("日经225")]; kr = [grp("韩国KOSPI")]
    INTL.append({"market": "美股", "items": [fmt(x) for x in us if fmt(x)]})
    INTL.append({"market": "港股", "items": [fmt(x) for x in hk if fmt(x)]})
    INTL.append({"market": "日股", "items": [fmt(x) for x in jp if fmt(x)]})
    INTL.append({"market": "韩股", "items": [fmt(x) for x in kr if fmt(x)]})

    notes = build_notes(ztc, dtc, up_ratio, LEADERS, TODAY_SECTORS, market_score, emotion)
    weekday = ["周一","周二","周三","周四","周五","周六","周日"][datetime.strptime(D, "%Y-%m-%d").weekday()]
    final = {
        "leaders": LEADERS, "today_sectors": TODAY_SECTORS, "sector_down": SECTOR_DOWN,
        "intl": INTL, "dist": DIST, "zb": ZB, "stocks": stocks_out,
        "breadth": {"up": up, "down": down, "flat": flat, "total": total, "up_ratio": up_ratio},
        "pools": {"zt": ztc, "dt": dtc, "zb": zbc, "feng_rate": feng_rate},
        "market_score": market_score, "emotion": emotion, "emotion_desc": emotion_desc,
        "index": index, "date_label": f"{D} {weekday} 收盘快照", "amount": str(amount) if amount else "0",
        "notes": notes,
    }
    mdd = D[5:].replace('-', '')
    json.dump(final, open(os.path.join(BASE, f'final_data_{mdd}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"  市场评分 {market_score}，情绪 {emotion}，已保存 final_data_{mdd}.json")

    # 6. 生成 SQL
    print("== [6/6] 生成 SQL ==")
    stmts = gen_sql(final, D)
    json.dump(stmts, open(os.path.join(BASE, f'sql_raw_{mdd}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"  已生成 {len(stmts)} 条 SQL → sql_raw_{mdd}.json")
    print(f"\n[完成] 流水线总耗时 {time.time()-t0:.1f}s")
    print("下一步：按顺序执行 sql_raw 里的 SQL（先 DELETE 后 INSERT/UPDATE）写入云数据库")

if __name__ == '__main__':
    main()
