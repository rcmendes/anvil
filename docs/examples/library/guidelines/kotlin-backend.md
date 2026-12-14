---
name: kotlin-backend
description: "How I build Kotlin backends: stack and conventions."
applies-to: [kotlin]
---

# Kotlin backend

## Use

- Spring with Modulith, Hibernate/JPA, Flyway for migrations, Postgres.
- Structured logging and tracing from the first endpoint.
- A sealed result type for expected domain failures.

## Avoid

- Throwing for a failure the caller is expected to handle.
- Persistence entities in the domain model.
