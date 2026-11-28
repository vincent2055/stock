# -*- coding: utf-8 -*-
"""11-27 板块多周期：124申万二级名称 -> 东财BK码 -> K线 -> sector_data.json (today/w1/m1/m3/m6)
降级方案（westock 不可用、妙想积分耗尽时使用），绕过被反爬的 clist 高频场景（逐板块 kline 低频）。
"""
import urllib.request, urllib.parse, json, time, os

BASE = os.path.dirname(os.path.abspath(__file__))
UA = {'Referer': 'https://quote.eastmoney.com', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

def get(url, retries=3, timeout=20):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode('utf-8'))
        except Exception as e:
            if i == retries - 1:
                return None
            time.sleep(1.0 + i)

SEARCH_TOKEN = 'D43BF722C8E33BDC906FB84D85E326E8'

def search_board(name):
    """搜索板块，返回精确匹配的 BK 代码"""
    clean = name.replace('Ⅱ', '').replace('Ⅲ', '')
    q = urllib.parse.quote(clean)
    url = f'https://searchapi.eastmoney.com/api/suggest/get?input={q}&type=14&token={SEARCH_TOKEN}'
    d = get(url)
    if not d:
        return None
    data = d.get('QuotationCodeTable', {}).get('Data') or []
    # 精确名称匹配（去掉Ⅱ/Ⅲ后缀比较）
    for item in data:
        if item.get('Classify') == 'BK':
            iname = (item.get('Name') or '').replace('Ⅱ', '').replace('Ⅲ', '')
            if iname == clean:
                return item.get('Code')
    # 兜底：任意 BK 板块
    for item in data:
        if item.get('Classify') == 'BK':
            return item.get('Code')
    return None

def get_board_closes(bk):
    secid = '90.' + bk
    url = (f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}&klt=101&fqt=1'
           f'&beg=20260415&end=20261127&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56')
    d = get(url)
    if not d or 'data' not in d or not d['data'] or not d['data']['klines']:
        return None
    k = d['data']['klines']
    return [(x.split(',')[0], float(x.split(',')[2])) for x in k]  # [(date, close)]

def calc(closes):
    last = closes[-1][1]
    n = len(closes)
    def pct(back):
        # back = 距今日的天数（0=今,1=昨,...）
        if back <= 0 or back >= n:
            return None
        return round((last / closes[-(back + 1)][1] - 1) * 100, 2)
    # m6 = vs 2026-05-27 半年前（取 >= 该日期的最早一个收盘）
    m6 = None
    for i, (dt, _) in enumerate(closes):
        if dt >= '2026-05-27':
            m6 = round((last / closes[i][1] - 1) * 100, 2)
            break
    return {
        'last_date': closes[-1][0],
        'today': pct(1),
        'w1': pct(5),
        'm1': pct(20),
        'm3': pct(60),
        'm6': m6,
        'days': n,
    }

def main():
    sw = json.load(open(os.path.join(BASE, 'sector_data.json'), encoding='utf-8'))  # 124申万二级(含pt code)
    out = []
    fail = []
    for i, s in enumerate(sw):
        name = s['name']
        bk = search_board(name)
        if not bk:
            fail.append(name)
            print(f'[{i+1}/{len(sw)}] {name}: 未找到板块代码')
            time.sleep(0.2)
            continue
        closes = get_board_closes(bk)
        if not closes:
            fail.append(name)
            print(f'[{i+1}/{len(sw)}] {name} ({bk}): K线失败')
            time.sleep(0.2)
            continue
        p = calc(closes)
        out.append({'code': s['code'], 'name': name, 'bk': bk,
                    'today': p['today'], 'w1': p['w1'], 'm1': p['m1'], 'm3': p['m3'], 'm6': p['m6'],
                    'ytd': s.get('ytd')})
        print(f'[{i+1}/{len(sw)}] {name:14s} today={p["today"]} w1={p["w1"]} m1={p["m1"]} m3={p["m3"]} m6={p["m6"]}')
        time.sleep(0.12)

    json.dump(out, open(os.path.join(BASE, 'sector_data.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('\n成功', len(out), '/', len(sw), ' 失败', len(fail))
    print('失败列表:', fail)

if __name__ == '__main__':
    main()
