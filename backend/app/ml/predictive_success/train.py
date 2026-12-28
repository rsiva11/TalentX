"""Bounded, in-memory Random Forest prototype."""
from sklearn.ensemble import RandomForestClassifier

def train_model(x_train, y_train, seed):
    model = RandomForestClassifier(
        n_estimators=80, max_depth=6, min_samples_leaf=5,
        random_state=seed, n_jobs=1,
    )
    return model.fit(x_train, y_train)
