# 🛠️ Projek & Makmal

Setiap bab berakhir dengan **Mini Project** (makmal) dan kebanyakannya ada **Cabaran Akhir**.
Halaman ini kumpulkan semuanya mengikut tahap, supaya anda boleh pilih projek yang sesuai
dengan apa yang sudah dipelajari. Projek tidak diulang di sini: pautan membawa anda terus ke
makmal dalam bab asal.

## 🪜 Laluan Projek Bersambung

Projek di bawah sengaja dipilih supaya setiap satu **guna semula** apa yang dibina
sebelumnya. Ikut turutan ini jika anda mahu satu laluan praktikal dari CLI hingga
aplikasi web production:

| # | Projek | Konsep baru | Bina atas |
|---|---|---|---|
| 1 | [CLI Todo App › Makmal: Todo CLI](head-first.md#-makmal-todo-cli) | struct, enum, `Vec`, `match` | — |
| 2 | [Sistem Markah Pelajar › BAB 10: Mini Project  Sistem Markah Pelajar](hashmap.md#bab-10-mini-project--sistem-markah-pelajar-) | `HashMap`, Entry API | 1 |
| 3 | [File Config Reader › Makmal: Mini Project  File Config Reader](error_handling.md#-makmal-mini-project--file-config-reader) | jenis ralat, `?`, fail | 1–2 |
| 4 | [Config & API › BAB 10: Mini Project  KADA Config & API](serde.md#bab-10-mini-project--kada-config--api-) | serde, konfigurasi | 3 |
| 5 | [Parallel File Processor › BAB 10: Mini Project  Parallel File Processor](multithreading.md#bab-10-mini-project--parallel-file-processor-) | thread, channel | 3 |
| 6 | [Pemproses Pesanan Serentak › Makmal: Pemproses Pesanan Serentak](async.md#-makmal-pemproses-pesanan-serentak) | async, `spawn`, Semaphore, timeout | 4–5 |
| 7 | [REST API Pekerja (Axum) › Makmal: REST API Pekerja](axum_guide.md#-makmal-rest-api-pekerja) | Axum, state, error HTTP | 4, 6 |
| 8 | [CRUD Axum + SQLx + Askama › Makmal: CRUD Diuji Tanpa MySQL](crud.md#-makmal-crud-diuji-tanpa-mysql) | SQLx, template | 7 |
| 9 | [Lapisan Cache Pekerja › Makmal: Lapisan Cache Pekerja](redis_integration.md#-makmal-lapisan-cache-pekerja) | Redis, cache | 7 |
| 10 | [Log Masuk yang Selamat › Makmal: Log Masuk yang Selamat](web_security.md#-makmal-log-masuk-yang-selamat) | auth, hash, rate limit | 7–9 |
| 11 | [Sistem Audit › BAHAGIAN 10: Mini Project  Sistem Audit KADA](audit_trail_logging.md#bahagian-10-mini-project--sistem-audit-kada-) | tracing, audit | 7–10 |

| 12 | [Pelayan yang Berhenti dengan Sopan › Makmal: Pelayan yang Berhenti dengan Sopan](deployment.md#-makmal-pelayan-yang-berhenti-dengan-sopan) | health check, graceful shutdown, deploy | 7, 11 |


## Tahap 1 · Asas

| Projek | Di mana | Konsep yang digabung |
|---|---|---|
| Resit (empat bug, empat alat) | [Debugging & Baca Error Compiler › Makmal: Resit](debugging_guide.md#-makmal-resit) | amaran, backtrace, `dbg!`, ujian sempadan |
| Kalkulator Bil Elektrik | [Asas Bahasa › Makmal: Kalkulator Bil Elektrik](asas_bahasa.md#-makmal-kalkulator-bil-elektrik) | `const`, fungsi, `if` expression, `for` |
| CLI Todo App | [Head First Rust (Lawatan Pantas) › Makmal: Todo CLI](head-first.md#-makmal-todo-cli) | enum, `match`, `&mut`, `Result`, input tamat, ujian |
| Inventory System | [Ownership › Makmal: Sistem Inventori Kedai](ownership.md#-makmal-sistem-inventori-kedai) | ownership, move, borrow |
| Kaunter Kehadiran | [Move vs Copy (Pendalaman) › Makmal: Kaunter Kehadiran](move_vs_copy.md#-makmal-kaunter-kehadiran) | move, `Copy`, `mem::take`, `Err(nilai)` |
| Text Analyser | [References & Lifetimes › Makmal: Text Analyser  Pinjam, Jangan Salin](references_lifetimes.md#-makmal-text-analyser--pinjam-jangan-salin) | slice, lifetime |
| Sistem Pengurusan Staf | [Struct & Enum › Makmal: Sistem Pengurusan Staf  Struct, Enum dan impl](struct_enum.md#-makmal-sistem-pengurusan-staf--struct-enum-dan-impl) | struct, enum, Option, Result |
| Interpreter Ekspresi (kalkulator) | [Match & Pattern Matching › Makmal: Interpreter Ekspresi](match_advanced.md#-makmal-interpreter-ekspresi) | enum rekursif, `match`, `Box` |
| Pengurai Log | [if let, while let, let else › Makmal: Pengurai Log](if_let.md#-makmal-pengurai-log) | if-let chain, `let else`, `while let`, `next_if` |
| Pembaca Fail Tetapan | [Destructuring › Makmal: Pembaca Fail Tetapan](destructuring.md#-makmal-pembaca-fail-tetapan) | slice pattern, struct tanpa `..`, `match` pada tuple |
| Pecahkan Satu Fail | [Modules & Struktur Projek › Makmal: Pecahkan Satu Fail](modules_project_structure.md#-makmal-pecahkan-satu-fail) | `mod`, privasi, `pub use`, crate lib + bin |


## Tahap 2 · Pertengahan

| Projek | Di mana | Konsep yang digabung |
|---|---|---|
| Senarai Main | [Vector › Makmal: Senarai Main](vector.md#-makmal-senarai-main) | `Vec`, `retain`, `chunks`, simpan `id` bukan kedudukan |
| Tempahan Dewan | [Array › Makmal: Tempahan Dewan](array.md#-makmal-tempahan-dewan) | grid `[[bool; L]; B]`, const generic, salinan lawan `&mut` |
| Menu Laman (port daripada PHP) | [Teknik Array PHP → Rust › Makmal: Menu Laman](array_techniques.md#-makmal-menu-laman) | pendua, pemecah seri, gabung tetapan, pokok `id`/`induk` |
| Sistem Markah Pelajar | [HashMap › BAB 10: Mini Project  Sistem Markah Pelajar](hashmap.md#bab-10-mini-project--sistem-markah-pelajar-) | `HashMap`, Entry API |
| Sistem Kehadiran | [HashSet › BAB 10: Mini Project  Sistem Kehadiran](hashsets.md#bab-10-mini-project--sistem-kehadiran-) | `HashSet`, operasi set |
| Task Scheduler | [BinaryHeap › BAB 10: Mini Project  Task Scheduler](binaryheap.md#bab-10-mini-project--task-scheduler-) | `BinaryHeap`, `Ord` |
| Browser History | [Linked List › BAB 8: Mini Project  Browser History](linkedlists.md#bab-8-mini-project--browser-history-) | `VecDeque`/linked list |
| Stok Kedai (satu kebenaran) | [Collections: Peta Besar › Makmal: Stok Kedai](collection.md#-makmal-stok-kedai) | `BTreeMap`, `BTreeSet` sebagai indeks, dua collection yang selaras |
| Job Queue | [Queue › BAHAGIAN 10: Mini Project  KADA Job Queue](queue_operations.md#bahagian-10-mini-project--kada-job-queue-) | `VecDeque`, channel, worker |
| Kalkulator Presisi Tinggi | [Nombor Besar & Overflow › BAHAGIAN 10: Mini Project  Kalkulator Presisi Tinggi](large_numbers.md#bahagian-10-mini-project--kalkulator-presisi-tinggi-) | overflow, bigint, decimal |
| PHP vs Rust: null | [Null vs Rust › BAB 10: Mini Project  PHP vs Rust](null_vs_rust.md#bab-10-mini-project--php-vs-rust-) | Option |
| Sistem Markah (Option & Result) | [Option & Result › Makmal: Sistem Markah Pelajar](option_result.md#-makmal-sistem-markah-pelajar) | Option, Result, `?`, `ok_or_else` |
| File Config Reader | [Error Handling › Makmal: Mini Project  File Config Reader](error_handling.md#-makmal-mini-project--file-config-reader) | jenis ralat, `thiserror`, `?` |
| Rak Inventori Generik | [Generics › Makmal: Rak Inventori Generik](generics.md#-makmal-rak-inventori-generik) | generic, trait bound, `impl Trait`, method bersyarat |
| Katalog Produk | [Derive › Makmal: Katalog Produk](derive_guide.md#-makmal-katalog-produk) | derive standard, `Ord` manual, `HashSet`, `Debug` selamat |
| Error Handling yang Betul | [unwrap vs ? › BAB 10: Mini Project  Error Handling yang Betul](unwrap_vs_question_mark.md#bab-10-mini-project--error-handling-yang-betul-) | strategi ralat ikut lapisan |
| Plugin System & Type-Safe Builder | [Trait System › Makmal: Plugin System & Type-Safe Builder](trait_system.md#-makmal-plugin-system--type-safe-builder) | trait, `dyn`, `PhantomData` |
| Type-Safe Unit System | [Type Conversions › BAB 10: Mini Project  Type-Safe Unit System](type_conversions.md#bab-10-mini-project--type-safe-unit-system-) | `From`, newtype |
| Graf Berarah | [Smart Pointers › Makmal: Graf Berarah dengan Rc dan Weak](smart_pointers.md#-makmal-graf-berarah-dengan-rc-dan-weak) | `Rc`, `RefCell`, `Weak` |
| Cache System | [Interior Mutability › BAB 10: Mini Project  Cache System](interior_mutability.md#bab-10-mini-project--cache-system-) | interior mutability |
| Resource Manager | [Drop & Lifecycle › BAB 10: Mini Project  Resource Manager](drop_lifecycle.md#bab-10-mini-project--resource-manager-) | RAII, `Drop`, guard |
| Refactor Sistem Pekerja | [Clone vs Alternatif › Makmal: Refactor Sistem Pekerja](clone_vs_alternatives.md#-makmal-refactor-sistem-pekerja) | pinjaman sebagai jenis pulangan |
| Ukur Sebelum Refactor | [Clone dalam Hot Path (Ukur & Refactor) › Makmal: Ukur Sebelum Refactor](clone_bottleneck_refactor.md#-makmal-ukur-sebelum-refactor) | pengira alokasi, Entry API |
| Laporan Jualan (closure & iterator) | [Closures & Iterators › Makmal: Laporan Jualan](closures_iterators.md#-makmal-laporan-jualan) | `filter_map`, `fold`, `impl Fn`, `Box<dyn Fn>` |
| TDD Service | [Unit Testing › BAHAGIAN 10: Mini Project  TDD KADA Service](unit_testing.md#bahagian-10-mini-project--tdd-kada-service-) | unit test, mock, TDD |
| Ukur Sebelum Pilih (Vec vs HashSet) | [Benchmarking & Profiling › Makmal: Ukur Sebelum Pilih](benchmarking.md#-makmal-ukur-sebelum-pilih) | criterion, `black_box`, titik silang |


## Tahap 3 · Lanjutan

| Projek | Di mana | Konsep yang digabung |
|---|---|---|
| Jenis Wang (operator & supertrait) | [Advanced Traits › Makmal: Jenis Wang dengan Operator & Supertrait](advanced_traits.md#-makmal-jenis-wang-dengan-operator--supertrait) | `Add`, `Mul<i64>`, `Sum`, supertrait, E0034 |
| Pustaka Pembalut (Wrapper Library) | [Orphan Rule › Makmal: Pustaka Pembalut](orphan_rule.md#-makmal-pustaka-pembalut) | newtype, RFC 2451, extension trait, blanket impl |
| Undo/Redo (Command Pattern) | [Design Patterns › Makmal: Undo/Redo dengan Command Pattern](design_patterns.md#-makmal-undoredo-dengan-command-pattern) | trait object, `Box<dyn>`, undo/redo |
| Bina Testing Framework | [Macros Deklaratif › BAB 11: Mini Project  Bina Testing Framework](macros_declarative.md#bab-11-mini-project--bina-testing-framework-) | `macro_rules!` |
| Safe Wrapper untuk C Library | [Unsafe Rust › BAB 10: Mini Project  Safe Wrapper untuk C Library](unsafe_rust.md#bab-10-mini-project--safe-wrapper-untuk-c-library-) | FFI, `unsafe`, RAII |
| Parallel File Processor | [Multithreading › BAB 10: Mini Project  Parallel File Processor](multithreading.md#bab-10-mini-project--parallel-file-processor-) | thread, channel, Rayon |
| Audit Data Race | [Data Race Detection › BAB 10: Mini Project  Audit Data Race](data_race_detection.md#bab-10-mini-project--audit-data-race-) | Send/Sync, atomic, TSan |
| High-Performance Counter | [Atomic & Cache › B5: Mini Project  High-Performance Counter](atomic_cache.md#b5-mini-project--high-performance-counter-) | atomic, false sharing |
| Pemproses Pesanan Serentak | [Async/Await Asas › Makmal: Pemproses Pesanan Serentak](async.md#-makmal-pemproses-pesanan-serentak) | `spawn`, `Arc`, `Semaphore`, `timeout` |
| Async Web Scraper (perlu internet) | [Async/Await Asas › Projek Sebenar: Async Web Scraper (perlu internet)](async.md#-projek-sebenar-async-web-scraper-perlu-internet) | Tokio, `reqwest`, cache, `join_all` |


## Tahap 4 · Production

| Projek | Di mana | Konsep yang digabung |
|---|---|---|
| Sistem Pengurusan Fail | [File Operations › BAHAGIAN 10: Mini Project  Sistem Pengurusan Fail](file_operations.md#bahagian-10-mini-project--sistem-pengurusan-fail-) | fail, direktori, walkdir |
| Config & API | [Serde (JSON/TOML) › BAB 10: Mini Project  KADA Config & API](serde.md#bab-10-mini-project--kada-config--api-) | serde JSON/TOML |
| Pemuat Config | [Configuration Management › Makmal: Pemuat Config yang Mengumpul Semua Ralat](config_management.md#-makmal-pemuat-config-yang-mengumpul-semua-ralat) | env, validasi, rahsia, ujian tanpa `set_var` |
| Sistem Laporan Gaji | [CSV Manipulation › BAHAGIAN 10: Mini Project  Sistem Laporan Gaji](csv_manipulation.md#bahagian-10-mini-project--sistem-laporan-gaji-) | CSV + serde |
| Sistem Jadual | [DateTime & Timezone › BAHAGIAN 10: Mini Project  Sistem Jadual KADA](datetime_timezone.md#bahagian-10-mini-project--sistem-jadual-kada-) | chrono, zon waktu |
| Sistem Invois | [Currency Handling › Bahagian 10: Contoh Lengkap  Sistem Invois](currency_handling_rust.md#bahagian-10-contoh-lengkap--sistem-invois) | wang integer, rounding |
| API Server (TCP → HTTP) | [Networking › BAHAGIAN 10: Mini Project  KADA API Server](network_programming.md#bahagian-10-mini-project--kada-api-server-) | Tokio, axum |
| REST API Pekerja (Axum) | [Axum Guide › Makmal: REST API Pekerja](axum_guide.md#-makmal-rest-api-pekerja) | router, extractor, `AppError`, `oneshot` |
| Web Portal (Askama) | [Askama Templating › BAHAGIAN 10: Mini Project  KADA Web Portal](askama_guide.md#bahagian-10-mini-project--kada-web-portal-) | template, Axum |
| REST API (Actix-web) | [Actix Web Guide › BAHAGIAN 10: Mini Project  KADA REST API](actix_web_guide.md#bahagian-10-mini-project--kada-rest-api-) | Actix |
| CRUD Axum + SQLx + Askama | [CRUD › Makmal: CRUD Diuji Tanpa MySQL](crud.md#-makmal-crud-diuji-tanpa-mysql) | PRG, validasi 422, padam POST, `oneshot` |
| Lapisan Cache Pekerja | [Redis Integration › Makmal: Lapisan Cache Pekerja](redis_integration.md#-makmal-lapisan-cache-pekerja) | cache-aside, had kadar atomik, Lua, `SCAN` |
| Log Masuk yang Selamat | [Web Security › Makmal: Log Masuk yang Selamat](web_security.md#-makmal-log-masuk-yang-selamat) | Argon2id, polisi NIST, kunci akaun bertempoh |
| Login, Profil, Logout (sesi) | [Session Management › Makmal: Login, Profil, Logout  Diuji Tanpa Rangkaian](session_management.md#-makmal-login-profil-logout--diuji-tanpa-rangkaian) | tower-sessions, `cycle_id`, `flush`, `oneshot` |
| Sistem Audit | [Audit Trail & Logging › BAHAGIAN 10: Mini Project  Sistem Audit KADA](audit_trail_logging.md#bahagian-10-mini-project--sistem-audit-kada-) | tracing, audit middleware |
| Pelayan yang Berhenti dengan Sopan | [Deployment, CI/CD & Troubleshooting › Makmal: Pelayan yang Berhenti dengan Sopan](deployment.md#-makmal-pelayan-yang-berhenti-dengan-sopan) | liveness/readiness, graceful shutdown |
| Borang Pesanan (port PHP) | [Cara Berfikir Rust (dari PHP) › Makmal: Borang Pesanan](thinking_in_rust_from_php.md#-makmal-borang-pesanan) | `Option` lawan `Result`, tiada lawan rosak, ujian |
| Tukar Syif (alat harian) | [Tooling: Editor, fmt, clippy › Makmal: Tukar Syif](tooling.md#-makmal-tukar-syif) | `fmt`, `clippy --fix`, naik edition |
| Kedai Kopi (workspace) | [Cargo & Projek › Makmal: Kedai Kopi](cargo.md#-makmal-kedai-kopi) | workspace, path dependency, feature, `overflow-checks` |

## ✅ Senarai Semak Diri

Selepas setiap projek, tanya diri anda:

- [ ] Kod compile tanpa amaran `cargo clippy`?
- [ ] Ada sekurang-kurangnya satu ujian (`cargo test`)?
- [ ] Tiada `unwrap()` pada laluan yang boleh gagal kerana input pengguna?
- [ ] Boleh terangkan kepada orang lain kenapa setiap `clone()` diperlukan?
