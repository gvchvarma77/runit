.PHONY: up down test logs health crash

up:
	docker compose up -d --build --wait
	@echo "up: http://localhost:8080/healthz"

down:
	docker compose down

test:
	python3 -m unittest discover -s tests -v

logs:
	docker compose logs -f web

health:
	@curl -fsS localhost:8080/healthz && echo
	@docker compose ps

crash:
	-curl -s localhost:8080/crash
	@sleep 8
	docker compose ps
