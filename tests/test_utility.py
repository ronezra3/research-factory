from attribution import exact, sampled, leave_one_out

def test_complements_and_negative_marginals():
    def value(s):
        return 8*({"a","b"}<=s)-3*("c" in s)
    assert exact("abc",value)=={"a":4,"b":4,"c":-3}
    assert leave_one_out("abc",value)=={"a":8,"b":8,"c":-3}
    approx=sampled("abc",value,1000,12)
    assert abs(approx["a"]-4)<0.4
    assert sum(approx.values())==5
