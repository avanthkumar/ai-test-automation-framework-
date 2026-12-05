"""Trains the scikit-learn matching model and saves it to data/model.joblib.  Run:  python -m src.train_model"""
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

from src.config import DATA_DIR, MODEL_FILE
from src.training_data import build_dataset


def main():
    X, y = build_dataset()
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)
    model = RandomForestClassifier(n_estimators=150, random_state=42, class_weight="balanced")
    model.fit(X_tr, y_tr)
    pred = model.predict(X_te)
    print(f"Training examples: {len(X_tr)}   Test examples (kept aside): {len(X_te)}")
    print(f"Accuracy {accuracy_score(y_te, pred):.3f}  Precision {precision_score(y_te, pred):.3f}  Recall {recall_score(y_te, pred):.3f}")
    print("(These numbers are on made-up data only. They are NOT the final evaluation.)")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_FILE)
    print("Model saved to", MODEL_FILE)


if __name__ == "__main__":
    main()
