.PHONY: start stop train test validate logs

start:
	./scripts/dev_start.sh

stop:
	./scripts/dev_stop.sh

train:
	docker compose run --rm backend bash scripts/train_all_models.sh

test:
	docker compose run --rm backend pytest tests/ -v

validate:
	docker compose run --rm backend python scripts/validate_setup.py

logs:
	docker compose logs -f backend celery
