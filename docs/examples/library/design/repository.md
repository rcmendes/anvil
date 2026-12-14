---
name: repository
description: "Repository pattern: persistence behind an interface owned by the domain."
kind: pattern
applies-to: [kotlin, typescript]
---

# repository design profile

### REPO-01 The domain owns the repository interface
**Rule**: A repository interface lives with the domain and speaks domain types; its implementation lives in an adapter.
**Why**: The domain can then be tested without a database.
**Severity**: judgement
**Source**: https://martinfowler.com/eaaCatalog/repository.html
