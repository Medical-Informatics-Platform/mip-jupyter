import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from mip import AnalysisSet
from mip import Pipeline
from mip.catalog_registry import PIPELINE_BACKEND_ALGORITHMS
from mip.filters import F
from mip.preprocessing import CategoricalColumnCreator
from mip.preprocessing import KMeansClusterCreator
from mip.preprocessing import LongitudinalTransformer
from mip.preprocessing import MissingValuesHandler
from mip.preprocessing import OutlierWinsorizer
from mip.results import Result


class Var:
    def __init__(self, code, *, label=None):
        self._code = code
        self.label = label or code


def _dm(transport):
    dm = SimpleNamespace(_code="dementia", label="Dementia", version="0.1", _transport=transport)
    dm.internal_name = lambda: "dementia:0.1"
    return dm


def _dataset(code, label):
    return SimpleNamespace(_code=code, label=label)


def _enum_var(code, enumerations, *, label=None, type="nominal"):
    from mip.variables import Variable

    return Variable(
        {
            "code": code,
            "label": label or code,
            "type": type,
            "enumerations": list(enumerations),
        }
    )


class TestPipeline(unittest.TestCase):
    def test_histogram_posts_transient_payload(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {"bins": [1, 2], "counts": [3, 4]}}
        dm = _dm(transport)
        adni = _dataset("adni", "ADNI")
        age = Var("age", label="Age")
        mmse = Var("mmse", label="MMSE")
        analysis_set = AnalysisSet(data_model=dm, datasets=[adni], variables=[age, mmse])

        result = Pipeline(
            analysis_set=analysis_set,
            filters=F(age) >= 50,
            handle_missing=MissingValuesHandler(strategies={mmse: "mean"}),
            outlier_handling=OutlierWinsorizer(strategies={mmse: "iqr"}),
        ).histogram(variable=mmse, bins=20)

        endpoint, payload = transport.post.call_args.args
        analysis = payload["analysisRequest"]
        self.assertEqual(endpoint, "/analyses/preview")
        transport.post.assert_called_once()
        self.assertEqual(analysis["algorithm"]["name"], "histogram")
        self.assertEqual(analysis["algorithm"]["y"], ["mmse"])
        self.assertEqual(analysis["algorithm"]["parameters"], {"bins": 20})
        self.assertEqual(analysis["inputdata"]["validation_datasets"], None)
        self.assertIn("age", analysis["inputdata"]["variables"])
        self.assertIn("mmse", analysis["inputdata"]["variables"])
        self.assertEqual(
            [step["name"] for step in analysis["preprocessing"]],
            ["missing_values_handler", "outlier_winsorizer"],
        )
        self.assertNotIn("flags", analysis)
        self.assertNotIn("mipVersion", payload)
        self.assertEqual(result.raw, {"bins": [1, 2], "counts": [3, 4]})

    def test_logistic_regression_persisted_runs_then_saves(self):
        model = {"summary": {"feature_names": ["Intercept", "age"], "coefficients": [0.1, 0.5]}}
        transport = MagicMock()
        transport.post.side_effect = [
            {"uuid": "run-1", "status": "success", "result": model},
            {"uuid": "exp-1", "name": "logistic_regression", "status": "success", "result": None},
        ]
        dm = _dm(transport)
        age = Var("age", label="Age")
        diagnosis = Var("diagnosis", label="Diagnosis")
        analysis_set = AnalysisSet(data_model=dm, datasets=[_dataset("adni", "ADNI")], variables=[age, diagnosis])

        result = Pipeline(analysis_set=analysis_set).logistic_regression(x=[age], y=diagnosis, positive_class="AD", mode="persisted")

        (run_endpoint, payload), (save_endpoint, save_body) = [c.args for c in transport.post.call_args_list]
        analysis = payload["analysisRequest"]
        self.assertEqual(run_endpoint, "/analyses/runs")
        self.assertEqual(analysis["algorithm"]["name"], "logistic_regression")
        self.assertEqual(analysis["algorithm"]["x"], ["age"])
        self.assertEqual(analysis["algorithm"]["y"], ["diagnosis"])
        self.assertEqual(save_endpoint, "/analyses")
        self.assertEqual(save_body, {"runId": "run-1", "name": payload["name"]})
        self.assertEqual(result.result_type, "logistic_regression")
        self.assertEqual(result.raw, model)
        self.assertEqual(result.payload["uuid"], "exp-1")
        self.assertEqual(result.payload["result"], model)

    def test_persisted_run_error_is_not_saved(self):
        transport = MagicMock()
        transport.post.return_value = {"uuid": "run-1", "status": "error", "result": {"error": "boom"}}
        dm = _dm(transport)
        mmse = Var("mmse", label="MMSE")
        analysis_set = AnalysisSet(data_model=dm, datasets=[_dataset("adni", "ADNI")], variables=[mmse])

        with self.assertRaisesRegex(Exception, "boom"):
            Pipeline(analysis_set=analysis_set).histogram(variable=mmse, mode="persisted")

        transport.post.assert_called_once()
        self.assertEqual(transport.post.call_args.args[0], "/analyses/runs")

    def test_t_test_serializes_required_backend_parameters(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        dm = _dm(transport)
        age = Var("age", label="Age")
        diagnosis = Var("diagnosis", label="Diagnosis")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, diagnosis],
        )

        Pipeline(analysis_set=analysis_set).t_test(
            variable=age,
            group_by=diagnosis,
            group_a="AD",
            group_b="CN",
        )

        parameters = transport.post.call_args.args[1]["analysisRequest"]["algorithm"]["parameters"]
        self.assertEqual(
            parameters,
            {
                "alt_hypothesis": "two-sided",
                "alpha": 0.05,
                "groupA": "AD",
                "groupB": "CN",
            },
        )

    def test_t_test_resolves_group_levels_to_backend_codes(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        dm = _dm(transport)
        age = Var("age", label="Age")
        diagnosis = _enum_var(
            "diagnosis",
            [{"code": "1", "label": "AD"}, {"code": "2", "label": "CN"}],
        )
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, diagnosis],
        )

        Pipeline(analysis_set=analysis_set).t_test(
            variable=age,
            group_by=diagnosis,
            group_a="AD",
            group_b="2",
        )

        parameters = transport.post.call_args.args[1]["analysisRequest"]["algorithm"]["parameters"]
        self.assertEqual(parameters["groupA"], "1")
        self.assertEqual(parameters["groupB"], "2")

    def test_logistic_regression_resolves_positive_class_to_backend_code(self):
        transport = MagicMock()
        transport.post.return_value = {
            "status": "success",
            "result": {"summary": {"feature_names": ["Intercept", "age"], "coefficients": [0.1, 0.5]}},
        }
        dm = _dm(transport)
        age = Var("age", label="Age")
        diagnosis = _enum_var(
            "diagnosis",
            [{"code": "1", "label": "AD"}, {"code": "2", "label": "CN"}],
        )
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, diagnosis],
        )

        result = Pipeline(analysis_set=analysis_set).logistic_regression(
            x=[age], y=diagnosis, positive_class="AD"
        )

        parameters = transport.post.call_args.args[1]["analysisRequest"]["algorithm"]["parameters"]
        self.assertEqual(parameters["positive_class"], "1")
        self.assertEqual(result.positive_class, "1")

    def test_glmm_ordinal_resolves_category_order_to_backend_codes(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        dm = _dm(transport)
        # Exaflow requires an ORDINAL outcome for glmm_ordinal, so the fixture
        # must declare one or it pins an exaflow-invalid request.
        outcome = _enum_var(
            "outcome",
            [{"code": "1", "label": "Low"}, {"code": "2", "label": "High"}],
            type="ordinal",
        )
        covariate = Var("covariate", label="Covariate")
        grouping = Var("group", label="Group")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[outcome, covariate, grouping],
        )

        # Exaflow requires category_order to equal the order declared for the
        # outcome, so the mixed label-and-code input has to resolve to the
        # declared sequence ["1", "2"] rather than a reordered one.
        Pipeline(analysis_set=analysis_set).glmm_ordinal(
            outcome=outcome,
            covariates=[covariate],
            grouping_var=[grouping],
            category_order=["Low", "2"],
        )

        parameters = transport.post.call_args.args[1]["analysisRequest"]["algorithm"]["parameters"]
        self.assertEqual(parameters["category_order"], ["1", "2"])

    def test_pipeline_serializes_new_columns(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        dm = _dm(transport)
        mmse = Var("mmse", label="MMSE")
        cdr = Var("cdr", label="CDR")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[mmse, cdr],
        )
        creator = CategoricalColumnCreator(
            label="Cognitive profile",
            rules={
                "Preserved": F(mmse) >= 27,
                "Severe": F(mmse) < 20,
            },
            default_enumeration="Unclassified",
        )

        Pipeline(
            analysis_set=analysis_set,
            handle_missing=MissingValuesHandler(strategies={mmse: "drop", cdr: "drop"}),
            new_columns=[creator],
        ).histogram(variable=mmse)

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        self.assertEqual(
            [step["name"] for step in analysis["preprocessing"]],
            ["missing_values_handler", "categorical_column_creator"],
        )
        creator_step = analysis["preprocessing"][1]
        self.assertEqual(creator_step["parameters"]["strategy"], "filter_rules")
        self.assertEqual(creator_step["parameters"]["code"], "cognitive_profile")
        self.assertIn("Preserved", creator_step["parameters"]["rules"])

    def test_pipeline_logistic_regression_can_use_derived_variable(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {"summary": {}}}
        dm = _dm(transport)
        age = Var("age", label="Age")
        diagnosis = Var("diagnosis", label="Diagnosis")
        mmse = Var("mmse", label="MMSE")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, diagnosis, mmse],
        )
        creator = CategoricalColumnCreator(
            label="Cognitive profile",
            rules={"Preserved": F(mmse) >= 27},
        )

        Pipeline(
            analysis_set=analysis_set,
            new_columns=[creator],
        ).logistic_regression(x=[age, creator.variable], y=diagnosis, positive_class="AD")

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        self.assertEqual(analysis["algorithm"]["x"], ["age", "cognitive_profile"])
        self.assertNotIn("cognitive_profile", analysis["inputdata"]["variables"])
        self.assertIn("age", analysis["inputdata"]["variables"])
        self.assertIn("mmse", analysis["inputdata"]["variables"])

    def test_available_algorithms_lists_all_wrappers(self):
        transport = MagicMock()
        dm = _dm(transport)
        age = Var("age", label="Age")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age],
        )
        methods = Pipeline(analysis_set=analysis_set).available_algorithms()
        self.assertEqual(len(methods), len(PIPELINE_BACKEND_ALGORITHMS))
        self.assertIn("anova_oneway", methods)
        self.assertIn("pca", methods)
        self.assertIn("cox_regression_classical", methods)

    def test_anova_oneway_posts_expected_payload(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        dm = _dm(transport)
        age = Var("age", label="Age")
        diagnosis = Var("diagnosis", label="Diagnosis")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, diagnosis],
        )

        Pipeline(analysis_set=analysis_set).anova_oneway(group_by=diagnosis, outcome=age)

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        self.assertEqual(analysis["algorithm"]["name"], "anova_oneway")
        self.assertEqual(analysis["algorithm"]["x"], ["diagnosis"])
        self.assertEqual(analysis["algorithm"]["y"], ["age"])

    def test_pipeline_serializes_longitudinal_preprocessing(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        dm = _dm(transport)
        age = Var("age", label="Age")
        mmse = Var("mmse", label="MMSE")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, mmse],
        )
        transformer = LongitudinalTransformer(
            visit1="BL",
            visit2="FL1",
            strategies={age: "diff", mmse: "second"},
        )

        Pipeline(
            analysis_set=analysis_set,
            longitudinal=transformer,
            handle_missing=MissingValuesHandler(strategies={age: "median"}),
        ).paired_t_test(measurement_1=age, measurement_2=mmse)

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        self.assertEqual(
            [step["name"] for step in analysis["preprocessing"]],
            ["longitudinal_transformer", "missing_values_handler"],
        )
        self.assertEqual(analysis["algorithm"]["name"], "ttest_paired")
        variables = analysis["inputdata"]["variables"]
        self.assertIn("dataset", variables)
        self.assertIn("subjectid", variables)
        self.assertIn("visitid", variables)
        self.assertIn("age", variables)
        self.assertIn("mmse", variables)

    def test_longitudinal_resolves_visit_labels_against_visitid_variable(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        visitid = _enum_var(
            "visitid",
            [{"code": "1", "label": "Baseline"}, {"code": "2", "label": "Follow-up"}],
        )
        dm = SimpleNamespace(
            _code="dementia", label="Dementia", version="0.1", _transport=transport, variables=[visitid]
        )
        dm.internal_name = lambda: "dementia:0.1"
        age = Var("age", label="Age")
        mmse = Var("mmse", label="MMSE")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, mmse],
        )
        transformer = LongitudinalTransformer(
            visit1="Baseline",
            visit2="2",
            strategies={age: "diff", mmse: "second"},
        )

        Pipeline(analysis_set=analysis_set, longitudinal=transformer).paired_t_test(
            measurement_1=age, measurement_2=mmse
        )

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        step = analysis["preprocessing"][0]
        self.assertEqual(step["name"], "longitudinal_transformer")
        self.assertEqual(step["parameters"]["visit1"], "1")
        self.assertEqual(step["parameters"]["visit2"], "2")
        # The user-facing summary keeps the original labels; resolution only
        # applies to the wire payload.
        self.assertEqual(transformer.visit1, "Baseline")
        self.assertEqual(transformer.user_summary()["visit1"], "Baseline")

    def test_kmeans_sends_manual_selection_parameters(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        dm = _dm(transport)
        age = Var("age", label="Age")
        mmse = Var("mmse", label="MMSE")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, mmse],
        )

        Pipeline(analysis_set=analysis_set).kmeans(features=[age, mmse])

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        self.assertEqual(analysis["algorithm"]["name"], "kmeans")
        self.assertEqual(analysis["algorithm"]["y"], ["age", "mmse"])
        self.assertEqual(
            analysis["algorithm"]["parameters"],
            {"k_selection": "manual", "maxiter": 100, "tol": 0.0001},
        )

    def test_kmeans_sends_elbow_selection_parameters(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        dm = _dm(transport)
        age = Var("age", label="Age")
        mmse = Var("mmse", label="MMSE")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, mmse],
        )

        Pipeline(analysis_set=analysis_set).kmeans(
            features=[age, mmse],
            k_selection="elbow",
            k_min=2,
            k_max=6,
        )

        parameters = transport.post.call_args.args[1]["analysisRequest"]["algorithm"]["parameters"]
        self.assertEqual(
            parameters,
            {"k_selection": "elbow", "k_min": 2, "k_max": 6, "maxiter": 100, "tol": 0.0001},
        )

    def test_standardized_mean_difference_posts_expected_payload(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {"comparisons": []}}
        dm = _dm(transport)
        age = Var("age", label="Age")
        diagnosis = Var("diagnosis", label="Diagnosis")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[age, diagnosis],
        )

        result = Pipeline(analysis_set=analysis_set).standardized_mean_difference(
            variable=age,
            group_by=diagnosis,
        )

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        self.assertEqual(analysis["algorithm"]["name"], "standardized_mean_difference")
        self.assertEqual(analysis["algorithm"]["x"], ["diagnosis"])
        self.assertEqual(analysis["algorithm"]["y"], ["age"])
        self.assertEqual(analysis["algorithm"]["parameters"], {})
        self.assertEqual(result.result_type, "standardized_mean_difference")


