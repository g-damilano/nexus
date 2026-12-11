# Candidate management-only image. Build/release qualification remains required.
# No OpenVPN, tunnel device, elevated capability or host control socket.
FROM python:3.12.10-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    NEXUS_STATE_DIR=/var/lib/nexus

WORKDIR /build
COPY pyproject.toml README.md ./
COPY src/nexus ./src/nexus
ENV SOURCE_DATE_EPOCH=1700000000
RUN python -m pip install --no-cache-dir .

RUN groupadd --gid 10001 nexus \
    && useradd --uid 10001 --gid 10001 --no-create-home nexus \
    && mkdir -p /var/lib/nexus \
    && chown nexus:nexus /var/lib/nexus

USER 10001:10001
WORKDIR /var/lib/nexus
VOLUME ["/var/lib/nexus"]
ENTRYPOINT ["nexus-management"]
CMD ["--container-gateway"]
