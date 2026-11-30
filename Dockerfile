# Slim official Python image: small, fewer packages = smaller attack surface.
FROM python:3.12-slim

# No .pyc files; logs appear immediately (not buffered) in the platform's log viewer.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Copy requirements FIRST: this layer is cached, so code changes don't reinstall everything.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Now the code and the policy docs.
COPY app/ app/
COPY scripts/ scripts/
COPY data/policies/ data/policies/

# Synthetic customers + transactions are generated at build time (the .db is never committed).
RUN python scripts/generate_data.py

# Run as a non-root user: if the app is compromised, the attacker isn't root in the container.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# Platforms like Render / Cloud Run tell us the port via $PORT.
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
