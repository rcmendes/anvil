---
name: go
description: "Go standards: shipped rules for Go code."
applies-to: [go]
extensions: [go]
---

# Go standards

Sources: Effective Go (https://go.dev/doc/effective_go), Go Code Review Comments (https://go.dev/wiki/CodeReviewComments), and the Go Blog posts cited per rule. What `gofmt`, `go vet` and the compiler enforce is left out.

Drafted from official documentation; verification record in `docs/verification/standards-review/` in bedrock's repository; not yet run on a real project or reviewed by the owner.

### GO-01 Every error is handled
**Rule**: An error result is checked and then handled or returned; it is never discarded with `_`.
**Why**: A discarded error lets the code carry on with a missing or invalid value and fail somewhere far from the cause.
**Severity**: hard
**Source**: https://go.dev/wiki/CodeReviewComments (Handle Errors); https://go.dev/doc/effective_go (Errors)
**Example**: `fi, _ := os.Stat(path); fi.IsDir()` panics when `path` does not exist.

### GO-02 Libraries return errors instead of panicking
**Rule**: Ordinary failures are returned as an `error`; `panic` is kept for impossible states and failed initialisation.
**Why**: A panic unwinds the whole goroutine and takes the caller's choice of how to react away from it.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Don't Panic); https://go.dev/doc/effective_go (Panic)

### GO-03 No in-band error values
**Rule**: A function reports failure or absence with an extra `error` or `ok` result, not with a sentinel such as `-1`, `""` or `nil`.
**Why**: Callers can use a sentinel by mistake without checking it, and the compiler cannot tell.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (In-Band Errors)

### GO-04 Error strings are lowercase and unpunctuated
**Rule**: An error message starts with a lowercase letter (unless a proper noun or acronym) and has no trailing punctuation.
**Why**: Errors are embedded in longer messages, where a capital or full stop reads wrongly. Log lines are exempt.
**Severity**: hard
**Source**: https://go.dev/wiki/CodeReviewComments (Error Strings)
**Example**: `fmt.Errorf("open config: %w", err)`, not `"Failed to open config."`.

### GO-05 Wrap with %w only when callers should inspect the cause, and inspect with errors.Is and errors.As
**Rule**: Add context with `fmt.Errorf("...: %w", err)` when the underlying error is meaningful to callers, and test errors with `errors.Is` and `errors.As`, not `==` or a type assertion.
**Why**: `==` and type assertions see only the outermost error, so they miss anything wrapped; `%v` keeps the text but hides the cause.
**Severity**: judgement
**Source**: https://go.dev/blog/go1.13-errors

### GO-06 Do not wrap errors that expose implementation details
**Rule**: An error from an internal dependency (a database driver, a private client) is not returned with `%w` across the package's public boundary.
**Why**: A wrapped error becomes part of the package's API, and callers start depending on it.
**Severity**: judgement
**Source**: https://go.dev/blog/go1.13-errors

### GO-07 Handle the error first and return early
**Rule**: The error branch returns (or continues or breaks) and the normal path stays unindented, with no `else` after a branch that ends in `return`.
**Why**: The success path reads straight down the page and each error is dealt with where it arises.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Indent Error Flow); https://go.dev/doc/effective_go (If)

### GO-08 The context is the first parameter and is not stored in a struct
**Rule**: A function that takes a `context.Context` takes it as its first parameter, usually named `ctx`, and no struct holds one in a field.
**Why**: A context belongs to one call; a stored one outlives it and carries the wrong cancellation and deadline.
**Severity**: hard
**Source**: https://go.dev/wiki/CodeReviewComments (Contexts); https://go.dev/blog/context

### GO-09 Every goroutine has a clear way to stop
**Rule**: Code that starts a goroutine makes clear when and how it exits, through a cancellation signal (a context or a done channel) or a bounded amount of work.
**Why**: Goroutines are not garbage collected; a blocked one leaks memory, and in-flight work can cause panics or data races.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Goroutine Lifetimes); https://go.dev/blog/pipelines
**Example**: A send on a channel is a `select` that also watches `ctx.Done()`, so the sender can give up when the receiver stops.

### GO-10 Only the sender closes a channel, after every send is done
**Rule**: A channel is closed by the code that sends on it, and only once all senders have finished (for example after a `sync.WaitGroup` wait); a receiver never closes it.
**Why**: Sending on a closed channel panics.
**Severity**: judgement
**Source**: https://go.dev/blog/pipelines

### GO-11 Prefer synchronous functions
**Rule**: A function returns its result directly instead of starting a goroutine and delivering the result later, unless concurrency is its purpose.
**Why**: A caller can add concurrency to a synchronous function easily; removing it from an asynchronous one is hard.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Synchronous Functions)

### GO-12 Interfaces belong to the consumer and are not made for mocking
**Rule**: An interface is declared in the package that uses it, not the one that implements it; a constructor returns the concrete type; and no interface exists before a real second use.
**Why**: Interfaces defined up front in the implementing package force every later change through them, and mock-only interfaces test the mock.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Interfaces)

