from dataclasses import replace


def test_free_prompt_never_sees_hidden_solution_or_menu():
    from frontier.free import goals, prompt, arms
    from frontier.tasks import submissions

    rows = goals("test")
    assert len({r.unit.statement for r in rows}) == 24
    assert len(arms()) == 13
    for row in rows:
        altered = replace(row.unit, proof="SENTINEL", training="SENTINEL")
        text = prompt(altered, submissions()[:4])
        assert text == prompt(row.unit, submissions()[:4])
        assert "SENTINEL" not in text and "Answer:" not in text
        assert text.endswith(":=")
