# 0.55: new Home Assistant builder – multi-arch base image with Python, no build.yaml any more.
# https://developers.home-assistant.io/blog/2026/04/02/builder-migration
ARG BUILD_FROM=ghcr.io/home-assistant/base-python:3.13-alpine3.22
FROM ${BUILD_FROM}

# Only the Python standard library is used – no third-party packages.
COPY app /opt/bifrost
COPY run.sh /run.sh
RUN chmod a+x /run.sh

WORKDIR /opt/bifrost
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
CMD [ "/run.sh" ]

# 0.55: the web server must accept connections; the Supervisor watchdog restarts an unhealthy app.
# A TCP check, because the web server answers only the Ingress proxy (172.30.32.2).
HEALTHCHECK --interval=60s --timeout=10s --start-period=180s --retries=3 \
    CMD python3 -c "import socket; socket.create_connection(('127.0.0.1', 8099), 8).close()" || exit 1

LABEL \
    org.opencontainers.image.title="Bifrost" \
    org.opencontainers.image.description="Local, learning presence detection – knows when your home is empty." \
    org.opencontainers.image.source="https://github.com/magi1982/ha-bifrost" \
    org.opencontainers.image.licenses="MIT"
