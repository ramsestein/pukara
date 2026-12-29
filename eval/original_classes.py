"""Results by original MEDDOCAN class (test), for Pukara and Presidio.

`eval/meddocan.py` reports the unified classes, where names of patients and of
healthcare staff are both `NAME`. This script reports the same predictions by
original annotation label (the breakdown planned in PROTOCOL.md section 2).

Detectors use the unified taxonomy, so precision and F1 cannot be split by
original label. The two label-agnostic measures can:

- neutralized: annotations overlapped by at least one prediction;
- full: annotations with no letter or digit left visible.

    python -m eval.original_classes --out eval/results/original_classes.json

No detector, threshold or metric definition is changed.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

from eval import common
from eval.meddocan import git_revision

SYSTEMS = ("combined", "presidio", "presidio_es")


def original_gold(brat_dir: Path):
    for ann in sorted(brat_dir.glob("*.ann")):
        yield ann.stem, common.read_text(ann.with_suffix(".txt")), common.parse_brat(ann)


def evaluate(text: str, gold: list, predictor) -> list:
    """`(neutralized, full)` for each annotation, in order."""
    if predictor.mode == "combined":
        _out, removed, preds, escaped = common.anonymize_with_removed(
            predictor._anon, text)
        if escaped != text:
            preds = predictor.detect(text)
    else:
        preds = predictor.detect(text)
        removed = [(p["start"], p["end"]) for p in preds]
    strict = common.strict_coverage(text, gold, removed)
    return [(any(common._span_overlap(g, p) for p in preds),
             not c["alnum_residual"]) for g, c in zip(gold, strict)]


def main() -> int:
    parser = argparse.ArgumentParser(description="Results by original class")
    parser.add_argument("--corpus", default="data/meddocan/corpus")
    parser.add_argument("--model-dir", default=None)
    parser.add_argument("--out", default="eval/results/original_classes.json")
    args = parser.parse_args()

    docs = list(original_gold(Path(args.corpus) / "test" / "brat"))
    labels = sorted({g["label"] for _n, _t, gold in docs for g in gold})
    classes = {lab: {"unified": common.map_gold_label(lab)} for lab in labels}
    totals = {}
    for mode in SYSTEMS:
        predictor = common.Predictor(mode, args.model_dir)
        rows = [[(g["label"], *r) for g, r in zip(gold, evaluate(text, gold, predictor))]
                for _n, text, gold in docs]
        for lab in labels:
            per_doc = [[r for r in doc if r[0] == lab] for doc in rows]
            per_doc = [d for d in per_doc if d]
            tot = [len(d) for d in per_doc]
            entry = classes[lab]
            entry["support"], entry["documents"] = sum(tot), len(per_doc)
            entry[mode] = {}
            for i, key in ((1, "neutralized"), (2, "full")):
                hits = [sum(r[i] for r in d) for d in per_doc]
                entry[mode][key] = sum(hits)
                entry[mode][f"{key}_rate"] = round(sum(hits) / sum(tot), 4)
                entry[mode][f"{key}_ci95"] = [
                    round(x, 4) for x in common.bootstrap_ratio_ci(hits, tot)]
        flat = [r for doc in rows for r in doc]
        totals[mode] = {"annotations": len(flat),
                        "neutralized": sum(r[1] for r in flat),
                        "full": sum(r[2] for r in flat)}
    result = {
        "script": "eval/original_classes.py",
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "code_revision": git_revision(),
        "environment": common.environment(),
        "dirty": common.dirty(),
        "model": common.MODEL_META,
        "documents": len(docs),
        "totals": totals,
        "classes": classes,
    }
    Path(args.out).write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[original_classes] {len(docs)} documents -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
