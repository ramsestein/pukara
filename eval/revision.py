"""Complementary analyses requested in peer review (MEDDOCAN test).

Runs the frozen detector once per document and writes the breakdowns that
`eval/meddocan.py` does not store: strict coverage by class and by document
region, residual fragments of direct identifiers, results by number of BERT
windows, and the narrative body evaluated as an independent input.

    python -m eval.revision --out eval/results/revision.json

No detector, threshold or metric definition is changed.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from collections import Counter
from pathlib import Path

from eval import common
from eval.meddocan import git_revision, load_documents

_HEADER_END = re.compile(r"^M[ée]dico:.*$", re.M)
_TAIL_START = re.compile(r"^\s*(?:Remitido por|Responsable cl[ií]nico)\s*:", re.M)


def regions(text: str) -> tuple:
    """(end of the structured header, start of the signature block)."""
    m = _HEADER_END.search(text)
    head = m.end() if m else 0
    tails = [t.start() for t in _TAIL_START.finditer(text) if t.start() > head]
    return head, (min(tails) if tails else len(text))


def shape(text: str) -> str:
    return re.sub(r"[^\W\d_]+", "a", re.sub(r"\d", "9", text))


def _summary(rows: list) -> dict:
    out = Counter(r["status"] for r in rows)
    return {
        "total": len(rows),
        "neutralized": sum(r["covered"] for r in rows),
        "full": out["full"], "partial": out["partial"], "missed": out["missed"],
        "alnum_residual": sum(r["alnum_residual"] for r in rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Peer-review analyses")
    parser.add_argument("--corpus", default="data/meddocan/corpus")
    parser.add_argument("--model-dir", default=None)
    parser.add_argument("--out", default="eval/results/revision.json")
    args = parser.parse_args()

    docs = load_documents(["test"], Path(args.corpus))
    predictor = common.Predictor("combined", args.model_dir)
    anon = predictor._anon
    rows, body_rows, per_doc = [], [], []
    body_tokens = body_altered = 0

    for name, text, gold in docs:
        _out, removed, preds, escaped = common.anonymize_with_removed(anon, text)
        if escaped != text:
            preds = predictor.detect(text)
        kept = bytearray(b"\x01" * len(text))
        for s, e in removed:
            kept[s:e] = bytes(e - s)
        head, tail = regions(text)
        n_tok = len(anon.tokenizer(text, add_special_tokens=False,
                                   truncation=False)["input_ids"])
        doc_rows = []
        for g, cov in zip(gold, common.strict_coverage(text, gold, removed)):
            s, e = g["start"], g["end"]
            doc_rows.append({
                "label": g["label"], "status": cov["status"],
                "alnum_residual": cov["alnum_residual"],
                "covered": any(common._span_overlap(g, p) for p in preds),
                "region": "header" if e <= head else "signature" if s >= tail else "body",
                "gold": text[s:e],
                "visible": "".join(text[i] if kept[i] else "·" for i in range(s, e)),
            })
        rows += doc_rows
        direct = [r for r in doc_rows if r["label"] in common.CRITICAL_TAGS]
        per_doc.append({
            "doc": name, "tokens": n_tok,
            "windows": 1 if n_tok <= 510 else 2 if n_tok <= 892 else 3,
            "covered": sum(r["covered"] for r in doc_rows), "total": len(doc_rows),
            "direct_leak": any(not r["covered"] for r in direct),
            "wide_leak": any(not r["covered"] for r in doc_rows
                             if r["label"] in common.WIDE_TAGS),
            "any_leak": any(not r["covered"] for r in doc_rows),
            "direct_fragment": any(r["alnum_residual"] for r in direct),
        })
        body = text[head:tail]
        gold_b = [dict(g, start=g["start"] - head, end=g["end"] - head)
                  for g in gold if g["start"] >= head and g["end"] <= tail]
        preds_b = predictor.detect(body) if body.strip() else []
        body_rows += [(g["label"], any(common._span_overlap(g, p) for p in preds_b))
                      for g in gold_b]
        for m in re.finditer(r"\S+", body):
            tok = {"start": m.start(), "end": m.end()}
            if any(common._span_overlap(tok, g) for g in gold_b):
                continue
            body_tokens += 1
            body_altered += any(common._span_overlap(tok, p) for p in preds_b)

    residual = [r for r in rows if r["alnum_residual"] and r["label"] in common.CRITICAL_TAGS]
    windows = {}
    for w in (1, 2, 3):
        sel = [d for d in per_doc if d["windows"] == w]
        cov, tot = [d["covered"] for d in sel], [d["total"] for d in sel]
        windows["3+" if w == 3 else str(w)] = {
            "documents": len(sel),
            "neutralization": round(sum(cov) / sum(tot), 4) if sel else None,
            "ci95": [round(x, 4) for x in common.bootstrap_ratio_ci(cov, tot)],
            **{k: sum(d[k] for d in sel)
               for k in ("direct_leak", "wide_leak", "any_leak", "direct_fragment")},
        }
    result = {
        "script": "eval/revision.py",
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "code_revision": git_revision(),
        "environment": common.environment(),
        "dirty": common.dirty(),
        "model": common.MODEL_META,
        "documents": len(docs),
        "by_class": {c: _summary([r for r in rows if r["label"] == c])
                     for c in sorted({r["label"] for r in rows})},
        "by_region": {g: {"all": _summary([r for r in rows if r["region"] == g]),
                          "direct": _summary([r for r in rows if r["region"] == g
                                              and r["label"] in common.CRITICAL_TAGS])}
                      for g in ("header", "body", "signature")},
        "by_windows": windows,
        "direct_fragments": {
            "annotations": len(residual),
            "by_class": dict(Counter(r["label"] for r in residual)),
            "visible_alnum_chars": dict(sorted(Counter(
                sum(ch.isalnum() for ch in r["visible"]) for r in residual).items())),
            "shapes": dict(Counter(shape(r["gold"]) for r in residual).most_common(15)),
            "examples": [{"label": r["label"], "gold": r["gold"], "visible": r["visible"]}
                         for r in residual[::15]],
        },
        "body_only": {
            "annotations": len(body_rows),
            "neutralized": sum(c for _l, c in body_rows),
            "support": dict(Counter(label for label, _c in body_rows)),
            "missed": dict(Counter(label for label, c in body_rows if not c)),
            "non_phi_tokens": body_tokens, "over_redacted_tokens": body_altered,
        },
        "per_doc": per_doc,
    }
    out = Path(args.out)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[revision] {len(docs)} documents -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
