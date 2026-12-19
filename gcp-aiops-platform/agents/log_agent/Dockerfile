
FROM python:3.12-slim

WORKDIR /app

# 1. Install Python dependencies
COPY common/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# 2. Copy shared LangChain modules
COPY common/ /app/common/

# 3. Copy Log Agent application
COPY log_agent/main.py /app/main.py

# 4. Start FastAPI
ENV PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]
