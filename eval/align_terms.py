#!/usr/bin/env python3
"""
P2 - 术语对齐脚本（Term Alignment）第一版：字符串匹配
用途：将知识图谱的词汇签名与参考本体（RGOM）的术语做字符串级对齐，
      计算 Precision / Recall / F-measure（沿用 OAEI 口径）。

对齐策略（本版）：
  1. 签名抽取：分别抽取 KG 与参考本体的类标签。
  2. 标签归一化：小写、去下划线/连字符、去空格。
  3. 精确匹配 + 编辑距离（Levenshtein）模糊匹配（阈值可配）。

指标（OAEI 口径）：
  Precision = |正确匹配| / |返回的匹配|
  Recall    = |正确匹配| / |参考本体应匹配的术语|
  F-measure = 2PR / (P+R)

依赖：仅 Python 标准库。纯 CPU、可脚本化。

用法：python align_terms.py <kg_signature.json> <reference_signature.json> [threshold]
"""

import json
import sys
import re


def normalize(label: str) -> str:
    """标签归一化：去命名空间前缀、小写、去分隔符。"""
    if '#' in label:
        label = label.split('#')[-1]
    if '/' in label:
        label = label.rsplit('/', 1)[-1]
    label = label.lower()
    label = re.sub(r'[_\- ]+', '', label)
    return label


def levenshtein(a: str, b: str) -> int:
    """编辑距离（Levenshtein），纯 Python 实现。"""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        curr = [i] + [0] * lb
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[lb]


def similarity(a: str, b: str) -> float:
    """归一化相似度 0~1。"""
    na, nb = normalize(a), normalize(b)
    if na == nb:
        return 1.0
    max_len = max(len(na), len(nb))
    if max_len == 0:
        return 0.0
    return 1.0 - levenshtein(na, nb) / max_len


def align(kg_terms, ref_terms, threshold=0.9):
    """返回 (matches, precision, recall, f1)。"""
    matches = []
    for kg_t in kg_terms:
        best = None
        best_sim = 0.0
        for ref_t in ref_terms:
            sim = similarity(kg_t, ref_t)
            if sim > best_sim:
                best_sim = sim
                best = ref_t
        if best is not None and best_sim >= threshold:
            matches.append({'kg_term': kg_t, 'ref_term': best, 'similarity': round(best_sim, 4)})

    n_matches = len(matches)
    n_kg = len(kg_terms)
    n_ref = len(ref_terms)

    precision = n_matches / n_kg if n_kg else 0.0
    recall = n_matches / n_ref if n_ref else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    return matches, precision, recall, f1


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    kg_sig = json.load(open(sys.argv[1], encoding='utf-8'))
    ref_sig = json.load(open(sys.argv[2], encoding='utf-8'))
    threshold = float(sys.argv[3]) if len(sys.argv) > 3 else 0.9

    # KG 术语 = 自有类（作为待对齐的词汇）
    kg_terms = kg_sig.get('own_classes', [])
    # 参考术语 = RGOM 自有类
    ref_terms = ref_sig.get('own_classes', [])

    matches, p, r, f1 = align(kg_terms, ref_terms, threshold)

    print('=== 术语对齐结果（字符串匹配，阈值 %.2f）===' % threshold)
    print(f'KG 自有类: {len(kg_terms)} | 参考本体自有类: {len(ref_terms)}')
    print(f'匹配数: {len(matches)}')
    print(f'Precision: {p:.4f} | Recall: {r:.4f} | F-measure: {f1:.4f}')
    print('\n--- 匹配明细 ---')
    for m in matches:
        print(f"  {m['kg_term']}  ->  {m['ref_term']}  (sim={m['similarity']})")


if __name__ == '__main__':
    main()
