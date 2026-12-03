import pytest
from core.cut_expression import CutSpec


@pytest.mark.parametrize("text", ["__import__('os')", "n_p.real", "n_p[0]", "sin(n_p)", "x", "1", "z", "n_p**10000", "n_p**n_p", "theta == n_p", "n_p/0", "n_p-n_p", "True", "'abc'", "9**9**9"])
def test_unsafe_and_degenerate_expressions(text):
    with pytest.raises(ValueError):
        CutSpec(text)


def test_safe_expression_and_preview():
    c = CutSpec("theta = n_p / n_f")
    assert c.variables == ("n_f", "n_p")
    assert "frac" in c.latex
    assert c.evaluate({"n_p": 2, "n_f": 4}) == .5

def test_nested_power_cannot_bypass_exponent_limit():
    with pytest.raises(ValueError):
        CutSpec('((n_p**8)**8)**8')
