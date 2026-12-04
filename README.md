# A Reproducible, Tool-Agnostic Assessment of Industrial Ontology Interoperability

A lightweight, tool-agnostic, CPU-only, and scriptable evaluation pipeline that
measures three facets of **published industrial semantic artifacts** — **vocabulary
coverage against a reference ontology**, **as-shipped competency-question (CQ)
answerability**, and **data FAIRness** — *without constructing a new ontology or matcher*.

The pipeline is demonstrated on **two independent artifacts** assessed against the same
RGOM reference: an instance-level manufacturing KG (Zenodo 7779522) and the IOF Core
Ontology (a BFO-grounded mid-level schema). Case 2 exercises all three steps that apply
to a schema (coverage + FAIR; CQ is N/A because a schema has no instances).

> Terminology note: the P/R/F values reported here are **directional set-overlap
> (coverage) statistics**, not OAEI matcher accuracy against a gold alignment — no gold
> alignment exists for the assessed artifact. See `eval/align_terms.py`.

This repository accompanies the paper submitted to **AIITA 2027** (7th International
Conference on Artificial Intelligence and Industrial Technology Applications).

---

## Overview

The pipeline takes an industrial semantic artifact and a reference ontology as
interchangeable inputs, and produces up to three quantitative results:

| Dimension | Metric | Output |
|---|---|---|
| Vocabulary coverage | Directional P/R/F over term sets; threshold sensitivity | `align_terms.py`, `align_sensitivity.py`, `align_case2.py` |
| Competency-question answerability | **As-shipped** CQ recall (primary); repairs are diagnostics only (KG with instances only) | `verify_cq_original.py`, `verify_cq_rewritten.py` |
| Data FAIRness | F / A / I / R sub-scores (FAIRsFAIR v0.3) | `fair_score.py` |

The four-step pipeline is:

```
Signature extraction  ->  Vocabulary coverage  ->  CQ verification  ->  FAIR scoring
                                                    (instances only)
```

**CQ criterion:** a CQ counts as answerable only if its *unmodified* query returns a row.
Repairs that require rewriting query structure (filters, joins) are reported as
diagnostics, not counted toward recall — they measure query engineering, not the KG's
interoperability.

