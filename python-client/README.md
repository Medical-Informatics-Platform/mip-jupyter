# mip-analysis-client

Run federated analyses on the Medical Informatics Platform (MIP) from your own
computer or server.

## Quickstart

Create an access token in your MIP portal account. Replace `mip.example.org`
with your portal's address and paste the token when `mip login` prompts you.

```bash
python -m pip install mip-analysis-client
mip login --token https://mip.example.org
mip catalog
```

`mip catalog` lists the data models you can access.
To pin a specific version, use a requirement such as `mip-analysis-client==0.3.1`.
For browser sign-in and unattended scripts, see the
[local setup guide](https://github.com/Medical-Informatics-Platform/mip-jupyter/blob/master/docs/user/remote-access.md).

## Use it from Python

Import the client as `mip`. `Client.from_env()` reuses the sign-in saved by
`mip login`. This example lists the data models from a Python script.

```python
from mip import Client

client = Client.from_env()
for model in client.catalog().data_models():
    print(model.name)
```

## Explore from the terminal

Run `mip --help` to list commands. Use `mip env-status` to check your connection
settings, `mip data-model LABEL` to inspect a model, `mip search-variables LABEL TEXT`
to find variables, and `mip algorithms` to see which algorithms are available.
Run `mip logout` to sign out.

For AI-assisted workflows, `mip guide` opens the bundled guide and `mip agent init`
writes setup instructions into your working folder.

## API overview

| Object | Purpose |
|--------|---------|
| `Client` | Owns backend transport and creates catalog/algorithm/analysis facades |
| `AnalysisRegistry` | Lists, reads, and deletes persisted analyses |
| `Catalog` | Discovers data models, variables, and datasets |
| `AnalysisSet` | Holds selected data model, datasets, and variables |
| `Pipeline` | Applies filters/preprocessing and executes named algorithms |
| `F` | Builds backend-compatible filter expressions |
| `MissingValuesHandler`, `OutlierWinsorizer` | Build preprocessing payloads |
| `KMeansClusterCreator` | Reuse a K-means result as a categorical cluster column; clustering variables with missing values are dropped |
| `Result`, `ModelResult` | Wrap raw backend results and logistic-regression sklearn export |
| `mip.sklearn` | Builds sklearn estimators from supported backend model output |

### Reuse K-means clusters as a column

```python
clusters = pipeline.kmeans(features=[lefthippocampus, righthippocampus], k=3)
creator = KMeansClusterCreator(label="Cluster", source=clusters)
with_clusters = Pipeline(analysis_set=analysis_set, new_columns=[creator])
with_clusters.chi_square_test(x=creator.variable, y=diagnosis)
```

The pipeline that uses the column must have the same data model, datasets, and
filters as the K-means run; otherwise the engine rejects the request.
