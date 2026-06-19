# ml_model.py

import joblib
import numpy as np
import os

MODEL_PATH = "taskiq_model.pkl"

if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)
    print("✅ ML Model loaded successfully")
else:
    model = None
    print("⚠️  WARNING: taskiq_model.pkl not found. Run train_model.py first!")

LABEL_MAP = {
    0: "Low Load",
    1: "Moderate Load",
    2: "High Overload Risk ⚠"
}

def predict_overload(
    cognitive_load: float,
    capability_score: float,
    performance_rating: float,
    delay_history_score: float,
    active_task_count: int,
    average_complexity: float,
    emergency_tasks: int
) -> dict:

    if model is None:
        return {
            "prediction": "Unknown",
            "risk_probability": 0.0,
            "risk_level": 0,        # ✅ FIXED — added this line
            "message": "Model not loaded. Run train_model.py first."
        }

    features = np.array([[
        cognitive_load,
        capability_score,
        performance_rating,
        delay_history_score,
        active_task_count,
        average_complexity,
        emergency_tasks
    ]])

    prediction = model.predict(features)[0]
    probabilities = model.predict_proba(features)[0]
    risk_probability = round(float(probabilities[prediction]) * 100, 2)

    return {
        "prediction": LABEL_MAP[prediction],
        "risk_probability": risk_probability,
        "risk_level": int(prediction)
    }