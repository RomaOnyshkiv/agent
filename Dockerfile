FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agent/ ./agent/
COPY config/ ./config/
COPY templates/ ./templates/

RUN mkdir -p output .tokens logs

CMD ["python", "-m", "agent"]
