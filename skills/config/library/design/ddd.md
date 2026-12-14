---
name: ddd
description: "Domain-driven design rules: rich domain model, typed outcomes, the domain as its own model."
kind: pattern
applies-to: any
---

# ddd design profile

Run only on planted cases in Kotlin and TypeScript (see `docs/verification/standards-review/` in bedrock's repository). Rules on a rich domain model: behaviour and invariants live in the domain, expected outcomes are typed, and the domain is its own model. Where a rule overlaps a code-review smell (Primitive Obsession, Feature Envy), it asks for more than the smell does. Rules are judgement; none can be proved by an import check alone (the import checks are in the `hexagonal` profile). Sources are given only where the page was opened; the rest are design practice from Evans, *Domain-Driven Design*, which this file does not quote.

### DDD-01 Entities guard their own state
**Rule**: An entity or aggregate changes state only through its own methods, which refuse changes that break its invariants; it exposes no public setter or mutable field for state that has rules.
**Why**: If any caller can set a status or a total directly, the rules live in every caller and the first one that forgets breaks the model. This is stricter than Feature Envy, which only notices logic in the wrong place, not state left open to it.
**Severity**: judgement
**Example**: `order.status = SHIPPED` outside `Order` is a finding; `order.ship()` that rejects an unpaid order is the fix.
**In Kotlin**: `private set` and a method per transition, not a `var` with a public setter.
**In TypeScript**: private fields (`#state`) or a readonly interface plus methods.
**In Go**: unexported fields and exported methods on the type; the zero value should not be a valid half-built entity.
**In Rust**: private fields and `&mut self` methods; no `pub` field for state with rules.

### DDD-02 An aggregate is changed only through its root
**Rule**: Code outside an aggregate reaches its inner entities only through the aggregate root, and other aggregates are referred to by id, not by held object.
**Why**: One entry point is the only way the root can enforce rules that span its parts, and id references keep one transaction from reaching across many aggregates.
**Severity**: judgement
**Example**: `order.addLine(...)` is right; `order.lines.add(...)` or `orderLine.save()` from a service is a finding. A `customerId: CustomerId` field is right; a `customer: Customer` field on `Order` is a finding.

### DDD-03 A value object cannot exist in an invalid state
**Rule**: A business property (an id, an email, a name, an amount) is an immutable value type whose construction validates it, so an instance is always valid and the check is not repeated by callers.
**Why**: A type that wraps a string but accepts any string only renames the problem; the check must be in the one place the value is made. This goes past Primitive Obsession, which flags the bare primitive but not the unvalidated wrapper.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/inline-classes.html (Kotlin value classes wrap one value in a domain type)
**Example**: `Email.of(raw)` returns a valid `Email` or a typed failure (DDD-04); `Email(raw)` that accepts `"not an email"` is a finding.
**In Kotlin**: a `value class` with a private constructor and a factory that returns a sealed result.
**In TypeScript**: a branded type built through a Zod parse with a companion `from`/`of` constructor. Community pattern; the Handbook has no branded types.
**In Go**: a defined type with an unexported value and a `NewEmail(raw) (Email, error)` constructor. Community pattern.
**In Rust**: a newtype with a private field and `TryFrom<String>`. Community pattern.

### DDD-04 Expected business outcomes are typed results, not exceptions
**Rule**: A domain operation whose failure is a normal business outcome (insufficient stock, a rule violated, an item not found) returns a typed result that lists the outcomes; it does not throw, and the caller cannot ignore the failure case.
**Why**: Exceptions are invisible in the signature and the compiler does not check that callers handle them; a closed result type makes every outcome part of the contract. Exceptions stay for bugs and broken infrastructure.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/sealed-classes.html (a sealed type and an exhaustive `when`); https://doc.rust-lang.org/book/ch09-02-recoverable-errors-with-result.html (`Result` for recoverable errors); https://www.typescriptlang.org/docs/handbook/2/narrowing.html (discriminated unions and `never` exhaustiveness); https://go.dev/blog/errors-are-values (errors are ordinary values)
**Example**: `fun pay(): PayResult` with `Paid | AlreadyPaid | InsufficientFunds`, not `throw InsufficientFundsException`.
**In Kotlin**: a sealed interface of outcomes and an exhaustive `when` without `else`.
**In TypeScript**: a discriminated union on a `kind` field, with a `never` check in the default branch.
**In Go**: a returned `error` value that is a typed sentinel or error type the caller matches with `errors.Is`/`errors.As`; no `panic` for business outcomes. Where the outcomes are more than failure, return a result struct.
**In Rust**: `Result<T, E>` with an `enum` for `E`; no `unwrap` on a business outcome.

### DDD-05 The domain model is not the persistence or transfer model
**Rule**: The domain type, the persistence type and the transfer type are three separate types, and the mapping between them is written in the adapter; a domain type carries no storage or wire annotation and is not returned from an API or stored as a table row as it is.
**Why**: One type for all three means a column rename or an API change reshapes the domain, and the domain bends to what the database or client needs. The names follow the project's convention (`Task`, `TaskEntity`, `TaskDTO`).
**Severity**: judgement
**Example**: A `@Entity` class used as the business object, or a REST handler that serialises the domain type directly, is a finding. Import-level proof of the first half is in `HEX-01`.

### DDD-06 One repository per aggregate root, in domain terms
**Rule**: Persistence of aggregates goes through a repository per aggregate root that loads and saves the whole aggregate and speaks domain types; there is no repository for an inner entity or a table.
**Why**: Saving a part around its root skips the root's rules. A repository shaped like the tables leaks the storage layout into the domain.
**Severity**: judgement
**Example**: `OrderRepository.save(order)` is right; `OrderLineRepository.save(line)` is a finding.

### DDD-07 Code uses the project's glossary terms
**Rule**: Domain types, methods and variables use the terms in the project's `GLOSSARY.md`; a second name for a glossary concept, or a generic one (`Manager`, `Handler`, `Data`) for it, is a finding.
**Why**: Code and talk should use one language, or each change needs a translation and the two drift apart.
**Severity**: judgement
**Example**: The glossary says `Booking`; code calls it `Reservation` in one place and `Order` in another.
