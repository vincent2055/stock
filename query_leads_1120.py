# -*- coding: utf-8 -*-
"""11-20 周期龙头股 + 领跌股 采集（妙想选股器）"""
import subprocess, csv, os, json, sys, time

SKILL_DIR = os.path.join(os.path.expanduser("~"), ".workbuddy", "skills", "mx-stocks-screener")

# (板块名, 方向, 周期)  方向: down=当天跌幅最大(领跌股), up=周期涨幅最大(周期龙头)
QUERIES = [
    # 领跌股（当天跌幅最大）—— 今日跌幅榜 TOP10
    ("其他电子", "down", ""),
    ("非金属材料", "down", ""),
    ("金属新材料", "down", ""),
    ("电子化学品", "down", ""),
    ("军工电子", "down", ""),
    ("通用设备", "down", ""),
    ("综合", "down", ""),
    ("工程咨询服务", "down", ""),
    ("互联网电商", "down", ""),
    ("自动化设备", "down", ""),
    # 1周龙头
    ("国有大型银行", "up", "近1周"),
    ("白色家电", "up", "近1周"),
    ("调味发酵品", "up", "近1周"),
    ("保险", "up", "近1周"),
    ("城商行", "up", "近1周"),
    ("股份制银行", "up", "近1周"),
    # 1月龙头
    ("白色家电", "up", "近1个月"),
    ("国有大型银行", "up", "近1个月"),
    ("饮料乳品", "up", "近1个月"),
    ("城商行", "up", "近1个月"),
    ("白酒", "up", "近1个月"),
    ("股份制银行", "up", "近1个月"),
    # 3月龙头
    ("国有大型银行", "up", "近3个月"),
    ("股份制银行", "up", "近3个月"),
    ("饮料乳品", "up", "近3个月"),
    ("养殖业", "up", "近3个月"),
    ("白酒", "up", "近3个月"),
    ("数字媒体", "up", "近3个月"),
    # 6月龙头
    ("国有大型银行", "up", "近6个月"),
    ("股份制银行", "up", "近6个月"),
    ("城商行", "up", "近6个月"),
    ("白色家电", "up", "近6个月"),
    ("医疗服务", "up", "近6个月"),
    ("养殖业", "up", "近6个月"),
]

def run_query(sector, direction, period):
    if direction == "down":
        q = "%s板块当天跌幅最大的1只股票" % sector
    else:
        q = "%s板块%s涨幅最大的1只股票" % (sector, period)
    r = subprocess.run([sys.executable, "scripts/get_data.py", "--query", q, "--select-type", "A股"],
                       cwd=SKILL_DIR, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    out = r.stdout
    csv_path = None
    for line in out.splitlines():
        if line.startswith("CSV:"):
            csv_path = line.split("CSV:")[1].strip()
            break
    if not csv_path or not os.path.exists(csv_path):
        return {"sector": sector, "period": period, "dir": direction, "ok": False, "msg": out.strip()[-200:]}
    with open(csv_path, encoding="utf-8-sig", errors="ignore") as f:
        rd = csv.reader(f)
        header = next(rd)
        row = next(rd, None)
        if not row:
            return {"sector": sector, "period": period, "dir": direction, "ok": False, "msg": "空结果"}
    name = row[2] if len(row) > 2 else ""
    code = row[1] if len(row) > 1 else ""
    chg = None
    for i, h in enumerate(header):
        if direction == "down" and h.startswith("涨跌幅"):
            chg = row[i] if i < len(row) else None
        elif direction == "up" and "区间涨跌幅" in h:
            chg = row[i] if i < len(row) else None
    return {"sector": sector, "period": period, "dir": direction, "ok": True, "name": name, "code": code, "chg": chg}

results = []
for sector, direction, period in QUERIES:
    r = run_query(sector, direction, period)
    results.append(r)
    status = "OK" if r["ok"] else "FAIL"
    if r["ok"]:
        print("%s %-8s %-10s -> %s %s%%" % (r["dir"], r["period"], r["sector"], r["name"], r["chg"]))
    else:
        print("%s %-8s %-10s -> FAIL %s" % (r["dir"], r["period"], r["sector"], r["msg"]))
    time.sleep(1.0)

json.dump(results, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lead_result_1120.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n已写入 lead_result_1120.json，共", len(results), "条，OK", sum(1 for r in results if r['ok']), "条")
