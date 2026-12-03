# Kotlin Idioms, Clean Architecture & Room Traps Playbook

> **Read selectively:** Find the matching `##` heading below, then read its constraints and required cross-references. Sections: 1. Kotlin API Design, Value Classes & Control Flow · 2. Structured Concurrency & Flow Primitives · 3. Clean Android/KMP Architecture Without Bloat · 4. Room, SQLite & Gradle Traps.

> Discover whether the project already configures `https://github.com/detekt/detekt` and run its configured Gradle tasks (respecting its baseline) instead of relying solely on regex checks.

---

## 1. Kotlin API Design, Value Classes & Control Flow

- **Smallest Accurate Owner & 5-Gate Extensions**: Put behavior on the semantic owner (`member`, top-level peer helper, `companion fun parse`, or injected collaborator for state/I/O/clock). Add extensions on primitives/`String`/collections/`Flow`/3rd-party types only when narrowly scoped, total for every receiver value, dependency-free, materially clearer at call sites, and lacking a better owned type (`UserId.parse(raw)` over `String.toUserId()`).
- **`@JvmInline value class` & Data Modeling**: Use value classes for meaningful domain distinctions (`UserId`, `AccountId`) and validate invariants inside `init`. Boxing and Java visibility depend on nullable/generic/interface usage and the wrapped type—verify Java-facing APIs and `@Serializable` payloads rather than assuming unboxed representation. Keep `data class` fields `val`; avoid `Pair`/`Triple`/`Any` in public APIs; prefer `sealed interface` when subtypes don't share state.
- **Exhaustive `when`, Guard Conditions & Null Safety**: Omit `else` on closed `when` (`sealed`, `enum`, `Boolean`) so new cases fail compilation; use Kotlin 2.2+ guard conditions (`is Event.Message if event.isUnread -> ...`) with an unguarded fallback. Never use bare `!!` (prefer `requireNotNull`/`checkNotNull` with diagnostic messages, or `?.` + `?:`), explicitly type Java `T!` returns as `T?` at boundaries, use `as?` + `?:` outside `when`, keep `lateinit` for DI/Android lifecycle, and refactor long/deeply nested safe-call chains for readability.
- **Read-Only vs Immutable Collections**: Kotlin `List`, `Set`, and `Map` are read-only interfaces, not immutable guarantees. Expose read-only interfaces backed by defensive copies, `buildList`/`buildMap`, or genuinely immutable collections (`kotlinx.collections.immutable`) when concurrency/Compose stability requires them. Keep `map`/`filter`/`flatMap` pure, prefer `fold` over `reduce`, and use `IntArray`/`LongArray` + explicit `@field:`/`@get:` site targets for Java interop.

---

## 2. Structured Concurrency & Flow Primitives

### Scopes, Dispatchers, `runBlocking` & Cancellation
- **Zero `GlobalScope`**. Prefer caller-owned `suspend` APIs on repositories/use cases; inject an explicitly owned external `CoroutineScope` only when work intentionally outlives the caller (e.g., managed session cache or shared producer), documenting its lifetime, supervision (`supervisorScope`), and cancellation. ViewModels may launch lifecycle-owned initial loads in `init` or `stateIn`.
- **Canonical `runBlocking` Policy**: Avoid `runBlocking` in `suspend` code, Android Main-thread paths, and `runTest` coroutine tests. Permit a documented `runBlocking` bridge only where a truly synchronous boundary requires it (`main()`, synchronous framework hooks like `BackupAgent.onRestoreFinished()` or `ContentProvider`, or Compose-test `MutableInteractionSource.emit()`), ensuring calling thread and timeout bounds are safe. Wrap interruptible blocking JVM I/O in `runInterruptible(Dispatchers.IO)`.
- **`CancellationException` Preservation**: Broad `catch` and `runCatching` swallow `CancellationException` (including cancelled independent `Deferred.await()`). Always `catch (e: CancellationException) { throw e }` before error handling (or rethrow in `runCatching.onFailure`), and use `withContext(NonCancellable)` for mandatory cleanup.
- **Non-Overlapping Async Replacement**: Bare `job?.cancel(); job = scope.launch { ... }` is not atomic—the old job's cleanup or non-cooperative work can overlap the new job. Use `cancelAndJoin()`, `collectLatest`, a serialized `Mutex`/actor, or generation tokens when overlap is unsafe.

### Flow Primitives & State Semantics
1. **`StateFlow`**: Current UI state with conflated emissions (never invent fake sentinel objects for `initialValue`—model `User?` or sealed `UiState`). Use `_state.update { ... }` atomically (keep pure; capture time/UUIDs before `update`). `SharingStarted.WhileSubscribed(5_000)` suspends upstream only once *all* collectors disconnect and the timeout expires; keep a single reactive `StateFlow` source of truth (never add a duplicate synchronous getter alongside `stateIn`). Because `StateFlow` conflates intermediate updates, use an explicit event/operation channel when **every** transition must be observed.
2. **Cold `Flow`**: Per-collector execution (`.catch {}` / `.flowOn()` affect upstream only). Collect via `repeatOnLifecycle(STARTED)` or `collectAsStateWithLifecycle()`.
3. **Hot `SharedFlow`**: Broadcasts to active collectors; absent collectors miss non-replayed events.
4. **Bounded `Channel(Channel.BUFFERED).receiveAsFlow()`**: Best-effort single-consumer delivery across brief collector gaps (note cancellation mid-handler drops the dequeued item).
5. **Pending State with ID + `acknowledge(id)`**: One-shot actions/navigation stored inside `StateFlow` survive **in-memory collector cancellation and configuration gaps only** (not process death—persist critical pending triggers in `SavedStateHandle` or Room, and make handlers idempotent).
- **Combinators**: Remember `combine` waits until all inputs emit at least once; place `distinctUntilChanged` *after* `combine`/`flatMapLatest` over a data class/`Pair` key (its comparator returns `true` to **drop**). Map data/network exceptions into `Result<T>` / sealed domain errors at Repository boundaries.

