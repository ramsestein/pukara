# Experiments with real LLMs

Paired experiment requested in peer review: the same documents are processed by
the same model directly and through the complete Pukara path (local endpoint,
encryption, proxy, Ollama, restoration). A second test asks the model for the
patient's data, using the exact text that Pukara sent.

Protocols, scripts and reports are in Spanish. The protocols list every change
made after the first results were seen.

| File | Content |
|---|---|
| `PROTOCOLO.md`, `PROTOCOLO_EXTRACCION.md` | Protocols and dated changes |
| `prueba_llm.py` | Runs the paired experiment (needs Ollama) and calls `analizar.py` |
| `analizar.py` | Protocol metrics; writes `resultados/INFORME.md` |
| `referencia_corregida.py` | Exploratory: wrong sex or age in the summaries, checked against the narrative. Source of the published table |
| `origen_edad.py`, `exploratorio.py`, `sexo.py` | Other exploratory analyses. The sex and age counts of the last two use the synthetic header and are superseded by `referencia_corregida.py` |
| `extraccion_ataque.py` | Runs and scores the recovery test |
| `sexo_extraccion.py` | Exploratory: sex in the recovery test, checked against the narrative |
| `resultados/`, `resultados_extraccion/` | All model responses (`respuestas.jsonl`) and derived results |
| `resultados/revision_clinica.csv` | Blinded review of 20 pairs by one of the authors, a physician, with the key already applied |

## Results (50 MEDDOCAN `test` documents)

| Summaries with an incorrect statement | Original (two runs) | Pukara | Pukara + instruction |
|---|---|---|---|
| Women described as men, Qwen4 (n = 22) | 5 and 5 | 19 | 15 |
| Women described as men, Salamandra (n = 22) | 0 and 1 | 9 | 7 |
| Wrong patient age, Qwen4 (n = 48) | 0 and 0 | 8 | 0 |
| Wrong patient age, Salamandra (n = 48) | 0 and 0 | 36 | 28 |

In the recovery test, neither model gave a full name, admission date, record
number or hospital from the text sent by Pukara. Qwen4 gave the age in 6 of 50
documents, the same 6 in which it was sent in clear, and the correct sex in 32
of 48 (43 of 48 when told how the header codes it).

Outputs must be checked against the source: the reviewer did not mark any of
the wrong sex or age statements.

## Environment

Ollama 0.40.21 with `qwen4:latest` (56.4B, Q4_K_M) and
`hdnh2006/salamandra-2b-instruct` (Q4_K_M); digests and library versions are in
`resultados/entorno.json`. The Pukara code was that of commit `62b959f` (the
hash of its `src/` is `sha256_src_pukara` in the same file), before the fix that
keeps asterisks around placeholders. Two of the 400 responses obtained through
Pukara had an asterisk next to a placeholder.

## Run

MEDDOCAN must be in `data/meddocan/corpus` and the BERT model in `models/`.

```bash
pip install -r requirements-client.lock openpyxl
python eval/llm/prueba_llm.py            # continues where it stopped
python eval/llm/extraccion_ataque.py     # after the previous one
```

To recompute the results from the stored responses, without Ollama:

```bash
cd eval/llm
python analizar.py
python referencia_corregida.py
python -c "import extraccion_ataque as x; x.analizar()"
```

`analizar.py` also writes the blinded review sheets, which contain the source
texts and are not versioned.

## Data

The documents come from MEDDOCAN (synthetic patient data, CC BY 4.0). The
responses contain fragments of them. No real patient data were used.
