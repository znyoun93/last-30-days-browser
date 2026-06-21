.PHONY: dev backend frontend test submodule

submodule:
	git submodule update --init --recursive

backend:
	cd backend && uv run uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

dev: submodule
	$(MAKE) -j2 backend frontend

test:
	cd backend && uv run pytest -q
	cd frontend && npm test -- --run
