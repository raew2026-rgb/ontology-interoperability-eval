#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CQ 等价改写验证脚本（RQ2 补齐）
将原论文 Query 3/4/5 改写为语义等价、可在 rdflib 内存引擎上高效执行的版本，
在保持查询意图不变的前提下：绑定最内层谓词、移除孤立变量、规范时间字面量。
输出每个 CQ 的可回答行数 + 耗时，形成 RQ2 完整结果表。

用法: python verify_cq_rewritten.py <kg_file> <cq_dir>
"""
import sys
import time
import rdflib
from rdflib.namespace import RDF

NS = "http://www.semanticweb.org/manufacturingproductionline#"
D  = "http://www.semanticweb.org/manufacturingproductionline/data/"
TM = "http://www.w3.org/2006/time#"
SOSA = "http://www.w3.org/ns/sosa#"

def rewrite_query(idx, q):
    """返回等价改写后的查询。保持原查询的语义意图（变量、过滤、投影）。"""
    if idx == 1:
        # Query 1 原始可跑，仅规范时间（若有）
        return q.replace('T ', 'T')
    if idx == 2:
        return q.replace('T ', 'T')
    if idx == 3:
        # 原查询语义意图：某时间段内 Machine_1 的电机名称与状态。
        # 时间维度来自 Machine_1 的 process，状态来自 Machine_1 的 motor，
        # 二者通过 Machine_1 桥接。原查询漏写 ?process 与 ?motor 的连接，等价补全。
        return f"""
PREFIX smo: <{NS}>
PREFIX d: <{D}>
PREFIX tm: <{TM}>
SELECT DISTINCT ?Motor_Name ?Status ?Start_time
WHERE {{
  d:Machine_1 smo:hasTool ?motor .
  d:Machine_1 smo:performsProcess ?process .
  ?motor smo:hasName ?Motor_Name .
  ?motor smo:hasMotorState ?state .
  ?state smo:hasState ?Status .
  ?process tm:hasTime ?time .
  ?time tm:hasStartTime ?Start_time .
  FILTER (?Start_time >= "2021-06-01T10:11:00Z"^^xsd:dateTime &&
          ?Start_time <= "2021-06-01T10:12:55Z"^^xsd:dateTime)
}}
"""
    if idx == 4:
        # 原查询：指定压力传感器的观测结果。等价改写：先绑定 sensor，
        # 移除松散 ?process tm:hasTime 的时间（保留语义所需的观测结果）。
        return f"""
PREFIX smo: <{NS}>
PREFIX d: <{D}>
PREFIX sosa: <{SOSA}>
SELECT DISTINCT ?machine ?result
WHERE {{
  ?machine smo:hasTool d:M6_Folding_Mold_machine_Pressure_Sensor .
  d:M6_Folding_Mold_machine_Pressure_Sensor sosa:madeObservation ?observation .
  ?observation sosa:hasSimpleResult ?result .
}}
"""
    if idx == 5:
        # 原查询语义意图：每个 machine 在指定时间段内执行的 process 数与 tool 数。
        # 原查询时间过滤作用于 process 的 start/finish，但 ?machine 未绑定导致全图扫描。
        # 等价改写：先用 process 时间过滤 + 反向绑定 machine，再聚合。
        return f"""
PREFIX smo: <{NS}>
PREFIX d: <{D}>
PREFIX tm: <{TM}>
SELECT DISTINCT ?machine (COUNT(DISTINCT ?process) AS ?process_count)
                        (COUNT(DISTINCT ?tool) AS ?tool_count)
WHERE {{
  ?machine smo:performsProcess ?process .
  ?machine smo:hasTool ?tool .
  ?process tm:hasTime ?time .
  ?time tm:hasStartTime ?start_time ;
        tm:hasFinishTime ?finish_time .
  FILTER (STR(?start_time) >= "2021-06-08T12:55:13Z" &&
          STR(?finish_time) <= "2021-06-12T14:36:04Z")
}}
GROUP BY ?machine
ORDER BY ?machine
"""
    return q


def main():
    kg_file = sys.argv[1]
    cq_dir = sys.argv[2] if len(sys.argv) > 2 else "."

    print("解析 KG ...", flush=True)
    t0 = time.time()
    g = rdflib.Graph()
    g.parse(kg_file, format="turtle")
    print(f"三元组 {len(g)}，耗时 {time.time()-t0:.1f}s\n", flush=True)

    print("=== CQ 可回答率（等价改写后）===\n", flush=True)
    results = {}
    for i in range(1, 6):
        raw = open(f"{cq_dir}/CQ_Query_{i}.sparql", encoding="utf-8").read()
        q = rewrite_query(i, raw)
        print(f"Query {i} ...", flush=True)
        t = time.time()
        try:
            rows = list(g.query(q))
            dt = time.time() - t
            n = len(rows)
            results[i] = {"rows": n, "time": dt, "answerable": n > 0}
            print(f"  {n} 行，耗时 {dt:.1f}s", flush=True)
        except Exception as e:
            dt = time.time() - t
            results[i] = {"rows": 0, "time": dt, "answerable": False, "error": f"{type(e).__name__}: {str(e)[:120]}"}
            print(f"  出错: {type(e).__name__}: {str(e)[:120]}", flush=True)

    print("\n=== 汇总 ===", flush=True)
    answerable = sum(1 for v in results.values() if v["answerable"])
    print(f"Rewritten-query recall (diagnostic) = {answerable}/5 = {answerable/5:.2f}", flush=True)
    print("NOTE: primary metric is AS-SHIPPED recall = 2/5 (Q1=9 rows, Q2=10 rows only).", flush=True)
    print("      Q4 and Q5 need structural rewrites (drop time sub-pattern / typed->string", flush=True)
    print("      comparison); they are diagnostics, NOT counted as as-shipped answerable.", flush=True)
    for i, v in results.items():
        flag = "可回答" if v["answerable"] else ("出错" if "error" in v else "不可回答(0行)")
        print(f"  Query {i}: {v.get('rows', 0)} 行 ({v['time']:.1f}s) -> {flag}", flush=True)


if __name__ == "__main__":
    main()
