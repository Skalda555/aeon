FROM node:24-trixie-slim AS build
WORKDIR /app/apps/dashboard
ENV NEXT_TELEMETRY_DISABLED=1
COPY apps/dashboard/package.json apps/dashboard/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/dashboard/ ./
COPY harness-adapter/harnesses.json harness-adapter/gateways.json /app/harness-adapter/
COPY scripts/validate-config.js /app/scripts/
RUN AEON_DASHBOARD_STANDALONE=1 npm run build

FROM node:24-trixie-slim AS runtime
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates gh git \
    && rm -rf /var/lib/apt/lists/* \
    && install -d -o node -g node -m 0700 /var/lib/aeon /var/lib/aeon/home
WORKDIR /app/apps/dashboard
COPY --from=build /app/apps/dashboard/.next/standalone /app
COPY --from=build /app/apps/dashboard/.next/static ./.next/static
COPY --from=build /app/apps/dashboard/public ./public
COPY deploy/synology/start-dashboard.sh /usr/local/bin/start-dashboard
RUN install -d -o node -g node .next/cache
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=3000 \
    HOME=/var/lib/aeon/home \
    AEON_REPO_ROOT=/var/lib/aeon/repo
USER node
EXPOSE 3000
ENTRYPOINT ["/bin/sh", "/usr/local/bin/start-dashboard"]
