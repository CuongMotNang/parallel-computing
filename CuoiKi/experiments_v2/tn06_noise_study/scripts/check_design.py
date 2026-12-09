"""Check CSV coverage and statistics with synthetic data only."""
from collections import Counter
import math
import sys
from unittest.mock import patch

sys.dont_write_bytecode=True
from assess import condition, evaluate, interval, required_session_checks, session_metrics, window_summary
from study import COORDS, DESIGNS, process_specs, read_matrix, unit_order

rows=read_matrix()
assert len(rows)==240
assert len({(r["session"],r["block"],r["n"],r["p"],r["design"]) for r in rows})==240
assert sum(r["process_count"] for r in rows)==1344
assert sum(r["process_count"]*r["warmups_per_process"] for r in rows)==2688
assert sum(r["pairs"] for r in rows)==2880
assert sum(2*r["pairs"]*r["K"] for r in rows)==49536
for row in rows:
    specs=list(process_specs(row))
    assert len(specs)==row["process_count"]
    pairs=[(key if external is None else external,label) for _,mode,schedule,external in specs
           for key,label in unit_order(mode,schedule)]
    assert len(pairs)==24 and len(set(pairs))==24
for session in range(1,7):
    for n,p in COORDS:
        for design in DESIGNS:
            leads=Counter("".join(r["first_labels"] for r in rows if (r["session"],r["n"],r["p"],r["design"])==
                                  (session,n,p,design)))
            assert leads=={"A":12,"B":12}


def pairs(choose):
    return [{"session":s,"first":label,"log_ratio":math.log1p(delta),"ratio_minus_one":delta}
            for s in range(1,7) for label in "AB" for i in range(12) for delta in (choose(s,label,i),)]


# Each session is paired within its day, so the duplicate centres contribute once.
day_values=[-.002,0,.002]
x=interval([v for v in day_values for _ in range(2)])
radius=4.302652729696142*.002/math.sqrt(3)
assert math.isclose(x["upper"],math.expm1(radius))
assert condition(pairs(lambda s,label,i:.001*(-1)**i))["passed"]
assert not condition(pairs(lambda s,label,i:.02))["gates"]["ci_inside_noise_margin"]
reverse=condition(pairs(lambda s,label,i:.02 if label=="A" else -.02))
assert not reverse["gates"]["order_effect"] and reverse["gates"]["ci_inside_noise_margin"]
tail=condition(pairs(lambda s,label,i:.1 if i<2 else .0))
assert not tail["gates"]["p90_abs"] and tail["gates"]["ci_inside_noise_margin"]
wide=condition(pairs(lambda s,label,i:(.01,0,-.01)[(s-1)//2]))
assert not wide["gates"]["ci_half_log_width"]
fixture=[dict(n=1,p=4,design="D2",session=1,block=1,label="A",window_s=t,per_call_s=t) for t in (1,2,3,4)]
assert window_summary(fixture)[0]["median_per_call_s"]==2.5

boundary=dict(center=-.025,order_difference=.025,p90_abs=.05)
assert all(required_session_checks(boundary,"D3",.10).values())
assert all(required_session_checks(boundary,"D4",-.10).values())
assert "batch_compatible" not in required_session_checks(boundary,"D2",.20)
for key,gate in (("center","each_session_center"),("order_difference","order_effect"),("p90_abs","p90_abs")):
    outside=boundary | {key:abs(boundary[key])+1e-12}
    assert not required_session_checks(outside,"D3",.10)[gate]
assert not required_session_checks(boundary,"D3",.10+1e-12)["batch_compatible"]
exact=condition(pairs(lambda s,label,i:-.0125))
assert exact["gates"]["ci_inside_noise_margin"]
assert not condition(pairs(lambda s,label,i:-.0125-1e-12))["gates"]["ci_inside_noise_margin"]
two_outliers=pairs(lambda s,label,i:.12 if label=="A" and i<2 else .05)
three_outliers=pairs(lambda s,label,i:.12 if label=="A" and i<3 else .05)
assert session_metrics(two_outliers,1)["p90_abs"]==.05
assert session_metrics(three_outliers,1)["p90_abs"]==.12


def dataset(completed, bad=(), last_bad=()):
    paired=[]
    windows=[]
    for row in rows:
        if row["session"]>completed:
            continue
        chosen=row["design"]
        for pair,lead in enumerate(row["first_labels"]):
            delta=.06 if ((row["session"]==1 and chosen in bad) or
                          (row["session"]==6 and chosen in last_bad)) and (row["n"],row["p"])==COORDS[0] else 0
            dims={key:row[key] for key in ("session","block","n","p","design")}
            paired.append(dict(**dims,pair=pair,first=lead,log_ratio=math.log1p(delta),ratio_minus_one=delta))
            windows += [dict(**dims,per_call_s=1),dict(**dims,per_call_s=1+delta)]
    return paired,windows


with patch("assess.interval",side_effect=AssertionError("Interim CI was used")):
    paused=evaluate(*dataset(1,("D2","D4")),1)
    assert paused["status"]=="CONTINUE" and paused["survivors"]==["D3"]
    assert paused["selected_for_M3_proposal"] is None and paused["design_results"]==[]
    early=evaluate(*dataset(1,("D2","D3","D4")),1)
    assert early["status"]=="EARLY_STOP_FUTILITY" and not early["complete_matrix"] and not early["survivors"]
    assert early["selected_for_M3_proposal"] is None
    retained=evaluate(*dataset(2,("D2","D4")),2)
    assert retained["survivors"]==["D3"]
    incomplete=evaluate(*dataset(5),5)
    assert incomplete["status"]=="CONTINUE" and incomplete["selected_for_M3_proposal"] is None
    assert not incomplete["complete_matrix"]
try:
    evaluate(*dataset(5),6)
except ValueError:
    pass
else:
    raise AssertionError("A partial matrix was accepted as six sessions")
good=evaluate(*dataset(6),6)
assert good["status"]=="COMPLETE_GO" and good["complete_matrix"] and good["selected_for_M3_proposal"]=="D2"
assert evaluate(*dataset(6,last_bad=("D2","D3","D4")),6)["status"]=="COMPLETE_NO_GO"
print("PASS: locked matrix and counts, aggregation and thresholds, partial never GO, futility, survivors, six-session GO and NO-GO")
