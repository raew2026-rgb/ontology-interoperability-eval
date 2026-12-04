#!/usr/bin/env python3
"""
P1 - 签名抽取脚本（Signature Extraction）
用途：从工业本体/知识图谱 OWL 文件中抽取词汇签名（类、对象属性、数据属性、个体），
      并按命名空间分类，区分"自有词汇"与"外部复用词汇"。

依赖：仅 Python 标准库（re, json, collections），不依赖 rdflib/owlready2，
      保证"工具无关、纯 CPU、可脚本化"。

用法：python extract_signature.py <input.owl> [output.json]
"""

import re
import json
import sys
from collections import Counter

NS_SMO = 'http://www.semanticweb.org/manufacturingproductionline#'


def ns_of(iri: str) -> str:
    """将 IRI 归类到命名空间，用于区分自有 vs 复用词汇。"""
    if iri.startswith(NS_SMO):
        return 'smo(RGOM自有)'
    if 'bdi.si.ehu' in iri or 'ExtruOnt' in iri:
        return 'ExtruOnt'
    if 'infoneer.txstate' in iri or 'MSDL' in iri:
        return 'MSDL'
    if 'obolibrary' in iri or 'BFO' in iri:
        return 'BFO'
    if 'ssn' in iri or 'sosa' in iri or 'ssnx' in iri:
        return 'SSN/SOSA'
    if 'ontology-of-units-of-measure' in iri or 'om-2' in iri:
        return 'OM(单位)'
    if 'CommonCoreOntologies' in iri or 'ontologyrepository' in iri:
        return 'CCO'
    if 'purl.org/dc' in iri or 'dublincore' in iri:
        return 'DublinCore'
    if 'w3.org/2006/time' in iri:
        return 'Time'
    if 'w3.org/2001/XMLSchema' in iri or 'xsd' in iri:
        return 'XSD'
    if 'w3.org/1999' in iri or 'w3.org/2000/01/rdf-schema' in iri or 'w3.org/2002/07/owl' in iri:
        return 'RDF/RDFS/OWL'
    return '其他/未知'


def extract_signature(owl_path: str) -> dict:
    content = open(owl_path, encoding='utf-8').read()

    classes = re.findall(r'<owl:Class rdf:about="([^"]+)"', content)
    obj_props = re.findall(r'<owl:ObjectProperty rdf:about="([^"]+)"', content)
    data_props = re.findall(r'<owl:DatatypeProperty rdf:about="([^"]+)"', content)
    individuals = re.findall(r'<owl:NamedIndividual rdf:about="([^"]+)"', content)

    result = {
        'file': owl_path,
        'counts': {
            'classes': len(classes),
            'object_properties': len(obj_props),
            'data_properties': len(data_props),
            'individuals': len(individuals),
        },
        'classes_by_namespace': dict(Counter(ns_of(c) for c in classes)),
        'object_properties_by_namespace': dict(Counter(ns_of(p) for p in obj_props)),
        'data_properties_by_namespace': dict(Counter(ns_of(p) for p in data_props)),
        'own_classes': sorted([c.replace(NS_SMO, '') for c in classes if c.startswith(NS_SMO)]),
        'own_object_properties': sorted([p.replace(NS_SMO, '') for p in obj_props if p.startswith(NS_SMO)]),
        'own_data_properties': sorted([p.replace(NS_SMO, '') for p in data_props if p.startswith(NS_SMO)]),
    }
    return result


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    owl_path = sys.argv[1]
    out_path = sys.argv[2] if len(sys.argv) > 2 else owl_path.replace('.owl', '_signature.json')

    sig = extract_signature(owl_path)

    print('=== 签名抽取结果 ===')
    print(f"文件: {owl_path}")
    print(f"类: {sig['counts']['classes']} | 对象属性: {sig['counts']['object_properties']} "
          f"| 数据属性: {sig['counts']['data_properties']} | 个体: {sig['counts']['individuals']}")
    print('\n--- 类按命名空间 ---')
    for k, v in sig['classes_by_namespace'].items():
        print(f'  {k}: {v}')
    print('\n--- RGOM 自有类清单 ---')
    print(', '.join(sig['own_classes']))

    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(sig, f, ensure_ascii=False, indent=2)
    print(f'\n签名已保存: {out_path}')


if __name__ == '__main__':
    main()
