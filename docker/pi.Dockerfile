# Pi coding agent on top of the research sandbox. The container joins only the
# internal network, so the one reachable host is the budget gateway. It holds no real key.
FROM node:22-bookworm-slim AS node
FROM quantevo/sandbox:p02
USER root
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.10.0 \
    && ln -sf /usr/local/lib/node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js /usr/local/bin/pi \
    && chmod +x /usr/local/bin/pi
USER agent
ENV PI_OFFLINE=1 PI_SKIP_VERSION_CHECK=1
WORKDIR /workspace
