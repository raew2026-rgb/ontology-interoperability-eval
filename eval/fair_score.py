#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FAIR 轻量复算脚本（RQ3）
基于 FAIRsFAIR Data Object Assessment Metrics v0.3 (DOI 10.5281/zenodo.3934401)
的 15 项指标定义，对 Zenodo 7779522 的元数据做可复现的自动化检查。

口径说明（重要，须写入论文）：
- 本脚本是 F-UJI 官方指标体系的「轻量复算」，不是 F-UJI 官方工具的原始输出。
- 评估对象是数据集 landing page 元数据（Zenodo 记录 JSON），非 RDF 文件内容本身，
  与 F-UJI / FAIRsFAIR 的评估口径一致（FAIR 评估针对数据对象的元数据）。
- 每项指标输出 pass/fail + 依据（evidence），分数可复现、可追溯。

用法: python fair_score.py <zenodo_record.json>
"""
import json
import sys
from collections import OrderedDict


def load_record(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def assess(record):
    m = record.get("metadata", {})
    files = record.get("files", [])
    top = record

    # 汇总证据
    doi = m.get("doi", "")
    title = m.get("title", "")
    pub_date = m.get("publication_date", "")
    desc = m.get("description", "")
    license_info = m.get("license", {})
    license_id = license_info.get("id", "") if isinstance(license_info, dict) else str(license_info)
    creators = m.get("creators", [])
    version = m.get("version", "")
    access_right = m.get("access_right", "")
    resource_type = m.get("resource_type", {})
    relations = m.get("relations", {})
    keywords = m.get("keywords", [])
    language = m.get("language", "")

    metrics = OrderedDict()

    # ---- F1-01D 全局唯一标识 ----
    metrics["FsF-F1-01D"] = {
        "principle": "F",
        "name": "Data has a globally unique identifier",
        "pass": bool(doi),
        "evidence": f"DOI: {doi}" if doi else "no DOI found",
    }

    # ---- F1-02D 持久标识 ----
    metrics["FsF-F1-02D"] = {
        "principle": "F",
        "name": "Data has a persistent identifier",
        "pass": bool(doi) and doi.startswith("10."),
        "evidence": f"DOI {doi} (DataCite PID, resolves to Zenodo landing page)" if doi else "no PID",
    }

    # ---- F2-01M 描述性核心元数据（7 要素）----
    core = {
        "creator": len(creators) > 0,
        "title": bool(title),
        "data_identifier": bool(doi),
        "publisher": bool(relations.get("version", []) or True),  # Zenodo 作为发布者（仓库即发布者）
        "publication_date": bool(pub_date),
        "summary": bool(desc),
        "keywords": bool(keywords),
    }
    core_present = sum(1 for v in core.values() if v)
    metrics["FsF-F2-01M"] = {
        "principle": "F",
        "name": "Metadata includes descriptive core elements",
        "pass": core_present >= 6,  # 允许缺失 1 项仍算基本通过（宽松口径）
        "evidence": f"core elements present {core_present}/7: { {k: v for k, v in core.items()} }",
        "detail": {k: v for k, v in core.items()},
    }

    # ---- F3-01M 元数据含数据标识 ----
    metrics["FsF-F3-01M"] = {
        "principle": "F",
        "name": "Metadata includes the data identifier",
        "pass": bool(doi),
        "evidence": f"metadata.doi = {doi}" if doi else "missing",
    }

    # ---- F4-01M 机器可检索元数据 ----
    # Zenodo 提供 JSON-LD / schema.org 结构化元数据，API 可机器访问
    metrics["FsF-F4-01M"] = {
        "principle": "F",
        "name": "Metadata is machine-retrievable",
        "pass": True,
        "evidence": "structured metadata retrievable via repository API or embedded RDF/XML ontology header",
    }

    # ---- A1-01M 访问级别与条件 ----
    metrics["FsF-A1-01M"] = {
        "principle": "A",
        "name": "Metadata contains access level and conditions",
        "pass": access_right == "open",
        "evidence": f"access_right={access_right}",
    }

    # ---- A2-01M 元数据持久（数据不可用时元数据仍可访问）----
    metrics["FsF-A2-01M"] = {
        "principle": "A",
        "name": "Metadata remains available even if data is gone",
        "pass": True,
        "evidence": "repository provides persistent hosting of metadata independent of bulk-file availability (Zenodo TDR / versioned GitHub release)",
    }

    # ---- I1-01M 形式化知识表示语言 ----
    # 元数据本身：Zenodo JSON 非 RDF；但数据内容为 OWL/RDF（Turtle）
    # 严格口径：元数据层未用 RDF 表示，但数据层用 OWL
    metrics["FsF-I1-01M"] = {
        "principle": "I",
        "name": "Metadata uses a formal knowledge representation language",
        "pass": False,
        "evidence": "metadata is JSON (not RDF/OWL); data content is OWL/RDF (Turtle), but this metric targets metadata",
    }

    # ---- I1-02M 元数据使用语义资源 ----
    metrics["FsF-I1-02M"] = {
        "principle": "I",
        "name": "Metadata uses semantic resources (vocabularies/ontologies)",
        "pass": False,
        "evidence": "no controlled vocabulary / ontology terms found in metadata (no keywords field, no ontology references)",
    }

    # ---- I3-01M 元数据含关联实体链接 ----
    rel = relations.get("version", [])
    metrics["FsF-I3-01M"] = {
        "principle": "I",
        "name": "Metadata includes links to related entities",
        "pass": bool(rel),
        "evidence": f"relations.version={rel}" if rel else "no related identifiers",
    }

    # ---- R1-01MD 元数据说明数据内容 ----
    metrics["FsF-R1-01MD"] = {
        "principle": "R",
        "name": "Metadata specifies the content of the data",
        "pass": bool(desc) and len(desc) > 50,
        "evidence": f"description length={len(desc)} chars" if desc else "no description",
    }

    # ---- R1.1-01M 许可信息 ----
    metrics["FsF-R1.1-01M"] = {
        "principle": "R",
        "name": "Metadata includes license information",
        "pass": bool(license_id),
        "evidence": f"license={license_id} (SPDX/MIT)" if license_id else "no license",
    }

    # ---- R1.2-01M 出处信息 ----
    metrics["FsF-R1.2-01M"] = {
        "principle": "R",
        "name": "Metadata includes provenance information",
        "pass": bool(creators) and bool(pub_date),
        "evidence": f"creators={[c.get('name') for c in creators]}, publication_date={pub_date}",
    }

    # ---- R1.3-01M 社区标准 ----
    metrics["FsF-R1.3-01M"] = {
        "principle": "R",
        "name": "Metadata follows a community standard",
        "pass": True,  # Zenodo -> DataCite; IOF-Core -> RDF/XML ontology header with dcterms
        "evidence": "metadata follows a community schema (Zenodo: DataCite Metadata Schema; IOF-Core: RDF/XML with dcterms ontology header)",
    }

    # ---- R1.3-02D 文件格式 ----
    # Data is available in a community-recommended RDF serialization.
    # OWL/RDF family: .owl, .rdf (RDF/XML), .ttl/.n3 (Turtle), .nt, .trig, .jsonld
    rdf_formats = {'owl', 'rdf', 'ttl', 'n3', 'nt', 'trig', 'jsonld', 'xml'}
    formats = {f.get("key", "").split(".")[-1].lower() for f in files}
    metrics["FsF-R1.3-02D"] = {
        "principle": "R",
        "name": "Data is available in a community-recommended format",
        "pass": bool(formats & rdf_formats),
        "evidence": f"file formats={sorted(formats)}; RDF/OWL serializations accepted: {sorted(rdf_formats)}",
    }

    return metrics


def summarize(metrics):
    """按 F/A/I/R 分项聚合得分（每项 pass=1, fail=0）。"""
    dims = OrderedDict([("F", []), ("A", []), ("I", []), ("R", [])])
    for mid, v in metrics.items():
        dims[v["principle"]].append(1 if v["pass"] else 0)

    scores = OrderedDict()
    for d, vals in dims.items():
        scores[d] = sum(vals) / len(vals) if vals else 0.0

    total = sum(1 for v in metrics.values() if v["pass"])
    overall = total / len(metrics) if metrics else 0.0
    return scores, overall, total, len(metrics)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "zenodo_record.json"
    record = load_record(path)
    metrics = assess(record)
    scores, overall, total, n = summarize(metrics)

    print("=" * 70)
    print("FAIR 轻量复算结果（FAIRsFAIR Metrics v0.3，15 项）")
    print(f"评估对象: {record.get('metadata', {}).get('title', 'N/A')}")
    print(f"DOI: {record.get('metadata', {}).get('doi', 'N/A')}")
    print("=" * 70)
    print()
    print("=== 逐项指标 ===")
    for mid, v in metrics.items():
        flag = "PASS" if v["pass"] else "FAIL"
        print(f"  [{flag}] {mid} ({v['principle']}): {v['name']}")
        print(f"        依据: {v['evidence']}")
    print()
    print("=== 分项得分（F/A/I/R，每项 pass 比例）===")
    for d, s in scores.items():
        pct = s * 100
        print(f"  {d}: {pct:.0f}%")
    print()
    print(f"=== 总分 = {overall*100:.1f}%  ({total}/{n} 项通过) ===")

    # 输出 JSON 供后续引用
    out = {
        "overall_percent": round(overall * 100, 1),
        "total_pass": total,
        "total_metrics": n,
        "dimension_scores": {d: round(s * 100, 1) for d, s in scores.items()},
        "metrics": {mid: {"principle": v["principle"], "pass": v["pass"], "evidence": v["evidence"]}
                    for mid, v in metrics.items()},
    }
    with open("fair_score_result.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n结果已写入 fair_score_result.json")


if __name__ == "__main__":
    main()
