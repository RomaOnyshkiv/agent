FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agent/ ./agent/
COPY config/ ./config/
COPY templates/ ./templates/

RUN useradd --create-home --shell /usr/sbin/nologin agent \
    && mkdir -p output .tokens logs \
    && chown -R agent:agent /app

USER agent

CMD ["python", "-m", "agent"]
