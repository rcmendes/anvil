---
name: typescript
description: "TypeScript standards: shipped rules for TypeScript code."
applies-to: [typescript]
extensions: [ts, tsx]
---

# TypeScript standards

Sources: the TypeScript Handbook and TSConfig reference on typescriptlang.org, and the typescript-eslint rule docs on typescript-eslint.io. TypeScript has no official style guide, so this preset is thin: it holds only what those pages say about code, and nothing the compiler's `strict` flags or typescript-eslint's `recommended` rules already enforce.
Drafted from official documentation; verification record in `docs/verification/standards-review/` in bedrock's repository. Not yet run on a real project; the owner reviews it before it ships.

### TS-01 Narrow with a guard, not an assertion
**Rule**: Narrow a value with a check or a type predicate instead of an `as` assertion to a narrower type.
**Why**: An assertion is erased at compile time and throws nothing when it is wrong, so the error surfaces later at runtime.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/no-unsafe-type-assertion/ ; https://www.typescriptlang.org/docs/handbook/2/everyday-types.html (Type Assertions)
**Example**: `const n = value as number` on a `number | string` becomes `if (typeof value === "number") { ... }`.

### TS-02 No non-null assertion
**Rule**: Do not use the postfix `!` operator; narrow the value with a check or use `?.` and `??`.
**Why**: `!` overrides the type checker and does not change runtime behaviour, so a wrong assumption fails silently.
**Severity**: hard
**Source**: https://typescript-eslint.io/rules/no-non-null-assertion/ ; https://www.typescriptlang.org/docs/handbook/2/everyday-types.html (Non-null Assertion Operator)
**Example**: `example.property!.includes("baz")` becomes `example.property?.includes("baz") ?? false`.

### TS-03 Switches over a union are exhaustive
**Rule**: A `switch` over a union of literal types or an enum handles every member, or ends in a `default` that assigns the value to `never`.
**Why**: When the union gains a member, an unhandled `switch` fails silently instead of at compile time.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/switch-exhaustiveness-check/ ; https://www.typescriptlang.org/docs/handbook/2/narrowing.html (Exhaustiveness checking)
**Example**: `default: { const _exhaustive: never = shape; return _exhaustive; }`

### TS-04 Indexed access may be undefined
**Rule**: Treat the result of indexing an array or an index-signature object as possibly `undefined`, and check it before use.
**Why**: Without that check the compiler types `arr[i]` as present even when the index is out of range.
**Severity**: judgement
**Source**: https://www.typescriptlang.org/tsconfig/ (noUncheckedIndexedAccess)
**Example**: `const first = items[0]; if (first === undefined) { ... }`

### TS-05 Overriding members say `override`
**Rule**: A class member that overrides a base-class member carries the `override` keyword.
**Why**: It keeps sub-classes in step with the base class: a renamed or removed base member turns into a compile error.
**Severity**: judgement
**Source**: https://www.typescriptlang.org/tsconfig/ (noImplicitOverride)

### TS-06 Every code path returns a value
**Rule**: A function that returns a value on one code path returns one on all of them.
**Why**: A path that falls off the end returns `undefined` without saying so.
**Severity**: hard
**Source**: https://www.typescriptlang.org/tsconfig/ (noImplicitReturns)

### TS-07 No switch fallthrough
**Rule**: Every non-empty `case` ends in `break`, `return` or `throw`.
**Why**: A forgotten `break` runs the next case's code, which is rarely intended.
**Severity**: hard
**Source**: https://www.typescriptlang.org/tsconfig/ (noFallthroughCasesInSwitch)

### TS-08 Type-only imports use `import type`
**Rule**: An import used only as a type is written `import type` (or an inline `type` specifier).
**Why**: It marks the import as existing only in the type system, so a transpiler can drop it without knowing the dependency's types.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/consistent-type-imports/
**Example**: `import type { Foo } from "./foo";`

