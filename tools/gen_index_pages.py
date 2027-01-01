"""Generate topic-index.md and projects.md for the belajar-rust mdBook.
Anchors are computed like mdBook 0.4 (normalize_id + duplicate suffix). Usage: python tools/gen_index_pages.py"""
import os, re, sys

book = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cache = {}

def strip_md(h):
    h = re.sub(r"(`+)(.+?)\1", lambda m: m.group(2).strip(), h)  # code spans (any backtick count) -> text
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)
    h = re.sub(r"(?<!\\)<[A-Za-z/][^>]*>", "", h)   # unescaped inline HTML is dropped by the renderer
    h = h.replace("\\", "").replace("*", "")
    return h.strip()

def norm(text):
    out = []
    for ch in text:
        if ch.isalnum() or ch in "_-": out.append(ch.lower())
        elif ch.isspace(): out.append("-")
    return "".join(out)

def headings(stem):
    if stem in _cache: return _cache[stem]
    res, seen, fence = [], {}, False
    for line in open(os.path.join(book, stem + ".md"), encoding="utf-8"):
        if line.startswith("```"): fence = not fence; continue
        if fence: continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if not m: continue
        text = strip_md(m.group(2)); base = norm(text)
        n = seen.get(base, 0); seen[base] = n + 1
        res.append((text, base if n == 0 else f"{base}-{n}"))
    _cache[stem] = res
    return res

def title(stem):
    """Short title as shown in SUMMARY.md (sidebar)."""
    import re as _re
    s = open(os.path.join(book, "SUMMARY.md"), encoding="utf-8").read()
    m = _re.search(r"\[([^\]]+)\]\(" + _re.escape(stem) + r"\.md\)", s)
    return m.group(1) if m else stem

def ref(stem, needle=None, label=None):
    """Link to chapter, or to the first heading containing `needle`."""
    if needle is None:
        return f"[{label or title(stem)}]({stem}.md)"
    for text, anchor in headings(stem):
        if needle.lower() in text.lower():
            return f"[{label or title(stem)} › {re.sub(r'[^\w`()<>&?!,.:/ -]+', '', text).strip()}]({stem}.md#{anchor})"
    raise SystemExit(f"heading not found: {stem} / {needle}")

PLANNED = "🚧 *bab/seksyen dirancang*"

