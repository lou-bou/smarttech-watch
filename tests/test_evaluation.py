"""Garde-fou : la qualité du filtrage ne doit pas baisser sans qu'on le voie."""
from evaluation.evaluer import evaluate


def test_qualite_du_filtrage():
    result = evaluate()
    assert result["actuel"]["precision"] >= 0.90
    assert result["actuel"]["rappel"] >= 0.80
    assert result["actuel"]["f1"] > result["prototype"]["f1"]


def test_qualite_sur_les_nouvelles_sources():
    result = evaluate(sample="echantillon_2.csv")
    assert result["actuel"]["precision"] >= 0.88 and result["actuel"]["rappel"] >= 0.85
    ok, total = result["theme"]
    assert ok / total >= 0.70
