# Crop Sown Registry — Staff Portal UI image.
#
# Same steps as a local build. The image has no .app/ yet, so npm install clones
# staff-ui (deps.json) and applies overrides/. npm run build finds .app/ already
# present, skips the clone, applies overrides/ again, then builds Next.
#
#   docker build -f docker/staff-ui/Dockerfile \
#     -t openg2p/openg2p-cropsown-registry-staff-ui:local .

FROM node:20-alpine AS builder

RUN apk add --no-cache git bash

WORKDIR /open/cropsown-registry/ui/staff-ui

COPY ui/staff-ui/package.json ui/staff-ui/.npmrc ui/staff-ui/deps.json ./
COPY ui/staff-ui/scripts ./scripts
COPY ui/staff-ui/overrides ./overrides

ENV NEXT_TELEMETRY_DISABLED=1
RUN npm install
# The sample files of the bulk uploads (Import from file -> Download sample file,
# overrides/src/oan/sampleFiles.ts), served from /import-templates/. Copied after
# npm install has materialized .app/, before the build copies .app/public.
COPY import-templates/crop_planning_intake_import_template.csv ./.app/public/import-templates/
COPY import-templates/crop_cultivation_intake_import_template.csv ./.app/public/import-templates/
COPY import-templates/crop_sowing_intake_import_template.csv ./.app/public/import-templates/
COPY import-templates/crop_harvesting_intake_import_template.csv ./.app/public/import-templates/
RUN bash ./scripts/build-with-font-retry.sh npm run build \
 && mkdir -p /out \
 && cp -a .app/.next/standalone/. /out/ \
 && cp -a .app/public /out/public \
 && mkdir -p /out/.next \
 && cp -a .app/.next/static /out/.next/static

FROM node:20-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production
ENV PORT=3000
ENV HOSTNAME=0.0.0.0
ENV NEXT_TELEMETRY_DISABLED=1

RUN addgroup --system --gid 1001 nodejs \
    && adduser --system --uid 1001 nextjs

COPY --from=builder --chown=nextjs:nodejs /out ./

USER nextjs
EXPOSE 3000
CMD ["node", "server.js"]
