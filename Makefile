.PHONY: frontend dist clean test

frontend:
	cd streamlit_elements_fluence/frontend && npm ci && npm run build

test:
	.venv/bin/pytest tests/ -q

dist: frontend test
	.venv/bin/python -m build

clean:
	rm -rf dist build streamlit_elements_fluence/frontend/build *.egg-info
