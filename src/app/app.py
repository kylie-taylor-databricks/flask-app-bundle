"""
A simple Flask app deployed on Databricks Apps via a Databricks Asset Bundle.

It acts as a model-serving front end: it accepts feature input and returns a
prediction. By default the prediction comes from a FAKE in-process model
(USE_FAKE_MODEL=true), so the app runs with no real endpoint and nothing to
provision. Set USE_FAKE_MODEL to "false" (and set MODEL_SERVING_ENDPOINT) to
query a real Databricks Model Serving endpoint instead.
"""
import os
from flask import Flask, request, jsonify

app = Flask(__name__)

MODEL_SERVING_ENDPOINT = os.environ.get("MODEL_SERVING_ENDPOINT", "example-model-endpoint")
USE_FAKE_MODEL = os.environ.get("USE_FAKE_MODEL", "true").lower() == "true"


def fake_predict(features: dict) -> float:
    """Stand-in for a real model. Deterministic 'prediction' derived from the
    numeric inputs so the app behaves like a scorer without a deployed model."""
    total = 0.0
    for i, value in enumerate(features.values()):
        try:
            total += (i + 1) * float(value)
        except (TypeError, ValueError):
            continue
    return round(10.0 + total, 4)


def query_real_endpoint(features: dict) -> float:
    """Query a real Databricks Model Serving endpoint.

    Used only when USE_FAKE_MODEL=false. Requires the app's service principal to
    have CAN_QUERY on the endpoint (see resources/app.yml)."""
    from databricks.sdk import WorkspaceClient

    w = WorkspaceClient()
    response = w.serving_endpoints.query(
        name=MODEL_SERVING_ENDPOINT,
        dataframe_records=[features],
    )
    return response.predictions[0]


@app.route("/")
def home():
    return jsonify({
        "service": "flask-model-serving-app",
        "status": "ok",
        "mode": "fake-model" if USE_FAKE_MODEL else "model-serving",
        "model_endpoint": MODEL_SERVING_ENDPOINT,
        "usage": 'POST /predict with a JSON feature object, e.g. '
                 '{"feature_1": 1.0, "feature_2": 2.0}',
    })


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


@app.route("/predict", methods=["GET", "POST"])
def predict():
    features = request.get_json(silent=True) or request.args.to_dict() or {}
    prediction = fake_predict(features) if USE_FAKE_MODEL else query_real_endpoint(features)
    return jsonify({
        "prediction": prediction,
        "model_endpoint": MODEL_SERVING_ENDPOINT,
        "fake": USE_FAKE_MODEL,
        "features": features,
    })


if __name__ == "__main__":
    # Databricks Apps tells the app which port to listen on via DATABRICKS_APP_PORT.
    port = int(os.environ.get("DATABRICKS_APP_PORT", 8000))
    app.run(host="0.0.0.0", port=port)