# (konsep, canonical, [lihat juga])  canonical = ref(...) or PLANNED + ref
T1 = [
 ("Pasang Rust & program pertama", ref("head-first", "Setup"), [ref("tooling", "rustup")]),
 ("Editor, `cargo fmt`, `cargo clippy`", ref("tooling", "Trio Harian"), []),
 ("Cargo & `Cargo.toml`", ref("cargo", "Anatomy Cargo.toml"), [ref("tooling")]),
 ("Edition 2021 vs 2024", ref("tooling", "Edition"), []),
 ("Variables, mutability & shadowing", ref("asas_bahasa", "BAB 1: Pembolehubah"), [ref("head-first", "BAB 2: Nama dan Nilai")]),
 ("Jenis data asas (integer, float, bool, char, tuple)", ref("asas_bahasa", "BAB 2: Jenis Skalar"), [ref("asas_bahasa", "BAB 3: Jenis Majmuk"), ref("large_numbers", "BAB 1: Pilih Saiz")]),
 ("Fungsi, statement vs expression", ref("asas_bahasa", "BAB 4: Fungsi"), [ref("head-first", "BAB 3: Fungsi dan Aliran")]),
 ("Control flow (`if`, `loop`, `while`, `for`, label)", ref("asas_bahasa", "BAB 5: Aliran Kawalan"), [ref("match_advanced")]),
 ("Simbol & keutamaan operator", ref("special_symbols", "Keutamaan Operator"), [ref("special_symbols", "Datang dari PHP")]),
 ("Baca mesej error compiler", ref("debugging_guide", "Baca Mesej Error"), [ref("glosari")]),
 ("Stack vs heap", ref("ownership", "Stack vs Heap"), [ref("move_vs_copy", "Stack vs Heap")]),
 ("3 peraturan ownership", ref("ownership", "Ownership Rules"), []),
 ("Move, Copy & Clone", ref("ownership", "Move — Pindah"), [ref("move_vs_copy"), ref("clone_vs_alternatives")]),
 ("Partial move", ref("move_vs_copy", "Partial Move"), []),
 ("Borrowing: `&` dan `&mut`", ref("ownership", "Borrow — Pinjam"), [ref("references_lifetimes", "Dari Borrow ke Lifetime")]),
 ("Borrow checker menolak kod: apa perlu ditanya", ref("ownership", "Lima Soalan Sebelum"), [ref("clone_vs_alternatives", "Decision Flowchart")]),
 ("Dangling reference", ref("ownership", "Dangling Reference"), []),
 ("Slice (`&str`, `&[T]`)", ref("references_lifetimes", "Slice References"), [ref("array", "Slice — Jambatan"), ref("vector", "Slice — Pandang")]),
 ("String vs `&str`, UTF-8", ref("strings"), [ref("type_conversions", "BAB 5: Teks")]),
 ("Struct, `impl`, method", ref("struct_enum", "Struct Methods"), []),
 ("Enum dengan data", ref("struct_enum", "Enum dengan Data"), []),
 ("`match` & exhaustiveness", ref("match_advanced", "match Asas"), []),
 ("Guard & binding `@`", ref("match_advanced", "Guards"), [ref("match_advanced", "Binding")]),
 ("Susunan lengan `match`, `unreachable_patterns`", ref("match_advanced", "Susunan Lengan"), [ref("match_advanced", "Ralat 4")]),
 ("`match` pada tuple (jadual keputusan)", ref("match_advanced", "Dua Nilai Serentak"), []),
 ("`if let`, `while let`, `let else`, if-let chain", ref("if_let"), [ref("match_advanced", "Dari Salah ke Betul")]),
 ("Destructuring", ref("destructuring"), []),
 ("Module, `pub`, `use`", ref("modules_project_structure"), []),
 ("Cargo workspace", ref("cargo", "BAHAGIAN 7: Workspace"), [ref("modules_project_structure", "Workspace"), ref("struktur_aplikasi", "Workspace Besar")]),
]
T2 = [
 ("Pilih collection yang sesuai", ref("collection", "Carta Pilihan Pantas"), [ref("rust_ownership_tree")]),
 ("`Vec<T>`, `len` vs `capacity`", ref("vector"), [ref("vector", "len vs capacity")]),
 ("Susun (`sort`) & `binary_search`", ref("vector", "BAB 7: Susun dan Cari"), [ref("array_techniques", "BAB 3: Susun Ikut")]),
 ("Buang item dengan selamat (`retain`, `drain`)", ref("vector", "BAB 2: Tambah dan Buang"), []),
 ("Array `[T; N]` vs `Vec<T>`", ref("array", "Array vs Vec"), [ref("vector")]),
 ("Grid 2D (baris, lajur, jiran)", ref("array", "BAB 5: Grid"), []),
 ("Const generic", ref("array", "BAB 6: Const Generic"), [ref("generics")]),
 ("Teknik array PHP → Rust", ref("array_techniques"), [ref("cheat-sheet", "Arrays")]),
 ("Gabung tetapan (`array_merge`, `+`, `extend`)", ref("array_techniques", "BAB 5: Gabung"), []),
 ("Baris `id`/`induk` menjadi pokok", ref("array_techniques", "BAB 7: Baris Rata"), []),
 ("`HashMap` & Entry API", ref("hashmap", "BAB 5: Entry API"), []),
 ("Reka kunci: teks, `enum`, struct, tuple", ref("hashmap", "BAB 3: Kunci"), [ref("derive_guide", "Custom Hash")]),
 ("Cache dalam ingatan", ref("hashmap", "BAB 7: Cache"), [ref("redis_integration")]),
 ("Hasher & `with_capacity`", ref("hashmap", "BAB 8: HashMap Performance"), [ref("benchmarking")]),
 ("`HashSet` & operasi set", ref("hashsets", "BAB 2: Operasi Set"), [ref("collection", "BAB 5: Set")]),
 ("Semak izin: mana-mana atau semua", ref("hashsets", "BAB 3: Mana-mana"), [ref("web_security", "Role-Based Access Control")]),
 ("`BTreeMap` / `BTreeSet`", ref("collection", "BAB 4: BTreeMap"), []),
 ("`VecDeque` & queue", ref("queue_operations", "BAB 1: Dua Hujung"), [ref("collection", "BAB 2: Senarai")]),
 ("Giliran berhad (backpressure)", ref("queue_operations", "BAB 3: Apabila Penuh"), [ref("async_rust_guide", "Had Keserentakan")]),
 ("N yang terkini, tetingkap bergerak", ref("queue_operations", "BAB 4: Tetingkap"), []),
 ("BFS (langkah paling sedikit)", ref("queue_operations", "BAB 5: BFS"), [ref("binaryheap", "BAB 6: Laluan")]),
 ("Cuba semula, *dead letter*", ref("queue_operations", "BAB 7: Kerja"), [ref("async", "Retry dengan Backoff")]),
 ("`BinaryHeap` & priority queue", ref("binaryheap", "BAB 1: Yang di Atas"), []),
 ("Keutamaan sendiri: `Ord`, `Reverse`, seri", ref("binaryheap", "BAB 3: Keutamaan"), [ref("derive_guide")]),
 ("Top-K (sepuluh terbaik)", ref("binaryheap", "BAB 5: Sepuluh"), []),
 ("Laluan terpendek (Dijkstra)", ref("binaryheap", "BAB 6: Laluan"), []),
 ("Linked list: `Option<Box<Nod>>`, `take()`", ref("linkedlists", "BAB 1: Satu Nod"), [ref("smart_pointers")]),
 ("Stack habis semasa `Drop`", ref("linkedlists", "BAB 3: Buang"), []),
 ("Nod dalam `Vec` (pautan index)", ref("linkedlists", "Vec dan Index"), []),
 ("`LinkedList` atau `VecDeque`?", ref("linkedlists", "BAB 6: Bila"), [ref("collection", "BAB 7: Kos")]),
 ("Cache LRU", ref("linkedlists", "Makmal: Cache LRU"), []),
 ("Integer overflow (checked/saturating/wrapping)", ref("large_numbers", "BAB 2: Empat Jawapan"), [ref("asas_bahasa", "Overflow")]),
 ("Overflow di tengah pengiraan (purata, peratus)", ref("large_numbers", "BAB 3: Perangkap"), []),
 ("ID besar dalam JSON (2⁵³)", ref("large_numbers", "BAB 4: Nombor"), [ref("serde")]),
 ("`BigUint` (tiada had)", ref("large_numbers", "BAB 7: BigUint"), []),
 ("Ketepatan float", ref("large_numbers", "BAB 5: Float"), [ref("currency_handling_rust")]),
 ("Kenapa tiada null", ref("null_vs_rust", "BAB 1: Satu Null"), []),
 ("`??`, `?:`, `?->`, `isset` dalam Rust", ref("null_vs_rust", "BAB 3: Terjemah"), [ref("cheat-sheet")]),
 ("`None` dalam bandingan, susunan dan purata", ref("null_vs_rust", "BAB 4: None"), []),
 ("Semak di sempadan (`Option` di luar, `T` di dalam)", ref("null_vs_rust", "BAB 5: Semak"), []),
 ("Medan tiada lawan `null` dalam JSON (PATCH)", ref("null_vs_rust", "JSON: Tiada"), [ref("serde")]),
 ("`NULL` dalam SQL", ref("null_vs_rust", "SQL: "), [ref("crud")]),
 ("Anti-pattern `Option`", ref("null_vs_rust", "BAB 8: Anti-pattern"), []),
 ("`Option<T>` & method-methodnya", ref("option_result", "Method-method Option"), []),
 ("Saiz `Option<&T>` & `#[must_use]`", ref("option_result", "Di Bawah Tabir"), []),
 ("`Result<T, E>`", ref("option_result", "Result"), []),
 ("Operator `?`", ref("option_result", "Operator ?"), [ref("error_handling", "From Trait untuk Error Conversion"), ref("option_result", "Ralat 5")]),
 ("Bila `unwrap`/`expect` boleh diterima", ref("unwrap_vs_question_mark", "unwrap(), expect(), dan panic!"), []),
 ("`panic!`", ref("error_handling", "panic!"), []),
 ("Jenis ralat sendiri, `thiserror` & `anyhow`", ref("error_handling", "BAB 7: thiserror & anyhow"), [ref("error_handling", "Custom Error Types")]),
 ("Strategi ralat mengikut lapisan", ref("unwrap_vs_question_mark", "BAB 7: Strategi"), [ref("axum_guide", "AppError dengan")]),
 ("Ralat dalam gelung: langkau atau henti", ref("unwrap_vs_question_mark", "BAB 4: Bila"), []),
 ("Semak dahulu, kemudian ubah", ref("unwrap_vs_question_mark", "Di Antara Dua Perubahan"), []),
 ("Ralat yang disenyapkan (`.ok()`, `unwrap_or`)", ref("unwrap_vs_question_mark", "BAB 5: Ralat"), []),
 ("Kod keluar, `ExitCode`", ref("unwrap_vs_question_mark", "BAB 6: Hujung"), []),
 ("Lint `unwrap_used`", ref("unwrap_vs_question_mark", "BAB 8: Audit"), [ref("cargo")]),
 ("Generics & trait bound", ref("generics"), [ref("generics", "Trait Bound")]),
 ("Trait & default method", ref("trait_system", "Trait Asas"), [ref("advanced_traits")]),
 ("Associated type", ref("trait_system", "Associated Types"), []),
 ("Blanket implementation", ref("trait_system", "Blanket Implementations"), []),
 ("Static vs dynamic dispatch, `dyn Trait`", ref("trait_system", "Static Dispatch vs Dynamic"), []),
 ("Object safety", ref("trait_system", "Object Safety"), []),
 ("`#[derive]`", ref("derive_guide"), []),
 ("`as`, `From`/`Into`, `TryFrom`", ref("type_conversions"), []),
 ("`as` dan nilai yang terpotong", ref("type_conversions", "BAB 2: as"), [ref("asas_bahasa", "Integer")]),
 ("Newtype yang disahkan (`TryFrom`, medan peribadi)", ref("type_conversions", "Semak Sekali"), []),
 ("`FromStr` & `parse()`", ref("type_conversions", "BAB 5: Teks"), []),
 ("Deref coercion, `AsRef`", ref("type_conversions", "BAB 6: Coercion"), [ref("smart_pointers", "Implement Deref")]),
 ("Bait ↔ nombor (endian)", ref("type_conversions", "BAB 7: Bait"), []),
 ("Enum ↔ nombor", ref("type_conversions", "Enum ↔ Nombor"), []),
 ("Closure & `move`", ref("closures_iterators", "Closure Menangkap"), [ref("syntax_tradeoffs", "Closures")]),
 ("Iterator & sifat malas (lazy)", ref("closures_iterators", "Iterator Itu Malas"), [ref("chaining_idiomatic")]),
 ("`size_hint` & alokasi `collect()`", ref("chaining_idiomatic", "Di Bawah Tabir"), []),
 ("`Box`, `Rc`, `Arc`, `Weak`", ref("smart_pointers"), [ref("rust_ownership_tree")]),
 ("Kitaran `Rc`, `upgrade()`, `new_cyclic`", ref("smart_pointers", "BAB 6: Weak"), [ref("linkedlists", "Rc ke Dua-dua Arah")]),
 ("`Rc::get_mut`, `Rc::make_mut`, `Rc::try_unwrap`", ref("smart_pointers", "BAB 4: Mengubah Isi"), [ref("smart_pointers", "BAB 5: Mengambil Semula")]),
 ("`Cow` (clone on write)", ref("smart_pointers", "Cow"), [ref("clone_vs_alternatives", "Cow")]),
 ("`Cell` & `RefCell`", ref("interior_mutability"), []),
 ("Pinjaman `RefCell`/`Mutex` yang hidup terlalu lama", ref("interior_mutability", "BAB 3: Pinjaman"), [ref("drop_lifecycle", "Mutex Lock")]),
 ("Memulangkan `Ref` (`Ref::map`)", ref("interior_mutability", "Pinjaman yang Dipulangkan"), []),
 ("Kemas kini yang hilang antara dua `lock()`", ref("interior_mutability", "Dua Kunci yang Betul"), []),
 ("`OnceLock` & `LazyLock`", ref("interior_mutability", "OnceCell & OnceLock"), [ref("interior_mutability", "LazyCell & LazyLock")]),
 ("RAII & trait `Drop`", ref("drop_lifecycle"), []),
 ("Susunan drop", ref("drop_lifecycle", "Drop Order"), []),
 ("*Drop glue* & pembersihan semasa panic", ref("drop_lifecycle", "Di Bawah Tabir"), []),
 ("`BufWriter` dan ralat yang hilang semasa drop", ref("drop_lifecycle", "File Handle"), [ref("file_operations", "BufReader & BufWriter")]),
 ("Guard batal/sah (rollback secara lalai)", ref("drop_lifecycle", "Guard Pattern"), []),
 ("Bila `Drop` tidak berjalan (`process::exit`, abort)", ref("drop_lifecycle", "Bila Drop Tidak"), []),
 ("Kos `clone()` & alternatifnya", ref("clone_vs_alternatives"), [ref("clone_bottleneck_refactor")]),
 ("Unit test", ref("unit_testing"), []),
 ("Ujian lemah & mutasi (adakah ujian boleh merah?)", ref("unit_testing", "Ujian untuk Ujian Anda"), []),
 ("Fixture, ujian jadual, `#[track_caller]`", ref("unit_testing", "Test Helpers"), []),
 ("Ujian yang saling mengganggu", ref("unit_testing", "Setup & Teardown"), []),
 ("Apa yang `cargo test` bina, tangkapan output", ref("unit_testing", "Di Bawah Tabir"), []),
 ("Property testing (`proptest`)", ref("unit_testing", "Periksa Sifat"), []),
 ("Integration test", ref("unit_testing", "Integration Tests"), []),
 ("Doc test", ref("unit_testing", "Doc Tests"), [ref("cargo", "Doc Tests")]),
 ("Dokumentasi (`///`, `cargo doc`)", ref("cargo", "Tulis Docs yang Baik"), [ref("cargo", "Buat Dokumentasi")]),
 ("Mock & test double", ref("unit_testing", "Mocking"), []),
 ("Debugging (`dbg!`, debugger)", ref("debugging_guide"), []),
]
T3 = [
 ("Operator overloading", ref("advanced_traits", "Operator Overloading"), []),
 ("Supertrait, upcasting, `Any`", ref("advanced_traits", "Supertraits"), [ref("advanced_traits", "Upcasting:"), ref("advanced_traits", "Kembali ke Jenis Asal")]),
 ("Fully qualified syntax, method yang bertembung", ref("advanced_traits", "Nama yang Sama"), [ref("advanced_traits", "Di Bawah Tabir")]),
 ("`PartialOrd`, susunan separa, `total_cmp`", ref("advanced_traits", "Susunan Separa"), [ref("derive_guide", "Custom Ordering")]),
 ("`Index` & `IndexMut`", ref("advanced_traits", "Index dengan Kunci"), []),
 ("GAT & RPITIT", ref("trait_system", "Advanced Trait Patterns"), []),
 ("`PhantomData` & marker trait", ref("trait_system", "PhantomData"), [ref("trait_system", "Marker Traits")]),
 ("Orphan rule & newtype", ref("orphan_rule"), [ref("design_patterns", "Newtype")]),
 ("Extension trait", ref("orphan_rule", "Extension Trait"), [ref("design_patterns", "Extension Trait")]),
 ("Sealed trait", ref("orphan_rule", "Sealed Trait"), [ref("trait_system", "Marker Traits")]),
 ("`macro_rules!`", ref("macros_declarative"), [ref("macros_declarative", "Procedural Macro")]),
 ("Fragment specifier (`$x:expr`, `$x:tt`)", ref("macros_declarative", "Fragment Specifiers"), []),
 ("Hujah macro dinilai dua kali", ref("macros_declarative", "Nilai Sekali"), []),
 ("Hygiene macro", ref("macros_declarative", "Hygiene"), []),
 ("`#[macro_export]` & `$crate`", ref("macros_declarative", "Berkongsi Macro"), []),
 ("Procedural macro & custom derive", ref("derive_guide", "Custom Derive"), [ref("macros_declarative", "Procedural Macro")]),
 ("`unsafe` & raw pointer", ref("unsafe_rust"), []),
 ("FFI (panggil C)", ref("unsafe_rust", "FFI"), []),
 ("Panggil Rust daripada PHP", ref("unsafe_rust", "Dipanggil oleh PHP"), []),
 ("Undefined behavior & Miri", ref("unsafe_rust", "Undefined Behavior"), [ref("data_race_detection", "Miri")]),
 ("`noalias`: kenapa dua `&mut` memberi jawapan salah", ref("unsafe_rust", "Di Bawah Tabir"), []),
 ("`// SAFETY:` & API *sound*", ref("unsafe_rust", "API Selamat"), [ref("unsafe_rust", "Kontrak")]),
 ("`static mut` & penggantinya", ref("unsafe_rust", "static mut, dan"), []),
 ("`transmute` & `union`", ref("unsafe_rust", "transmute dan"), []),
 ("`GlobalAlloc`", ref("unsafe_rust", "GlobalAlloc: Mengira"), []),
 ("Thread, `spawn`, `join`", ref("multithreading"), []),
 ("`Arc<Mutex<T>>` & `RwLock`", ref("multithreading", "Mutex — Thread-Safe"), [ref("interior_mutability", "Mutex")]),
 ("`Mutex` beracun (*poisoning*)", ref("multithreading", "Mutex Poisoning"), []),
 ("Deadlock dua kunci", ref("multithreading", "Deadlock — Bahaya"), [ref("drop_lifecycle", "Deadlock dari Scope")]),
 ("Panic di dalam thread", ref("multithreading", "Nilai dan Panic"), [ref("multithreading", "Makmal: Dokumen")]),
 ("`Condvar` & `Barrier`", ref("multithreading", "Condvar & Barrier"), []),
 ("Channel (`std::sync::mpsc`)", ref("multithreading", "Channels"), [ref("queue_operations", "BAB 6: Antara")]),
 ("Rayon (data parallelism)", ref("multithreading", "Thread Pool & Rayon"), []),
 ("`Send` & `Sync`", ref("data_race_detection", "Send & Sync"), [ref("trait_system", "Auto Traits")]),
 ("Data race lawan race condition", ref("data_race_detection", "Data Race lawan"), [ref("interior_mutability", "Dua Kunci yang Betul")]),
 ("Semak-kemudian-buat (TOCTOU) & `try_update`", ref("data_race_detection", "Baiki Race Logik"), [ref("data_race_detection", "Race di Luar Program")]),
 ("Atomic & memory ordering", ref("atomic_cache", "Memory Ordering"), []),
 ("`compare_exchange` (CAS) & ABA", ref("atomic_cache", "Compare-And-Swap"), []),
 ("Susunan data & cache CPU (AoS/SoA)", ref("atomic_cache", "Susun Data Mengikut"), [ref("struct_enum", "Di Bawah Tabir")]),
 ("False sharing & cache line", ref("atomic_cache", "Cache Line & False Sharing"), []),
 ("ThreadSanitizer, Miri, Loom", ref("data_race_detection", "ThreadSanitizer"), [ref("data_race_detection", "Miri"), ref("data_race_detection", "Loom")]),
 ("`async`/`.await` & Future asas", ref("async", "Future & async/await Asas"), []),
 ("Runtime Tokio", ref("async", "Tokio Runtime"), [ref("async_rust_guide", "Executors dan Runtimes")]),
 ("`join!` & `select!`", ref("async", "join! & select!"), [ref("async", "Dari Salah ke Betul")]),
 ("`Semaphore`, `timeout`, retry", ref("async", "Semaphore — Hadkan Concurrency"), [ref("async", "Makmal: Pemproses Pesanan")]),
 ("`JoinSet` & task `'static + Send`", ref("async_rust_guide", "Spawn Banyak Task"), [ref("async_rust_guide", "Task Yatim"), ref("async", "Ralat 3")]),
 ("Channel async", ref("async", "Channels — Komunikasi Antara Tasks"), [ref("async_rust_guide", "Aktor: Satu Task")]),
 ("Polling & state machine Future", ref("async_rust_guide", "State Machine di Bawah Tabir"), []),
 ("`Pin` & `Unpin`", ref("async_rust_guide", "Pin dan Unpin"), [ref("async", "Ralat 5")]),
 ("Blocking dalam async, `spawn_blocking`", ref("async_rust_guide", "Blocking Pitfalls"), []),
 ("Stream", ref("async_rust_guide", "Streams dan Async Data Flow"), []),
 ("Pembatalan future, *cancellation safe*", ref("async_rust_guide", "BAB 7: Cancellation"), [ref("async_rust_guide", "Uji Pembatalan")]),
 ("Cancellation & graceful shutdown", ref("async_rust_guide", "Cancellation dan Graceful Shutdown"), [ref("deployment", "Graceful Shutdown")]),
 ("Testing kod async", ref("async_rust_guide", "Testing Async Rust"), [ref("unit_testing", "Async Tests")]),
 ("Kesan & ukur clone dalam hot path", ref("clone_bottleneck_refactor", "Cara Kesan Clone Bottleneck"), [ref("clone_bottleneck_refactor", "Makmal: Ukur Sebelum Refactor"), ref("benchmarking", "BAB 6: Profiling")]),
 ("Kira alokasi, ujian alokasi, `dhat`", ref("clone_bottleneck_refactor", "Jadikan Ia Ujian"), [ref("clone_bottleneck_refactor", "dhat: Baris Mana"), ref("unsafe_rust", "GlobalAlloc: Mengira")]),
 ("`thread::scope` (pinjam merentas thread)", ref("multithreading", "Pinjam Sahaja"), [ref("clone_vs_alternatives", "Ralat 2")]),
]
T4 = [
 ("Baca/tulis fail, atomic write", ref("file_operations"), [ref("file_operations", "Atomic Write")]),
 ("Laluan fail: `Path` & `PathBuf`", ref("file_operations", "Path & PathBuf"), [ref("deployment", "Laluan Fail")]),
 ("Direktori, `read_dir`, `walkdir`", ref("file_operations", "BAB 5: Direktori"), []),
 ("Nama fail daripada pengguna (path traversal)", ref("file_operations", "Nama Fail daripada Pengguna"), [ref("web_security", "Sanitize Input")]),
 ("Semak kemudian guna (TOCTOU) pada fail", ref("file_operations", "Semak Kemudian Guna"), [ref("data_race_detection", "Race di Luar")]),
 ("JSON dengan serde", ref("serde"), [ref("derive_guide"), ref("axum_guide")]),
 ("Kunci yang salah eja diabaikan (`deny_unknown_fields`)", ref("serde", "Diterima Tanpa Bising"), [ref("config_management")]),
 ("Enum dalam JSON (`tag`, `untagged`)", ref("serde", "BAB 4: Enum"), []),
 ("Semak nilai semasa deserialize (`try_from`)", ref("serde", "BAB 5: Nilai"), [ref("type_conversions")]),
 ("Medan rahsia yang bocor dalam jawapan JSON", ref("serde", "Rahsia: Dua Jenis"), [ref("web_security")]),
 ("Konfigurasi (env, `.env`, config berlapis)", ref("config_management"), [ref("serde", "TOML — Konfigurasi"), ref("struktur_aplikasi", "Konvensyen Fail .env")]),
 ("Rahsia dalam config (`secrecy`, `Debug` disorok)", ref("config_management", "BAB 4: Rahsia"), [ref("web_security")]),
 ("CSV", ref("csv_manipulation"), [ref("serde")]),
 ("Baris data yang rosak: buang, laporkan, atau berhenti", ref("csv_manipulation", "BAB 3: Data Kotor"), []),
 ("CSV dan Excel (BOM, `;`, formula)", ref("csv_manipulation", "BAB 4: Excel"), []),
 ("Tarikh, masa & zon waktu", ref("datetime_timezone"), [ref("serde")]),
 ("\"Hari ini\" dan julat sehari dalam pangkalan data", ref("datetime_timezone", "BAB 2: Hari Ini"), []),
 ("Tambah bulan, umur, hari bekerja", ref("datetime_timezone", "BAB 5: Kira"), []),
 ("Jam yang dilangkau atau berulang (DST)", ref("datetime_timezone", "BAB 6: Apabila"), []),
 ("Wang & mata wang", ref("currency_handling_rust"), [ref("large_numbers", "BAB 6: Decimal")]),
 ("Pembundaran, cukai dan peratus", ref("currency_handling_rust", "BAB 2: Bahagi"), []),
 ("Bahagi bil tanpa kehilangan sen", ref("currency_handling_rust", "BAB 3: Agih"), []),
 ("Kadar tukaran", ref("currency_handling_rust", "BAB 5: Tukar"), []),
 ("TCP/UDP", ref("network_programming"), []),
 ("Had masa dan cuba semula", ref("network_programming", "BAB 3: Had Masa"), [ref("async_rust_guide")]),
 ("HTTP client (`reqwest`)", ref("network_programming", "BAB 6: Klien HTTP"), []),
 ("TLS / HTTPS", ref("network_programming", "BAB 7: TLS"), []),
 ("Axum: router, extractor, state", ref("axum_guide"), []),
 ("Error HTTP (`IntoResponse`)", ref("axum_guide", "Error Handling"), []),
 ("Middleware Tower", ref("axum_guide", "Middleware & Layer"), []),
 ("Template HTML (Askama)", ref("askama_guide"), [ref("crud")]),
 ("Escape dalam URL, atribut dan skrip", ref("askama_guide", "BAB 6: Escape"), [ref("web_security")]),
 ("Actix-web", ref("actix_web_guide"), []),
 ("SQLx & prepared statement", ref("ps"), [ref("crud")]),
 ("Jenis MySQL ke jenis Rust", ref("ps", "BAB 4: Nilai yang Kembali"), []),
 ("PHP dan Rust berkongsi satu pangkalan data (`NOW()`, `OR`)", ref("ps", "BAB 6: Dua Bahasa"), [ref("datetime_timezone")]),
 ("Aplikasi CRUD", ref("crud"), []),
 ("Connection pool", ref("drop_lifecycle", "Connection Pool RAII"), [ref("redis_integration", "Connection Pool dengan deadpool-redis")]),
 ("Redis", ref("redis_integration"), []),
 ("Session (tower-sessions, login/logout, session fixation)", ref("session_management"), [ref("redis_integration", "Session Management"), ref("web_security", "Authentication — JWT & Session")]),
 ("Authentication (JWT)", ref("web_security", "JWT Authentication"), []),
 ("Hash kata laluan (Argon2)", ref("web_security", "Password Hashing"), []),
 ("Authorization (RBAC)", ref("web_security", "Authorization — RBAC"), []),
 ("SQL injection, XSS, CSRF", ref("web_security", "SQL Injection Prevention"), [ref("web_security", "XSS Prevention"), ref("web_security", "CSRF Protection")]),
 ("Rate limiting", ref("web_security", "Rate Limiting"), [ref("redis_integration", "Rate Limiting")]),
 ("Logging & tracing", ref("audit_trail_logging", "Log Asas dengan tracing"), [ref("debugging_guide", "Logging")]),
 ("Audit trail", ref("audit_trail_logging", "Audit Trail — Reka Bentuk"), []),
 ("Audit dalam transaksi yang sama", ref("audit_trail_logging", "BAB 6: Audit di Dalam"), [ref("ps", "BAB 5: Menulis")]),
 ("Distributed tracing (OpenTelemetry)", ref("audit_trail_logging", "Distributed Tracing"), []),
 ("Struktur aplikasi production", ref("struktur_aplikasi"), [ref("modules_project_structure")]),
 ("Design pattern dalam Rust", ref("design_patterns"), [ref("idiomatic_rust")]),
 ("Kod pemula lawan kod senior (bentuk mudah dan ringkas)", ref("kod_pemula_vs_senior"), [ref("chaining_idiomatic"), ref("idiomatic_rust")]),
 ("Deployment & CI/CD", ref("deployment"), [ref("cargo", "CI/CD dengan Cargo")]),
 ("Health check (liveness vs readiness)", ref("deployment", "Liveness vs Readiness"), []),
 ("Servis systemd / Windows", ref("deployment", "BAB 3: Jalankan sebagai Servis"), [ref("audit_trail_logging", "systemd / Docker Log")]),
 ("Benchmarking (criterion, divan, black_box)", ref("benchmarking"), [ref("cargo", "Cargo Profiles"), ref("clone_bottleneck_refactor", "Cara Kesan Clone Bottleneck")]),
 ("Profiling (samply, flamegraph)", ref("benchmarking", "BAB 6: Profiling"), [ref("clone_bottleneck_refactor", "Cara Kesan Clone Bottleneck")]),
 ("Troubleshooting production", ref("deployment", "BAB 7: Troubleshooting"), [ref("debugging_guide")]),
]

