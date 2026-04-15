# ─────────────────────────────────────────────────────────────
#  Q-Secure  |  Backend Dockerfile
#  Build context: project root (to include scanner/ directory)
# ─────────────────────────────────────────────────────────────
FROM python:3.11-slim

# Install OS-level build deps (needed for some pip packages)
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        libffi-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first (layer-cache friendly)
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the shared modules from the project root
# (app.py adds parent dir to sys.path, so we place these at /)
COPY ai/ /ai/
COPY common/ /common/
COPY scanner/ /scanner/

# Copy backend source code
COPY backend/ .

# Ensure writable directories exist for SQLite DB and generated reports
RUN mkdir -p instance reports_output && chmod 777 instance reports_output

EXPOSE 5000

CMD ["python", "app.py"]
