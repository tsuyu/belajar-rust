# 🧬 Clone: Bila Betul, Bila Salah, & Alternatifnya

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md), [Smart Pointers](smart_pointers.md)
>
> 🎯 **Anda akan boleh:**
> - anggar kos sesuatu `clone()` dan tentukan bila ia wajar
> - ganti clone dengan borrow, lifetime, `Arc`, `Cow`, move atau `thread::scope`
> - nilai cadangan `.clone()` dalam mesej compiler sebelum mengikutnya
>
> ➡️ **Seterusnya:** [Clone dalam Hot Path (Ukur & Refactor)](clone_bottleneck_refactor.md) · 🔗 **Berkaitan:** [Clone dalam Hot Path (Ukur & Refactor)](clone_bottleneck_refactor.md), [Rust Ownership Decision Tree](rust_ownership_tree.md)
<!-- meta:end -->

> "Sometimes the correct Rust solution is just cloning the value and moving on."
> Panduan pragmatik: bila clone adalah jawapan yang tepat,
> bila ia adalah masalah, dan apa alternatifnya.

> Bab ini rumah **canonical** untuk: kos `clone()`, bila clone memang jawapan yang betul,
> dan alternatifnya (`&`/`&str`/`&[T]`, lifetime, `Arc`, `Cow`, reka bentuk semula data,
> move, `thread::scope`), serta carta keputusan.

