from verifier import verify


def test_formal_lineages_in_two_domains():
    from frontier.lineage import library, tasks

    previous = library()
    rows = tasks("example")
    assert len(rows) == 48 and len(set(u.statement for u in rows)) == 48
    audit = verify(previous + rows, 120)
    assert all(r.bonus and not r.axioms for r in audit.values())
    assert audit["group"].dependencies == ("split",)
    assert set(audit["triple"].dependencies) == {"bit", "pair"}
