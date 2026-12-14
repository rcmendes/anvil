---
name: rust
description: "Rust standards: shipped rules for Rust code."
applies-to: [rust]
extensions: [rs]
---

# Rust standards

Sources: the Rust API Guidelines (https://rust-lang.github.io/api-guidelines/), the Clippy lint index and lint groups (https://clippy.rust-lang.org/master/index.html, https://doc.rust-lang.org/clippy/lints.html) and The Rust Programming Language book. Only lints outside Clippy's default set are used (pedantic and restriction); rustfmt and the compiler's warnings are not repeated here.
Drafted from official documentation; verification record in `docs/verification/standards-review/` in bedrock's repository. It has run on planted cases and on one real repository (Orbit); the real-repo findings are marked agent-judged there. In this preset, "public" means public to downstream Rust crates, not merely `pub` inside an application. Rules about public items apply to a published library crate, to a workspace library crate that other crates depend on, and to the lib target of a mixed bin/lib package when the package is published or another crate depends on that target. They do not apply to binary-only targets or to an internal `lib.rs` used only to share code with the package's own binaries and tests. Where downstream consumption is unclear, say so instead of reporting a public-API finding.

### RS-01 Newtypes separate values that mean different things
**Rule**: A value with its own meaning (an id, an amount in a unit, a validated string) is wrapped in a newtype instead of passed as a bare `u64`, `f64` or `String`.
**Why**: Two values of the same primitive type can be swapped without the compiler noticing; a newtype makes the swap a type error.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/type-safety.html#c-newtype
**Example**: `struct Miles(f64); struct Kilometers(f64);` so `are_we_there_yet(Kilometers(5.0))` does not compile.

### RS-02 Arguments say what they mean through types, not `bool` or `Option`
**Rule**: A function does not take several `bool` flags or a bare `Option` to select behaviour; it takes an enum or struct that names the choice.
**Why**: A call like `Widget::new(true, false)` cannot be read without the signature, and a named type is easy to extend later.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/type-safety.html#c-custom-type, https://clippy.rust-lang.org/master/index.html (`fn_params_excessive_bools`, pedantic)
**Example**: `Widget::new(Small, Round)` instead of `Widget::new(true, false)`.

### RS-03 Complex values are built with a builder
**Rule**: A type that needs many inputs, optional settings or variants is constructed through a separate builder whose constructor takes only the required data, not through a constructor with a long argument list.
**Why**: Long positional argument lists are easy to get wrong and hard to extend without breaking callers.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/type-safety.html#c-builder
**Example**: `Command::new("/bin/cat").arg("file.txt").spawn()`.

### RS-04 Invalid values cannot be constructed
**Rule**: A type whose values must satisfy an invariant keeps its fields private and validates in its constructor (or uses a type that makes the invalid value unrepresentable), so functions that take it do not re-check.
**Why**: Validating once at the boundary catches misuse early instead of letting bad data travel through the code.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/dependability.html#c-validate, https://doc.rust-lang.org/book/ch09-03-to-panic-or-not-to-panic.html (the `Guess` example)

### RS-05 Public error types implement `std::error::Error`
**Rule**: Every error type returned in the `Err` position of a public function implements `std::error::Error`, and is `Send` and `Sync` unless it holds something that cannot be.
**Why**: Error-handling libraries and `source()` chains only work with `Error`, and `Send + Sync` is needed to move errors across threads or wrap them in `io::Error`.
**Severity**: hard
**Source**: https://rust-lang.github.io/api-guidelines/interoperability.html#c-good-err

### RS-06 Error messages are short and lowercase
**Rule**: The `Display` text of an error is concise, starts lowercase and has no trailing punctuation.
**Why**: Errors are often chained into a longer message, and mixed casing and full stops read badly when they are.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/interoperability.html#c-good-err
**Example**: `"invalid port number"`, not `"Invalid port number."`.

### RS-07 Expected failure returns `Result`; only a broken invariant panics
**Rule**: A function that can fail on bad input, I/O or any condition the caller may want to handle returns `Result` or `Option`; `panic!` is for a violated contract or invariant that the types cannot express.
**Why**: Panicking decides on the caller's behalf that the situation is unrecoverable, and a recoverable failure should not take the program down.
**Severity**: judgement
**Source**: https://doc.rust-lang.org/book/ch09-03-to-panic-or-not-to-panic.html

### RS-08 `unwrap` and `expect` outside tests are justified
**Rule**: Outside tests, examples and prototypes, `unwrap()` and `expect()` are used only where the code can show the failure is impossible, and `expect` then carries a message saying why; a value that can come from a user or the outside world is handled, not unwrapped.
**Why**: An unexplained unwrap turns a handleable error into a panic with no context for whoever reads the crash.
**Severity**: judgement
**Source**: https://doc.rust-lang.org/book/ch09-03-to-panic-or-not-to-panic.html, https://clippy.rust-lang.org/master/index.html (`expect_used`, restriction)
**Example**: `"127.0.0.1".parse().expect("hardcoded IP address should be valid")`.

### RS-09 Public fallible and panicking functions document how they fail
**Rule**: A public function that returns `Result` has an `# Errors` section in its doc comment, and one that can panic has a `# Panics` section, each saying when.
**Why**: Callers need to know how a function can fail without reading its body.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/documentation.html#c-failure, https://clippy.rust-lang.org/master/index.html (`missing_errors_doc`, `missing_panics_doc`, pedantic)

### RS-10 Struct fields are private by default
**Rule**: A public struct keeps its fields private and exposes state through methods; fields are `pub` only on a passive, plain-data struct that has no invariants.
**Why**: A public field fixes the representation for good and lets clients set any value, which rules out validation.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/future-proofing.html#c-struct-private

### RS-11 Public signatures do not leak implementation types
**Rule**: A public function does not return a concrete adapter or internal type (for example `Enumerate<Skip<I>>`); it returns `impl Trait` or a newtype that promises only the behaviour callers need.
**Why**: Callers who can name the concrete type depend on it, so changing the implementation later breaks them.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/future-proofing.html#c-newtype-hide

### RS-12 Traits only the crate should implement are sealed
**Rule**: A public trait that downstream crates are not meant to implement uses the sealed-trait pattern (a private supertrait) and says so in its docs.
**Why**: Adding a method to an unsealed public trait breaks every downstream implementor; a sealed trait can grow.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/future-proofing.html#c-sealed
**Example**: `pub trait TheTrait: private::Sealed { }` with `mod private { pub trait Sealed {} }`.

### RS-13 Exported enums and structs that may grow are `#[non_exhaustive]`
**Rule**: A public enum, or a public struct with public fields, in a crate that others depend on is marked `#[non_exhaustive]` unless its shape is final.
**Why**: Adding a variant or field to an exhaustive public type is a breaking change for every downstream `match` or struct literal.
**Severity**: judgement
**Source**: https://clippy.rust-lang.org/master/index.html (`exhaustive_enums`, `exhaustive_structs`, restriction)

### RS-14 Data structure definitions do not repeat derivable trait bounds
**Rule**: A struct or enum definition has no `Clone`, `Debug`, `PartialEq`, `Default` or `Serialize` bound on its type parameters; the traits are derived instead.
**Why**: A bound on the definition forces every user of the type to satisfy it, while a derive gives a conditional impl that can be added later without breaking anyone. Bounds are fine when the type uses an associated type, `?Sized` or a `Drop` impl that needs them.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/future-proofing.html#c-struct-bounds
**Example**: `#[derive(Clone, Debug)] struct Good<T>`, not `struct Bad<T: Clone + Debug>`.

### RS-15 Public types implement `Debug`
**Rule**: Every public type implements `Debug`, and its output is never empty.
**Why**: A value with no `Debug`, or with an empty one, is hard to inspect in logs, test failures and a debugger.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/debuggability.html#c-debug, https://rust-lang.github.io/api-guidelines/debuggability.html#c-debug-nonempty

### RS-16 New types implement the common traits that apply
**Rule**: A new public type implements the std traits that fit it (`Clone`, `Copy`, `PartialEq`, `Eq`, `Ord`, `Hash`, `Display`, `Default`), or the reason it does not is plain from its design.
**Why**: Because of the orphan rule, a downstream crate cannot add these impls to your type later.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/interoperability.html#c-common-traits

### RS-17 Conversions use the standard conversion traits
**Rule**: A conversion between two types is offered as `From`, `TryFrom`, `AsRef` or `AsMut` where one fits, instead of an ad-hoc method with the same job.
**Why**: Standard traits work with `.into()`, `?` and generic bounds that bespoke methods do not.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/interoperability.html#c-conv-traits

### RS-18 Getters are named after the field
**Rule**: A getter is named after the field (`name()`, `name_mut()`), not `get_name()`; `get` is kept for the single obvious value of a type such as `Cell::get`.
**Why**: It is the convention the std library follows, so callers can guess the name.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/naming.html#c-getter

### RS-19 Constructors are inherent associated functions named `new` or `from_*`
**Rule**: A type is constructed by an inherent associated function: `new` for the main constructor, `from_*` for a conversion constructor, `*_with_*` for a secondary one; not by a free function.
**Why**: Callers find constructors in the type's docs without an import and can guess their names.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/predictability.html#c-ctor

### RS-20 A function takes ownership only when it needs it
**Rule**: A parameter is taken by value only if the function consumes or stores it, otherwise it is borrowed, and a function does not borrow an argument and then clone it internally.
**Why**: The caller decides where copies happen, and a by-value parameter that is only read forces needless moves or clones on callers.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/flexibility.html#c-caller-control, https://clippy.rust-lang.org/master/index.html (`needless_pass_by_value`, pedantic)

### RS-21 Parameters ask for no more than the function uses
**Rule**: A public function that only iterates takes `impl IntoIterator`, one that only needs a path takes `impl AsRef<Path>`, and so on, instead of a concrete `Vec<T>` or `PathBuf`.
**Why**: A looser bound lets the function accept more types without changing its body.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/flexibility.html#c-generic
**Example**: `File::open` takes `AsRef<Path>`.

### RS-22 Several results are returned as a tuple or struct, not out-parameters
**Rule**: A function returns more than one value as a tuple or struct, not by writing to `&mut` parameters, unless the caller already owns the buffer being filled.
**Why**: Out-parameters hide what the function produces; a returned value shows it in the signature.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/predictability.html#c-no-out

### RS-23 Only smart pointers implement `Deref`
**Rule**: `Deref` and `DerefMut` are implemented only on types that act as pointers to another value, not to give a wrapper the methods of its inner type.
**Why**: The compiler applies `Deref` implicitly in method lookup, so using it for anything else makes calls resolve in surprising ways.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/predictability.html#c-deref

### RS-24 `unsafe` blocks are small, wrapped in a safe API and explain themselves
**Rule**: An `unsafe` block covers only the operations that need it, sits behind a safe function where it can, and carries a `// SAFETY:` comment saying why the safety rules hold; an `unsafe fn` documents what its caller must guarantee.
**Why**: Small, commented blocks keep the places that can cause memory bugs few and checkable.
**Severity**: judgement
**Source**: https://doc.rust-lang.org/book/ch20-01-unsafe-rust.html
**Example**: `// SAFETY: only called from a single thread in main.`

### RS-25 Destructors do not fail
**Rule**: A `Drop` impl does not panic or `unwrap`; teardown that can fail is a separate method returning `Result` (for example `close`), and `Drop` only does best-effort cleanup.
**Why**: Destructors run during unwinding, and a panic there aborts the program.
**Severity**: judgement
**Source**: https://rust-lang.github.io/api-guidelines/dependability.html#c-dtor-fail
