---
name: hexagonal
description: "Ports and adapters rules: dependencies point inward and the domain runs without its adapters."
kind: style
applies-to: any
---

# hexagonal design profile

Run only on planted cases in Kotlin and TypeScript (see `docs/verification/standards-review/` in bedrock's repository). Rules on ports and adapters: the domain and application sit inside, everything that talks to the outside goes through a port, and dependencies point inward. Source for the shape: Cockburn, "Hexagonal architecture" (https://alistair.cockburn.us/hexagonal-architecture/), which says the application should run without a UI or database behind adapters. A rule is `hard` only where it has a `**Check**:` line; the import or dependency check proves it.

The rules assume a layout with an inner part (domain, application, ports) and an outer part (adapters). Where the project names these differently, read the check with its names.

### HEX-01 The inside imports no framework or infrastructure
**Rule**: Domain and application code import no web framework, ORM, database driver, message-broker client, or HTTP client.
**Why**: The first such import ties the rules to a technology and makes them testable only with it running. The application should work without a UI or database.
**Severity**: hard
**Check**: No file in the domain or application package (or module or crate) imports a name from a framework, ORM, driver or client package. Run the import list for those folders and match it against the project's third-party packages. Standard-library and the project's own inner packages are allowed.
**Example**: `import jakarta.persistence.*`, `import org.springframework.web.*`, `import { PrismaClient } from "@prisma/client"`, or `use sqlx::...` in a domain file.
**In Kotlin**: a Gradle module per layer makes the check a dependency declaration (the domain module lists no framework dependency). ArchUnit or Konsist can check package imports; both are community tools.
**In TypeScript**: a lint rule on import paths (for example `eslint-plugin-boundaries` or `no-restricted-imports`) is a community pattern.
**In Go**: `go list -deps ./internal/domain/...` lists no driver or framework package.
**In Rust**: the domain crate's `Cargo.toml` lists no framework or driver crate in `[dependencies]`; the check is `cargo tree -p <domain-crate>`.

### HEX-02 Dependencies point inward
**Rule**: Adapter code depends on the application and domain; the application and domain never import an adapter package.
**Why**: If the inside imports the outside, swapping an adapter means changing the core, and the dependency arrow is no longer toward the domain.
**Severity**: hard
**Check**: No file in the domain, application or ports package imports from an adapter package (for example `adapters`, `infrastructure`, `web`, `persistence`). The same list as HEX-01, matched against the project's own adapter packages.
**Example**: A domain service that imports `PostgresOrderRepository`.

### HEX-03 Every outside conversation goes through a port
**Rule**: Whatever the application needs from the outside (storage, a clock, another service, a notification), or offers to it (a use case), is a port named by its purpose, owned by the inside, and not by the technology that serves it.
**Why**: A port is defined by the purpose of the conversation; adapters translate it to a technology. A port named for the technology is a client class in disguise.
**Severity**: judgement
**Source**: https://alistair.cockburn.us/hexagonal-architecture/
**Example**: `OrderRepository`, `PaymentGateway`, `Clock` are ports; `SqlOrderTable`, `StripeClient` used directly by a use case are findings.
**In Kotlin**: an interface in the application package, with the adapter class implementing it.
**In TypeScript**: an interface or a type in the application folder; the adapter `implements` it or satisfies it structurally.
**In Go**: the interface is declared in the package that uses it, the consumer, and the adapter returns its concrete type. This is the Go Code Review Comments rule on interfaces: https://go.dev/wiki/CodeReviewComments
**In Rust**: a trait in the domain or application crate or module, implemented in the adapter crate. Community pattern.

### HEX-04 Ports speak domain terms
**Rule**: A port's methods take and return domain types or the application's own command and result types, never a framework, ORM or wire type (a request object, a row, an entity, a DTO).
**Why**: A framework type in a port signature drags the framework into every caller of the port, even if the file imports look clean through an alias or a re-export.
**Severity**: judgement
**Example**: `fun find(id: OrderId): Order?` is right; `fun find(id: Long): OrderEntity` is a finding.

### HEX-05 Adapters translate and hold no business rules
**Rule**: An adapter maps between the outside format and the port's types and calls the port or the external system; a rule about the business (a price, a state transition, an eligibility check) lives in the domain or application, not in the adapter.
**Why**: A rule in a controller or a repository implementation is not reached by other adapters or by tests that run without the technology, and is duplicated when a second adapter appears.
**Severity**: judgement
**Example**: A REST controller that decides an order can be cancelled, or a repository that filters out items by a business condition, is a finding.

### HEX-06 Adapters do not import each other
**Rule**: One adapter package does not import another adapter package; a driving adapter reaches the system through an application port and a driven adapter is reached only through its port.
**Why**: An import between adapters is a hidden path that skips the application and makes one technology depend on another.
**Severity**: hard
**Check**: No file in an adapter package imports from a different adapter package (for example `web` importing `persistence`). The import list per adapter folder, matched against the other adapter folders.
**Example**: A web controller that calls a JPA repository class directly.

### HEX-07 Adapters are wired in one place
**Rule**: Adapters are created and given to the application in a single composition root (the entry point or a configuration module); the inside does not look them up, create them, or reach them through a global or a singleton.
**Why**: With one wiring point, an adapter is replaced by a test double or another technology by changing that point only, which is the reason for the ports.
**Severity**: judgement
**Example**: A use case that calls `Database.instance()` or constructs its own `HttpClient` is a finding; one that takes its ports as constructor parameters is right.
**In Kotlin**: constructor injection; the Spring configuration class or `main` is the composition root. Spring is a framework, not part of the language documentation.
**In TypeScript**: manual constructor injection in the entry file; a container library is optional.
**In Go**: constructors taking the interfaces they need, wired in `main`.
**In Rust**: generics or trait objects passed in at construction, wired in `main`. Community pattern.
