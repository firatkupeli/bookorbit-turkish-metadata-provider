# syntax=docker/dockerfile:1
FROM --platform=$BUILDPLATFORM python:3.12-slim-bookworm AS epubcheck
ADD --checksum=sha256:33350c61038e71dfb3d45a76aed04bf5481e6d5500cb780f6e98db8bbd15a28c \
    https://github.com/w3c/epubcheck/releases/download/v5.4.0/epubcheck-5.4.0.zip /tmp/epubcheck.zip
RUN python -m zipfile -e /tmp/epubcheck.zip /opt

FROM eclipse-temurin:21.0.13.1_2-jre-jammy@sha256:c49679030e6d840bd2ec87f6f0fe4bef44f788db4b80128c2b09f71563aa1a7f AS java

FROM scratch AS wheels

FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    EPUBCHECK_JAVA=/opt/kunye-java/bin/java \
    EPUBCHECK_JAR=/opt/epubcheck-5.4.0/epubcheck.jar

WORKDIR /app
COPY requirements.txt ./
RUN --mount=type=bind,from=wheels,target=/wheels \
    if [ -f /wheels/SHA256SUMS ]; then \
        (cd /wheels && sha256sum -c SHA256SUMS) \
        && pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt; \
    else \
        pip install --no-cache-dir -r requirements.txt; \
    fi
RUN groupadd --gid 10001 provider \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin provider

COPY --chown=10001:10001 app ./app
COPY --chown=10001:10001 main.py ./
COPY --from=java /opt/java/openjdk /opt/kunye-java
COPY --from=epubcheck /opt/epubcheck-5.4.0 /opt/epubcheck-5.4.0
USER 10001:10001
RUN "$EPUBCHECK_JAVA" -jar "$EPUBCHECK_JAR" --version
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)" || exit 1
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1", "--no-access-log", "--no-proxy-headers"]
