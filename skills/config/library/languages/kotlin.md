---
name: kotlin
description: "Kotlin standards: shipped rules for Kotlin code."
applies-to: [kotlin]
extensions: [kt, kts]
---

# Kotlin standards

Sources: the Kotlin coding conventions and the Kotlin library authors' guidelines (API guidelines) on kotlinlang.org, plus the language docs for the features a rule relies on. Each rule names its page.

Drafted from official documentation; verification record in `docs/verification/standards-review/` in bedrock's repository. Not yet run on a real project; the owner reviews it before it ships.

### KT-01 Collections are declared with read-only types
**Rule**: A collection property or variable is declared as `List`, `Set`, `Map` or `Collection` and built with `listOf`, `setOf` or `mapOf`, not `arrayListOf` or `mutableListOf`, unless it is mutated.
**Why**: A read-only type tells the reader the contents do not change, and stops callers from changing them by accident.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Immutability)
**Example**: `val allowed = listOf("a", "b")`, not `val allowed = arrayListOf("a", "b")`.

### KT-02 Public signatures do not expose mutable collections or arrays
**Rule**: A public or internal function accepts and returns read-only collections; a mutable collection or an array crosses the boundary only as a defensive copy.
**Why**: A caller holding the same `MutableList` or array can change the owner's state behind its back.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/api-guidelines-predictability.html (Avoid exposing mutable state)
**Example**: `fun process(items: List<String>): List<String>`, not `fun process(items: MutableList<String>)`.

### KT-03 Default arguments replace overloads
**Rule**: A function with optional parameters declares default values instead of several overloads that forward to each other.
**Why**: One declaration states the defaults once; hand-written overloads drift apart.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Default parameter values)
**Example**: `fun foo(a: String = "a")`. Not for a published library, where adding a defaulted parameter to an existing function can still break binary compatibility.

### KT-04 Same-typed and Boolean arguments are named at the call site
**Rule**: A call passes arguments by name when the function takes several parameters of the same primitive type, or a `Boolean`, and the meaning is not obvious from context.
**Why**: `transfer(100, 20, true)` cannot be read or reviewed without opening the declaration.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Named arguments)

### KT-05 Functions do not take Boolean mode flags
**Rule**: A function that you declare does not take a `Boolean` that switches its behaviour; it is split into two named functions or takes an `enum` of modes.
**Why**: `doWork(true)` says nothing at the call site, and named arguments cannot be forced on callers.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/api-guidelines-readability.html (Avoid Boolean arguments)
**Example**: `map` and `mapNotNull`, not `map(notNull = true)`.

### KT-06 try, if and when are used as expressions when they produce a value
**Rule**: When a `try`, `if` or `when` decides one value to return or assign, it is written as an expression, not as branches that each `return` or assign.
**Why**: The expression form shows there is one result and removes the repeated `return` or assignment.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Expression form)
**Example**: `return if (x) foo() else bar()`, not `if (x) return foo() else return bar()`.

### KT-07 if for two outcomes, when for three or more
**Rule**: A two-way condition uses `if`; a `when` is used from three branches up.
**Why**: Each construct then signals its size, and a two-branch `when` is noise.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (if versus when)

### KT-08 A property is cheap, stable and does not throw
**Rule**: A getter or computed property is used only when the computation does not throw, is cheap (or cached) and returns the same result while the object state is unchanged; otherwise it is a function.
**Why**: Callers read a property as a field. An expensive or throwing property hides cost and failure behind that reading.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Functions vs properties)
**Example**: `val area get() = width * height` is fine; a getter that queries the database is a function.

### KT-09 Platform types are given an explicit Kotlin type
**Rule**: A public function or a package-level or class-level property whose value comes from a Java expression declares its Kotlin type explicitly, nullable or not.
**Why**: An inferred platform type (`T!`) skips null checks at compile time and fails with a `NullPointerException` at runtime.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Platform types); https://kotlinlang.org/docs/java-interop.html (Null-safety and platform types)
**Example**: `val name: String? = javaObject.name`, not `val name = javaObject.name`.

### KT-10 Shared and published modules declare visibility and types explicitly
**Rule**: In a library or a module other modules depend on, every public declaration states its visibility modifier, and every public function and property states its return or property type.
**Why**: An inferred type or default visibility lets an implementation change alter the public API without anyone noticing.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Coding conventions for libraries); https://kotlinlang.org/docs/api-guidelines-simplicity.html (Use explicit API mode)

### KT-11 Extension functions have the narrowest useful visibility
**Rule**: An extension function used in one file or class is `private`; extensions are not gathered in a file whose only purpose is to hold every extension of a class.
**Why**: Public extensions pollute autocompletion for every user of the type, and a dump file hides where behaviour lives.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Extension functions; Source file organization)