def table(rows):
    out = ["| Konsep | Bab canonical | Lihat juga |", "|---|---|---|"]
    for k, c, see in rows:
        out.append(f"| {k} | {c} | {', '.join(see) if see else '—'} |")
    return "\n".join(out)

topic = f"""# 🗂️ Indeks Topik — Satu Konsep, Satu Rumah

Halaman ini petakan setiap konsep kepada **satu bab canonical**: tempat penerangan penuh
konsep itu. Bab lain boleh menyebutnya, tetapi sepatutnya memaut ke sini dan bukan
menerangkan semula dari awal.

- **Bab canonical** = baca di sini dulu.
- **Lihat juga** = sudut pandang lain, pendalaman atau aplikasi.
- {PLANNED} = topik dalam kurikulum yang belum ada bab sendiri. Sementara itu, ikut pautan
  "Lihat juga".

> 💡 Cari cepat: tekan `S` (atau ikon 🔍) di bahagian atas halaman untuk carian penuh buku.

## Tahap 1 · Asas

{table(T1)}

## Tahap 2 · Pertengahan

{table(T2)}

## Tahap 3 · Lanjutan

{table(T3)}

## Tahap 4 · Production

{table(T4)}

---

*Indeks ini dijana daripada data dalam skrip penyelenggara; setiap pautan seksyen disemak
semasa `mdbook build`. Jumpa pautan rosak atau konsep yang hilang? Buka isu di repo.*
"""

