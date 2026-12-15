# RD-Agent(Q) baseline. Source pinned to commit 484776c (the one reviewed in P01).
# Build: docker build -f docker/rdagent.Dockerfile --build-context rdsrc=.lab/src/RD-Agent -t quantevo/rdagent:p02 .
FROM quantevo/sandbox:p02
USER root
RUN apt-get update && apt-get install -y --no-install-recommends git build-essential \
    && rm -rf /var/lib/apt/lists/*
COPY --from=rdsrc . /opt/RD-Agent
COPY agents/rdagent/constraints.txt /opt/constraints.txt
COPY agents/rdagent/adapt_templates.py /opt/adapt_templates.py
ENV SETUPTOOLS_SCM_PRETEND_VERSION_FOR_RDAGENT=0.0.0+g484776c SETUPTOOLS_SCM_PRETEND_VERSION=0.0.0+g484776c
COPY agents/rdagent/requirements-qlib-factor.txt /opt/req-rd.txt
RUN rm -rf /opt/RD-Agent/.git && python /opt/adapt_templates.py /opt/RD-Agent \
    && pip install -c /opt/constraints.txt -r /opt/req-rd.txt \
    && pip install --no-deps -e /opt/RD-Agent \
    && python -c "import rdagent.app.qlib_rd_loop.factor" 
COPY agents/rdagent/conda-shim.sh /usr/local/bin/conda
RUN chmod +x /usr/local/bin/conda && mkdir -p /work && chown agent:agent /work
USER agent
WORKDIR /work
