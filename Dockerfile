FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (if any required by google-adk or others)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT 8080
EXPOSE 8080

CMD ["gunicorn", "--bind", "0.0.0.0:$PORT", "--workers", "2", "--threads", "8", "--timeout", "120", "agent:app"]
