# Analysis Workflow

**Read when:** Building an analysis pipeline, ordering steps, or choosing transient vs persisted runs.

Fixed execution order: `AnalysisSet` → filter → `longitudinal` → `handle_missing` → `outlier_handling` → `new_columns` → algorithm.

```python
import mip
from mip.filters import F
from mip.preprocessing import (
    CategoricalColumnCreator,
    MissingValuesHandler,
    OutlierWinsorizer,
)

client = mip.Client.from_env()
dm = client.catalog().data_model("Dementia", version="0.1")
dataset = dm.datasets["ADNI"]
age, mmse = dm.variables["Age"], dm.variables["MMSE"]

creator = CategoricalColumnCreator(
    label="Cognitive profile",
    rules={"Preserved": F(mmse) >= 27, "Impaired": F(mmse) < 20},
    default_enumeration="Unclassified",
)
pipeline = mip.Pipeline(
    analysis_set=mip.AnalysisSet(
        data_model=dm, datasets=[dataset], variables=[age, mmse]
    ),
    filters=(F(age) >= 50) & F(mmse).is_not_null(),
    handle_missing=MissingValuesHandler(strategies={mmse: "mean"}),
    outlier_handling=OutlierWinsorizer(
        strategies={mmse: "iqr"}, tails={mmse: "both"}, folds={mmse: 1.5}
    ),
    new_columns=[creator],
)
pipeline.summary()
pipeline.explain()
desc = pipeline.describe()
```

## Local inspection vs backend execution

- `pipeline.summary()` and `pipeline.explain()` are local previews (no backend call) showing effective missing handling, including automatic `"drop"` added for any unhandled K-means cluster variables.
- `pipeline.describe()` runs a backend aggregate job for dataset coverage and stats.
- Put creators in `new_columns=[creator]`; pass `creator.variable` to downstream algorithms.
- Pass `longitudinal=LongitudinalTransformer(...)` when reshaping paired visits (requires `dataset`, `subjectid`, `visitid`).

## Transient vs persisted runs

- Default `mode="transient"` calls `/analyses/preview` without saving a run.
- Use `mode="persisted"` only when asked to keep an analysis: it executes `/analyses/runs`, then saves metadata via `/analyses` and returns the saved object with its `result`.

No `Pipeline.run()` exists—call typed algorithm calls directly. See `03-mip-client-api` and `07-pipeline-algorithms`.
