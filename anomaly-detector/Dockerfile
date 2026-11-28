# Detector de anomalias (XGBoost) sobre a coleção Motor_Forzy.
FROM python:3.11-slim

WORKDIR /app

# libgomp1: runtime OpenMP exigido pelo XGBoost · curl: HEALTHCHECK
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --retries 5 -r requirements.txt

COPY app ./app

EXPOSE 8100

HEALTHCHECK --interval=15s --timeout=10s --retries=10 \
    CMD curl --silent --fail http://localhost:8100/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8100"]
