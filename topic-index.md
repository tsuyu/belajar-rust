# 🗂️ Indeks Topik — Satu Konsep, Satu Rumah

Halaman ini petakan setiap konsep kepada **satu bab canonical**: tempat penerangan penuh
konsep itu. Bab lain boleh menyebutnya, tetapi sepatutnya memaut ke sini dan bukan
menerangkan semula dari awal.

- **Bab canonical** = baca di sini dulu.
- **Lihat juga** = sudut pandang lain, pendalaman atau aplikasi.
- 🚧 *bab/seksyen dirancang* = topik dalam kurikulum yang belum ada bab sendiri. Sementara itu, ikut pautan
  "Lihat juga".

> 💡 Cari cepat: tekan `S` (atau ikon 🔍) di bahagian atas halaman untuk carian penuh buku.

## Tahap 1 · Asas

| Konsep | Bab canonical | Lihat juga |
|---|---|---|
| Pasang Rust & program pertama | [Head First Rust (Lawatan Pantas) › Setup](head-first.md#setup) | [Tooling: Editor, fmt, clippy › BAB 1: rustup  Urus Versi Rust](tooling.md#bab-1-rustup--urus-versi-rust-) |
| Editor, `cargo fmt`, `cargo clippy` | [Tooling: Editor, fmt, clippy › BAB 3: Trio Harian  check, fmt, clippy](tooling.md#bab-3-trio-harian--check-fmt-clippy-) | — |
| Cargo & `Cargo.toml` | [Cargo & Projek › Anatomy Cargo.toml](cargo.md#anatomy-cargotoml) | [Tooling: Editor, fmt, clippy](tooling.md) |
| Edition 2021 vs 2024 | [Tooling: Editor, fmt, clippy › BAB 4: Edition  2021 vs 2024](tooling.md#bab-4-edition--2021-vs-2024-) | — |
| Variables, mutability & shadowing | [Asas Bahasa › BAB 1: Pembolehubah](asas_bahasa.md#bab-1-pembolehubah-) | [Head First Rust (Lawatan Pantas) › BAB 2: Nama dan Nilai](head-first.md#bab-2-nama-dan-nilai-) |
| Jenis data asas (integer, float, bool, char, tuple) | [Asas Bahasa › BAB 2: Jenis Skalar](asas_bahasa.md#bab-2-jenis-skalar-) | [Asas Bahasa › BAB 3: Jenis Majmuk](asas_bahasa.md#bab-3-jenis-majmuk-), [Nombor Besar & Overflow › BAB 1: Pilih Saiz daripada Nombor Terbesar](large_numbers.md#bab-1-pilih-saiz-daripada-nombor-terbesar-) |
| Fungsi, statement vs expression | [Asas Bahasa › BAB 4: Fungsi](asas_bahasa.md#bab-4-fungsi-) | [Head First Rust (Lawatan Pantas) › BAB 3: Fungsi dan Aliran](head-first.md#bab-3-fungsi-dan-aliran-) |
| Control flow (`if`, `loop`, `while`, `for`, label) | [Asas Bahasa › BAB 5: Aliran Kawalan](asas_bahasa.md#bab-5-aliran-kawalan-) | [Match & Pattern Matching](match_advanced.md) |
| Simbol & keutamaan operator | [Special Symbols › 2. Siapa Dahulu? Keutamaan Operator](special_symbols.md#2-siapa-dahulu-keutamaan-operator-) | [Special Symbols › 3. Datang dari PHP](special_symbols.md#3-datang-dari-php-) |
| Baca mesej error compiler | [Debugging & Baca Error Compiler › TAHAP 2: Baca Mesej Error Compiler](debugging_guide.md#tahap-2-baca-mesej-error-compiler-) | [Glosari](glosari.md) |
| Stack vs heap | [Ownership › BAB 1: Memory Asas  Stack vs Heap](ownership.md#bab-1-memory-asas--stack-vs-heap-) | [Move vs Copy (Pendalaman) › BAB 1: Ulang Kaji  Stack vs Heap](move_vs_copy.md#bab-1-ulang-kaji--stack-vs-heap-) |
| 3 peraturan ownership | [Ownership › BAB 2: Ownership Rules (3 Peraturan)](ownership.md#bab-2-ownership-rules-3-peraturan-) | — |
| Move, Copy & Clone | [Ownership › BAB 3: Move  Pindah Ownership](ownership.md#bab-3-move--pindah-ownership-) | [Move vs Copy (Pendalaman)](move_vs_copy.md), [Clone vs Alternatif](clone_vs_alternatives.md) |
| Partial move | [Move vs Copy (Pendalaman) › BAB 9: Partial Move & Workarounds](move_vs_copy.md#bab-9-partial-move--workarounds-) | — |
| Borrowing: `&` dan `&mut` | [Ownership › BAB 7: Borrow  Pinjam dengan &](ownership.md#bab-7-borrow--pinjam-dengan--) | [References & Lifetimes › BAB 2: Dari Borrow ke Lifetime](references_lifetimes.md#bab-2-dari-borrow-ke-lifetime-) |
| Borrow checker menolak kod: apa perlu ditanya | [Ownership › Lima Soalan Sebelum Menulis .clone()](ownership.md#lima-soalan-sebelum-menulis-clone) | [Clone vs Alternatif › BAB 9: Decision Flowchart](clone_vs_alternatives.md#bab-9-decision-flowchart-) |
| Dangling reference | [Ownership › BAB 9: Dangling Reference](ownership.md#bab-9-dangling-reference-) | — |
| Slice (`&str`, `&[T]`) | [References & Lifetimes › BAB 3: Slice References](references_lifetimes.md#bab-3-slice-references-) | [Array › BAB 4: Slice  Jambatan Array & Vec](array.md#bab-4-slice--jambatan-array--vec-), [Vector › BAB 5: Slice  Pandang Dalam Vec](vector.md#bab-5-slice--pandang-dalam-vec-) |
| String vs `&str`, UTF-8 | [String vs &str](strings.md) | [Type Conversions › BAB 5: Teks  Nilai](type_conversions.md#bab-5-teks--nilai-) |
| Struct, `impl`, method | [Struct & Enum › BAB 2: Struct Methods dengan impl](struct_enum.md#bab-2-struct-methods-dengan-impl-) | — |
| Enum dengan data | [Struct & Enum › BAB 5: Enum dengan Data](struct_enum.md#bab-5-enum-dengan-data-) | — |
| `match` & exhaustiveness | [Match & Pattern Matching › BAB 1: match Asas & Exhaustive](match_advanced.md#bab-1-match-asas--exhaustive-) | — |
| Guard & binding `@` | [Match & Pattern Matching › BAB 4: Guards  if dalam match](match_advanced.md#bab-4-guards--if-dalam-match-) | [Match & Pattern Matching › BAB 5: Binding   Operator](match_advanced.md#bab-5-binding---operator-) |
| Susunan lengan `match`, `unreachable_patterns` | [Match & Pattern Matching › BAB 2: Susunan Lengan](match_advanced.md#bab-2-susunan-lengan-) | [Match & Pattern Matching › Ralat 4: amaran  lengan tidak boleh dicapai (dan bug sebenar!)](match_advanced.md#ralat-4-amaran--lengan-tidak-boleh-dicapai-dan-bug-sebenar) |
| `match` pada tuple (jadual keputusan) | [Match & Pattern Matching › Dua Nilai Serentak](match_advanced.md#dua-nilai-serentak) | — |
| `if let`, `while let`, `let else`, if-let chain | [if let, while let, let else](if_let.md) | [Match & Pattern Matching › Dari Salah ke Betul: 6 Ralat Pattern Biasa](match_advanced.md#-dari-salah-ke-betul-6-ralat-pattern-biasa) |
| Destructuring | [Destructuring](destructuring.md) | — |
| Module, `pub`, `use` | [Modules & Struktur Projek](modules_project_structure.md) | — |
| Cargo workspace | [Cargo & Projek › BAHAGIAN 7: Workspace](cargo.md#bahagian-7-workspace-) | [Modules & Struktur Projek › BAB 8: Workspace  Projek Besar](modules_project_structure.md#bab-8-workspace--projek-besar-), [Struktur Aplikasi › STRUKTUR 4: Workspace Besar](struktur_aplikasi.md#struktur-4-workspace-besar-) |

## Tahap 2 · Pertengahan

| Konsep | Bab canonical | Lihat juga |
|---|---|---|
| Pilih collection yang sesuai | [Collections: Peta Besar › Carta Pilihan Pantas](collection.md#carta-pilihan-pantas) | [Rust Ownership Decision Tree](rust_ownership_tree.md) |
| `Vec<T>`, `len` vs `capacity` | [Vector](vector.md) | [Vector › BAB 6: len vs capacity](vector.md#bab-6-len-vs-capacity-) |
| Susun (`sort`) & `binary_search` | [Vector › BAB 7: Susun dan Cari](vector.md#bab-7-susun-dan-cari-) | [Teknik Array PHP → Rust › BAB 3: Susun Ikut Beberapa Lajur](array_techniques.md#bab-3-susun-ikut-beberapa-lajur-) |
| Buang item dengan selamat (`retain`, `drain`) | [Vector › BAB 2: Tambah dan Buang](vector.md#bab-2-tambah-dan-buang-) | — |
| Array `[T; N]` vs `Vec<T>` | [Array › Array vs Vec  Bila Guna Yang Mana?](array.md#array-vs-vec--bila-guna-yang-mana) | [Vector](vector.md) |
| Grid 2D (baris, lajur, jiran) | [Array › BAB 5: Grid  Baris dan Lajur](array.md#bab-5-grid--baris-dan-lajur-) | — |
| Const generic | [Array › BAB 6: Const Generic  Fungsi untuk Semua Panjang](array.md#bab-6-const-generic--fungsi-untuk-semua-panjang-) | [Generics](generics.md) |
| Teknik array PHP → Rust | [Teknik Array PHP → Rust](array_techniques.md) | [Cheat Sheet (PHP → Rust) › 9. Arrays](cheat-sheet.md#9-arrays) |
| Gabung tetapan (`array_merge`, `+`, `extend`) | [Teknik Array PHP → Rust › BAB 5: Gabung  Empat Cara, Empat Jawapan](array_techniques.md#bab-5-gabung--empat-cara-empat-jawapan-) | — |
| Baris `id`/`induk` menjadi pokok | [Teknik Array PHP → Rust › BAB 7: Baris Rata Menjadi Pokok](array_techniques.md#bab-7-baris-rata-menjadi-pokok-) | — |
| `HashMap` & Entry API | [HashMap › BAB 5: Entry API  Pattern Paling Power](hashmap.md#bab-5-entry-api--pattern-paling-power-) | — |
| Reka kunci: teks, `enum`, struct, tuple | [HashMap › BAB 3: Kunci  Apa Maksud Sama](hashmap.md#bab-3-kunci--apa-maksud-sama-) | [Derive › Custom Hash  Bila Nak Hash Sebahagian Field](derive_guide.md#custom-hash--bila-nak-hash-sebahagian-field) |
| Cache dalam ingatan | [HashMap › BAB 7: Cache](hashmap.md#bab-7-cache-) | [Redis Integration](redis_integration.md) |
| Hasher & `with_capacity` | [HashMap › BAB 8: HashMap Performance](hashmap.md#bab-8-hashmap-performance-) | [Benchmarking & Profiling](benchmarking.md) |
| `HashSet` & operasi set | [HashSet › BAB 2: Operasi Set](hashsets.md#bab-2-operasi-set-) | [Collections: Peta Besar › BAB 5: Set: Ada, atau Tiada?](collection.md#bab-5-set-ada-atau-tiada-) |
| Semak izin: mana-mana atau semua | [HashSet › BAB 3: Mana-mana, atau Semua?](hashsets.md#bab-3-mana-mana-atau-semua-) | [Web Security › Role-Based Access Control](web_security.md#role-based-access-control) |
| `BTreeMap` / `BTreeSet` | [Collections: Peta Besar › BAB 4: BTreeMap: Peta yang Tersusun](collection.md#bab-4-btreemap-peta-yang-tersusun-) | — |
| `VecDeque` & queue | [Queue › BAB 1: Dua Hujung](queue_operations.md#bab-1-dua-hujung-) | [Collections: Peta Besar › BAB 2: Senarai: Vec dan VecDeque](collection.md#bab-2-senarai-vec-dan-vecdeque-) |
| Giliran berhad (backpressure) | [Queue › BAB 3: Apabila Penuh](queue_operations.md#bab-3-apabila-penuh-) | [Async Rust Lanjutan › Had Keserentakan dan Backpressure](async_rust_guide.md#had-keserentakan-dan-backpressure) |
| N yang terkini, tetingkap bergerak | [Queue › BAB 4: Tetingkap Bergerak](queue_operations.md#bab-4-tetingkap-bergerak-) | — |
| BFS (langkah paling sedikit) | [Queue › BAB 5: BFS: Laluan Paling Sedikit Langkah](queue_operations.md#bab-5-bfs-laluan-paling-sedikit-langkah-) | [BinaryHeap › BAB 6: Laluan Terpendek](binaryheap.md#bab-6-laluan-terpendek-) |
| Cuba semula, *dead letter* | [Queue › BAB 7: Kerja yang Gagal](queue_operations.md#bab-7-kerja-yang-gagal-) | [Async/Await Asas › Retry dengan Backoff](async.md#retry-dengan-backoff) |
| `BinaryHeap` & priority queue | [BinaryHeap › BAB 1: Yang di Atas Sahaja](binaryheap.md#bab-1-yang-di-atas-sahaja-) | — |
| Keutamaan sendiri: `Ord`, `Reverse`, seri | [BinaryHeap › BAB 3: Keutamaan Anda Sendiri](binaryheap.md#bab-3-keutamaan-anda-sendiri-) | [Derive](derive_guide.md) |
| Top-K (sepuluh terbaik) | [BinaryHeap › BAB 5: Sepuluh Terbaik daripada Sejuta](binaryheap.md#bab-5-sepuluh-terbaik-daripada-sejuta-) | — |
| Laluan terpendek (Dijkstra) | [BinaryHeap › BAB 6: Laluan Terpendek](binaryheap.md#bab-6-laluan-terpendek-) | — |
| Linked list: `Option<Box<Nod>>`, `take()` | [Linked List › BAB 1: Satu Nod, Satu Pemilik](linkedlists.md#bab-1-satu-nod-satu-pemilik-) | [Smart Pointers](smart_pointers.md) |
| Stack habis semasa `Drop` | [Linked List › BAB 3: Buang dengan Gelung](linkedlists.md#bab-3-buang-dengan-gelung-) | — |
| Nod dalam `Vec` (pautan index) | [Linked List › Vec dan Index](linkedlists.md#vec-dan-index) | — |
| `LinkedList` atau `VecDeque`? | [Linked List › BAB 6: Bila Ia Berbaloi](linkedlists.md#bab-6-bila-ia-berbaloi-) | [Collections: Peta Besar › BAB 7: Kos: Teori dan Ukuran](collection.md#bab-7-kos-teori-dan-ukuran-) |
| Cache LRU | [Linked List › Makmal: Cache LRU](linkedlists.md#-makmal-cache-lru) | — |
| Integer overflow (checked/saturating/wrapping) | [Nombor Besar & Overflow › BAB 2: Empat Jawapan Apabila Tidak Muat](large_numbers.md#bab-2-empat-jawapan-apabila-tidak-muat-) | [Asas Bahasa › Overflow: Bila Nombor Melebihi Had](asas_bahasa.md#overflow-bila-nombor-melebihi-had) |
| Overflow di tengah pengiraan (purata, peratus) | [Nombor Besar & Overflow › BAB 3: Perangkap di Tengah Pengiraan](large_numbers.md#bab-3-perangkap-di-tengah-pengiraan-) | — |
| ID besar dalam JSON (2⁵³) | [Nombor Besar & Overflow › BAB 4: Nombor yang Keluar dari Rust](large_numbers.md#bab-4-nombor-yang-keluar-dari-rust-) | [Serde (JSON/TOML)](serde.md) |
| `BigUint` (tiada had) | [Nombor Besar & Overflow › BAB 7: BigUint: Tiada Had](large_numbers.md#bab-7-biguint-tiada-had-) | — |
| Ketepatan float | [Nombor Besar & Overflow › BAB 5: Float: Hampir, Bukan Tepat](large_numbers.md#bab-5-float-hampir-bukan-tepat-) | [Currency Handling](currency_handling_rust.md) |
| Kenapa tiada null | [Null vs Rust › BAB 1: Satu Null, Banyak Maksud](null_vs_rust.md#bab-1-satu-null-banyak-maksud-) | — |
| `??`, `?:`, `?->`, `isset` dalam Rust | [Null vs Rust › BAB 3: Terjemah ??, ?:, ?-> dan isset](null_vs_rust.md#bab-3-terjemah-----dan-isset-) | [Cheat Sheet (PHP → Rust)](cheat-sheet.md) |
| `None` dalam bandingan, susunan dan purata | [Null vs Rust › BAB 4: None dalam Bandingan dan Kiraan](null_vs_rust.md#bab-4-none-dalam-bandingan-dan-kiraan-) | — |
| Semak di sempadan (`Option` di luar, `T` di dalam) | [Null vs Rust › BAB 5: Semak Sekali, di Sempadan](null_vs_rust.md#bab-5-semak-sekali-di-sempadan-) | — |
| Medan tiada lawan `null` dalam JSON (PATCH) | [Null vs Rust › JSON: Tiada, atau null?](null_vs_rust.md#json-tiada-atau-null) | [Serde (JSON/TOML)](serde.md) |
| `NULL` dalam SQL | [Null vs Rust › SQL: NULL Bukan Nilai](null_vs_rust.md#sql-null-bukan-nilai) | [CRUD](crud.md) |
| Anti-pattern `Option` | [Null vs Rust › BAB 8: Anti-pattern](null_vs_rust.md#bab-8-anti-pattern-) | — |
| `Option<T>` & method-methodnya | [Option & Result › A4: Method-method Option Penting](option_result.md#a4-method-method-option-penting) | — |
| Saiz `Option<&T>` & `#[must_use]` | [Option & Result › Di Bawah Tabir](option_result.md#-di-bawah-tabir) | — |
| `Result<T, E>` | [Option & Result › Option & Result dalam Rust  Nota Lengkap & Dikembangkan](option_result.md#-option--result-dalam-rust--nota-lengkap--dikembangkan) | — |
| Operator `?` | [Option & Result › B4: Operator ?  Cara Idiomatik](option_result.md#b4-operator---cara-idiomatik) | [Error Handling › From Trait untuk Error Conversion](error_handling.md#from-trait-untuk-error-conversion), [Option & Result › Ralat 5: E0277  ? tidak dapat menukar jenis ralat](option_result.md#ralat-5-e0277---tidak-dapat-menukar-jenis-ralat) |
| Bila `unwrap`/`expect` boleh diterima | [unwrap vs ? › BAB 2: unwrap(), expect(), dan panic!](unwrap_vs_question_mark.md#bab-2-unwrap-expect-dan-panic-) | — |
| `panic!` | [Error Handling › BAB 1: panic! & Unrecoverable Errors](error_handling.md#bab-1-panic--unrecoverable-errors-) | — |
| Jenis ralat sendiri, `thiserror` & `anyhow` | [Error Handling › BAB 7: thiserror & anyhow](error_handling.md#bab-7-thiserror--anyhow-) | [Error Handling › BAB 6: Custom Error Types](error_handling.md#bab-6-custom-error-types-) |
| Strategi ralat mengikut lapisan | [unwrap vs ? › BAB 7: Strategi Mengikut Lapisan](unwrap_vs_question_mark.md#bab-7-strategi-mengikut-lapisan-) | [Axum Guide › AppError dengan IntoResponse](axum_guide.md#apperror-dengan-intoresponse) |
| Ralat dalam gelung: langkau atau henti | [unwrap vs ? › BAB 4: Bila ? Salah](unwrap_vs_question_mark.md#bab-4-bila--salah-) | — |
| Semak dahulu, kemudian ubah | [unwrap vs ? › Di Antara Dua Perubahan](unwrap_vs_question_mark.md#di-antara-dua-perubahan) | — |
| Ralat yang disenyapkan (`.ok()`, `unwrap_or`) | [unwrap vs ? › BAB 5: Ralat yang Disenyapkan](unwrap_vs_question_mark.md#bab-5-ralat-yang-disenyapkan-) | — |
| Kod keluar, `ExitCode` | [unwrap vs ? › BAB 6: Hujung Program](unwrap_vs_question_mark.md#bab-6-hujung-program-) | — |
| Lint `unwrap_used` | [unwrap vs ? › BAB 8: Audit Kod Lama](unwrap_vs_question_mark.md#bab-8-audit-kod-lama-) | [Cargo & Projek](cargo.md) |
| Generics & trait bound | [Generics](generics.md) | [Generics › BAB 3: Trait Bound  T Mesti Boleh...](generics.md#bab-3-trait-bound--t-mesti-boleh-) |
| Trait & default method | [Trait System › BAB 1: Trait Asas & Default Methods](trait_system.md#bab-1-trait-asas--default-methods-) | [Advanced Traits](advanced_traits.md) |
| Associated type | [Trait System › BAB 2: Associated Types vs Generic Parameters](trait_system.md#bab-2-associated-types-vs-generic-parameters-) | — |
| Blanket implementation | [Trait System › BAB 4: Blanket Implementations](trait_system.md#bab-4-blanket-implementations-) | — |
| Static vs dynamic dispatch, `dyn Trait` | [Trait System › BAB 5: Static Dispatch vs Dynamic Dispatch](trait_system.md#bab-5-static-dispatch-vs-dynamic-dispatch-) | — |
| Object safety | [Trait System › BAB 6: Object Safety](trait_system.md#bab-6-object-safety-) | — |
| `#[derive]` | [Derive](derive_guide.md) | — |
| `as`, `From`/`Into`, `TryFrom` | [Type Conversions](type_conversions.md) | — |
| `as` dan nilai yang terpotong | [Type Conversions › BAB 2: as: Pantas dan Senyap](type_conversions.md#bab-2-as-pantas-dan-senyap-) | [Asas Bahasa › Integer](asas_bahasa.md#integer) |
| Newtype yang disahkan (`TryFrom`, medan peribadi) | [Type Conversions › Semak Sekali, Percaya Selamanya](type_conversions.md#semak-sekali-percaya-selamanya) | — |
| `FromStr` & `parse()` | [Type Conversions › BAB 5: Teks  Nilai](type_conversions.md#bab-5-teks--nilai-) | — |
| Deref coercion, `AsRef` | [Type Conversions › BAB 6: Coercion dan AsRef](type_conversions.md#bab-6-coercion-dan-asref-) | [Smart Pointers › Implement Deref](smart_pointers.md#implement-deref) |
| Bait ↔ nombor (endian) | [Type Conversions › BAB 7: Bait  Nombor](type_conversions.md#bab-7-bait--nombor-) | — |
| Enum ↔ nombor | [Type Conversions › Enum  Nombor](type_conversions.md#enum--nombor) | — |
| Closure & `move` | [Closures & Iterators › BAB 2: Closure Menangkap Variable](closures_iterators.md#bab-2-closure-menangkap-variable-) | [Syntax Tradeoffs › BAB 9: Closures  Tiga Jenis yang Mengelirukan](syntax_tradeoffs.md#bab-9-closures--tiga-jenis-yang-mengelirukan-) |
| Iterator & sifat malas (lazy) | [Closures & Iterators › BAB 6: Iterator Itu Malas (Lazy)](closures_iterators.md#bab-6-iterator-itu-malas-lazy-) | [Chaining & Idiomatic](chaining_idiomatic.md) |
| `size_hint` & alokasi `collect()` | [Chaining & Idiomatic › Di Bawah Tabir](chaining_idiomatic.md#-di-bawah-tabir) | — |
| `Box`, `Rc`, `Arc`, `Weak` | [Smart Pointers](smart_pointers.md) | [Rust Ownership Decision Tree](rust_ownership_tree.md) |
| Kitaran `Rc`, `upgrade()`, `new_cyclic` | [Smart Pointers › BAB 6: Weak<T>  Elak Reference Cycle](smart_pointers.md#bab-6-weakt--elak-reference-cycle-) | [Linked List › Rc ke Dua-dua Arah: Bocor](linkedlists.md#rc-ke-dua-dua-arah-bocor) |
| `Rc::get_mut`, `Rc::make_mut`, `Rc::try_unwrap` | [Smart Pointers › BAB 4: Mengubah Isi Rc](smart_pointers.md#bab-4-mengubah-isi-rc-) | [Smart Pointers › BAB 5: Mengambil Semula Isinya](smart_pointers.md#bab-5-mengambil-semula-isinya-) |
| `Cow` (clone on write) | [Smart Pointers › BAB 7: Cow<T>  Clone on Write](smart_pointers.md#bab-7-cowt--clone-on-write-) | [Clone vs Alternatif › BAB 6: Alternatif 4  Cow<T>  Clone On Write](clone_vs_alternatives.md#bab-6-alternatif-4--cowt--clone-on-write-) |
| `Cell` & `RefCell` | [Interior Mutability](interior_mutability.md) | — |
| Pinjaman `RefCell`/`Mutex` yang hidup terlalu lama | [Interior Mutability › BAB 3: Pinjaman yang Hidup Terlalu Lama](interior_mutability.md#bab-3-pinjaman-yang-hidup-terlalu-lama-) | [Drop & Lifecycle › BAB 6: Mutex Lock  Deadlock dari Scope Salah](drop_lifecycle.md#bab-6-mutex-lock--deadlock-dari-scope-salah-) |
| Memulangkan `Ref` (`Ref::map`) | [Interior Mutability › Pinjaman yang Dipulangkan](interior_mutability.md#pinjaman-yang-dipulangkan) | — |
| Kemas kini yang hilang antara dua `lock()` | [Interior Mutability › Dua Kunci yang Betul, Satu Kiraan yang Salah](interior_mutability.md#dua-kunci-yang-betul-satu-kiraan-yang-salah) | — |
| `OnceLock` & `LazyLock` | [Interior Mutability › BAB 7: OnceCell & OnceLock](interior_mutability.md#bab-7-oncecell--oncelock-) | [Interior Mutability › BAB 8: LazyCell & LazyLock](interior_mutability.md#bab-8-lazycell--lazylock-) |
| RAII & trait `Drop` | [Drop & Lifecycle](drop_lifecycle.md) | — |
| Susunan drop | [Drop & Lifecycle › BAB 3: Drop Order  Siapa Di-drop Dulu?](drop_lifecycle.md#bab-3-drop-order--siapa-di-drop-dulu-) | — |
| *Drop glue* & pembersihan semasa panic | [Drop & Lifecycle › Di Bawah Tabir](drop_lifecycle.md#-di-bawah-tabir) | — |
| `BufWriter` dan ralat yang hilang semasa drop | [Drop & Lifecycle › BAB 5: File Handle  Bila Ia Ditutup?](drop_lifecycle.md#bab-5-file-handle--bila-ia-ditutup-) | [File Operations › BufReader & BufWriter: Kurangkan Perjalanan](file_operations.md#bufreader--bufwriter-kurangkan-perjalanan) |
| Guard batal/sah (rollback secara lalai) | [Drop & Lifecycle › BAB 8: Guard Pattern](drop_lifecycle.md#bab-8-guard-pattern-) | — |
| Bila `Drop` tidak berjalan (`process::exit`, abort) | [Drop & Lifecycle › BAB 10: Bila Drop Tidak Berjalan](drop_lifecycle.md#bab-10-bila-drop-tidak-berjalan-) | — |
| Kos `clone()` & alternatifnya | [Clone vs Alternatif](clone_vs_alternatives.md) | [Clone dalam Hot Path (Ukur & Refactor)](clone_bottleneck_refactor.md) |
| Unit test | [Unit Testing](unit_testing.md) | — |
| Ujian lemah & mutasi (adakah ujian boleh merah?) | [Unit Testing › BAHAGIAN 10: Ujian untuk Ujian Anda](unit_testing.md#bahagian-10-ujian-untuk-ujian-anda-) | — |
| Fixture, ujian jadual, `#[track_caller]` | [Unit Testing › BAHAGIAN 3: Test Helpers & Fixtures](unit_testing.md#bahagian-3-test-helpers--fixtures-) | — |
| Ujian yang saling mengganggu | [Unit Testing › BAHAGIAN 4: Setup & Teardown](unit_testing.md#bahagian-4-setup--teardown-) | — |
| Apa yang `cargo test` bina, tangkapan output | [Unit Testing › Di Bawah Tabir](unit_testing.md#-di-bawah-tabir) | — |
| Property testing (`proptest`) | [Unit Testing › Periksa Sifat, Bukan Contoh](unit_testing.md#periksa-sifat-bukan-contoh) | — |
| Integration test | [Unit Testing › BAHAGIAN 7: Integration Tests](unit_testing.md#bahagian-7-integration-tests-) | — |
| Doc test | [Unit Testing › BAHAGIAN 8: Doc Tests](unit_testing.md#bahagian-8-doc-tests-) | [Cargo & Projek › Doc Tests](cargo.md#doc-tests) |
| Dokumentasi (`///`, `cargo doc`) | [Cargo & Projek › Tulis Docs yang Baik](cargo.md#tulis-docs-yang-baik) | [Cargo & Projek › Buat Dokumentasi](cargo.md#buat-dokumentasi) |
| Mock & test double | [Unit Testing › BAHAGIAN 9: Mocking & Test Doubles](unit_testing.md#bahagian-9-mocking--test-doubles-) | — |
| Debugging (`dbg!`, debugger) | [Debugging & Baca Error Compiler](debugging_guide.md) | — |

## Tahap 3 · Lanjutan

| Konsep | Bab canonical | Lihat juga |
|---|---|---|
| Operator overloading | [Advanced Traits › BAB 1: Operator Overloading](advanced_traits.md#bab-1-operator-overloading-) | — |
| Supertrait, upcasting, `Any` | [Advanced Traits › BAB 5: Supertraits](advanced_traits.md#bab-5-supertraits-) | [Advanced Traits › Upcasting: Daripada dyn Syif kepada dyn Display](advanced_traits.md#upcasting-daripada-dyn-syif-kepada-dyn-display), [Advanced Traits › Kembali ke Jenis Asal dengan Any](advanced_traits.md#kembali-ke-jenis-asal-dengan-any) |
| Fully qualified syntax, method yang bertembung | [Advanced Traits › BAB 6: Nama yang Sama](advanced_traits.md#bab-6-nama-yang-sama-) | [Advanced Traits › Di Bawah Tabir: Bagaimana Titik Mencari Method](advanced_traits.md#-di-bawah-tabir-bagaimana-titik-mencari-method) |
| `PartialOrd`, susunan separa, `total_cmp` | [Advanced Traits › BAB 4: Susunan Separa](advanced_traits.md#bab-4-susunan-separa-) | [Derive › Custom Ordering](derive_guide.md#custom-ordering) |
| `Index` & `IndexMut` | [Advanced Traits › BAB 3: Index dengan Kunci Sendiri](advanced_traits.md#bab-3-index-dengan-kunci-sendiri-) | — |
| GAT & RPITIT | [Trait System › BAB 9: Advanced Trait Patterns](trait_system.md#bab-9-advanced-trait-patterns-) | — |
| `PhantomData` & marker trait | [Trait System › PhantomData  Ghost Type Parameters](trait_system.md#phantomdata--ghost-type-parameters) | [Trait System › BAB 8: Marker Traits](trait_system.md#bab-8-marker-traits-) |
| Orphan rule & newtype | [Orphan Rule](orphan_rule.md) | [Design Patterns › BAHAGIAN 5: Newtype Pattern](design_patterns.md#bahagian-5-newtype-pattern-) |
| Extension trait | [Orphan Rule › BAB 5: Cara Kerja Sekeliling 3: Extension Trait](orphan_rule.md#bab-5-cara-kerja-sekeliling-3-extension-trait-) | [Design Patterns › BAHAGIAN 9: Extension Trait](design_patterns.md#bahagian-9-extension-trait-) |
| Sealed trait | [Orphan Rule › Sealed Trait  Hadkan Siapa Boleh Implement](orphan_rule.md#sealed-trait--hadkan-siapa-boleh-implement) | [Trait System › BAB 8: Marker Traits](trait_system.md#bab-8-marker-traits-) |
| `macro_rules!` | [Macros Deklaratif](macros_declarative.md) | [Macros Deklaratif › BAB 10: Procedural Macro](macros_declarative.md#bab-10-procedural-macro-) |
| Fragment specifier (`$x:expr`, `$x:tt`) | [Macros Deklaratif › BAB 2: Fragment Specifiers](macros_declarative.md#bab-2-fragment-specifiers-) | — |
| Hujah macro dinilai dua kali | [Macros Deklaratif › BAB 4: Nilai Sekali Sahaja](macros_declarative.md#bab-4-nilai-sekali-sahaja-) | — |
| Hygiene macro | [Macros Deklaratif › BAB 5: Hygiene](macros_declarative.md#bab-5-hygiene-) | — |
| `#[macro_export]` & `$crate` | [Macros Deklaratif › BAB 8: Berkongsi Macro](macros_declarative.md#bab-8-berkongsi-macro-) | — |
| Procedural macro & custom derive | [Derive › BAHAGIAN 10: Custom Derive](derive_guide.md#bahagian-10-custom-derive-) | [Macros Deklaratif › BAB 10: Procedural Macro](macros_declarative.md#bab-10-procedural-macro-) |
| `unsafe` & raw pointer | [Unsafe Rust](unsafe_rust.md) | — |
| FFI (panggil C) | [Unsafe Rust › BAB 6: FFI: Bercakap dengan C dan PHP](unsafe_rust.md#bab-6-ffi-bercakap-dengan-c-dan-php-) | — |
| Panggil Rust daripada PHP | [Unsafe Rust › Dipanggil oleh PHP](unsafe_rust.md#dipanggil-oleh-php) | — |
| Undefined behavior & Miri | [Unsafe Rust › BAB 3: Undefined Behavior dan Miri](unsafe_rust.md#bab-3-undefined-behavior-dan-miri-) | [Data Race Detection › BAB 5: Miri, Penterjemah yang Curiga](data_race_detection.md#bab-5-miri-penterjemah-yang-curiga-) |
| `noalias`: kenapa dua `&mut` memberi jawapan salah | [Unsafe Rust › Di Bawah Tabir](unsafe_rust.md#-di-bawah-tabir) | — |
| `// SAFETY:` & API *sound* | [Unsafe Rust › BAB 5: API Selamat di Atas Kod Unsafe](unsafe_rust.md#bab-5-api-selamat-di-atas-kod-unsafe-) | [Unsafe Rust › BAB 4: Kontrak: unsafe fn dan // SAFETY:](unsafe_rust.md#bab-4-kontrak-unsafe-fn-dan--safety-) |
| `static mut` & penggantinya | [Unsafe Rust › BAB 7: static mut, dan Penggantinya](unsafe_rust.md#bab-7-static-mut-dan-penggantinya-) | — |
| `transmute` & `union` | [Unsafe Rust › BAB 9: transmute dan union](unsafe_rust.md#bab-9-transmute-dan-union-) | — |
| `GlobalAlloc` | [Unsafe Rust › GlobalAlloc: Mengira Peruntukan Memori](unsafe_rust.md#globalalloc-mengira-peruntukan-memori) | — |
| Thread, `spawn`, `join` | [Multithreading](multithreading.md) | — |
| `Arc<Mutex<T>>` & `RwLock` | [Multithreading › BAB 5: Mutex  Thread-Safe Mutability](multithreading.md#bab-5-mutex--thread-safe-mutability-) | [Interior Mutability › BAB 5: Mutex<T>  Thread-safe Mutability](interior_mutability.md#bab-5-mutext--thread-safe-mutability-) |
| `Mutex` beracun (*poisoning*) | [Multithreading › Mutex Poisoning](multithreading.md#mutex-poisoning) | — |
| Deadlock dua kunci | [Multithreading › Deadlock  Bahaya!](multithreading.md#deadlock--bahaya) | [Drop & Lifecycle › BAB 6: Mutex Lock  Deadlock dari Scope Salah](drop_lifecycle.md#bab-6-mutex-lock--deadlock-dari-scope-salah-) |
| Panic di dalam thread | [Multithreading › BAB 2: Nilai dan Panic](multithreading.md#bab-2-nilai-dan-panic-) | [Multithreading › Makmal: Dokumen yang Hilang](multithreading.md#-makmal-dokumen-yang-hilang) |
| `Condvar` & `Barrier` | [Multithreading › BAB 8: Condvar & Barrier](multithreading.md#bab-8-condvar--barrier-) | — |
| Channel (`std::sync::mpsc`) | [Multithreading › BAB 7: Channels  Komunikasi Antara Thread](multithreading.md#bab-7-channels--komunikasi-antara-thread-) | [Queue › BAB 6: Antara Thread](queue_operations.md#bab-6-antara-thread-) |
| Rayon (data parallelism) | [Multithreading › BAB 9: Thread Pool & Rayon](multithreading.md#bab-9-thread-pool--rayon-) | — |
| `Send` & `Sync` | [Data Race Detection › BAB 1: Garanti Compiler  Send & Sync](data_race_detection.md#bab-1-garanti-compiler--send--sync-) | [Trait System › BAB 7: Auto Traits  Send & Sync](trait_system.md#bab-7-auto-traits--send--sync-) |
| Data race lawan race condition | [Data Race Detection › BAB 2: Data Race lawan Race Condition](data_race_detection.md#bab-2-data-race-lawan-race-condition-) | [Interior Mutability › Dua Kunci yang Betul, Satu Kiraan yang Salah](interior_mutability.md#dua-kunci-yang-betul-satu-kiraan-yang-salah) |
| Semak-kemudian-buat (TOCTOU) & `try_update` | [Data Race Detection › BAB 3: Baiki Race Logik](data_race_detection.md#bab-3-baiki-race-logik-) | [Data Race Detection › Race di Luar Program](data_race_detection.md#race-di-luar-program) |
| Atomic & memory ordering | [Atomic & Cache › A3: Memory Ordering  Yang Paling Mengelirukan](atomic_cache.md#a3-memory-ordering--yang-paling-mengelirukan-) | — |
| `compare_exchange` (CAS) & ABA | [Atomic & Cache › A4: Compare-And-Swap (CAS)  Asas Lock-free](atomic_cache.md#a4-compare-and-swap-cas--asas-lock-free) | — |
| Susunan data & cache CPU (AoS/SoA) | [Atomic & Cache › B3: Susun Data Mengikut Cara Ia Dibaca](atomic_cache.md#b3-susun-data-mengikut-cara-ia-dibaca-) | [Struct & Enum › Di Bawah Tabir: Susun Atur Struct, Enum dan Niche](struct_enum.md#-di-bawah-tabir-susun-atur-struct-enum-dan-niche) |
| False sharing & cache line | [Atomic & Cache › B2: Cache Line & False Sharing](atomic_cache.md#b2-cache-line--false-sharing-) | — |
| ThreadSanitizer, Miri, Loom | [Data Race Detection › BAB 6: ThreadSanitizer, Pemerhati di Lapangan](data_race_detection.md#bab-6-threadsanitizer-pemerhati-di-lapangan-) | [Data Race Detection › BAB 5: Miri, Penterjemah yang Curiga](data_race_detection.md#bab-5-miri-penterjemah-yang-curiga-), [Data Race Detection › BAB 7: Loom, Cuba Semua Susunan](data_race_detection.md#bab-7-loom-cuba-semua-susunan-) |
| `async`/`.await` & Future asas | [Async/Await Asas › BAB 1: Future & async/await Asas](async.md#bab-1-future--asyncawait-asas-) | — |
| Runtime Tokio | [Async/Await Asas › BAB 2: Tokio Runtime](async.md#bab-2-tokio-runtime-) | [Async Rust Lanjutan › BAB 3: Executors dan Runtimes](async_rust_guide.md#bab-3-executors-dan-runtimes-) |
| `join!` & `select!` | [Async/Await Asas › BAB 4: join! & select!  Concurrent Execution](async.md#bab-4-join--select--concurrent-execution-) | [Async/Await Asas › Dari Salah ke Betul: 5 Ralat Async Biasa](async.md#-dari-salah-ke-betul-5-ralat-async-biasa) |
| `Semaphore`, `timeout`, retry | [Async/Await Asas › Semaphore  Hadkan Concurrency](async.md#semaphore--hadkan-concurrency) | [Async/Await Asas › Makmal: Pemproses Pesanan Serentak](async.md#-makmal-pemproses-pesanan-serentak) |
| `JoinSet` & task `'static + Send` | [Async Rust Lanjutan › Spawn Banyak Task & Kumpul Hasil](async_rust_guide.md#spawn-banyak-task--kumpul-hasil) | [Async Rust Lanjutan › Task Yatim](async_rust_guide.md#task-yatim), [Async/Await Asas › Ralat 3: E0373  task meminjam data tempatan](async.md#ralat-3-e0373--task-meminjam-data-tempatan) |
| Channel async | [Async/Await Asas › BAB 5: Channels  Komunikasi Antara Tasks](async.md#bab-5-channels--komunikasi-antara-tasks-) | [Async Rust Lanjutan › Aktor: Satu Task, Satu Pemilik](async_rust_guide.md#aktor-satu-task-satu-pemilik) |
| Polling & state machine Future | [Async Rust Lanjutan › State Machine di Bawah Tabir](async_rust_guide.md#state-machine-di-bawah-tabir) | — |
| `Pin` & `Unpin` | [Async Rust Lanjutan › Pin dan Unpin  Kenapa Future Perlu Dipin](async_rust_guide.md#pin-dan-unpin--kenapa-future-perlu-dipin) | [Async/Await Asas › Ralat 5: E0277  `PhantomPinned` cannot be unpinned dalam select!](async.md#ralat-5-e0277--phantompinned-cannot-be-unpinned-dalam-select) |
| Blocking dalam async, `spawn_blocking` | [Async Rust Lanjutan › BAB 4: Blocking Pitfalls](async_rust_guide.md#bab-4-blocking-pitfalls-) | — |
| Stream | [Async Rust Lanjutan › BAB 6: Streams dan Async Data Flow](async_rust_guide.md#bab-6-streams-dan-async-data-flow-) | — |
| Pembatalan future, *cancellation safe* | [Async Rust Lanjutan › BAB 7: Cancellation  Dibatalkan di Mana-mana .await](async_rust_guide.md#bab-7-cancellation--dibatalkan-di-mana-mana-await-) | [Async Rust Lanjutan › Uji Pembatalan](async_rust_guide.md#uji-pembatalan) |
| Cancellation & graceful shutdown | [Async Rust Lanjutan › BAB 8: Cancellation dan Graceful Shutdown](async_rust_guide.md#bab-8-cancellation-dan-graceful-shutdown-) | [Deployment, CI/CD & Troubleshooting › Graceful Shutdown](deployment.md#graceful-shutdown) |
| Testing kod async | [Async Rust Lanjutan › BAB 9: Testing Async Rust](async_rust_guide.md#bab-9-testing-async-rust-) | [Unit Testing › BAHAGIAN 6: Async Tests](unit_testing.md#bahagian-6-async-tests-) |
| Kesan & ukur clone dalam hot path | [Clone dalam Hot Path (Ukur & Refactor) › Cara Kesan Clone Bottleneck](clone_bottleneck_refactor.md#cara-kesan-clone-bottleneck) | [Clone dalam Hot Path (Ukur & Refactor) › Makmal: Ukur Sebelum Refactor](clone_bottleneck_refactor.md#-makmal-ukur-sebelum-refactor), [Benchmarking & Profiling › BAB 6: Profiling  Di Mana Masa Dihabiskan](benchmarking.md#bab-6-profiling--di-mana-masa-dihabiskan-) |
| Kira alokasi, ujian alokasi, `dhat` | [Clone dalam Hot Path (Ukur & Refactor) › Jadikan Ia Ujian](clone_bottleneck_refactor.md#jadikan-ia-ujian) | [Clone dalam Hot Path (Ukur & Refactor) › dhat: Baris Mana?](clone_bottleneck_refactor.md#dhat-baris-mana), [Unsafe Rust › GlobalAlloc: Mengira Peruntukan Memori](unsafe_rust.md#globalalloc-mengira-peruntukan-memori) |
| `thread::scope` (pinjam merentas thread) | [Multithreading › Pinjam Sahaja: thread::scope](multithreading.md#pinjam-sahaja-threadscope) | [Clone vs Alternatif › Ralat 2: E0373  thread meminjam data tempatan](clone_vs_alternatives.md#ralat-2-e0373--thread-meminjam-data-tempatan) |

## Tahap 4 · Production

| Konsep | Bab canonical | Lihat juga |
|---|---|---|
| Baca/tulis fail, atomic write | [File Operations](file_operations.md) | [File Operations › BAB 4: Tulis Fail Selamat  Atomic Write](file_operations.md#bab-4-tulis-fail-selamat--atomic-write-) |
| Laluan fail: `Path` & `PathBuf` | [File Operations › BAB 1: Path & PathBuf  Alamat, Bukan Teks](file_operations.md#bab-1-path--pathbuf--alamat-bukan-teks-) | [Deployment, CI/CD & Troubleshooting › Laluan Fail: Direktori Exe, Bukan Direktori Kerja](deployment.md#laluan-fail-direktori-exe-bukan-direktori-kerja) |
| Direktori, `read_dir`, `walkdir` | [File Operations › BAB 5: Direktori](file_operations.md#bab-5-direktori-) | — |
| Nama fail daripada pengguna (path traversal) | [File Operations › Nama Fail daripada Pengguna](file_operations.md#nama-fail-daripada-pengguna) | [Web Security › Sanitize Input](web_security.md#sanitize-input) |
| Semak kemudian guna (TOCTOU) pada fail | [File Operations › BAB 6: Semak Kemudian Guna](file_operations.md#bab-6-semak-kemudian-guna-) | [Data Race Detection › Race di Luar Program](data_race_detection.md#race-di-luar-program) |
| JSON dengan serde | [Serde (JSON/TOML)](serde.md) | [Derive](derive_guide.md), [Axum Guide](axum_guide.md) |
| Kunci yang salah eja diabaikan (`deny_unknown_fields`) | [Serde (JSON/TOML) › Diterima Tanpa Bising](serde.md#diterima-tanpa-bising) | [Configuration Management](config_management.md) |
| Enum dalam JSON (`tag`, `untagged`) | [Serde (JSON/TOML) › BAB 4: Enum  Salah Satu daripada Ini](serde.md#bab-4-enum--salah-satu-daripada-ini-) | — |
| Semak nilai semasa deserialize (`try_from`) | [Serde (JSON/TOML) › BAB 5: Nilai yang Tidak Masuk Akal](serde.md#bab-5-nilai-yang-tidak-masuk-akal-) | [Type Conversions](type_conversions.md) |
| Medan rahsia yang bocor dalam jawapan JSON | [Serde (JSON/TOML) › Rahsia: Dua Jenis, Bukan Satu Attribute](serde.md#rahsia-dua-jenis-bukan-satu-attribute) | [Web Security](web_security.md) |
| Konfigurasi (env, `.env`, config berlapis) | [Configuration Management](config_management.md) | [Serde (JSON/TOML) › TOML  Konfigurasi](serde.md#toml--konfigurasi), [Struktur Aplikasi › Konvensyen Fail .env](struktur_aplikasi.md#konvensyen-fail-env) |
| Rahsia dalam config (`secrecy`, `Debug` disorok) | [Configuration Management › BAB 4: Rahsia](config_management.md#bab-4-rahsia-) | [Web Security](web_security.md) |
| CSV | [CSV Manipulation](csv_manipulation.md) | [Serde (JSON/TOML)](serde.md) |
| Baris data yang rosak: buang, laporkan, atau berhenti | [CSV Manipulation › BAB 3: Data Kotor](csv_manipulation.md#bab-3-data-kotor-) | — |
| CSV dan Excel (BOM, `;`, formula) | [CSV Manipulation › BAB 4: Excel Masuk ke Bilik](csv_manipulation.md#bab-4-excel-masuk-ke-bilik-) | — |
| Tarikh, masa & zon waktu | [DateTime & Timezone](datetime_timezone.md) | [Serde (JSON/TOML)](serde.md) |
| "Hari ini" dan julat sehari dalam pangkalan data | [DateTime & Timezone › BAB 2: Hari Ini, di Mana?](datetime_timezone.md#bab-2-hari-ini-di-mana-) | — |
| Tambah bulan, umur, hari bekerja | [DateTime & Timezone › BAB 5: Kira](datetime_timezone.md#bab-5-kira-) | — |
| Jam yang dilangkau atau berulang (DST) | [DateTime & Timezone › BAB 6: Apabila Jam Melompat](datetime_timezone.md#bab-6-apabila-jam-melompat-) | — |
| Wang & mata wang | [Currency Handling](currency_handling_rust.md) | [Nombor Besar & Overflow › BAB 6: Decimal](large_numbers.md#bab-6-decimal-) |
| Pembundaran, cukai dan peratus | [Currency Handling › BAB 2: Bahagi Bermaksud Bundar](currency_handling_rust.md#bab-2-bahagi-bermaksud-bundar-) | — |
| Bahagi bil tanpa kehilangan sen | [Currency Handling › BAB 3: Agih Tanpa Kehilangan](currency_handling_rust.md#bab-3-agih-tanpa-kehilangan-) | — |
| Kadar tukaran | [Currency Handling › BAB 5: Tukar](currency_handling_rust.md#bab-5-tukar-) | — |
| TCP/UDP | [Networking](network_programming.md) | — |
| Had masa dan cuba semula | [Networking › BAB 3: Had Masa dan Kematian Senyap](network_programming.md#bab-3-had-masa-dan-kematian-senyap-) | [Async Rust Lanjutan](async_rust_guide.md) |
| HTTP client (`reqwest`) | [Networking › BAB 6: Klien HTTP dengan reqwest](network_programming.md#bab-6-klien-http-dengan-reqwest-) | — |
| TLS / HTTPS | [Networking › BAB 7: TLS: Siapa di Sebelah Sana?](network_programming.md#bab-7-tls-siapa-di-sebelah-sana-) | — |
| Axum: router, extractor, state | [Axum Guide](axum_guide.md) | — |
| Error HTTP (`IntoResponse`) | [Axum Guide › BAHAGIAN 6: Error Handling](axum_guide.md#bahagian-6-error-handling-) | — |
| Middleware Tower | [Axum Guide › BAHAGIAN 7: Middleware & Layer](axum_guide.md#bahagian-7-middleware--layer-) | — |
| Template HTML (Askama) | [Askama Templating](askama_guide.md) | [CRUD](crud.md) |
| Escape dalam URL, atribut dan skrip | [Askama Templating › BAB 6: Escape Bergantung pada Tempat](askama_guide.md#bab-6-escape-bergantung-pada-tempat-) | [Web Security](web_security.md) |
| Actix-web | [Actix Web Guide](actix_web_guide.md) | — |
| SQLx & prepared statement | [Prepared Statement (MySQLi → SQLx)](ps.md) | [CRUD](crud.md) |
| Jenis MySQL ke jenis Rust | [Prepared Statement (MySQLi → SQLx) › BAB 4: Nilai yang Kembali](ps.md#bab-4-nilai-yang-kembali-) | — |
| PHP dan Rust berkongsi satu pangkalan data (`NOW()`, `OR`) | [Prepared Statement (MySQLi → SQLx) › BAB 6: Dua Bahasa, Satu Pangkalan Data](ps.md#bab-6-dua-bahasa-satu-pangkalan-data-) | [DateTime & Timezone](datetime_timezone.md) |
| Aplikasi CRUD | [CRUD](crud.md) | — |
| Connection pool | [Drop & Lifecycle › Connection Pool RAII](drop_lifecycle.md#connection-pool-raii) | [Redis Integration › BAHAGIAN 5: Connection Pool dengan deadpool-redis](redis_integration.md#bahagian-5-connection-pool-dengan-deadpool-redis-) |
| Redis | [Redis Integration](redis_integration.md) | — |
| Session (tower-sessions, login/logout, session fixation) | [Session Management](session_management.md) | [Redis Integration › Pattern 2: Session Management](redis_integration.md#pattern-2-session-management), [Web Security › BAHAGIAN 1: Authentication  JWT & Session](web_security.md#bahagian-1-authentication--jwt--session-) |
| Authentication (JWT) | [Web Security › JWT Authentication](web_security.md#jwt-authentication) | — |
| Hash kata laluan (Argon2) | [Web Security › BAHAGIAN 2: Password Hashing yang Betul](web_security.md#bahagian-2-password-hashing-yang-betul-) | — |
| Authorization (RBAC) | [Web Security › BAHAGIAN 3: Authorization  RBAC](web_security.md#bahagian-3-authorization--rbac-) | — |
| SQL injection, XSS, CSRF | [Web Security › BAHAGIAN 5: SQL Injection Prevention](web_security.md#bahagian-5-sql-injection-prevention-) | [Web Security › BAHAGIAN 6: XSS Prevention](web_security.md#bahagian-6-xss-prevention-), [Web Security › BAHAGIAN 7: CSRF Protection](web_security.md#bahagian-7-csrf-protection-) |
| Rate limiting | [Web Security › BAHAGIAN 8: Rate Limiting & Brute Force](web_security.md#bahagian-8-rate-limiting--brute-force-) | [Redis Integration › Pattern 3: Rate Limiting](redis_integration.md#pattern-3-rate-limiting) |
| Logging & tracing | [Audit Trail & Logging › BAB 1: Log Asas dengan tracing](audit_trail_logging.md#bab-1-log-asas-dengan-tracing-) | [Debugging & Baca Error Compiler › TAHAP 3: Logging  Untuk Kod Yang Lebih Serius](debugging_guide.md#tahap-3-logging--untuk-kod-yang-lebih-serius-) |
| Audit trail | [Audit Trail & Logging › BAB 5: Audit Trail  Reka Bentuk](audit_trail_logging.md#bab-5-audit-trail--reka-bentuk-) | — |
| Audit dalam transaksi yang sama | [Audit Trail & Logging › BAB 6: Audit di Dalam Transaksi](audit_trail_logging.md#bab-6-audit-di-dalam-transaksi-) | [Prepared Statement (MySQLi → SQLx) › BAB 5: Menulis](ps.md#bab-5-menulis-) |
| Distributed tracing (OpenTelemetry) | [Audit Trail & Logging › BAB 9: Distributed Tracing](audit_trail_logging.md#bab-9-distributed-tracing-) | — |
| Struktur aplikasi production | [Struktur Aplikasi](struktur_aplikasi.md) | [Modules & Struktur Projek](modules_project_structure.md) |
| Design pattern dalam Rust | [Design Patterns](design_patterns.md) | [Idiomatic Rust](idiomatic_rust.md) |
| Kod pemula lawan kod senior (bentuk mudah dan ringkas) | [Kod Pemula vs Kod Senior](kod_pemula_vs_senior.md) | [Chaining & Idiomatic](chaining_idiomatic.md), [Idiomatic Rust](idiomatic_rust.md) |
| Deployment & CI/CD | [Deployment, CI/CD & Troubleshooting](deployment.md) | [Cargo & Projek › CI/CD dengan Cargo](cargo.md#cicd-dengan-cargo) |
| Health check (liveness vs readiness) | [Deployment, CI/CD & Troubleshooting › Liveness vs Readiness](deployment.md#liveness-vs-readiness) | — |
| Servis systemd / Windows | [Deployment, CI/CD & Troubleshooting › BAB 3: Jalankan sebagai Servis](deployment.md#bab-3-jalankan-sebagai-servis-) | [Audit Trail & Logging › systemd / Docker Log](audit_trail_logging.md#systemd--docker-log) |
| Benchmarking (criterion, divan, black_box) | [Benchmarking & Profiling](benchmarking.md) | [Cargo & Projek › BAHAGIAN 6: Cargo Profiles](cargo.md#bahagian-6-cargo-profiles-), [Clone dalam Hot Path (Ukur & Refactor) › Cara Kesan Clone Bottleneck](clone_bottleneck_refactor.md#cara-kesan-clone-bottleneck) |
| Profiling (samply, flamegraph) | [Benchmarking & Profiling › BAB 6: Profiling  Di Mana Masa Dihabiskan](benchmarking.md#bab-6-profiling--di-mana-masa-dihabiskan-) | [Clone dalam Hot Path (Ukur & Refactor) › Cara Kesan Clone Bottleneck](clone_bottleneck_refactor.md#cara-kesan-clone-bottleneck) |
| Troubleshooting production | [Deployment, CI/CD & Troubleshooting › BAB 7: Troubleshooting Production](deployment.md#bab-7-troubleshooting-production-) | [Debugging & Baca Error Compiler](debugging_guide.md) |

---

*Indeks ini dijana daripada data dalam skrip penyelenggara; setiap pautan seksyen disemak
semasa `mdbook build`. Jumpa pautan rosak atau konsep yang hilang? Buka isu di repo.*
