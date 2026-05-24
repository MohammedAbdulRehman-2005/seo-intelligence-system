#!/bin/bash

echo "Stopping SEO Intelligence System..."

# Stop and remove containers, networks, but preserve volumes (no -v)
docker compose down

echo "✅ System stopped gracefully."
echo "   Database volumes with seeded data and collected trends remain preserved."
