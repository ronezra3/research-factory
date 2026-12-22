from simulate import simulate


def test_two_labs_and_independent_checks():
    result = simulate()
    assert result["verified_units"] == 2
    assert result["verified_receipts"] == 2
    assert result["model_fits"] == 32
    assert result["weights_submitted"] == 0
    assert result["credits"] == 0
    assert result["duplicate_blocked"]
