# -*- coding: utf-8 -*-
"""11-27 生成细粒度小语句 SQL + base64（每条 < 900 字符，便于逐条执行）"""
import json, base64, os

BASE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(BASE, "final_data_1127.json"), encoding="utf-8"))
D = "2026-11-27"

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

stmts = {}  # 有序 dict

stmts["del_snapshot"] = "DELETE FROM daily_snapshot WHERE trade_date = '" + D + "'"
stmts["del_sector"] = "DELETE FROM sector_daily WHERE trade_date = '" + D + "'"
stmts["del_stock"] = "DELETE FROM stock_daily WHERE trade_date = '" + D + "'"

snap = d
# 1) core INSERT
cols = ["trade_date","date_label","market_score","emotion","emotion_desc","zt","dt","zb","feng_rate",
        "up_cnt","down_cnt","flat_cnt","total_cnt","up_ratio","amount"]
vals = [q(D), q(snap["date_label"]), num(snap["market_score"]), q(snap["emotion"]), q(snap["emotion_desc"]),
        num(snap["pools"]["zt"]), num(snap["pools"]["dt"]), num(snap["pools"]["zb"]), num(snap["pools"]["feng_rate"]),
        num(snap["breadth"]["up"]), num(snap["breadth"]["down"]), num(snap["breadth"]["flat"]), num(snap["breadth"]["total"]),
        num(snap["breadth"]["up_ratio"]), q(snap["amount"])]
stmts["snap_core"] = "INSERT INTO daily_snapshot (" + ",".join(cols) + ") VALUES (" + ",".join(vals) + ")"

# 2) 分字段 UPDATE
for k, col in [("index","index_json"), ("intl","intl_json"), ("dist","dist_json"), ("zb","zb_list_json")]:
    stmts["snap_" + k] = "UPDATE daily_snapshot SET " + col + "=" + jl(snap[k]) + " WHERE trade_date='" + D + "'"

# leaders 拆 w1/m1/m3/m6，jsonb 合并
for p in ["w1", "m1", "m3", "m6"]:
    stmts["snap_lead_" + p] = ("UPDATE daily_snapshot SET leaders_json = COALESCE(leaders_json,'{}'::jsonb) || " +
                               jl({p: snap["leaders"][p]}) + " WHERE trade_date='" + D + "'")
# today_sectors / sector_down 整段
stmts["snap_today"] = "UPDATE daily_snapshot SET today_sectors_json=" + jl(snap["today_sectors"]) + " WHERE trade_date='" + D + "'"
stmts["snap_down"] = "UPDATE daily_snapshot SET sector_down_json=" + jl(snap["sector_down"]) + " WHERE trade_date='" + D + "'"
# notes 拆 4 段，jsonb 合并
for k in ["plan", "scenarios", "insight", "emotion_note"]:
    stmts["snap_note_" + k] = ("UPDATE daily_snapshot SET notes_json = COALESCE(notes_json,'{}'::jsonb) || " +
                               jl({k: snap["notes"][k]}) + " WHERE trade_date='" + D + "'")

# 3) sector_daily 每条一行
for i, s in enumerate(snap["today_sectors"] + snap["sector_down"]):
    kind = "hot" if i < 10 else "down"
    stmts[f"sector_{i}"] = ("INSERT INTO sector_daily (trade_date,sector_name,today,w1,m1,m3,m6,leader_stock,leader_chg,kind) VALUES ("
        + ",".join([q(D), q(s["name"]), num(s["today"]), num(s["w1"]), num(s["m1"]), num(s["m3"]), num(s["m6"]),
                    q(s["ld"] if s["ld"] else None), num(s["lc"] if s["lc"] is not None else None), q(kind)]) + ")")

# 4) stock_daily 每条一行
for i, st in enumerate(snap["stocks"]):
    stmts[f"stock_{i}"] = ("INSERT INTO stock_daily (trade_date,code,name,etf,price,chg,ma5,ma10,ma20,pos,stop,dist,total_score,grade,sector,sect_chg,vr,dims_json) VALUES ("
        + ",".join([q(D), q(st["code"]), q(st["name"]), num(st["etf"]), num(st["price"]), num(st["chg"]),
                    num(st["ma5"]), num(st["ma10"]), num(st["ma20"]), q(st["pos"]), num(st["stop"]), num(st["dist"]),
                    num(st["total"]), q(st["grade"]), q(st["sector"]), num(st["sect_chg"]), num(st["vr"]), jl(st["dims"])]) + ")")

print("语句数:", len(stmts))
maxlen = max(len(v) for v in stmts.values())
print("最长语句:", maxlen, "字符")
b64 = {k: base64.b64encode(v.encode("utf-8")).decode("ascii") for k, v in stmts.items()}
maxb = max(len(v) for v in b64.values())
print("最长base64:", maxb, "字符")
json.dump(b64, open(os.path.join(BASE, "sql_small_1127.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
# 输出到文件供读取
with open(os.path.join(BASE, "sql_small_1127.txt"), "w", encoding="utf-8") as f:
    for k, v in b64.items():
        f.write(k + "\t" + v + "\n")
print("已写 sql_small_1127.json / sql_small_1127.txt")
