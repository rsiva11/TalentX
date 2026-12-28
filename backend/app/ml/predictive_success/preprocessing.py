"""Stratified split prevents evaluating on the training rows."""
from sklearn.model_selection import train_test_split

def split_dataset(features, labels, seed):
    return train_test_split(
        features, labels, test_size=0.25, random_state=seed, stratify=labels,
    )
