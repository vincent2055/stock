# -*- coding: utf-8 -*-
"""生成 11-23 三表 SQL（拆分小语句）+ base64"""
import json, base64, os

BASE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(BASE, "final_data_1123.json"), encoding="utf-8"))
D = "2026-11-23"

def q(s):
    if s is None:
        return "NULL"
    return "'" + str(s).replace("'", "''") + "'"

def jl(obj):
    return "$j$" + json.dumps(obj, ensure_ascii=False) + "$j$::jsonb"

def num(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    return str(v)

stmts = {}

# ---- DELETE（覆盖写入）----
stmts["del_snapshot"] = "DELETE FROM daily_snapshot WHERE trade_date = '" + D + "'"
stmts["del_sector"] = "DELETE FROM sector_daily WHERE trade_date = '" + D + "'"
stmts["del_stock"] = "DELETE FROM stock_daily WHERE trade_date = '" + D + "'"

# ---- daily_snapshot 分 3 条 ----
snap = d
core_cols = ["trade_date","date_label","market_score","emotion","emotion_desc","zt","dt","zb","feng_rate",
             "up_cnt","down_cnt","flat_cnt","total_cnt","up_ratio","amount",
             "index_json","intl_json","dist_json","zb_list_json"]
core_vals = [
    q(D), q(snap["date_label"]), num(snap["market_score"]), q(snap["emotion"]), q(snap["emotion_desc"]),
    num(snap["pools"]["zt"]), num(snap["pools"]["dt"]), num(snap["pools"]["zb"]), num(snap["pools"]["feng_rate"]),
    num(snap["breadth"]["up"]), num(snap["breadth"]["down"]), num(snap["breadth"]["flat"]), num(snap["breadth"]["total"]),
    num(snap["breadth"]["up_ratio"]), q(snap["amount"]),
    jl(snap["index"]), jl(snap["intl"]), jl(snap["dist"]), jl(snap["zb"]),
]
stmts["snap_core"] = "INSERT INTO daily_snapshot (" + ",".join(core_cols) + ") VALUES (" + ",".join(core_vals) + ")"

stmts["snap_boards"] = ("UPDATE daily_snapshot SET leaders_json=" + jl(snap["leaders"]) +
                        ", today_sectors_json=" + jl(snap["today_sectors"]) +
                        ", sector_down_json=" + jl(snap["sector_down"]) +
                        " WHERE trade_date='" + D + "'")

stmts["snap_notes"] = "UPDATE daily_snapshot SET notes_json=" + jl(snap["notes"]) + " WHERE trade_date='" + D + "'"

# ---- sector_daily 1 条 ----
def sector_rows(hot, down, kind):
    rows = []
    for s in (hot if kind == "hot" else down):
        rows.append("(" + ",".join([q(D), q(s["name"]), num(s["today"]), num(s["w1"]), num(s["m1"]),
                                    num(s["m3"]), num(s["m6"]), q(s["ld"] if s["ld"] else None),
                                    num(s["lc"] if s["lc"] is not None else None), q(kind)]) + ")")
    return rows
all_sec = sector_rows(snap["today_sectors"], snap["sector_down"], "hot") + \
          sector_rows(snap["today_sectors"], snap["sector_down"], "down")
stmts["sector"] = "INSERT INTO sector_daily (trade_date,sector_name,today,w1,m1,m3,m6,leader_stock,leader_chg,kind) VALUES\n" + ",\n".join(all_sec)

# ---- stock_daily 分 3 条（每 7 只）----
stocks = snap["stocks"]
for gi in range(3):
    chunk = stocks[gi*7:(gi+1)*7]
    rows = []
    for st in chunk:
        rows.append("(" + ",".join([q(D), q(st["code"]), q(st["name"]), num(st["etf"]), num(st["price"]), num(st["chg"]),
                                    num(st["ma5"]), num(st["ma10"]), num(st["ma20"]), q(st["pos"]), num(st["stop"]), num(st["dist"]),
                                    num(st["total"]), q(st["grade"]), q(st["sector"]), num(st["sect_chg"]), num(st["vr"]), jl(st["dims"])]) + ")")
    stmts[f"stock_{gi+1}"] = "INSERT INTO stock_daily (trade_date,code,name,etf,price,chg,ma5,ma10,ma20,pos,stop,dist,total_score,grade,sector,sect_chg,vr,dims_json) VALUES\n" + ",\n".join(rows)

print("=== 各语句长度 ===")
for k, v in stmts.items():
    print(k, len(v), "chars")

b64 = {k: base64.b64encode(v.encode("utf-8")).decode("ascii") for k, v in stmts.items()}
json.dump(b64, open(os.path.join(BASE, "sql_split_1123.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
json.dump(stmts, open(os.path.join(BASE, "sql_raw_1123.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("\n=== base64（按顺序执行）===")
order = ["del_snapshot","del_sector","del_stock","snap_core","snap_boards","snap_notes","sector","stock_1","stock_2","stock_3"]
for k in order:
    print(f"\n# {k}")
    print(b64[k])
print("\n已写 sql_split_1123.json / sql_raw_1123.json")
