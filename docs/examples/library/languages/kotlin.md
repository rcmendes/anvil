---
name: kotlin
description: "My Kotlin rules: extends the shipped preset by id."
applies-to: [kotlin]
---

# Kotlin standards (mine)

Extends the shipped `kotlin` preset: same id replaces, new id adds, `off` disables.

### KT-05 Boolean mode flags are allowed in private functions
**Rule**: A public function takes no Boolean mode flag; a private one may.
**Why**: A private flag cannot leak into a published signature, and splitting it costs more than it saves.
**Severity**: judgement

### KT-12 Infix functions are left to the team
**Why**: The team never uses `infix`, so the rule only adds noise.
**Severity**: off

### ACME-01 Money is never a Double
**Rule**: Amounts of money use the `Money` type, never `Double` or `Float`.
**Why**: Rounding errors in invoices.
**Severity**: hard
**Source**: https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html
