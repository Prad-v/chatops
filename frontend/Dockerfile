# Multi-stage build for frontend
# Stage 1: Build the application
FROM node:18-alpine AS builder

WORKDIR /app

# Copy package files
COPY package.json package-lock.json* ./

# Install dependencies (this layer will be cached if package files don't change)
# Use npm install if package-lock.json doesn't exist, otherwise use npm ci for faster installs
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

# Copy source code
COPY . .

# Build the application
RUN npm run build

# Stage 2: Production image with Nginx
FROM nginx:alpine

# Copy built assets from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy config.js template (will be mounted as ConfigMap in K8s)
# This is a placeholder - actual config.js will be injected via ConfigMap
RUN echo 'window.APP_CONFIG = { API_BASE_URL: "", API_KEY: "test-api-key" };' > /usr/share/nginx/html/config.js

# Expose port
EXPOSE 80

# Start Nginx
CMD ["nginx", "-g", "daemon off;"]
