# 🦀 Idiomatic Rust — Tulis Kod Cara Rust

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Rujukan**
>
> 📋 **Prasyarat:** [Error Handling](error_handling.md), [Trait System](trait_system.md)
>
> 🎯 **Guna halaman ini untuk:**
> - ikut konvensyen nama API Rust (`as_`/`to_`/`into_`, getter tanpa `get_`)
> - pilih jenis parameter yang betul (`&str`, `String`, `impl Into<String>`)
> - kenal pasti dan betulkan anti-pattern biasa
>
> 🔗 **Berkaitan:** [Chaining & Idiomatic](chaining_idiomatic.md), [Design Patterns](design_patterns.md)
<!-- meta:end -->

> "Kod yang compile bukan bermakna kod yang baik."
> Panduan menulis Rust yang betul, bersih, dan Rusty.
> Gaya Head First — visual, hands-on, ada Brain Teaser!

---

## Apa Itu "Idiomatic"?

```
Idiomatic = cara penulisan yang dianggap "betul" dan "natural"
            oleh komuniti Rust. Bukan sekadar compile — tapi
            kod yang programmer Rust lain boleh faham, jangka,
            dan appreciate.

Macam bahasa manusia:
  "Saya lapar sangat" ← betul tapi pelik
  "Saya sangat lapar" ← idiomatic BM

Dalam Rust:
  for i in 0..v.len() { println!("{}", v[i]); }  ← compile, tapi...
  for item in &v { println!("{}", item); }        ← idiomatic!

Kenapa penting?
  ✔ Kod lebih mudah dibaca oleh programmer Rust lain
  ✔ Compiler optimization lebih baik
  ✔ Kurang bug (idioms wujud sebab best practice)
  ✔ Code review lebih mudah
  ✔ Kerjasama dalam pasukan lebih lancar
```

---

## Peta Pembelajaran

```
Bahagian 1  → Naming Conventions
Bahagian 2  → Types & Data Modelling
Bahagian 3  → Iterator Patterns
Bahagian 4  → Error Handling yang Betul
Bahagian 5  → Ownership & Borrowing Idioms
Bahagian 6  → Struct & Enum Idioms
Bahagian 7  → Function Design
Bahagian 8  → Traits Idioms
Bahagian 9  → Anti-Patterns — Jangan Buat Ini
Bahagian 10 → Mini Project: Refactor ke Idiomatic
```

---

# BAHAGIAN 1: Naming Conventions 📝

## Panduan Penamaan Rust

```
Perkara          Konvensyen        Contoh
─────────────────────────────────────────────────────────────
Variables        snake_case        nama_pengguna, harga_item
Functions        snake_case        kira_purata(), tambah_item()
Methods          snake_case        .to_string(), .push_str()
Modules          snake_case        mod auth_service;
Crates           snake_case        my_crate, bayu_core
Struct           PascalCase        PenggunaSistem, KonfigApp
Enum             PascalCase        StatusPesanan, JenisRalat
Enum variants    PascalCase        StatusPesanan::Baru
Trait            PascalCase        Serialize, Tambahkan
Type aliases     PascalCase        type KoordinatGps = (f64, f64);
Const            SCREAMING_SNAKE   const MAX_SAMBUNGAN: u32 = 100;
Static           SCREAMING_SNAKE   static VERSI: &str = "1.0";
Lifetime         lowercase 'a     'a, 'static, 'lifetime_panjang
Generic param    PascalCase/T      T, E, Item, Key, Val
```

Nama **method** juga ada konvensyen (Rust API Guidelines: C-CONV, C-GETTER, C-ITER, C-CTOR):

```text
Awalan / nama     Maksud                                   Contoh std
──────────────────────────────────────────────────────────────────────────────
as_xxx            murah, pinjam → pinjam (tiada salinan)    str::as_bytes, String::as_str
to_xxx            mahal: buat salinan/nilai baru            str::to_string, str::to_lowercase
into_xxx          ambil ownership, tukar jenis              String::into_bytes, Vec::into_boxed_slice
xxx (getter)      TANPA get_ — terus nama medan             Vec::len, String::capacity
xxx_mut           versi &mut bagi getter                    slice::first_mut
iter / iter_mut / into_iter   &T / &mut T / T               Vec::iter, Vec::into_iter
new / with_xxx    constructor / constructor berparameter     Vec::new, Vec::with_capacity
try_xxx           versi yang pulangkan Result/Option         u8::try_from, Vec::try_reserve
is_ / has_        predikat bool                             str::is_empty, Path::has_root
```

(`get` sahaja digunakan bila ada satu benda yang jelas untuk diambil — cth. `Cell::get`; untuk carian, `HashMap::get` dan `slice::get` memulangkan `Option`.)

```rust,ignore
// ✔ Idiomatic naming
const MAX_HAD: usize = 1000;
static MESEJ_LALAI: &str = "Selamat datang";

struct PekerjaData {
    nama_penuh: String,
    no_pekerja: String,
}

enum StatusKehadiran {
    HadirTepat,
    HadirLewat { minit: u32 },
    Tidak { sebab: String },
}

trait BolehDisimpan {
    fn simpan(&self) -> Result<(), RalatDb>;
}

fn kira_gaji_bersih(gaji_kasar: f64, kadar_cukai: f64) -> f64 {
    gaji_kasar * (1.0 - kadar_cukai)
}

// Generic dengan nama bermakna
fn cari_maksimum<T: PartialOrd>(senarai: &[T]) -> Option<&T> {
    senarai.iter().reduce(|a, b| if a > b { a } else { b })
}
```

---

## Constructor Pattern — `new()` dan Builder

```rust
// ✔ Idiomatic: associated function "new" sebagai constructor
struct Sambungan {
    host:  String,
    port:  u16,
    aktif: bool,
}

impl Sambungan {
    // Constructor tanpa argument
    pub fn new() -> Self {
        Sambungan {
            host:  "localhost".into(),
            port:  8080,
            aktif: false,
        }
    }

    // Constructor dengan argument
    pub fn dengan(host: &str, port: u16) -> Self {
        Sambungan {
            host:  host.into(),
            port,
            aktif: false,
        }
    }
}

// ✔ Idiomatic: impl Default untuk default values
impl Default for Sambungan {
    fn default() -> Self {
        Self::new()
    }
}

// ✔ Derive Default bila boleh (semua field implement Default)
#[derive(Debug, Default)]
struct Tetapan {
    debug:  bool,       // default: false
    log:    bool,       // default: false
    kadar:  f64,        // default: 0.0
    nama:   String,     // default: ""
}

fn main() {
    let s = Sambungan::new();
    let s2 = Sambungan::dengan("server.com", 5432);
    let t = Tetapan::default();
    let t2 = Tetapan { debug: true, ..Tetapan::default() };
}
```

---

## 🧠 Brain Teaser #1

Yang mana idiomatic dan kenapa?

```rust,ignore
// A
fn dapatkan_panjang(s: &String) -> usize {
    s.len()
}

// B
fn dapatkan_panjang(s: &str) -> usize {
    s.len()
}

// C
fn adalah_kosong(s: String) -> bool {
    s.is_empty()
}

// D
fn adalah_kosong(s: &str) -> bool {
    s.is_empty()
}
```

