FROM python:3.14-slim-trixie

ARG APP_VERSION=dev
LABEL org.opencontainers.image.title="RegistryBoard" \
      org.opencontainers.image.description="Every gift registry on one page you host yourself" \
      org.opencontainers.image.source="https://github.com/tmh20447/registryboard" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${APP_VERSION}"

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    DATA_DIR=/data HOME=/tmp TZ=UTC PUID=99 PGID=100 APP_VERSION=${APP_VERSION}

WORKDIR /opt/registryboard
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && apt-get update && apt-get -y upgrade \
 && playwright install --with-deps --only-shell chromium \
 && apt-get install -y --no-install-recommends fonts-noto-color-emoji tzdata tini \
 && rm -rf /var/lib/apt/lists/* /root/.cache
COPY app ./app
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

VOLUME /data
EXPOSE 8080
HEALTHCHECK --interval=60s --timeout=10s --start-period=20s \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8080/health', timeout=5)" || exit 1
ENTRYPOINT ["tini", "--", "/entrypoint.sh"]
CMD ["python", "-m", "app.main"]
