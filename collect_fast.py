# -*- coding: utf-8 -*-
"""A股复盘看盘工作台 · 统一高效行情采集（东财单链路，并发 + 去 sleep）

性能优化要点（针对"每次跑半小时"）：
1. 全部 124 申万二级板块的 today/w1/m1/m3/m6 → 全量并发拉板块 K 线（12线程），几秒完成；
   不再逐板块串行 search_board + kline（旧法 250+ 次串行请求）。
2. 板块 BK 码从本地 sector_data.json 复用，不再 search。
3. 周期龙头/领跌股 → 仅对"上榜"板块（day top10/bottom10 + 各周期 top6）并发取成分股，
   w1/m1 用 clist f109/f160，m3/m6 用成分股 K 线并发算区间涨幅。
4. 自选股 21 只行情 + K 线并发采集。
5. 全链路 ThreadPoolExecutor + 去除无意义 sleep。

产出：collect_result.json（sectors / leads / stocks / 各类榜单）
"""
import urllib.request, json, time, os
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.abspath(__file__))
UA = {'Referer': 'https://quote.eastmoney.com', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
UT = 'bd1d9ddb04089700cf9c27f6f7426281'

def get(url, retries=3, timeout=15):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode('utf-8'))
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(0.3 + i * 0.3)

def secid_of(code):
    """sh/sz 前缀或纯数字 → 东财 secid；60/68/51/56/9→沪(1.)，00/30/15/8→深(0.)"""
    code = str(code).strip()
    if code.startswith('sh') or code.startswith('SH'):
        return '1.' + code[2:]
    if code.startswith('sz') or code.startswith('SZ'):
        return '0.' + code[2:]
    if code.startswith('bj') or code.startswith('BJ'):
        return '0.' + code[2:]
    # 纯数字：第一位数判断市场
    if code[0] in ('6', '9', '5'):
        return '1.' + code
    return '0.' + code

# ============================================================
# 板块 K 线 → 多周期涨幅
# ============================================================
def board_kline(bk):
    # bk 可能是 "BKxxxx"、"90.BKxxxx"、"0.980043" 等格式，规范化为 secid
    bk = str(bk or '')
    if bk.startswith('90.') or bk.startswith('0.') or bk.startswith('1.'):
        secid = bk
    elif bk.startswith('BK'):
        secid = '90.' + bk
    else:
        secid = '90.' + bk
    url = (f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}&klt=101&fqt=1'
           f'&beg=20260401&end=20991231&fields1=f1,f2,f3&fields2=f51,f53')
    d = get(url)
    if not d or 'data' not in d or not d['data'] or not d['data'].get('klines'):
        return None
    return [(k.split(',')[0], float(k.split(',')[1])) for k in d['data']['klines']]

def calc_periods(closes):
    last = closes[-1][1]
    n = len(closes)
    def pct(back):
        if back <= 0 or back >= n:
            return None
        return round((last / closes[-(back + 1)][1] - 1) * 100, 2)
    m6 = None
    for i, (dt, _) in enumerate(closes):
        if dt >= '2026-05-27':
            m6 = round((last / closes[i][1] - 1) * 100, 2)
            break
    return {'today': pct(1), 'w1': pct(5), 'm1': pct(20), 'm3': pct(60), 'm6': m6}

# ============================================================
# 成分股
# ============================================================
def norm_bk(bk):
    """bk 规范化：去掉 90. 等前缀，返回纯 BK 码（用于 fs=b: 或 secid）"""
    bk = str(bk or '')
    if bk.startswith('90.'):
        return bk[3:]
    return bk

def members(bk, fid='f3', po=1, n=300):
    url = (f'http://push2.eastmoney.com/api/qt/clist/get?pn=1&pz={n}&po={po}&np=1&ut={UT}'
           f'&fltt=2&invt=2&fid={fid}&fs=b:{norm_bk(bk)}&fields=f12,f14,f3,f109,f160')
    d = get(url)
    if not d or 'data' not in d or not d['data'] or not d['data'].get('diff'):
        return []
    return d['data']['diff']

