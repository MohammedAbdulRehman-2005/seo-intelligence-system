# Production Deployment Guide

## Server Requirements
Machine Learning training dynamically stresses production clusters natively requiring structural memory bounds securely targeting baseline metrics.
- **CPU**: 2 vCPU minimum
- **RAM**: 4GB RAM minimum (required for Prophet/SARIMA forecasting matrices)
- **Disk**: 20GB SSD 
- **Software**: Docker and Docker Compose Plugin

## First-time Setup
1. Clone the repository natively securely resolving internal loops:
   ```bash
   git clone <repo-url> seo-intelligence
   cd seo-intelligence
   ```

2. Generate secure `.env` architectures:
   ```bash
   cp backend/.env.example .env
   nano .env # Set PostgreSQL secrets explicitly tracking explicit arrays!
   ```

3. Deploy securely dynamically evaluating container orchestration scripts mapping CI/CD workflows:
   ```bash
   chmod +x scripts/deploy.sh
   ./scripts/deploy.sh
   ```

## How to retrain models in production
Should data schema targets change requiring fresh model `.pkl` bounds dynamically identifying structural arrays intrinsically:
```bash
docker compose -f docker-compose.prod.yml run --rm backend bash scripts/train_all_models.sh
```
*Note: Depending on server load, training safely buffers taking 10-15 minutes structurally natively binding CPU queues cleanly.*

## How to update environment variables
1. Edit the root `.env` securely natively scaling standard configs.
2. Initialize Rolling Zero-Downtime deployments targeting seamless swaps:
   ```bash
   ./scripts/deploy.sh
   ```

## Backup strategy for `postgres_data`
Production data natively accumulates immense SEO artifacts dynamically capturing competitor architectures robustly demanding off-site tracking natively!

### Manual Backup
```bash
docker exec -t $(docker compose -f docker-compose.prod.yml ps -q db) pg_dumpall -c -U seo_user > backup_$(date +%Y-%m-%d).sql
```

### Restore from Backup
```bash
cat backup_YYYY-MM-DD.sql | docker exec -i $(docker compose -f docker-compose.prod.yml ps -q db) psql -U seo_user
```
*(Optionally schedule the backup script to run via generic Linux `crontab` pushing `.sql` dumps securely to remote buckets)*