# ── projects ───────────────────────────────────────────────────
P = {
 "Tahap 1 · Asas": [
  ("Resit (empat bug, empat alat)", ref("debugging_guide", "Makmal: Resit"), "amaran, backtrace, `dbg!`, ujian sempadan"),
  ("Kalkulator Bil Elektrik", ref("asas_bahasa", "Makmal: Kalkulator Bil"), "`const`, fungsi, `if` expression, `for`"),
  ("CLI Todo App", ref("head-first", "Makmal: Todo CLI"), "enum, `match`, `&mut`, `Result`, input tamat, ujian"),
  ("Inventory System", ref("ownership", "Makmal: Sistem Inventori"), "ownership, move, borrow"),
  ("Kaunter Kehadiran", ref("move_vs_copy", "Makmal: Kaunter Kehadiran"), "move, `Copy`, `mem::take`, `Err(nilai)`"),
  ("Text Analyser", ref("references_lifetimes", "Makmal: Text Analyser"), "slice, lifetime"),
  ("Sistem Pengurusan Staf", ref("struct_enum", "Makmal: Sistem Pengurusan Staf"), "struct, enum, Option, Result"),
  ("Interpreter Ekspresi (kalkulator)", ref("match_advanced", "Makmal: Interpreter"), "enum rekursif, `match`, `Box`"),
  ("Pengurai Log", ref("if_let", "Makmal: Pengurai Log"), "if-let chain, `let else`, `while let`, `next_if`"),
  ("Pembaca Fail Tetapan", ref("destructuring", "Makmal: Pembaca Fail Tetapan"), "slice pattern, struct tanpa `..`, `match` pada tuple"),
  ("Pecahkan Satu Fail", ref("modules_project_structure", "Makmal: Pecahkan Satu Fail"), "`mod`, privasi, `pub use`, crate lib + bin"),
 ],
 "Tahap 2 · Pertengahan": [
  ("Senarai Main", ref("vector", "Makmal: Senarai Main"), "`Vec`, `retain`, `chunks`, simpan `id` bukan kedudukan"),
  ("Tempahan Dewan", ref("array", "Makmal: Tempahan Dewan"), "grid `[[bool; L]; B]`, const generic, salinan lawan `&mut`"),
  ("Menu Laman (port daripada PHP)", ref("array_techniques", "Makmal: Menu Laman"), "pendua, pemecah seri, gabung tetapan, pokok `id`/`induk`"),
  ("Kredit Kantin", ref("hashmap", "Makmal: Kredit Kantin"), "`HashMap`, Entry API, kunci yang dibakukan, semak sebelum ubah"),
  ("Izin Pengguna", ref("hashsets", "Makmal: Izin Pengguna"), "`HashSet`, operasi set, tolak yang tidak dikenali"),
  ("Meja Bantuan", ref("binaryheap", "Makmal: Meja Bantuan"), "`BinaryHeap`, `Ord`, entri basi dengan `HashMap`"),
  ("Cache LRU", ref("linkedlists", "Makmal: Cache LRU"), "nod dalam `Vec`, `HashMap`, index basi"),
  ("Stok Kedai (satu kebenaran)", ref("collection", "Makmal: Stok Kedai"), "`BTreeMap`, `BTreeSet` sebagai indeks, dua collection yang selaras"),
  ("Giliran Resit", ref("queue_operations", "Makmal: Giliran Resit"), "`VecDeque`, had, cuba semula, kerja mati"),
  ("Kuota Storan", ref("large_numbers", "Makmal: Kuota Storan"), "`checked`, `saturating`, `wrapping`, `try_fold`"),
  ("Kad Ahli", ref("null_vs_rust", "Makmal: Kad Ahli"), "`Option`, `is_some_and`, `filter_map`, `Result<Option<T>, E>`"),
  ("Sistem Markah (Option & Result)", ref("option_result", "Makmal: Sistem Markah"), "Option, Result, `?`, `ok_or_else`"),
  ("File Config Reader", ref("error_handling", "Mini Project — File Config Reader"), "jenis ralat, `thiserror`, `?`"),
  ("Rak Inventori Generik", ref("generics", "Makmal: Rak Inventori Generik"), "generic, trait bound, `impl Trait`, method bersyarat"),
  ("Katalog Produk", ref("derive_guide", "Makmal: Katalog Produk"), "derive standard, `Ord` manual, `HashSet`, `Debug` selamat"),
  ("Import Bayaran", ref("unwrap_vs_question_mark", "Makmal: Import Bayaran"), "`?`, `map_err`, semak sebelum ubah, `ExitCode`"),
  ("Plugin System & Type-Safe Builder", ref("trait_system", "Makmal: Plugin System"), "trait, `dyn`, `PhantomData`"),
  ("Meter Tenaga", ref("type_conversions", "Makmal: Meter Tenaga"), "`TryFrom`, `From`, `FromStr`, `Display`, bait bertanda"),
  ("Graf Berarah", ref("smart_pointers", "Makmal: Graf Berarah"), "`Rc`, `RefCell`, `Weak`"),
  ("Kaunter Kedai", ref("interior_mutability", "Makmal: Kaunter Kedai"), "`Cell`, `RefCell`, `OnceCell`, `Rc`, callback"),
  ("Eksport Gaji", ref("drop_lifecycle", "Makmal: Eksport Gaji"), "`Drop`, guard, transaksi, `BufWriter`"),
  ("Refactor Sistem Pekerja", ref("clone_vs_alternatives", "Makmal: Refactor Sistem Pekerja"), "pinjaman sebagai jenis pulangan"),
  ("Ukur Sebelum Refactor", ref("clone_bottleneck_refactor", "Makmal: Ukur Sebelum Refactor"), "pengira alokasi, Entry API"),
  ("Laporan Jualan (closure & iterator)", ref("closures_iterators", "Makmal: Laporan Jualan"), "`filter_map`, `fold`, `impl Fn`, `Box<dyn Fn>`"),
  ("Dua Bentuk, Satu Jawapan", ref("kod_pemula_vs_senior", "Makmal: Dua Bentuk"), "`match` ke `?`, gelung ke rantai, dan sebaliknya"),
  ("Perpustakaan yang Sentiasa Hijau", ref("unit_testing", "Makmal: Perpustakaan"), "ujian sempadan, fake, mutasi"),
  ("Ukur Sebelum Pilih (Vec vs HashSet)", ref("benchmarking", "Makmal: Ukur Sebelum Pilih"), "criterion, `black_box`, titik silang"),
 ],
 "Tahap 3 · Lanjutan": [
  ("Jadual Syif (operator & supertrait)", ref("advanced_traits", "Makmal: Jadual Syif"), "`Sub`, `Mul<Kadar>`, `PartialOrd`, `Index`, supertrait"),
  ("Pustaka Pembalut (Wrapper Library)", ref("orphan_rule", "Makmal: Pustaka Pembalut"), "newtype, RFC 2451, extension trait, blanket impl"),
  ("Undo/Redo (Command Pattern)", ref("design_patterns", "Makmal: Undo/Redo"), "trait object, `Box<dyn>`, undo/redo"),
  ("Kaunter Tanpa Ulangan", ref("macros_declarative", "Makmal: Kaunter"), "`macro_rules!`, enum daripada satu senarai"),
  ("Pembungkus Stok yang Tidak Boleh Disalahguna", ref("unsafe_rust", "Makmal: Pembungkus"), "FFI, `unsafe`, `NonNull`, `Drop`"),
  ("Dokumen yang Hilang", ref("multithreading", "Makmal: Dokumen"), "`Mutex`, panic, `catch_unwind`, `thread::scope`"),
  ("Kaunter yang Lulus Semua Ujian", ref("data_race_detection", "Makmal: Kaunter yang Lulus"), "race condition, `try_update`, `Mutex`, Loom"),
  ("Kaunter yang Makin Perlahan", ref("atomic_cache", "Makmal: Kaunter yang Makin"), "atomic, false sharing, kelompok, `Release`/`Acquire`"),
  ("Pemproses Pesanan Serentak", ref("async", "Makmal: Pemproses Pesanan"), "`spawn`, `Arc`, `Semaphore`, `timeout`"),
  ("Enam Pepijat di `.await`", ref("async_rust_guide", "Makmal: Enam Pepijat"), "`buffered`, `select!`, `CancellationToken`, `JoinSet`, jam palsu"),
  ("Async Web Scraper (perlu internet)", ref("async", "Projek Sebenar"), "Tokio, `reqwest`, cache, `join_all`"),
 ],
 "Tahap 4 · Production": [
  ("Peti Dokumen", ref("file_operations", "Makmal: Peti Dokumen"), "`create_new`, tulisan atom, nama fail jahat, `read_dir`"),
  ("Kaunter Kedai", ref("serde", "Makmal: Kaunter Kedai"), "`deny_unknown_fields`, enum bertag, `try_from`, dua jenis untuk rahsia"),
  ("Pemuat Config", ref("config_management", "Makmal: Pemuat Config"), "env, validasi, rahsia, ujian tanpa `set_var`"),
  ("Import Gaji", ref("csv_manipulation", "Makmal: Import Gaji"), "`csv`, `try_from`, nombor baris, pusing balik"),
  ("Kalender Pejabat", ref("datetime_timezone", "Makmal: Kalender Pejabat"), "`chrono`, zon waktu, bulan, hari bekerja"),
  ("Sistem Invois", ref("currency_handling_rust", "Makmal: Sistem Invois"), "wang integer, pembundaran, agihan"),
  ("Pelayan Kaunter (TCP)", ref("network_programming", "Makmal: Pelayan Kaunter"), "framing, had masa, `thread::spawn`, cuba semula"),
  ("REST API Pekerja (Axum)", ref("axum_guide", "Makmal: REST API Pekerja"), "router, extractor, `AppError`, `oneshot`"),
  ("Portal Staf (Askama)", ref("askama_guide", "Makmal: Portal Staf"), "template, escape, penapis"),
  ("Mesin Giliran (Actix)", ref("actix_web_guide", "Makmal: Mesin Giliran"), "`web::Data`, `ResponseError`, `FromRequest`"),
  ("Halaman Staf (MySQLi → SQLx)", ref("ps", "Makmal: Halaman Staf"), "`LIKE`, `IN`, `NULL`, `SUM`, transaksi"),
  ("CRUD Axum + SQLx + Askama", ref("crud", "Makmal: CRUD Diuji"), "PRG, validasi 422, padam POST, `oneshot`"),
  ("Lapisan Cache Pekerja", ref("redis_integration", "Makmal: Lapisan Cache Pekerja"), "cache-aside, had kadar atomik, Lua, `SCAN`"),
  ("Log Masuk yang Selamat", ref("web_security", "Makmal: Log Masuk"), "Argon2id, polisi NIST, kunci akaun bertempoh"),
  ("Login, Profil, Logout (sesi)", ref("session_management", "Makmal: Login"), "tower-sessions, `cycle_id`, `flush`, `oneshot`"),
  ("Sistem Audit", ref("audit_trail_logging", "Makmal: Siapa Ubah Gaji"), "audit dalam transaksi, `#[instrument]`, kegagalan yang disengajakan"),
  ("Tempahan Bilik (dua pintu)", ref("struktur_aplikasi", "Makmal: Dua Pintu"), "lapisan, ralat perniagaan lawan status HTTP, import"),
  ("Pelayan yang Berhenti dengan Sopan", ref("deployment", "Makmal: Pelayan yang Berhenti"), "liveness/readiness, graceful shutdown"),
  ("Borang Pesanan (port PHP)", ref("thinking_in_rust_from_php", "Makmal: Borang Pesanan"), "`Option` lawan `Result`, tiada lawan rosak, ujian"),
  ("Tukar Syif (alat harian)", ref("tooling", "Makmal: Tukar Syif"), "`fmt`, `clippy --fix`, naik edition"),
  ("Kedai Kopi (workspace)", ref("cargo", "Makmal: Kedai Kopi"), "workspace, path dependency, feature, `overflow-checks`"),
 ],
}

