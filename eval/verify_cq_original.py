#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CQ 原样执行脚本（RQ2 主口径）

严格原样执行 data/cq/ 下的 5 条能力问题（competency questions），不做任何
改写、归一化或语义修补，从而得到论文报告的 **as-shipped recall = 2/5**。

与 verify_cq_rewritten.py 的分工：
  - 本脚本：主口径（as-shipped）——原样执行，Q1/Q2 跑通并返回非空。
  - verify_cq_rewritten.py：诊断口径（rewritten）——对 Q3/Q4/Q5 做等价改写
    后执行，仅用于刻画缺陷，不计入 answerability。

关键点：
  - 每一条查询都在子进程 + 超时保护下执行，避免 Q3/Q4 因笛卡尔积爆炸
    （?process / ?machine / ?time 等变量未正确连接）而卡死主进程。
  - 输出每条查询的 rows / 耗时 / 错误类型，以及最终的 as-shipped recall。

用法: python verify_cq_original.py <kg_file> <cq_dir> [timeout_seconds]
"""
import sys
import os
import time
import json
import subprocess
import tempfile


def run_one(kg_file, sparql_file, timeout):
    """在子进程中原样执行单条查询，返回 (rows, elapsed, outcome, message)。"""
    code = r'''
import sys, time, json, rdflib
kg_file, sparql_file = sys.argv[1], sys.argv[2]
t0 = time.time()
g = rdflib.Graph()
g.parse(kg_file, format="turtle")
raw = open(sparql_file, encoding="utf-8").read()
try:
    rows = list(g.query(raw))
    print(json.dumps({"rows": len(rows), "elapsed": round(time.time()-t0, 2)}))
except Exception as e:
    # 语法/解析/类型转换等执行期错误：查询可解析但求值失败（例如 Q5 的
    # typed-vs-untyped 比较触发 Literal 转换失败），语义上等价于 0 行。
    print(json.dumps({"rows": 0, "elapsed": round(time.time()-t0, 2),
                      "eval_error": type(e).__name__ + ": " + str(e)[:200]}))
'''
    try:
        proc = subprocess.run(
            [sys.executable, "-c", code, kg_file, sparql_file],
            capture_output=True, text=True, timeout=timeout,
        )
        if proc.returncode != 0:
            return 0, timeout, "error", proc.stderr.strip()[:200]
        out = json.loads(proc.stdout.strip().splitlines()[-1])
        return out["rows"], out["elapsed"], "ok", ""
    except subprocess.TimeoutExpired:
        return 0, timeout, "timeout", "cartesian-product explosion (query did not terminate)"


def main():
    kg_file = sys.argv[1]
    cq_dir = sys.argv[2] if len(sys.argv) > 2 else "data/cq"
    timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 120.0

    print("=== CQ 可回答率（as-shipped，原样执行）===\n", flush=True)
    results = {}
    for i in range(1, 6):
        f = os.path.join(cq_dir, f"CQ_Query_{i}.sparql")
        print(f"Query {i} ...", flush=True)
        rows, elapsed, outcome, msg = run_one(kg_file, f, timeout)
        results[i] = {"rows": rows, "elapsed": elapsed, "outcome": outcome, "message": msg}
        if outcome == "ok":
            print(f"  {rows} 行，耗时 {elapsed:.1f}s", flush=True)
        else:
            print(f"  {outcome}: {msg}", flush=True)

    answerable = sum(1 for v in results.values() if v["outcome"] == "ok" and v["rows"] > 0)
    print("\n=== 汇总 ===", flush=True)
    print(f"AS-SHIPPED recall = {answerable}/5", flush=True)
    for i, v in results.items():
        flag = "answerable" if (v["outcome"] == "ok" and v["rows"] > 0) else v["outcome"]
        print(f"  Query {i}: {v['rows']} 行 ({v['elapsed']:.1f}s) -> {flag}", flush=True)

    out = {
        "as_shipped_recall": f"{answerable}/5",
        "results": results,
    }
    with open("verify_cq_original_result.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\n结果已写入 verify_cq_original_result.json", flush=True)


if __name__ == "__main__":
    main()
