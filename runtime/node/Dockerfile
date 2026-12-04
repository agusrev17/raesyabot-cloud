FROM node:20-slim
RUN useradd -u 10001 -M -s /usr/sbin/nologin bot
ENV NODE_ENV=production HOME=/tmp npm_config_cache=/tmp/.npm
WORKDIR /app
USER 10001