> 🧭 **Pasangan bab:** cara *mengesan dan mengukur* clone dalam hot path, pola clone yang
> berbahaya, dan Entry API tanpa alokasi berlebihan ada dalam
> [Clone Bottleneck & Refactor](clone_bottleneck_refactor.md). Asas move/Copy/clone pula
> dalam [Ownership](ownership.md#bab-5-clone--salin-explicit-).

---

## 🎬 Senario: Satu Konfigurasi, 50 Pengendali

Pelayan web anda memuat konfigurasi besar (senarai harga, peraturan diskaun, terjemahan)
sekali semasa mula. Ada 50 pengendali permintaan yang perlu *membaca* konfigurasi itu.

```text
Pilihan A: setiap pengendali dapat config.clone()
           → 50 salinan penuh dalam memori; setiap permintaan mungkin clone lagi.
Pilihan B: setiap pengendali dapat &config
           → compiler menolak jika pengendali hidup lebih lama (thread, task).
Pilihan C: Arc<Config>
           → satu salinan data; setiap pengendali hanya menyalin pointer.
```

Dan bila konfigurasi perlu dikemas kini semasa berjalan? Bila pula clone memang pilihan
yang paling munasabah? Bab ini ialah peta untuk keputusan itu.

## 🤔 Fikir Dulu

1. Adakah `Arc::clone(&data)` menyalin `data`?
2. Compiler cadangkan `.clone()` dalam mesej ralat. Patutkah anda sentiasa ikut?
3. Bila clone **lebih baik** daripada alternatifnya?

<details>
<summary>💡 Petunjuk</summary>

1. Tidak: ia hanya naikkan kiraan rujukan (operasi atomik) dan salin pointer. Lihat [Bab 5](#bab-5-alternatif-3--arct--shared-ownership-).
2. Tidak semestinya. Lihat [Dari Salah ke Betul](#-dari-salah-ke-betul-bila-compiler-cadangkan-clone).
3. Bila datanya kecil, tidak dalam hot path, atau alternatif menjadikan kod jauh lebih
   rumit. Lihat [Bab 2](#bab-2-bila-clone-adalah-jawapan-yang-betul-).
</details>

## 📄 Analogi: Dokumen di Pejabat

| Konsep | Analogi | Dalam Rust |
|---|---|---|
| `clone()` | Fotostat seluruh dokumen | `data.clone()` |
| Borrow `&T` | Tunjuk dokumen asal kepada rakan, dia baca di meja anda | `&data` |
| `Arc<T>` | Kongsi pautan ke satu dokumen dalam talian: ramai baca, satu salinan | `Arc::clone(&data)` |
| `Cow<T>` | Baca dokumen asal; fotostat **hanya** bila perlu menconteng | `Cow::Borrowed` → `Cow::Owned` |
| Move | Serah dokumen asal; anda tak simpan salinan | `fungsi(data)` |

Fotostat satu halaman murah. Fotostat 500 halaman untuk setiap orang yang hanya mahu
membaca ialah pembaziran.


---

## Premis Utama

```
Rust borrow checker kadang-kala menolak kod yang "sepatutnya" berfungsi.
Response programmer baru: tambah .clone() sehingga compile.
Response programmer advance: cuba elak clone sepenuhnya.

KEDUANYA SALAH kadang-kala.

Jawapan yang betul: FIKIR dulu.

  "Adakah clone ini murah? Ya → clone dan teruskan."
  "Adakah clone ini dalam hot loop? Mungkin perlu refactor."
  "Adakah clone di sini menyelesaikan masalah sebenar? → clone."
  "Adakah clone menyembunyikan design problem? → refactor."
```

---

## Peta Panduan

```
Bab 1  → Kos Clone — Apa Yang Sebenarnya Berlaku
Bab 2  → Bila Clone ADALAH Jawapan Yang Betul
Bab 3  → Alternatif #1: Borrowing (&, &mut)
Bab 4  → Alternatif #2: Lifetime Annotation
Bab 5  → Alternatif #3: Arc<T> — Shared Ownership
Bab 6  → Alternatif #4: Cow<T> — Clone On Write
Bab 7  → Alternatif #5: Redesign Struktur Data
Bab 8  → Alternatif #6: Move Instead of Clone
Bab 9  → Decision Flowchart
🔬     → Di Bawah Tabir: apa yang clone() sebenarnya buat
🧪     → Dari Salah ke Betul: bila compiler cadangkan .clone()
❓     → Apa Jadi Kalau…?
🏗️     → Makmal: Refactor Sistem Pekerja
✅     → Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan
```

---

# BAB 1: Kos Clone — Apa Yang Sebenarnya Berlaku 💰

## Bukan Semua Clone Sama

```rust
// ── Clone yang MURAH (hampir free) ───────────────────────────
let n: i32 = 42;
let n2 = n.clone(); // 4 bytes copy pada stack — tidak beza dengan n2 = n

let f: f64 = 3.14;
let f2 = f.clone(); // 8 bytes — Copy type, clone = copy

let b: bool = true;
let b2 = b; // BUKAN clone — Copy, terus copy stack

// ── Clone yang SEDERHANA (kecil, OK dalam kebanyakan kes) ─────
let s: String = "hello".into();
let s2 = s.clone(); // heap allocation + 5 bytes copy → OK untuk sekali guna

// ── Clone yang MAHAL (perlu fikir dua kali) ──────────────────
let v: Vec<String> = vec!["ali".into(), "siti".into(), "amin".into()];
let v2 = v.clone();
// → Allocate Vec baru
// → Clone SETIAP String (3 × heap allocation!)
// Semakin besar Vec, semakin mahal!

// ── Clone yang SANGAT MAHAL (dalam loop = disaster) ──────────
let data: Vec<Vec<u8>> = vec![vec![0u8; 1000]; 100];
// → 100 × 1000 bait = 100 KB data
for _ in 0..1000 {
    let _salinan = data.clone(); // 101 alokasi + salin 100 KB SETIAP pusingan
}                                // = 101 000 alokasi dan 100 MB disalin keseluruhan

// ── Summary: kos clone bergantung pada APA yang di-clone ──────
// Copy types (i32, f64, bool, char, &T):  clone ≈ assignment (free)
// Small String/Vec:                        OK, tapi ada allocation
// Large Vec, nested structures:            MAHAL, perlu fikir
// Arc<T>:                                 clone = atomic increment (murah!)
```

---

## 🧠 Brain Teaser #1

Yang mana lebih mahal?

```rust
use std::sync::Arc;

// A
let a: Arc<Vec<String>> = Arc::new(vec!["panjang".repeat(1000); 100]);
let a2 = a.clone();

// B
let b: Vec<String> = vec!["panjang".repeat(1000); 100];
let b2 = b.clone();

// C
let c: i32 = 42;
let c2 = c.clone();
```

<details>
<summary>👀 Jawapan</summary>

```
C (i32.clone()):
  → 4 bytes pada stack
  → hampir free

A (Arc::clone()):
  → HANYA increment reference counter (atomic operation)
  → Data TIDAK disalin! Arc kongsi data yang sama
  → ~nanoseconds, tidak kira saiz data

B (Vec<String>.clone()):
  → Allocate Vec baru
  → Clone SETIAP String: 100 alokasi, setiap satu 7 000 bait ("panjang" × 1000)
  → Salin ~700 KB data
  → PALING MAHAL walaupun terlihat "biasa"

Dari murah ke mahal: C < A <<< B

Pelajaran:
  Arc::clone() adalah MURAH walaupun data besar!
  Arc hanya clone pointer, bukan data.
  Inilah sebab Arc ada — untuk share data tanpa clone data sebenar.
```
</details>

---

# BAB 2: Bila Clone ADALAH Jawapan Yang Betul ✅

## Kes 1: Setup & Initialization

```rust
use std::sync::Arc;

struct Config {
    host:     String,
    port:     u16,
    pekerja:  u32,
}

fn main() {
    let config = Arc::new(Config {
        host: "localhost".into(),
        port: 8080,
        pekerja: 4,
    });

    // ✔ Clone Arc untuk thread — ini BETUL dan murah
    let mut handles = Vec::new();
    for i in 0..config.pekerja {
        let cfg = Arc::clone(&config); // ← BETUL! clone Arc, bukan data
        handles.push(std::thread::spawn(move || {
            println!("Thread {} mendengar pada {}:{}",
                i, cfg.host, cfg.port);
        }));
    }
    // Tunggu semua thread; tanpa join, main mungkin tamat sebelum mereka mencetak
    for h in handles {
        h.join().unwrap();
    }
}
```

---

## Kes 2: API Boundary — Bila Caller Perlu Ownership

```rust
// Situasi: fungsi perlu hantar String ke API luar yang ambil ownership

struct EmailSender;

impl EmailSender {
    fn hantar(&self, kepada: String, subjek: String, badan: String) {
        // API ini ambil ownership — tidak dapat &str
        println!("Hantar ke: {}", kepada);
    }
}

fn main() {
    let penerima = "ali@email.com".to_string();
    let subjek   = "Laporan Bulanan".to_string();
    let badan    = "Kandungan laporan...".to_string();

    let pengirim = EmailSender;

    // ✔ Clone di sini adalah BETUL — kita perlu kekalkan nilai-nilai ini
    pengirim.hantar(
        penerima.clone(), // ← clone untuk API
        subjek.clone(),
        badan.clone(),
    );

    // Masih perlu nilai-nilai ini selepas hantar
    println!("Emel dihantar kepada: {}", penerima);
    println!("Subjek: {}", subjek);

    // Alternatif: refactor EmailSender untuk terima &str
    // Tapi kalau ia dari crate luar yang tidak boleh diubah → clone adalah betul!
}
```

---

## Kes 3: Test & Debugging

```rust
#[derive(Debug, Clone, PartialEq)]
struct Dokumen {
    tajuk: String,
    diproses: bool,
}

fn transform(mut d: Dokumen) -> Dokumen {
    d.diproses = true;
    d
}

fn main() {
    let d = Dokumen { tajuk: "contoh".to_string(), diproses: false };
    println!("{:?}", transform(d));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn transform_hanya_mengubah_status() {
        let asal = Dokumen { tajuk: "contoh".to_string(), diproses: false };

        // ✔ Clone dalam test adalah FINE: `transform` mengambil nilainya,
        //   dan kita masih perlukan `asal` untuk membandingkan
        let hasil = transform(asal.clone());

        assert_eq!(hasil, Dokumen { diproses: true, ..asal });
    }
}
```

---

## Kes 4: Prototype & Early Development

```rust,ignore
// Semasa prototype — CLONE DAHULU, optimize kemudian
// "Make it work, make it right, make it fast"

fn proses_data_v1(data: Vec<Item>) -> Vec<HasilItem> {
    data.iter()
        .map(|item| {
            // ✔ Clone dalam prototype — nak pastikan logik betul dulu
            let mut salinan = item.clone();
            salinan.proses();
            HasilItem::dari(salinan)
        })
        .collect()
}

// Selepas logik betul, optimize:
fn proses_data_v2(data: &[Item]) -> Vec<HasilItem> {
    data.iter()
        .map(|item| HasilItem::dari_ref(item)) // tiada clone!
        .collect()
}
```

---

## Kes 5: Small, Copy-like Data

```rust
#[derive(Clone, Copy)] // boleh jadi Copy!
struct Titik { x: f32, y: f32 }

#[derive(Clone)]
struct WarnaNama(String);

fn main() {
    // ✔ Titik: Copy type — clone adalah assignment
    let t1 = Titik { x: 1.0, y: 2.0 };
    let t2 = t1; // auto-copy, tidak ada "clone" sebenarnya
    println!("{} {}", t1.x, t2.x); // t1 masih valid!

    // ✔ WarnaNama kecil — clone adalah OK
    let merah = WarnaNama("Merah".into());
    let juga_merah = merah.clone();
    println!("{}", merah.0); // "Merah"
}
```

---

# BAB 3: Alternatif #1 — Borrowing (&, &mut) 🔗

## Paling Biasa: Guna &str Bukan String

```rust,ignore
// ❌ Clone tidak perlu — parameter ambil ownership
fn hitung_vokal(s: String) -> usize {
    s.chars().filter(|c| "aeiou".contains(*c)).count()
}

fn main() {
    let nama = "Ali Ahmad".to_string();
    let v = hitung_vokal(nama.clone()); // clone! kenapa?
    println!("{}: {} vokal", nama, v);
}

// ✔ Guna &str — tidak perlu clone langsung
fn hitung_vokal(s: &str) -> usize {
    s.chars().filter(|c| "aeiou".contains(*c)).count()
}

fn main() {
    let nama = "Ali Ahmad".to_string();
    let v = hitung_vokal(&nama); // tiada clone!
    println!("{}: {} vokal", nama, v);

    // Boleh panggil dengan &str terus
    let v2 = hitung_vokal("Siti Hawa");
    // Dan dengan String via auto-deref
    let v3 = hitung_vokal(&nama);
}

// ── Panduan: String parameter ─────────────────────────────────
//
// fn f(s: String)    → ambil ownership, caller mesti clone atau move
// fn f(s: &str)      → pinjam, boleh terima &String dan &str
// fn f(s: &String)   → terlalu spesifik, guna &str!
// fn f(s: impl Into<String>) → flexible, ambil ownership bila perlu
```

---

## &[T] Bukan Vec\<T\>

```rust,ignore
// ❌ Vec parameter — paksa caller clone atau move
fn jumlah(v: Vec<i32>) -> i32 { v.iter().sum() }

fn main() {
    let data = vec![1, 2, 3, 4, 5];
    let j1 = jumlah(data.clone()); // clone!
    let j2 = jumlah(data.clone()); // clone lagi!
    println!("{} {}", j1, j2);
}

// ✔ &[T] — flexible, tidak perlu clone
fn jumlah(v: &[i32]) -> i32 { v.iter().sum() }

fn main() {
    let data = vec![1, 2, 3, 4, 5];
    let arr = [1, 2, 3, 4, 5];

    let j1 = jumlah(&data);    // Vec<i32> → &[i32] auto
    let j2 = jumlah(&data);    // Boleh guna berkali-kali!
    let j3 = jumlah(&arr);     // Array pun OK!
    let j4 = jumlah(&data[1..]); // Slice pun OK!

    println!("{} {} {} {}", j1, j2, j3, j4);
}
```

---

## Borrow dalam Struct

```rust,ignore
// ❌ Struct simpan String — setiap penggunaan perlu clone
struct LaporanBuruk {
    tajuk:    String,
    penulis:  String,
    kandungan: String,
}

fn cetak_laporan(laporan: &LaporanBuruk) {
    let t = laporan.tajuk.clone(); // kenapa clone?
    println!("Laporan: {}", t);
}

// ✔ Guna &str dalam struct (dengan lifetime)
struct Laporan<'a> {
    tajuk:    &'a str,
    penulis:  &'a str,
    kandungan: &'a str,
}

fn cetak_laporan(laporan: &Laporan) {
    println!("Laporan: {}", laporan.tajuk); // tiada clone!
}

fn main() {
    let tajuk = "Laporan Q1 2024".to_string();
    let l = Laporan {
        tajuk:    &tajuk,
        penulis:  "Ali Ahmad",
        kandungan: "...",
    };
    cetak_laporan(&l);
}
```

---

# BAB 4: Alternatif #2 — Lifetime Annotation ⏳

## Bila Borrow Perlu Lifetime

```rust
// Situasi: fungsi return reference yang hidup selama input

// ❌ Terpaksa clone kerana tidak tahu dari mana reference datang
fn terpanjang_clone(s1: &str, s2: &str) -> String {
    if s1.len() >= s2.len() {
        s1.to_string() // clone!
    } else {
        s2.to_string() // clone!
    }
}

// ✔ Guna lifetime — return reference ke salah satu input
fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str {
    if s1.len() >= s2.len() { s1 } else { s2 }
    // tiada clone! Return reference terus
}

fn main() {
    let s1 = String::from("panjang sekali");
    let hasil;
    {
        let s2 = String::from("pendek");
        hasil = terpanjang(&s1, &s2);
        println!("Terpanjang: {}", hasil); // OK di dalam scope s2
    }
    // println!("{}", hasil); // ERROR! s2 sudah drop
}
```

---

## Struct dengan Lifetime

```rust
// Bila struct perlu pinjam data (bukan simpan salinan)

struct PemilihToken<'a> {
    teks:    &'a str,
    kedudukan: usize,
}

impl<'a> PemilihToken<'a> {
    fn baru(teks: &'a str) -> Self {
        PemilihToken { teks, kedudukan: 0 }
    }

    fn seterusnya(&mut self) -> Option<&'a str> {
        if self.kedudukan >= self.teks.len() {
            return None;
        }
        let mula = self.kedudukan;
        // Cari token seterusnya...
        let akhir = self.teks[mula..]
            .find(|c: char| c.is_whitespace())
            .map(|i| mula + i)
            .unwrap_or(self.teks.len());
        self.kedudukan = akhir + 1;
        Some(&self.teks[mula..akhir]) // reference ke data asal, tiada clone!
    }
}

fn main() {
    let ayat = String::from("Ali Ahmad bekerja di BAYU");
    let mut pemilih = PemilihToken::baru(&ayat);

    while let Some(token) = pemilih.seterusnya() {
        println!("Token: '{}'", token); // tiada clone sepanjang proses!
    }
}
```

---

# BAB 5: Alternatif #3 — Arc\<T\> — Shared Ownership 🔄

## Arc untuk Data Kongsi Tanpa Clone Data

```rust
use std::sync::Arc;

// ❌ Clone data besar untuk setiap thread
fn dengan_clone() {
    let data: Vec<u8> = vec![0u8; 1_000_000]; // 1MB

    let mut handles = Vec::new();
    for i in 0..4 {
        let salinan = data.clone(); // clone 1MB setiap kali!
        handles.push(std::thread::spawn(move || {
            println!("Thread {}: {} bytes", i, salinan.len());
        }));
    }
    for h in handles { h.join().unwrap(); }
}

// ✔ Arc — share data tanpa clone
fn dengan_arc() {
    let data: Arc<Vec<u8>> = Arc::new(vec![0u8; 1_000_000]); // 1MB

    let mut handles = Vec::new();
    for i in 0..4 {
        let d = Arc::clone(&data); // hanya clone POINTER (atomic increment)
        handles.push(std::thread::spawn(move || {
            println!("Thread {}: {} bytes", i, d.len()); // baca data kongsi
        }));
    }
    for h in handles { h.join().unwrap(); }
    // Data 1MB hanya SATU salinan dalam memory!
}

// ── Arc dalam App State ───────────────────────────────────────
#[derive(Clone)] // Clone hanya clone Arc pointers, bukan data!
struct AppState {
    konfigurasi: Arc<Konfigurasi>,      // shared, immutable
    senarai_pengguna: Arc<Vec<String>>, // shared, baca sahaja
}

struct Konfigurasi { host: String, port: u16 }

fn main() {
    let state = AppState {
        konfigurasi: Arc::new(Konfigurasi {
            host: "localhost".into(),
            port: 8080,
        }),
        senarai_pengguna: Arc::new(vec!["ali".into(), "siti".into()]),
    };

    // AppState::clone() = clone Arc pointers sahaja = murah!
    let state2 = state.clone();
    let state3 = state.clone();

    println!("{}:{}", state.konfigurasi.host, state.konfigurasi.port);
    // Semua state shares data yang sama dalam memory
}
```

---

## Arc + Mutex untuk Mutable Shared Data

```rust
use std::sync::{Arc, Mutex};

// Bila data perlu berubah dari banyak thread
struct KiraanKongsi {
    nilai: Arc<Mutex<u64>>,
}

impl Clone for KiraanKongsi {
    fn clone(&self) -> Self {
        // Clone Arc (murah), bukan Mutex content (data tidak clone)
        KiraanKongsi { nilai: Arc::clone(&self.nilai) }
    }
}

impl KiraanKongsi {
    fn baru() -> Self { KiraanKongsi { nilai: Arc::new(Mutex::new(0)) } }
    fn tambah(&self) { *self.nilai.lock().unwrap() += 1; }
    fn baca(&self) -> u64 { *self.nilai.lock().unwrap() }
}
```

---

# BAB 6: Alternatif #4 — Cow\<T\> — Clone On Write 🐄

## Clone HANYA Bila Perlu Mengubah

```rust
use std::borrow::Cow;

// Cow<'a, str> boleh jadi:
// - Borrowed(&'a str) → borrow, tiada allocation
// - Owned(String)     → milik sendiri, ada allocation

// ── Guna: Fungsi yang mungkin atau tidak perlu ubah ──────────

fn bersihkan(input: &str) -> Cow<'_, str> {
    if input.contains("  ") {
        // Perlu ubah → Owned (allocation berlaku)
        Cow::Owned(input.replace("  ", " "))
    } else {
        // Tidak perlu ubah → Borrowed (tiada allocation!)
        Cow::Borrowed(input)
    }
}

fn demo_teks() {
    let s1 = "hello world";        // tiada double space
    let s2 = "hello  world";       // ada double space

    let r1 = bersihkan(s1); // Cow::Borrowed → tiada allocation!
    let r2 = bersihkan(s2); // Cow::Owned   → allocation berlaku

    println!("{}", r1); // hello world
    println!("{}", r2); // hello world (cleaned)

    // Guna Cow seperti &str
    fn papar(s: &str) { println!("{}", s); }
    papar(&r1); // auto-deref Cow → &str
    papar(&r2);
}

// ── Cow<[T]> untuk Vec ────────────────────────────────────────

fn tambah_kalau_perlu(data: &[i32], tambah: i32) -> Cow<'_, [i32]> {
    if data.contains(&tambah) {
        Cow::Borrowed(data)    // sudah ada, tidak perlu clone!
    } else {
        let mut baru = data.to_vec(); // clone hanya bila perlu
        baru.push(tambah);
        Cow::Owned(baru)
    }
}

fn demo_vec() {
    let data = vec![1, 2, 3, 4, 5];

    let r1 = tambah_kalau_perlu(&data, 3); // Borrowed — 3 sudah ada
    let r2 = tambah_kalau_perlu(&data, 6); // Owned — perlu tambah 6

    println!("{:?}", r1); // [1, 2, 3, 4, 5]
    println!("{:?}", r2); // [1, 2, 3, 4, 5, 6]
}

fn main() {
    demo_teks();
    demo_vec();
}
```

---

## Cow dalam Struct

```rust
use std::borrow::Cow;

// Struct yang boleh borrow ATAU own data
struct Rekod<'a> {
    nama: Cow<'a, str>,
    data: Cow<'a, [u8]>,
}

impl<'a> Rekod<'a> {
    // Buat dengan borrow (tiada allocation)
    fn dari_ref(nama: &'a str, data: &'a [u8]) -> Self {
        Rekod {
            nama: Cow::Borrowed(nama),
            data: Cow::Borrowed(data),
        }
    }

    // Buat dengan owned data (ada allocation)
    fn dengan_owned(nama: String, data: Vec<u8>) -> Self {
        Rekod {
            nama: Cow::Owned(nama),
            data: Cow::Owned(data),
        }
    }

    // Ubah nama — akan clone jika masih borrowed
    fn tetapkan_nama(&mut self, nama_baru: &str) {
        self.nama = Cow::Owned(nama_baru.to_string());
    }
}

fn main() {
    let nama = "Ali Ahmad";
    let data = vec![1u8, 2, 3];

    let mut r = Rekod::dari_ref(nama, &data); // tiada allocation
    println!("{}", r.nama); // borrow

    r.tetapkan_nama("Ali Ahmad Bin Omar"); // baru clone
    println!("{}", r.nama); // owned
}
```

---

# BAB 7: Alternatif #5 — Redesign Struktur Data 🏗️

## Elak Clone dengan Split Ownership

```rust
// ❌ Masalah: dua struct perlu data yang sama
struct A {
    nama: String,
    data: Vec<u8>,
}

struct B {
    nama:       String,   // sama dengan A.nama — perlu clone!
    metadata:   String,
}

fn proses(a: &A) -> B {
    B {
        nama:     a.nama.clone(), // ← clone diperlukan
        metadata: "processed".into(),
    }
}

// ✔ Penyelesaian: Guna ID/reference, bukan clone data
struct DataStore {
    data: Vec<ItemData>,  // data sebenar disimpan di sini sahaja
}

struct ItemData {
    nama: String,
    data: Vec<u8>,
}

struct ItemView {
    id:       usize,     // index ke DataStore
    metadata: String,
}

impl DataStore {
    fn dapatkan(&self, id: usize) -> &ItemData {
        &self.data[id]
    }

    fn proses(&self, id: usize) -> ItemView {
        ItemView {
            id,                     // hanya simpan ID, tiada clone data!
            metadata: "processed".into(),
        }
    }
}
```

---

## Extract Shared Data ke Bahagian Berasingan

```rust
// ❌ Setiap Pekerja simpan salinan konfigurasi
struct PekerjaLama {
    nama:      String,
    host_api:  String,  // sama untuk semua pekerja!
    port_api:  u16,     // sama untuk semua pekerja!
    timeout:   u32,     // sama untuk semua pekerja!
}

// ✔ Kongsi konfigurasi melalui Arc
use std::sync::Arc;

struct KonfigApp {
    host_api: String,
    port_api: u16,
    timeout:  u32,
}

struct Pekerja {
    nama:    String,
    konfig:  Arc<KonfigApp>,  // share konfigurasi, tiada clone data!
}

fn main() {
    let konfig = Arc::new(KonfigApp {
        host_api: "api.example.com".into(),
        port_api: 443,
        timeout:  30,
    });

    let pekerja: Vec<Pekerja> = vec!["Ali", "Siti", "Amin"]
        .into_iter()
        .map(|nama| Pekerja {
            nama:   nama.into(),
            konfig: Arc::clone(&konfig), // murah — hanya clone pointer
        })
        .collect();

    for p in &pekerja {
        println!("{} → {}:{}", p.nama, p.konfig.host_api, p.konfig.port_api);
    }
    // KonfigApp data hanya ADA SATU salinan dalam memory!
}
```

---

# BAB 8: Alternatif #6 — Move Instead of Clone ➡️

## Move Ownership Daripada Clone

```rust,ignore
// ❌ Clone untuk "bagi" data ke fungsi
fn proses(data: Vec<u8>) {
    println!("Data: {} bytes", data.len());
}

fn main() {
    let data = vec![0u8; 1000];
    proses(data.clone()); // clone!
    proses(data.clone()); // clone lagi!
    println!("{}", data.len()); // kita masih perlukan data
}

// ✔ Fikir: adakah kita BETUL-BETUL perlu data selepas panggil fungsi?

// Kes A: Ya, perlu kekalkan data → guna &[u8]
fn proses(data: &[u8]) { println!("{} bytes", data.len()); }

// Kes B: Tidak perlu selepas ini → move terus
fn proses(data: Vec<u8>) { println!("{} bytes", data.len()); }

fn main_b() {
    let data = vec![0u8; 1000];
    proses(data); // MOVE — tiada clone!
    // data tidak boleh digunakan lagi — tapi kita tidak perlukan!
}
```

---

## Builder Pattern — Move dalam Chain

```rust
// Builder pattern guna move untuk elak clone
struct PembinaPermintaan {
    url:      String,
    headers:  Vec<(String, String)>,
    body:     Option<String>,
}

impl PembinaPermintaan {
    fn baru(url: &str) -> Self {
        PembinaPermintaan {
            url:     url.into(),
            headers: Vec::new(),
            body:    None,
        }
    }

    // Setiap method consume self dan return self baru
    // Tiada clone diperlukan!
    fn header(mut self, k: &str, v: &str) -> Self {
        self.headers.push((k.into(), v.into()));
        self // move self
    }

    fn body(mut self, b: &str) -> Self {
        self.body = Some(b.into());
        self
    }

    fn bina(self) -> Permintaan {
        Permintaan { url: self.url, headers: self.headers, body: self.body }
    }
}

struct Permintaan { url: String, headers: Vec<(String, String)>, body: Option<String> }

fn main() {
    // Move chain — tiada clone!
    let req = PembinaPermintaan::baru("https://api.example.com")
        .header("Authorization", "Bearer token")
        .header("Content-Type", "application/json")
        .body(r#"{"id": 1}"#)
        .bina();
}
```

---

# BAB 9: Decision Flowchart 🗺️

## Bila Jumpa "Cannot Move / Borrow"

```
Compiler kata tidak boleh borrow/move? Tanya:

1. FUNGSI/METHOD apa yang panggil?
   └─ Ambil &str? → hantar &string (bukan .clone())
   └─ Ambil &[T]? → hantar &vec (bukan .clone())
   └─ Ambil T (owned)? → teruskan...

2. Adakah kita perlukan nilai asal SELEPAS panggil?
   └─ TIDAK → MOVE terus (bukan clone)
   └─ YA    → teruskan...

3. Berapa mahal clone ini?
   └─ Copy type (i32, bool, f64)?    → clone/copy BEBAS
   └─ Small String ("hello")?        → clone OK, sekali sahaja
   └─ Large Vec/HashMap/nested?      → teruskan...

4. Adakah data dikongsi antara beberapa pemilik?
   └─ YA, thread yang tamat dalam fungsi yang sama → thread::scope (pinjam terus!)
   └─ YA, multi-thread → guna Arc<T> (clone pointer, bukan data)
   └─ YA, single-thread → guna Rc<T> atau restructure

5. Adakah fungsi kadang-kala ubah, kadang-kala tidak?
   └─ YA → guna Cow<T>

6. Boleh ubah fungsi signature untuk terima reference?
   └─ fn f(s: String) → fn f(s: &str)
   └─ fn f(v: Vec<T>) → fn f(v: &[T])

7. Boleh tambah lifetime parameter?
   └─ struct S { x: String } → struct S<'a> { x: &'a str }

8. Masih perlu clone selepas semua di atas?
   └─ YA → CLONE DAN TERUSKAN. Ini adalah jawapan yang betul!
```

---

## Jadual Rujukan Pantas

```
SITUASI                          PILIHAN TERBAIK
────────────────────────────────────────────────────────────────
Read-only access                 &T atau &str atau &[T]
Fungsi yang mungkin/tidak ubah  Cow<T>
Shared immutable data, threads  Arc<T>
Shared mutable data, threads    Arc<Mutex<T>>
Shared, single thread           Rc<T> atau Rc<RefCell<T>>
Fungsi ambil String/Vec owner   Move (jika tidak perlu lagi)
Small, Copy types                Clone atau Copy terus
Test code                        Clone bebas
Setup/init code                  Clone OK
Prototype                        Clone dulu, optimize kemudian
External API yang ambil owned    Clone atau redesign
Performance critical path        Profile dulu, optimize kemudian
```

---

# 🔬 Di Bawah Tabir: Apa Yang `clone()` Sebenarnya Buat

| Ungkapan | Apa berlaku | Kos |
|---|---|---|
| `#[derive(Clone)]` | Compiler jana `clone()` yang memanggil `clone()` pada **setiap field** | Jumlah kos semua field |
| `String::clone`, `to_string()`, `to_owned()` pada `&str` | Alokasi heap baru + salin semua bait | Ikut panjang teks |
| `Vec<T>::clone`, `to_vec()` | Alokasi buffer baru + `clone()` setiap elemen | 1 alokasi + kos setiap elemen (`Vec<String>` = 1 + n alokasi) |
| `.iter().cloned()` / `.copied()` | Clone/Copy setiap item yang lalu | `copied()` untuk jenis Copy: tiada alokasi |
| `Rc::clone(&rc)` | Naikkan kiraan rujukan (biasa) + salin pointer | Sangat murah, satu thread sahaja |
| `Arc::clone(&arc)` | Naikkan kiraan rujukan secara **atomik** + salin pointer | Murah; sedikit lebih mahal daripada `Rc` |
| `Cow::Borrowed(x)` | Simpan pinjaman, tiada salinan | Tiada |
| `cow.to_mut()` / `into_owned()` | Clone **hanya** jika masih `Borrowed` | Kos clone, sekali sahaja |

Perkara yang sering terlepas pandang:

- **`to_string()`, `to_owned()`, `to_vec()`, `collect()` juga "clone"**, cuma tidak
  bernama `clone`. Mencari `.clone()` sahaja dalam kod tidak cukup.
- **`#[derive(Clone)]` pada struct yang memegang `Arc<T>`** menjadikan clone struct itu
  murah: yang disalin hanya pointer. Inilah corak `AppState` dalam Axum.
- **Compiler tidak memberi amaran** tentang clone yang tidak perlu. Clippy ada beberapa
  lint (contohnya `redundant_clone`), tetapi cara pasti ialah mengukur. Lihat
  [Clone Bottleneck › Ukur](clone_bottleneck_refactor.md#-makmal-ukur-sebelum-refactor).

---

# 🧪 Dari Salah ke Betul: Bila Compiler Cadangkan `.clone()`

Banyak mesej ralat berakhir dengan `help: consider cloning the value if the performance
cost is acceptable`. Cadangan itu selalunya **compile**, tetapi bukan selalunya terbaik.
Output di bawah ialah output sebenar `cargo build` (rustc 1.100.1, edition 2024; pada
Windows laluan dipapar `src\main.rs`). Ralat klasik E0382 dan E0505 dibincang dalam
[Ownership › Dari Salah ke Betul](ownership.md#-dari-salah-ke-betul-5-error-ownership-paling-biasa).

## Ralat 1: E0507 — getter yang cuba memindahkan field

```rust,compile_fail,E0507
struct Pekerja {
    nama: String,
}

impl Pekerja {
    fn nama(&self) -> String {
        self.nama
    }
}

fn main() {
    let p = Pekerja { nama: String::from("Aminah") };
    println!("{}", p.nama());
}
```

```text
error[E0507]: cannot move out of `self.nama` which is behind a shared reference
 --> src/main.rs:7:9
  |
7 |         self.nama
  |         ^^^^^^^^^ move occurs because `self.nama` has type `String`, which does not implement the `Copy` trait
  |
help: consider cloning the value if the performance cost is acceptable
  |
7 |         self.nama.clone()
  |                  ++++++++
```

`self.nama.clone()` berfungsi, tetapi setiap panggilan getter = satu alokasi. Getter
biasanya hanya perlu memberi pinjaman:

```rust
struct Pekerja {
    nama: String,
}

impl Pekerja {
    fn nama(&self) -> &str {
        &self.nama
    }
}

fn main() {
    let p = Pekerja { nama: String::from("Aminah") };
    println!("{}", p.nama());
}
```

**Prinsip:** getter pulangkan `&str`/`&[T]`/`&T`. Biar pemanggil yang memutuskan sama ada
mahu `.to_string()`.

## Ralat 2: E0373 — thread meminjam data tempatan

```rust,compile_fail,E0373
use std::thread;

fn main() {
    let senarai = vec![String::from("beras"), String::from("gula")];
    let h = thread::spawn(|| {
        println!("{} item", senarai.len());
    });
    h.join().unwrap();
    println!("{:?}", senarai);
}
```

```text
error[E0373]: closure may outlive the current function, but it borrows `senarai`, which is owned by the current function
 --> src/main.rs:5:27
  |
5 |     let h = thread::spawn(|| {
  |                           ^^ may outlive borrowed value `senarai`
6 |         println!("{} item", senarai.len());
  |                             ------- `senarai` is borrowed here
  |
note: function requires argument type to outlive `'static`
 --> src/main.rs:5:13
  |
5 |       let h = thread::spawn(|| {
  |  _____________^
6 | |         println!("{} item", senarai.len());
7 | |     });
  | |______^
help: to force the closure to take ownership of `senarai` (and any other referenced variables), use the `move` keyword
  |
5 |     let h = thread::spawn(move || {
  |                           ++++
```

Ikut cadangan `move`, dan anda dapat **E0382** kerana `senarai` masih digunakan selepas
thread (baris 9), dan compiler kini pula cadangkan "consider cloning the value before
moving it into the closure". Dua jalan keluar tanpa clone:

- **`Arc`**: bila thread memang perlu hidup bebas.
- **`thread::scope`** (std, sejak Rust 1.63): bila semua thread selesai sebelum fungsi
  ini meneruskan. Thread dalam skop **boleh meminjam** data tempatan:

```rust
use std::thread;

fn main() {
    let senarai = vec![String::from("beras"), String::from("gula")];
    thread::scope(|s| {
        s.spawn(|| println!("{} item", senarai.len()));
        s.spawn(|| println!("pertama: {}", senarai[0]));
    }); // semua thread dalam skop dijamin tamat di sini
    println!("{:?}", senarai);
}
```

Output (susunan dua baris pertama boleh bertukar kerana dua thread berjalan serentak):

```text
2 item
pertama: beras
["beras", "gula"]
```

**Prinsip:** `'static` datang daripada `thread::spawn`, bukan daripada thread itu sendiri.
Kalau kerja selesai dalam fungsi yang sama, `thread::scope` membolehkan pinjaman.

## Ralat 3: E0502 — baca nilai `HashMap` kemudian ubah map

```rust,compile_fail,E0502
use std::collections::HashMap;

fn main() {
    let mut harga: HashMap<String, u32> = HashMap::new();
    harga.insert("beras".into(), 1290);
    let lama = harga.get("beras").unwrap();
    harga.insert("beras".into(), *lama + 100);
    println!("{lama}");
}
```

```text
error[E0502]: cannot borrow `harga` as mutable because it is also borrowed as immutable
 --> src/main.rs:7:5
  |
6 |     let lama = harga.get("beras").unwrap();
  |                ----- immutable borrow occurs here
7 |     harga.insert("beras".into(), *lama + 100);
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
8 |     println!("{lama}");
  |                ---- immutable borrow later used here
```

Godaannya ialah meng-`clone` seluruh map, atau meng-`clone` nilai. Untuk jenis `Copy`
seperti `u32`, salin nilainya (bukan pinjam), atau ubah terus melalui `get_mut`:

```rust
use std::collections::HashMap;

fn main() {
    let mut harga: HashMap<String, u32> = HashMap::new();
    harga.insert("beras".into(), 1290);

    let lama = harga["beras"];            // u32 ialah Copy: salinan, bukan pinjaman
    if let Some(h) = harga.get_mut("beras") {
        *h += 100;                        // ubah di tempat: tiada key baru, tiada clone
    }
    println!("{lama} → {}", harga["beras"]);
}
```

**Prinsip:** ambil nilai `Copy` sebagai salinan; ubah di tempat dengan `get_mut` atau
Entry API.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …`derive(Clone)` pada `AppState` yang memegang `Vec` besar | Setiap pengendali Axum clone seluruh `Vec` | Balut data dalam `Arc` |
| …ganti setiap clone dengan lifetime `'a` | Tandatangan jadi rumit; struct merebak `'a` ke mana-mana | Lifetime untuk struct jangka pendek; data jangka panjang guna owned/`Arc` |
| …guna `Rc<T>` dan cuba hantar ke thread | Ralat compile: `Rc` bukan `Send` | `Arc<T>` |
| …`Arc<Mutex<T>>` untuk data yang tidak pernah berubah | Kos lock tanpa faedah | `Arc<T>` sahaja |
| …clone di laluan yang dipanggil sekali semasa start-up | Tiada kesan yang boleh diukur | Biarkan: kod yang jelas lebih penting |

---

# 🏗️ Makmal: Refactor Sistem Pekerja

> 🎯 **Objektif:** buang clone yang tidak perlu dengan menukar **jenis pulangan** kepada
> pinjaman, tanpa mengubah tingkah laku.

**Kod permulaan** (versi "clone di mana-mana"). Ia compile dan berjalan:

```rust
use std::collections::HashMap;

#[derive(Clone, Debug)]
struct Pekerja {
    id:       u32,
    nama:     String,
    bahagian: String,
    tag:      Vec<String>,
}

struct Sistem {
    pekerja: Vec<Pekerja>,
}

impl Sistem {
    fn cari_nama(&self, nama: &str) -> Option<Pekerja> {
        self.pekerja.iter()
            .find(|p| p.nama == nama)
            .map(|p| p.clone()) // ← clone seluruh Pekerja untuk return owned
    }

    fn nama_semua(&self) -> Vec<String> {
        self.pekerja.iter()
            .map(|p| p.nama.clone()) // ← clone setiap nama
            .collect()
    }

    fn ikut_bahagian(&self) -> HashMap<String, Vec<String>> {
        let mut peta: HashMap<String, Vec<String>> = HashMap::new();
        for p in &self.pekerja {
            peta.entry(p.bahagian.clone()) // ← clone key (setiap kali!)
                .or_default()
                .push(p.nama.clone());     // ← clone value
        }
        peta
    }

    fn purata_tag(&self) -> f64 {
        let jumlah: usize = self.pekerja.iter()
            .map(|p| p.tag.clone().len()) // ← clone Vec hanya untuk .len()!
            .sum();
        jumlah as f64 / self.pekerja.len() as f64
    }
}

fn main() {
    let sistem = Sistem {
        pekerja: vec![
            Pekerja { id: 1, nama: "Ali Ahmad".into(),  bahagian: "ICT".into(), tag: vec!["rust".into(), "python".into()] },
            Pekerja { id: 2, nama: "Siti Hawa".into(),  bahagian: "HR".into(),  tag: vec!["excel".into()] },
            Pekerja { id: 3, nama: "Amin Razak".into(), bahagian: "ICT".into(), tag: vec!["rust".into(), "go".into(), "java".into()] },
        ],
    };

    if let Some(p) = sistem.cari_nama("Ali Ahmad") {
        println!("Jumpa: {} (#{}, {})", p.nama, p.id, p.bahagian);
    }
    println!("Nama: {:?}", sistem.nama_semua());

    let mut ikut: Vec<_> = sistem.ikut_bahagian().into_iter().collect();
    ikut.sort(); // HashMap tiada susunan tetap
    for (bahagian, nama) in ikut {
        println!("{bahagian}: {nama:?}");
    }
    println!("Purata tag: {:.1}", sistem.purata_tag());
}
```

**Tugasan:** ubah `impl Sistem` sahaja. `main` mesti kekal sama dan mencetak output yang
sama.

1. `cari_nama`: pulangkan pinjaman. Jenis apa?
2. `nama_semua`: pulangkan `Vec` pinjaman kepada nama.
3. `ikut_bahagian`: key dan value jadi `&str`.
4. `purata_tag`: buang clone yang hanya digunakan untuk `.len()`.
5. Berapa `.clone()` (dan `.to_string()`) yang tinggal dalam `impl Sistem` selepas
   refactor?
6. **Bonus:** tambah `fn proses_latar(&self, nama: &str) -> Option<std::thread::JoinHandle<()>>`
   yang menghantar seorang pekerja ke thread lain. Apa yang perlu berubah pada
   `Vec<Pekerja>` supaya ia tidak perlu clone `Pekerja`?

**Tingkah laku dijangka** (output sebenar; sama sebelum dan selepas refactor):

```text
Jumpa: Ali Ahmad (#1, ICT)
Nama: ["Ali Ahmad", "Siti Hawa", "Amin Razak"]
HR: ["Siti Hawa"]
ICT: ["Ali Ahmad", "Amin Razak"]
Purata tag: 2.0
```

<details>
<summary>💡 Petunjuk</summary>

- `iter().find(...)` sudah pulangkan `Option<&Pekerja>`.
- `p.nama.as_str()` beri `&str` tanpa alokasi.
- `HashMap<&str, Vec<&str>>`: `peta.entry(&p.bahagian).or_default().push(&p.nama)`.
- Kenapa `main` tidak perlu berubah? `{:?}` mencetak `Vec<String>` dan `Vec<&str>`
  dengan cara yang sama, dan medan boleh dibaca melalui `&Pekerja`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::collections::HashMap;

#[derive(Clone, Debug)]
struct Pekerja {
    id:       u32,
    nama:     String,
    bahagian: String,
    tag:      Vec<String>,
}

struct Sistem {
    pekerja: Vec<Pekerja>,
}

impl Sistem {
    // Pulangkan PINJAMAN. Caller boleh .clone() sendiri jika perlu owned.
    fn cari_nama(&self, nama: &str) -> Option<&Pekerja> {
        self.pekerja.iter().find(|p| p.nama == nama)
    }

    fn nama_semua(&self) -> Vec<&str> {
        self.pekerja.iter().map(|p| p.nama.as_str()).collect()
    }

    // Key dan value meminjam dari self.pekerja: tiada String baru
    fn ikut_bahagian(&self) -> HashMap<&str, Vec<&str>> {
        let mut peta: HashMap<&str, Vec<&str>> = HashMap::new();
        for p in &self.pekerja {
            peta.entry(&p.bahagian).or_default().push(&p.nama);
        }
        peta
    }

    fn purata_tag(&self) -> f64 {
        let jumlah: usize = self.pekerja.iter().map(|p| p.tag.len()).sum();
        jumlah as f64 / self.pekerja.len() as f64
    }
}

fn main() {
    let sistem = Sistem {
        pekerja: vec![
            Pekerja { id: 1, nama: "Ali Ahmad".into(),  bahagian: "ICT".into(), tag: vec!["rust".into(), "python".into()] },
            Pekerja { id: 2, nama: "Siti Hawa".into(),  bahagian: "HR".into(),  tag: vec!["excel".into()] },
            Pekerja { id: 3, nama: "Amin Razak".into(), bahagian: "ICT".into(), tag: vec!["rust".into(), "go".into(), "java".into()] },
        ],
    };

    if let Some(p) = sistem.cari_nama("Ali Ahmad") {
        println!("Jumpa: {} (#{}, {})", p.nama, p.id, p.bahagian);
    }
    println!("Nama: {:?}", sistem.nama_semua());

    let mut ikut: Vec<_> = sistem.ikut_bahagian().into_iter().collect();
    ikut.sort(); // HashMap tiada susunan tetap
    for (bahagian, nama) in ikut {
        println!("{bahagian}: {nama:?}");
    }
    println!("Purata tag: {:.1}", sistem.purata_tag());
}
```

**Jawapan:**

- **Clone yang tinggal:** sifar. Semua jenis pulangan meminjam dari `self.pekerja`.
- **Kenapa `main` sama:** jenis pulangan berubah, tetapi cara ia digunakan
  (`p.nama`, `{:?}`, `sort()`) sah untuk kedua-dua versi.
- **Bonus:** simpan `Vec<Arc<Pekerja>>`. Kemudian `Arc::clone(p)` boleh di-`move` ke
  dalam `thread::spawn` tanpa menyalin data pekerja.
</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `let b = Arc::clone(&a);` di mana `a: Arc<Vec<String>>` dengan
10 000 elemen. Berapa alokasi heap berlaku?

- A) 10 001  B) 1  C) 0  D) Bergantung pada saiz String

<details><summary>Jawapan</summary>

**C.** `Arc::clone` hanya menaikkan kiraan rujukan dan menyalin pointer.
</details>

**2. Pilihan berganda.** Fungsi yang **kadang-kadang** perlu mengubah teks input,
selalunya tidak. Jenis pulangan terbaik?

- A) `String`  B) `&str`  C) `Cow<'_, str>`  D) `Arc<str>`

<details><summary>Jawapan</summary>

**C.** `Cow::Borrowed` bila tiada perubahan (tiada alokasi), `Cow::Owned` bila berubah.
`&str` tak boleh memulangkan teks baru; `String` sentiasa beralokasi.
</details>

**3. Pilihan berganda.** Bila clone ialah pilihan **terbaik**?

- A) Dalam loop 1 juta pusingan  B) Kod setup yang dipanggil sekali  C) Getter struct  D) Untuk hantar ke 8 thread

<details><summary>Jawapan</summary>

**B.** Kosnya tidak boleh diukur, dan kod jadi lebih ringkas. A dan C patut meminjam; D
patut guna `Arc` (atau `thread::scope`).
</details>

**4. Ramal output.**

```rust
use std::borrow::Cow;

fn bersih(s: &str) -> Cow<'_, str> {
    if s.contains(' ') {
        Cow::Owned(s.replace(' ', "_"))
    } else {
        Cow::Borrowed(s)
    }
}

fn main() {
    for s in ["beras", "gula pasir"] {
        let c = bersih(s);
        let jenis = match &c {
            Cow::Borrowed(_) => "Borrowed",
            Cow::Owned(_) => "Owned",
        };
        println!("{c} → {jenis}");
    }
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
beras → Borrowed
gula_pasir → Owned
```

Hanya input yang perlu diubah dialokasi semula.
</details>

**5. Cari bug.** Program dijangka mencetak `Jumlah: 4`, tetapi mencetak `Jumlah: 0`.

```rust
use std::thread;

#[derive(Clone)]
struct Kaunter {
    nilai: u32,
}

fn main() {
    let k = Kaunter { nilai: 0 };
    let mut handles = Vec::new();
    for _ in 0..4 {
        let mut salinan = k.clone();
        handles.push(thread::spawn(move || {
            salinan.nilai += 1;
        }));
    }
    for h in handles {
        h.join().unwrap();
    }
    println!("Jumlah: {}", k.nilai); // dijangka 4
}
```

<details><summary>Jawapan</summary>

Compiler sebenarnya sudah memberi petunjuk (output sebenar, dipendekkan):

```text
warning: value captured by `salinan.nilai` is never read
  --> src/main.rs:14:13
   |
14 |             salinan.nilai += 1;
   |             ^^^^^^^^^^^^^
   |
   = help: did you mean to capture by reference instead?
```

Setiap thread menambah **salinannya sendiri**, dan salinan itu hilang bila thread tamat.
Clone memberi data **bebas**, bukan data **dikongsi**. Untuk berkongsi dan mengubah, guna
`Arc` dengan jenis yang selamat diubah serentak:

```rust
use std::sync::Arc;
use std::sync::atomic::{AtomicU32, Ordering};
use std::thread;

fn main() {
    let nilai = Arc::new(AtomicU32::new(0));
    let mut handles = Vec::new();
    for _ in 0..4 {
        let nilai = Arc::clone(&nilai); // salin POINTER, data dikongsi
        handles.push(thread::spawn(move || {
            nilai.fetch_add(1, Ordering::Relaxed);
        }));
    }
    for h in handles {
        h.join().unwrap();
    }
    println!("Jumlah: {}", nilai.load(Ordering::Relaxed)); // 4
}
```
</details>

**6. Terangkan ralat compiler.** Dalam [Ralat 2](#ralat-2-e0373--thread-meminjam-data-tempatan),
kenapa compiler mahu `'static` untuk `thread::spawn`, tetapi tidak untuk `thread::scope`?

<details><summary>Jawapan</summary>

Thread daripada `thread::spawn` mungkin terus berjalan selepas fungsi yang menciptanya
pulang, jadi ia tidak boleh meminjam pemboleh ubah tempatan. `thread::scope` menunggu
semua thread di dalamnya tamat sebelum keluar dari skop, jadi pinjaman sentiasa sah.
</details>

**7. Senario.** Aplikasi Axum anda ada `AppState { config: Config, pool: Pool }` dengan
`#[derive(Clone)]`, dan `Config` mengandungi `Vec<String>` 5 000 elemen. Apa yang berlaku
pada setiap permintaan, dan apa cadangan anda?

<details><summary>Jawapan</summary>

Axum meng-clone state untuk pengendali, jadi `Vec` 5 000 elemen itu disalin (5 001
alokasi) pada setiap permintaan. Tukar kepada `config: Arc<Config>` supaya clone state
hanya menyalin pointer. (Pool sambungan biasanya sudah `Arc` di dalamnya.)
</details>

---

# 📌 Intipati

- Clone bukan musuh: ia **alat** yang ada kos. Kosnya bergantung pada *apa* yang
  disalin, dan *berapa kerap*.
- Fungsi yang hanya membaca: `&str`/`&[T]`/`&T`. Getter: pulangkan pinjaman.
- Ramai pemilik: `Arc` (antara thread) atau `Rc` (satu thread). Clone-nya menyalin pointer.
- Kadang-kadang ubah, selalunya tidak: `Cow`.
- Tak perlu nilai asal lagi: **move**, jangan clone.
- Thread yang selesai dalam fungsi sama: `thread::scope` membolehkan pinjaman.
- Cadangan `.clone()` dalam mesej compiler ialah pilihan terakhir, bukan pertama.
- Ragu-ragu tentang prestasi? **Ukur**, jangan teka.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Clone Bottleneck & Refactor](clone_bottleneck_refactor.md) | Mengesan dan mengukur clone dalam hot path |
| [Ownership](ownership.md) | Move, Copy, Clone, dan peraturan pinjaman |
| [References & Lifetimes](references_lifetimes.md) | Bila memulangkan pinjaman memerlukan `'a` |
| [Smart Pointers](smart_pointers.md) | `Rc`, `Arc`, `Weak`, `Cow` |
| [Multithreading](multithreading.md) | `Arc`, `Mutex`, `thread::scope` |
| [Axum Guide](axum_guide.md) | `AppState` yang murah di-clone dengan `Arc` |
| [Rust Ownership Decision Tree](rust_ownership_tree.md) | Carta memilih borrow, `Rc` atau `Arc` |

---

# 📋 Rujukan Pantas

## Clone vs Alternatif

```
BILA CLONE ADALAH JAWAPAN BETUL:
  ✔ Copy types (i32, bool) — hampir free
  ✔ Arc::clone() — hanya pointer (murah!)
  ✔ Setup/init code (sekali sahaja)
  ✔ Test code
  ✔ Prototype (optimize kemudian)
  ✔ API luar yang ambil owned, kita masih perlukan nilai
  ✔ Bila alternatives terlalu kompleks untuk manfaat kecil

ALTERNATIVES DAN BILA GUNA:
  &str / &[T]  → fungsi hanya baca string/slice
  &T           → fungsi hanya baca sebarang data
  Lifetime     → return reference yang hidup selama input
  Arc<T>       → kongsi data antara banyak pemilik/thread
  Cow<T>       → kadang borrow, kadang ubah
  Move         → bila tidak perlu nilai asal lagi
  Redesign     → bila clone symptom of design problem

RED FLAGS (clone menyembunyikan masalah):
  ✗ Clone dalam hot loop (1000+ iterasi)
  ✗ Clone data besar (>1KB) berkali-kali
  ✗ Clone untuk "escape" borrow error dalam struct design
  ✗ Clone kerana parameter salah type (&String bukan &str)
```

## Cara Baca Error Compiler

```
"cannot move out of `x` because it is borrowed"
  → Fikir: perlu data selepas borrow tamat? → borrow lebih lama
  → Atau: clone hanya bahagian yang perlu

"cannot borrow `x` as mutable more than once"
  → Redesign akses pattern
  → Atau: split menjadi dua bahagian berasingan

"value moved here ... use of moved value"
  → Fikir: perlu nilai asal? → guna &T
  → Tidak perlu? → biarkan move, tiada masalah
  → Perlu berkongsi? → Arc<T>
```

---

*Clone adalah alat, bukan musuh.*
*Guna bila sesuai, elak bila ada alternatif yang lebih jelas.*
*Profile sebelum optimize — jangan micro-optimize prematurely.* 🦀
