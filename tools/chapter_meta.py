"""Insert/refresh the chapter info card (between <!-- meta:start --> and <!-- meta:end -->)
right after each chapter's H1. Idempotent. Usage: python tools/chapter_meta.py"""
import os, re, sys

book = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# file: (tahap, prasyarat[], objektif[], seterusnya, berkaitan[])
# tahap: "1".."4", "M" (mula di sini), "R" (rujukan)
D = {
 # ── Mula di sini ────────────────────────────────────────────
 "head-first": ("M", [], ["pasang Rust, dan jalankan program pertama dengan `cargo`", "baca satu mesej ralat: apa, di mana, yang mana, dan cadangannya", "kenal konsep utama (`mut`, `struct`, `enum`, `match`, pinjaman, `Option`, `Result`, trait) apabila anda nampak ia dalam kod", "betulkan app Todo yang compile tetapi masih ada empat bug"], "tooling", ["thinking_in_rust_from_php", "ownership"]),
 "tooling": ("M", ["head-first"], ["urus versi Rust dengan `rustup`, dan sediakan VS Code + rust-analyzer", "terangkan apa yang `fmt`, `check`, `clippy` dan `test` tangkap, dan apa yang terlepas", "nilai cadangan clippy sebelum menerimanya, dan guna `--fix` dengan selamat", "naikkan projek dari edition 2021 ke 2024"], "cargo", ["cargo", "debugging_guide"]),
 "cargo": ("M", ["tooling"], ["baca dan tulis `Cargo.toml`, dan terangkan beza syarat versi dengan versi tepat dalam `Cargo.lock`", "tambah, kemas kini dan siasat dependency (`add`, `update`, `tree -i`)", "guna feature untuk kod dan dependency pilihan", "terangkan kenapa binaan dev dan release boleh memberi jawapan berbeza, dan ubah profile dengan selamat", "bina workspace yang berkongsi versi, lint dan profile"], "thinking_in_rust_from_php", ["modules_project_structure", "struktur_aplikasi"]),
 "thinking_in_rust_from_php": ("M", ["head-first"], ["kenal pasti tabiat PHP yang compile dalam Rust tetapi masih salah", "baca tandatangan fungsi: siapa memiliki, apa yang boleh tiada, apa yang boleh gagal", "pilih antara `Vec`, `HashMap`, `struct` dan `enum` bagi satu array PHP", "elak fungsi yang nampak setara tetapi berlainan maksud", "terangkan beza proses Rust yang hidup lama dengan satu request PHP"], "debugging_guide", ["cheat-sheet", "null_vs_rust"]),
 "debugging_guide": ("M", ["tooling"], ["baca mesej compiler: ralat pertama dahulu, dan bila cadangan tidak patut diikut", "guna `dbg!`, log dan debugger tanpa mencemari output", "baca backtrace dan cari rangka yang penting", "tukar aduan kepada ujian yang gagal, kemudian betulkan", "cari punca dengan membahagi dua data atau sejarah (`git bisect`)"], "asas_bahasa", ["glosari", "unit_testing"]),
 # ── Tahap 1 ─────────────────────────────────────────────────
 "asas_bahasa": ("1", ["head-first", "tooling"], ["guna `let`, `mut`, shadowing dan `const` dengan sengaja", "pilih jenis integer, float, `bool`, `char`, tuple dan array yang sesuai, dan kawal overflow", "tulis fungsi dan bezakan statement dengan expression", "guna `if`, `loop`, `while`, `for` dan label loop", "baca dan betulkan 5 ralat asas yang paling biasa"], "ownership", ["large_numbers", "type_conversions", "match_advanced"]),
 "ownership": ("1", ["asas_bahasa"], ["terangkan 3 peraturan ownership dan kenapa Rust tidak perlukan GC", "bezakan move, copy dan clone", "pinjam data dengan `&` dan `&mut` tanpa melanggar peraturan borrow"], "move_vs_copy", ["references_lifetimes", "rust_ownership_tree", "clone_vs_alternatives"]),
 "move_vs_copy": ("1", ["ownership"], ["terangkan apa yang berlaku pada stack dan heap ketika move, copy dan clone", "tentukan jenis mana `Copy` dengan bertanya kepada compiler", "putuskan bila jenis sendiri patut (dan tidak patut) `Copy`", "atasi partial move dengan pinjaman, `mem::take` dan destructuring", "baca E0382 dalam gelung, E0184, E0507 dan E0509"], "references_lifetimes", ["ownership", "derive_guide"]),
 "references_lifetimes": ("1", ["ownership"], ["guna slice `&str` dan `&[T]`", "tulis anotasi lifetime pada fungsi dan struct", "faham peraturan elision dan `'static`", "baca dan betulkan 5 ralat lifetime yang paling biasa"], "strings", ["ownership", "smart_pointers"]),
 "strings": ("1", ["ownership"], ["pilih antara `String` dan `&str`", "tulis fungsi yang terima `&str` dan pulangkan `String`", "bezakan byte, aksara Unicode dan slicing teks yang selamat (`s[0]` tidak dibenarkan)", "baca dan betulkan 5 ralat string yang paling biasa"], "struct_enum", ["type_conversions", "references_lifetimes"]),
 "struct_enum": ("1", ["ownership"], ["model data dengan struct, tuple struct dan enum", "tulis method dalam blok `impl` dan pilih `&self`/`&mut self`/`self`", "guna enum dengan data dan `match` yang exhaustive", "baca dan betulkan 5 ralat struct/enum yang paling biasa"], "match_advanced", ["option_result", "derive_guide"]),
 "match_advanced": ("1", ["struct_enum"], ["tulis `match` yang exhaustive dengan guard, julat, or-pattern dan binding `@`", "susun lengan dengan betul dan baca amaran `unreachable_patterns`", "faham beza `match x` dan `match &x` (match ergonomics edition 2024)", "baca dan betulkan 6 ralat pattern yang paling biasa"], "if_let", ["if_let", "destructuring"]),
 "if_let": ("1", ["match_advanced"], ["pilih antara `match`, `if let`, `while let` dan `let else`", "guna if-let chain (edition 2024) dan tahu bila ia menyembunyikan sebab kegagalan", "elak kes yang hilang senyap: `while let Some(Ok(x))` dan `if let` tanpa `else`", "elak lock tersangkut kerana skop temporari dalam `while let`", "baca dan betulkan 5 ralat `if let` yang paling biasa"], "destructuring", ["match_advanced", "option_result"]),
 "destructuring": ("1", ["match_advanced", "if_let"], ["pecahkan struct, enum, tuple, array dan slice, termasuk yang bersarang", "destructure dalam parameter fungsi, closure dan `for`, dan tahu ke mana perginya `&`", "guna pattern tanpa `..` supaya compiler menegur bila medan baru ditambah", "bezakan `_`, `_x` dan `..`, dan bila nilai dilepaskan", "baca dan betulkan 5 ralat destructuring yang paling biasa"], "modules_project_structure", ["move_vs_copy", "struct_enum"]),
 "modules_project_structure": ("1", ["cargo", "struct_enum"], ["bezakan `mod` (mencipta module) daripada `use` (memendekkan laluan)", "pecahkan kod kepada fail dan elak fail yatim yang tidak dikompil", "jaga janji sebuah jenis dengan medan private dan `pub(crate)`", "asingkan `lib.rs` daripada `main.rs` dan reka API dengan `pub use`", "baca dan betulkan 5 ralat module yang paling biasa"], "collection", ["cargo", "struktur_aplikasi"]),
 # ── Tahap 2: Koleksi ────────────────────────────────────────
 "collection": ("2", ["ownership", "struct_enum"], ["pilih collection mengikut soalan yang ditanya, bukan mengikut yang \"paling laju\"", "guna `BTreeMap` dan `BTreeSet` untuk susunan, julat, terkecil dan terbesar", "elak kunci sama yang menimpa, teks yang tersusun sebagai teks, dan susunan `HashMap`", "baca Big-O, dan tahu bila ia mengelirukan untuk data kecil", "selaraskan dua collection dengan satu kebenaran dan satu fungsi"], "vector", ["vector", "hashmap", "hashsets"]),
 "vector": ("2", ["collection"], ["buang dan pindahkan item tanpa melangkau jirannya (`retain`, `drain`, `swap_remove`)", "bezakan kedudukan daripada identiti, dan tahu bila perlu simpan `id`", "akses item dengan selamat apabila nombor datang daripada pengguna", "guna slice, `chunks`, `windows`, `sort` dan `binary_search`, serta faham `len` vs `capacity`", "baca dan betulkan 5 ralat `Vec` yang paling biasa"], "array", ["array", "closures_iterators"]),
 "array": ("2", ["vector"], ["pilih antara array `[T; N]` dan `Vec<T>`, dan guna panjang tetap supaya compiler mengira untuk anda", "kenal pasti salinan array yang senyap, dan ubah yang asal dengan `&mut`", "bina grid `[baris][lajur]` tanpa terbalik atau melepasi tepi", "tulis fungsi dan struct untuk semua panjang dengan const generic", "baca dan betulkan 5 ralat array yang paling biasa"], "array_techniques", ["vector", "array_techniques"]),
 "array_techniques": ("2", ["collection", "vector", "array"], ["kenal pasti janji tersembunyi fungsi `array_*` PHP: kunci, susunan, dan yang ganjil", "ambil lajur, susun ikut beberapa kunci, dan kumpulkan data berbentuk jadual", "pilih cara gabungan yang betul, supaya tetapan pengguna tidak ditimpa", "bina pokok daripada baris `id`/`induk`, dan kesan baris yang tercicir", "baca dan betulkan 5 ralat pemprosesan data yang paling biasa"], "hashmap", ["cheat-sheet", "thinking_in_rust_from_php"]),
 "hashmap": ("2", ["collection", "vector"], ["reka kunci yang betul, supaya benda yang sama tidak disimpan dua kali", "bezakan \"tiada\" daripada \"sifar\" semasa mencari", "kira, kumpul dan tolak pendua dengan satu carian menggunakan Entry API", "pilih antara peta bersarang dan kunci tuple, dan bina cache yang selamat", "percepatkan peta mengikut ukuran, dan tahu bila hasher lain berbahaya", "baca dan betulkan 5 ralat `HashMap` yang paling biasa"], "hashsets", ["hashsets", "derive_guide"]),
 "hashsets": ("2", ["hashmap"], ["kira orang, bukan imbasan: guna `HashSet` apabila soalannya \"siapa\"", "jawab \"apa yang kurang?\" dengan operasi set, pada arah yang betul", "bezakan \"mana-mana\" daripada \"semua\", dan elak set kosong yang meluluskan segalanya", "kesan pendua dan bulatan dengan `bool` daripada `insert`", "cari yang sepunya antara banyak set", "baca dan betulkan 5 ralat `HashSet` yang biasa"], "binaryheap", ["hashmap", "collection", "web_security"]),
 "binaryheap": ("2", ["hashmap", "derive_guide"], ["guna `BinaryHeap` untuk soalan \"siapa seterusnya?\", dan `Reverse` untuk yang terkecil dahulu", "beri keutamaan sendiri dengan tuple, supaya yang seri ikut giliran", "tulis `Ord` dan `PartialOrd` yang sepakat, dan elak nasihat compiler yang membuat heap mengabaikan `Ord` anda", "tukar atau batalkan keutamaan dengan melangkau entri basi", "cari sepuluh teratas daripada sejuta, dan laluan terpendek", "baca dan betulkan 5 ralat `BinaryHeap` yang biasa"], "linkedlists", ["queue_operations", "collection"]),
 "linkedlists": ("2", ["vector", "hashmap"], ["bina senarai dengan `Option<Box<Nod>>`, dan pindahkan nod dengan `take()`", "berjalan untuk membaca, mengubah, membalikkan dan membuang nod", "elak stack habis apabila rantai yang panjang dibuang", "kenal pasti kebocoran `Rc` dua hala, dan ganti dengan nod dalam `Vec`", "bina cache LRU, dan tangkap index yang basi", "tahu bila `LinkedList` berbaloi, dan bila `Vec` atau `VecDeque` menang", "baca dan betulkan 5 ralat linked list yang biasa"], "queue_operations", ["smart_pointers", "collection", "design_patterns"]),
 "queue_operations": ("2", ["vector"], ["guna `VecDeque` sebagai giliran, dan faham kenapa ia tiada `sort` atau slice", "pilih had, dan apa yang dibuat apabila giliran penuh: tolak, buang, atau tunggu", "simpan N yang terkini, dan hadkan kadar dengan tetingkap bergerak", "cari laluan dengan langkah paling sedikit (BFS)", "hantar kerja antara thread dengan `sync_channel`, dan tamatkannya dengan betul", "cuba semula kerja yang gagal tanpa menahan yang lain, dan tanpa kehilangannya", "baca dan betulkan 5 ralat giliran yang biasa"], "large_numbers", ["binaryheap", "multithreading", "async", "redis_integration"]),
 "large_numbers": ("2", ["asas_bahasa"], ["pilih saiz daripada nombor terbesar, termasuk yang di tengah pengiraan", "jawab overflow mengikut maksud: `checked`, `saturating`, `wrapping` atau `strict`", "elak perangkap purata, peratus, beza dan `sum`", "hantar ID besar ke JavaScript tanpa rosak", "tahu bila `f64` sesuai, dan bila `Decimal` atau integer diperlukan", "guna `u128` dan `BigUint` apabila `u64` tidak cukup", "baca dan betulkan 5 ralat nombor yang biasa"], "null_vs_rust", ["currency_handling_rust", "type_conversions", "cargo"]),
 # ── Tahap 2: Ralat ──────────────────────────────────────────
 "null_vs_rust": ("2", ["struct_enum"], ["ramal apa yang PHP 8 buat dengan null: senyap, amaran, atau berhenti", "terjemah `??`, `?:`, `?->`, `??=` dan `isset` ke Rust tanpa mengubah maksudnya", "elak perangkap `None` dalam bandingan, susunan dan purata", "tukar data yang boleh tiada kepada jenis yang pasti ada, di sempadan", "pilih antara `Option`, enum bernama dan `Result<Option<T>, E>`", "bezakan medan yang tiada daripada `null` dalam JSON, dan elak perangkap `NULL` dalam SQL", "baca dan betulkan 5 ralat `Option` yang biasa bagi pengaturcara PHP"], "option_result", ["option_result", "thinking_in_rust_from_php", "serde"]),
 "option_result": ("2", ["struct_enum", "match_advanced"], ["pilih antara `Option` dan `Result` untuk sesuatu operasi", "baca dan ubah nilai dengan `match`, `if let`, `map`, `and_then`, `ok_or`", "guna operator `?` dan faham penukaran ralat melalui `From`", "baca dan betulkan 5 ralat Option/Result yang paling biasa"], "unwrap_vs_question_mark", ["error_handling", "if_let"]),
 "unwrap_vs_question_mark": ("2", ["option_result"], ["putuskan siapa yang patut menangani satu kegagalan: bug, dunia luar, atau satu item", "tentukan bila `unwrap`/`expect` wajar, dan tulis mesej `expect` yang berguna", "tambah konteks supaya ralat boleh dibetulkan tanpa membuka kod", "kenal pasti `?` yang salah: dalam gelung, dan di antara dua perubahan", "cari ralat yang disenyapkan oleh `unwrap_or`, `.ok()` dan `let _ =`", "pilih kod keluar, dan strategi ralat bagi setiap lapisan aplikasi", "baca dan betulkan 5 ralat `?` yang biasa"], "error_handling", ["error_handling", "option_result", "null_vs_rust"]),
 "error_handling": ("2", ["option_result"], ["reka jenis ralat sendiri dengan trait `Error`", "guna `thiserror` untuk library dan `anyhow` untuk aplikasi", "tambah konteks pada ralat"], "generics", ["unwrap_vs_question_mark", "axum_guide"]),
 # ── Tahap 2: Abstraksi ──────────────────────────────────────
 "generics": ("2", ["struct_enum"], ["tulis fungsi, struct dan enum generic", "guna trait bound dan `where`", "baca mesej error generic"], "trait_system", ["trait_system", "syntax_tradeoffs"]),
 "trait_system": ("2", ["generics"], ["tulis dan implement trait sendiri, termasuk pada jenis sedia ada", "pilih antara static dispatch (generics) dan dynamic dispatch (`dyn`) berdasarkan kos sebenar", "faham associated type, blanket impl dan dyn compatibility", "baca dan betulkan 5 ralat trait yang paling biasa"], "derive_guide", ["advanced_traits", "orphan_rule"]),
 "derive_guide": ("2", ["trait_system"], ["guna `#[derive]` untuk Debug, Clone/Copy, PartialEq/Eq, PartialOrd/Ord, Hash dan Default", "tulis Display, Default, Ord atau Hash manual bila derive tidak cukup", "baca dan betulkan 5 ralat derive yang paling biasa"], "type_conversions", ["trait_system", "serde"]),
 "type_conversions": ("2", ["trait_system"], ["tukar jenis dengan `as`, `From`/`Into` dan `TryFrom`", "parse string dengan `FromStr`"], "closures_iterators", ["strings", "large_numbers"]),
 "closures_iterators": ("2", ["ownership", "vector"], ["tulis closure dan bezakan cara tangkap (`&`, `&mut`, `move`) daripada trait (`Fn`, `FnMut`, `FnOnce`)", "guna `iter`/`iter_mut`/`into_iter`, `map`, `filter`, `collect` dan faham iterator malas", "terima dan pulangkan closure (`impl Fn`, `F: FnMut`, `Box<dyn Fn>`)", "baca dan betulkan 5 ralat closure dan iterator yang paling biasa"], "smart_pointers", ["chaining_idiomatic", "vector"]),
 # ── Tahap 2: Memori & ujian ─────────────────────────────────
 "smart_pointers": ("2", ["ownership", "trait_system"], ["pilih antara `Box`, `Rc`, `Arc` dan `Weak` berdasarkan bilangan pemilik dan thread", "putuskan kitaran `Rc` dengan `Weak` dan kesan kebocoran", "faham `Cow`, `Deref` dan `Drop`", "baca dan betulkan 5 ralat smart pointer yang paling biasa"], "interior_mutability", ["interior_mutability", "rust_ownership_tree"]),
 "interior_mutability": ("2", ["smart_pointers"], ["guna `Cell`, `RefCell`, `Mutex`, `RwLock`, `OnceLock` dan `LazyLock`", "faham bila semakan pinjaman berlaku semasa runtime dan mesej panic-nya", "pilih alat interior mutability yang betul (thread dahulu, kemudian jenis)"], "drop_lifecycle", ["smart_pointers", "multithreading"]),
 "drop_lifecycle": ("2", ["ownership", "trait_system"], ["faham RAII dan susunan drop", "elak deadlock akibat skop lock yang salah"], "clone_vs_alternatives", ["smart_pointers", "multithreading"]),
 "clone_vs_alternatives": ("2", ["ownership", "smart_pointers"], ["anggar kos sesuatu `clone()` dan tentukan bila ia wajar", "ganti clone dengan borrow, lifetime, `Arc`, `Cow`, move atau `thread::scope`", "nilai cadangan `.clone()` dalam mesej compiler sebelum mengikutnya"], "clone_bottleneck_refactor", ["clone_bottleneck_refactor", "rust_ownership_tree"]),
 "clone_bottleneck_refactor": ("2", ["clone_vs_alternatives"], ["kenal pasti pola clone yang berbahaya dalam hot path", "ukur bilangan alokasi sebelum dan selepas refactor", "guna Entry API tanpa alokasi berlebihan"], "unit_testing", ["clone_vs_alternatives", "cargo"]),
 "benchmarking": ("2", ["cargo", "unit_testing"], ["ukur prestasi dengan betul: build release, `black_box`, ulangan dan statistik", "tulis dan baca benchmark `criterion` dan `divan`", "asingkan persediaan dan drop daripada operasi yang diukur", "pilih struktur data berdasarkan ukuran, bukan Big-O sahaja", "cari hot path dengan profiler"], "advanced_traits", ["clone_bottleneck_refactor", "cargo", "chaining_idiomatic"]),
 "unit_testing": ("2", ["modules_project_structure", "error_handling"], ["tulis unit, integration dan doc test", "guna fixture dan mock", "uji kod async"], "benchmarking", ["cargo", "debugging_guide"]),
 # ── Tahap 3 ─────────────────────────────────────────────────
 "advanced_traits": ("3", ["trait_system"], ["laksana operator overloading yang bermakna untuk jenis sendiri (`Add`, `Mul<i64>`, `Sum`)", "guna supertrait dan fully qualified syntax untuk menyelesaikan pertembungan nama", "pastikan `Hash`, `PartialEq` dan `Ord` konsisten"], "orphan_rule", ["trait_system", "design_patterns"]),
 "orphan_rule": ("3", ["trait_system"], ["terangkan orphan rule dan coherence, dan kenapa setiap crate boleh disemak seorang diri", "tentukan sama ada sesuatu impl dibenarkan (termasuk RFC 2451 dan jenis fundamental)", "atasi dengan newtype, trait sendiri, extension trait, blanket impl atau feature crate", "baca dan betulkan 5 ralat: E0117, E0119, E0210, dan dua kes E0599"], "macros_declarative", ["advanced_traits", "design_patterns"]),
 "macros_declarative": ("3", ["trait_system", "match_advanced"], ["tulis `macro_rules!` dengan fragment specifier dan repetition", "faham hygiene dan export macro", "bezakan `macro_rules!` dengan proc macro (derive, attribute, function-like)"], "unsafe_rust", ["derive_guide", "special_symbols"]),
 "unsafe_rust": ("3", ["smart_pointers", "references_lifetimes"], ["terangkan 5 kuasa `unsafe`", "balut kod unsafe dalam API yang selamat", "panggil kod C melalui FFI"], "multithreading", ["data_race_detection", "type_conversions"]),
 "multithreading": ("3", ["ownership", "smart_pointers", "closures_iterators"], ["spawn thread dan kongsi data dengan `Arc` + `Mutex`", "guna channel, `Condvar` dan Rayon"], "data_race_detection", ["async", "interior_mutability"]),
 "data_race_detection": ("3", ["multithreading"], ["faham peranan `Send` dan `Sync`", "kesan race dengan ThreadSanitizer, Miri dan Loom"], "atomic_cache", ["multithreading", "unsafe_rust"]),
 "atomic_cache": ("3", ["multithreading"], ["guna jenis atomic dan memory ordering", "elak false sharing dan reka struktur mesra cache"], "async", ["data_race_detection", "multithreading"]),
 "async": ("3", ["ownership", "closures_iterators", "error_handling"], ["tulis kod `async`/`.await` dengan Tokio dan terangkan kenapa future malas", "jalankan kerja serentak dengan `spawn`, `join!`, `select!` dan `timeout`", "hadkan keserentakan dengan `Semaphore` dan pilih channel/Mutex yang betul", "baca dan betulkan 5 ralat async yang paling biasa"], "async_rust_guide", ["async_rust_guide", "multithreading"]),
 "async_rust_guide": ("3", ["async"], ["terangkan trait Future, polling, waker dan state machine", "faham kenapa future perlu di-`Pin` dan bila guna `pin!` atau `Box::pin`", "elak blocking dalam async dan urus banyak task dengan `JoinSet`", "urus cancellation, graceful shutdown dan testing async"], "file_operations", ["async", "axum_guide"]),
 # ── Tahap 4 ─────────────────────────────────────────────────
 "file_operations": ("4", ["error_handling"], ["baca dan tulis fail dengan selamat (termasuk atomic write)", "urus direktori, metadata dan fail sementara"], "serde", ["serde", "csv_manipulation"]),
 "serde": ("4", ["derive_guide", "error_handling"], ["serialize dan deserialize JSON/TOML dengan derive", "ubah tingkah laku dengan atribut `#[serde]`"], "csv_manipulation", ["csv_manipulation", "axum_guide"]),
 "csv_manipulation": ("4", ["serde", "file_operations"], ["baca dan tulis CSV dengan crate `csv` + serde", "proses fail CSV besar secara streaming"], "datetime_timezone", ["serde", "file_operations"]),
 "datetime_timezone": ("4", ["serde"], ["bezakan masa naive dan aware dalam chrono", "parse, format dan tukar zon waktu"], "currency_handling_rust", ["serde", "audit_trail_logging"]),
 "currency_handling_rust": ("4", ["large_numbers", "struct_enum"], ["simpan wang sebagai integer, bukan float", "tukar mata wang dan bundarkan dengan betul"], "network_programming", ["large_numbers", "serde"]),
 "network_programming": ("4", ["async"], ["tulis server dan client TCP/UDP", "guna `reqwest` sebagai HTTP client", "faham TLS dan WebSocket"], "axum_guide", ["axum_guide", "async_rust_guide"]),
 "axum_guide": ("4", ["async", "error_handling", "serde"], ["bina REST API dengan router, extractor (susunan yang betul) dan state", "reka satu `AppError` yang `IntoResponse` dan fahami penolakan automatik 400/415/422", "susun middleware Tower dengan betul (`Router::layer` lawan `ServiceBuilder`)", "uji Router tanpa rangkaian dengan `oneshot`", "baca dan betulkan 5 ralat axum yang paling biasa"], "askama_guide", ["askama_guide", "web_security", "struktur_aplikasi"]),
 "askama_guide": ("4", ["axum_guide"], ["render HTML dengan template Askama", "guna inheritance, macro dan filter custom"], "ps", ["axum_guide", "crud"]),
 "actix_web_guide": ("4", ["async", "serde"], ["bina REST API dengan Actix-web", "bandingkan Actix dengan Axum"], "ps", ["axum_guide"]),
 "ps": ("4", ["async", "error_handling"], ["terjemah prepared statement MySQLi ke SQLx", "petakan jenis MySQL ke jenis Rust"], "crud", ["crud", "web_security"]),
 "crud": ("4", ["axum_guide", "askama_guide", "ps"], ["bina aplikasi CRUD HTML dengan Axum + SQLx (MySQL) + Askama", "guna Post/Redirect/Get, validasi dengan input asal (422), dan padam melalui POST", "bezakan `query` + `.bind()` dengan `query!` (DATABASE_URL, `.sqlx/`)", "elak XSS dalam konteks JavaScript walaupun template melakukan escape", "uji handler CRUD dengan `oneshot` dan SQLite dalam memori"], "redis_integration", ["struktur_aplikasi", "ps"]),
 "redis_integration": ("4", ["async", "serde"], ["sambung ke Redis dan guna string, hash, list, set dan sorted set dengan jenis Rust yang betul", "urus TTL, connection pool (deadpool-redis) dan pub/sub tanpa kehilangan mesej", "pilih antara pipeline, MULTI/EXEC, WATCH dan skrip Lua, dan tahu MULTI tiada rollback", "bina cache-aside dengan pembatalan, sesi dan had kadar yang tidak kehilangan TTL", "uji lapisan cache terhadap Redis sebenar dan baca 5 ralat yang paling biasa"], "config_management", ["axum_guide", "web_security"]),
 "config_management": ("4", ["serde", "error_handling"], ["baca env var dan bezakan nilai tiada dengan nilai salah", "bina struct config bertaip yang disahkan semasa startup dan mengumpul semua ralat", "guna `.env` dengan `dotenvy` dengan selamat", "simpan rahsia dengan `secrecy` dan elak kebocoran melalui `Debug`", "gabung config berlapis dengan `figment`"], "web_security", ["struktur_aplikasi", "serde", "web_security"]),
 "web_security": ("4", ["axum_guide"], ["hash kata laluan dengan Argon2id dan tetapkan polisi mengikut NIST SP 800-63B rev 4", "tandatangan dan sahkan JWT dengan jsonwebtoken 12, dan faham batasnya", "cegah IDOR, SQL injection, XSS dan CSRF (Fetch Metadata + Origin)", "pasang had kadar yang betul di belakang proxy dan kunci akaun dengan tempoh", "baca dan betulkan 5 ralat keselamatan yang paling biasa"], "session_management", ["axum_guide", "redis_integration"]),
 "session_management": ("4", ["axum_guide", "web_security"], ["pilih antara cookie, sesi pelayan dan JWT", "pasang `tower-sessions` dengan flag cookie yang betul", "laksana login dengan `cycle_id` dan logout dengan `flush`", "kawal tamat tempoh `OnInactivity` dan pilih store production (Redis)", "uji aliran login tanpa rangkaian dengan `oneshot`"], "audit_trail_logging", ["web_security", "redis_integration", "askama_guide"]),
 "audit_trail_logging": ("4", ["axum_guide"], ["log berstruktur dengan `tracing`", "reka dan laksana audit trail", "pasang middleware audit"], "struktur_aplikasi", ["web_security", "debugging_guide"]),
 "deployment": ("4", ["config_management", "axum_guide", "async"], ["bina dan hantar binari release yang betul", "laksana liveness, readiness dan graceful shutdown", "jalankan aplikasi sebagai servis systemd atau Windows dengan kebenaran minimum", "sediakan pipeline CI dan deploy dengan sha256, sandaran dan rollback", "diagnosis masalah production dari log ke rangkaian"], "projects", ["config_management", "audit_trail_logging", "struktur_aplikasi"]),
 "struktur_aplikasi": ("4", ["modules_project_structure", "axum_guide"], ["susun projek REST API, web app, CLI dan workspace", "ikut konvensyen penamaan dan lapisan"], "deployment", ["modules_project_structure", "cargo"]),
 # ── Rujukan ─────────────────────────────────────────────────
 "topic-index": ("R", [], ["cari bab canonical untuk sesuatu konsep"], None, ["projects", "glosari"]),
 "projects": ("R", [], ["pilih projek latihan mengikut tahap"], None, ["topic-index"]),
 "glosari": ("R", [], ["cari maksud istilah Rust (Inggeris ↔ Melayu)"], None, ["topic-index", "special_symbols"]),
 "cheat-sheet": ("R", [], ["cari setara Rust bagi construct PHP"], None, ["rust_quick_reference", "thinking_in_rust_from_php"]),
 "rust_quick_reference": ("R", [], ["cari sintaks Rust mengikut topik"], None, ["cheat-sheet", "special_symbols"]),
 "rust_ownership_tree": ("R", ["ownership", "smart_pointers"], ["pilih antara borrow, `Rc`, `Arc` dan gabungannya"], None, ["ownership", "smart_pointers", "clone_vs_alternatives"]),
 "special_symbols": ("R", [], ["cari maksud simbol dan operator Rust"], None, ["glosari", "rust_quick_reference"]),
 "idiomatic_rust": ("R", ["error_handling", "trait_system"], ["ikut konvensyen nama API Rust (`as_`/`to_`/`into_`, getter tanpa `get_`)", "pilih jenis parameter yang betul (`&str`, `String`, `impl Into<String>`)", "kenal pasti dan betulkan anti-pattern biasa"], None, ["chaining_idiomatic", "design_patterns"]),
 "chaining_idiomatic": ("R", ["closures_iterators", "option_result"], ["tulis rantai iterator dan Option yang mudah dibaca", "tahu bila perlu memecahkan rantai"], None, ["idiomatic_rust", "closures_iterators"]),
 "design_patterns": ("R", ["trait_system"], ["guna builder, newtype, type state dan state machine dalam Rust", "laksana undo/redo dengan Command pattern (`Box<dyn Arahan>`)", "tahu pattern OOP yang tidak perlu dalam Rust"], None, ["idiomatic_rust", "orphan_rule"]),
 "syntax_tradeoffs": ("R", ["ownership", "generics"], ["faham kos dan faedah sintaks Rust yang terasa berat"], None, ["thinking_in_rust_from_php", "idiomatic_rust"]),
}

