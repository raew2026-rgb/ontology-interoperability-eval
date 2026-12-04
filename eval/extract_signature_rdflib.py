#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
General signature extraction (Step 1, reusable).

Unlike eval/extract_signature.py (regex, hard-coded to the RGOM namespace and
RDF/XML), this script uses rdflib and takes the "own" namespace prefix as a
parameter. It therefore works on any named RDF ontology/KG, which is what makes
the second-case (IOF-Core) comparison possible.

Counting convention (kept identical to the first case):
  - only NAMED resources are signature terms; blank nodes (owl:Restriction,
    intersectionOf, etc.) are excluded;
  - classes  = subjects of rdf:type owl:Class
  - obj props = subjects of rdf:type owl:ObjectProperty
  - data props= subjects of rdf:type owl:DatatypeProperty
  - "own" vocabulary = terms whose IRI starts with one of --own-ns prefixes.

Usage:
  python extract_signature_rdflib.py <input> --own-ns <prefix> [<prefix> ...] \
      [--format xml|turtle] [--out output.json]
"""
import argparse
import json
from collections import Counter
from urllib.parse import urlsplit

from rdflib import Graph, RDF, OWL, BNode


def local_name(iri: str) -> str:
    s = str(iri)
    for sep in ('#', '/'):
        if sep in s:
            s = s.rsplit(sep, 1)[-1]
    return s


def ns_host(iri: str) -> str:
    s = str(iri)
    try:
        return urlsplit(s).netloc or 'BNODE'
    except Exception:
        return 'BNODE'


def extract(path: str, own_prefixes, fmt: str):
    g = Graph()
    g.parse(path, format=fmt)

    classes = {s for s in g.subjects(RDF.type, OWL.Class)}
    obj_props = {s for s in g.subjects(RDF.type, OWL.ObjectProperty)}
    data_props = {s for s in g.subjects(RDF.type, OWL.DatatypeProperty)}

    def is_own(term):
        if isinstance(term, BNode):
            return False
        return any(str(term).startswith(p) for p in own_prefixes)

    def bucket(term):
        if isinstance(term, BNode):
            return 'blank-node (anonymous class/restriction)'
        s = str(term)
        for p in own_prefixes:
            if s.startswith(p):
                rest = s[len(p):]
                return 'OWN :: ' + p.rstrip('/#') + ('/' + rest.split('/')[0] if '/' in rest else '')
        return ns_host(term)

    own_classes = sorted(local_name(c) for c in classes if is_own(c))
    own_obj = sorted(local_name(p) for p in obj_props if is_own(p))
    own_data = sorted(local_name(p) for p in data_props if is_own(p))

    res = {
        'file': path,
        'format': fmt,
        'own_prefixes': own_prefixes,
        'counts': {
            'triples': len(g),
            'named_classes': len([c for c in classes if not isinstance(c, BNode)]),
            'blank_node_classes': len([c for c in classes if isinstance(c, BNode)]),
            'object_properties': len(obj_props),
            'data_properties': len(data_props),
        },
        'classes_by_namespace': dict(Counter(bucket(c) for c in classes)),
        'properties_by_namespace': dict(Counter(bucket(p) for p in (obj_props | data_props))),
        'own_classes': own_classes,
        'own_object_properties': own_obj,
        'own_data_properties': own_data,
        'own_properties': sorted(set(own_obj) | set(own_data)),
    }
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input')
    ap.add_argument('--own-ns', nargs='+', required=True,
                    help='IRI prefixes that define the artifact\'s own vocabulary')
    ap.add_argument('--format', default='xml', choices=['xml', 'turtle', 'ttl'])
    ap.add_argument('--out', default=None)
    args = ap.parse_args()

    res = extract(args.input, args.own_ns, 'xml' if args.format == 'ttl' else args.format)
    print('=== Signature extraction (rdflib, reusable) ===')
    print('file:', res['file'])
    for k, v in res['counts'].items():
        print(f'  {k}: {v}')
    print('--- classes by namespace ---')
    for k, v in sorted(res['classes_by_namespace'].items(), key=lambda x: -x[1]):
        print(f'  {k}: {v}')
    print(f"own classes: {len(res['own_classes'])} | own properties: {len(res['own_properties'])}")

    out = args.out or args.input.rsplit('.', 1)[0] + '_signature.json'
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print('written:', out)


if __name__ == '__main__':
    main()
