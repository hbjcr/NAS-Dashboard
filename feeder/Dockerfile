FROM python:3.12-alpine
WORKDIR /app
COPY nasdash.py addresses.json ./
COPY config.example.json ./config.example.json
RUN mkdir -p /config
ENV PYTHONUNBUFFERED=1
CMD ["python3", "/app/nasdash.py", "--config", "/config/config.json"]
