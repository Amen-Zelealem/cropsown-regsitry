# iFarm datashare consumer: reads iFarm farm events from Kafka and submits them as
# Crop Sown intakes through the registry staff API.
# Build context = repo root, like the other docker/<component> images:
#   docker build -f docker/ifarm-datashare/Dockerfile -t ifarm-datashare:<tag> .
ARG PYTHON_IMAGE=python:3.11-slim
FROM ${PYTHON_IMAGE}

# Same openg2p-data commit as docker/db-seed, so kebele codes match the registry's locations.
ARG OPENG2P_DATA_REF=cda0281a3922b070294f3581cf881b1f991640da

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    IFARM_DATASHARE_CONFIG=/etc/ifarm-datashare/config.yaml

# Only the package: never config.yaml, .env, cert/ or data/ (secrets and runtime state are mounted).
COPY integrations/ifarm-datashare/pyproject.toml /app/pyproject.toml
COPY integrations/ifarm-datashare/src/ /app/src/
RUN pip install "/app[kafka]" \
    && rm -rf /app \
    && python -m ifarm_datashare.locations --ref "${OPENG2P_DATA_REF}" /usr/share/ifarm-datashare/kebele_codes.csv \
    && python -c "import confluent_kafka, ifarm_datashare; print('confluent-kafka', confluent_kafka.version()[0])" \
    && useradd --uid 1000 --create-home --shell /usr/sbin/nologin ifarm \
    && mkdir -p /data /etc/ifarm-datashare \
    && chown ifarm:ifarm /data

# Stored events, held events, drafts, failed messages and the audit log: mount a persistent volume here.
VOLUME ["/data"]
WORKDIR /data
USER 1000

# SIGTERM (the default stop signal) only asks the consumer to stop: it finishes the message in
# hand, commits it, then closes its Kafka session. Allow it a few minutes: terminationGracePeriodSeconds
# in Kubernetes, `docker stop -t 300` locally.
ENTRYPOINT ["ifarm-datashare"]
CMD ["consume"]
