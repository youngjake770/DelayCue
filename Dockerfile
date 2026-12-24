# PostgreSQL 17.12 and pgvector 0.8.7. Only local peer identities can connect.
FROM pgvector/pgvector:0.8.7-pg17-trixie@sha256:89947206f52eac3a9df9b663df7e76987cbdc623be6576b3a524953d568700d7 AS database
RUN printf '%s\n' \
    'local all postgres peer' \
    'local postgres dc_runtime,dc_worker peer map=service' > /etc/delaycue.hba \
 && printf '%s\n' 'service nobody dc_runtime' 'service daemon dc_worker' > /etc/delaycue.ident
USER postgres
ENTRYPOINT ["sh", "-ec", "if [ ! -s \"$PGDATA/PG_VERSION\" ]; then initdb --auth-local=peer --auth-host=scram-sha-256; fi; exec \"$@\"", "--"]
CMD ["postgres", "-c", "listen_addresses=", "-c", "hba_file=/etc/delaycue.hba", "-c", "ident_file=/etc/delaycue.ident", "-c", "log_min_error_statement=panic", "-c", "log_parameter_max_length_on_error=0"]

FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS frontend
WORKDIR /app/web
COPY web/package*.json ./
RUN --mount=type=secret,id=proxy_ca \
    if [ -s /run/secrets/proxy_ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/proxy_ca; fi \
 && npm ci --ignore-scripts --no-audit --no-fund
COPY web/ ./
RUN --network=none npm run build

FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 AS application
WORKDIR /app
COPY requirements.lock ./
RUN --mount=type=secret,id=proxy_ca \
    if [ -s /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; fi \
 && pip install --require-hashes --only-binary=:all: --disable-pip-version-check --no-cache-dir -r requirements.lock
# Transfer only runtime inputs and built assets in a single immutable layer.
# The build context and frontend stage are read-only mounts for this command.
RUN --network=none --mount=type=bind,target=/context \
    --mount=type=bind,from=frontend,source=/app/web/dist,target=/bundle \
    mkdir -p /app/web/dist /app/assets \
 && cp -R /context/src /context/migrations /context/config /context/fixtures /app/ \
 && cp -R /context/assets/brand /app/assets/ \
 && cp -R /bundle/. /app/web/dist/ \
 && chmod -R a=rX /app
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DELAYCUE_CONTAINER=1 DELAYCUE_PROFILE=synthetic DELAYCUE_SOCKET=/var/run/postgresql
USER 65534:65534
ENTRYPOINT ["python", "-m", "delaycue"]
CMD ["serve"]