def stock_closes(code):
    sid = secid_of(code)
    d = get(f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={sid}&klt=101&fqt=1'
            f'&beg=20260401&end=20991231&fields1=f1,f2,f3&fields2=f51,f53')
    if not d or 'data' not in d or not d['data'] or not d['data'].get('klines'):
        return None
    return [(k.split(',')[0], float(k.split(',')[1])) for k in d['data']['klines']]

# ============================================================
# 自选股 21 只（code, name, is_etf, sector）
# ============================================================
STOCKS = [
    ("sh600038","中直股份",False,"航空装备Ⅱ"),
    ("sh601318","中国平安",False,"保险Ⅱ"),
    ("sh600900","长江电力",False,"电力"),
    ("sh600115","中国东航",False,"航空机场"),
    ("sz300357","我武生物",False,"生物制品"),
    ("sz000858","五粮液",False,"白酒Ⅱ"),
    ("sz300682","朗新科技",False,"软件开发"),
    ("sh513100","纳指ETF国泰",True,"美股科技"),
    ("sh513180","恒生科技ETF华夏",True,"恒生科技"),
    ("sh600293","三峡新材",False,"玻璃玻纤"),
    ("sz159227","航空航天ETF华夏",True,"航空航天"),
    ("sh512070","证券保险ETF易方达",True,"证券保险"),
    ("sz002415","海康威视",False,"计算机设备"),
    ("sh603259","药明康德",False,"医疗服务"),
    ("sh600276","恒瑞医药",False,"化学制药"),
    ("sh600298","安琪酵母",False,"调味发酵品Ⅱ"),
    ("sz300059","东方财富",False,"证券Ⅱ"),
    ("sz002627","三峡旅游",False,"旅游及景区"),
    ("sz000001","平安银行",False,"股份制银行Ⅱ"),
    ("sh688981","中芯国际",False,"半导体"),
    ("sh600584","长电科技",False,"半导体"),
]

def fetch_stock(st):
    code, name, is_etf, sector = st
    closes = stock_closes(code)
    price = chg = vr = None
    if closes:
        price = closes[-1][1]
        if len(closes) >= 2:
            chg = round((closes[-1][1] / closes[-2][1] - 1) * 100, 2)
    # 量比 f50
    q = get(f'http://push2.eastmoney.com/api/qt/stock/get?secid={secid_of(code)}&fields=f50')
    if q and q.get('data') and q['data'].get('f50') is not None:
        vr = round(q['data']['f50'] / 100, 2)
    return {'code': code, 'name': name, 'etf': is_etf, 'sector': sector,
            'price': price, 'chg': chg, 'vr': vr,
            'closes': [c[1] for c in closes] if closes else None}

