# Release procedure

The version has a single source of truth, `src.__version__`; `pyproject.toml`
reads it. `README.md`, `CITATION.cff`, `.zenodo.json` and `docs/CHANGELOG.md`
repeat it and must agree.

## 1. Results

- The detector is frozen (`eval-frozen-v2`, `tests/test_frozen_detector.py`).
  `meddocan.json`, the Presidio baselines and the over-redaction results are not
  regenerated unless a re-run is documented in `eval/PROTOCOL.md`.
- Every JSON directly under `eval/results/` must carry `code_revision` and
  `"dirty": false`. Commit the code first, run the evaluation on the clean tree
  and commit the results afterwards.
- `make generate-metrics` renders `docs/metrics.md`. No figure in the
  documentation comes from any other source, except the LLM experiment
  (`eval/llm/`).

## 2. Checks

```bash
ruff check src tests eval
python -m pytest -q --cov=src.secure --cov=src.proxy --cov-fail-under=85
pip-audit -r requirements.txt
```

CI must be green on `main` (Python 3.9 to 3.12, Docker image, CodeQL).

## 3. DOI

1. In Zenodo, create a new version of the record and **reserve the DOI** without
   publishing.
2. Put the DOI in `README.md` (metadata table) and `CITATION.cff` (`doi`).
3. Commit, wait for CI and tag:

```bash
git tag -a vX.Y.Z -m "Pukara vX.Y.Z"
git push origin vX.Y.Z
```

4. Publish the GitHub release for the tag and download its source ZIP.
5. Upload the ZIP to the Zenodo draft, check authors, licence and version, and
   publish.

## 4. v1.2.2

- [x] Version, changelog and documentation.
- [x] Peer-review analyses on a clean tree and `docs/metrics.md` regenerated.
- [x] LLM experiments archived in `eval/llm/`.
- [x] DOI reserved in Zenodo and added to `README.md` and `CITATION.cff`.
- [ ] Tag, GitHub release and Zenodo publication.
