# Test-only dependencies; the production images inherit unmodified runtimes.
FROM openg2p/openg2p-registry-staff-api:1.2.2-rc.625
RUN pip install --no-cache-dir jsonschema==4.26.0 aiosqlite==0.21.0 pytest==8.4.2 pytest-cov==7.1.0 ruff==0.17.2 openpyxl==3.1.5
