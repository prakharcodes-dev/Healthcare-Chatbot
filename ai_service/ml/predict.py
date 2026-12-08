
from pathlib import Path

import joblib


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "svm_classifier.pkl"


def predict_message(message):
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Trained Linear SVM model not found. Run train.py first."
        )

    model = joblib.load(MODEL_PATH)

    prediction = model.predict([message])[0]

    return {
        "message": message,
        "predicted_category": prediction
    }


if __name__ == "__main__":
    while True:
        message = input("\nEnter a message (or type 'exit'): ").strip()

        if message.lower() == "exit":
            print("Prediction program stopped.")
            break

        if not message:
            print("Please enter a message.")
            continue

        result = predict_message(message)

        print("\nPrediction Result")
        print("-----------------")
        print(f"Message: {result['message']}")
        print(f"Predicted category: {result['predicted_category']}")