<details>
<summary>👀 Jawapan</summary>

**B dan D adalah idiomatic.**

**A — tidak idiomatic:**
- `&String` adalah terlalu spesifik. `&str` boleh terima `&String` (auto-deref) DAN string literal.
- Rule of thumb: **Input strings → guna `&str`**

**B — idiomatic ✔:**
- `&str` lebih flexible: boleh terima `&String`, `&str`, `String.as_str()`
- Tiada overhead allocation

**C — tidak idiomatic:**
- `String` dalam parameter = caller kena MOVE atau CLONE string
- Fungsi hanya baca string, kenapa ambil ownership?

**D — idiomatic ✔:**
- `&str` = pinjam sahaja, tiada move/clone diperlukan
- Caller kekal punya string selepas panggil fungsi

**Prinsip:** Kalau fungsi hanya BACA string → `&str`. Kalau fungsi perlu SIMPAN string itu (contohnya dalam struct) → ambil `String` (pemanggil yang memutuskan sama ada perlu clone). Kalau fungsi perlu UBAH string milik pemanggil → `&mut String`.
</details>

---

# BAHAGIAN 2: Types & Data Modelling 🏗️

## Guna Type System untuk Express Intent

```rust,ignore
// ❌ Bukan idiomatic — guna primitive untuk semua
fn hantar_emel(alamat: String, subjek: String, kandungan: String) {
    // Bila ada 3 String params, senang tersilap urutan!
    // hantar_emel(kandungan, alamat, subjek) — compiler tidak tangkap!
}

// ✔ Idiomatic — buat types yang bermakna
struct Emel(String);     // newtype untuk enforce validity
struct Subjek(String);
struct Kandungan(String);

fn hantar_emel(alamat: &Emel, subjek: &Subjek, kandungan: &Kandungan) {
    // Sekarang silap urutan = compiler error!
}

// Atau guna struct untuk group parameters
struct ParameterEmel {
    alamat:    Emel,
    subjek:    Subjek,
    kandungan: Kandungan,
}
```

---

## Enum untuk State yang Jelas

```rust,ignore
// ❌ Bukan idiomatic — guna bool/int untuk state
struct Pengguna {
    nama:        String,
    aktif:       bool,
    dah_verify:  bool,
    diblok:      bool,
    // Boleh ada state yang tidak masuk akal:
    // aktif: true, diblok: true ← ini apa maknanya?!
}

// ✔ Idiomatic — guna enum untuk state yang exclusive
#[derive(Debug, PartialEq)]
enum StatusPengguna {
    Aktif,
    BelumVerify { token: String },
    Diblok { sebab: String, sehingga: Option<String> },
    Padam,
}

struct Pengguna {
    nama:   String,
    emel:   String,
    status: StatusPengguna,  // hanya satu status pada satu masa!
}

impl Pengguna {
    fn adalah_aktif(&self) -> bool {
        matches!(self.status, StatusPengguna::Aktif)
    }

    fn boleh_login(&self) -> bool {
        self.adalah_aktif()
    }
}
```

---

## Make Illegal States Unrepresentable

```rust
// Prinsip paling penting dalam Rust type design:
// "Make illegal states unrepresentable"

// ❌ Boleh buat state yang tidak masuk akal:
struct TitikGPS {
    lat:    Option<f64>,  // boleh None?
    lon:    Option<f64>,  // boleh None?
    // Boleh ada: lat = Some(3.14), lon = None ← GPS setengah?!
}

// ✔ Sama ada ada KEDUA-DUA atau tiada langsung
enum LokasiGPS {
    Diketahui { lat: f64, lon: f64 },
    Tidak,
}

// Atau:
struct KoordinatGPS {
    lat: f64,  // mesti ada kedua-dua!
    lon: f64,
}
type LokasiOpsyen = Option<KoordinatGPS>;

// ─────────────────────────────────────────────────────────────

// ❌ Nama dalam pair boleh tidak konsisten
struct Julat {
    mula:  i32,
    tamat: i32,
    // Boleh ada mula > tamat — itu valid secara type tapi tidak masuk akal!
}

// ✔ Enforce invariant dalam constructor
struct JulatSah {
    mula:  i32,
    tamat: i32,
}

impl JulatSah {
    pub fn baru(mula: i32, tamat: i32) -> Option<Self> {
        if mula <= tamat {
            Some(JulatSah { mula, tamat })
        } else {
            None  // Julat tidak sah!
        }
    }

    pub fn panjang(&self) -> i32 {
        self.tamat - self.mula
    }
}
```

---

# BAHAGIAN 3: Iterator Patterns 🔄

## Iterator adalah Cara Rust

```rust
fn main() {
    let nombor = vec![1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

    // ❌ Bukan idiomatic — C-style loop
    let mut jumlah_genap = 0;
    for i in 0..nombor.len() {
        if nombor[i] % 2 == 0 {
            jumlah_genap += nombor[i];
        }
    }

    // ✔ Idiomatic — iterator chain
    let jumlah_genap: i32 = nombor.iter()
        .filter(|&&n| n % 2 == 0)
        .sum();

    println!("{}", jumlah_genap); // 30

    // ─── Transformasi biasa ────────────────────────────────────

    // Darabkan semua dengan 2
    let dua_kali: Vec<i32> = nombor.iter()
        .map(|&n| n * 2)
        .collect();

    // Filter dan transform serentak
    let kuasa_ganjil: Vec<i32> = nombor.iter()
        .filter(|&&n| n % 2 != 0)
        .map(|&n| n * n)
        .collect();

    // Kumpul ke HashMap
    use std::collections::HashMap;
    let peta: HashMap<i32, i32> = nombor.iter()
        .map(|&n| (n, n * n))
        .collect();

    // ─── Reduce / Fold ──────────────────────────────────────────

    let hasil = nombor.iter().fold(0, |acc, &n| acc + n);
    println!("Fold: {}", hasil); // 55

    let faktorial_5: u64 = (1..=5).product();
    println!("5! = {}", faktorial_5); // 120
}
```

---

## Senarai Method & Iterator Sendiri — Rumah Canonical

Bab ini hanya senarai semak gaya. Kandungan penuh ada di sini:

