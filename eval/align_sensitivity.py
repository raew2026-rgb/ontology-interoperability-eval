#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对齐阈值敏感性分析（回应审稿意见 P1-3）
问题：类层级 F=0.3125 是"exact-name"匹配的结果。若放宽为模糊匹配，
      结果会怎样变化？这决定 F 是数据的固有属性还是方法选择的产物。

策略：
  - exact          : 精确 local-name 匹配
  - normalized     : 小写 + 去下划线/连字符/空格后精确匹配
  - fuzzy@0.90/0.85/0.80 : 归一化编辑距离相似度 >= 阈值
对每种策略计算 class-level 的 P = |C|/|S_KG|, R = |C|/|S_O|, F = 2PR/(P+R)。

用法: python align_sensitivity.py <kg.owl> <rgom_signature.json>
"""
import sys
import json
import rdflib
from rdflib.namespace import RDF

sys.path.insert(0, ".")
from align_terms import normalize, similarity

NS = "http://www.semanticweb.org/manufacturingproductionline#"


def kg_classes(owl_path):
    g = rdflib.Graph()
    g.parse(owl_path, format="turtle")
    classes = set()
    for s, o in g.subject_objects(RDF.type):
        o = str(o)
        if o.startswith(NS):
            classes.add(o.replace(NS, ""))
    return sorted(classes)


def match(kg_terms, ref_terms, threshold=None):
    matched = []
    for k in kg_terms:
        best, best_sim = None, 0.0
        for r in ref_terms:
            if threshold is None:  # exact
                sim = 1.0 if k == r else 0.0
            else:
                sim = similarity(k, r)
            if sim > best_sim:
                best_sim, best = sim, r
        if best is not None and best_sim >= (1.0 if threshold is None else threshold):
            matched.append((k, best, best_sim))
    return matched


def prf(n_match, n_kg, n_ref):
    p = n_match / n_kg if n_kg else 0.0
    r = n_match / n_ref if n_ref else 0.0
    f = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f


def main():
    kg_path = sys.argv[1]
    sig_path = sys.argv[2]
    kg = kg_classes(kg_path)
    ref = json.load(open(sig_path, encoding="utf-8"))["own_classes"]
    print(f"S_KG={len(kg)} (KG smo classes), S_O={len(ref)} (RGOM own classes)\n")

    strategies = [("exact", None), ("fuzzy@0.90", 0.90),
                  ("fuzzy@0.85", 0.85), ("fuzzy@0.80", 0.80)]
    print(f"{'strategy':<14}{'matched':>9}{'P':>9}{'R':>9}{'F':>9}")
    print("-" * 50)
    results = {}
    for name, th in strategies:
        m = match(kg, ref, th)
        p, r, f = prf(len(m), len(kg), len(ref))
        results[name] = {"matched": len(m), "P": round(p, 4), "R": round(r, 4), "F": round(f, 4)}
        print(f"{name:<14}{len(m):>9}{p:>9.4f}{r:>9.4f}{f:>9.4f}")

    # 归一化精确匹配（normalize 后 ==）
    kg_n = {normalize(x) for x in kg}
    ref_n = {normalize(x) for x in ref}
    m_norm = kg_n & ref_n
    p, r, f = prf(len(m_norm), len(kg_n), len(ref_n))
    print(f"{'normalized':<14}{len(m_norm):>9}{p:>9.4f}{r:>9.4f}{f:>9.4f}")
    results["normalized"] = {"matched": len(m_norm), "P": round(p, 4), "R": round(r, 4), "F": round(f, 4)}

    with open("align_sensitivity_result.json", "w", encoding="utf-8") as fp:
        json.dump(results, fp, indent=2)
    print("\nSaved align_sensitivity_result.json")


if __name__ == "__main__":
    main()
