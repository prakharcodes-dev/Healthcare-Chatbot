
import csv
from pathlib import Path

import joblib
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "unseen_test.csv"
MODEL_DIR = BASE_DIR / "models"

MODEL_FILES = {
    "Naive Bayes": "intent_classifier.pkl",
    "Logistic Regression": "logistic_regression.pkl",
    "Linear SVM": "svm_classifier.pkl"
}


def load_test_data():
    texts = []
    labels = []

    with open(DATA_PATH, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not {"text", "label"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV must contain text and label columns.")

        for row in reader:
            text = (row["text"] or "").strip()
            label = (row["label"] or "").strip()

            if not text or not label:
                raise ValueError("Dataset contains an empty text or label.")

            texts.append(text)
            labels.append(label)

    if not texts:
        raise ValueError("The test dataset is empty.")

    return texts, labels


def main():
    texts, actual_labels = load_test_data()

    print(f"Independent test messages: {len(texts)}")

    for model_name, filename in MODEL_FILES.items():
        model_path = MODEL_DIR / filename

        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")

        model = joblib.load(model_path)
        predictions = model.predict(texts)

        accuracy = accuracy_score(actual_labels, predictions)

        print("\n" + "=" * 55)
        print(f"INDEPENDENT TEST RESULTS: {model_name}")
        print("=" * 55)

        print(f"Accuracy: {accuracy:.2%}")

        print("\nClassification Report:")
        print(
            classification_report(
                actual_labels,
                predictions,
                zero_division=0
            )
        )

        labels = sorted(set(actual_labels) | set(predictions))

        print("Confusion Matrix:")
        print(confusion_matrix(
            actual_labels,
            predictions,
            labels=labels
        ))

        print("\nMisclassified Messages:")
        errors = 0

        for message, actual, predicted in zip(
            texts, actual_labels, predictions
        ):
            if actual != predicted:
                errors += 1
                print(f"Message: {message}")
                print(f"Actual: {actual}")
                print(f"Predicted: {predicted}")
                print("-" * 45)

        if errors == 0:
            print("No misclassified messages.")

        print(f"\nTotal errors: {errors}/{len(texts)}")


if __name__ == "__main__":
    main()
