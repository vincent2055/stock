# -*- coding: utf-8 -*-
"""11-27 自选股(21只)行情+K线采集：东财 kline(30日) + stock/get(量比) -> stocks_1127.json"""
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

def secid(code):
    return ('1.' if code.startswith('sh') else '0.') + code[2:]

# (code, name, is_etf, sector)  —— 与 assemble_1126.py 的 21 只自选股保持一致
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

out = []
for code, name, is_etf, sector in STOCKS:
    sid = secid(code)
    # 30日K线
    d = get(f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={sid}&klt=101&fqt=1&beg=20261001&end=20261127&fields1=f1,f2,f3&fields2=f51,f53')
    closes = None
    if d and d.get('data') and d['data'].get('klines'):
        closes = [float(x.split(',')[1]) for x in d['data']['klines']]
    # 量比 f50
    q = get(f'http://push2.eastmoney.com/api/qt/stock/get?secid={sid}&fields=f50,f168,f47,f48')
    vr = None
    if q and q.get('data'):
        vr = q['data'].get('f50')
    if vr is not None:
        vr = vr / 100
    # 价格/涨跌幅 用 K线末两个收盘（避免ETF三位小数的f43缩放问题）
    price = chg = None
    if closes and len(closes) >= 2:
        price = closes[-1]
        chg = round((closes[-1] / closes[-2] - 1) * 100, 2)
    out.append({'code': code, 'name': name, 'etf': is_etf, 'sector': sector,
                'price': round(price, 3) if price is not None else None,
                'chg': chg,
                'vr': round(vr, 2) if vr is not None else None,
                'closes': [round(c, 3) for c in closes] if closes else None})
    print(f'{name:14s} price={price} chg={chg}% vr={vr} closes={len(closes) if closes else 0}日')
    time.sleep(0.2)

json.dump(out, open('stocks_1127.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n已保存 stocks_1127.json，共', len(out), '只')
