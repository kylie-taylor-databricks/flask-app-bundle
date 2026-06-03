# flask-model-serving-app

A simple **Flask app** deployed to **Databricks Apps** with a **Databricks Asset Bundle (DAB)**.
It acts as a model-serving front end — it takes feature input and returns a prediction. By default
it uses a **fake in-process model**, so it runs with **no real model serving endpoint** and nothing
extra to provision.

## Structure
```
flask-model-serving-app/
├── databricks.yml          # the bundle (name + dev/prod targets)
├── resources/
│   └── app.yml             # the Databricks App resource (DABs)
└── src/app/
    ├── app.py              # the Flask app (/, /health, /predict)
    ├── app.yaml            # Apps runtime config (start command + env)
    └── requirements.txt    # flask, databricks-sdk
```

## Endpoints
- `GET /` — service info
- `GET /health` — health check
- `GET|POST /predict` — returns a prediction from the fake model

```bash
curl -X POST "$APP_URL/predict" -H "Content-Type: application/json" \
  -d '{"feature_1": 1.0, "feature_2": 2.0}'
# -> {"prediction": 15.0, "fake": true, ...}
```

## Run locally
```bash
pip install -r src/app/requirements.txt
DATABRICKS_APP_PORT=8000 python src/app/app.py
```

## Deploy to Databricks Apps (DABs)
1. Set your workspace `host` in `databricks.yml` (or run `databricks configure`).
2. Deploy and start:
   ```bash
   databricks bundle deploy -t dev
   databricks bundle run flask_model_serving_app
   databricks bundle open flask_model_serving_app   # open the app URL
   ```

## Swapping the fake model for a real one
1. In `resources/app.yml`, uncomment the `serving_endpoint` resource and set its `name`.
2. In `src/app/app.yaml`, set `USE_FAKE_MODEL` to `"false"` and `MODEL_SERVING_ENDPOINT` to your endpoint.
3. Redeploy. `app.py` will then call `WorkspaceClient().serving_endpoints.query(...)` instead of the fake model.
