# Dockerfile_pro - Pro Multi-Stage: Python 3.12, Distroless, Health Checks - Forged by SHADOWHacker-GOD, Sep 27, 2025
# Build: docker build -t shadowgram_pro .
# Run: docker run -v ./config:/home/osintgram/config -v ./output:/home/osintgram/output -e ENV=dev shadowgram_pro test_user

# Stage 1: Builder with deps caching
FROM python:3.12-alpine3.20 as builder
WORKDIR /app
RUN apk add --no-cache \
    ncurses-dev \
    build-base \
    gcc \
    musl-dev \
    curl  # For health checks
COPY requirements_pro.txt .  # Pro requirements
RUN --mount=type=cache,target=/root/.cache/pip \
    pip wheel -r requirements_pro.txt --no-cache-dir -w /wheels

# Stage 2: Runtime - Distroless for security (minimal, non-root)
FROM gcr.io/distroless/python3-debian12:nonroot
WORKDIR /home/osintgram

# Copy wheels and install
COPY --from=builder /wheels /wheels
COPY --chown=nonroot:nonroot requirements_pro.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --user -r requirements_pro.txt -f /wheels --no-cache-dir && \
    rm -rf /wheels requirements_pro.txt /root/.cache/pip/*

# Copy app (chown to nonroot)
COPY --chown=nonroot:nonroot src/ /home/osintgram/src/
COPY --chown=nonroot:nonroot main_pro.py /home/osintgram/main_pro.py
COPY --chown=nonroot:nonroot config/ /home/osintgram/config/

# Volumes for secrets/output
VOLUME ["/home/osintgram/config", "/home/osintgram/output"]

# Health check: Ping Redis (from env) or basic Python check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import redis; r=redis.Redis.from_url(os.environ.get('REDIS_URL', 'redis://localhost:6379')); r.ping()" || exit 1

# Expose web port if --web
EXPOSE 8000

USER nonroot
ENV PATH="/home/nonroot/.local/bin:$PATH"
ENV ENV=dev  # Default env

ENTRYPOINT ["python", "main_pro.py"]