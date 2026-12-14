FROM python:3.12-slim AS python-base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 REFLEX_CHECK_LATEST_VERSION=false
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY inventory_app inventory_app
COPY assets assets
COPY alembic alembic
COPY alembic.ini rxconfig.py ./

FROM oven/bun:1.4.5 AS bun

FROM python-base AS frontend
COPY --from=bun /usr/local/bin/bun /usr/local/bin/bun
ARG PUBLIC_ORIGIN
ENV REFLEX_BUN_PATH=/usr/local/bin/bun REFLEX_BACKEND_PATH=/api
RUN test -n "$PUBLIC_ORIGIN" &&     REFLEX_API_URL="$PUBLIC_ORIGIN" REFLEX_DEPLOY_URL="$PUBLIC_ORIGIN"     reflex export --env prod --frontend-only --no-zip

FROM caddy:2.11-alpine AS proxy
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=frontend /app/.web/build/client /srv

FROM python-base AS backend
COPY uploaded_files uploaded_files
RUN useradd --create-home --uid 10001 kickvault && chown -R kickvault:kickvault /app
USER kickvault
EXPOSE 8000
CMD ["reflex", "run", "--env", "prod", "--backend-only", "--backend-host", "0.0.0.0"]
