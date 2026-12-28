# CHAPTER 16 PROJECT - one image for the API, the worker and the migration.

# --- Stage 1: install the libraries. This image is thrown away.
FROM python:3.11-slim AS build
RUN python -m venv /venv
# Only this file first: as long as it does not change, the slow install comes from the cache.
COPY requirements.txt .
# --require-hashes: a changed package on the internet is refused.
RUN /venv/bin/pip install --no-cache-dir --require-hashes -r requirements.txt

# --- Stage 2: the image that really runs.
FROM python:3.11-slim
# Logs appear at once, and no .pyc files are written.
ENV PATH=/venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 10001 --no-create-home app
WORKDIR /srv
COPY --from=build /venv /venv
# Only the named folder, never "COPY . ." (topic 02).
COPY app ./app
# Not a secret, so ARG is fine here. It is last, because it changes with every build.
ARG VERSION=dev
ENV APP_VERSION=$VERSION
USER 10001
# As a list, so that the program itself gets SIGTERM and not a shell (topic 05).
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
