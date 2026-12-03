# syntax=docker/dockerfile:1
# Construir desde apps/web:  docker build -t avonitor-web apps/web
# Vite fija las variables VITE_* al compilar, así que se pasan como argumentos de build.
# Con VITE_API_URL vacío la web llama a /api/v1 en su mismo origen y nginx lo reenvía a la API.

FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .
ARG VITE_API_URL=""
ARG VITE_USE_MOCKS=false
ENV VITE_API_URL=$VITE_API_URL VITE_USE_MOCKS=$VITE_USE_MOCKS
RUN npm run build

FROM nginxinc/nginx-unprivileged:1.27-alpine
# Los servidores del CIAI corren el contenedor con un usuario y grupo cualquiera (no root, ni
# siquiera el grupo 0). La imagen solo deja escribir al usuario nginx o al grupo root, y el
# entrypoint escribe la configuración en conf.d al arrancar: sin esto nginx queda con la de
# fábrica (sin /healthz, sin CSP ni proxy a /api). Se abren como /tmp (escritura con bit sticky).
USER root
RUN rm -f /etc/nginx/conf.d/default.conf \
    && chmod 1777 /etc/nginx/conf.d /var/cache/nginx
USER nginx
# La imagen procesa /etc/nginx/templates/*.template con envsubst al arrancar. El filtro evita
# que reemplace otras variables del entorno. PORT es el puerto de la ficha del servidor.
# NGINX_LOCAL_RESOLVERS lo calcula la imagen de nginx desde /etc/resolv.conf.
ENV API_UPSTREAM=api:8000 PORT=8080 NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1 \
    NGINX_ENVSUBST_FILTER="^(API_UPSTREAM|PORT|NGINX_LOCAL_RESOLVERS)$"
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY security-headers.conf /etc/nginx/security-headers.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -q -O /dev/null "http://127.0.0.1:${PORT}/health" || exit 1
