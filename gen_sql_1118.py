# -*- coding: utf-8 -*-
"""生成 11-18 三表 INSERT SQL + 清理 SQL，输出 base64"""
import json, base64, os

BASE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(BASE, "final_data_1118.json"), encoding="utf-8"))

D = "2026-11-18"

def q(s):
    """文本字面量"""
    if s is None:
        return "NULL"
    return "'" + str(s).replace("'", "''") + "'"

def jl(obj):
    """jsonb 字面量，美元引用"""
    return "$j$" + json.dumps(obj, ensure_ascii=False) + "$j$::jsonb"

def num(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    return str(v)

# ===== 1. daily_snapshot =====
snap = d
cols = ["trade_date","date_label","market_score","emotion","emotion_desc","zt","dt","zb","feng_rate",
        "up_cnt","down_cnt","flat_cnt","total_cnt","up_ratio","amount",
        "index_json","intl_json","dist_json","zb_list_json","leaders_json","today_sectors_json","sector_down_json","notes_json"]
vals = [
    q(D), q(snap["date_label"]), num(snap["market_score"]), q(snap["emotion"]), q(snap["emotion_desc"]),
    num(snap["pools"]["zt"]), num(snap["pools"]["dt"]), num(snap["pools"]["zb"]), num(snap["pools"]["feng_rate"]),
    num(snap["breadth"]["up"]), num(snap["breadth"]["down"]), num(snap["breadth"]["flat"]), num(snap["breadth"]["total"]),
    num(snap["breadth"]["up_ratio"]), q(snap["amount"]),
    jl(snap["index"]), jl(snap["intl"]), jl(snap["dist"]), jl(snap["zb"]),
    jl(snap["leaders"]), jl(snap["today_sectors"]), jl(snap["sector_down"]), jl(snap["notes"]),
]
sql_snap = "INSERT INTO daily_snapshot (" + ",".join(cols) + ") VALUES (" + ",".join(vals) + ")"

# ===== 2. sector_daily =====
def sector_rows(hot, down, kind):
    rows = []
    for s in (hot if kind == "hot" else down):
        rows.append((q(D), q(s["name"]), num(s["today"]), num(s["w1"]), num(s["m1"]), num(s["m3"]), num(s["m6"]),
                     q(s["ld"] if s["ld"] else None), num(s["lc"] if s["lc"] is not None else None), q(kind)))
    return rows

all_sec = sector_rows(snap["today_sectors"], snap["sector_down"], "hot") + sector_rows(snap["today_sectors"], snap["sector_down"], "down")
sec_vals = ",\n".join("(" + ",".join(r) + ")" for r in all_sec)
sql_sector = "INSERT INTO sector_daily (trade_date,sector_name,today,w1,m1,m3,m6,leader_stock,leader_chg,kind) VALUES\n" + sec_vals

# ===== 3. stock_daily =====
stock_rows = []
for st in snap["stocks"]:
    stock_rows.append((q(D), q(st["code"]), q(st["name"]), num(st["etf"]), num(st["price"]), num(st["chg"]),
                       num(st["ma5"]), num(st["ma10"]), num(st["ma20"]), q(st["pos"]), num(st["stop"]), num(st["dist"]),
                       num(st["total"]), q(st["grade"]), q(st["sector"]), num(st["sect_chg"]), num(st["vr"]), jl(st["dims"])))
stock_vals = ",\n".join("(" + ",".join(r) + ")" for r in stock_rows)
sql_stock = "INSERT INTO stock_daily (trade_date,code,name,etf,price,chg,ma5,ma10,ma20,pos,stop,dist,total_score,grade,sector,sect_chg,vr,dims_json) VALUES\n" + stock_vals

# 清理语句
sql_del1 = "DELETE FROM daily_snapshot WHERE trade_date = '" + D + "'"
sql_del2 = "DELETE FROM sector_daily WHERE trade_date = '" + D + "'"
sql_del3 = "DELETE FROM stock_daily WHERE trade_date = '" + D + "'"

stmts = {
    "del_snapshot": sql_del1,
    "del_sector": sql_del2,
    "del_stock": sql_del3,
    "ins_snapshot": sql_snap,
    "ins_sector": sql_sector,
    "ins_stock": sql_stock,
}

for k, v in stmts.items():
    open(os.path.join(BASE, "sql_" + k + "_1118.sql"), "w", encoding="utf-8").write(v)

b64 = {k: base64.b64encode(v.encode("utf-8")).decode("ascii") for k, v in stmts.items()}
json.dump(b64, open(os.path.join(BASE, "sql_base64_1118.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

print("=== SQL 长度 ===")
for k, v in stmts.items():
    print(k, len(v), "chars")
print("\n=== base64 ===")
for k, v in b64.items():
    print(k, "=", v)
