---
name: clean-architecture
description: "Layered style: entities, use cases, interface adapters, frameworks."
kind: style
applies-to: any
---

# clean-architecture design profile

Source for the shape: Martin, "The Clean Architecture" (https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html).

### CLN-01 Source code dependencies point inward
**Rule**: Entities and use cases never import from interface adapters or frameworks.
**Why**: The inner rules must outlive the framework around them.
**Severity**: hard
**Check**: No file in the entities or use-case package imports from an adapter or framework package.
**Source**: https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html
