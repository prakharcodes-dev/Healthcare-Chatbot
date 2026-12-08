
import csv
from pathlib import Path

import joblib

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import (
    train_test_split,
    StratifiedKFold,
    cross_validate
)
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)
from sklearn.pipeline import Pipeline


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "intents.csv"
MODEL_DIR = BASE_DIR / "models"


def main():
    texts = []
    labels = []

    with open(DATA_PATH, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            texts.append(row["text"])
            labels.append(row["label"])

    if not texts or any(not text.strip() for text in texts):
        raise ValueError("Dataset is empty or contains missing text.")

    if any(not label.strip() for label in labels):
        raise ValueError("Dataset contains missing labels.")

    X_train, X_test, y_train, y_test = train_test_split(
        texts,
        labels,
        test_size=0.25,
        random_state=42,
        stratify=labels
    )

    models = {
        "Naive Bayes": {
            "classifier": MultinomialNB(),
            "filename": "intent_classifier.pkl"
        },
        "Logistic Regression": {
            "classifier": LogisticRegression(max_iter=1000),
            "filename": "logistic_regression.pkl"
        },
        "Linear SVM": {
            "classifier": LinearSVC(),
            "filename": "svm_classifier.pkl"
        }
    }

    cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=42
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    for model_name, details in models.items():

        model = Pipeline([
            ("tfidf", TfidfVectorizer()),
            ("classifier", details["classifier"])
        ])

        cv_results = cross_validate(
            model,
            texts,
            labels,
            cv=cv,
            scoring={
                "accuracy": "accuracy",
                "precision_macro": "precision_macro",
                "recall_macro": "recall_macro",
                "f1_macro": "f1_macro"
            },
            n_jobs=-1
        )

        print("\n" + "=" * 50)
        print(f"5-FOLD CROSS-VALIDATION: {model_name}")
        print("=" * 50)

        for metric in [
            "accuracy",
            "precision_macro",
            "recall_macro",
            "f1_macro"
        ]:
            scores = cv_results[f"test_{metric}"]

            print(f"\n{metric}:")
            print("Individual folds:", [round(score, 3) for score in scores])
            print(f"Mean: {scores.mean():.3f}")
            print(f"Standard Deviation: {scores.std():.3f}")

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)

        if model_name == "Linear SVM":
            print("\nMISCLASSIFIED EXAMPLES")
            print("-" * 50)

            for message, actual, predicted in zip(
                X_test, y_test, predictions
            ):
                if actual != predicted:
                    print(f"Message: {message}")
                    print(f"Actual category: {actual}")
                    print(f"Predicted category: {predicted}")
                    print("-" * 50)

        print("\n" + "=" * 50)
        print(f"HELD-OUT TEST RESULTS: {model_name}")
        print("=" * 50)

        print(f"Accuracy: {accuracy_score(y_test, predictions):.2f}")

        print("\nClassification Report:")
        print(
            classification_report(
                y_test,
                predictions,
                zero_division=0
            )
        )

        print("\nConfusion Matrix:")
        print(confusion_matrix(y_test, predictions))

        model_path = MODEL_DIR / details["filename"]
        joblib.dump(model, model_path)

        print(f"\nModel saved at: {model_path}")


if __name__ == "__main__":
    main()
