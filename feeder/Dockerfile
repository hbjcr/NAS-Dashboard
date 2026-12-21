# Lightweight Linux/Unraid image for the UART dashboard feeder.
FROM python:3.12-alpine

LABEL org.opencontainers.image.title="NAS Dashboard Feeder" \
      org.opencontainers.image.description="Dockerized Python feeder that streams live Unraid NAS system metrics to a 960x320 UART touchscreen dashboard." \
      org.opencontainers.image.source="https://github.com/hbjcr/NAS-Dashboard" \
      org.opencontainers.image.documentation="https://github.com/hbjcr/NAS-Dashboard/blob/main/feeder/docker/README.md" \
      org.opencontainers.image.url="https://github.com/hbjcr/NAS-Dashboard" \
      org.opencontainers.image.licenses="MIT"

RUN apk add --no-cache lm-sensors iproute2 ca-certificates \
    && mkdir -p /app /config

WORKDIR /app
COPY nasdash.py addresses.json ./

# The feeder uses Python's standard library on Linux. lm-sensors and iproute2
# are included for host temperature and network/address discovery.
ENTRYPOINT ["python3", "/app/nasdash.py"]
CMD ["--config", "/config/config.json"]