ladder = """## 🪜 Laluan Projek Bersambung

Projek di bawah sengaja dipilih supaya setiap satu **guna semula** apa yang dibina
sebelumnya. Ikut turutan ini jika anda mahu satu laluan praktikal dari CLI hingga
aplikasi web production:

| # | Projek | Konsep baru | Bina atas |
|---|---|---|---|
| 1 | {p1} | struct, enum, `Vec`, `match` | — |
| 2 | {p2} | `HashMap`, Entry API | 1 |
| 3 | {p3} | jenis ralat, `?`, fail | 1–2 |
| 4 | {p4} | serde, konfigurasi | 3 |
| 5 | {p5} | thread, `Mutex`, panic | 3 |
| 6 | {p6} | async, `spawn`, Semaphore, timeout | 4–5 |
| 7 | {p7} | Axum, state, error HTTP | 4, 6 |
| 8 | {p8} | SQLx, template | 7 |
| 9 | {p9} | Redis, cache | 7 |
| 10 | {p10} | auth, hash, rate limit | 7–9 |
| 11 | {p11} | tracing, audit | 7–10 |
| 12 | {p12} | health check, graceful shutdown, deploy | 7, 11 |
""".format(
    p1=ref("head-first", "Makmal: Todo CLI", "CLI Todo App"),
    p2=ref("hashmap", "Makmal: Kredit Kantin", "Kredit Kantin"),
    p3=ref("error_handling", "Mini Project — File Config Reader", "File Config Reader"),
    p4=ref("serde", "Makmal: Kaunter Kedai", "Kaunter Kedai"),
    p5=ref("multithreading", "Makmal: Dokumen", "Dokumen yang Hilang"),
    p6=ref("async", "Makmal: Pemproses Pesanan", "Pemproses Pesanan Serentak"),
    p7=ref("axum_guide", "Makmal: REST API Pekerja", "REST API Pekerja (Axum)"),
    p8=ref("crud", "Makmal: CRUD Diuji", "CRUD Axum + SQLx + Askama"),
    p9=ref("redis_integration", "Makmal: Lapisan Cache Pekerja", "Lapisan Cache Pekerja"),
    p10=ref("web_security", "Makmal: Log Masuk", "Log Masuk yang Selamat"),
    p11=ref("audit_trail_logging", "Makmal: Siapa Ubah Gaji", "Sistem Audit"),
    p12=ref("deployment", "Makmal: Pelayan yang Berhenti", "Pelayan yang Berhenti dengan Sopan"),
)