---

## 3. Clean Android/KMP Architecture Without Bloat

- **Start small, grow from evidence.** For a small new app, start with one module and straightforward state ownership. Use constructor/manual injection for a few collaborators. Add a DI framework, repository/use-case layer, interface, database, backend or sync mechanism when actual behavior, a real boundary or existing project conventions justify it. An interface with one trivial forwarding implementation and hypothetical future reuse is not sufficient justification. Keep existing useful architecture; assess complexity against the feature, not a fixed maximum file count.
- **Pragmatic Boundaries**: Change module boundaries (`:app`, `:feature:*`, `:core:*`) and architectural layers only for demonstrated ownership, maintainability, compatibility, or build-time needs—never copy large multi-module layouts into small apps. Keep UI elements/free-standing animations in composition-owned state, reusable UI behavior in an appropriate plain state holder, and screen/business state in a ViewModel. Use `SavedStateHandle` for small restorable values, never retain an Activity/View in a ViewModel, and choose Room as the source of truth when relational/offline-first persistence fits the product. Split `DTO` / `Entity` / Domain models where schemas, security boundaries, or evolution diverge. [Official recommendations](https://developer.android.com/topic/architecture/recommendations).
- **Deep Modules & The Deletion Test**: Prefer deep modules (narrow interface, rich hidden implementation). Apply the **Deletion Test** to `UseCase`s and helpers: if deleting a `UseCase` removes complexity instead of concentrating it, delete it and call the repository directly. For consequential new interfaces, compare distinct design shapes on depth, locality, and seam placement.
- **KMP Boundaries**: Keep `commonMain` free of platform types (`Context`, `Activity`, `Uri`, `Bundle`, `UIViewController`). Use `expect`/`actual` for simple compile-time bindings and a common `interface` + DI platform binding whenever tests need fakes, runtime choice, or lifecycle ownership.

---

## 4. Room, SQLite & Gradle Traps

### Room & SQLite Traps
1. **Parameterized SQL Everywhere**: Bind parameters via `:input` inside Room `@Query`. Match manual `Migration` signatures to the resolved artifact:
   - Legacy Android `androidx.room.migration.Migration`: `override fun migrate(db: SupportSQLiteDatabase)` calls `db.execSQL(sql, arrayOf(value))` with positional `?` placeholders.
   - Room `2.7+` driver mode (`androidx.room.migration.Migration`): `override fun migrate(connection: SQLiteConnection)` (non-`suspend`).
   - Room `3.0+` (`androidx.room3.migration.Migration` / `androidx.room3:*`): `override suspend fun migrate(connection: SQLiteConnection)`.
   On `SQLiteConnection`, prepare a statement, bind at **1-based** indexes, `step()`, and close via `.use {}` (do not assume `arrayOf(...)` overloads on `SQLiteConnection`; never concatenate external values, and validate dynamic SQL identifiers against trusted allowlists).
2. **SQL `LIKE` Wildcard Escaping**: Bind args do not neutralize `_` or `%`. Escape `\`, `_`, `%` (backslash first) and include `ESCAPE '\'` explicitly.
3. **Nullable `NOT IN` Subqueries**: In SQL three-valued logic, matching values evaluate `FALSE`, while unmatched rows become `UNKNOWN` when any `NULL` sits inside `NOT IN (SELECT ...)`, silently dropping results (and `NULL NOT IN (empty set)` evaluates `TRUE`). Prefer `NOT EXISTS`—and note that guarding `outer_table.id IS NOT NULL` deliberately excludes `NULL` outer keys even when `inner_table` is empty:
   ```sql
   WHERE outer_table.id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM inner_table WHERE inner_table.id = outer_table.id)
   ```
4. **Raw `VACUUM` Writable Connection**: Execute `VACUUM` through an explicit writable connection outside any active transaction (`import androidx.room.useWriterConnection` + `import androidx.room.execSQL`: `db.useWriterConnection { it.execSQL("VACUUM") }` on **Room 2.7+**, or `db.openHelper.writableDatabase.execSQL("VACUUM")` on **Room 2.6**—check how `@RawQuery` / driver mode is configured rather than assuming a writable non-transactional path). Verify driver support, disk space, and lock contention, and treat WAL checkpointing separately when backing up.
5. **Wall-Clock `TypeConverter` Opt-Out**: Projecting a stored timestamp as `Long` in a custom `@Query` DTO skips `@TypeConverter`—any bug comes from interpreting that value with mismatched epoch/timezone/wall-clock rules. Avoid SQLite `'localtime'` (uses process `TZ`); bucket timezones in Kotlin when device `ZoneId` matters.
6. **Migrations, Downgrades, Triggers & Foreign Keys**: Export Room schemas, test real schema migrations (`MigrationTestHelper`), define an explicit downgrade/destructive-fallback policy (`fallbackToDestructiveMigration` only if data loss is acceptable), and **version triggers/views inside migrations** (drop and recreate changed definitions in the migration transaction—`CREATE TRIGGER IF NOT EXISTS` in `onOpen` silently keeps stale trigger logic). Determine cleanup/delete order from actual foreign-key and cascade rules rather than assuming container-before-leaf.

### Gradle Early Configuration-Resolution Trap
If adding a dependency triggers *"cannot mutate configuration after child `runtimeClasspath` was resolved"*, a plugin is resolving configurations during `apply()`. Bisect with `--no-configuration-cache :<mod>:tasks`, check `plugins {}` order, and run `dependencyInsight` per configuration for `strictly` transitive pins.
