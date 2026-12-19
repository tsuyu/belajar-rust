# 🧬 Clone dalam Hot Path: Kesan, Ukur & Refactor

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Clone vs Alternatif](clone_vs_alternatives.md)
>
> 🎯 **Anda akan boleh:**
> - kenal pasti pola clone yang berbahaya dalam hot path
> - ukur bilangan alokasi sebelum dan selepas refactor
> - guna Entry API tanpa alokasi berlebihan
>
> ➡️ **Seterusnya:** [Unit Testing](unit_testing.md) · 🔗 **Berkaitan:** [Clone vs Alternatif](clone_vs_alternatives.md), [Cargo & Projek](cargo.md)
<!-- meta:end -->

> "Clone looks fine at first... but becomes a bottleneck."
> Panduan lengkap: kenapa clone mengasyikkan, kenapa ia merbahaya, dan
> bagaimana refactor dengan betul — di sinilah Rust benar-benar "clicks".

> Bab ini rumah **canonical** untuk: pola clone yang berbahaya dalam hot path, cara
> **mengesan dan mengukur** kosnya (profiler, pengira alokasi), Entry API tanpa alokasi
> berlebihan, dan senarai semak refactor.

> 🧭 **Pasangan bab:** *bila* clone wajar dan *apa* alternatifnya (`&str`, `&[T]`, lifetime,
> `Arc`, `Cow`, move, `thread::scope`) diterangkan dalam
> [Clone vs Alternatif](clone_vs_alternatives.md). Bab ini memaut ke sana, bukan mengulangnya.

---

## Cerita Biasa Programmer Baru Rust

```
Hari 1:
  "Compiler kata value moved! Apa tu?"
  let b = a;
  println!("{}", a); // ERROR!

Hari 2:
  "Oh, letak .clone() je! Problem solved."
  let b = a.clone();
  println!("{}", a); // ✔ OK!

Hari 3-30:
  .clone() di mana-mana...
  "Rust susah tapi aku dah master clone!"

Bulan 3:
  Program jalan tapi LAMBAT.
  Profiler tunjuk 60% masa dalam allocation.
  "Wait... kenapa???"

  → Itulah masa Rust benar-benar "clicks".
```

---

## Apa Yang Akan Kita Belajar

```text
Fasa 1: Ulang kaji kos clone (+ latihan kira alokasi)
Fasa 2: Clone Bottleneck — pola berbahaya dan cara mengesannya
Fasa 3: Refactor — Entry API, pindah logik, senarai semak
🏗️     Makmal: Ukur Sebelum Refactor (pengira alokasi)
🏆     Cabaran · ✅ Semak Kefahaman · 📌 Intipati · 🔗 Sambung

Selepas ini:
  ✔ Kenal pasti clone dalam hot path
  ✔ Ukur bilangan alokasi sebelum dan selepas refactor
  ✔ Refactor tanpa mengubah tingkah laku
```

---

# FASA 1: Ulang Kaji — Kos Clone 🌱

