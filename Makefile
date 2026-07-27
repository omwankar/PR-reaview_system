.PHONY: typecheck test demo-m1

typecheck:
	cd backend && python -c "from models.findings import Finding; from core.workflow_engine import WorkflowEngine; print('ok')"

test:
	cd backend && pytest -q
	cd frontend && npm test -- --run

demo-m1: typecheck