The only runtime dependency is [`rdflib`](https://rdflib.readthedocs.io/), a pure-Python
RDF library. The first two steps (`extract_signature.py`, `align_terms.py`) use only the
Python standard library.

---

## Repository layout

```
.
├── eval/
│   ├── extract_signature.py      # Step 1a: regex signature extraction (stdlib, RDF/XML)
│   ├── extract_signature_rdflib.py # Step 1b: reusable rdflib extractor, parameterized own namespace
│   ├── align_terms.py            # Step 2a: directional coverage P/R/F (stdlib only)
│   ├── align_sensitivity.py      # Step 2b: matching-threshold sensitivity (rdflib)
│   ├── align_case2.py            # Step 2c: Case-2 class/property coverage + sensitivity (rdflib)
│   ├── verify_cq_original.py     # Step 3a: as-shipped CQ execution, primary recall 2/5 (rdflib, subprocess + timeout)
│   ├── verify_cq_rewritten.py    # Step 3b: diagnostic rewritten-query execution (rdflib)
│   ├── fair_score.py             # Step 4: FAIR scoring (stdlib only, repository-neutral)
│   └── download_robust.py        # helper: resumable download of large files
├── data/
│   ├── cq/                       # the 5 competency questions (SPARQL) from the source dataset
│   ├── case2/                    # IOF Core Ontology signature, metadata record, results, and Core.rdf
│   └── Directory_description.txt # upstream dataset description
├── requirements.txt
└── LICENSE
```

> Note: the assessment dataset (`10-Days-KGs.owl`, 72 MB) and the reference ontology
> (`rgom.owl`) are **not** bundled here. They are downloaded at runtime from their
> public sources (see below), keeping this repository small and avoiding any license
> re-distribution concerns.

---

## Evaluation objects (inputs)

### Assessment dataset (the KG under test)

- **Name:** "A Benchmark Dataset with Knowledge Graph Generation for Industry 4.0
  Production Lines"
- **Location:** Zenodo record `7779522` — <https://zenodo.org/records/7779522>
- **DOI:** `10.5281/zenodo.7779522`
- **License:** MIT
- **File used:** `10-Days-KGs.owl` (Turtle, 72 MB; 842,223 triples, 186,037 named individuals)

### Reference ontology (the alignment target)

- **Name:** Reference Generalized Ontological Model (RGOM)
- **Canonical publication:** Yahya, Breslin, Ali, *"Semantic Web and Knowledge Graphs
  for Industry 4.0"*, Applied Sciences 11(11):5110 (2021), DOI `10.3390/app11115110`
  (CC BY 4.0)
- **OWL file:** `rgom.owl` — <https://github.com/MuhammadYahta/rgom>

> **License note.** RGOM's canonical scholarly source is CC BY 4.0. Its GitHub mirror
> carries a GPL-3.0 tag. This pipeline only *reads* `rgom.owl` at runtime as an external
> input; it does not embed, modify, or redistribute RGOM content. Download `rgom.owl`
> yourself from the public source and place it under `data/`.

### Second assessment artifact (Case 2)

- **Name:** IOF Core Ontology, Release 202603
- **Location:** IOF GitHub repository — <https://github.com/iofoundry/ontology>
- **Canonical spec:** <https://spec.industrialontologies.org/ontology/core/Core/>
- **License:** MIT
- **File used:** `core/Core.rdf` (RDF/XML, 4,232 triples; 90 own classes, 85 own properties)
- **Kind:** BFO-grounded mid-level *schema* (no instances, no competency questions); only
  vocabulary coverage and FAIR are applicable. A copy is bundled under `data/case2/`.

---

## Installation

```bash
python -m pip install -r requirements.txt
```

Requires Python 3.9+.

---

## Usage

### 0. Obtain the inputs

Download the assessment KG and the reference ontology into `data/`:

```bash
cd data
# the 10-day KG (72 MB) — browser download is fastest; or use the helper:
python ../eval/download_robust.py \
  "https://zenodo.org/api/records/7779522/files/10-Days-KGs.owl/content" \
  "10-Days-KGs.owl"

# the reference ontology (rgom.owl, ~103 KB)
curl -sL -H "Accept: application/vnd.github.raw" \
  "https://api.github.com/repos/MuhammadYahta/rgom/contents/rgom.owl" -o rgom.owl
```

### 1. Signature extraction

```bash
python eval/extract_signature.py data/rgom.owl data/rgom_signature.json
```

### 2. Vocabulary coverage (P / R / F)

```bash
python eval/extract_signature.py data/10-Days-KGs.owl data/kg_signature.json
python eval/align_terms.py data/kg_signature.json data/rgom_signature.json
```

> Note: `extract_signature.py` is regex-based and targets RDF/XML serialization. For the
> Turtle KG, extract the actually-used vocabulary via `rdflib` (see
> `verify_cq_rewritten.py` for the same parse pattern), or re-serialize the KG to
> RDF/XML first. P/R/F here are directional coverage statistics, not matcher accuracy.

**Threshold sensitivity** (shows the reported F is not a threshold artifact):

```bash
python eval/align_sensitivity.py data/10-Days-KGs.owl data/rgom_signature.json
```

This compares exact, normalized, and fuzzy (0.90/0.85/0.80) matching; all strategies
yield the same 15 covered classes (F = 0.3125).

### 3. Competency-question verification

```bash
# primary metric: as-shipped recall (unmodified queries, subprocess + timeout)
python eval/verify_cq_original.py data/10-Days-KGs.owl data/cq

# diagnostic view: minimal repairs for the failing queries
python eval/verify_cq_rewritten.py data/10-Days-KGs.owl data/cq
```

The primary `as-shipped` recall is 2/5 (Query 1 = 9 rows, Query 2 = 10 rows;
Query 3 and Query 4 time out from cartesian-product blow-up; Query 5 returns 0
rows from a typed-vs-untyped comparison). Rewritten-query figures are reported
separately as diagnostics, not counted toward recall.

### 4. FAIR scoring

```bash
# fetch the Zenodo metadata record (once)
curl -sL "https://zenodo.org/api/records/7779522" -o data/zenodo_record.json
python eval/fair_score.py data/zenodo_record.json
```

### 5. Second artifact (Case 2) — IOF Core Ontology

The reusable `rdflib` extractor takes the artifact's own IRI namespace as a parameter,
so switching artifacts needs no regex changes. `Core.rdf` is bundled at
`data/case2/Core.rdf`; for FAIR, a metadata record assembled from the ontology's own
RDF/XML header and its versioned release page is bundled as
`data/case2/iof_core_record.json` (no DOI — IOF Core is distributed via GitHub release).

```bash
# signature (own namespaces = IOF construct + core)
python eval/extract_signature_rdflib.py data/case2/Core.rdf \
  --own-ns "https://spec.industrialontologies.org/ontology/construct/" \
           "https://spec.industrialontologies.org/ontology/core/" \
  --format xml --out data/case2/iof_core_signature.json

# class + property coverage against RGOM, with threshold sensitivity
python eval/align_case2.py data/case2/iof_core_signature.json \
  data/rgom_signature.json data/case2/align_case2_result.json

# FAIR scoring (same 15 metrics, repository-neutral)
python eval/fair_score.py data/case2/iof_core_record.json
```

Expected (exact local-name): class F = 0.0405 (3/90 vs 58), property F = 0.0283 (3/85
vs 127); FAIR 53.3% (F 20 / A 100 / I 0 / R 100). CQ verification is **N/A** — IOF Core
has no instances. Pre-computed outputs are under `data/case2/` for inspection.

> **Interpretation boundary.** IOF Core is a mid-level ontology and RGOM a domain
> ontology; their differing abstraction levels make low name overlap expected, not a
> defect. The comparison shows name-based interoperability is weak even between
> reputable industrial ontologies in the same broad domain, and that the pipeline is
> not tuned to Case 1 (a different serialization needed only a parameterized extractor).

---

## Data-quality caveats (documented findings)

The pipeline surfaced reproducible interoperability defects in the source KG that any
re-evaluation will also encounter:

1. **40,700 non-ISO-8601 timestamps** — `2021-06-01T 08:45:01Z` (a space after `T`).
   The `verify_cq_rewritten.py` script expects the timestamp format to be normalized;
   see the `T ` replacement in the script.
2. **All 40,700 time literals (20,350 start + 20,350 finish) lack an `xsd:dateTime` datatype** (`datatype=None`), which
   makes standard typed time-range filters return zero results.
3. **SPARQL syntax defects in the upstream CQ catalog** — trailing whitespace in
   `PREFIX tm:` declarations and lowercase `Select`.
4. **Loosely connected variables** in some CQs, which cause cartesian-product blow-up on
   lightweight SPARQL engines (rdflib).

These defects are *findings*, not bugs in this pipeline. They are part of what the
pipeline is designed to expose.

---

## Reproducibility

All numbers reported in the paper can be regenerated by running the steps above on the
same inputs; pre-computed outputs for both cases are under `data/` and `data/case2/`.
The only software dependency is `rdflib`; everything else is the Python standard
library. No GPU, no database, and no proprietary tooling is required. Switching the
assessment artifact (Case 1 KG → Case 2 ontology) requires only the parameterized
signature extractor; the downstream coverage and FAIR steps are unchanged.

---

## Citation

```bibtex
@inproceedings{wang2027industrial,
  title     = {A Reproducible, Tool-Agnostic Assessment of Industrial Ontology
               Interoperability},
  author    = {Wang, Ruiying and Zhang, Manli},
  booktitle = {Proc. 7th Int. Conf. on Artificial Intelligence and Industrial
               Technology Applications (AIITA 2027)},
  year      = {2027},
  note      = {IEEE, Suzhou, China}
}
```

---

## License

This repository is released under the MIT License. See [LICENSE](LICENSE).

The assessment dataset (Zenodo 7779522) is MIT-licensed. The reference ontology (RGOM)
is CC BY 4.0 at its canonical scholarly source; obtain it independently from the public
repository.
