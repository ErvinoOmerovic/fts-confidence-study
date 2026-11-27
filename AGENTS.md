# AGENTS.md

## General 

- For backend Python tasks, always use uv.
- For npm & frontend tasks always go into `frontend/` directory first before using npm commands.
- Use mantine components when ever possible for the ui

## Task Completion Requirements
- For backend-changes run `uv run ruff check` and `uv run ruff check --fix`. Also make sure all tests pass so run `uv run pytest`. Also use `uv run mypy src tests`. Check if all are passing before considering a task complete.
- For frontend-changes run `npm run typecheck`and `npm run lint`. Also make sure all tests pass so run `npm run test`. Check if all are passing before considering a task complete.

## Maintainability
Long term maintainability is a core priority. If you add new functionality, first check if there is shared logic that can be extracted to a separate module. Duplicate logic across multiple files is a code smell and should be avoided. Don't be afraid to change existing code. Don't take shortcuts by just adding local logic to solve a problem.


## Package Roles
- backend/src/api: FastAPI Server. All necessary files which are just necessary for the API should be kept here.
- backend/tests: All tests for the backend should be located here in a sensible structure.
- frontend/src: All frontend code should be put here.