> Penerangan penuh: [Clone vs Alternatif › Kos Clone](clone_vs_alternatives.md#bab-1-kos-clone--apa-yang-sebenarnya-berlaku-)
> dan [Bila Clone ADALAH Jawapan Yang Betul](clone_vs_alternatives.md#bab-2-bila-clone-adalah-jawapan-yang-betul-).

```text
Jenis Copy (i32, f64, bool…)   → salin beberapa bait, tiada alokasi
String / Vec<u8>               → 1 alokasi + salin semua bait
Vec<String> dengan n elemen     → 1 + n alokasi (setiap String disalin)
Struct #[derive(Clone)]        → jumlah kos setiap field
Arc<T>                         → naikkan kiraan rujukan; data TIDAK disalin
```

## 🧠 Brain Teaser #1

Clone yang mana paling mahal?

```rust
let a = "hello".to_string();           // A
let b = vec![1u8; 1_000_000];          // B
let c = vec!["x".to_string(); 1000];   // C
let d = 42u32;                          // D

let _ = a.clone();
let _ = b.clone();
let _ = c.clone();
let _ = d.clone();
```

<details>
<summary>👀 Jawapan</summary>

Bilangan **alokasi** boleh dikira dengan tepat (diukur dengan pengira alokasi dalam
[Makmal](#-makmal-ukur-sebelum-refactor)):

```text
D. 42u32            → 0 alokasi. Jenis Copy: salin 4 bait.
A. "hello"          → 1 alokasi, salin 5 bait.
B. vec![1u8; 1M]    → 1 alokasi, salin 1 000 000 bait.
C. vec!["x"; 1000]  → 1001 alokasi (1 untuk Vec + 1000 untuk setiap String).
```

Mana yang lebih **lambat**, B atau C, tidak boleh diteka dengan selamat: B menyalin
banyak bait dalam satu blok, C membuat banyak alokasi kecil. Jawapannya bergantung pada
allocator dan mesin, jadi **ukur** dengan benchmark (criterion). Pengajaran sebenar:
clone `Vec<String>` ialah clone *rekursif*, dan kosnya berganda dengan bilangan elemen.
</details>

---

# FASA 2: Clone Bottleneck — Bila Jadi Masalah 🔴

## Pattern Berbahaya #1: Clone dalam Loop

```rust
// ❌ BOTTLENECK — clone dalam hot loop
fn proses_data_buruk(rekod: Vec<String>) -> Vec<String> {
    let mut hasil = Vec::new();

    for item in &rekod {
        let item_klon = item.clone(); // ← clone setiap iterasi!
        let diproses = transform(item_klon);
        hasil.push(diproses);
    }

    hasil
}

// Berapa clone berlaku?
// rekod ada 1000 item? → 1000 clone!
// rekod ada 1M item?   → 1M clone! Setiap satu allocate heap.

// ✔ LEBIH BAIK — hantar reference
fn proses_data_baik(rekod: &[String]) -> Vec<String> {
    rekod.iter()
        .map(|item| transform_ref(item)) // pinjam, tidak clone!
        .collect()
}

fn transform(s: String) -> String { s.to_uppercase() }
fn transform_ref(s: &str) -> String { s.to_uppercase() }
```

---

## Pattern Berbahaya #2: Clone untuk "Selesaikan" Borrow Error

```rust
// ❌ CARA MALAS — clone untuk escape borrow checker
struct Pemproses {
    data: Vec<String>,
    cache: std::collections::HashMap<String, String>,
}

impl Pemproses {
    fn proses_malas(&mut self, kunci: &str) -> String {
        // Borrow checker complaint → clone untuk "selesaikan"
        let nilai = self.data.first().unwrap().clone(); // ← clone!
        self.cache.insert(kunci.to_string(), nilai.clone()); // ← clone lagi!
        nilai
    }

    // ✔ CARA BETUL — fikir semula struktur
    fn proses_betul(&mut self, kunci: &str) -> &str {
        if !self.cache.contains_key(kunci) {
            if let Some(nilai) = self.data.first() {
                self.cache.insert(kunci.to_string(), nilai.clone());
                // Clone sekali sahaja, dan hanya bila perlu masuk HashMap
            }
        }
        self.cache.get(kunci).map(|s| s.as_str()).unwrap_or("")
    }
}
```

---

## Pattern Berbahaya #3: Clone dalam Fungsi Parameter

```rust
// ❌ Clone sebelum hantar ke fungsi
fn main() {
    let nama = String::from("Ali Ahmad");
    let salam = buat_salam(nama.clone()); // ← kenapa clone?
    println!("{} → {}", nama, salam);
}

fn buat_salam(n: String) -> String { // ← ambil ownership!
    format!("Hello, {}!", n)
}

// ✔ Guna &str — lebih flexible, tiada allocation
fn main_baik() {
    let nama = String::from("Ali Ahmad");
    let salam = buat_salam_ref(&nama); // ← pinjam!
    println!("{} → {}", nama, salam);
}

fn buat_salam_ref(n: &str) -> String { // ← terima reference
    format!("Hello, {}!", n)
}
```

---

## Pattern Berbahaya #4: Clone dalam Struct

```rust
// ❌ Struct yang clone pada setiap akses
#[derive(Clone)]
struct Laporan {
    tajuk:     String,
    data:      Vec<BarisDat>,
    metadata:  Metadata,
}

impl Laporan {
    // Fungsi ini return clone SETIAP kali dipanggil!
    fn tajuk_sekarang(&self) -> String {
        self.tajuk.clone() // ← clone!
    }

    fn data_sekarang(&self) -> Vec<BarisDat> {
        self.data.clone()  // ← SANGAT mahal jika data besar!
    }
}

// ✔ Return reference — tiada allocation!
impl Laporan {
    fn tajuk(&self) -> &str {
        &self.tajuk  // ← reference ke String dalam struct
    }

    fn data(&self) -> &[BarisDat] {
        &self.data   // ← slice reference ke Vec dalam struct
    }
}

#[derive(Clone)] struct BarisDat { nilai: f64 }     // derive(Clone) pada Laporan
#[derive(Clone)] struct Metadata { tarikh: String } // perlukan SEMUA field Clone
```

---

## Cara Kesan Clone Bottleneck

> Cara menulis benchmark criterion yang betul (`black_box`, persediaan di luar masa yang diukur)
> dan menggunakan profiler: [Benchmarking & Profiling](benchmarking.md).

```bash
# 1. Guna cargo flamegraph
cargo install flamegraph
cargo flamegraph --bin nama-program

# 2. Guna criterion untuk benchmark (masa)
cargo add --dev criterion

# 3. Guna perf (Linux)
cargo build --release
perf record ./target/release/nama-program
perf report

# 4. Guna heaptrack (untuk track allocation)
heaptrack ./target/release/nama-program

# 5. Kira alokasi terus dalam kod: lihat Makmal di hujung bab
#    (deterministik — nombor sama setiap larian, tidak seperti masa)

# Tanda-tanda ada masalah:
# ✗ Allocator dipanggil berkali-kali dalam loop
# ✗ Memory usage tinggi berbanding data size
# ✗ Flamegraph tunjuk masa besar dalam alloc/dealloc
# ✗ Clone muncul dalam hot path di flamegraph
```

---

## 🧠 Brain Teaser #2

Berapa kali heap allocation berlaku dalam fungsi ini?

```rust
fn proses(nama_list: Vec<String>) -> Vec<String> {
    nama_list.iter()
        .map(|n| n.clone())
        .filter(|n| n.len() > 3)
        .map(|n| n.to_uppercase())
        .collect()
}

// Panggil dengan:
let data = vec!["Ali".to_string(), "Siti".to_string(), "Amin".to_string()];
proses(data);
```

<details>
<summary>👀 Jawapan</summary>

Untuk 3 nama (diukur dengan pengira alokasi: **6**):
```text
1. n.clone()        → 3 alokasi (satu setiap nama, sebelum ditapis!)
2. n.to_uppercase() → 2 alokasi (hanya "Siti" dan "Amin" lulus filter;
                       salinan "Ali" dibuang terus)
3. collect()        → 1 alokasi (buffer Vec baru)

Jumlah: 6 alokasi untuk 3 nama
```

**Versi lebih baik:**
```rust
fn proses_baik(nama_list: &[String]) -> Vec<String> {
    nama_list.iter()
        .filter(|n| n.len() > 3)   // filter DULU (tiada clone)
        .map(|n| n.to_uppercase())  // to_uppercase() sudah allocate
        .collect()
}
// Diukur: 3 alokasi (2 uppercase + 1 Vec). Separuh daripada asal.
```
</details>

---

# FASA 3: Refactor — Cara Betul Rust ✅

## Senjata Refactor #1–#5: Ulang Kaji

Lima senjata pertama ialah alternatif kepada clone yang diterangkan penuh dalam
[Clone vs Alternatif](clone_vs_alternatives.md):

| # | Senjata | Contoh ringkas | Penerangan penuh |
|---|---|---|---|
| 1 | Parameter `&str` bukan `String` | `fn f(s: &str)` | [Borrowing](clone_vs_alternatives.md#bab-3-alternatif-1--borrowing--mut-) |
| 2 | Getter pulangkan `&str` / `&[T]` | `fn nama(&self) -> &str` | [Pola #4 di atas](#pattern-berbahaya-4-clone-dalam-struct), [Ralat 1 (E0507)](clone_vs_alternatives.md#ralat-1-e0507--getter-yang-cuba-memindahkan-field) |
| 3 | Parameter `&[T]` bukan `Vec<T>` | `fn jumlah(v: &[i32])` | [&\[T\] Bukan Vec](clone_vs_alternatives.md#t-bukan-vect) |
| 4 | `Cow` — salin hanya bila perlu ubah | `fn f(s: &str) -> Cow<'_, str>` | [Cow](clone_vs_alternatives.md#bab-6-alternatif-4--cowt--clone-on-write-) |
| 5 | `Arc` — kongsi tanpa salin data | `Arc::clone(&config)` | [Arc](clone_vs_alternatives.md#bab-5-alternatif-3--arct--shared-ownership-) |

## Senjata Refactor #6: Entry API — Elak Clone dalam HashMap

```rust
use std::collections::HashMap;

fn main() {
    let mut kiraan: HashMap<String, u32> = HashMap::new();
    let perkataan = vec!["hello", "world", "hello", "rust", "hello"];

    // ❌ BURUK — dua carian untuk setiap perkataan
    for kata in &perkataan {
        if kiraan.contains_key(*kata) {
            *kiraan.get_mut(*kata).unwrap() += 1; // carian kedua
        } else {
            kiraan.insert(kata.to_string(), 1);   // alokasi hanya untuk key baru
        }
    }

    // ⚠️ RINGKAS TAPI ADA PERANGKAP — entry() perlukan key OWNED,
    // jadi kata.to_string() dinilai SETIAP kali, walaupun key sudah ada
    // (String itu terus dibuang). Satu carian, tetapi alokasi setiap pusingan.
    let mut kiraan2: HashMap<String, u32> = HashMap::new();
    for kata in &perkataan {
        *kiraan2.entry(kata.to_string()).or_insert(0) += 1;
    }

    // ✔ BAIK — get_mut dulu; alokasi HANYA untuk key baru
    let mut kiraan2b: HashMap<String, u32> = HashMap::new();
    for kata in &perkataan {
        if let Some(n) = kiraan2b.get_mut(*kata) {
            *n += 1;
        } else {
            kiraan2b.insert(kata.to_string(), 1);
        }
    }
    assert_eq!(kiraan2, kiraan2b);

    // ✔ LEBIH BAIK — elak clone key bila cari
    let mut kiraan3: HashMap<&str, u32> = HashMap::new();
    for kata in &perkataan {
        *kiraan3.entry(kata).or_insert(0) += 1;
        // Key adalah &str — tiada allocation langsung!
    }

    println!("{:?}", kiraan3);
}
```

---

## Senjata Refactor #7: Pindah Logik, Bukan Data

```rust
// ❌ Clone data untuk bawa ke tempat lain
fn analisis_buruk(data: Vec<f64>) -> (f64, f64) {
    let min = data.clone().into_iter().reduce(f64::min).unwrap_or(0.0);
    let max = data.clone().into_iter().reduce(f64::max).unwrap_or(0.0);
    (min, max)
}

// ✔ Iterate data sekali, kira semua dalam satu pass
fn analisis_baik(data: &[f64]) -> Option<(f64, f64)> {
    if data.is_empty() { return None; }

    let mut min = data[0];
    let mut max = data[0];

    for &nilai in &data[1..] {
        if nilai < min { min = nilai; }
        if nilai > max { max = nilai; }
    }

    Some((min, max))
}

// ✔ Guna iterator tanpa clone
fn statistik(data: &[f64]) -> Option<(f64, f64, f64)> {
    if data.is_empty() { return None; }

    let min = data.iter().cloned().reduce(f64::min)?;
    let max = data.iter().cloned().reduce(f64::max)?;
    let purata = data.iter().sum::<f64>() / data.len() as f64;
    // .cloned() = copy f64 dari reference — f64 adalah Copy, cepat!

    Some((min, max, purata))
}
```

---

## 🧠 Brain Teaser #3

Refactor fungsi ini tanpa guna .clone():

```rust
use std::collections::HashMap;

// Ini adalah kod yang ada terlalu banyak clone
fn proses_rekod(rekod: Vec<Rekod>) -> HashMap<String, Vec<String>> {
    let mut hasil: HashMap<String, Vec<String>> = HashMap::new();

    for r in &rekod {
        let kategori = r.kategori.clone();  // clone 1
        let nama     = r.nama.clone();      // clone 2

        hasil.entry(kategori)
             .or_insert_with(Vec::new)
             .push(nama);
    }

    hasil
}

struct Rekod {
    nama:     String,
    kategori: String,
}
```

<details>
<summary>👀 Jawapan</summary>

```rust
use std::collections::HashMap;

struct Rekod {
    nama:     String,
    kategori: String,
}

// Cara 1: Pinjam sahaja — HashMap<&str, Vec<&str>>, sifar clone
fn proses_rekod_v1(rekod: &[Rekod]) -> HashMap<&str, Vec<&str>> {
    let mut hasil: HashMap<&str, Vec<&str>> = HashMap::new();

    for r in rekod {
        hasil.entry(&r.kategori)   // &str — tiada clone!
             .or_default()
             .push(&r.nama);       // &str — tiada clone!
    }

    hasil
    // Return HashMap<&str, Vec<&str>> — data masih dalam rekod
    // lifetime terikat kepada rekod
}

// Cara 2: Kalau perlu owned HashMap, clone hanya sekali bila insert
fn proses_rekod_v2(rekod: &[Rekod]) -> HashMap<String, Vec<String>> {
    let mut hasil: HashMap<String, Vec<String>> = HashMap::new();

    for r in rekod {
        hasil.entry(r.kategori.clone()) // ⚠️ clone SETIAP kali: hujah dinilai
             .or_default()              //    sebelum entry() tahu key sudah ada
             .push(r.nama.clone());     // clone nama: memang perlu (owned)
        // Untuk clone kategori hanya bila key baru, guna get_mut dahulu
        // (lihat Senjata #6).
    }

    hasil
}

// Cara 3: Consume Vec (kalau tak perlu rekod asal)
fn proses_rekod_v3(rekod: Vec<Rekod>) -> HashMap<String, Vec<String>> {
    let mut hasil: HashMap<String, Vec<String>> = HashMap::new();

    for r in rekod {  // consume — move setiap Rekod
        hasil.entry(r.kategori) // MOVE! tiada clone
             .or_default()
             .push(r.nama);     // MOVE! tiada clone
    }

    hasil
}

// Cara 3 adalah ZERO clone untuk content — semua di-move!
```
</details>

---

## Refactor Penuh & Carta Keputusan

- Latihan refactor sistem penuh (versi "clone di mana-mana" → versi pinjaman, dengan
  output yang sama): [Clone vs Alternatif › Makmal](clone_vs_alternatives.md#-makmal-refactor-sistem-pekerja).
- Carta "clone atau tidak?": [Clone vs Alternatif › Decision Flowchart](clone_vs_alternatives.md#bab-9-decision-flowchart-).

Bab ini fokus pada langkah yang datang **sebelum** refactor: membuktikan clone itu memang
masalah, dengan nombor.

---

## Checklist Refactor Clone

```
Sebelum commit kod yang ada .clone():

□ Adakah clone ini dalam loop? → guna iterator dengan &
□ Adakah clone ini untuk "escape" borrow error? → fikir semula design
□ Boleh parameter jadi &str instead of String?
□ Boleh parameter jadi &[T] instead of Vec<T>?
□ Boleh return &str instead of String?
□ Boleh return &[T] instead of Vec<T>?
□ Adakah ini untuk share data? → guna Arc<T>
□ Adakah clone conditional? → pertimbangkan Cow<T>
□ Adakah ini untuk HashMap key? → guna entry API dengan &T
□ Clone yang tinggal — adakah ia genuinely perlu? → tulis komen kenapa
```

---

## Ringkasan: Dari Clone ke Idiomatik Rust

```
EVOLUTION PROGRAMMER RUST:

Tahap 1 — Clone Everything (beginner):
  let b = a.clone();
  fungsi(s.clone(), v.clone());
  // "Ia compile! 🎉"

Tahap 2 — Sedar Ada Masalah:
  // "Kenapa program saya lambat?"
  // Profiler: 70% masa dalam alloc/dealloc
  // "Oh... .clone()..."

Tahap 3 — Belajar References:
  fungsi(&s, &v);
  fn f(s: &str) → ...
  fn f(v: &[T]) → ...

Tahap 4 — Master Lifetimes & Cow:
  fn f<'a>(s: &'a str) -> &'a str
  fn f(s: &str) -> Cow<'_, str>

Tahap 5 — Idiomatik Rust (pakar):
  Clone hanya bila genuinely perlu.
  Borrow checker jadi kawan, bukan musuh.
  Code adalah cepat DAN selamat.
  → INI dia saat Rust "clicks"!
```

---

## 🏆 Cabaran Akhir

Cuba refactor projek ini step by step:

```rust
// Misi: Refactor ini tanpa ubah behaviour,
//       kurangkan clone sebanyak mungkin.
use std::collections::HashMap;

#[derive(Clone)]
struct Inventori {
    nama:   String,
    item:   Vec<String>,
    tanda:  Vec<String>,
}

fn cari_inventori(senarai: &Vec<Inventori>, nama: String) -> Option<Inventori> {
    senarai.iter()
           .find(|i| i.nama == nama)
           .map(|i| i.clone())
}

fn nama_semua(senarai: &Vec<Inventori>) -> Vec<String> {
    senarai.iter().map(|i| i.nama.clone()).collect()
}

fn dengan_tanda(senarai: &Vec<Inventori>, tanda: String) -> Vec<Inventori> {
    senarai.iter()
           .filter(|i| i.tanda.contains(&tanda))
           .map(|i| i.clone())
           .collect()
}

fn jumlah_item(senarai: &Vec<Inventori>) -> HashMap<String, usize> {
    let mut m = HashMap::new();
    for i in senarai {
        m.insert(i.nama.clone(), i.item.len());
    }
    m
}
```

<details>
<summary>👀 Jawapan Refactor</summary>

```rust
// Versi refactor — tiada clone yang sia-sia
use std::collections::HashMap;

struct Inventori {
    nama:  String,
    item:  Vec<String>,
    tanda: Vec<String>,
}

// &Inventori — tiada clone!
fn cari_inventori<'a>(senarai: &'a [Inventori], nama: &str) -> Option<&'a Inventori> {
    senarai.iter().find(|i| i.nama == nama)
}

// Vec<&str> — tiada clone!
fn nama_semua<'a>(senarai: &'a [Inventori]) -> Vec<&'a str> {
    senarai.iter().map(|i| i.nama.as_str()).collect()
}

// Vec<&Inventori> — tiada clone!
fn dengan_tanda<'a>(senarai: &'a [Inventori], tanda: &str) -> Vec<&'a Inventori> {
    senarai.iter()
           .filter(|i| i.tanda.iter().any(|t| t == tanda))
           .collect()
}

// HashMap<&str, usize> — tiada clone!
fn jumlah_item<'a>(senarai: &'a [Inventori]) -> HashMap<&'a str, usize> {
    senarai.iter()
           .map(|i| (i.nama.as_str(), i.item.len()))
           .collect()
}

// Penggunaan:
fn main() {
    let senarai = vec![
        Inventori {
            nama:  "Gudang A".into(),
            item:  vec!["beras".into(), "gula".into()],
            tanda: vec!["makanan".into()],
        },
    ];

    if let Some(inv) = cari_inventori(&senarai, "Gudang A") {
        println!("Jumpa: {}", inv.nama);
    }

    for nama in nama_semua(&senarai) {
        println!("- {}", nama); // &str
    }
}
```
</details>

---

---

# 🏗️ Makmal: Ukur Sebelum Refactor

> 🎯 **Objektif:** buktikan dengan nombor bahawa refactor mengurangkan alokasi, tanpa
> mengubah hasil. Masa boleh berubah antara larian; **bilangan alokasi tidak**.

Kod di bawah memasang *pengira alokasi*: pembalut kecil di sekeliling allocator sistem
yang menaikkan kaunter setiap kali program meminta memori heap. Fungsi `kira(|| ...)`
memulangkan hasil dan bilangan alokasi semasa closure itu berjalan. Bahagian `unsafe`
diterangkan dalam [Unsafe Rust](unsafe_rust.md); anda tidak perlu mengubahnya.

**Kod permulaan.** Ia compile, tetapi akan *panic* sehingga tiga `todo!()` diganti.

```rust
use std::alloc::{GlobalAlloc, Layout, System};
use std::collections::HashMap;
use std::sync::atomic::{AtomicUsize, Ordering};

// ─── Pengira alokasi (kod sedia ada; tak perlu diubah) ───────────
// Setiap kali program minta memori heap, kaunter dinaikkan.
// `unsafe` diterangkan dalam bab Unsafe Rust; di sini ia hanya
// membalut allocator sistem.
struct PengiraAlokasi;
static ALOKASI: AtomicUsize = AtomicUsize::new(0);

unsafe impl GlobalAlloc for PengiraAlokasi {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALOKASI.fetch_add(1, Ordering::Relaxed);
        unsafe { System.alloc(layout) }
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }
}

#[global_allocator]
static GLOBAL: PengiraAlokasi = PengiraAlokasi;

/// Jalankan `f` dan pulangkan (hasil, bilangan alokasi heap semasa `f`).
fn kira<T>(f: impl FnOnce() -> T) -> (T, usize) {
    let mula = ALOKASI.load(Ordering::Relaxed);
    let hasil = f();
    (hasil, ALOKASI.load(Ordering::Relaxed) - mula)
}

// ─── Versi asal (banyak clone) ──────────────────────────────────

fn nama_panjang_v1(nama: &[String]) -> Vec<String> {
    nama.iter()
        .map(|n| n.clone())
        .filter(|n| n.len() > 3)
        .map(|n| n.to_uppercase())
        .collect()
}

fn kira_kata_v1(teks: &str) -> HashMap<String, u32> {
    let mut kiraan = HashMap::new();
    for kata in teks.split_whitespace() {
        *kiraan.entry(kata.to_string()).or_insert(0) += 1;
    }
    kiraan
}

// ─── Versi refactor (TUGASAN ANDA) ──────────────────────────────

fn nama_panjang_v2(nama: &[String]) -> Vec<String> {
    todo!("Tugasan 1")
}

fn kira_kata_v2(teks: &str) -> HashMap<String, u32> {
    todo!("Tugasan 2")
}

fn kira_kata_v3(teks: &str) -> HashMap<&str, u32> {
    todo!("Tugasan 3")
}

fn main() {
    let nama: Vec<String> = ["Ali", "Siti", "Amin", "Bob", "Zainab"]
        .iter().map(|s| s.to_string()).collect();
    let teks = "beras gula beras minyak gula beras tepung beras gula garam";

    let (a, n1) = kira(|| nama_panjang_v1(&nama));
    let (b, n2) = kira(|| nama_panjang_v2(&nama));
    assert_eq!(a, b);
    println!("nama_panjang: v1 = {n1} alokasi, v2 = {n2} alokasi");

    let (k1, m1) = kira(|| kira_kata_v1(teks));
    let (k2, m2) = kira(|| kira_kata_v2(teks));
    let (k3, m3) = kira(|| kira_kata_v3(teks));
    assert_eq!(k1, k2);
    assert_eq!(k1.len(), k3.len());
    println!("kira_kata:    v1 = {m1} alokasi, v2 = {m2} alokasi, v3 = {m3} alokasi");
    println!("beras muncul {} kali", k3["beras"]);
}
```

**Tugasan:**

1. `nama_panjang_v2`: hasil sama dengan v1, tanpa `.clone()`. (Petunjuk: susunan
   `filter` dan `map`.)
2. `kira_kata_v2`: `HashMap<String, u32>` yang sama, tetapi alokasi `String` **hanya**
   untuk perkataan baru.
3. `kira_kata_v3`: pulangkan `HashMap<&str, u32>` yang meminjam terus dari `teks`. Kenapa
   ia boleh pulangkan pinjaman tanpa anotasi lifetime?
4. Sebelum menjalankan, **teka** bilangan alokasi setiap versi. Kemudian semak.

**Tingkah laku dijangka** (output sebenar penyelesaian; sama dalam mod debug dan release,
dan setiap larian):

```text
nama_panjang: v1 = 9 alokasi, v2 = 4 alokasi
kira_kata:    v1 = 12 alokasi, v2 = 7 alokasi, v3 = 2 alokasi
beras muncul 4 kali
```

<details>
<summary>💡 Petunjuk</summary>

- `nama.iter().filter(|n| n.len() > 3).map(|n| n.to_uppercase()).collect()`
- `if let Some(n) = kiraan.get_mut(kata) { *n += 1 } else { kiraan.insert(kata.to_string(), 1); }`
  — `get_mut` terima `&str` walaupun key ialah `String` (trait `Borrow`).
- `HashMap<&str, u32>`: `kiraan.entry(kata)` — `kata` sudah `&str`.
</details>

<details>
<summary>✅ Penyelesaian dan penerangan nombor</summary>

```rust
use std::alloc::{GlobalAlloc, Layout, System};
use std::collections::HashMap;
use std::sync::atomic::{AtomicUsize, Ordering};

// ─── Pengira alokasi (kod sedia ada; tak perlu diubah) ───────────
// Setiap kali program minta memori heap, kaunter dinaikkan.
// `unsafe` diterangkan dalam bab Unsafe Rust; di sini ia hanya
// membalut allocator sistem.
struct PengiraAlokasi;
static ALOKASI: AtomicUsize = AtomicUsize::new(0);

unsafe impl GlobalAlloc for PengiraAlokasi {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALOKASI.fetch_add(1, Ordering::Relaxed);
        unsafe { System.alloc(layout) }
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }
}

#[global_allocator]
static GLOBAL: PengiraAlokasi = PengiraAlokasi;

/// Jalankan `f` dan pulangkan (hasil, bilangan alokasi heap semasa `f`).
fn kira<T>(f: impl FnOnce() -> T) -> (T, usize) {
    let mula = ALOKASI.load(Ordering::Relaxed);
    let hasil = f();
    (hasil, ALOKASI.load(Ordering::Relaxed) - mula)
}

// ─── Versi asal (banyak clone) ──────────────────────────────────

fn nama_panjang_v1(nama: &[String]) -> Vec<String> {
    nama.iter()
        .map(|n| n.clone())
        .filter(|n| n.len() > 3)
        .map(|n| n.to_uppercase())
        .collect()
}

fn kira_kata_v1(teks: &str) -> HashMap<String, u32> {
    let mut kiraan = HashMap::new();
    for kata in teks.split_whitespace() {
        *kiraan.entry(kata.to_string()).or_insert(0) += 1;
    }
    kiraan
}

// ─── Versi refactor ─────────────────────────────────────────────

fn nama_panjang_v2(nama: &[String]) -> Vec<String> {
    nama.iter()
        .filter(|n| n.len() > 3)     // tapis DULU, tanpa salinan
        .map(|n| n.to_uppercase())   // alokasi yang memang perlu
        .collect()
}

fn kira_kata_v2(teks: &str) -> HashMap<String, u32> {
    let mut kiraan: HashMap<String, u32> = HashMap::new();
    for kata in teks.split_whitespace() {
        if let Some(n) = kiraan.get_mut(kata) {
            *n += 1;                              // key sudah ada: tiada alokasi
        } else {
            kiraan.insert(kata.to_string(), 1);   // key baru sahaja
        }
    }
    kiraan
}

fn kira_kata_v3(teks: &str) -> HashMap<&str, u32> {
    let mut kiraan = HashMap::new();
    for kata in teks.split_whitespace() {
        *kiraan.entry(kata).or_insert(0) += 1;    // key = pinjaman ke dalam teks
    }
    kiraan
}

fn main() {
    let nama: Vec<String> = ["Ali", "Siti", "Amin", "Bob", "Zainab"]
        .iter().map(|s| s.to_string()).collect();
    let teks = "beras gula beras minyak gula beras tepung beras gula garam";

    let (a, n1) = kira(|| nama_panjang_v1(&nama));
    let (b, n2) = kira(|| nama_panjang_v2(&nama));
    assert_eq!(a, b);
    println!("nama_panjang: v1 = {n1} alokasi, v2 = {n2} alokasi");

    let (k1, m1) = kira(|| kira_kata_v1(teks));
    let (k2, m2) = kira(|| kira_kata_v2(teks));
    let (k3, m3) = kira(|| kira_kata_v3(teks));
    assert_eq!(k1, k2);
    assert_eq!(k1.len(), k3.len());
    println!("kira_kata:    v1 = {m1} alokasi, v2 = {m2} alokasi, v3 = {m3} alokasi");
    println!("beras muncul {} kali", k3["beras"]);
}
```

**Kenapa nombor itu:**

| Fungsi | Pengiraan | Jumlah |
|---|---|---|
| `nama_panjang_v1` | 5 clone + 3 `to_uppercase` (Siti, Amin, Zainab) + 1 buffer `Vec` | 9 |
| `nama_panjang_v2` | 3 `to_uppercase` + 1 buffer `Vec` | 4 |
| `kira_kata_v1` | 10 `to_string` (setiap perkataan, termasuk yang berulang) + 2 untuk jadual hash membesar | 12 |
| `kira_kata_v2` | 5 `to_string` (perkataan unik sahaja) + 2 untuk jadual | 7 |
| `kira_kata_v3` | 0 `String` + 2 untuk jadual | 2 |

**Soalan 3:** `kira_kata_v3(teks: &str) -> HashMap<&str, u32>` ada satu input reference,
jadi peraturan *lifetime elision* memberi output lifetime yang sama dengan `teks`. Lihat
[References & Lifetimes › Elision](references_lifetimes.md#bab-7-lifetime-elision-rules-).
</details>

---

# ✅ Semak Kefahaman

**1.** Kenapa `map.entry(kata.to_string())` beralokasi walaupun `kata` sudah ada dalam
map?

<details><summary>Jawapan</summary>

Hujah fungsi dinilai **sebelum** fungsi dipanggil. `entry()` memerlukan key owned, jadi
`String` dicipta dahulu; kalau key sudah ada, `String` itu terus dibuang.
</details>

**2.** Kenapa mengira alokasi lebih sesuai daripada mengukur masa untuk ujian unit?

<details><summary>Jawapan</summary>

Bilangan alokasi deterministik: sama setiap larian dan di setiap mesin. Masa bergantung
pada beban mesin, cache dan allocator, jadi ujian berdasarkan masa mudah gagal secara
rawak. Masa tetap penting, tetapi ukurlah dengan benchmark (criterion), bukan ujian unit.
</details>

**3.** Kod anda ada `.clone()` dalam fungsi yang dipanggil sekali semasa start-up. Patut
direfactor?

<details><summary>Jawapan</summary>

Biasanya tidak. Refactor clone yang ada dalam **hot path** (loop, setiap permintaan) dan
yang terbukti mahal melalui pengukuran. Clone sekali semasa start-up hampir tiada kos.
</details>

---

# 📌 Intipati

- Clone dalam loop, getter yang pulangkan salinan, dan clone untuk "senyapkan" borrow
  checker ialah tiga sumber alokasi tersembunyi yang paling biasa.
- `to_string()`, `to_owned()`, `to_vec()` juga clone. Hujah ke `entry()` dinilai setiap
  kali.
- Tapis dahulu, salin kemudian. `get_mut` sebelum `insert` untuk key baru sahaja.
- **Ukur**: pengira alokasi untuk nombor yang tepat, profiler (flamegraph, heaptrack) untuk
  mencari hot path, criterion untuk masa.
- Clone yang tinggal selepas refactor? Tulis komen kenapa ia perlu.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Clone vs Alternatif](clone_vs_alternatives.md) | Alternatif kepada clone dan carta keputusan |
| [HashMap](hashmap.md) | Entry API dengan lebih terperinci |
| [Closures & Iterators](closures_iterators.md) | Rantai `filter`/`map` tanpa salinan |
| [Cargo & Projek](cargo.md) | Profile release dan benchmark |
| [Unsafe Rust](unsafe_rust.md) | Cara pengira alokasi dibina (`GlobalAlloc`) |

---

*Clone adalah permulaan. Elak clone yang tidak perlu adalah Rust yang sebenar.* 🦀
