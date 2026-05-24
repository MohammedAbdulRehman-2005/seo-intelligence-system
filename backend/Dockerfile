# Stage 1: Builder
FROM python:3.11-slim AS builder

# Set standard environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install system dependencies required for compilation (Prophet & Psycopg2)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    # libstanmath is usually bundled within cmdstanpy/Prophet pypi wheels, 
    # but build-essentials (gcc/g++) is strictly required for the C++ bindings.
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Create a virtual environment so we can seamlessly copy the compiled artifacts isolated
RUN python -m venv /opt/venv
# Ensure virtualenv is active so pip uses it natively
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements entirely leveraging Docker layer caching
COPY requirements.txt .

# Install dependencies, creating compiled wheels securely inside /opt/venv
RUN pip install --no-cache-dir -r requirements.txt


# Stage 2: Production (Runtime)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Install only runtime Postgres libraries mapping libpq-dev dynamically 
# Without bringing across heavy gcc compilation bundles from Stage 1
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Create a secure non-root user matching "app" natively
RUN useradd -m -U app

WORKDIR /app

# Copy the completely compiled python dependencies from the builder stage
COPY --from=builder /opt/venv /opt/venv

# Copy all source code directories natively
COPY . .

# Set execution rights mapping specifically against our non-root account
RUN chown -R app:app /app

# Step down to non-root execution cleanly
USER app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
