# QuantEvo research sandbox. Runs agent tool calls and candidate code.
# Started with --network none, a read-only data mount, a non-root user, and cpu/mem/pids limits.
FROM python:3.11-slim

ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg \
    OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ripgrep procps \
    && rm -rf /var/lib/apt/lists/*
COPY docker/sandbox-requirements.txt /tmp/req.txt
RUN pip install -r /tmp/req.txt && rm /tmp/req.txt
# The trusted toolkit is bind-mounted read-only at /opt/quantevo at run time.
ENV PYTHONPATH=/opt/quantevo
RUN useradd -m -u 1000 agent && mkdir -p /workspace && chown agent:agent /workspace
USER agent
WORKDIR /workspace
CMD ["sleep", "infinity"]
