# Repository guide

This repository implements a single-instance simulated GPU task platform. The backend is under `core/app`, the Vue application is under `front/src`, and the Docker Compose stack is under `deploy`.

Use Python 3.12 with uv and Node.js 22 or newer. Run `make up` to start MySQL, API, and frontend, `make test` for backend and frontend tests, and `make lint` for Ruff and the frontend type-check/build.

Scheduling decisions belong in `app/scheduler`. GPU usage is derived from running tasks. Changes to scheduling must run `uv run pytest tests/unit/test_policy.py tests/integration` from `core`, with a MySQL test database available. The in-process scheduler lock assumes one backend process.

Python style and commit conventions are documented in `docs/spec/编码规范.md`.
