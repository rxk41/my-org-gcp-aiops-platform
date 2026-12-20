
FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies
COPY common/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy shared modules
COPY common/ /app/common/

# Copy Orchestrator application
COPY orchestrator/main.py /app/main.py

# Cloud Run configuration
ENV PYTHONUNBUFFERED=1

EXPOSE 8080

CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]
