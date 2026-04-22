# ─────────────────────────────────────────────────────────────
# BulkBasket Frontend - Nginx Dockerfile
# Serves static HTML/CSS/JS via Nginx
# ─────────────────────────────────────────────────────────────

FROM nginx:1.27-alpine AS production

# Remove default nginx config
RUN rm /etc/nginx/conf.d/default.conf

# Copy our custom nginx config for the frontend SPA
COPY nginx.conf /etc/nginx/conf.d/frontend.conf

# Copy static frontend files
COPY . /usr/share/nginx/html/

# Set correct permissions
RUN chown -R nginx:nginx /usr/share/nginx/html \
    && chmod -R 755 /usr/share/nginx/html

EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -q --spider http://localhost/index.html || exit 1

CMD ["nginx", "-g", "daemon off;"]
