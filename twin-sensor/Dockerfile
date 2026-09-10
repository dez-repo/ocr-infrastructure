# Start with a base image
FROM node:24.19.0-slim

# Set the working directory inside the container
WORKDIR /home

# Copy the source code into the container
COPY package-lock.json /home
COPY package.json /home

COPY ./app /home/app

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
# Build the Node application
RUN npm install --omit=dev

# Switch to non-root user
USER node

HEALTHCHECK --interval=5s --timeout=60s --retries=5 CMD curl --silent --fail http://localhost:3001/v1 || exit 1

# Expose the port the app runs on
EXPOSE 3001

# Set the entry point for the container
CMD ["node", "app/index.js"]
