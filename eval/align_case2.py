#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Second-case alignment: IOF-Core (artifact) vs RGOM (reference ontology).

Mirrors the first-case metric exactly so the two cases are comparable:
  P = |C| / |S_artifact|   (share of the artifact's own vocabulary covered)
  R = |C| / |S_reference|  (share of the reference vocabulary it hits)
  F = 2PR / (P + R)
where C = exact local-name matches; no gold alignment exists (coverage, not
matcher accuracy). Reports class-level and property-level coverage, plus the
same threshold-sensitivity ladder as the first case.

Usage:
  python align_case2.py <artifact_signature.json> <reference_signature.json> [out.json]
"""
import json
import sys
from align_terms import normalize, similarity


def prf(n, n_a, n_r):
    p = n / n_a if n_a else 0.0
    r = n / n_r if n_r else 0.0
    f = 2 * p * r / (p + r) if (p + r) else 0.0
    return round(p, 4), round(r, 4), round(f, 4)


def match(a_terms, r_terms, threshold=None):
    """Return matched (artifact_term, reference_term) pairs under a strategy."""
    out = []
    for a in a_terms:
        best, best_sim = None, 0.0
        for r in r_terms:
            sim = (1.0 if a == r else 0.0) if threshold is None else similarity(a, r)
            if sim > best_sim:
                best_sim, best = sim, r
        if best is not None and best_sim >= (1.0 if threshold is None else threshold):
            out.append((a, best, round(best_sim, 4)))
    return out


def analyze_level(a_terms, r_terms, label):
    a_terms, r_terms = sorted(set(a_terms)), sorted(set(r_terms))
    exact = match(a_terms, r_terms, None)
    p, r, f = prf(len(exact), len(a_terms), len(r_terms))
    ladder = {"exact": {"matched": len(exact), "P": p, "R": r, "F": f,
                        "pairs": [{"artifact": a, "reference": b, "sim": s} for a, b, s in exact]}}
    # normalized exact
    a_n = {normalize(x) for x in a_terms}
    r_n = {normalize(x) for x in r_terms}
    m = a_n & r_n
    p, r, f = prf(len(m), len(a_n), len(r_n))
    ladder["normalized"] = {"matched": len(m), "P": p, "R": r, "F": f}
    for th in (0.90, 0.85, 0.80):
        mm = match(a_terms, r_terms, th)
        p, r, f = prf(len(mm), len(a_terms), len(r_terms))
        ladder[f"fuzzy@{th:.2f}"] = {"matched": len(mm), "P": p, "R": r, "F": f}
    return {"label": label, "n_artifact": len(a_terms), "n_reference": len(r_terms),
            "strategies": ladder}


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    art = json.load(open(sys.argv[1], encoding="utf-8"))
    ref = json.load(open(sys.argv[2], encoding="utf-8"))

    result = {
        "artifact": art.get("file"),
        "reference": ref.get("file"),
        "metric": "directional local-name coverage (no gold alignment)",
        "class": analyze_level(art.get("own_classes", []), ref.get("own_classes", []), "class"),
        "property": analyze_level(art.get("own_properties", []),
                                  ref.get("own_object_properties", []) + ref.get("own_data_properties", []),
                                  "property"),
    }

    print("=" * 68)
    print("Second-case alignment: artifact vs RGOM (exact local-name coverage)")
    print("=" * 68)
    for level in ("class", "property"):
        d = result[level]
        print(f"\n--- {level.upper()} ---  S_artifact={d['n_artifact']}  S_reference={d['n_reference']}")
        print(f"{'strategy':<14}{'matched':>9}{'P':>9}{'R':>9}{'F':>9}")
        print("-" * 50)
        for name, v in d["strategies"].items():
            print(f"{name:<14}{v['matched']:>9}{v['P']:>9.4f}{v['R']:>9.4f}{v['F']:>9.4f}")

    out = sys.argv[3] if len(sys.argv) > 3 else "data/align_case2_result.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