### GO-13 Exported names have a doc comment in full sentences
**Rule**: Every exported top-level name has a doc comment placed directly above it, written as sentences that begin with the name.
**Why**: `go doc` and godoc build the package documentation from these comments.
**Severity**: hard
**Source**: https://go.dev/wiki/CodeReviewComments (Doc Comments, Comment Sentences); https://go.dev/doc/effective_go (Commentary)
**Example**: `// Client talks to the billing service.` above `type Client`.

### GO-14 Package names are short and the identifiers inside them do not repeat them
**Rule**: A package has a short, lowercase, single-word name (not `util` or `common`), and its exported names omit the package name.
**Why**: Callers always write `pkg.Name`, so `chubby.File` reads better than `chubby.ChubbyFile`, and a vague package name says nothing about its contents.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Package Names); https://go.dev/doc/effective_go (Package names)

### GO-15 Getters do not start with Get
**Rule**: A method that returns a field is named for the field (`Owner()`), and only the setter has a prefix (`SetOwner()`).
**Why**: The capitalised name already tells it apart from the unexported field, and a `Get` prefix is noise.
**Severity**: judgement
**Source**: https://go.dev/doc/effective_go (Getters)

### GO-16 Names use MixedCaps, with initialisms kept in one case
**Rule**: Multiword names use `MixedCaps` or `mixedCaps`, never underscores or `ALL_CAPS` constants, and an initialism keeps one case (`ServeHTTP`, `appID`).
**Why**: It is the convention every Go reader expects, and mixed casing in acronyms makes names hard to scan.
**Severity**: hard
**Source**: https://go.dev/wiki/CodeReviewComments (Mixed Caps, Initialisms); https://go.dev/doc/effective_go (MixedCaps)
**Example**: an unexported constant is `maxLength`, not `MAX_LENGTH`. Generated protocol buffer code is exempt.

### GO-17 Receiver names are short and consistent
**Rule**: A receiver has a short name taken from its type (`c` for `Client`), the same on every method of the type, and is never `this`, `self` or `me`.
**Why**: A consistent short name keeps method bodies readable; a mixed one makes readers check whether it is the same value.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Receiver Names)

### GO-18 Receiver kinds are not mixed on one type
**Rule**: A type uses pointer receivers (the default) on all its methods, or value receivers on all of them (small immutable types, maps, funcs, channels); a type that mutates or holds a mutex uses pointer receivers.
**Why**: Mixed kinds make it unclear whether a method can change the value, and a method set that differs between `T` and `*T` surprises callers.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Receiver Type); https://go.dev/doc/effective_go (Pointers vs. Values)

### GO-19 Empty slices are declared as nil
**Rule**: A slice that starts empty is declared `var t []string`, not `t := []string{}`, unless a non-nil empty value matters (for example JSON `[]` instead of `null`).
**Why**: A nil slice works with `len`, `range` and `append`, and the two forms are rarely different to callers.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Declaring Empty Slices)

### GO-20 Named results and naked returns only where they help
**Rule**: Results are named only when the names clarify the signature or a deferred closure must set them, and a bare `return` appears only in short functions.
**Why**: Unneeded names clutter godoc, and in a long function a bare return hides what is returned.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Named Result Parameters, Naked Returns)

### GO-21 Types are usable at their zero value
**Rule**: A type is designed so that `var x T` is ready to use, without a constructor, wherever that is reasonable.
**Why**: Callers can embed or declare the type directly, as with `sync.Mutex` and `bytes.Buffer`, and the property carries over to structs built from such types.
**Severity**: judgement
**Source**: https://go.dev/doc/effective_go (Allocation with new)

### GO-22 No dot imports; blank imports only in main and tests
**Rule**: No file uses `import .`, and `import _` appears only in a `main` package or a test that needs the side effect.
**Why**: A dot import hides where a name comes from, and a blank import in a library makes hidden behaviour part of it.
**Severity**: hard
**Source**: https://go.dev/wiki/CodeReviewComments (Import Dot, Import Blank)
**Example**: the one accepted dot import is a test that would otherwise create a circular dependency.

### GO-23 Keys and secrets come from crypto/rand
**Rule**: Anything used as a key, token or other secret is generated with `crypto/rand`, never `math/rand`.
**Why**: `math/rand` has too little entropy for secrets, so the values can be guessed.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Crypto Rand)

### GO-24 Test failures say what was called, what came back and what was expected
**Rule**: A failing test message names the function and its input, then the actual and expected results in `got != want` order.
**Why**: The failure alone should say what went wrong without reading the test.
**Severity**: judgement
**Source**: https://go.dev/wiki/CodeReviewComments (Useful Test Failures)
**Example**: `t.Errorf("Foo(%q) = %d, want %d", in, got, want)`
