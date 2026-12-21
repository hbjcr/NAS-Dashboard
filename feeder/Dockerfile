# Lightweight Linux/Unraid image for the UART dashboard feeder.
FROM python:3.12-alpine

RUN apk add --no-cache lm-sensors iproute2 ca-certificates \
    && mkdir -p /app /config

WORKDIR /app
COPY nasdash.py addresses.json ./

# The feeder uses Python's standard library on Linux. lm-sensors and iproute2
# are included for host temperature and network/address discovery.
ENTRYPOINT ["python3", "/app/nasdash.py"]
CMD ["--config", "/config/config.json"]