| Perlu | Baca |
|---|---|
| Method yang selalu digunakan (`map`, `filter`, `fold`, `zip`, `enumerate`, …) | [Closures & Iterators › BAB 5](closures_iterators.md#bab-5-method-iterator-yang-selalu-digunakan-), [Chaining › Iterator Methods Paling Berguna](chaining_idiomatic.md#iterator-methods-paling-berguna) |
| Implement `Iterator` untuk jenis sendiri | [Design Patterns › Iterator Pattern](design_patterns.md#bahagian-4-iterator-pattern-) |
| Bila rantai terlalu panjang dan patut dipecahkan | [Chaining › BAB 5](chaining_idiomatic.md#bab-5-bila-perlu-break-chain-) |

---

## 🧠 Brain Teaser #2

Refactor ini ke gaya idiomatic:

```rust
fn statistik(data: &Vec<i32>) -> (i32, i32, f64) {
    let mut min = data[0];
    let mut max = data[0];
    let mut jumlah = 0;

    for i in 0..data.len() {
        if data[i] < min { min = data[i]; }
        if data[i] > max { max = data[i]; }
        jumlah += data[i];
    }

    let purata = jumlah as f64 / data.len() as f64;
    (min, max, purata)
}
```

<details>
<summary>👀 Jawapan</summary>

```rust
// Idiomatic version:
fn statistik(data: &[i32]) -> Option<(i32, i32, f64)> {
    // &[i32] bukan &Vec<i32> — lebih flexible, terima array dan slice
    // Return Option — handle kes kosong!

    let &min = data.iter().min()?;  // ? → return None jika kosong
    let &max = data.iter().max()?;
    let purata = data.iter().sum::<i32>() as f64 / data.len() as f64;

    Some((min, max, purata))
}

// Atau dengan fold untuk single pass:
fn statistik_v2(data: &[i32]) -> Option<(i32, i32, f64)> {
    if data.is_empty() { return None; }

    let (min, max, jumlah) = data.iter().fold(
        (data[0], data[0], 0i64),
        |(min, max, sum), &n| (min.min(n), max.max(n), sum + n as i64)
    );

    Some((min, max, jumlah as f64 / data.len() as f64))
}

fn main() {
    let data = vec![3, 1, 4, 1, 5, 9, 2, 6];
    println!("{:?}", statistik(&data)); // Some((1, 9, 3.875))
    println!("{:?}", statistik(&[]));   // None
}
```

**Perbaikan:**
1. `&[i32]` bukannya `&Vec<i32>` — lebih flexible
2. Return `Option` — handle empty slice
3. Guna `.iter().min()` dan `.max()` — lebih ringkas dan jelas
4. Tiada manual loop — iterator lebih expressive
</details>

---

# BAHAGIAN 4: Error Handling yang Betul ⚠️

## ? Operator adalah Standard

```rust,ignore
use std::fs;
use std::num::ParseIntError;

// ❌ Bukan idiomatic — unwrap dalam production code
fn baca_konfigurasi(path: &str) -> u16 {
    let kandungan = fs::read_to_string(path).unwrap(); // panic!
    kandungan.trim().parse::<u16>().unwrap()           // panic!
}

// ✔ Idiomatic — propagate errors dengan ?
fn baca_konfigurasi(path: &str) -> Result<u16, Box<dyn std::error::Error>> {
    let kandungan = fs::read_to_string(path)?;
    let port = kandungan.trim().parse::<u16>()?;
    Ok(port)
}

// ✔ Lebih baik — custom error type
#[derive(Debug, thiserror::Error)]
enum KonfigError {
    #[error("Gagal baca fail: {0}")]
    Fail(#[from] std::io::Error),
    #[error("Port tidak sah: {0}")]
    ParsePort(#[from] ParseIntError),
    #[error("Port luar julat: {port} (had: 1-65535)")]
    LuarJulat { port: u16 },
}

fn baca_konfigurasi_baik(path: &str) -> Result<u16, KonfigError> {
    let kandungan = fs::read_to_string(path)?;   // auto: io::Error → KonfigError::Fail
    let port: u16 = kandungan.trim().parse()?;   // auto: ParseIntError → KonfigError::ParsePort

    if port == 0 {
        return Err(KonfigError::LuarJulat { port });
    }

    Ok(port)
}
```

---

## Library vs Aplikasi, dan `match` Exhaustive

Peraturan ringkas:

- **Library** → jenis ralat sendiri (biasanya dengan `thiserror`) supaya pemanggil boleh `match`.
- **Aplikasi** (`main`, handler, skrip) → `anyhow::Result` dengan `.context(...)` untuk mesej yang berguna.
- Bila `match` pada enum ralat, senaraikan setiap varian — jangan `_ =>` — supaya compiler memberi
  ralat bila varian baru ditambah.

Penerangan penuh dengan contoh: [Error Handling › BAB 7: thiserror & anyhow](error_handling.md#bab-7-thiserror--anyhow-)
dan [unwrap vs ?](unwrap_vs_question_mark.md).

---

# BAHAGIAN 5: Ownership & Borrowing Idioms 🔗

## Prefer Borrowing Atas Clone

> Ringkasan sahaja. Panduan keputusan penuh (pinjam, `Rc`/`Arc`, `Cow`, `mem::take`):
> [Clone vs Alternatif](clone_vs_alternatives.md).

```rust,ignore
// ❌ Clone yang tidak perlu
fn papar_nama(pengguna: Pengguna) {  // ambil ownership!
    println!("{}", pengguna.nama);
}

fn main() {
    let p = Pengguna { nama: "Ali".into() };
    papar_nama(p.clone()); // clone!
    papar_nama(p.clone()); // clone lagi!
    println!("{}", p.nama); // p masih valid
}

// ✔ Idiomatic — borrow
fn papar_nama(pengguna: &Pengguna) { // pinjam sahaja
    println!("{}", pengguna.nama);
}

fn main() {
    let p = Pengguna { nama: "Ali".into() };
    papar_nama(&p);  // tiada clone!
    papar_nama(&p);  // tiada clone!
    println!("{}", p.nama); // p masih valid
}

// ─────────────────────────────────────────────────────────────

// ❌ &String dalam parameter (terlalu restrictive — clippy: `ptr_arg`)
fn hitung_vokal_buruk(s: &String) -> usize {
    s.chars().filter(|c| "aeiou".contains(*c)).count()
}

// ✔ &str lebih flexible
fn hitung_vokal(s: &str) -> usize {
    s.chars().filter(|c| "aeiou".contains(*c)).count()
}

// &str boleh terima &String, string literal, slice
let nama = String::from("Ali Ahmad");
hitung_vokal(&nama);         // ✔ dari String
hitung_vokal("Siti Hawa");   // ✔ literal
hitung_vokal(&nama[0..3]);   // ✔ slice
```

---

## Into / From untuk Flexible Parameters

```rust
// ✔ Idiomatic — guna Into<T> untuk flexible input
struct Mesej {
    kandungan: String,
}

impl Mesej {
    // `String` pun sudah idiomatik — jelas bahawa nilai itu disimpan:
    // pub fn baru(kandungan: String) -> Self { ... }

    // ✔ Lebih mudah dipanggil: terima &str, String, apa-apa yang boleh jadi String.
    //   Kosnya: fungsi jadi generik (satu salinan kod per jenis) dan mesej ralat
    //   kurang jelas. Biasa untuk constructor/builder; jangan guna di semua tempat.
    pub fn baru(kandungan: impl Into<String>) -> Self {
        Mesej { kandungan: kandungan.into() }
    }
}

// Sekarang boleh panggil dengan pelbagai cara:
Mesej::baru("Hello!");             // &str → String
Mesej::baru(String::from("Hi!"));  // String → String
Mesej::baru(format!("Halo {}!", "dunia")); // String → String

// ─────────────────────────────────────────────────────────────

// AsRef<str> untuk read-only string params
fn cetak_panjang(s: impl AsRef<str>) {
    let s = s.as_ref();
    // len() kira BAIT (UTF-8), bukan aksara: "café".len() == 5
    println!("'{}' ada {} aksara ({} bait)", s, s.chars().count(), s.len());
}

cetak_panjang("literal");                    // ✔
cetak_panjang(String::from("owned"));        // ✔
cetak_panjang(&String::from("reference"));   // ✔
```

---

## Entry API untuk HashMap

```rust
use std::collections::HashMap;

fn main() {
    let teks = "hello world hello rust hello world";

    // ❌ Dua carian: contains_key, kemudian get_mut/insert
    // ✔ Idiomatik — entry API, satu carian
    let mut kiraan: HashMap<&str, u32> = HashMap::new();
    for kata in teks.split_whitespace() {
        *kiraan.entry(kata).or_default() += 1;
    }

    println!("{:?}", kiraan);
    // cth. {"rust": 1, "hello": 3, "world": 2}
    // Susunan HashMap TIDAK ditetapkan — boleh berbeza setiap kali program dijalankan.
    // Perlu susunan tetap? Guna BTreeMap, atau kumpul ke Vec dan sort.
}
```

Selebihnya (`or_insert_with`, `and_modify`, `Entry::Occupied`/`Vacant`):
[HashMap › Entry API](hashmap.md#bab-5-entry-api--pattern-paling-power-).

---

# BAHAGIAN 6: Struct & Enum Idioms 🏛️

## Builder Pattern

Idiom builder dalam Rust: method mengambil `mut self` dan memulangkan `Self` supaya boleh
dirantai, parameter teks guna `impl Into<String>`, dan `bina()` memulangkan `Result` bila ada
medan wajib yang mungkin tidak diisi. Contoh penuh (builder mudah dan builder type-safe dengan
`PhantomData`): [Design Patterns › Builder Pattern](design_patterns.md#bahagian-1-builder-pattern-).

---

## Guna #[derive] Secara Bijak

```rust
// ✔ Idiomatic — derive standard traits bila sesuai

#[derive(
    Debug,      // untuk {:?} printing dan debugging
    Clone,      // untuk .clone()
    PartialEq,  // untuk ==
    Eq,         // untuk HashMap key (butuh PartialEq + Eq)
    Hash,       // untuk HashMap key (butuh Eq + Hash)
)]
struct PengecamPekerja {
    id:          u32,
    no_pekerja:  String,
}

// Derive Copy untuk jenis nilai kecil (semua field Copy, tiada Drop).
// Jenis besar boleh juga Copy, tetapi setiap salinan menyalin semua baitnya.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Koordinat {
    lat: f64,
    lon: f64,
}

// Default untuk konstruksi dengan nilai lalai
#[derive(Debug, Default)]
struct Statistik {
    kiraan:  u32,   // 0
    jumlah:  f64,   // 0.0
    minimum: f64,   // 0.0 (perlu Override!)
}

// Serde untuk serialization
#[derive(Debug, serde::Serialize, serde::Deserialize)]
#[serde(rename_all = "camelCase")]
struct DataApi {
    nama_penuh:  String,
    no_telefon:  Option<String>,
    tarikh_daftar: String,
}
```

---

# BAHAGIAN 7: Function Design 🔧

## Small, Focused Functions

```rust,noplayground
use std::collections::HashMap;

// ❌ Bukan idiomatic — fungsi buat terlalu banyak perkara
fn proses_semua(data: &[String]) -> Result<HashMap<String, Vec<i32>>, String> {
    let mut hasil = HashMap::new();
    for item in data {
        let bahagian: Vec<&str> = item.split(':').collect();
        if bahagian.len() != 2 { return Err(format!("Format salah: {}", item)); }
        let kunci = bahagian[0].trim().to_string();
        let nilai = bahagian[1].trim().parse::<i32>().map_err(|e| e.to_string())?;
        hasil.entry(kunci).or_insert_with(Vec::new).push(nilai);
    }
    Ok(hasil)
}

// ✔ Idiomatic — pecah kepada fungsi kecil dengan tanggungjawab jelas
fn parse_baris(baris: &str) -> Result<(&str, i32), String> {
    let (kunci, nilai_str) = baris.split_once(':')
        .ok_or_else(|| format!("Tiada ':' dalam baris: '{}'", baris))?;
    let nilai = nilai_str.trim()
        .parse::<i32>()
        .map_err(|e| format!("Nilai tidak sah '{}': {}", nilai_str.trim(), e))?;
    Ok((kunci.trim(), nilai))
}

fn kumpul_ke_map(
    baris_senarai: &[String]
) -> Result<HashMap<String, Vec<i32>>, String> {
    let mut hasil: HashMap<String, Vec<i32>> = HashMap::new();
    for baris in baris_senarai {
        let (kunci, nilai) = parse_baris(baris)?;
        hasil.entry(kunci.to_string()).or_default().push(nilai);
    }
    Ok(hasil)
}
```

---

## Return Type Conventions

```rust,ignore
// ✔ Return &str atau &T kalau boleh (tiada allocation)
impl Rekod {
    // Ambil reference ke data dalam struct
    pub fn nama(&self) -> &str { &self.nama }
    pub fn data(&self) -> &[u8] { &self.data }

    // Kalau perlu owned → baru return String/Vec
    pub fn nama_besar(&self) -> String { self.nama.to_uppercase() }

    // Optional data → Option<&T>
    pub fn metadata(&self) -> Option<&str> {
        self.metadata.as_deref()
    }

    // Mutable access → Option<&mut T>
    pub fn metadata_mut(&mut self) -> Option<&mut String> {
        self.metadata.as_mut()
    }
}

// ✔ Boolean predicates — nama dengan is_, has_, can_
impl Pengguna {
    pub fn is_aktif(&self) -> bool     { ... }
    pub fn has_emel(&self) -> bool     { self.emel.is_some() }
    pub fn can_edit(&self) -> bool     { ... }
    pub fn is_admin(&self) -> bool     { ... }
}
```

---

# BAHAGIAN 8: Traits Idioms 🎭

## Implement Display dan Debug

```rust,ignore
use std::fmt;

#[derive(Debug)]  // Debug dengan derive — untuk developer
struct Pekerja {
    nama: String,
    id:   u32,
}

// Display — untuk pengguna
impl fmt::Display for Pekerja {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{} (ID: {})", self.nama, self.id)
    }
}

// ✔ Guna std::error::Error untuk custom errors
impl fmt::Display for AppError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self { /* ... */ }
    }
}
impl std::error::Error for AppError {}

// ✔ Guna From untuk error conversion (enable ?)
impl From<std::io::Error> for AppError {
    fn from(e: std::io::Error) -> Self {
        AppError::Io(e)
    }
}
```

---

## Extension Traits — Tambah Methods ke External Types

Anda tidak boleh menambah method terus pada `str` atau `Vec<T>`, tetapi anda boleh mentakrif
trait sendiri dan implement trait itu untuk jenis tersebut (`trait StrExt { ... } impl StrExt for str`).
Konvensyen nama: `XxxExt`. Penerangan, had orphan rule dan contoh lengkap:
[Orphan Rule › Extension Trait](orphan_rule.md#bab-5-cara-kerja-sekeliling-3-extension-trait-).

---

# BAHAGIAN 9: Anti-Patterns — Jangan Buat Ini 🚫

## Anti-Pattern #1: Unwrap Mana-Mana

```rust,ignore
// ❌ JANGAN — unwrap dalam production code
fn dapatkan_pengguna(id: u32) -> Pengguna {
    db.query(id).unwrap().unwrap() // panic bila DB gagal ATAU tiada record!
    // Bila panic? Mana-mana masa tanpa mesej berguna.
}

// ✔ Handle properly
fn dapatkan_pengguna(id: u32) -> Result<Pengguna, DbError> {
    db.query(id)?.ok_or(DbError::TidakJumpai(id))
}

// ✔ Atau kalau betul-betul mesti ada: gagal AWAL (semasa startup) dengan mesej jelas
fn nama_fail_config() -> String {
    // JUSTIFIKASI: dipanggil sekali dalam main(); tanpa config aplikasi memang tidak boleh jalan.
    // Nota: env::var dibaca semasa RUNTIME, jadi ia BOLEH gagal. (env!("X") pula dibaca
    // semasa compile — kalau tiada, build gagal.)
    std::env::var("CONFIG_FILE")
        .expect("CONFIG_FILE env var mesti ditetapkan")
}
```

---

## Anti-Pattern #2: Clone Mana-Mana

```rust,ignore
// ❌ Clone yang tidak perlu
fn jumlah_buruk(data: Vec<i32>) -> i32 {
    data.iter().sum()
}
fn main() {
    let v = vec![1, 2, 3];
    let j = jumlah_buruk(v.clone()); // clone!
    println!("{:?}", v); // kena clone sebab v dah moved!
}

// ✔ Guna slice
fn jumlah(data: &[i32]) -> i32 {
    data.iter().sum()
}
fn main() {
    let v = vec![1, 2, 3];
    let j = jumlah(&v);  // tiada clone!
    println!("{:?}", v); // v masih valid
}
```

---

## Anti-Pattern #3: Index Loop

```rust,ignore
// ❌ C-style index loop
for i in 0..v.len() {
    println!("{}", v[i]); // setiap v[i] ada semakan sempadan (optimizer kadang-kadang
}                         // boleh membuangnya) dan risiko indeks salah. Iterator tidak
                          // perlukan indeks langsung. Clippy: needless_range_loop

// ✔ Iterator
for item in &v {
    println!("{}", item);
}

// ✔ Kalau perlu index juga
for (i, item) in v.iter().enumerate() {
    println!("[{}] {}", i, item);
}

// Boleh, cuma lebih panjang. Ini soal gaya, bukan kesalahan
let mut total = 0;
for &n in &v { total += n; }

// ✔ Sum/fold
let total: i32 = v.iter().sum();
```

Bila bentuk panjang boleh diterima, dan bila ia menyembunyikan pepijat: [Kod Pemula vs Kod Senior](kod_pemula_vs_senior.md).

---

## Anti-Pattern #4: Nested Match yang Dalam

```rust,ignore
// ❌ Pyramid of doom
fn proses(opt: Option<Option<i32>>) -> String {
    match opt {
        Some(inner) => {
            match inner {
                Some(n) => {
                    if n > 0 {
                        format!("positif: {}", n)
                    } else {
                        "tidak positif".to_string()
                    }
                }
                None => "inner tiada".to_string(),
            }
        }
        None => "outer tiada".to_string(),
    }
}

// ✔ Match terus pada corak bersarang — rata, dan tingkah laku SAMA
fn proses(opt: Option<Option<i32>>) -> String {
    match opt {
        Some(Some(n)) if n > 0 => format!("positif: {}", n),
        Some(Some(_))          => "tidak positif".to_string(),
        Some(None)             => "inner tiada".to_string(),
        None                   => "outer tiada".to_string(),
    }
}

// ✔ flatten() lebih ringkas, TETAPI ia menyatukan "outer tiada" dan "inner tiada"
//   menjadi satu None. Guna hanya bila perbezaan itu memang tidak penting.
fn proses_ringkas(opt: Option<Option<i32>>) -> String {
    match opt.flatten() {
        Some(n) if n > 0 => format!("positif: {}", n),
        Some(_)          => "tidak positif".to_string(),
        None             => "tiada nilai".to_string(),
    }
}
```

---

## Anti-Pattern #5: Pulang pada Ralat Pertama dalam Validasi Borang

Dalam kod biasa, `return Err(...)`/`?` pada ralat pertama memang idiomatik. Untuk **validasi
borang** pula, pengguna mahu melihat SEMUA kesilapan sekali gus.

```rust,ignore
// ❌ Untuk borang: berhenti pada ralat pertama — pengguna betulkan satu, hantar,
//    kemudian baru nampak ralat seterusnya
fn validate_awal(data: &FormData) -> Result<(), String> {
    if data.nama.is_empty()     { return Err("Nama kosong".into()); }
    if !data.emel.contains('@') { return Err("Emel tidak sah".into()); }
    if data.umur < 18           { return Err("Perlu 18+".into()); }
    Ok(())
}

// ✔ Kumpul semua ralat — gaya imperatif (jelas, mudah ditambah)
fn validate(data: &FormData) -> Result<(), Vec<String>> {
    let mut ralat = Vec::new();

    if data.nama.is_empty() {
        ralat.push("Nama kosong".to_string());
    }
    if !data.emel.contains('@') {
        ralat.push("Emel tidak sah".to_string());
    }
    if data.umur < 18 {
        ralat.push("Perlu 18+".to_string());
    }

    if ralat.is_empty() {
        Ok(())
    } else {
        Err(ralat)
    }
}

// ✔ Atau gaya deklaratif — senarai (syarat → mesej). Kedua-dua gaya OK;
//   pilih yang lebih mudah dibaca oleh pasukan anda.
fn validate_idiomatic(data: &FormData) -> Result<(), Vec<String>> {
    let ralat: Vec<String> = [
        data.nama.is_empty().then_some("Nama kosong"),
        (!data.emel.contains('@')).then_some("Emel tidak sah"),
        (data.umur < 18).then_some("Perlu 18+"),
    ]
    .into_iter()
    .flatten()
    .map(str::to_string)
    .collect();

    if ralat.is_empty() { Ok(()) } else { Err(ralat) }
}
```

---

# BAHAGIAN 10: Mini Project — Refactor ke Idiomatic 🔄

```rust
// ─── VERSI ASAL (non-idiomatic) ──────────────────────────────
// Tugas: Baca fail CSV markah pelajar, kira statistik

use std::collections::HashMap;

fn baca_csv_buruk(path: &String) -> Vec<Vec<String>> {
    let kandungan = std::fs::read_to_string(path).unwrap();
    let mut hasil = Vec::new();
    for baris in kandungan.lines() {
        let mut fields = Vec::new();
        for field in baris.split(',') {
            fields.push(field.to_string());
        }
        hasil.push(fields);
    }
    hasil
}

fn kira_purata_buruk(markah: &Vec<Vec<String>>) -> HashMap<String, f64> {
    let mut purata: HashMap<String, f64> = HashMap::new();
    for i in 0..markah.len() {
        let nama = markah[i][0].clone();
        let mut jumlah: f64 = 0.0;
        let mut kiraan = 0;
        for j in 1..markah[i].len() {
            let m: f64 = markah[i][j].parse().unwrap();
            jumlah += m;
            kiraan += 1;
        }
        purata.insert(nama, jumlah / kiraan as f64);
    }
    purata
}

// ─── VERSI REFACTOR (idiomatic) ───────────────────────────────

use thiserror::Error;

#[derive(Debug, Error)]
enum CsvError {
    #[error("Gagal baca fail: {0}")]
    Io(#[from] std::io::Error),
    #[error("Format baris tidak sah pada baris {baris_no}: '{kandungan}'")]
    FormatTidakSah { baris_no: usize, kandungan: String },
    #[error("Markah tidak sah '{nilai}' pada baris {baris_no}")]
    MarkahTidakSah { nilai: String, baris_no: usize },
}

#[derive(Debug, Clone)]
struct RekodMarkah {
    nama:   String,
    markah: Vec<f64>,
}

impl RekodMarkah {
    fn purata(&self) -> Option<f64> {
        if self.markah.is_empty() {
            None
        } else {
            Some(self.markah.iter().sum::<f64>() / self.markah.len() as f64)
        }
    }

    fn tertinggi(&self) -> Option<f64> {
        self.markah.iter().cloned().reduce(f64::max)
    }

    fn terendah(&self) -> Option<f64> {
        self.markah.iter().cloned().reduce(f64::min)
    }

    fn gred(&self) -> char {
        match self.purata().unwrap_or(0.0) as u32 {
            90..=100 => 'A',
            75..=89  => 'B',
            60..=74  => 'C',
            50..=59  => 'D',
            _        => 'E',
        }
    }
}

// Parse satu baris CSV
fn parse_baris(baris: &str, no: usize) -> Result<RekodMarkah, CsvError> {
    let mut fields = baris.split(',');

    let nama = fields
        .next()
        .filter(|s| !s.is_empty())
        .ok_or_else(|| CsvError::FormatTidakSah {
            baris_no: no,
            kandungan: baris.to_string(),
        })?
        .trim()
        .to_string();

    let markah: Result<Vec<f64>, _> = fields
        .map(|s| {
            s.trim().parse::<f64>().map_err(|_| CsvError::MarkahTidakSah {
                nilai:    s.trim().to_string(),
                baris_no: no,
            })
        })
        .collect();

    Ok(RekodMarkah { nama, markah: markah? })
}

// Baca dan parse CSV
fn baca_csv(path: &str) -> Result<Vec<RekodMarkah>, CsvError> {
    let kandungan = std::fs::read_to_string(path)?;

    kandungan
        .lines()
        .enumerate()
        .filter(|(_, baris)| !baris.trim().is_empty() && !baris.starts_with('#'))
        .map(|(no, baris)| parse_baris(baris, no + 1))
        .collect()
}

fn cetak_laporan(rekod: &[RekodMarkah]) {
    println!("\n{}", "═".repeat(55));
    println!("{:^55}", "LAPORAN MARKAH PELAJAR");
    println!("{}", "═".repeat(55));
    println!("{:<20} {:>8} {:>8} {:>8} {:>5}",
        "Nama", "Purata", "Tinggi", "Rendah", "Gred");
    println!("{}", "─".repeat(55));

    for r in rekod {
        println!("{:<20} {:>8.1} {:>8.1} {:>8.1} {:>5}",
            r.nama,
            r.purata().unwrap_or(0.0),
            r.tertinggi().unwrap_or(0.0),
            r.terendah().unwrap_or(0.0),
            r.gred()
        );
    }

    println!("{}", "─".repeat(55));

    // Statistik keseluruhan menggunakan iterator
    // total_cmp: susunan penuh untuk f64 — tiada partial_cmp().unwrap() yang boleh panic
    let ikut_purata = |a: &&RekodMarkah, b: &&RekodMarkah|
        a.purata().unwrap_or(0.0).total_cmp(&b.purata().unwrap_or(0.0));

    if let (Some(terbaik), Some(terburuk)) =
        (rekod.iter().max_by(ikut_purata), rekod.iter().min_by(ikut_purata))
    {
        println!("Terbaik:  {} ({:.1})", terbaik.nama, terbaik.purata().unwrap_or(0.0));
        println!("Terburuk: {} ({:.1})", terburuk.nama, terburuk.purata().unwrap_or(0.0));
    }

    // Bahagi dengan bilangan pelajar yang ADA purata (bukan rekod.len()),
    // dan elak 0.0 / 0.0 = NaN bila tiada rekod langsung.
    let semua_purata: Vec<f64> = rekod.iter().filter_map(RekodMarkah::purata).collect();
    if !semua_purata.is_empty() {
        let purata_kelas = semua_purata.iter().sum::<f64>() / semua_purata.len() as f64;
        println!("Purata kelas: {:.1}", purata_kelas);
    }
    println!("{}", "═".repeat(55));
}

fn main() {
    // Buat data test
    let csv = "Ali Ahmad,85,90,78,92,88\n\
               Siti Hawa,92,88,95,90,87\n\
               Amin Razak,70,75,68,72,80\n\
               Zara Lina,60,65,58,70,62\n\
               ## Razi - absent\n\
               Nora Hashim,95,98,92,97,96";

    std::fs::write("markah.csv", csv).unwrap();

    match baca_csv("markah.csv") {
        Ok(rekod) => cetak_laporan(&rekod),
        Err(e)    => eprintln!("Ralat: {}", e),
    }

    std::fs::remove_file("markah.csv").unwrap();
}
```

Output sebenar (rustc 1.100.1, edition 2024). Compiler juga memberi amaran `dead_code` untuk
dua fungsi `_buruk` kerana ia hanya untuk perbandingan dan tidak dipanggil:

```text
═══════════════════════════════════════════════════════
                LAPORAN MARKAH PELAJAR                 
═══════════════════════════════════════════════════════
Nama                   Purata   Tinggi   Rendah  Gred
───────────────────────────────────────────────────────
Ali Ahmad                86.6     92.0     78.0     B
Siti Hawa                90.4     95.0     87.0     A
Amin Razak               73.0     80.0     68.0     C
Zara Lina                63.0     70.0     58.0     C
Nora Hashim              95.6     98.0     92.0     A
───────────────────────────────────────────────────────
Terbaik:  Nora Hashim (95.6)
Terburuk: Zara Lina (63.0)
Purata kelas: 81.7
═══════════════════════════════════════════════════════
```

---

# 🔬 Di Bawah Tabir

"Lebih idiomatik" kedengaran seperti soal selera. Tiga nasihat dalam bab ini boleh dikira.

```rust
use std::cell::Cell;
use std::collections::HashMap;
use std::hash::{BuildHasher, DefaultHasher};

/// Hasher biasa yang mengira berapa kali ia digunakan.
#[derive(Default)]
struct Kira(Cell<u32>);

impl BuildHasher for Kira {
    type Hasher = DefaultHasher;

    fn build_hasher(&self) -> DefaultHasher {
        self.0.set(self.0.get() + 1);
        DefaultHasher::new()
    }
}

fn main() {
    let teks = "hello world hello rust hello world";

    let mut a = HashMap::with_capacity_and_hasher(16, Kira::default());
    for kata in teks.split(' ') {
        if a.contains_key(kata) {
            *a.get_mut(kata).unwrap() += 1;
        } else {
            a.insert(kata, 1);
        }
    }

    let mut b: HashMap<&str, u32, Kira> = HashMap::with_capacity_and_hasher(16, Kira::default());
    for kata in teks.split(' ') {
        *b.entry(kata).or_default() += 1;
    }
    println!("contains_key: {} hash, entry: {} hash", a.hasher().0.get(), b.hasher().0.get());

    let s = String::from("hello");
    let alamat = s.as_ptr();
    let t: String = s.into(); // seperti di dalam `Mesej::baru(impl Into<String>)`
    println!("teks yang sama? {}", t.as_ptr() == alamat);
}
```

```text
contains_key: 11 hash, entry: 6 hash
teks yang sama? true
```

- **`entry`**: enam perkataan, enam hash. Cara lama mengira hash dua kali bagi setiap perkataan. (Sebelas, bukan dua belas: peta yang masih kosong menjawab `contains_key` tanpa hash.)
- **`impl Into<String>`**: pemanggil yang sudah ada `String` tidak membayar apa-apa, kerana `String` itu hanya berpindah. Hanya `&str` yang memerlukan satu alokasi, dan alokasi itu memang perlu.
- **`&str`, bukan `&String`**: `&String` ialah alamat kepada `String`, yang menyimpan alamat teks. Itu dua langkah. `&str` membawa alamat teks dan panjangnya terus. Dengan `-O`, `s.len()` ialah satu bacaan memori bagi `&String`, dan tiada bacaan langsung bagi `&str`.

**Dan gelung indeks?** Kami memeriksa assembly bagi tiga cara menjumlahkan `&[u32]` (`-O`, x86-64, rustc 1.100.1):

| Gelung | Semakan sempadan masih ada? |
|---|---|
| `for n in v` | tiada |
| `for i in 0..v.len()` dengan `v[i]` | tiada: compiler dapat membuktikan `i` sentiasa sah |
| `for i in 0..n` dengan `v[i]` | **ada**: `n` boleh jadi apa sahaja |

Jadi sebab utama memilih iterator bukan kelajuan. Dalam baris ketiga, `n` yang salah ialah panic. Dalam baris pertama, `n` itu tidak wujud untuk disalahkan.

---

# 📌 Intipati

- Ikut konvensyen penamaan (`snake_case`, `CamelCase`, `as_`/`to_`/`into_`) supaya API
  anda "terasa" seperti `std`.
- Modelkan data dengan jenis: enum untuk keadaan, newtype untuk ID, `Option` untuk nilai
  pilihan — jadikan keadaan tidak sah mustahil diwakili.
- Pinjam secara lalai; clone dengan sengaja.
- Fungsi kecil dengan satu tanggungjawab; pulangkan `Result` untuk operasi yang boleh gagal.
- `cargo clippy` ialah guru gaya yang paling konsisten.

# 🔗 Sambung Pengetahuan

| Topik | Rumah canonical |
|---|---|
| Rantai iterator dan Option/Result | [Chaining & Idiomatic](chaining_idiomatic.md) |
| Builder, newtype, type state, command | [Design Patterns](design_patterns.md) |
| Extension trait, sealed trait | [Orphan Rule](orphan_rule.md) |
| Ralat: `?`, `thiserror`, `anyhow` | [Error Handling](error_handling.md), [unwrap vs ?](unwrap_vs_question_mark.md) |
| Clone vs pinjam | [Clone vs Alternatif](clone_vs_alternatives.md) |
| Entry API | [HashMap](hashmap.md#bab-5-entry-api--pattern-paling-power-) |

---

# 📋 Rujukan Pantas — Idiomatic Rust Checklist

## ✅ DO (Buat Ini)

```
Naming:
  ✔ snake_case untuk variables, functions, modules
  ✔ PascalCase untuk types (struct, enum, trait)
  ✔ SCREAMING_SNAKE untuk const dan static

Types:
  ✔ &str bukan &String untuk parameter baca-sahaja
  ✔ &[T] bukan &Vec<T> untuk slice parameter
  ✔ impl Into<T> untuk flexible owned parameters
  ✔ Option<T> untuk nilai yang mungkin tiada
  ✔ Result<T, E> untuk operasi yang mungkin gagal
  ✔ Enum untuk state yang mutually exclusive

Iterators:
  ✔ .iter(), .map(), .filter(), .collect()
  ✔ .enumerate() bila perlu index
  ✔ .any(), .all(), .find() untuk boolean queries
  ✔ .sum(), .product(), .min(), .max() untuk aggregation

Errors:
  ✔ ? operator untuk propagate
  ✔ thiserror untuk custom error types
  ✔ anyhow untuk application code
  ✔ Custom error enum untuk library code

Structs:
  ✔ impl Default untuk default values
  ✔ Builder pattern untuk complex construction
  ✔ #[derive] standard traits (Debug, Clone, PartialEq)
```

## ❌ DON'T (Jangan Buat Ini)

```
  ✘ .unwrap() dalam production code
  ✘ .clone() yang tidak perlu
  ✘ for i in 0..v.len() { ... v[i] ... }
  ✘ &String dalam function parameter (guna &str)
  ✘ &Vec<T> dalam function parameter (guna &[T])
  ✘ Nested match yang dalam (flatten dulu)
  ✘ Mutable global state (guna Atomic/Mutex)
  ✘ pub fields dalam struct tanpa justifikasi
  ✘ panic! dalam library code
  ✘ Box<dyn Error> dalam library API (guna custom enum)
```

---

## 🏆 Cabaran Akhir

Cuba refactor projek anda sendiri menggunakan checklist ini:

1. **Audit unwrap()** — ganti dengan proper error handling, kecuali yang anda boleh justifikasikan
2. **Audit clone()** — ganti dengan &T atau &[T] bila boleh
3. **Audit loops** — convert ke iterator chains bila hasilnya lebih jelas
4. **Audit function signatures** — &String → &str, &Vec → &[T]
5. **Audit state representation** — guna enum bukan bool flags

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

**Cari.** `unwrap_used` tidak aktif secara lalai:

```bash
cargo clippy -- -W clippy::unwrap_used -W clippy::expect_used
```

Dengan `--all-targets`, ujian turut dilaporkan. Letakkan `allow-unwrap-in-tests = true` dan `allow-expect-in-tests = true` dalam `clippy.toml` untuk mendiamkannya. Lint ini tidak melihat `v[0]` (lint lain: `indexing_slicing`) atau `unwrap_or(0)` yang menyembunyikan data rosak. Cara penuh: [unwrap vs ?](unwrap_vs_question_mark.md#bab-8-audit-kod-lama-).

**Nilai setiap satu** dengan satu soalan: *bolehkah input luar membuatnya gagal?*

| Jawapan | Tindakan |
|---|---|
| Ya: fail, rangkaian, borang, pangkalan data | mesti diganti dengan `?` |
| Hanya semasa program bermula | `expect("… mesti ditetapkan")` |
| Tidak mungkin, dan anda boleh menulis sebabnya | `expect("sebab itu")` |
| Kod ujian | biarkan |

```rust,ignore
// Sebelum
fn port(teks: &str) -> u16 {
    teks.parse().unwrap()
}

// Selepas
fn port(teks: &str) -> Result<u16, String> {
    teks.parse().map_err(|e| format!("port tidak sah `{teks}`: {e}"))
}
```

Anda selesai apabila setiap amaran `expect_used` yang tinggal mempunyai mesej yang menerangkan **kenapa** ia tidak akan gagal. Sasarannya bukan sifar.

</details>

<details><summary>Jawapan 2</summary>

**Cari.** Clippy biasa hanya nampak sebahagian kecil, jadi tambah dua lint dan satu `grep`:

```bash
cargo clippy -- -W clippy::redundant_clone -W clippy::needless_pass_by_value
grep -rnE "\.(clone|to_vec|to_string|to_owned)\(\)" src/
```

`needless_pass_by_value` menunjuk kepada **puncanya**: fungsi yang mengambil `Vec<T>` atau `String` hanya untuk membacanya. Pemanggilnya terpaksa menulis `f(v.clone())`, dan clippy senyap di situ. Apa lagi yang terlepas: [Clone Bottleneck](clone_bottleneck_refactor.md#clippy-apa-yang-dilihat-apa-yang-terlepas).

**Boleh diterima:** `Arc::clone` dan `Rc::clone`; nilai yang memang memerlukan pemilik kedua (thread lain, cache, struct yang hidup lebih lama); dan clone kecil di laluan yang jarang dijalankan, jika membuangnya memerlukan lifetime di merata tempat.

```rust,ignore
// Sebelum: setiap pembaca membayar satu alokasi
fn nama(&self) -> String {
    self.nama.clone()
}

// Selepas: hanya yang mahu menyimpannya menulis .to_string()
fn nama(&self) -> &str {
    &self.nama
}
```

Ujian bagi setiap `clone`: buang ia dan compile. Jika lulus, ia tidak perlu. Jika gagal, baca ralatnya: "value used here after move" biasanya bermaksud **fungsi yang dipanggil** patut meminjam.

</details>

<details><summary>Jawapan 3</summary>

**Cari.** Tiga lint ini aktif secara lalai, jadi `cargo clippy` sudah cukup:

| Lint | Bentuk |
|---|---|
| `needless_range_loop` | `for i in 0..v.len()` dengan `v[i]` |
| `explicit_counter_loop` | `i += 1` di hujung setiap pusingan |
| `manual_flatten` | `for x in v { if let Some(x) = x { … } }` |

Clippy senyap tentang gelung `while i < v.len()`, `jumlah += n`, dan `push` dalam `for`. Cari sendiri:

```bash
grep -rnE "while .*\.len\(\)" src/
grep -rn -A5 "= Vec::new()" src/ | grep "\.push("
```

```rust,ignore
// Sebelum
let mut hasil = Vec::new();
for n in v {
    if *n > 0 {
        hasil.push(n * 2);
    }
}

// Selepas
let hasil: Vec<i32> = v.iter().filter(|n| **n > 0).map(|n| n * 2).collect();
```

**Biarkan sebagai `for`** jika badannya mencetak atau menulis (kesan sampingan), menggunakan `.await`, mengisi dua koleksi serentak, atau keluar awal dengan beberapa syarat. Gelung indeks patut ditukar kerana indeksnya boleh salah. Gelung `for x in v` yang jelas tidak semestinya menjadi lebih baik sebagai rantaian. Lihat [Chaining](chaining_idiomatic.md#bab-5-bila-perlu-break-chain-).

</details>

<details><summary>Jawapan 4</summary>

**Cari.** `ptr_arg` aktif secara lalai. Ia menangkap `&String`, `&Vec<T>` dan `&PathBuf`:

```text
warning: writing `&String` instead of `&str` involves a new object where a slice will do
```

Dua bentuk yang tidak ditangkapnya: `Option<&String>` (jadikan `Option<&str>`; pemanggil menulis `.as_deref()`), dan `String` yang diambil hanya untuk dibaca (`needless_pass_by_value`, seperti jawapan 2).

**Boleh diterima:** `&mut Vec<T>` jika fungsi itu memanggil `push` atau `remove`, kerana slice tidak boleh membesar. `String` mengikut nilai juga betul jika fungsi itu **menyimpannya**.

```rust,ignore
fn panjang(s: &String) -> usize { s.len() } // sebelum
fn panjang(s: &str) -> usize { s.len() }    // selepas
```

Audit ini yang paling selamat: `panjang(&nama)` terus compile, kerana `&String` menjadi `&str` secara automatik. Satu pengecualian ialah fungsi yang dihantar **sebagai nama**. `v.iter().map(panjang)` pada `Vec<String>` kini memberi E0631. Tulis `.map(|s| panjang(s))`.

</details>

<details><summary>Jawapan 5</summary>

**Cari.** Lint `struct_excessive_bools` tidak aktif secara lalai, dan hanya bersuara pada **empat** `bool` atau lebih. Struct `Pengguna` dengan tiga `bool` dalam [Bahagian 2](#enum-untuk-state-yang-jelas) pun terlepas. Turunkan hadnya:

```toml
# clippy.toml
max-struct-bools = 1
```

```bash
cargo clippy -- -W clippy::struct_excessive_bools
```

**Nilai** setiap struct yang dilaporkan dengan jadual semua kombinasi. Dua `bool` ialah empat baris:

| `dihantar` | `dibatal` | Maksud |
|---|---|---|
| tidak | tidak | baharu |
| ya | tidak | dihantar |
| tidak | ya | dibatal |
| ya | ya | **?** |

Ada baris tanpa maksud: tukar kepada enum. Semua baris sah: biarkan. `mod_gelap` dan `terima_emel`, contohnya, memang dua pilihan yang bebas.

```rust,ignore
// Sebelum
struct Pesanan { dihantar: bool, dibatal: bool, sebab_batal: Option<String> }

// Selepas
enum Status { Baharu, Dihantar, Dibatal { sebab: String } }
struct Pesanan { status: Status }
```

`sebab` kini hanya wujud apabila pesanan dibatalkan. Selepas menukarnya, setiap `if p.dihantar` gagal compile, dan itulah senarai kerja anda. Guna `match` tanpa `_`, supaya varian yang ditambah kemudian juga ditunjukkan oleh compiler.

</details>

---

*Idiomatic Rust bukan sekadar style — ia adalah cara Rust direka untuk digunakan.*
*Ikut idioms, dan compiler, safety, dan performance akan ikut sama.* 🦀
