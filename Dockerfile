# Self-healing test framework - container image (prepared; not yet run on a Docker host)
FROM python:3.12-slim
WORKDIR /app

# 1) Install Python packages and the Chromium browser (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install --with-deps chromium

# 2) Copy the project and run the build step (train the matching model)
COPY . .
RUN python -m src.train_model

# 3) Settings (can be overridden with docker run -e ...)
ENV HOST=0.0.0.0 PORT=8000 DB_FILE=/app/data/healing.db
EXPOSE 8000
VOLUME ["/app/data"]
CMD ["python", "-m", "src.api"]
