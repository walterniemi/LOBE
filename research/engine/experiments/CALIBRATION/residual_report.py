#!/usr/bin/env python3
"""Read-only descriptive calibration from a completed COUNT activation audit.
No parameter fitting; no causal claims; no opening data added to a training set.
"""
import argparse
import json
from pathlib import Path

def summarize(rows):
    out={}
    for budget in sorted({r["budget"] for r in rows}):
        ks=[r["counters"] for r in rows if r["budget"]==budget]
        def total(k): return sum(x[k] for x in ks)
        bins=[]
        for i,label in enumerate(("0–63","64–127","128–255","256–511","512–1024")):
            n=total(f"bin{i}_n")
            bins.append({"predicted_bin":label,"observations":n,
                         "mean_prediction":total(f"bin{i}_pred")/n if n else None,
                         "mean_observed_error":total(f"bin{i}_obs")/n if n else None,
                         "mean_absolute_prediction_error":total(f"bin{i}_ae")/n if n else None})
        out[str(budget)]={"roots":len(ks),"updates":total("updates"),"applied":total("applied"),
                          "local_boundary_crossings":total("rescued"),"bins":bins,
                          "sites":{s:{"applied":total(s+"_applied"),"local_crossings":total(s+"_rescued")}
                                   for s in ("razor","quiet","q")}}
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("audit",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    report=json.loads(a.audit.read_text())
    if report.get("schema")!="lobe20-activation-v1" or "CALIBRATION" not in report.get("arms",{}):
        raise ValueError("Not a CALIBRATION activation report")
    result={"schema":"calibration-residual-diagnostic-v1",
            "warning":"Search-generated bounded selective targets; repeated positions and hash aliases are dependent. Descriptive only.",
            "budgets":summarize(report["arms"]["CALIBRATION"]["results"])}
    with a.out.open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
