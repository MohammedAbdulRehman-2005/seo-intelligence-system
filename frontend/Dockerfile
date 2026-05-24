# Build Stage
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies leveraging layer caching
COPY package.json package-lock.json ./
RUN npm ci

# Copy full application code natively
COPY . .

# Build the react production payload mappings outputting to /app/dist
RUN npm run build

# Production Serving Stage
FROM nginx:alpine

# Remove default nginx static assets providing cleanly flushed scopes
RUN rm -rf /usr/share/nginx/html/*

# Copy built React files mapping into standard hosting index directory natively
COPY --from=builder /app/dist /usr/share/nginx/html

# Map custom Nginx configuration dynamically configuring proxy routes against Backend
# And handling standard SPA try_files overrides cleanly routing endpoints to index.html
RUN echo 'server { \
    listen 80; \
    server_name localhost; \
    root /usr/share/nginx/html; \
    index index.html; \
    \
    # Route SPA requests properly redirecting dynamically to React router \
    location / { \
    try_files $uri $uri/ /index.html; \
    } \
    \
    # Proxy /api securely pointing out into docker network maps \
    location /api/ { \
    proxy_pass http://backend:8000; \
    proxy_set_header Host $host; \
    proxy_set_header X-Real-IP $remote_addr; \
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for; \
    } \
    }' > /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
