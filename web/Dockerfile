# Front-end estático (Bootstrap + JS puro, sem build step) servido por nginx.
FROM nginx:1.27-alpine

RUN apk add --no-cache curl

ENV API_BASE_URL=http://localhost:3300
ENV TWIN_DASHBOARD_URL=http://localhost:8501

COPY . /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY docker-entrypoint.sh /docker-entrypoint.sh
# Arquivos de infraestrutura não devem ser servidos como estáticos.
RUN chmod +x /docker-entrypoint.sh \
    && rm /usr/share/nginx/html/nginx.conf /usr/share/nginx/html/docker-entrypoint.sh

HEALTHCHECK --interval=15s --timeout=30s --retries=10 \
    CMD curl --silent --fail http://localhost/ || exit 1

EXPOSE 80

ENTRYPOINT ["/docker-entrypoint.sh"]
CMD ["nginx", "-g", "daemon off;"]
