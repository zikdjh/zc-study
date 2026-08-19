# Repository Guidelines

## Project Structure & Module Organization

This repository contains the Spring Boot Web backend, an independent FastAPI Local backend, and four frontend variants. Web backend source is under `back/src/main/java`; Local backend source is under `back-local/app`, with SQLite migrations in `back-local/app/infrastructure/persistence/migrations`. The active Local UI is `front-react-local` (React, Vite, TDesign); its resource library is under `src/features/resources/` and manages generated/imported documents, images, and videos. `front-nuxt-local` is retained but not the current Local delivery target. Project notes live in `docs/`; frontend assets live in `public/` or `src/assets/`.

Local backend code follows `domain` → `application` → `infrastructure` → `api` boundaries. Keep AgentScope workflows in `back-local/app/agents`; agents must use application ports instead of opening SQLite, Zvec, DiskCache, or files directly.

## Backend Package Layout

Use the current boundaries when adding backend code:

- `com.back.shared`: shared errors, enums, utilities, and API wrappers.
- `com.back.config`: Spring configuration, properties, and startup verifiers.
- `com.back.interfaces`: HTTP controllers and admin request/response DTOs.
- `com.back.search`: search domain models/ports, application services, persistence, and providers.
- `com.back.storage`: storage ports/models and RustFS infrastructure.

Keep framework adapters in `infrastructure`, orchestration in `application`, and reusable contracts in `domain`. Do not reintroduce `gateway`, `spi`, or top-level `dto` packages.

## Build, Test, and Development Commands

Run commands from the module directory:

- `cd back; .\mvnw.cmd test` compiles Java 21 code and runs the JUnit suite.
- `cd back; .\mvnw.cmd spring-boot:run` starts the backend with the active Spring profile.
- `cd back-local; uv sync` installs the Local Python environment from `pyproject.toml`.
- `cd back-local; uv run python -m compileall -q app` performs the current Local backend syntax build check.
- `cd front-nuxt; npm install; npm run dev` serves Nuxt on port 3000. Use `npm run build` for production or `npm run generate` for static output.
- `cd front-react; npm install; npm run dev` starts Vite; `npm run build` type-checks then builds; `npm run lint` runs oxlint. Use the same commands in the `*-local` counterpart.

## Coding Style & Naming Conventions

Use 4-space indentation in Java and Python, and 2-space indentation in TypeScript/Vue/React, matching nearby code. Use PascalCase for Java classes, Python classes, and React components; use camelCase for Java/TypeScript members and snake_case for Python members. Prefer typed DTOs and existing domain-port/application/infrastructure boundaries. React uses oxlint; Python tooling is Ruff, mypy, and pytest.

## Testing Guidelines

Tests use JUnit 5 with Spring Boot support and Mockito. Name unit tests `*Test.java` and place them under the matching production package. Run `cd back; .\mvnw.cmd test`; no coverage threshold is configured. Frontend changes should pass the relevant production build and React lint when applicable.

Local backend tests belong in `back-local/tests` and use pytest. Until the dedicated test branch begins, Local backend changes must at least pass `uv run python -m compileall -q app`; do not claim runtime ORM or API verification when dependencies or services were not exercised.

## Commit & Pull Request Guidelines

Follow the history's Conventional Commit style: `feat(m1): ...`, `fix(storage): ...`, `docs(web): ...`, or `merge: ...`. Keep subjects scoped to one concern. PRs should describe behavior and affected modules, link the issue/task, list verification commands, and include screenshots or API examples for UI/endpoint changes. Call out migrations and required environment variables.

## Security & Configuration Tips

Do not commit secrets or local overrides. Web credentials use ignored `.env*` and `application-local.yaml` files; Local FastAPI credentials must remain in ignored environment or Local configuration files until its encrypted configuration store is implemented. Review Web Flyway migrations before changing schema-backed Web search configuration. Search providers are fixed to AnySearch, Tavily, Exa, Querit, Firecrawl, Doubao, and local SearXNG (`http://localhost:8180`); SearXNG is keyless, and provider credentials must never appear in source or documentation.
