"""Restricted synthetic prototype input and aggregate output."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class SyntheticExperimentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    samples: int = Field(default=600, ge=200, le=2000)
    seed: int = Field(default=42, ge=0, le=2**32 - 1)

class SyntheticExperimentReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment: Literal["synthetic_learning_exercise"] = "synthetic_learning_exercise"
    model_name: Literal["random_forest_synthetic_learning_exercise"] = "random_forest_synthetic_learning_exercise"
    sample_count: int
    train_count: int
    test_count: int
    accuracy: float = Field(ge=0, le=1)
    balanced_accuracy: float = Field(ge=0, le=1)
    f1: float = Field(ge=0, le=1)
    majority_baseline_accuracy: float = Field(ge=0, le=1)
    feature_names: list[str]
    synthetic_only: bool = True
    real_person_scoring_allowed: bool = False
    disclaimer: str = (
        "Metrics measure an artificial learning exercise only; not employee "
        "success, hiring suitability, candidate performance, or demographic fairness."
    )
