from scripts.analyze_screening_20261206 import binary_auc


def test_auc_handles_perfect_inverse_ties_and_missing_class():
    # Die Kennzahl wird nur bei beiden Klassen ausgegeben, Bindungen zählen halb.
    assert binary_auc([(True, 90), (False, 20)]) == 1
    assert binary_auc([(True, 20), (False, 90)]) == 0
    assert binary_auc([(True, 95), (False, 95)]) == 0.5
    assert binary_auc([(True, 95)]) is None
    assert binary_auc([]) is None