### TS-09 Private members never reassigned are `readonly`
**Rule**: A `private` or `#` class member that is assigned only in the constructor is declared `readonly`.
**Why**: Only the class can change a private member, so `readonly` states that it never does and stops later accidental reassignment.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/prefer-readonly/

### TS-10 Prefer an `as const` object to an enum
**Rule**: When a set of named constants is all that is needed, use an object with `as const` and derive the type, not an `enum`.
**Why**: The Handbook says an enum may not be needed in modern TypeScript, and an object stays aligned with JavaScript itself.
**Severity**: judgement
**Source**: https://www.typescriptlang.org/docs/handbook/enums.html (Objects vs Enums)
**Example**: `const Direction = { Up: 0, Down: 1 } as const; type Direction = (typeof Direction)[keyof typeof Direction];`

### TS-11 Enum members are all strings or all numbers
**Rule**: An enum does not mix string and numeric members.
**Why**: The Handbook advises against it, and `Object.keys`, `Object.values` and `Object.entries` on a mixed enum return a confusing blend of names and values; typescript-eslint enables `no-mixed-enums` only in `strict-type-checked`, so the default lint sets do not catch it.
**Severity**: judgement
**Source**: https://www.typescriptlang.org/docs/handbook/enums.html (Heterogeneous enums) ; https://typescript-eslint.io/rules/no-mixed-enums/

### TS-12 Await a returned promise inside try/catch
**Rule**: In an `async` function, `return await` a promise that is returned inside a `try`, `catch` or `finally` block.
**Why**: A rejected promise that is returned without `await` skips the `catch` and reaches the caller instead.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/return-await/
**Example**: `try { return await load(); } catch (e) { ... }`

### TS-13 A type parameter appears at least twice in the signature
**Rule**: A generic type parameter that appears only once in a signature is replaced with its constraint, usually `unknown`.
**Why**: It relates no types, makes the signature harder to read, and can hide an unsafe assertion such as `JSON.parse(input) as T`.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/no-unnecessary-type-parameters/
**Example**: `function parse<T>(s: string): T` becomes `function parse(s: string): unknown`.

### TS-14 Fall back with `??`, not `||`
**Rule**: Use `??` or `??=` to supply a default for a value that may be `null` or `undefined`.
**Why**: `||` also falls back on `""`, `0` and `false`, which are often valid values.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/prefer-nullish-coalescing/

### TS-15 Conditions compare explicitly
**Rule**: Do not test a nullable number, string or object for truthiness; compare it to `null`, `undefined`, `0` or `""` as the case needs.
**Why**: Nullish values, `0`, `""` and `NaN` all fail a truthiness check, which hides bugs.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/strict-boolean-expressions/
**Example**: `if (num)` on `number | undefined` becomes `if (num != null)`.

### TS-16 `sort` takes a compare function on non-string arrays
**Rule**: Call `sort` and `toSorted` on an array of numbers or objects with a compare function.
**Why**: Without one, elements are sorted as strings by UTF-16 code unit, so `[1, 2, 10].sort()` puts 10 before 2.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/require-array-sort-compare/
**Example**: `values.sort((a, b) => a - b)`

### TS-17 Object shapes are interfaces until a type alias is needed
**Rule**: Declare an object shape with `interface`; use `type` when you need a union, a mapped type or another feature only `type` has.
**Why**: This is the Handbook's own heuristic, and an interface with `extends` can be cheaper for the compiler than an intersection of aliases.
**Severity**: judgement
**Source**: https://www.typescriptlang.org/docs/handbook/2/everyday-types.html (Differences Between Type Aliases and Interfaces) ; https://typescript-eslint.io/rules/consistent-type-definitions/

### TS-18 No code marked `@deprecated`
**Rule**: Do not call or reference an API whose JSDoc carries `@deprecated`; use the replacement it names.
**Why**: TypeScript only strikes such code through in the editor and reports no error, so the use goes unnoticed until the API is removed.
**Severity**: judgement
**Source**: https://typescript-eslint.io/rules/no-deprecated/
