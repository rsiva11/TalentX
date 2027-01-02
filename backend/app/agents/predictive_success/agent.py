"""Aggregate-only experimental model; no real-candidate input."""
from app.agents.predictive_success.schemas import SyntheticExperimentReport
from app.ml.predictive_success.evaluate import evaluate_model
from app.ml.predictive_success.features import FEATURE_NAMES, synthetic_dataset
from app.ml.predictive_success.preprocessing import split_dataset
from app.ml.predictive_success.train import train_model

from app.observability.agent_metrics import monitor_agent


@monitor_agent("predictive_success")
def run_synthetic_experiment(samples: int, seed: int) -> SyntheticExperimentReport:
    features, labels = synthetic_dataset(samples, seed)
    x_train, x_test, y_train, y_test = split_dataset(features, labels, seed)
    model = train_model(x_train, y_train, seed)
    metrics = evaluate_model(model, x_train, y_train, x_test, y_test)
    return SyntheticExperimentReport(
        sample_count=samples, train_count=len(x_train), test_count=len(x_test),
        feature_names=list(FEATURE_NAMES), **metrics,
    )
