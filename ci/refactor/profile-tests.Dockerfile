# Test-only dependencies; the production images inherit unmodified runtimes.
FROM openg2p/openg2p-registry-staff-api:1.2.2-rc.625
RUN pip install --no-cache-dir jsonschema==4.26.0 aiosqlite==0.21.0 pytest==8.4.2 pytest-cov==7.1.0 ruff==0.17.2 openpyxl==3.1.5
# The platform's Celery worker, for the test that runs its tasks.
RUN pip install --no-cache-dir celery==5.6.3 xmltodict==1.0.4 openpyxl==3.1.5
COPY --from=openg2p/openg2p-registry-celery:1.2.2-rc.625 /usr/local/lib/python3.12/site-packages/openg2p_registry_celery_worker /usr/local/lib/python3.12/site-packages/openg2p_registry_celery_worker
