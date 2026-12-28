# Cropsown Registry — Celery image (workers + beat).
#
# Thin extension of the registry-platform celery base image (see
# docker/staff-api/Dockerfile for the full rationale). Adds only the
# cropsown domain model; both celery packages, the run_celery.py wrapper, the
# CELERY_* ENV defaults and the CMD are inherited from the base. A single image
# runs as worker or beat, selected at runtime via CELERY_APP.
#
# Build context = repo root (so cropsown-extension/ is reachable).
ARG RP_VERSION=1.2.2-rc.625
FROM openg2p/openg2p-registry-celery:${RP_VERSION}

# Option C: select cropsown's domain model (coexists with the base image's
# reference extension; env picks cropsown, no uninstall needed).
ENV REGISTRY_EXTENSION_MODULE=openg2p_registry_cropsown_extension

# The iFarm enricher's kebele table, from the same openg2p-data commit as docker/db-seed so its codes
# match the registry's locations, and from the pack before the Gen1 geography (openg2p-data #97),
# whose woreda, zone and region codes iFarm may still send (enricher_services/ifarm_codes.py reads it).
ARG OPENG2P_DATA_REF=7c216d41fb4dae2e38d6a64c3d52fee8a9d9ddd5
ARG OPENG2P_LEGACY_DATA_REF=6fd66b59b792980e32121587c33252b9d43275d0

COPY cropsown-extension/ /app/cropsown-extension/
COPY docker/celery/build_ifarm_kebele_codes.py /tmp/build_ifarm_kebele_codes.py
RUN pip install --no-cache-dir /app/cropsown-extension \
    && { for pause in 10 30 stop; do \
        python /tmp/build_ifarm_kebele_codes.py --ref "${OPENG2P_DATA_REF}" --legacy-ref "${OPENG2P_LEGACY_DATA_REF}" /usr/share/cropsown/ifarm_kebele_codes.csv && break; status=$?; \
        [ "$pause" = stop ] && exit "$status"; \
        echo "place lists: attempt failed, next try in $pause seconds"; sleep "$pause"; \
    done; } \
    && rm /tmp/build_ifarm_kebele_codes.py

# Native dynamic import hook; platform worker and launcher remain unchanged. Registers the
# Crop intake service in the worker so ingested intakes get the web form's checks.
ENV CELERY_IMPORTS=openg2p_registry_extensions.intake_worker