### KT-12 infix is for symmetric, non-mutating operations
**Rule**: A function is declared `infix` only when it works on two objects that play a similar role, and never when it mutates the receiver.
**Why**: `a foo b` reads as a symmetric relation; a mutating infix call hides a side effect in what looks like an expression.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Infix functions)
**Example**: `and`, `to` and `zip` qualify; `list add item` does not.

### KT-13 Scope functions are not nested
**Rule**: `let`, `run`, `with`, `apply` and `also` are not nested inside each other, and long chains of them are avoided.
**Why**: In nested scope functions it is easy to lose track of what `this` or `it` refers to.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/scope-functions.html

### KT-14 A lambda has at most one labeled return
**Rule**: A lambda does not use several labeled returns, and does not use a labeled return as its last statement.
**Why**: Several exits make the lambda hard to follow; a labeled return on the last statement is redundant.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Returns in a lambda)
**Example**: restructure to a single exit, or turn the lambda into an anonymous function.

### KT-15 A name tells whether the call mutates
**Rule**: A function that changes its receiver in place and one that returns a changed copy have different names, in the style of `sort` and `sorted`.
**Why**: A caller who cannot tell the two apart either loses the result or mutates a shared object.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coding-conventions.html (Choosing names)

### KT-16 Preconditions use require, state checks use check
**Rule**: A function validates its arguments with `require` and the state of the object with `check`, with a message that names the offending value unless the value is sensitive.
**Why**: The two functions throw `IllegalArgumentException` and `IllegalStateException`, so a failure says whether the caller or the object is at fault.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/api-guidelines-predictability.html (Validate inputs and state)
**Example**: `require(username.isNotBlank()) { "Username should not be blank" }`; a password value is not put in the message.

### KT-17 Expected absence is a null return, not a caught exception
**Rule**: A function whose result may legitimately be missing returns a nullable type, and callers check the condition first; a `try`/`catch` whose only purpose is to turn an expected exception into `null` is replaced by a check.
**Why**: Exceptions used as control flow are slow to read and hide real failures behind the same catch.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/api-guidelines-consistency.html (Choose the appropriate error handling mechanism)
**Example**: `if (queue.isNotEmpty()) queue.pop() else null`, not `try { queue.pop() } catch (e: NoSuchElementException) { null }`.

### KT-18 Coroutines start in a managed scope and runBlocking is a last resort
**Rule**: A coroutine is launched in a `CoroutineScope` that owns its lifecycle, and `runBlocking` appears only where suspending code must be called from non-suspending code.
**Why**: A coroutine with no owning scope is not cancelled with its parent, and `runBlocking` blocks the thread it runs on.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/coroutines-basics.html (Structured concurrency; runBlocking)

### KT-19 lateinit is for dependency injection and test setup only
**Rule**: `lateinit var` is used only where the value cannot be set in the constructor, such as framework injection or a test setup method; other properties are initialized where they are declared.
**Why**: Reading a `lateinit` property too early throws `UninitializedPropertyAccessException`, a failure the type system could have prevented.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/properties.html (lateinit properties)

### KT-20 Data classes hold no mutable collections or hidden mutable state
**Rule**: A `data class` does not take a `MutableList`, `MutableMap`, `MutableSet` or array in its primary constructor, and any state kept in its body is not expected to take part in equality.
**Why**: `copy()` is shallow, so the copy and the original share the same mutable object, and `equals`, `hashCode` and `toString` ignore state declared in the body.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/data-classes.html (Copying; Properties declared in the class body)

### KT-21 toString of a stateful type does not reveal sensitive data
**Rule**: A type that holds a secret, token or personal datum overrides `toString` to leave it out; a `data class` with such a property is not left with the generated `toString`.
**Why**: `toString` output is routinely written to logs, and the generated one prints every constructor property.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/api-guidelines-debuggability.html (Provide a toString method for stateful types); https://kotlinlang.org/docs/data-classes.html (Properties declared in the class body)

### KT-22 Durations use kotlin.time.Duration
**Rule**: A timeout, delay or interval is a `kotlin.time.Duration`, not an `Int` or `Long` whose unit is stated only in a name or a comment.
**Why**: A bare number can be read as seconds in one place and milliseconds in another, and nothing catches it.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/api-guidelines-simplicity.html (Reuse existing concepts); https://kotlinlang.org/docs/api-guidelines-readability.html (Use numeric types appropriately)
**Example**: `fun retryAfter(delay: Duration)`, not `fun retryAfter(delayMs: Long)`.

### KT-23 Published API is deprecated before it is removed
**Rule**: In a published library, a public declaration to be removed or changed incompatibly is first marked `@Deprecated` with a `message` and a `ReplaceWith`, and its level is raised over several releases.
**Why**: Removing it at once breaks every consumer's build with no migration path.
**Severity**: judgement
**Source**: https://kotlinlang.org/docs/api-guidelines-backward-compatibility.html (Evolve APIs pragmatically)
**Example**: `@Deprecated("Use newFun instead", ReplaceWith("newFun()"), level = DeprecationLevel.WARNING)`.
