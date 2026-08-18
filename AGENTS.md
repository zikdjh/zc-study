# Repository Guidelines

## Project Structure & Module Organization

This repository contains a Spring Boot backend and four frontend variants. Backend source is under `back/src/main/java`, Flyway migrations under `back/src/main/resources/db/migration`, and JUnit tests under `back/src/test/java`. The primary UI is `front-nuxt` (Nuxt 4, Vue, Pinia, TDesign); `front-nuxt-local` is the local variant. `front-react` and `front-react-local` are Vite/React variants. Project notes live in `docs/`; frontend assets live in `public/` or `src/assets/`.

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
- `cd front-nuxt; npm install; npm run dev` serves Nuxt on port 3000. Use `npm run build` for production or `npm run generate` for static output.
- `cd front-react; npm install; npm run dev` starts Vite; `npm run build` type-checks then builds; `npm run lint` runs oxlint. Use the same commands in the `*-local` counterpart.

## Coding Style & Naming Conventions

Use 4-space indentation in Java and 2-space indentation in TypeScript/Vue/React, matching nearby code. Use PascalCase for Java classes and camelCase for members. Name Vue pages by route (`app/pages/admin/...`) and composables with `useXxx`. Prefer typed DTOs and the existing domain-port/application/infrastructure boundaries. React uses oxlint; Nuxt has no lint script, so preserve existing formatting and types.

## Testing Guidelines

Tests use JUnit 5 with Spring Boot support and Mockito. Name unit tests `*Test.java` and place them under the matching production package. Run `cd back; .\mvnw.cmd test`; no coverage threshold is configured. Frontend changes should pass the relevant production build and React lint when applicable.

## Commit & Pull Request Guidelines

Follow the history's Conventional Commit style: `feat(m1): ...`, `fix(storage): ...`, `docs(web): ...`, or `merge: ...`. Keep subjects scoped to one concern. PRs should describe behavior and affected modules, link the issue/task, list verification commands, and include screenshots or API examples for UI/endpoint changes. Call out migrations and required environment variables.

## Security & Configuration Tips

Do not commit secrets or local overrides. Use ignored `.env*` and `application-local.yaml` files for credentials. Review Flyway migrations before changing schema-backed search configuration. Search providers are fixed to AnySearch, Tavily, Exa, Querit, Firecrawl, Doubao, and local SearXNG (`http://localhost:8180`); manage encrypted multi-key records through `/admin/search`, while SearXNG is keyless, and never add provider credentials to source files.
