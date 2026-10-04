# Stage 1: build dependencies
FROM python:3.12-slim AS build

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    pkg-config \
    default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

# Install packages into a virtualenv so they're easy to copy
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN pip install --no-cache-dir flask mysqlclient


# Stage 2: production image
FROM python:3.12-slim

WORKDIR /app

# Runtime library mysqlclient needs (no compiler, no -dev headers)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmariadb3 \
    && rm -rf /var/lib/apt/lists/*

# Copy the installed packages, then the app code
COPY --from=build /opt/venv /opt/venv
COPY app.py .

ENV PATH="/opt/venv/bin:$PATH"

EXPOSE 5000

CMD ["python", "app.py"]