# Onboarding — New MIP User

**Read when:** New to MIP or asking what onboarding steps to run first.

Connect, discover a data model label and version separately, inspect variables, and run a first aggregate.

```python
import mip
from mip.preprocessing import MissingValuesHandler

client = mip.Client.from_env()
catalog = client.catalog()
catalog.summaries()

dm = catalog.data_model("Dementia", version="0.1")
dm.summary()
dm.tree(include_variables=True)

adni = dm.datasets["ADNI"]
age, mmse = dm.variables["Age"], dm.variables["MMSE"]
pipeline = mip.Pipeline(
    analysis_set=mip.AnalysisSet(
        data_model=dm, datasets=[adni], variables=[age, mmse]
    ),
    handle_missing=MissingValuesHandler(strategies={mmse: "mean"}),
)
result = pipeline.histogram(variable=mmse, bins=20)
result.highlights()
result.summary()
```

Replace `"Dementia"`, `"0.1"`, `"ADNI"`, `"Age"`, and `"MMSE"` with labels and separate versions returned by `catalog.summaries()`, `dm.list_datasets()`, and `dm.variables.search(...)`.

## Onboarding paths

- Repository checkout: `workspace/Welcome.ipynb`
- Seeded JupyterLab workspace: `Welcome.ipynb`
- Goal-to-API guide: workspace `docs/how-to-choose.md`

## Rules

- Use the `mip` client only; never call execution services directly.
- No `.table()` API; select and display **labels** only.
- Your connection is preconfigured; developer setup lives in `05-env-and-backend`.

Next: `02-analysis-workflow`.
