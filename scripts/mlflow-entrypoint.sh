#!/bin/sh
pip install mlflow[extras] boto3 psycopg2-binary -q
exec mlflow server \
  --host 0.0.0.0 \
  --port 5000 \
  --allowed-hosts 0.0.0.0,localhost,127.0.0.1,mlflow,mlflow:5000,localhost:5001 \
  --cors-allowed-origins '*' \
  --backend-store-uri postgresql://${POSTGRES_USER:-postgres}:${POSTGRES_PASSWORD:-postgres}@postgres:5432/${POSTGRES_DB:-demand_forecast} \
  --default-artifact-root s3://mlflow/ \
  --artifacts-destination s3://mlflow/