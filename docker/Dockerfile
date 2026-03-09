# ─── Base image ───────────────────────────────────────────────────────────────
FROM python:3.11-slim

# ─── System dependencies for Playwright / Chromium ────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
        # Chromium shared-library dependencies
        libglib2.0-0 \
        libnss3 \
        libnspr4 \
        libdbus-1-3 \
        libatk1.0-0 \
        libatk-bridge2.0-0 \
        libcups2 \
        libdrm2 \
        libxkbcommon0 \
        libxcomposite1 \
        libxdamage1 \
        libxfixes3 \
        libxrandr2 \
        libgbm1 \
        libasound2 \
        libpango-1.0-0 \
        libpangocairo-1.0-0 \
        libcairo2 \
        libx11-6 \
        libx11-xcb1 \
        libxcb1 \
        libxext6 \
        # Misc tooling
        make \
        curl \
    && rm -rf /var/lib/apt/lists/*

# ─── Working directory ────────────────────────────────────────────────────────
WORKDIR /app

# ─── Python dependencies ──────────────────────────────────────────────────────
COPY pyproject.toml setup.py ./
RUN pip install --no-cache-dir -e ".[dev]"

# ─── Playwright browsers ──────────────────────────────────────────────────────
RUN playwright install chromium --with-deps

# ─── Copy project source ──────────────────────────────────────────────────────
COPY pytest_forge/ ./pytest_forge/
COPY tests/        ./tests/
COPY configs/      ./configs/
COPY Makefile      ./

# ─── Environment ──────────────────────────────────────────────────────────────
ENV FORGE_ENV=dev \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# ─── Default command ──────────────────────────────────────────────────────────
CMD ["make", "test"]
