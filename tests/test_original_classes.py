"""Desglose por clase original (eval/original_classes.py), sin modelos."""
from eval import original_classes


class _Stub:
    mode = "stub"

    def __init__(self, spans):
        self._spans = spans

    def detect(self, _text):
        return [{"start": s, "end": e, "label": "NAME"} for s, e in self._spans]


def test_evaluate_por_anotacion():
    text = "Ana Ruiz, Dr. Luis Mas, 1234"
    gold = [
        {"start": 0, "end": 8, "label": "NOMBRE_SUJETO_ASISTENCIA", "text": "Ana Ruiz"},
        {"start": 14, "end": 22, "label": "NOMBRE_PERSONAL_SANITARIO", "text": "Luis Mas"},
        {"start": 24, "end": 28, "label": "ID_SUJETO_ASISTENCIA", "text": "1234"},
    ]
    rows = original_classes.evaluate(text, gold, _Stub([(0, 8), (14, 18)]))
    # retirado entero, parcial (queda «Mas») y no detectado
    assert rows == [(True, True), (True, False), (False, False)]
