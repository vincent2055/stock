# -*- coding: utf-8 -*-
"""11-27 龙头股/领跌股采集：东财 clist 按板块成分股排序（妙想积分耗尽后的降级方案）。
- 当天领涨股 = 板块内 f3(今日涨幅) 最大
- 当天领跌股 = 板块内 f3 最小
- 1周龙头 = f109(5日) 最大；1月龙头 = f160(20日) 最大
- 3月/6月龙头 = f161/f162 若可用则取，否则留空
"""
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

def board_top(bk, fid='f3', fields='f2,f3,f12,f14,f109,f160,f161,f162', n=100):
    """返回板块内按 fid 降序排序的成分股 [(name, {field:val})]"""
    d = get(f'http://push2.eastmoney.com/api/qt/clist/get?pn=1&pz={n}&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid={fid}&fs=b:{bk}&fields={fields}')
    if not d or 'data' not in d or not d['data'] or not d['data'].get('diff'):
        return None
    return d['data']['diff']

def board_bottom(bk, fid='f3', fields='f2,f3,f12,f14', n=100):
    d = get(f'http://push2.eastmoney.com/api/qt/clist/get?pn=1&pz={n}&po=0&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid={fid}&fs=b:{bk}&fields={fields}')
    if not d or 'data' not in d or not d['data'] or not d['data'].get('diff'):
        return None
    return d['data']['diff']

def first_valid(diff, fid):
    """取 diff 中 fid 字段值最大且非空的股票 (name, value)"""
    best = None
    for x in diff:
        v = x.get(fid)
        if v is None or v == '-' or v == '':
            continue
        try:
            v = float(v)
        except (ValueError, TypeError):
            continue
        if best is None or v > best[1]:
            best = (x.get('f14'), v)
    return best

sectors_today_top = ['半导体','电子化学品Ⅱ','软件开发','元件','通信设备','IT服务Ⅱ','自动化设备','其他电子Ⅱ','光学光电子','消费电子']
sectors_today_bot = ['国有大型银行Ⅱ','渔业','股份制银行Ⅱ','城商行Ⅱ','农商行Ⅱ','白色家电','煤炭开采','航空机场','焦炭Ⅱ','养殖业']
period_top = {
    'w1': ['元件','通信设备','数字媒体','渔业','自动化设备','消费电子'],
    'm1': ['渔业','黑色家电','数字媒体','影视院线','小家电','半导体'],
    'm3': ['国有大型银行Ⅱ','出版','影视院线','数字媒体','股份制银行Ⅱ','城商行Ⅱ'],
    'm6': ['国有大型银行Ⅱ','股份制银行Ⅱ','城商行Ⅱ','出版','农商行Ⅱ','保险Ⅱ'],
}

bk = {}
for s in json.load(open('sector_data.json', encoding='utf-8')):
    bk[s['name']] = (s.get('bk') or '').replace('90.', '')

result = {'today_leads': {}, 'today_downs': {}, 'w1': {}, 'm1': {}, 'm3': {}, 'm6': {}}

def fetch_leads(sectors, key, fid, fields):
    for name in sectors:
        b = bk.get(name)
        if not b:
            result[key][name] = ('', None)
            continue
        diff = board_top(b, fid=fid, fields=fields)
        r = first_valid(diff, fid) if diff else None
        result[key][name] = r if r else ('', None)
        print(f'[{key}] {name:14s} {fid} -> {r}')
        time.sleep(0.15)

# 当天领涨（top10 板块内最大涨幅）
fetch_leads(sectors_today_top, 'today_leads', 'f3', 'f2,f3,f12,f14,f109,f160,f161,f162')
# 当天领跌（bottom10 板块内最小涨幅）
for name in sectors_today_bot:
    b = bk.get(name)
    if not b:
        result['today_downs'][name] = ('', None)
        continue
    diff = board_bottom(b, fid='f3')
    r = first_valid(diff, 'f3') if diff else None
    # 领跌 = 最小涨幅，用 bottom 排序首个
    result['today_downs'][name] = r if r else ('', None)
    print(f'[today_downs] {name:14s} -> {r}')
    time.sleep(0.15)

# 周期龙头
fetch_leads(period_top['w1'], 'w1', 'f109', 'f2,f3,f12,f14,f109,f160,f161,f162')
fetch_leads(period_top['m1'], 'm1', 'f160', 'f2,f3,f12,f14,f109,f160,f161,f162')
fetch_leads(period_top['m3'], 'm3', 'f161', 'f2,f3,f12,f14,f109,f160,f161,f162')
fetch_leads(period_top['m6'], 'm6', 'f162', 'f2,f3,f12,f14,f109,f160,f161,f162')

json.dump(result, open('leads_1127.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n已保存 leads_1127.json')
