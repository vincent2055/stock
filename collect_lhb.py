# -*- coding: utf-8 -*-
"""collect_lhb.py — 机构专用席位龙虎榜采集入库

数据来源：腾讯自选股 westock-mcp 的 data_lhb（type=institution）。
本脚本将 AI 采集到的机构席位数据生成 INSERT SQL（供 exec_sql 执行）。

用法：
  python collect_lhb.py <trade_date> <lhb_data.json>
其中 lhb_data.json 为 westock data_lhb 返回的 jg 数组（[{code,name,tdDays,instBuyBranchCount,...}]）。
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))

def q(v):
    if v is None: return "NULL"
    if isinstance(v, bool): return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)): return repr(v)
    return "'" + str(v).replace("'", "''") + "'"

def gen_insert(trade_date, rows):
    vals = []
    for r in rows:
        vals.append("(" + ",".join([
            q(trade_date), q(r.get('code')), q(r.get('name')),
            q(r.get('tdDays')), q(r.get('instBuyBranchCount')),
            q(r.get('instBuyAmt')), q(r.get('instBuyRate')),
            q(r.get('totalBuyAmt')), q(r.get('netBuyAmt')),
            q(r.get('netBuyRate')), q(r.get('rank')),
        ]) + ")")
    return ("INSERT INTO lhb_institution "
            "(trade_date,code,name,td_days,inst_buy_branch_count,inst_buy_amt,inst_buy_rate,total_buy_amt,net_buy_amt,net_buy_rate,rank) VALUES\n"
            + ",\n".join(vals))

if __name__ == '__main__':
    if len(sys.argv) >= 3:
        trade_date = sys.argv[1]
        rows = json.load(open(sys.argv[2], encoding='utf-8'))
    else:
        # 默认：读同目录 lhb_raw.json（AI 采集后写入）
        trade_date = sys.argv[1] if len(sys.argv) >= 2 else None
        rows = json.load(open(os.path.join(BASE, 'lhb_raw.json'), encoding='utf-8')) if os.path.exists(os.path.join(BASE, 'lhb_raw.json')) else []
    if not trade_date or not rows:
        print("用法: python collect_lhb.py <trade_date> <lhb_data.json>")
        sys.exit(1)
    sql = gen_insert(trade_date, rows)
    json.dump({"sql": sql}, open(os.path.join(BASE, 'lhb_sql.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f"生成 {len(rows)} 条机构席位 INSERT SQL → lhb_sql.json")
    print(sql[:500])
