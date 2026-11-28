# -*- coding: utf-8 -*-
"""11-20 板块多周期：解析两个 data_quote 工具结果文件 -> sector_data.json"""
import json, os

TODAY_FILE = r"C:\Users\15899\.workbuddy\projects\d-workbuddy\49179ac0-6417-4aa8-b83e-7593e676668e\tool-results\mcp-westock-mcp-data_quote-1795230441084-948c5c.txt"
HALF_FILE  = r"C:\Users\15899\.workbuddy\projects\d-workbuddy\49179ac0-6417-4aa8-b83e-7593e676668e\tool-results\mcp-westock-mcp-data_quote-1795230441389-3bfe06.txt"

today = json.load(open(TODAY_FILE, encoding='utf-8'))['data']
half = json.load(open(HALF_FILE, encoding='utf-8'))['data']

sectors = []
for code, t in today.items():
    name = t.get('name', code)
    today_pct = t.get('change_percent', 0)
    chg_5d = t.get('chg_5d', 0)
    chg_20d = t.get('chg_20d', 0)
    chg_60d = t.get('chg_60d', 0)
    chg_ytd = t.get('chg_ytd', 0)
    price_now = t.get('price', 0)
    h = half.get(code, {})
    price_6m = h.get('price', 0)
    chg_6m = round((price_now / price_6m - 1) * 100, 2) if price_6m else None
    sectors.append({
        'code': code, 'name': name,
        'today': round(today_pct, 2),
        'w1': round(chg_5d, 2),
        'm1': round(chg_20d, 2),
        'm3': round(chg_60d, 2),
        'm6': chg_6m,
        'ytd': round(chg_ytd, 2),
    })

print('总板块数:', len(sectors))
print('6月数据缺失的板块数:', sum(1 for s in sectors if s['m6'] is None))

def top(key, n=8, label=''):
    valid = [s for s in sectors if s[key] is not None]
    valid.sort(key=lambda x: -x[key])
    print(f'\n==== {label} TOP{n} ====')
    for s in valid[:n]:
        print(f'  {s["name"]:14s} {s[key]:>7}%')

def bottom(key, n=8, label=''):
    valid = [s for s in sectors if s[key] is not None]
    valid.sort(key=lambda x: x[key])
    print(f'\n==== {label} BOTTOM{n} ====')
    for s in valid[:n]:
        print(f'  {s["name"]:14s} {s[key]:>7}%')

top('w1', 8, '1周')
top('m1', 8, '1月')
top('m3', 8, '3月')
top('m6', 8, '6月')

today_sorted = sorted(sectors, key=lambda x: -x['today'])
print('\n==== 当天涨幅榜 TOP10 ====')
for s in today_sorted[:10]:
    print(f'  {s["name"]:14s} {s["today"]:>7}%  w1={s["w1"]} m1={s["m1"]} m3={s["m3"]} m6={s["m6"]}')
print('\n==== 当天跌幅榜 TOP10 ====')
for s in today_sorted[-10:][::-1]:
    print(f'  {s["name"]:14s} {s["today"]:>7}%  w1={s["w1"]} m1={s["m1"]} m3={s["m3"]} m6={s["m6"]}')

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sector_data.json'), 'w', encoding='utf-8') as f:
    json.dump(sectors, f, ensure_ascii=False, indent=0)
print('\n已写入 sector_data.json')
