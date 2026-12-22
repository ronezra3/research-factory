import pytest
from protocol import Unit
from verifier import verify


def test_reject_excessive_term_before_launch():
    with pytest.raises(ValueError, match="term budget"):
        verify((Unit("huge", "2 = 1 + 1", "(" * 8000 + "rfl" + ")" * 8000, "x"),))
