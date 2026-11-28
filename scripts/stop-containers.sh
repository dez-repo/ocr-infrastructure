#!/bin/sh
# Para os containers da stack antes do `docker compose up -d --build` do release.

CONTAINER_IDS=$(docker ps -q --filter "name=intelligent-machine")

if [ -n "$CONTAINER_IDS" ]; then
  docker stop $CONTAINER_IDS
else
  echo "No intelligent-machine container is running."
fi
