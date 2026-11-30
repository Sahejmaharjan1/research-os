FROM node:20-alpine AS base

RUN corepack enable && corepack prepare pnpm@10.28.0 --activate

WORKDIR /repo


FROM base AS dependencies

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
COPY packages/shared-types/package.json packages/shared-types/
RUN --mount=type=cache,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile --filter @researchos/web...


FROM dependencies AS build

ARG NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_BASE_URL=$NEXT_PUBLIC_API_BASE_URL \
    NEXT_TELEMETRY_DISABLED=1

COPY packages/shared-types packages/shared-types
COPY apps/web apps/web
RUN pnpm --filter @researchos/web build


FROM node:20-alpine AS runtime

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

RUN addgroup -S -g 10001 researchos \
    && adduser -S -u 10001 -G researchos researchos

WORKDIR /repo

COPY --from=build --chown=researchos:researchos /repo/apps/web/.next/standalone ./
COPY --from=build --chown=researchos:researchos /repo/apps/web/.next/static ./apps/web/.next/static

USER researchos

EXPOSE 3000

CMD ["node", "apps/web/server.js"]
