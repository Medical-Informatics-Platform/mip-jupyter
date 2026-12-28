# MIP Client API

**Read when:** Python API syntax for filtering, preprocessing builders, creators, or result objects.

Entry points: `Client`, `AnalysisSet`, `Pipeline`. Public identity is **label**; no `.table()` API. Full repo contract: `python-client/expected_library.md` (only if this page is insufficient).

```python
dm = client.catalog().data_model("<label>", version="<ver>")
dm.datasets["ADNI"]
dm.variables["Age"]
dm.variables.search("MMSE")
dm.select(datasets=["ADNI"], variables=["Age", "MMSE"])
dm.help()
pipeline.help()
pipeline.recommend_algorithms()
variable.details()
variable.categories()
dm.tree()
dm.variables.to_frame()
```

## Filters

Build composable filters with `F(variable)` (never raw strings):

```python
from mip.filters import F

(F(age) >= 50) & F(mmse).is_not_null()
F(diagnosis).isin(["Alzheimer's disease", "CN"])
F(mmse).between(20, 26)
expr1 | expr2
~F(diagnosis).isin(["CN"])
```

- Operators: `==`, `!=`, `>`, `>=`, `<`, `<=`, `isin`, `not_in`, `is_null`, `is_not_null`, `between`, `not_between`, `contains`, `starts_with`, `ends_with`.
- Enumeration mapping: `F(variable)` maps labels via `enumeration_code_for` to backend codes (often `"1"`/`"0"`).
- Negating string ops (`contains`, `starts_with`, `ends_with`) with `~` is unsupported (`UnsupportedOperationError`); those ops may also fail backend validation.

## Preprocessing (5 classes)

1. `MissingValuesHandler(strategies={age: "median", sex: "most_frequent"}, fill_values=...)` — `drop`/`mean`/`median`/`most_frequent`/`constant`; `most_frequent` is per-dataset.
2. `OutlierWinsorizer(strategies={mmse: "iqr"}, tails={mmse: "both"}, folds={mmse: 1.5})`.
3. `LongitudinalTransformer(visit1=..., visit2=..., strategies={...})` — requires `dataset`, `subjectid`, `visitid`.
4. `CategoricalColumnCreator(label="Group", rules={...}, default_enumeration="Other")`.
5. `KMeansClusterCreator(label="Cluster", source=kmeans_result)` — reuses `reusable_preprocessing` clusters and auto-adds `"drop"` for unhandled `cluster_variables`.

Pass creator instances in `new_columns=[creator]`; reference `creator.variable` in downstream algorithm calls.

## Results & registries

- Prefer `result.highlights()` for compact metrics; also `result.to_frame()`, `result.plot()`, `result.raw`, `result.payload`.
- `result.summary()` returns the raw aggregate result (`self.raw`).
- Only non-CV `logistic_regression` supports sklearn export (`result.to_sklearn()`, `result.feature_schema()`).
- Registries: `client.algorithms().list()` / `.search(...)`, `client.analyses().list()`.
- `Algorithm.summary()` returns `{label, description, type}` only.
- Optional UI: `catalog.browse()` / `dm.browse()` (`ipywidgets`).

All 31 pipeline calls: `07-pipeline-algorithms`.
