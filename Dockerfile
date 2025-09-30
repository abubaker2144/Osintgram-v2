# Dockerfile_pro - Pro Multi-Stage: Python 3.12, Distroless, Health Checks - Forged by SHADOWHacker-GOD, Sep 27, 2025
# Build: docker build -t shadowgram_pro .
# Run: docker run -v ./config:/home/osintgram/config -v ./output:/home/osintgram/output -e ENV=dev shadowgram_pro test_user

# Stage 1: Builder with deps caching
FROM python:3.12-alpine3.20 as builder
WORKDIR /app

# Install necessary build dependencies
RUN apk add --no-cache \
    ncurses-dev \
    build-base \
    gcc \
    musl-dev \
    curl

# Copy and create wheel files
COPY requirements.txt .  
RUN --mount=type=cache,target=/root/.cache/pip \
    pip wheel -r requirements.txt --no-cache-dir -w /wheels

# Stage 2: Runtime - Distroless for security (minimal, non-root)
FROM gcr.io/distroless/python3-debian12:nonroot
WORKDIR /home/osintgram

# Set Python path correctly to find packages installed with --user
ENV PYTHONPATH="/home/nonroot/.local/lib/python3.12/site-packages:${PYTHONPATH}"
ENV PATH="/home/nonroot/.local/bin:$PATH"
ENV ENV=dev

# Copy wheels and install dependencies
COPY --from=builder /wheels /wheels
COPY --chown=nonroot:nonroot requirements.txt .

# Install dependencies using python -m pip
RUN ["python", "-m", "pip", "install", "--user", "-r", "requirements.txt", "-f", "/wheels", "--no-cache-dir"]

# Clean up
RUN ["rm", "-rf", "/wheels", "/home/osintgram/requirements.txt", "/root/.cache/pip"]

# Copy application files
COPY --chown=nonroot:nonroot src/ /home/osintgram/src/
COPY --chown=nonroot:nonroot main.py /home/osintgram/main.py
COPY --chown=nonroot:nonroot config/ /home/osintgram/config/

# Set up volumes for secrets and output
VOLUME ["/home/osintgram/config", "/home/osintgram/output"]

# Configure health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import redis; r=redis.Redis.from_url(os.environ.get('REDIS_URL', 'redis://localhost:6379')); r.ping()" || exit 1

# Expose web port
EXPOSE 8000

# Set non-root user
USER nonroot

# Set the entrypoint
ENTRYPOINT ["python", "main.py"]