REUSABLE_PREPROCESSING = {
    "schema_version": "1",
    "preprocessing_name": "kmeans_cluster_creator",
    "cluster_variables": ["a", "b"],
    "centers": {
        "cluster_0": {"a": 1.0, "b": 2.0},
        "cluster_1": {"a": 3.0, "b": 4.0},
    },
    "source_context": {
        "data_model": "dementia:0.1",
        "datasets": ["adni"],
        "input_fingerprint": "abc123",
    },
    "available_outputs": [
        {
            "output_mode": "new_column",
            "semantic_operation": "cluster_assignment",
            "variable_type": "nominal",
            "number_of_variables": 1,
            "eligible_roles": ["x", "y"],
            "cardinality": 2,
            "selection_rule": "nearest_center",
        }
    ],
    "cluster_choices": [
        {"cluster_id": "cluster_0", "label": "Cluster 0"},
        {"cluster_id": "cluster_1", "label": "Cluster 1"},
    ],
}


def _kmeans_result():
    return Result(raw={"reusable_preprocessing": REUSABLE_PREPROCESSING}, result_type="kmeans")


class TestPipelineKMeansClusterCreator(unittest.TestCase):
    def _pipeline_inputs(self, transport):
        dm = _dm(transport)
        a = Var("a", label="A")
        b = Var("b", label="B")
        diagnosis = Var("diagnosis", label="Diagnosis")
        analysis_set = AnalysisSet(
            data_model=dm,
            datasets=[_dataset("adni", "ADNI")],
            variables=[a, b, diagnosis],
        )
        return a, b, diagnosis, analysis_set

    def test_cluster_variables_are_requested_and_dropped_by_default(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        a, _, diagnosis, analysis_set = self._pipeline_inputs(transport)
        creator = KMeansClusterCreator(label="Cluster", source=_kmeans_result())
        handler = MissingValuesHandler(strategies={a: "mean"})

        Pipeline(
            analysis_set=analysis_set,
            handle_missing=handler,
            new_columns=[creator],
        ).chi_square_test(x=creator.variable, y=diagnosis)

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        variables = analysis["inputdata"]["variables"]
        self.assertIn("a", variables)
        self.assertIn("b", variables)
        self.assertNotIn("cluster", variables)
        self.assertEqual(
            [step["name"] for step in analysis["preprocessing"]],
            ["missing_values_handler", "kmeans_cluster_creator"],
        )
        self.assertEqual(analysis["preprocessing"][0]["parameters"]["strategies"], {"a": "mean", "b": "drop"})
        self.assertEqual(handler.spec()["parameters"]["strategies"], {"a": "mean"})

    def test_user_strategy_wins_over_cluster_drop_default(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        a, b, diagnosis, analysis_set = self._pipeline_inputs(transport)
        creator = KMeansClusterCreator(label="Cluster", source=_kmeans_result())
        handler = MissingValuesHandler(strategies={a: "mean", b: "most_frequent"})

        Pipeline(
            analysis_set=analysis_set,
            handle_missing=handler,
            new_columns=[creator],
        ).chi_square_test(x=creator.variable, y=diagnosis)

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        self.assertEqual(analysis["preprocessing"][0]["parameters"]["strategies"], {"a": "mean", "b": "most_frequent"})

    def test_missing_values_handler_is_added_for_cluster_variables(self):
        transport = MagicMock()
        transport.post.return_value = {"status": "success", "result": {}}
        _, _, diagnosis, analysis_set = self._pipeline_inputs(transport)
        creator = KMeansClusterCreator(label="Cluster", source=_kmeans_result())

        Pipeline(analysis_set=analysis_set, new_columns=[creator]).chi_square_test(
            x=creator.variable,
            y=diagnosis,
        )

        analysis = transport.post.call_args.args[1]["analysisRequest"]
        self.assertEqual(
            [step["name"] for step in analysis["preprocessing"]],
            ["missing_values_handler", "kmeans_cluster_creator"],
        )
        self.assertEqual(analysis["preprocessing"][0]["parameters"]["strategies"], {"a": "drop", "b": "drop"})

    def test_summary_shows_cluster_variable_drops(self):
        _, _, _, analysis_set = self._pipeline_inputs(MagicMock())
        creator = KMeansClusterCreator(label="Cluster", source=_kmeans_result())

        summary = Pipeline(analysis_set=analysis_set, new_columns=[creator])._preprocessing_user_summary()

        self.assertEqual(summary[0]["name"], "missing_values_handler")
        self.assertEqual(summary[0]["strategies"], {"a": "drop", "b": "drop"})


if __name__ == "__main__":
    unittest.main()
