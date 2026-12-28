# Pipeline Algorithms Catalog

**Read when:** Picking an algorithm name, keyword arguments, backend mapping, or result keys.

## Methods

All **31** `Pipeline` methods (`PIPELINE_BACKEND_ALGORITHMS` in `catalog_registry.py`); backend name in parentheses when different. No `Pipeline.run()`; default `mode="transient"`.

Availability: `pipeline.available_algorithms()` lists client wrappers; `client.algorithms().list()` queries live backend. Preprocessing (5 classes): `03-mip-client-api`.

Descriptive (4): `describe()`, `histogram(variable, bins=, histogram_type=)`, `quartiles(variable=, num_bins=)`, `outlier_report(variables=, strategies=, tails=, folds=, additional_variables=)`.

Tests (10):
- `t_test(variable=, group_by=, group_a=, group_b=, alt_hypothesis=, alpha=)` (`ttest_independent`)
- `one_sample_t_test(variable=, mu=, alt_hypothesis=, alpha=)` (`ttest_onesample`)
- `paired_t_test(measurement_1=, measurement_2=, alt_hypothesis=, alpha=)` (`ttest_paired`)
- `chi_square_test(x=, y=)` (`chi_squared`), `fisher_exact(x=, y=)`, `pearson_correlation(x=, y=, alpha=)` (default `alpha=0.95`)
- `anova_oneway(group_by=, outcome=)`, `anova_twoway(factor_a=, factor_b=, outcome=, sstype=)`
- `mann_whitney_u_test(variable=, group_by=, group_a=, group_b=, alt_hypothesis=, num_bins=)` (`binned_mann_whitney_u_test`), `standardized_mean_difference(variable=, group_by=)`

Regression & survival (6):
- `linear_regression(x=, y=)`, `linear_regression_cv(x=, y=, n_splits=)`
- `logistic_regression(x=, y=, positive_class=)`, `logistic_regression_cv(x=, y=, positive_class=, n_splits=)`
- `cox_regression_classical(time=, event_var=, covariates=, positive_class=)`, `cox_regression_stacked(..., time_grid_strategy=, n_time_bins=)`

Mixed (3): `lmm(outcome=, covariates=, grouping_var=)`, `glmm_binary(..., positive_class=)`, `glmm_ordinal(..., category_order=)`.

ML & clustering (4): `linear_svm(features=, target=, gamma=, c=)`, `kmeans(features=, k_selection=, k=, k_min=, k_max=, maxiter=, tol=, init_method=, n_init=, random_state=)`, `pca(variables=)`, `pca_with_transformation(variables=, data_transformation=)`.

Naive Bayes (4): `naive_bayes_gaussian(features=, target=)`, `naive_bayes_gaussian_cv(..., n_splits=)`, `naive_bayes_categorical(features=, target=)`, `naive_bayes_categorical_cv(..., n_splits=)`.

## Common result keys

- `describe`: `featurewise[].data.num_dtps`, `num_total`, `mean`, `std`
- `histogram`: `bins`, `counts` | `t_test`: `t_stat`, `p`, `mean_diff`, `cohens_d`
- `chi_square_test`: `chi2`, `p_value`, `dof` | `kmeans`: `k_selection`, `selected_k`, `clusters`
- `logistic_regression`: `summary.coefficients`, `pvalues`, `lower_ci`, `upper_ci`

Reference: `examples/algorithm_examples.py` (`mip-examples`).
