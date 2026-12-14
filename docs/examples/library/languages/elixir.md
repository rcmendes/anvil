---
name: elixir
description: "Elixir rules: a language with no shipped preset."
applies-to: [elixir]
extensions: [ex, exs]
---

# Elixir standards (mine)

Sources: the Elixir getting-started guide and library guidelines (https://hexdocs.pm/elixir/library-guidelines.html).

### EX-01 Expected failures return tagged tuples
**Rule**: A function that can fail in the normal course returns `{:ok, value}` or `{:error, reason}`; it raises only for programmer errors.
**Why**: Callers can match on the result, and a raise is kept for what nobody should handle.
**Severity**: judgement
**Source**: https://hexdocs.pm/elixir/library-guidelines.html#avoid-raising-exceptions-for-control-flow
