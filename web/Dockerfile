# Front-end estático (Bootstrap + JS puro, sem build step) servido por nginx.
FROM nginx:1.27-alpine

RUN apk add --no-cache curl

ENV API_BASE_URL=http://localhost:3300

COPY . /usr/share/nginx/html
COPY docker-entrypoint.sh /docker-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh

HEALTHCHECK --interval=15s --timeout=30s --retries=10 \
    CMD curl --silent --fail http://localhost/ || exit 1

EXPOSE 80

ENTRYPOINT ["/docker-entrypoint.sh"]
CMD ["nginx", "-g", "daemon off;"]
