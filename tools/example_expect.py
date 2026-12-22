"""Blocks that are MEANT to end differently, for check_examples.py --run and --tests.

Each entry is (chapter, text that only this block of the chapter contains, expected result).
check_examples.py reports an entry that matches no block or several, and a result that
differs from the entry, also when the block starts to pass.

Add an entry only after reading the chapter: the text must SAY that the program ends this way.
Not needed for ```rust,should_panic, or for a lab starter that stops at its own todo!().
"""

# Expected: exit code, "timeout", "stack overflow", or "skip" (never run it).
RUN = [
    # Lab starters with bugs: `cargo run` panics, or keeps asking when input ends (head-first).
    ("array.md", "struct Dewan<const B: usize, const L: usize> {", 101),
    ("debugging_guide.md", "//! Makmal: Resit — compile, berjalan, dan salah.", 101),
    ("head-first.md", "io::stdin().read_line(&mut teks)?;", "timeout"),
    ("interior_mutability.md", "type Rak = Rc<RefCell<BTreeMap<String, u32>>>;", 101),
    ("large_numbers.md", "enum RalatSaiz {", 101),
    ("unwrap_vs_question_mark.md", "Format(String),", 101),
    ("vector.md", "struct Lagu {", 101),
    # Examples that show a panic, an error or an exit code.
    ("debugging_guide.md", 'debug_assert!(!markah.is_empty(), "markah kosong");', 101),
    ("debugging_guide.md", "markah_ke(markah, markah.len())", 101),
    ("derive_guide.md", '#[command(name = "katalog-cli")]', 2),  # clap: --host is required
    ("error_handling.md", 'std::fs::read_to_string("test.txt")?;', 1),
    ("if_let.md", "std::process::exit(2)", 2),
    ("linkedlists.md", 'terakhir: {:?}", s.ambil());', "stack overflow"),
    ("option_result.md", 'cari_harga("gula").unwrap()', 101),
    ("unwrap_vs_question_mark.md", 'let sen: u32 = sen.parse()?;', 1),
    ("unwrap_vs_question_mark.md", "DILANGKAU: {sebab}", 1),
    ("unwrap_vs_question_mark.md", 'let hujah = ["12x"];', 1),
    # A server without graceful shutdown: it runs until it is killed, which is the point.
    ("deployment.md", '.route("/lambat", get(|| async {\n        tokio::time::sleep(Duration::from_millis(300)).await;\n        "laporan siap"\n    }));\n    let listener', "timeout"),
    # Two loops of a billion rounds, for --release only.
    ("benchmarking.md", "let n: u64 = 1_000_000_000;", "skip"),
]

# Expected: (tests passed, tests failed).
TESTS = [
    # Lab starters; the chapter gives these numbers under "`cargo test` sekarang".
    ("array.md", "struct Dewan<const B: usize, const L: usize> {", (3, 5)),
    ("array_techniques.md", "struct Baris {", (3, 5)),
    ("binaryheap.md", "/// Satu entri dalam giliran. Yang terbesar keluar dahulu.", (3, 5)),
    ("collection.md", "struct Produk {", (3, 4)),
    ("debugging_guide.md", "//! Makmal: Resit — compile, berjalan, dan salah.", (1, 3)),
    ("destructuring.md", "//! Makmal: Pembaca Fail Tetapan", (0, 5)),
    ("drop_lifecycle.md", "/// Diari: setiap buka dan tutup ditulis di sini", (3, 5)),
    ("hashmap.md", "kelas: String,", (3, 5)),
    ("hashsets.md", "type Perubahan = ", (3, 5)),
    ("head-first.md", "enum Arahan {", (3, 3)),
    ("if_let.md", "//! Makmal: Pengurai Log", (0, 4)),
    ("interior_mutability.md", "type Rak = Rc<RefCell<BTreeMap<String, u32>>>;", (3, 5)),
    ("large_numbers.md", "enum RalatSaiz {", (3, 5)),
    ("linkedlists.md", "kunci: String,", (3, 5)),
    ("move_vs_copy.md", "//! Makmal: Kaunter Kehadiran", (0, 4)),
    ("null_vs_rust.md", "type Tarikh = u32;", (3, 5)),
    ("queue_operations.md", "struct Kerja {", (3, 5)),
    ("thinking_in_rust_from_php.md", "/// Jumlah dalam sen, atau sebab borang itu ditolak.", (1, 4)),
    ("type_conversions.md", "Tenaga(String),", (3, 5)),
    ("unwrap_vs_question_mark.md", "Format(String),", (3, 5)),
    ("vector.md", "struct Lagu {", (3, 5)),
    # Examples that show a failing test; its output is printed under the block.
    ("modules_project_structure.md", "sen - peratus // salah", (0, 1)),
    ("debugging_guide.md", "fn gaji_lebih_masa(jam: i64, kadar_sen: i64) -> i64 {", (1, 1)),
    ("unit_testing.md", "fn percuma_bermula_tepat_seratus_ringgit() {", (0, 1)),
    ("unit_testing.md", "pub fn baca_umur(teks: &str) -> Result<u8, String> {", (0, 3)),
    ("unit_testing.md", 'aktif: bool', (1, 1)),
    ("unit_testing.md", "static NOMBOR: AtomicU32", (1, 1)),
    ("unit_testing.md", "MelebihiHad(u32),", (4, 1)),
    ("unit_testing.md", "pub fn bahagi(a: i32, b: i32) -> i32 {", (2, 1)),
]
