"""Garde-fou : la qualité du filtrage ne doit pas baisser sans qu'on le voie."""
from evaluation.evaluer import evaluate


def test_qualite_du_filtrage():
    result = evaluate()
    assert result["actuel"]["precision"] >= 0.90
    assert result["actuel"]["rappel"] >= 0.80
    assert result["actuel"]["f1"] > result["prototype"]["f1"]
