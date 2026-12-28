"""Held-out test metrics compared with majority-class baseline."""
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score

def evaluate_model(model, x_train, y_train, x_test, y_test):
    predictions = model.predict(x_test)
    majority = DummyClassifier(strategy="most_frequent")
    majority.fit(x_train, y_train)
    return {
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_test, predictions)), 4),
        "f1": round(float(f1_score(y_test, predictions, zero_division=0)), 4),
        "majority_baseline_accuracy": round(
            float(accuracy_score(y_test, majority.predict(x_test))), 4
        ),
    }