TAHAP = {"M": "Mula di sini", "1": "Tahap 1 · Asas", "2": "Tahap 2 · Pertengahan",
         "3": "Tahap 3 · Lanjutan", "4": "Tahap 4 · Production", "R": "Rujukan"}

def title(stem):
    """Short title as shown in SUMMARY.md (sidebar)."""
    import re as _re
    s = open(os.path.join(book, "SUMMARY.md"), encoding="utf-8").read()
    m = _re.search(r"\[([^\]]+)\]\(" + _re.escape(stem) + r"\.md\)", s)
    return m.group(1) if m else stem

def link(stem):
    return f"[{title(stem)}]({stem}.md)"

def minutes(stem):
    n = sum(1 for _ in open(os.path.join(book, stem + ".md"), encoding="utf-8"))
    if n < 300: return "±45 minit"
    if n < 700: return "±1.5 jam"
    if n < 1200: return "±2.5 jam"
    if n < 1600: return "±3.5 jam"
    return "±4 jam"

def card(stem):
    t, pre, obj, nxt, rel = D[stem]
    first = f"> 🧭 **{TAHAP[t]}**"
    if t != "R": first += f" · ⏱️ {minutes(stem)} (anggaran, termasuk latihan)"
    lines = ["<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->", first, ">"]
    if pre: lines += ["> 📋 **Prasyarat:** " + ", ".join(link(p) for p in pre), ">"]
    label = "Anda akan boleh" if t != "R" else "Guna halaman ini untuk"
    lines += [f"> 🎯 **{label}:**"] + [f"> - {o}" for o in obj] + [">"]
    tail = []
    if nxt: tail.append("➡️ **Seterusnya:** " + link(nxt))
    if rel: tail.append("🔗 **Berkaitan:** " + ", ".join(link(r) for r in rel))
    lines += ["> " + " · ".join(tail), "<!-- meta:end -->"]
    return "\n".join(lines)

missing = []
for stem in D:
    p = os.path.join(book, stem + ".md")
    if not os.path.exists(p):
        missing.append(stem); continue
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"\n*<!-- meta:start.*?<!-- meta:end -->\n*", "\n\n", s, count=1, flags=re.S)
    h1_end = s.index("\n") + 1
    rest = s[h1_end:].lstrip("\n")
    s = s[:h1_end] + "\n" + card(stem) + "\n\n" + rest
    open(p, "w", encoding="utf-8", newline="\n").write(s)
all_md = {os.path.splitext(f)[0] for f in os.listdir(book) if f.endswith(".md")} - {"README", "SUMMARY"}
print("no data for:", sorted(all_md - set(D)))
print("data but no file:", missing)