parts = []
for tier, rows in P.items():
    t = ["| Projek | Di mana | Konsep yang digabung |", "|---|---|---|"]
    for name, where, concepts in rows:
        t.append(f"| {name} | {where} | {concepts} |")
    parts.append(f"## {tier}\n\n" + "\n".join(t))

projects = f"""# 🛠️ Projek & Makmal

Setiap bab berakhir dengan **Mini Project** (makmal) dan kebanyakannya ada **Cabaran Akhir**.
Halaman ini kumpulkan semuanya mengikut tahap, supaya anda boleh pilih projek yang sesuai
dengan apa yang sudah dipelajari. Projek tidak diulang di sini: pautan membawa anda terus ke
makmal dalam bab asal.

{ladder}
{chr(10).join(chr(10) + p + chr(10) for p in parts)}
## ✅ Senarai Semak Diri

Selepas setiap projek, tanya diri anda:

- [ ] Kod compile tanpa amaran `cargo clippy`?
- [ ] Ada sekurang-kurangnya satu ujian (`cargo test`)?
- [ ] Tiada `unwrap()` pada laluan yang boleh gagal kerana input pengguna?
- [ ] Boleh terangkan kepada orang lain kenapa setiap `clone()` diperlukan?
"""

open(os.path.join(book, "topic-index.md"), "w", encoding="utf-8", newline="\n").write(topic)
open(os.path.join(book, "projects.md"), "w", encoding="utf-8", newline="\n").write(projects)
print("written topic-index.md, projects.md")
