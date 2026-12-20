FROM python:3.12-slim

WORKDIR /app

COPY common/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY common/ /app/common/

# Application file is copied separately in each Dockerfile
COPY monitor_agent/main.py /app/main.py

ENV PYTHONUNBUFFERED=1

EXPOSE 8080

CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]