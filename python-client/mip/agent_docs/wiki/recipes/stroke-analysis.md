# Federated Stroke Analysis Recipe

**Read when:** Running a federated stroke cohort study or statistical analysis on SSR.

## Novel analysis

1. Discover label and version separately: `jupyter-mcp mip-data-model-summary Stroke --version 3.7` (or `mip data-model Stroke --version 3.7`). Pass both to `catalog.data_model("<label>", version="<ver>")`.
2. Dataset rule: `datasets=[ssr]` only—**never mix SSR** with `SSR-even`/`SSR-odd` (double-counts patients).
3. Coverage gate: run `pipeline.describe()` on SSR (`Admission score`, `24h score`, `3m mRS good outcome`, `Age`, `Sex`, `Clinical syndrome`). Check `featurewise[].data.num_dtps` and `num_total`; **stop** if missing or zero. Often empty: `Known AF`, `Oral anticoagulation`, `Prestroke sleep hours`.
4. Pre-specify **one** primary hypothesis (SSR-only); confirm `positive_class` from `outcome.categories()`.
5. Aggregates only: never `inputdata()`, `to_frame()`, or sklearn on raw rows.
6. Write one `scratch/<name>.py` (`# %%` markers; refs `examples/algorithm_examples.py`, `examples/FERES/feres_analysis.ipynb`), run `python scratch/<name>.py`, then `scratch-to-notebook`.

```python
import math
import mip
from mip.filters import F
from mip.preprocessing import MissingValuesHandler

client = mip.Client.from_env()
dm = client.catalog().data_model("Stroke", version="3.7")
ssr = dm.datasets["SSR"]
age, nihss, outcome = dm.variables["Age"], dm.variables["Admission score"], dm.variables["3m mRS good outcome"]
pipe = mip.Pipeline(
    analysis_set=mip.AnalysisSet(data_model=dm, datasets=[ssr], variables=[age, nihss, outcome]),
    filters=(F(nihss) >= 0) & F(outcome).is_not_null(),
    handle_missing=MissingValuesHandler(strategies={age: "median", nihss: "median"}),
)
def _keys(o): return {o.label.casefold(), str(getattr(o, "_code", None) or "").casefold()} - {""}
cov = pipe.describe().summary().get("featurewise") or []
rows = [r for r in cov if str(r.get("dataset") or "").casefold() in _keys(ssr)]
bad = [
    v.label for v in (age, nihss, outcome)
    if not (ds := [r.get("data") or {} for r in rows if str(r.get("variable") or "").casefold() in _keys(v)])
    or any((d.get("num_dtps") or 0) <= 0 or (d.get("num_total") or 0) <= 0 for d in ds)
]
if bad:
    raise RuntimeError(f"Missing/zero SSR coverage: {bad}")
cats = outcome.categories()
pos = next((c for c in cats if str(c).strip().casefold() == "yes"), None)
if pos is None:
    raise RuntimeError(f"Confirm positive_class from {cats}")
res = pipe.logistic_regression(x=[age, nihss], y=outcome, positive_class=pos).summary()
s = res["summary"]
odds = [(n, math.exp(b), math.exp(lo), math.exp(hi), p) for n, b, lo, hi, p in zip(res["indep_vars"], s["coefficients"], s["lower_ci"], s["upper_ci"], s["pvalues"])]
```

Always exponentiate coefficients **and both CI endpoints** with `math.exp` for adjusted **OR (95% CI)**. Disclose multiplicity (secondary p-values exploratory).
