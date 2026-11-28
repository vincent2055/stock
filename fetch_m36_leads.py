# -*- coding: utf-8 -*-
"""11-27 补采 3月/6月 龙头股（东财 clist 无60日/120日排序，用 K线 计算区间涨幅）"""
import urllib.request, json, time

UA = {'Referer': 'https://quote.eastmoney.com', 'User-Agent': 'Mozilla/5.0'}

def get(url, retries=3):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=20).read().decode('utf-8'))
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(1.0 + i)

# m3/m6 top 板块 -> BK码
SECTORS = {
    '国有大型银行Ⅱ': 'BK1611',
    '出版': 'BK1218',
    '影视院线': 'BK1222',
    '数字媒体': 'BK1221',
    '股份制银行Ⅱ': 'BK1610',
    '城商行Ⅱ': 'BK1609',
    '农商行Ⅱ': 'BK1612',
    '保险Ⅱ': 'BK0474',
}

def constituents(bk):
    d = get(f'http://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=200&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&fs=b:{bk}&fields=f12,f14')
    if not d or 'data' not in d or not d['data'] or not d['data'].get('diff'):
        return []
    return [(x.get('f12'), x.get('f14')) for x in d['data']['diff']]

def stock_closes(code):
    pre = '1.' if code.startswith(('6', '9', '5')) else '0.'
    sid = pre + code
    d = get(f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={sid}&klt=101&fqt=1&beg=20260401&end=20261127&fields1=f1,f2,f3&fields2=f51,f53')
    if not d or 'data' not in d or not d['data'] or not d['data'].get('klines'):
        return None
    return [(x.split(',')[0], float(x.split(',')[1])) for x in d['data']['klines']]

def period_chg(closes, days):
    # days=60 -> 60交易日；days=120 -> 找 2026-05-27 半年前
    if not closes:
        return None
    last = closes[-1][1]
    n = len(closes)
    if days == 60:
        if n < 61:
            return None
        return round((last / closes[-61][1] - 1) * 100, 2)
    else:  # 6月 = vs 2026-05-27
        for i, (dt, _) in enumerate(closes):
            if dt >= '2026-05-27':
                return round((last / closes[i][1] - 1) * 100, 2)
        return None

leads = json.load(open('leads_1127.json', encoding='utf-8'))

def fill_period(key, days):
    # key 对应 leads_1127 中的周期；这里只处理 m3/m6
    for name in leads[key]:
        bk = SECTORS.get(name)
        if not bk:
            continue
        stocks = constituents(bk)
        best = None  # (name, chg)
        for code, sname in stocks:
            cl = stock_closes(code)
            if not cl:
                continue
            c = period_chg(cl, days)
            if c is None:
                continue
            if best is None or c > best[1]:
                best = (sname, c)
            time.sleep(0.08)
        if best:
            leads[key][name] = best
            print(f'[{key}] {name:14s} 龙头={best[0]} {best[1]}%')
        time.sleep(0.2)

fill_period('m3', 60)
fill_period('m6', 120)

json.dump(leads, open('leads_1127.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n已更新 leads_1127.json 的 m3/m6 龙头')