# ============================================================
# 主流程
# ============================================================
def main():
    t0 = time.time()
    # 载入本地 124 板块 BK 映射
    local = json.load(open(os.path.join(BASE, 'sector_data.json'), encoding='utf-8'))
    name2bk = {s['name']: s['bk'] for s in local if s.get('bk')}

    # 1) 全量并发拉板块 K 线，算 today/w1/m1/m3/m6
    def board_task(item):
        name, bk = item
        cl = board_kline(bk)
        return name, calc_periods(cl) if cl else None

    periods = {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(board_task, (n, b)): n for n, b in name2bk.items()}
        for fut in as_completed(futs):
            name, p = fut.result()
            if p:
                periods[name] = p
    print(f'[1] 板块多周期计算（{len(periods)}/124），耗时 {time.time()-t0:.1f}s')

    sectors = [{'name': n, 'bk': b,
                'today': (periods.get(n) or {}).get('today'),
                'w1': (periods.get(n) or {}).get('w1'),
                'm1': (periods.get(n) or {}).get('m1'),
                'm3': (periods.get(n) or {}).get('m3'),
                'm6': (periods.get(n) or {}).get('m6')}
               for n, b in name2bk.items()]

    # 榜单
    def top(key, n):
        return [s['name'] for s in sorted([x for x in sectors if x.get(key) is not None], key=lambda x: -x[key])[:n]]
    def bottom(key, n):
        return [s['name'] for s in sorted([x for x in sectors if x.get(key) is not None], key=lambda x: x[key])[:n]]

    day_top = top('today', 10)
    day_bottom = bottom('today', 10)
    w1_top = top('w1', 6)
    m1_top = top('m1', 6)
    m3_top = top('m3', 6)
    m6_top = top('m6', 6)

    # 2) 当天领涨/领跌（day 榜板块成分股 f3 排序），并发
    def day_lead(item):
        name, po = item
        bk = name2bk.get(name)
        if not bk:
            return name, ('', None)
        diff = members(bk, fid='f3', po=po)
        if not diff:
            return name, ('', None)
        x = diff[0]
        return name, (x.get('f14'), x.get('f3'))

    def run_day_leads(names, po):
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = {ex.submit(day_lead, (n, po)): n for n in names}
            res = {}
            for fut in as_completed(futs):
                n, v = fut.result()
                res[n] = v
            return res

    today_leads = run_day_leads(day_top, 1)
    today_downs = run_day_leads(day_bottom, 0)
    print(f'[2] 当天领涨/领跌，耗时 {time.time()-t0:.1f}s')

    # 3) 周期龙头：w1/m1 用成分股 f109/f160；m3/m6 用成分股 K 线算区间涨幅
    def period_lead_fid(name, fid):
        bk = name2bk.get(name)
        if not bk:
            return name, ('', None)
        diff = members(bk, fid=fid)
        # 过滤有效值，取最大
        best = ('', None)
        for x in diff:
            v = x.get(fid)
            if v not in (None, '-', ''):
                try:
                    v = float(v)
                    if best[1] is None or v > best[1]:
                        best = (x.get('f14'), v)
                except (ValueError, TypeError):
                    pass
        return name, best

    def period_lead_kline(name, days):
        """m3=60日 / m6=120日 龙头：遍历成分股 K 线算区间涨幅"""
        bk = name2bk.get(name)
        if not bk:
            return name, ('', None)
        clist = members(bk, fid='f3', n=300)
        codes = [(x.get('f12'), x.get('f14')) for x in clist if x.get('f12')]
        best = ('', None)
        for code, sname in codes:
            cl = stock_closes(code)
            if not cl or len(cl) < 2:
                continue
            last = cl[-1][1]
            n = len(cl)
            if days == 60:
                if n < 61:
                    continue
                c = round((last / cl[-61][1] - 1) * 100, 2)
            else:  # 120日/半年
                c = None
                for i, (dt, _) in enumerate(cl):
                    if dt >= '2026-05-27':
                        c = round((last / cl[i][1] - 1) * 100, 2)
                        break
            if c is not None and (best[1] is None or c > best[1]):
                best = (sname, c)
        return name, best

    leads = {'w1': {}, 'm1': {}, 'm3': {}, 'm6': {}}

    def run_period(names, fid=None, days=None):
        with ThreadPoolExecutor(max_workers=8) as ex:
            if fid:
                futs = {ex.submit(period_lead_fid, n, fid): n for n in names}
            else:
                futs = {ex.submit(period_lead_kline, n, days): n for n in names}
            res = {}
            for fut in as_completed(futs):
                n, v = fut.result()
                res[n] = v
            return res

    leads['w1'] = run_period(w1_top, fid='f109')
    leads['m1'] = run_period(m1_top, fid='f160')
    leads['m3'] = run_period(m3_top, days=60)
    leads['m6'] = run_period(m6_top, days=120)
    print(f'[3] 周期龙头，耗时 {time.time()-t0:.1f}s')

    # 4) 自选股（并发）
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(fetch_stock, s) for s in STOCKS]
        stocks = [f.result() for f in as_completed(futs)]
    # 恢复原始顺序
    order = {s[0]: i for i, s in enumerate(STOCKS)}
    stocks.sort(key=lambda x: order.get(x['code'], 999))
    print(f'[4] 自选股 {len(stocks)} 只，耗时 {time.time()-t0:.1f}s')

    result = {
        'sectors': sectors,
        'day_top': day_top, 'day_bottom': day_bottom,
        'w1_top': w1_top, 'm1_top': m1_top, 'm3_top': m3_top, 'm6_top': m6_top,
        'today_leads': today_leads, 'today_downs': today_downs,
        'leads': leads,
        'stocks': stocks,
    }
    json.dump(result, open(os.path.join(BASE, 'collect_result.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'\n[完成] 采集总耗时 {time.time()-t0:.1f}s（原 ~1800s），已写 collect_result.json')

if __name__ == '__main__':
    main()
