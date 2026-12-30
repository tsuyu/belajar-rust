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
| 2 | [Kredit Kantin › Makmal: Kredit Kantin](hashmap.md#-makmal-kredit-kantin) | `HashMap`, Entry API | 1 |
| 3 | [File Config Reader › Makmal: Mini Project  File Config Reader](error_handling.md#-makmal-mini-project--file-config-reader) | jenis ralat, `?`, fail | 1–2 |
| 4 | [Kaunter Kedai › Makmal: Kaunter Kedai](serde.md#-makmal-kaunter-kedai) | serde, konfigurasi | 3 |
| 5 | [Dokumen yang Hilang › Makmal: Dokumen yang Hilang](multithreading.md#-makmal-dokumen-yang-hilang) | thread, `Mutex`, panic | 3 |
| 6 | [Pemproses Pesanan Serentak › Makmal: Pemproses Pesanan Serentak](async.md#-makmal-pemproses-pesanan-serentak) | async, `spawn`, Semaphore, timeout | 4–5 |
| 7 | [REST API Pekerja (Axum) › Makmal: REST API Pekerja](axum_guide.md#-makmal-rest-api-pekerja) | Axum, state, error HTTP | 4, 6 |
| 8 | [CRUD Axum + SQLx + Askama › Makmal: CRUD Diuji Tanpa MySQL](crud.md#-makmal-crud-diuji-tanpa-mysql) | SQLx, template | 7 |
| 9 | [Lapisan Cache Pekerja › Makmal: Lapisan Cache Pekerja](redis_integration.md#-makmal-lapisan-cache-pekerja) | Redis, cache | 7 |
| 10 | [Log Masuk yang Selamat › Makmal: Log Masuk yang Selamat](web_security.md#-makmal-log-masuk-yang-selamat) | auth, hash, rate limit | 7–9 |
| 11 | [Sistem Audit › Makmal: Siapa Ubah Gaji](audit_trail_logging.md#-makmal-siapa-ubah-gaji) | tracing, audit | 7–10 |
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
| Kredit Kantin | [HashMap › Makmal: Kredit Kantin](hashmap.md#-makmal-kredit-kantin) | `HashMap`, Entry API, kunci yang dibakukan, semak sebelum ubah |
| Izin Pengguna | [HashSet › Makmal: Izin Pengguna](hashsets.md#-makmal-izin-pengguna) | `HashSet`, operasi set, tolak yang tidak dikenali |
| Meja Bantuan | [BinaryHeap › Makmal: Meja Bantuan](binaryheap.md#-makmal-meja-bantuan) | `BinaryHeap`, `Ord`, entri basi dengan `HashMap` |
| Cache LRU | [Linked List › Makmal: Cache LRU](linkedlists.md#-makmal-cache-lru) | nod dalam `Vec`, `HashMap`, index basi |
| Stok Kedai (satu kebenaran) | [Collections: Peta Besar › Makmal: Stok Kedai](collection.md#-makmal-stok-kedai) | `BTreeMap`, `BTreeSet` sebagai indeks, dua collection yang selaras |
| Giliran Resit | [Queue › Makmal: Giliran Resit](queue_operations.md#-makmal-giliran-resit) | `VecDeque`, had, cuba semula, kerja mati |
| Kuota Storan | [Nombor Besar & Overflow › Makmal: Kuota Storan](large_numbers.md#-makmal-kuota-storan) | `checked`, `saturating`, `wrapping`, `try_fold` |
| Kad Ahli | [Null vs Rust › Makmal: Kad Ahli](null_vs_rust.md#-makmal-kad-ahli) | `Option`, `is_some_and`, `filter_map`, `Result<Option<T>, E>` |
| Sistem Markah (Option & Result) | [Option & Result › Makmal: Sistem Markah Pelajar](option_result.md#-makmal-sistem-markah-pelajar) | Option, Result, `?`, `ok_or_else` |
| File Config Reader | [Error Handling › Makmal: Mini Project  File Config Reader](error_handling.md#-makmal-mini-project--file-config-reader) | jenis ralat, `thiserror`, `?` |
| Rak Inventori Generik | [Generics › Makmal: Rak Inventori Generik](generics.md#-makmal-rak-inventori-generik) | generic, trait bound, `impl Trait`, method bersyarat |
| Katalog Produk | [Derive › Makmal: Katalog Produk](derive_guide.md#-makmal-katalog-produk) | derive standard, `Ord` manual, `HashSet`, `Debug` selamat |
| Import Bayaran | [unwrap vs ? › Makmal: Import Bayaran](unwrap_vs_question_mark.md#-makmal-import-bayaran) | `?`, `map_err`, semak sebelum ubah, `ExitCode` |
| Plugin System & Type-Safe Builder | [Trait System › Makmal: Plugin System & Type-Safe Builder](trait_system.md#-makmal-plugin-system--type-safe-builder) | trait, `dyn`, `PhantomData` |
| Meter Tenaga | [Type Conversions › Makmal: Meter Tenaga](type_conversions.md#-makmal-meter-tenaga) | `TryFrom`, `From`, `FromStr`, `Display`, bait bertanda |
| Graf Berarah | [Smart Pointers › Makmal: Graf Berarah dengan Rc dan Weak](smart_pointers.md#-makmal-graf-berarah-dengan-rc-dan-weak) | `Rc`, `RefCell`, `Weak` |
| Kaunter Kedai | [Interior Mutability › Makmal: Kaunter Kedai](interior_mutability.md#-makmal-kaunter-kedai) | `Cell`, `RefCell`, `OnceCell`, `Rc`, callback |
| Eksport Gaji | [Drop & Lifecycle › Makmal: Eksport Gaji](drop_lifecycle.md#-makmal-eksport-gaji) | `Drop`, guard, transaksi, `BufWriter` |
| Refactor Sistem Pekerja | [Clone vs Alternatif › Makmal: Refactor Sistem Pekerja](clone_vs_alternatives.md#-makmal-refactor-sistem-pekerja) | pinjaman sebagai jenis pulangan |
| Ukur Sebelum Refactor | [Clone dalam Hot Path (Ukur & Refactor) › Makmal: Ukur Sebelum Refactor](clone_bottleneck_refactor.md#-makmal-ukur-sebelum-refactor) | pengira alokasi, Entry API |
| Laporan Jualan (closure & iterator) | [Closures & Iterators › Makmal: Laporan Jualan](closures_iterators.md#-makmal-laporan-jualan) | `filter_map`, `fold`, `impl Fn`, `Box<dyn Fn>` |
| Dua Bentuk, Satu Jawapan | [Kod Pemula vs Kod Senior › Makmal: Dua Bentuk, Satu Jawapan](kod_pemula_vs_senior.md#-makmal-dua-bentuk-satu-jawapan) | `match` ke `?`, gelung ke rantai, dan sebaliknya |
| Perpustakaan yang Sentiasa Hijau | [Unit Testing › Makmal: Perpustakaan yang Sentiasa Hijau](unit_testing.md#-makmal-perpustakaan-yang-sentiasa-hijau) | ujian sempadan, fake, mutasi |
| Ukur Sebelum Pilih (Vec vs HashSet) | [Benchmarking & Profiling › Makmal: Ukur Sebelum Pilih](benchmarking.md#-makmal-ukur-sebelum-pilih) | criterion, `black_box`, titik silang |


## Tahap 3 · Lanjutan

| Projek | Di mana | Konsep yang digabung |
|---|---|---|
| Jadual Syif (operator & supertrait) | [Advanced Traits › Makmal: Jadual Syif dengan Operator & Supertrait](advanced_traits.md#-makmal-jadual-syif-dengan-operator--supertrait) | `Sub`, `Mul<Kadar>`, `PartialOrd`, `Index`, supertrait |
| Pustaka Pembalut (Wrapper Library) | [Orphan Rule › Makmal: Pustaka Pembalut](orphan_rule.md#-makmal-pustaka-pembalut) | newtype, RFC 2451, extension trait, blanket impl |
| Undo/Redo (Command Pattern) | [Design Patterns › Makmal: Undo/Redo dengan Command Pattern](design_patterns.md#-makmal-undoredo-dengan-command-pattern) | trait object, `Box<dyn>`, undo/redo |
| Kaunter Tanpa Ulangan | [Macros Deklaratif › Makmal: Kaunter Tanpa Ulangan](macros_declarative.md#-makmal-kaunter-tanpa-ulangan) | `macro_rules!`, enum daripada satu senarai |
| Pembungkus Stok yang Tidak Boleh Disalahguna | [Unsafe Rust › Makmal: Pembungkus Stok yang Tidak Boleh Disalahguna](unsafe_rust.md#-makmal-pembungkus-stok-yang-tidak-boleh-disalahguna) | FFI, `unsafe`, `NonNull`, `Drop` |
| Dokumen yang Hilang | [Multithreading › Makmal: Dokumen yang Hilang](multithreading.md#-makmal-dokumen-yang-hilang) | `Mutex`, panic, `catch_unwind`, `thread::scope` |
| Kaunter yang Lulus Semua Ujian | [Data Race Detection › Makmal: Kaunter yang Lulus Semua Ujian](data_race_detection.md#-makmal-kaunter-yang-lulus-semua-ujian) | race condition, `try_update`, `Mutex`, Loom |
| Kaunter yang Makin Perlahan | [Atomic & Cache › Makmal: Kaunter yang Makin Perlahan](atomic_cache.md#-makmal-kaunter-yang-makin-perlahan) | atomic, false sharing, kelompok, `Release`/`Acquire` |
| Pemproses Pesanan Serentak | [Async/Await Asas › Makmal: Pemproses Pesanan Serentak](async.md#-makmal-pemproses-pesanan-serentak) | `spawn`, `Arc`, `Semaphore`, `timeout` |
| Enam Pepijat di `.await` | [Async Rust Lanjutan › Makmal: Enam Pepijat di .await](async_rust_guide.md#-makmal-enam-pepijat-di-await) | `buffered`, `select!`, `CancellationToken`, `JoinSet`, jam palsu |
| Async Web Scraper (perlu internet) | [Async/Await Asas › Projek Sebenar: Async Web Scraper (perlu internet)](async.md#-projek-sebenar-async-web-scraper-perlu-internet) | Tokio, `reqwest`, cache, `join_all` |


## Tahap 4 · Production

| Projek | Di mana | Konsep yang digabung |
|---|---|---|
| Peti Dokumen | [File Operations › Makmal: Peti Dokumen](file_operations.md#-makmal-peti-dokumen) | `create_new`, tulisan atom, nama fail jahat, `read_dir` |
| Kaunter Kedai | [Serde (JSON/TOML) › Makmal: Kaunter Kedai](serde.md#-makmal-kaunter-kedai) | `deny_unknown_fields`, enum bertag, `try_from`, dua jenis untuk rahsia |
| Pemuat Config | [Configuration Management › Makmal: Pemuat Config yang Mengumpul Semua Ralat](config_management.md#-makmal-pemuat-config-yang-mengumpul-semua-ralat) | env, validasi, rahsia, ujian tanpa `set_var` |
| Import Gaji | [CSV Manipulation › Makmal: Import Gaji](csv_manipulation.md#-makmal-import-gaji) | `csv`, `try_from`, nombor baris, pusing balik |
| Kalender Pejabat | [DateTime & Timezone › Makmal: Kalender Pejabat](datetime_timezone.md#-makmal-kalender-pejabat) | `chrono`, zon waktu, bulan, hari bekerja |
| Sistem Invois | [Currency Handling › Makmal: Sistem Invois](currency_handling_rust.md#-makmal-sistem-invois) | wang integer, pembundaran, agihan |
| Pelayan Kaunter (TCP) | [Networking › Makmal: Pelayan Kaunter](network_programming.md#-makmal-pelayan-kaunter) | framing, had masa, `thread::spawn`, cuba semula |
| REST API Pekerja (Axum) | [Axum Guide › Makmal: REST API Pekerja](axum_guide.md#-makmal-rest-api-pekerja) | router, extractor, `AppError`, `oneshot` |
| Portal Staf (Askama) | [Askama Templating › Makmal: Portal Staf](askama_guide.md#-makmal-portal-staf) | template, escape, penapis |
| Mesin Giliran (Actix) | [Actix Web Guide › Makmal: Mesin Giliran](actix_web_guide.md#-makmal-mesin-giliran) | `web::Data`, `ResponseError`, `FromRequest` |
| Halaman Staf (MySQLi → SQLx) | [Prepared Statement (MySQLi → SQLx) › Makmal: Halaman Staf](ps.md#-makmal-halaman-staf) | `LIKE`, `IN`, `NULL`, `SUM`, transaksi |
| CRUD Axum + SQLx + Askama | [CRUD › Makmal: CRUD Diuji Tanpa MySQL](crud.md#-makmal-crud-diuji-tanpa-mysql) | PRG, validasi 422, padam POST, `oneshot` |
| Lapisan Cache Pekerja | [Redis Integration › Makmal: Lapisan Cache Pekerja](redis_integration.md#-makmal-lapisan-cache-pekerja) | cache-aside, had kadar atomik, Lua, `SCAN` |
| Log Masuk yang Selamat | [Web Security › Makmal: Log Masuk yang Selamat](web_security.md#-makmal-log-masuk-yang-selamat) | Argon2id, polisi NIST, kunci akaun bertempoh |
| Login, Profil, Logout (sesi) | [Session Management › Makmal: Login, Profil, Logout  Diuji Tanpa Rangkaian](session_management.md#-makmal-login-profil-logout--diuji-tanpa-rangkaian) | tower-sessions, `cycle_id`, `flush`, `oneshot` |
| Sistem Audit | [Audit Trail & Logging › Makmal: Siapa Ubah Gaji](audit_trail_logging.md#-makmal-siapa-ubah-gaji) | audit dalam transaksi, `#[instrument]`, kegagalan yang disengajakan |
| Tempahan Bilik (dua pintu) | [Struktur Aplikasi › Makmal: Dua Pintu, Satu Peraturan](struktur_aplikasi.md#-makmal-dua-pintu-satu-peraturan) | lapisan, ralat perniagaan lawan status HTTP, import |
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
