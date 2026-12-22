# ⚠️ Error Handling dalam Rust — Panic, Ralat Sendiri, thiserror & anyhow

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Option & Result](option_result.md)
>
> 🎯 **Anda akan boleh:**
> - reka jenis ralat sendiri dengan trait `Error`
> - guna `thiserror` untuk library dan `anyhow` untuk aplikasi
> - tambah konteks pada ralat
>
> ➡️ **Seterusnya:** [Generics](generics.md) · 🔗 **Berkaitan:** [unwrap vs ?](unwrap_vs_question_mark.md), [Axum Guide](axum_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk: `panic!`, jenis ralat sendiri (`impl Error`,
> `impl From`), `thiserror`, `anyhow`, konteks dan rantaian ralat.
>
> Asas `Option`/`Result`, method dan mekanik `?` ada dalam [Option & Result](option_result.md);
> bila `unwrap`/`expect`/`?` boleh diterima dan strategi ikut lapisan ada dalam
> [unwrap vs ?](unwrap_vs_question_mark.md). Bab ini fokus pada apa yang berlaku selepas
> "ralat" wujud: jenis, penukaran, konteks dan sempadan library/aplikasi.

---

## 🎬 Senario: Tiga Kegagalan, Tiga Keputusan

Anda membina CLI yang membaca `app.conf`, memuat `app_port`, dan memanggil API. Dalam
seminggu, tiga kegagalan berlaku:

```text
Isnin   app.conf tiada. Program panic dengan "called `Result::unwrap()` on an `Err`
        value: ...". Pengguna tidak tahu fail mana yang dicari.

Rabu    app.conf ada, tetapi app_port = lapan. Program guna 8080 secara senyap;
        deploy ke port yang salah dan tiada siapa tahu.

Jumaat  Library config anda dipanggil oleh CLI lain. Ia pulangkan Err(String);
        CLI mahu beza "fail tiada" dengan "nilai salah", tetapi hanya ada teks
        untuk dibanding dengan == atau contains.
```

Ketiga-tiganya ralat yang **dijangka** (boleh dipulihkan), bukan pepijat. Bab ini
menunjukkan cara membuat keputusan yang betul:

- **Bila `panic!` betul** (pepijat, invariant rosak) dan bila `Result` betul (input, I/O,
  rangkaian).
- Cara menulis **jenis ralat sendiri** dengan trait `Error` dan `impl From`, supaya `?`
  menukar ralat secara automatik.
- **`thiserror` untuk library** (pemanggil boleh `match` sebab) dan **`anyhow` untuk
  aplikasi** (konteks + rantaian tanpa boilerplate).
- Cara mencetak **rantaian ralat** tanpa pertindihan, dan mengapa `Box<dyn Error>` tidak
  cukup di sempadan thread.
- Makmal **File Config Reader** yang mengikat semuanya dalam satu projek.

## 🤔 Fikir Dulu

Cuba jawab dalam kepala sebelum membaca. Jawapan ada dalam bab ini.

1. `fs::read_to_string("app.conf")` gagal kerana fail tiada. Patutkah program `panic!`
   atau pulangkan `Result`? Apa bezanya dengan `v[10]` yang panic kerana indeks di luar
   julat?
2. Kenapa fungsi library yang pulangkan `Result<T, String>` menyusahkan pemanggil?
   Maklumat apa yang hilang?
3. `fn muat() -> Result<(), ConfigError>` memanggil `fs::read_to_string(path)?`.
   Apakah yang mesti dilaksanakan oleh `ConfigError` supaya `?` itu lulus?
4. Untuk library yang akan digunakan projek lain, patutkah anda guna `thiserror` atau
   `anyhow`? Kenapa?
5. `Display` sudah menulis `"gagal baca config: fail tiada"`. Jika `source()` juga
   memulangkan ralat "fail tiada" yang sama, apa berlaku apabila pencetak rantaian
   mencetak kedua-duanya?

<details>
<summary>💡 Petunjuk</summary>

1. Ralat yang dijangka → `Result`; pepijat/invariant → `panic!`. Lihat [Bab 1](#bab-1-panic--unrecoverable-errors-).
2. Pemanggil terpaksa membandingkan teks untuk membezakan sebab. Enum ralat sendiri lebih
   tepat. Lihat [Bab 6](#bab-6-custom-error-types-).
3. `From<io::Error> for ConfigError`. Lihat [From Trait](#from-trait-untuk-error-conversion).
4. Library → `thiserror`; aplikasi → `anyhow`. Lihat [Bab 7](#bab-7-thiserror--anyhow-).
5. Punca itu dicetak **dua kali**. Lihat [Bab 8](#bab-8-error-propagation--chaining-) dan
   [Di Bawah Tabir](#-di-bawah-tabir-apa-sebenarnya-berlaku).
</details>

## 🗺️ Visual: Peta Aliran Ralat

```text
DUA JENIS KEGAGALAN
  Pepijat / invariant rosak ──► panic!        (unwind, Drop, proses berhenti)
  Dijangka / boleh dipulihkan ─► Result<T, E> (nilai biasa; pemanggil putuskan)

SATU RANTAI RALAT MERENTAS LAPISAN
  std::fs::read_to_string  ──► io::Error
          │  impl From<io::Error> for ConfigError  (atau #[from] thiserror)
          ▼
  ConfigError  (library: jenis khusus, pemanggil boleh match)
          │  .context("gagal muat config")         (aplikasi: anyhow::Context)
          ▼
  anyhow::Error  ──► main cetak "{e:#}" atau "{:?}", kemudian exit(1)

OPERATOR ?
  hasil?  ≈  match hasil {
                 Ok(v)  => v,
                 Err(e) => return Err(From::from(e)),
             }
```

## 🚗 Analogi: Lapangan Terbang dan Kaunter Aduan

| Konsep | Analogi | Dalam Rust |
|---|---|---|
| `panic!` | Penggera kebakaran: bangunan dipindahkan, penerbangan dihentikan. Tiada siapa "menyelesaikan" penggera itu | `panic!`, `unwrap()`, `assert!` |
| `Result<T, E>` | Kaunter aduan bagasi: anda terima borang dengan status dan sebab | `Ok(v)` / `Err(e)` |
| `Display` | Mesej yang boleh dibaca penumpang | `impl fmt::Display` |
| `Debug` | Nota teknikal untuk jurutera | `#[derive(Debug)]` |
| `Error::source()` | Nombor rujukan tiket asal yang terlekat pada borang | `fn source() -> Option<&dyn Error>` |
| `?` + `From` | Kaunter menukar borang jabatan lain kepada borang rasmi anda secara automatik | `impl From<E> for MyError` |
| `thiserror` | Borang piawai siap cetak untuk library | `#[derive(Error)]` pada enum |
| `anyhow` | Fail laporan penyiasat lapangan: tambah nota di setiap lapisan | `Context`, `anyhow::Error` |
| `Box<dyn Error>` | Beg serba boleh: simpan apa-apa borang, tetapi label jenis hilang | `Box<dyn Error + Send + Sync>` |

> 🔍 Analogi ini tak sempurna: penggera kebakaran tidak boleh "ditangkap" untuk diteruskan
> seperti biasa. `std::panic::catch_unwind` wujud untuk sempadan tertentu (contohnya FFI),
> **bukan** untuk error handling harian. Ralat yang dijangka patut jadi `Result`.

---

## Peta Pembelajaran

```text
Bab 1   → panic! & Unrecoverable Errors; unwind vs abort
Bab 2–3 → Result, unwrap & expect (rujukan + Brain Teaser #1–#2)
Bab 4   → match, if let, let else dan collect untuk Result
Bab 5   → Operator ? (rujukan + Brain Teaser #3)
Bab 6   → Custom Error Types: Error trait, From, Box<dyn Error>
Bab 7   → thiserror & anyhow
Bab 8   → Error Propagation & Chaining
Bab 9   → Pattern Lanjutan: !, Result dalam struct, retry, validasi
🔬      → Di Bawah Tabir: apa sebenarnya berlaku
🧪      → Dari Salah ke Betul: 5 ralat sebenar
❓      → Apa Jadi Kalau…?
🏗️      → Makmal: Mini Project — File Config Reader (+ 🏆 Cabaran)
✅      → Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan · 📋 Rujukan Pantas
```

---

# BAB 1: panic! & Unrecoverable Errors 💥

## Bila Guna panic!

```text
panic! = "Sesuatu yang tidak patut berlaku, berlaku. Berhenti sekarang!"

Sesuai untuk:
  ✔ Bug dalam program (assertion failure)
  ✔ Keadaan yang "mustahil" secara logik
  ✔ Testing & prototyping (todo!, unimplemented!)
  ✔ Out-of-bounds access (array index salah)

TIDAK sesuai untuk:
  ✘ Input pengguna yang salah (guna Result)
  ✘ Fail tidak wujud (guna Result)
  ✘ Network error (guna Result)
  ✘ Mana-mana error yang boleh dijangka
```

```rust
fn main() {
    // panic! — langsung berhenti
    // panic!("Sesuatu yang sangat salah berlaku!");

    // Index out of bounds → auto panic
    let v = vec![1, 2, 3];
    // let x = v[10]; // ← PANIC: index out of bounds

    // Guna get() untuk elak panic
    match v.get(10) {
        Some(x) => println!("Ada: {}", x),
        None    => println!("Index tiada — OK, tidak panic"),
    }

    // assert! → panic kalau syarat salah
    let x = 5;
    assert!(x > 0, "x mesti positif, dapat {}", x);

    // assert_eq! → panic kalau tidak sama
    assert_eq!(2 + 2, 4, "matematik rosak!");

    // todo! → panic dengan mesej "not yet implemented"
    // todo!("Fungsi ini belum siap");

    // unimplemented! → sama seperti todo! tapi lebih spesifik
    // unimplemented!("Feature ini tidak akan dilaksanakan");

    // unreachable! → panic bila kod yang "mustahil dicapai" dicapai
    let arah = "utara";
    let darjah = match arah {
        "utara"  => 0,
        "timur"  => 90,
        "selatan"=> 180,
        "barat"  => 270,
        _        => unreachable!("Arah tidak dikenali: {}", arah),
    };
    println!("Darjah: {}", darjah);
}
```

Panic sebenar kelihatan begini (output sebenar rustc 1.100.1, edition 2024; ID thread
berbeza setiap larian dan laluan dipendekkan):

```rust,should_panic
fn main() {
    let suhu: i32 = 42;
    assert!(suhu < 40, "suhu {} melebihi had 40", suhu);
}
```

```text
thread 'main' (32872) panicked at src\main.rs:3:5:
suhu 42 melebihi had 40
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

## Stack Unwind vs Abort

```toml
# Cargo.toml — tukar panic behavior
[profile.release]
panic = "abort"  # lebih kecil binary, tiada stack unwind
# panic = "unwind"  # default — boleh tangkap dengan std::panic::catch_unwind
```

| Strategi | Apa berlaku bila panic | `Drop` dijalankan? | `catch_unwind`? |
|---|---|---|---|
| `unwind` (default) | Stack dibongkar balik ke atas, `Drop` setiap nilai hidup dijalankan, proses berhenti | Ya (ketika unwind) | Boleh tangkap |
| `abort` | Proses ditamatkan serta-merta | Tidak (tiada unwind) | Tidak boleh tangkap |

**Panduan:** guna `unwind` (default) melainkan anda benar-benar mahu binari lebih kecil atau
terpaksa `abort` (contohnya dalam sesetengah persekitaran embedded/FFI). Dalam kedua-dua
kes, jangan cuba "handle" ralat yang dijangka dengan panic: pulangkan `Result`.

---

# BAB 2–3: Result, unwrap & expect — Rujukan 🎯

Diterangkan sekali sahaja di tempat lain:

| Topik | Di mana |
|---|---|
| `Result<T, E>`, `Ok`/`Err`, method (`map`, `map_err`, `and_then`…) | [Option & Result › Bahagian B](option_result.md#bahagian-b--resultt-e-) |
| Bila `unwrap()`/`expect()` boleh diterima | [unwrap vs ? › Bab 2](unwrap_vs_question_mark.md#bab-2-unwrap-expect-dan-panic-) |

## 🧠 Brain Teaser #1

Apa output kod ini?

```rust
fn main() {
    let a: Result<i32, &str> = Ok(5);
    let b: Result<i32, &str> = Err("oops");

    let x = a.map(|n| n * 2).unwrap_or(0);
    let y = b.map(|n| n * 2).unwrap_or(0);
    let z = b.map_err(|e| format!("ERR: {}", e)).unwrap_or(-1);

    println!("{} {} {}", x, y, z);
}
```

<details>
<summary>👀 Jawapan</summary>

Output: `10 0 -1`

- `a.map(|n| n*2)` → `Ok(10)`, `.unwrap_or(0)` → `10`
- `b.map(|n| n*2)` → `Err("oops")` (map tidak ubah Err), `.unwrap_or(0)` → `0`
- `b.map_err(...)` → `Err("ERR: oops")` (map_err ubah Err), `.unwrap_or(-1)` → `-1`

**Kunci:** `map()` hanya transform `Ok`, `map_err()` hanya transform `Err`. Kedua-duanya
tidak sentuh yang satu lagi.
</details>

## 🧠 Brain Teaser #2

Mana satu lebih baik dan kenapa?

```rust,ignore
// Pilihan A
fn baca_port(s: &str) -> u16 {
    s.parse().unwrap()
}

// Pilihan B
fn baca_port(s: &str) -> u16 {
    s.parse().expect("Port mesti nombor antara 0-65535")
}

// Pilihan C
fn baca_port(s: &str) -> Result<u16, String> {
    s.parse().map_err(|e| format!("Port tidak sah '{}': {}", s, e))
}
```

<details>
<summary>👀 Jawapan</summary>

**Pilihan C adalah terbaik** untuk production code.

- **A** — paling teruk: panic dengan mesej generik, caller tidak boleh handle
- **B** — lebih baik: mesej jelas bila panic, tapi masih panic!
- **C** — terbaik: return `Result`, caller **boleh pilih** nak handle atau panic

Pilihan C:
- Tidak panic (kecuali caller pilih `.unwrap()`)
- Mesej error yang informatif
- Caller boleh propagate dengan `?`
- Library-friendly (caller yang buat keputusan)

**B adalah OK** bila:
- Code dalaman yang DIJAMIN betul
- Contoh: parse IPv4 hardcoded dalam source
- Contoh: regex compile-time
</details>

---

# BAB 4: match untuk Handle Result 🎯

## match yang Proper

```rust
use std::fs;

fn main() {
    // Basic match
    match fs::read_to_string("config.txt") {
        Ok(kandungan) => {
            println!("Fail dibaca ({} bytes)", kandungan.len());
            proses_kandungan(&kandungan);
        }
        Err(e) => {
            eprintln!("Gagal baca fail: {}", e);
            // Guna nilai default atau terus
        }
    }

    // Match dengan pelbagai kes error
    match "abc".parse::<i32>() {
        Ok(n) => println!("Nombor: {}", n),
        Err(e) => match e.kind() {
            std::num::IntErrorKind::InvalidDigit => {
                println!("Bukan nombor!");
            }
            std::num::IntErrorKind::PosOverflow => {
                println!("Nombor terlalu besar!");
            }
            _ => println!("Parse error: {}", e),
        }
    }

    // Nested match untuk dua Result serentak
    let a: Result<i32, &str> = Ok(10);
    let b: Result<i32, &str> = Ok(20);

    match (a, b) {
        (Ok(x), Ok(y))    => println!("{} + {} = {}", x, y, x + y),
        (Err(e), _)       => println!("a gagal: {}", e),
        (_, Err(e))       => println!("b gagal: {}", e),
    }
}

fn proses_kandungan(s: &str) {
    println!("Proses: {} aksara", s.len());
}
```

---

## if let & while let dengan Result

```rust
fn main() {
    // if let — untuk satu kes yang penting
    let hasil: Result<i32, &str> = Ok(42);

    if let Ok(n) = hasil {
        println!("Berjaya: {}", n);
    }

    // if let dengan else
    let parse_hasil = "abc".parse::<i32>();
    if let Ok(n) = parse_hasil {
        println!("Nombor: {}", n);
    } else {
        println!("Bukan nombor valid");
    }

    // let else — early return pattern (Rust 1.65+)
    fn proses(input: &str) -> Result<String, String> {
        let Ok(n) = input.trim().parse::<i32>() else {
            return Err(format!("'{}' bukan nombor", input));
        };
        Ok(format!("Dua kali ganda: {}", n * 2))
    }

    println!("{:?}", proses("21"));    // Ok("Dua kali ganda: 42")
    println!("{:?}", proses("abc"));   // Err("'abc' bukan nombor")

    // while let untuk drain iterator yang return Result
    let data = vec!["1", "2", "abc", "4"];
    let mut iter = data.iter();
    while let Some(&s) = iter.next() {
        if let Ok(n) = s.parse::<i32>() {
            println!("Parse OK: {}", n);
        } else {
            println!("Skip '{}' — bukan nombor", s);
        }
    }
}
```

---

## Collect Vec\<Result\<T, E\>\> → Result\<Vec\<T\>, E\>

```rust
fn main() {
    // Collect — fail terus bila ada satu Err
    let strings = vec!["1", "2", "3", "4"];
    let nombor: Result<Vec<i32>, _> = strings.iter()
        .map(|s| s.parse::<i32>())
        .collect();
    println!("{:?}", nombor); // Ok([1, 2, 3, 4])

    // Ada satu yang gagal → Err terus
    let strings2 = vec!["1", "abc", "3"];
    let nombor2: Result<Vec<i32>, _> = strings2.iter()
        .map(|s| s.parse::<i32>())
        .collect();
    println!("{:?}", nombor2); // Err(ParseIntError { ... })

    // filter_map — skip error, ambil yang berjaya sahaja
    let strings3 = vec!["1", "abc", "3", "xyz", "5"];
    let nombor3: Vec<i32> = strings3.iter()
        .filter_map(|s| s.parse::<i32>().ok())
        .collect();
    println!("{:?}", nombor3); // [1, 3, 5]

    // partition — pisahkan Ok dan Err
    let (berjaya, gagal): (Vec<_>, Vec<_>) = strings3.iter()
        .map(|s| s.parse::<i32>())
        .partition(Result::is_ok);

    let nilai: Vec<i32> = berjaya.into_iter().map(Result::unwrap).collect();
    let ralat: Vec<_>   = gagal.into_iter().map(Result::unwrap_err).collect();
    println!("OK:  {:?}", nilai); // [1, 3, 5]
    println!("Err: {:?}", ralat); // [parse errors]
}
```

---

# BAB 5: Operator `?` — Rujukan ✨

Cara `?` berfungsi, termasuk dengan `Option` dan dalam `main`:
[Option & Result › B4](option_result.md#b4-operator---cara-idiomatik). Bab 6 di bawah
menunjukkan bahagian yang menjadikan `?` berkuasa untuk jenis ralat sendiri: `impl From`.

## 🧠 Brain Teaser #3

Apakah perbezaan antara dua fungsi ini?

```rust
use std::fs;

// Versi A
fn baca_a(path: &str) -> Result<String, std::io::Error> {
    let isi = fs::read_to_string(path)?;
    Ok(isi.to_uppercase())
}

// Versi B
fn baca_b(path: &str) -> Result<String, std::io::Error> {
    match fs::read_to_string(path) {
        Ok(isi)  => Ok(isi.to_uppercase()),
        Err(e)   => Err(e),
    }
}

fn main() {
    let _ = baca_a("a.txt");
    let _ = baca_b("a.txt");
}
```

<details>
<summary>👀 Jawapan</summary>

**Output yang sama** — kedua-dua fungsi buat perkara yang sama persis!

`?` adalah syntactic sugar untuk `match { Ok(v) => v, Err(e) => return Err(e) }`.

**Versi A lebih baik** kerana:
- Lebih ringkas dan mudah baca
- Kurang boilerplate
- Jelas tunjukkan "happy path"
- Lebih idiomatik Rust

**Tambahan:** `?` juga boleh lakukan konversi error melalui `From` trait, yang versi B tidak
buat secara automatik. Jadi kalau return type berbeza dari error type, `?` lebih berkuasa.
</details>

---

# BAB 6: Custom Error Types 🛠️

## Error Trait

```rust
use std::fmt;
use std::error::Error;

// Implement Error trait untuk custom error
#[derive(Debug)]
enum AppError {
    TidakJumpai(String),
    ParseGagal(String),
    PermissiDitolak(String),
    Rangkaian { kod: u16, mesej: String },
}

// Display — mesej mesra pengguna
impl fmt::Display for AppError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            AppError::TidakJumpai(nama)    =>
                write!(f, "Rekod '{}' tidak ditemui", nama),
            AppError::ParseGagal(input)    =>
                write!(f, "Gagal parse input: '{}'", input),
            AppError::PermissiDitolak(ops) =>
                write!(f, "Permisi ditolak untuk operasi: {}", ops),
            AppError::Rangkaian { kod, mesej } =>
                write!(f, "Ralat rangkaian {}: {}", kod, mesej),
        }
    }
}

// Error trait — standard untuk semua error types
impl Error for AppError {
    // source() — ralat yang menyebabkan ralat ini (optional)
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        None  // tiada underlying error dalam contoh ini
    }
}

fn cari_pengguna(id: u32) -> Result<String, AppError> {
    match id {
        1 => Ok("Ali Ahmad".to_string()),
        2 => Ok("Siti Hawa".to_string()),
        _ => Err(AppError::TidakJumpai(format!("ID {}", id))),
    }
}

fn main() {
    match cari_pengguna(3) {
        Ok(nama) => println!("Jumpa: {}", nama),
        Err(e)   => {
            eprintln!("Error: {}", e);
            eprintln!("Debug: {:?}", e);
        }
    }

    // Guna dalam ? chain
    fn proses() -> Result<(), AppError> {
        let nama = cari_pengguna(1)?;
        println!("Proses pengguna: {}", nama);
        Ok(())
    }

    proses().unwrap();
}
```

Tiga perkara yang `std::error::Error` perlukan:

| Keperluan | Untuk siapa | Contoh |
|---|---|---|
| `Debug` | Pembangun / log teknikal | `#[derive(Debug)]` |
| `Display` | Pengguna / mesej ralat | `impl fmt::Display` |
| `Error` | Kontrak ralat standard; `source()` pilihan | `impl std::error::Error` |

`Error` ialah trait kosong dengan method lalai (`source()` memulangkan `None`, `description`
lapuk); anda boleh override `source()` untuk mendedahkan rantaian punca. `Display` dan
`Debug` ialah **super-trait** `Error`, jadi tanpanya `impl Error` tidak akan lulus semakan
(lihat [Ralat 2](#ralat-2-e0277--ralatfail-tidak-implement-debug)).

---

## From Trait untuk Error Conversion

```rust
use std::fs;
use std::num::ParseIntError;
use std::io;
use std::fmt;

#[derive(Debug)]
enum ConfigError {
    FailTidakWujud(io::Error),
    NilaiBukanNombor(ParseIntError),
    NilaiLuarJulat(i32),
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::FailTidakWujud(e)    => write!(f, "Fail config tidak wujud: {}", e),
            ConfigError::NilaiBukanNombor(e) => write!(f, "Nilai bukan nombor: {}", e),
            ConfigError::NilaiLuarJulat(n)   => write!(f, "Nilai {} luar julat 1-100", n),
        }
    }
}

// Implement From untuk auto-konversi dengan ?
impl From<io::Error> for ConfigError {
    fn from(e: io::Error) -> Self {
        ConfigError::FailTidakWujud(e)
    }
}

impl From<ParseIntError> for ConfigError {
    fn from(e: ParseIntError) -> Self {
        ConfigError::NilaiBukanNombor(e)
    }
}

fn muat_config(path: &str) -> Result<i32, ConfigError> {
    let teks  = fs::read_to_string(path)?;  // io::Error → ConfigError::FailTidakWujud
    let nilai = teks.trim().parse::<i32>()?; // ParseIntError → ConfigError::NilaiBukanNombor

    if nilai < 1 || nilai > 100 {
        return Err(ConfigError::NilaiLuarJulat(nilai));
    }

    Ok(nilai)
}

fn main() {
    match muat_config("config.txt") {
        Ok(n)                              => println!("Config: {}", n),
        Err(ConfigError::FailTidakWujud(e)) => println!("Fail: {}", e),
        Err(ConfigError::NilaiBukanNombor(e)) => println!("Parse: {}", e),
        Err(ConfigError::NilaiLuarJulat(n)) => println!("Julat: {} luar 1-100", n),
    }
}
```

`?` hanya buat **satu** penukaran `From::from` setiap kali; ia tidak merantai beberapa
`From` secara automatik. Jika tiada `From` yang sesuai, guna `map_err` secara eksplisit
(atau tambah `impl From` untuk ralat itu). Lihat
[Option & Result › Ralat 5](option_result.md#ralat-5-e0277---tidak-dapat-menukar-jenis-ralat).

---

## Box\<dyn Error\> — Cara Paling Mudah

```rust
use std::error::Error;

// Box<dyn Error> — boleh simpan APA-APA error!
fn main() -> Result<(), Box<dyn Error>> {
    // io::Error
    let _kandungan = std::fs::read_to_string("test.txt")?;

    // ParseIntError
    let _n: i32 = "42".parse()?;

    // Custom error
    fn custom() -> Result<(), Box<dyn Error>> {
        Err("Ralat custom!".into())  // &str boleh jadi Box<dyn Error>
    }
    custom()?;

    Ok(())
}

// Kebaikan:    Mudah, cepat, terima semua error
// Keburukan:   Caller tidak tahu jenis error spesifik
//              Tidak boleh match pada jenis error
//              Sedikit overhead (heap allocation)
```

`Box<dyn Error>` juga perlu `+ Send + Sync` jika nilai `Result` itu melintasi thread
(contohnya dikembalikan daripada closure `thread::spawn`): lihat
[Ralat 3](#ralat-3-e0277--dyn-stderrorerror-tidak-boleh-dihantar-antara-thread). Untuk
library, jenis enum khusus lebih baik kerana pemanggil boleh `match` setiap sebab.

---

# BAB 7: thiserror & anyhow 📦

## thiserror — Custom Errors Tanpa Boilerplate

```toml
[dependencies]
thiserror = "2"
```

```rust
use thiserror::Error;
use std::io;
use std::num::ParseIntError;

// thiserror — derive macro yang generate Display, Error, From automatik!
#[derive(Debug, Error)]
enum AppError {
    #[error("Fail tidak wujud: {0}")]
    Fail(#[from] io::Error),

    #[error("Nilai bukan nombor: {0}")]
    Parse(#[from] ParseIntError),

    #[error("Pengguna '{nama}' tidak dijumpai")]
    TidakJumpai { nama: String },

    #[error("Nilai {nilai} luar julat [{min}, {max}]")]
    LuarJulat { nilai: i32, min: i32, max: i32 },

    #[error("Ralat tidak dijangka")]
    Lain(#[from] Box<dyn std::error::Error + Send + Sync>),
}

fn proses_fail(path: &str) -> Result<i32, AppError> {
    let teks  = std::fs::read_to_string(path)?;   // auto: io::Error → AppError::Fail
    let nilai = teks.trim().parse::<i32>()?;       // auto: ParseIntError → AppError::Parse

    if nilai < 0 || nilai > 1000 {
        return Err(AppError::LuarJulat { nilai, min: 0, max: 1000 });
    }

    Ok(nilai)
}

fn main() {
    match proses_fail("data.txt") {
        Ok(n)                    => println!("Nilai: {}", n),
        Err(AppError::Fail(e))   => println!("I/O: {}", e),
        Err(AppError::Parse(e))  => println!("Parse: {}", e),
        Err(AppError::LuarJulat { nilai, min, max }) =>
            println!("{} luar julat [{}, {}]", nilai, min, max),
        Err(e) => println!("Lain: {}", e),
    }
}
```

`#[error("...")]` menghasilkan `Display`; `#[from]` menghasilkan `impl From` **dan**
`Error::source()` yang memulangkan ralat dalaman. Nota penting: jika `Display` anda sudah
memasukkan `{0}` dan `source()` juga memulangkan ralat yang sama, pencetak rantaian boleh
mencetaknya dua kali. Pilih satu konvensyen:

- **Context sahaja dalam `Display`**: `#[error("gagal baca fail config")] Config(#[from] io::Error)`
  — `source()` membawa punca; pencetak rantaian mencetaknya sekali.
- **Mesej penuh dalam `Display`**: pulangkan punca yang lebih dalam melalui `source()`
  (atau `None` jika tiada) supaya tidak berulang; `#[error(transparent)]` meminjam kedua-dua
  `Display` dan `source()` daripada ralat dalaman.

---

## anyhow — Error Handling Mudah

```toml
[dependencies]
anyhow = "1"
```

```rust
use anyhow::{Context, Result, bail, ensure, anyhow};

// anyhow::Result = Result<T, anyhow::Error>
// Boleh simpan MANA-MANA error + context!

fn baca_fail(path: &str) -> Result<String> {
    std::fs::read_to_string(path)
        .with_context(|| format!("Gagal baca fail '{}'", path))
}

fn parse_nombor(s: &str) -> Result<i32> {
    s.parse::<i32>()
        .with_context(|| format!("Gagal parse '{}' sebagai integer", s))
}

fn proses(path: &str) -> Result<i32> {
    let kandungan = baca_fail(path)?;
    let nilai     = parse_nombor(kandungan.trim())?;

    // bail! — return Err dengan mesej
    if nilai < 0 {
        bail!("Nilai mesti positif, dapat {}", nilai);
    }

    // ensure! — assertion yang return Err
    ensure!(nilai <= 1000, "Nilai {} terlalu besar (had: 1000)", nilai);

    // anyhow! — buat error inline
    if nilai == 42 {
        return Err(anyhow!("42 adalah nombor larangan!"));
    }

    Ok(nilai * 2)
}

fn main() {
    match proses("nilai.txt") {
        Ok(n)  => println!("Hasil: {}", n),
        Err(e) => {
            println!("Error: {}", e);
            // anyhow simpan chain error — lihat semua
            println!("Punca:\n{:?}", e);
        }
    }
}

// Bila guna apa:
// thiserror → library code (expose error types yang jelas kepada caller)
// anyhow    → application code (tidak perlu caller match error jenis)
```

`context`/`with_context` menambah mesej pada **lapisan semasa** tanpa menghilangkan punca;
`anyhow::Error` menyimpan rantaian itu dan boleh membawa ralat daripada mana-mana crate
(`Send + Sync`). Untuk mencetak rantaian:

- `format!("{e}")` — mesej luar sahaja (konteks terakhir).
- `format!("{e:#}")` — konteks dan punca dalam satu baris, dipisahkan `: `.
- `format!("{e:?}")` — format berbilang baris dengan `Caused by:`.

---

## 🧠 Brain Teaser #4

Bilakah kita patut guna `thiserror` vs `anyhow`?

<details>
<summary>👀 Jawapan</summary>

```text
thiserror — untuk LIBRARY / crate yang akan digunakan orang lain:
  ✔ Caller boleh match error jenis yang spesifik
  ✔ API yang jelas: "fungsi ini boleh gagal dengan X atau Y"
  ✔ Type-safe error handling
  Contoh: library yang mahu pemanggil boleh `match` jenis ralatnya
  (sqlx guna thiserror; banyak crate lain menulis impl Error sendiri)

anyhow — untuk APPLICATION code (binary, main program):
  ✔ Cepat & mudah — tidak perlu define error types
  ✔ Context berguna untuk debugging
  ✔ Boleh campurkan error dari pelbagai library
  Contoh: main.rs, CLI tools, scripts

Panduan ringkas:
  "Adakah caller perlu tahu JENIS error?"
    Ya  → thiserror (atau custom Error enum)
    Tidak → anyhow (atau Box<dyn Error>)
```
</details>

---

# BAB 8: Error Propagation & Chaining 🔗

## Error Context

```rust
use std::fmt;

#[derive(Debug)]
struct ErrorDenganKonteks {
    mesej:  String,
    punca:  Option<Box<dyn std::error::Error + Send + Sync>>,
}

impl ErrorDenganKonteks {
    fn baru(mesej: &str) -> Self {
        ErrorDenganKonteks { mesej: mesej.into(), punca: None }
    }

    fn dengan_punca<E: std::error::Error + Send + Sync + 'static>(
        mesej: &str, punca: E
    ) -> Self {
        ErrorDenganKonteks {
            mesej: mesej.into(),
            punca: Some(Box::new(punca)),
        }
    }
}

impl fmt::Display for ErrorDenganKonteks {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        // Punca TIDAK ditulis di sini: ia dipulangkan oleh source() di bawah.
        // Kalau ditulis di kedua-dua tempat, pencetak rantai ralat (seperti
        // loop di main, atau anyhow) akan mencetaknya dua kali.
        write!(f, "{}", self.mesej)
    }
}

impl std::error::Error for ErrorDenganKonteks {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        self.punca.as_ref().map(|e| e.as_ref() as _)
    }
}

fn main() {
    use std::io;

    fn operasi_dalam() -> Result<(), io::Error> {
        Err(io::Error::new(io::ErrorKind::NotFound, "fail.txt tidak wujud"))
    }

    fn operasi_luar() -> Result<(), ErrorDenganKonteks> {
        operasi_dalam().map_err(|e| {
            ErrorDenganKonteks::dengan_punca("Gagal muat konfigurasi", e)
        })
    }

    match operasi_luar() {
        Ok(())  => println!("OK"),
        Err(e)  => {
            println!("Error: {}", e);
            // Traverse error chain
            let mut punca: &dyn std::error::Error = &e;
            while let Some(p) = punca.source() {
                println!("  Disebabkan: {}", p);
                punca = p;
            }
        }
    }
}
```

**Peraturan `Display` vs `source()`:** pilih satu tempat untuk punca.

- Jika `Display` lapisan luar sudah memasukkan teks punca, `source()` patut pulangkan
  punca yang lebih dalam atau `None` — jika tidak, pencetak rantaian akan mencetak punca
  yang sama dua kali.
- Jika `Display` hanya mesej konteks ("gagal memuat konfigurasi"), `source()` memulangkan
  punca terus; pencetak rantaian seperti `{:#}` atau `{:?}` anyhow akan menyambungkannya.

Contoh pertindihan yang nyata ada dalam **Soalan 4** (Semak Kefahaman) di bawah.

**Corak iterator** (`collect::<Result<Vec<_>, _>>()`, `filter_map`, `partition`,
`sum::<Result<_, _>>()`) diterangkan dalam [Bab 4](#collect-vecresultt-e--resultvect-e)
dan [Option & Result › C2](option_result.md#c2-pattern-idiomatik).

---

# BAB 9: Pattern Lanjutan 🎯

## Never Type (!) dalam Error Handling

```rust
// ! — type untuk "tidak pernah wujud" (tiada nilai langsung)
// Berguna untuk fungsi yang sentiasa panic atau loop selamanya, dan untuk
// Result yang TIDAK MUNGKIN gagal.

fn tidak_pernah_gagal() -> Result<i32, !> {
    Ok(42)  // Err(!) mustahil dibina — jadi ini sentiasa Ok
}
// Nota versi: `!` sebagai jenis generik seperti di atas disahkan compile
// dengan rustc 1.100.1. Rust yang lebih lama memerlukan nightly
// (#![feature(never_type)]); untuk menyokong versi lama, guna
// std::convert::Infallible sebagai ganti `!`.

// Dalam match — ! boleh "jadi apa-apa type"
fn muat_atau_panic(path: &str) -> String {
    std::fs::read_to_string(path).unwrap_or_else(|e| {
        panic!("Fail kritikal tidak wujud: {}", e)
        // panic! return ! yang coerce ke String
    })
}

fn main() {
    println!("{:?}", tidak_pernah_gagal());
    let _ = muat_atau_panic;
}
```

---

## Result dalam Struct Fields

```rust
// Simpan error state dalam struct
struct Sambungan {
    host:   String,
    port:   u16,
    status: Result<(), String>,
}

impl Sambungan {
    fn cuba_sambung(host: &str, port: u16) -> Self {
        let status = if host == "localhost" {
            Ok(())
        } else {
            Err(format!("Tidak dapat sambung ke {}:{}", host, port))
        };

        Sambungan { host: host.into(), port, status }
    }

    fn berjaya(&self) -> bool { self.status.is_ok() }

    fn hantar(&self, mesej: &str) -> Result<(), &str> {
        match &self.status {
            Ok(())   => {
                println!("Hantar '{}' ke {}:{}", mesej, self.host, self.port);
                Ok(())
            }
            Err(e) => Err(e.as_str()),
        }
    }
}

fn main() {
    let s1 = Sambungan::cuba_sambung("localhost", 8080);
    let s2 = Sambungan::cuba_sambung("jauh.server.com", 8080);

    println!("s1 OK? {}", s1.berjaya()); // true
    println!("s2 OK? {}", s2.berjaya()); // false

    match s1.hantar("Hello!") {
        Ok(())  => println!("Berjaya hantar"),
        Err(e)  => println!("Gagal: {}", e),
    }

    match s2.hantar("Hello!") {
        Ok(())  => println!("Berjaya hantar"),
        Err(e)  => println!("Gagal: {}", e),
    }
}
```

---

## Retry Pattern dengan Result

```rust
use std::time::Duration;
use std::thread;

fn cuba_operasi(percubaan: u32) -> Result<String, String> {
    if percubaan < 3 {
        Err(format!("Gagal percubaan #{}", percubaan))
    } else {
        Ok(format!("Berjaya pada percubaan #{}", percubaan))
    }
}

fn dengan_retry<F, T, E>(
    mut fungsi: F,
    maks_cuba: u32,
    tunggu_ms: u64,
) -> Result<T, E>
where
    F:   FnMut(u32) -> Result<T, E>,
    E:   std::fmt::Debug,
{
    let mut cuba = 1;
    loop {
        match fungsi(cuba) {
            Ok(nilai) => {
                println!("✔ Berjaya selepas {} percubaan", cuba);
                return Ok(nilai);
            }
            Err(e) if cuba < maks_cuba => {
                println!("✘ Percubaan {} gagal: {:?} — cuba lagi...", cuba, e);
                thread::sleep(Duration::from_millis(tunggu_ms));
                cuba += 1;
            }
            Err(e) => {
                println!("✘ Semua {} percubaan gagal", maks_cuba);
                return Err(e);
            }
        }
    }
}

fn main() {
    match dengan_retry(cuba_operasi, 5, 100) {
        Ok(hasil)  => println!("Hasil: {}", hasil),
        Err(e)     => println!("Gagal: {:?}", e),
    }
}
```

---

## 🧠 Brain Teaser #5 (Advanced)

Tulis fungsi `validate_pengguna` yang check:
1. Nama tidak boleh kosong
2. Umur antara 18-100
3. Email mesti ada '@'

Return `Result<Pengguna, Vec<String>>` — kumpul SEMUA ralat, bukan berhenti pada yang pertama.

<details>
<summary>👀 Jawapan</summary>

```rust
#[derive(Debug)]
struct Pengguna {
    nama:  String,
    umur:  u8,
    email: String,
}

fn validate_pengguna(
    nama: &str, umur: u8, email: &str
) -> Result<Pengguna, Vec<String>> {
    let mut ralat = Vec::new();

    if nama.trim().is_empty() {
        ralat.push("Nama tidak boleh kosong".to_string());
    }

    if umur < 18 {
        ralat.push(format!("Umur {} terlalu muda (min 18)", umur));
    } else if umur > 100 {
        ralat.push(format!("Umur {} tidak munasabah (max 100)", umur));
    }

    if !email.contains('@') {
        ralat.push(format!("Email '{}' tidak sah (tiada '@')", email));
    }

    if ralat.is_empty() {
        Ok(Pengguna {
            nama:  nama.trim().to_string(),
            umur,
            email: email.to_string(),
        })
    } else {
        Err(ralat)
    }
}

fn main() {
    match validate_pengguna("", 15, "bukan-email") {
        Ok(p)         => println!("Sah: {:?}", p),
        Err(ralat) => {
            println!("Terdapat {} ralat:", ralat.len());
            for r in &ralat {
                println!("  ✘ {}", r);
            }
        }
    }

    match validate_pengguna("Ali", 25, "ali@email.com") {
        Ok(p)     => println!("Sah: {:?}", p),
        Err(r)    => println!("Ralat: {:?}", r),
    }
}
```
</details>

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | `Result` dan `Option` ialah enum biasa; `match` mesti meliputi semua varian |
| **Masa compile** | `Result` bertanda `#[must_use]`; membuangnya tanpa melihat memberi amaran `unused_must_use` |
| **Masa compile** | `x?` dikembangkan kepada `match` yang memulangkan `Err(From::from(e))` awal |
| **Masa compile** | `impl Error` memerlukan `Debug + Display`; `source()` dan method lain ada lalai |
| **Masa runtime** | `Result` dipulangkan sebagai nilai biasa — tiada exception, tiada unwinding tersembunyi |
| **Masa runtime** | `panic!` (strategi `unwind`) membongkar stack, menjalankan `Drop`, kemudian menamatkan proses |
| **Masa runtime** | Dengan `panic = "abort"`, proses ditamatkan serta-merta tanpa unwind; `Drop` tidak dijalankan |
| **Masa runtime** | `Box<dyn Error>` menyimpan ralat melalui pointer; jenis konkrit hilang untuk `match` |

Butiran yang patut anda tahu:

1. **Desugaring `?`.** Anggaran yang berguna:

   ```rust,ignore
   match hasil {
       Ok(v)  => v,
       Err(e) => return Err(From::from(e)),
   }
   ```

   Untuk `Option`, `None => return None`. Kerana `?` memanggil `From::from` sekali, satu
   penukaran sahaja yang diperlukan — bukan rantaian `From` berlapis. `?` juga boleh
   digunakan dalam `main` jika `main` memulangkan `Result<(), E>` (dengan `E: Debug`);
   `std` mencetak ralat dan proses keluar dengan status bukan sifar.

2. **`#[must_use]` bukan hiasan.** `let _ = fs::write(...)` memang menyenyapkan amaran
   `unused_must_use`, tetapi ralat tetap hilang. Jika anda sengaja mengabaikan `Result`,
   tulis komen sebabnya; jika tidak, tangani atau propagasi dengan `?`.

3. **Kontrak `std::error::Error`.** `Error` ialah trait objek selamat (`dyn Error`) dengan
   super-trait `Debug + Display`. `source()` memulangkan punca terus (bukan semua nenek
   moyang); pencetak rantaian mengulang `source()` untuk menelusuri rantai. `backtrace()`
   masih tidak stabil untuk diimplementasi sendiri; guna `std::backtrace` atau anyhow jika
   perlu backtrace.

4. **`From` dan `?`.** `impl From<io::Error> for ConfigError` memberitahu compiler cara
   menukar ralat I/O kepada jenis ralat anda. Tanpanya, `?` gagal dengan E0277 walaupun
   kedua-dua jenis wujud. `map_err` ialah pilihan untuk penukaran ad-hoc yang tidak mahu
   didedahkan sebagai `From`.

5. **`Box<dyn Error>` vs enum konkrit.** `Box<dyn Error>` mudah dan menerima apa-apa ralat
   yang melaksanakan `Error`, tetapi pemanggil tidak boleh `match` varian; mereka perlu
   `downcast_ref`. Ia juga heap allocation. Enum dengan `thiserror` mengekalkan maklumat
   jenis pada masa compile, tetapi menambah satu baris bagi setiap varian/punca.

6. **`Send + Sync` merentas thread.** `dyn std::error::Error` tidak automatik `Send` atau
   `Sync`. Apabila `Result<_, Box<dyn Error>>` menyeberang ke thread lain (contohnya
   dikembalikan daripada closure `thread::spawn`), compiler memerlukan `Box<dyn Error +
   Send + Sync>`. `anyhow::Error` sentiasa `Send + Sync + 'static`.

7. **`Display` vs `Debug`.** `Display` untuk manusia (ayat lengkap, tanpa butiran dalaman
   yang sensitif); `Debug` untuk pembangun (`#[derive(Debug)]` boleh memaparkan rahsia —
   lihat [Configuration Management](config_management.md) jika struct membawa kata laluan).
   Jangan letak punca dalam `Display` **dan** dalam `source()` sekaligus.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output ralat compile di bawah ialah **output sebenar** `cargo check` dengan rustc 1.100.1,
edition 2024, pada Windows. Setiap contoh ialah fail `src\bin\…` dalam projek ujian. Laluan
ke sumber `std`/crate dipendekkan dengan `…`.

Cara membaca:

```text
error[E0277]: ringkasan ralat             ← kod ralat + mesej
 --> src\bin\fail.rs:11:40                ← fail:baris:lajur
   |
10 | fn muat(...) -> Result<..., ConfigError> {
   |                    --------------------- expected ... because of this
11 |     let teks = fs::read_to_string(path)?;
   |                ------------------------^ the trait ... is not implemented
   |                |
   |                this can't be annotated with `?` because ...
```

Garis `---` dan `^^^` menunjuk punca dan tempat ralat. Untuk penerangan: `rustc --explain
E0277`.

## Ralat 1: E0277 — `?` tidak dapat menukar ralat kepada `ConfigError`

```rust,compile_fail,E0277
use std::fs;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    Fail(String),
    Nombor(ParseIntError),
}

fn muat(path: &str) -> Result<i32, ConfigError> {
    let teks = fs::read_to_string(path)?;
    Ok(teks.trim().parse::<i32>().map_err(ConfigError::Nombor)?)
}

fn main() {
    let _ = muat("config.txt");
}
```

```text
error[E0277]: `?` couldn't convert the error to `ConfigError`
  --> src\bin\e_from.rs:11:40
   |
10 | fn muat(path: &str) -> Result<i32, ConfigError> {
   |                        ------------------------ expected `ConfigError` because of this
11 |     let teks = fs::read_to_string(path)?;
   |                ------------------------^ the trait `From<std::io::Error>` is not implemented for `ConfigError`
   |                |
   |                this can't be annotated with `?` because it has type `Result<_, std::io::Error>`
   |
note: `ConfigError` needs to implement `From<std::io::Error>`
  --> src\bin\e_from.rs:5:1
   |
 5 | enum ConfigError {
   | ^^^^^^^^^^^^^^^^
   = note: the question mark operation (`?`) implicitly performs a conversion on the error value using the `From` trait

For more information about this error, try `rustc --explain E0277`.
error: could not compile `eh_scratch` (bin "e_from") due to 1 previous error
```

**Kenapa:** `?` tahu memulangkan `Err`, tetapi tidak tahu menukar `io::Error` kepada
`ConfigError` kerana tiada `impl From<io::Error>`. `ConfigError::Fail(String)` tidak
membantu: `String` bukan `io::Error`.

**Betulkan:** laksanakan `From` untuk ralat yang terlibat, atau tukar secara eksplisit
dengan `map_err`:

```rust
use std::fs;
use std::io;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    Fail(io::Error),
    Nombor(ParseIntError),
}

impl From<io::Error> for ConfigError {
    fn from(e: io::Error) -> Self {
        ConfigError::Fail(e)
    }
}

fn muat(path: &str) -> Result<i32, ConfigError> {
    let teks = fs::read_to_string(path)?;                 // guna From<io::Error>
    Ok(teks.trim().parse::<i32>().map_err(ConfigError::Nombor)?)
}

fn main() {
    match muat("config.txt") {
        Ok(n) => println!("nilai: {n}"),
        Err(e) => println!("ralat: {e:?}"),
    }
}
```

**Prinsip:** setiap `?` yang menukar jenis ralat perlukan `From` (atau `map_err`). Lihat
[From Trait untuk Error Conversion](#from-trait-untuk-error-conversion).

## Ralat 2: E0277 — `RalatFail` tidak implement `Debug`

```rust,compile_fail,E0277
use std::fmt;

struct RalatFail;

impl fmt::Display for RalatFail {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "fail tidak ditemui")
    }
}

impl std::error::Error for RalatFail {}

fn main() {}
```

```text
error[E0277]: `RalatFail` doesn't implement `Debug`
  --> src\bin\e_debug.rs:11:28
   |
11 | impl std::error::Error for RalatFail {}
   |                            ^^^^^^^^^ the trait `Debug` is not implemented for `RalatFail`
   |
note: required by a bound in `std::error::Error`
  --> …\library\core\src\error.rs:59:18
   |
59 | pub trait Error: Debug + Display {
   |                  ^^^^^ required by this bound in `Error`
help: consider annotating `RalatFail` with `#[derive(Debug)]`
   |
 3 + #[derive(Debug)]
 4 | struct RalatFail;
   |

For more information about this error, try `rustc --explain E0277`.
error: could not compile `eh_scratch` (bin "e_debug") due to 1 previous error
```

**Kenapa:** `std::error::Error` mempunyai super-trait `Debug + Display`. Anda sudah tulis
`Display`, tetapi lupa `Debug`.

**Betulkan:** tambah `#[derive(Debug)]` (atau tulis `impl Debug` manual jika ada data
sensitif):

```rust
use std::fmt;

#[derive(Debug)]
struct RalatFail;

impl fmt::Display for RalatFail {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "fail tidak ditemui")
    }
}

impl std::error::Error for RalatFail {}

fn main() {
    println!("{}", RalatFail);
}
```

**Prinsip:** ralat perlukan dua muka: `Display` untuk manusia, `Debug` untuk diagnostik.

## Ralat 3: E0277 — `dyn std::error::Error` tidak boleh dihantar antara thread

```rust,compile_fail,E0277
use std::error::Error;

fn kerja() -> Result<(), Box<dyn Error>> {
    Ok(())
}

fn main() {
    let handle = std::thread::spawn(|| kerja());
    let _ = handle.join();
}
```

```text
error[E0277]: `dyn std::error::Error` cannot be sent between threads safely
   --> src\bin\e_send.rs:8:18
    |
  8 |     let handle = std::thread::spawn(|| kerja());
    |                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ `dyn std::error::Error` cannot be sent between threads safely
    |
    = help: the trait `Send` is not implemented for `dyn std::error::Error`
    = note: required for `std::ptr::Unique<dyn std::error::Error>` to implement `Send`
note: required because it appears within the type `Box<dyn std::error::Error>`
   --> …\library\alloc\src\boxed.rs:243:12
    |
243 | pub struct Box<
    |            ^^^
note: required because it appears within the type `Result<(), Box<dyn std::error::Error>>`
   --> …\library\core\src\result.rs:558:10
    |
558 | pub enum Result<T, E> {
    |          ^^^^^^
note: required by a bound in `spawn`
   --> …\library\std\src\thread\functions.rs:129:8
    |
125 | pub fn spawn<F, T>(f: F) -> JoinHandle<T>
... 
129 |     T: Send + 'static,
    |        ^^^^ required by this bound in `spawn`

For more information about this error, try `rustc --explain E0277`.
error: could not compile `eh_scratch` (bin "e_send") due to 1 previous error
```

**Kenapa:** `thread::spawn` memerlukan nilai yang dikembalikan `T: Send + 'static`.
`Box<dyn Error>` tidak `Send` kerana objek `dyn Error` boleh membungkus ralat yang tidak
selamat dihantar antara thread.

**Betulkan:** tambah `+ Send + Sync` pada objek trait:

```rust
use std::error::Error;

fn kerja() -> Result<(), Box<dyn Error + Send + Sync>> {
    Ok(())
}

fn main() {
    let handle = std::thread::spawn(|| kerja());
    let _ = handle.join();
}
```

Untuk library, lebih baik pulangkan enum ralat sendiri (yang biasanya `Send + Sync` jika
medannya begitu); untuk aplikasi, `anyhow::Result` sudah memenuhi `Send + Sync + 'static`.

## Ralat 4: E0599 — tiada method `context` (trait `anyhow::Context` bukan dalam skop)

```rust,compile_fail,E0599
fn baca() -> anyhow::Result<String> {
    let s = std::fs::read_to_string("config.txt").context("gagal baca config")?;
    Ok(s)
}

fn main() {
    let _ = baca();
}
```

```text
error[E0599]: no method named `context` found for enum `Result<T, E>` in the current scope
   --> src\bin\e_context.rs:2:51
    |
  2 |     let s = std::fs::read_to_string("config.txt").context("gagal baca config")?;
    |                                                   ^^^^^^^
    |
   ::: …\registry\src\…\anyhow-1.0.105\src\lib.rs:618:8
    |
618 |     fn context<C>(self, context: C) -> Result<T, Error>
    |        ------- the method is available for `Result<String, std::io::Error>` here
    |
    = help: items from traits can only be used if the trait is in scope
help: trait `Context` which provides `context` is implemented but not in scope; perhaps you want to import it
    |
  1 + use anyhow::Context;
    |
help: there is a method `with_context` with a similar name
    |
  2 |     let s = std::fs::read_to_string("config.txt").with_context("gagal baca config")?;
    |                                                   +++++

For more information about this error, try `rustc --explain E0599`.
error: could not compile `eh_scratch` (bin "e_context") due to 1 previous error
```

**Kenapa:** `context` bukan method bawaan `Result`; ia datang daripada trait
`anyhow::Context`. Trait mesti di-import. (Cadangan `with_context` hanya menunjukkan nama
serupa; `with_context` menerima closure `|| String`, bukan `&str`.)

**Betulkan:** `use anyhow::Context;` (dan `use anyhow::Result;` untuk alias):

```rust
use anyhow::{Context, Result};

fn baca() -> Result<String> {
    let s = std::fs::read_to_string("config.txt").context("gagal baca config")?;
    Ok(s)
}

fn main() {
    if let Err(e) = baca() {
        println!("{e:#}");
    }
}
```

**Prinsip:** bila compiler kata "items from traits can only be used if the trait is in
scope", import trait itu (`anyhow::Context`, `std::str::FromStr`, dsb.), bukan jenisnya.

## Ralat 5: E0425 — placeholder `{nama}` pada varian tuple

```rust,compile_fail,E0425
use thiserror::Error;

#[derive(Debug, Error)]
enum AppError {
    #[error("Pengguna '{nama}' tidak dijumpai")]
    TidakJumpai(String),
}

fn main() {}
```

```text
error[E0425]: cannot find value `nama` in this scope
 --> src\bin\e_thiserror.rs:5:25
  |
5 |     #[error("Pengguna '{nama}' tidak dijumpai")]
  |                         ^^^^ not found in this scope

For more information about this error, try `rustc --explain E0425`.
error: could not compile `eh_scratch` (bin "e_thiserror") due to 1 previous error
```

**Kenapa:** `thiserror` menjana kod `match` pada varian. Varian tuple `TidakJumpai(String)`
mempunyai medan `0`, bukan `nama`; medan bernama hanya wujud pada varian struct seperti
`TidakJumpai { nama: String }`.

**Betulkan:** pilih salah satu — tukar varian kepada struct (jika mahu `{nama}`) atau guna
`{0}` pada varian tuple:

```rust
use thiserror::Error;

#[derive(Debug, Error)]
enum AppError {
    #[error("Pengguna '{nama}' tidak dijumpai")]
    TidakJumpai { nama: String },
}

fn main() {
    let e = AppError::TidakJumpai { nama: "Ali".into() };
    println!("{e}"); // Pengguna 'Ali' tidak dijumpai
}
```

**Prinsip:** `#[error("...")]` ialah format string yang merekod nama medan seperti `match`
akan buka. Nama mesti wujud dalam varian. Lihat [thiserror](#thiserror--custom-errors-tanpa-boilerplate).

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …`unwrap()` pada input pengguna atau fail config | Input/sistem gagal = program panic dengan mesej generik; tiada pemulihan | Pulangkan `Result`, atau `?` di lapisan atas |
| …tulis `let _ = fs::write(...)` untuk "senyapkan" amaran | Ralat hilang tanpa jejak; `#[must_use]` diam sahaja | Tangani, propagasi dengan `?`, atau log dengan sebab |
| …pulangkan `Result<T, String>` dalam library | Pemanggil terpaksa banding teks untuk bezakan sebab; mesej berubah bila-bila masa | Enum ralat sendiri dengan `thiserror` |
| …`#[error("...: {0}")]` **dan** `#[from]` lalu cetak `{:#}`/chain | Ralat dalaman boleh dicetak dua kali: sekali dalam `Display`, sekali lagi melalui `source()` | `Display` konteks sahaja, atau `#[error(transparent)]`, atau `source()` ke punca lebih dalam |
| …`impl Error` tanpa `#[derive(Debug)]` | Ralat compile E0277 (lihat Ralat 2) | Tambah `Debug` (atau `impl Debug` manual jika ada rahsia) |
| …guna `Box<dyn Error>` dalam `thread::spawn` | E0277: `dyn Error` tidak `Send` | `Box<dyn Error + Send + Sync>` atau `anyhow::Result` |
| …balut semuanya dengan `catch_unwind` sebagai "error handling" | Hanya menangkap panic unwind; tidak berfungsi dengan `panic = "abort"`, dan panic bukan kontrak ralat | Pulangkan `Result`; simpan `catch_unwind` untuk sempadan FFI/thread tertentu |
| …letak `anyhow::Result` dalam API library awam | Pemanggil bergantung pada anyhow dan kehilangan varian yang boleh di-`match` | `thiserror` enum dalam library; `anyhow` dalam `main`/aplikasi |
| …aktifkan `panic = "abort"` untuk binari kecil | `Drop` tidak dijalankan semasa panic; `catch_unwind` tidak boleh tangkap | Pastikan sumber daya penting diurus sebelum panic, atau kekalkan `unwind` |
| …abaikan semua ralat semasa validasi borang dengan `?` | Pengguna hanya nampak ralat pertama, kemudian perlu cuba berkali-kali | Kumpul `Vec<String>`/`Vec<FieldError>` seperti Brain Teaser #5 |

---

# 🏗️ Makmal: Mini Project — File Config Reader

> 🎯 **Objektif:** bina pemuat config `KEY = VALUE` daripada teks/fail dengan enum ralat
> sendiri (`Display`, `Error`, `source`), `impl From<io::Error>` untuk `?`, dan ujian unit.
> Hanya `std`; tiada crate.

**Kontrak:**

| Bahagian | Peraturan |
|---|---|
| Format | Baris `# ...` dan baris kosong diabaikan. Baris lain mesti `kunci = nilai` (pisah pada `=` pertama), ruang di hujung dibuang. Kunci tidak boleh kosong; nilai boleh kosong |
| Komen/format rosak | Tiada `=` atau kunci kosong → `ConfigError::FormatTidakSah { baris, kandungan }` dengan `baris` bermula 1 |
| Fail tiada | `ConfigError::FailTidakWujud { path }` bila `fs::read_to_string` memberi `ErrorKind::NotFound` |
| Ralat I/O lain | `ConfigError::IoError(io::Error)` melalui `From<io::Error>` |
| `Error::source()` | Untuk `IoError(e)`, pulangkan `e.source()` (bukan `Some(e)`) kerana `Display` sudah mencetak `e`; varian lain `None` |
| `dapatkan(kunci)` | `&str` atau `KunciTidakWujud(String)` |
| `dapatkan_u16(kunci)` | `u16` (0–65535) atau `NilaiTidakSah { kunci, nilai, jangka: "nombor 0-65535" }` |
| `dapatkan_bool(kunci)` | `true`/`yes`/`1` atau `false`/`no`/`0` (tanpa kes); lain → `NilaiTidakSah { ..., jangka: "true/false/yes/no/1/0" }` |

**Kod permulaan.** Kod ini compile (dengan amaran `dead_code`), tetapi akan panic apabila
dijalankan sehingga setiap `todo!()` diganti.

```rust
use std::collections::HashMap;
use std::fmt;
use std::fs;
use std::io;

#[derive(Debug)]
enum ConfigError {
    FailTidakWujud { path: String },
    FormatTidakSah { baris: usize, kandungan: String },
    NilaiTidakSah { kunci: String, nilai: String, jangka: String },
    KunciTidakWujud(String),
    IoError(io::Error),
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::FailTidakWujud { path } => {
                write!(f, "Fail config '{}' tidak wujud", path)
            }
            ConfigError::FormatTidakSah { baris, kandungan } => {
                write!(f, "Format tidak sah pada baris {}: '{}'", baris, kandungan)
            }
            ConfigError::NilaiTidakSah { kunci, nilai, jangka } => {
                write!(
                    f,
                    "Nilai tidak sah untuk '{}': '{}' (jangka: {})",
                    kunci, nilai, jangka
                )
            }
            ConfigError::KunciTidakWujud(kunci) => {
                write!(f, "Kunci '{}' tidak ditemui dalam config", kunci)
            }
            ConfigError::IoError(e) => write!(f, "Ralat I/O: {}", e),
        }
    }
}

impl std::error::Error for ConfigError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        // Tugasan 1: untuk IoError, pulangkan punca di bawah ralat io itu
        let _ = self;
        todo!()
    }
}

impl From<io::Error> for ConfigError {
    fn from(e: io::Error) -> Self {
        // Tugasan 2: tukar io::Error kepada ConfigError::IoError
        let _ = e;
        todo!()
    }
}

#[derive(Debug)]
struct ConfigReader {
    data: HashMap<String, String>,
}

impl ConfigReader {
    fn dari_fail(path: &str) -> Result<Self, ConfigError> {
        // Tugasan 3: baca fail; NotFound -> FailTidakWujud, ralat lain -> IoError
        let _ = fs::read_to_string(path);
        todo!()
    }

    fn dari_teks(teks: &str) -> Result<Self, ConfigError> {
        // Tugasan 4: parse baris KEY = VALUE; langkau baris kosong dan komen
        let _ = teks;
        todo!()
    }

    fn dapatkan(&self, kunci: &str) -> Result<&str, ConfigError> {
        // Tugasan 5: pulangkan nilai, atau KunciTidakWujud
        let _ = kunci;
        todo!()
    }

    fn dapatkan_u16(&self, kunci: &str) -> Result<u16, ConfigError> {
        // Tugasan 5: parse sebagai u16, atau NilaiTidakSah dengan jangka
        let _ = kunci;
        todo!()
    }

    fn dapatkan_bool(&self, kunci: &str) -> Result<bool, ConfigError> {
        // Tugasan 5: true/yes/1 -> true; false/no/0 -> false (tanpa kes)
        let _ = kunci;
        todo!()
    }

    fn dapatkan_atau(&self, kunci: &str, lalai: &str) -> String {
        self.dapatkan(kunci).unwrap_or(lalai).to_string()
    }

    fn dapatkan_u16_atau(&self, kunci: &str, lalai: u16) -> u16 {
        self.dapatkan_u16(kunci).unwrap_or(lalai)
    }

    fn dapatkan_bool_atau(&self, kunci: &str, lalai: bool) -> bool {
        self.dapatkan_bool(kunci).unwrap_or(lalai)
    }

    fn papar(&self) {
        println!("Config ({} entri):", self.data.len());
        let mut kunci: Vec<&String> = self.data.keys().collect();
        kunci.sort();
        for k in kunci {
            println!("  {:<25} = {}", k, self.data[k]);
        }
    }
}

fn main() {
    let config_teks = r#"
## Konfigurasi Portal API
## ======================

app_nama    = Portal API
app_versi   = 2.1.0
app_port    = 8080
app_debug   = false
app_workers = 4

## Database
db_host     = localhost
db_port     = 5432
db_nama     = portal_production
db_ssl      = true
db_timeout  = 30

## Cache
cache_aktif = true
cache_ttl   = 300

## Baris yang akan menyebabkan error (disabled dengan #):
## port_salah = 99999
## bool_salah = maybe
    "#;

    println!("=== Muat Konfigurasi ===\n");

    let config = match ConfigReader::dari_teks(config_teks) {
        Ok(c) => {
            println!("✔ Config berjaya dimuatkan\n");
            c
        }
        Err(e) => {
            eprintln!("✘ Gagal muat config: {}", e);
            std::process::exit(1);
        }
    };

    config.papar();

    println!("\n=== Akses Nilai ===\n");

    match config.dapatkan("app_nama") {
        Ok(nama) => println!("✔ Nama App:  {}", nama),
        Err(e) => println!("✘ Error: {}", e),
    }
    match config.dapatkan_u16("app_port") {
        Ok(port) => println!("✔ Port:      {}", port),
        Err(e) => println!("✘ Error: {}", e),
    }
    match config.dapatkan_bool("app_debug") {
        Ok(debug) => println!("✔ Debug:     {}", debug),
        Err(e) => println!("✘ Error: {}", e),
    }
    match config.dapatkan("kunci_tiada") {
        Ok(v) => println!("✔ Jumpa: {}", v),
        Err(e) => println!("✘ {}", e),
    }

    println!("\n=== Nilai Dengan Default ===\n");

    println!("Host DB:   {}", config.dapatkan_atau("db_host", "localhost"));
    println!("Port DB:   {}", config.dapatkan_u16_atau("db_port", 5432));
    println!("Debug:     {}", config.dapatkan_bool_atau("debug_tiada", true));
    println!("Kunci X:   {}", config.dapatkan_atau("kunci_tidak_ada", "nilai_lalai"));

    println!("\n=== Fail Tiada ===\n");

    match ConfigReader::dari_fail("tiada.conf") {
        Ok(_) => println!("OK (tidak dijangka)"),
        Err(e) => println!("✔ Error dijangka: {}", e),
    }

    println!("\n=== Test Error Cases ===\n");

    let config_rosak = "baris_tanpa_equal_sign";
    match ConfigReader::dari_teks(config_rosak) {
        Ok(_) => println!("OK (tidak dijangka)"),
        Err(e) => println!("✔ Error dijangka: {}", e),
    }

    let config_nilai_salah = "port = abc_bukan_nombor";
    match ConfigReader::dari_teks(config_nilai_salah) {
        Ok(c) => match c.dapatkan_u16("port") {
            Ok(p) => println!("Port: {}", p),
            Err(e) => println!("✔ Error dijangka: {}", e),
        },
        Err(e) => println!("✔ Error: {}", e),
    }

    println!("\n=== Selesai ===");
}
```

**Tugasan:**

1. `Error::source`: untuk `ConfigError::IoError(e)`, pulangkan `e.source()`; varian lain
   `None`. Kenapa bukan `Some(e)`?
2. `From<io::Error>`: pulangkan `ConfigError::IoError(e)`.
3. `dari_fail`: baca fail dengan `fs::read_to_string(path)`. `ErrorKind::NotFound` →
   `FailTidakWujud { path }`; ralat lain → `Err(e.into())`; jika berjaya, panggil
   `Self::dari_teks(&kandungan)`.
4. `dari_teks`: langkau baris kosong/`#`, pisah pada `=` pertama, trim kunci dan nilai,
   simpan dalam `HashMap`, dan pulangkan `FormatTidakSah` dengan nombor baris 1-based jika
   format rosak.
5. `dapatkan`, `dapatkan_u16`, `dapatkan_bool`: guna `?` untuk propagasi; `ok_or_else` dan
   `map_err` untuk menukar `Option`/`ParseIntError` kepada `ConfigError`.
6. Tulis ujian dalam `#[cfg(test)] mod tests` untuk: parse asas, komen/baris kosong, kunci
   tiada, format rosak (nombor baris), `u16` tidak sah, bool tanpa kes, fail tiada.

**Output yang dijangka** (output sebenar penyelesaian; sama setiap larian):

```text
=== Muat Konfigurasi ===

✔ Config berjaya dimuatkan

Config (12 entri):
  app_debug                 = false
  app_nama                  = Portal API
  app_port                  = 8080
  app_versi                 = 2.1.0
  app_workers               = 4
  cache_aktif               = true
  cache_ttl                 = 300
  db_host                   = localhost
  db_nama                   = portal_production
  db_port                   = 5432
  db_ssl                    = true
  db_timeout                = 30

=== Akses Nilai ===

✔ Nama App:  Portal API
✔ Port:      8080
✔ Debug:     false
✘ Kunci 'kunci_tiada' tidak ditemui dalam config

=== Nilai Dengan Default ===

Host DB:   localhost
Port DB:   5432
Debug:     true
Kunci X:   nilai_lalai

=== Fail Tiada ===

✔ Error dijangka: Fail config 'tiada.conf' tidak wujud

=== Test Error Cases ===

✔ Error dijangka: Format tidak sah pada baris 1: 'baris_tanpa_equal_sign'
✔ Error dijangka: Nilai tidak sah untuk 'port': 'abc_bukan_nombor' (jangka: nombor 0-65535)

=== Selesai ===
```

<details>
<summary>💡 Petunjuk 1 — source() dan From</summary>

`ConfigError::IoError(e) => e.source(), _ => None` — `Display` sudah menulis
`"Ralat I/O: {e}"`, jadi `source()` pulangkan punca di bawah `e` supaya pencetak rantai
tidak mencetak `e` dua kali. `From::from` cukup satu baris: `ConfigError::IoError(e)`.
</details>

<details>
<summary>💡 Petunjuk 2 — dari_fail dan dari_teks</summary>

```rust,ignore
let kandungan = match fs::read_to_string(path) {
    Ok(k) => k,
    Err(e) if e.kind() == io::ErrorKind::NotFound => {
        return Err(ConfigError::FailTidakWujud { path: path.to_string() });
    }
    Err(e) => return Err(e.into()),
};
Self::dari_teks(&kandungan)
```

Jangan guna `Path::new(path).exists()`: ia mempunyai race condition (fail boleh hilang
selepas semakan) dan memulangkan `false` juga untuk ralat kebenaran. Baca terus dan periksa
`e.kind()`.

Dalam `dari_teks`, `for (no_baris, baris) in teks.lines().enumerate()` memberi nombor
bermula 0; tambah 1 untuk mesej. `baris.splitn(2, '=')` memisahkan `kunci` dan `nilai`
tanpa memecahkan nilai yang mengandungi `=`.
</details>

<details>
<summary>💡 Petunjuk 3 — dapatkan_* dan ujian</summary>

```rust,ignore
fn dapatkan(&self, kunci: &str) -> Result<&str, ConfigError> {
    self.data.get(kunci).map(String::as_str)
        .ok_or_else(|| ConfigError::KunciTidakWujud(kunci.to_string()))
}

fn dapatkan_u16(&self, kunci: &str) -> Result<u16, ConfigError> {
    let nilai = self.dapatkan(kunci)?;
    nilai.parse::<u16>().map_err(|_| ConfigError::NilaiTidakSah {
        kunci: kunci.to_string(),
        nilai: nilai.to_string(),
        jangka: "nombor 0-65535".to_string(),
    })
}
```

Dalam ujian, `assert!(matches!(hasil, Err(ConfigError::FormatTidakSah { baris: 2, .. })))`
mengelak perlu `Display`/`PartialEq`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::collections::HashMap;
use std::fmt;
use std::fs;
use std::io;

#[derive(Debug)]
enum ConfigError {
    FailTidakWujud { path: String },
    FormatTidakSah { baris: usize, kandungan: String },
    NilaiTidakSah { kunci: String, nilai: String, jangka: String },
    KunciTidakWujud(String),
    IoError(io::Error),
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::FailTidakWujud { path } => {
                write!(f, "Fail config '{}' tidak wujud", path)
            }
            ConfigError::FormatTidakSah { baris, kandungan } => {
                write!(f, "Format tidak sah pada baris {}: '{}'", baris, kandungan)
            }
            ConfigError::NilaiTidakSah { kunci, nilai, jangka } => {
                write!(
                    f,
                    "Nilai tidak sah untuk '{}': '{}' (jangka: {})",
                    kunci, nilai, jangka
                )
            }
            ConfigError::KunciTidakWujud(kunci) => {
                write!(f, "Kunci '{}' tidak ditemui dalam config", kunci)
            }
            ConfigError::IoError(e) => write!(f, "Ralat I/O: {}", e),
        }
    }
}

impl std::error::Error for ConfigError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            // Display sudah mencetak `e`, jadi pulangkan punca `e` sendiri
            // supaya rantai ralat tidak mencetaknya dua kali.
            ConfigError::IoError(e) => e.source(),
            _ => None,
        }
    }
}

impl From<io::Error> for ConfigError {
    fn from(e: io::Error) -> Self {
        ConfigError::IoError(e)
    }
}

#[derive(Debug)]
struct ConfigReader {
    data: HashMap<String, String>,
}

impl ConfigReader {
    fn dari_fail(path: &str) -> Result<Self, ConfigError> {
        let kandungan = match fs::read_to_string(path) {
            Ok(k) => k,
            Err(e) if e.kind() == io::ErrorKind::NotFound => {
                return Err(ConfigError::FailTidakWujud { path: path.to_string() });
            }
            Err(e) => return Err(e.into()),
        };
        Self::dari_teks(&kandungan)
    }

    fn dari_teks(teks: &str) -> Result<Self, ConfigError> {
        let mut data = HashMap::new();

        for (no_baris, baris) in teks.lines().enumerate() {
            let baris = baris.trim();

            // Skip baris kosong dan komen
            if baris.is_empty() || baris.starts_with('#') {
                continue;
            }

            // Parse KEY = VALUE
            let mut bahagian = baris.splitn(2, '=');
            let kunci = match bahagian.next() {
                Some(k) if !k.trim().is_empty() => k.trim().to_string(),
                _ => {
                    return Err(ConfigError::FormatTidakSah {
                        baris: no_baris + 1,
                        kandungan: baris.to_string(),
                    });
                }
            };

            let nilai = match bahagian.next() {
                Some(v) => v.trim().to_string(),
                None => {
                    return Err(ConfigError::FormatTidakSah {
                        baris: no_baris + 1,
                        kandungan: baris.to_string(),
                    });
                }
            };

            data.insert(kunci, nilai);
        }

        Ok(ConfigReader { data })
    }

    fn dapatkan(&self, kunci: &str) -> Result<&str, ConfigError> {
        self.data
            .get(kunci)
            .map(String::as_str)
            .ok_or_else(|| ConfigError::KunciTidakWujud(kunci.to_string()))
    }

    fn dapatkan_u16(&self, kunci: &str) -> Result<u16, ConfigError> {
        let nilai = self.dapatkan(kunci)?;
        nilai.parse::<u16>().map_err(|_| ConfigError::NilaiTidakSah {
            kunci: kunci.to_string(),
            nilai: nilai.to_string(),
            jangka: "nombor 0-65535".to_string(),
        })
    }

    fn dapatkan_bool(&self, kunci: &str) -> Result<bool, ConfigError> {
        let nilai = self.dapatkan(kunci)?;
        match nilai.to_lowercase().as_str() {
            "true" | "yes" | "1" => Ok(true),
            "false" | "no" | "0" => Ok(false),
            _ => Err(ConfigError::NilaiTidakSah {
                kunci: kunci.to_string(),
                nilai: nilai.to_string(),
                jangka: "true/false/yes/no/1/0".to_string(),
            }),
        }
    }

    fn dapatkan_atau(&self, kunci: &str, lalai: &str) -> String {
        self.dapatkan(kunci).unwrap_or(lalai).to_string()
    }

    fn dapatkan_u16_atau(&self, kunci: &str, lalai: u16) -> u16 {
        self.dapatkan_u16(kunci).unwrap_or(lalai)
    }

    fn dapatkan_bool_atau(&self, kunci: &str, lalai: bool) -> bool {
        self.dapatkan_bool(kunci).unwrap_or(lalai)
    }

    fn papar(&self) {
        println!("Config ({} entri):", self.data.len());
        let mut kunci: Vec<&String> = self.data.keys().collect();
        kunci.sort();
        for k in kunci {
            println!("  {:<25} = {}", k, self.data[k]);
        }
    }
}

fn main() {
    let config_teks = r#"
## Konfigurasi Portal API
## ======================

app_nama    = Portal API
app_versi   = 2.1.0
app_port    = 8080
app_debug   = false
app_workers = 4

## Database
db_host     = localhost
db_port     = 5432
db_nama     = portal_production
db_ssl      = true
db_timeout  = 30

## Cache
cache_aktif = true
cache_ttl   = 300

## Baris yang akan menyebabkan error (disabled dengan #):
## port_salah = 99999
## bool_salah = maybe
    "#;

    println!("=== Muat Konfigurasi ===\n");

    let config = match ConfigReader::dari_teks(config_teks) {
        Ok(c) => {
            println!("✔ Config berjaya dimuatkan\n");
            c
        }
        Err(e) => {
            eprintln!("✘ Gagal muat config: {}", e);
            std::process::exit(1);
        }
    };

    config.papar();

    println!("\n=== Akses Nilai ===\n");

    match config.dapatkan("app_nama") {
        Ok(nama) => println!("✔ Nama App:  {}", nama),
        Err(e) => println!("✘ Error: {}", e),
    }
    match config.dapatkan_u16("app_port") {
        Ok(port) => println!("✔ Port:      {}", port),
        Err(e) => println!("✘ Error: {}", e),
    }
    match config.dapatkan_bool("app_debug") {
        Ok(debug) => println!("✔ Debug:     {}", debug),
        Err(e) => println!("✘ Error: {}", e),
    }
    match config.dapatkan("kunci_tiada") {
        Ok(v) => println!("✔ Jumpa: {}", v),
        Err(e) => println!("✘ {}", e),
    }

    println!("\n=== Nilai Dengan Default ===\n");

    println!("Host DB:   {}", config.dapatkan_atau("db_host", "localhost"));
    println!("Port DB:   {}", config.dapatkan_u16_atau("db_port", 5432));
    println!("Debug:     {}", config.dapatkan_bool_atau("debug_tiada", true));
    println!("Kunci X:   {}", config.dapatkan_atau("kunci_tidak_ada", "nilai_lalai"));

    println!("\n=== Fail Tiada ===\n");

    match ConfigReader::dari_fail("tiada.conf") {
        Ok(_) => println!("OK (tidak dijangka)"),
        Err(e) => println!("✔ Error dijangka: {}", e),
    }

    println!("\n=== Test Error Cases ===\n");

    let config_rosak = "baris_tanpa_equal_sign";
    match ConfigReader::dari_teks(config_rosak) {
        Ok(_) => println!("OK (tidak dijangka)"),
        Err(e) => println!("✔ Error dijangka: {}", e),
    }

    let config_nilai_salah = "port = abc_bukan_nombor";
    match ConfigReader::dari_teks(config_nilai_salah) {
        Ok(c) => match c.dapatkan_u16("port") {
            Ok(p) => println!("Port: {}", p),
            Err(e) => println!("✔ Error dijangka: {}", e),
        },
        Err(e) => println!("✔ Error: {}", e),
    }

    println!("\n=== Selesai ===");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parse_asas() {
        let c = ConfigReader::dari_teks("nama = Ali\numur = 42\n").unwrap();
        assert_eq!(c.dapatkan("nama").unwrap(), "Ali");
        assert_eq!(c.dapatkan_u16("umur").unwrap(), 42);
    }

    #[test]
    fn baris_kosong_dan_komen_diabaikan() {
        let c = ConfigReader::dari_teks("\n# komen\n  a = 1  \n\n").unwrap();
        assert_eq!(c.dapatkan("a").unwrap(), "1");
        assert_eq!(c.data.len(), 1);
    }

    #[test]
    fn kunci_tiada() {
        let c = ConfigReader::dari_teks("a = 1").unwrap();
        assert!(
            matches!(c.dapatkan("b"), Err(ConfigError::KunciTidakWujud(k)) if k == "b")
        );
    }

    #[test]
    fn format_rosak_ada_nombor_baris() {
        let e = ConfigReader::dari_teks("a = 1\nbaris_rosak\n").unwrap_err();
        assert!(matches!(e, ConfigError::FormatTidakSah { baris: 2, .. }));
    }

    #[test]
    fn u16_tidak_sah() {
        let c = ConfigReader::dari_teks("port = abc").unwrap();
        assert!(matches!(c.dapatkan_u16("port"), Err(ConfigError::NilaiTidakSah { .. })));
    }

    #[test]
    fn bool_kes_insensitif() {
        let c = ConfigReader::dari_teks("a = YES\nb = 0\n").unwrap();
        assert!(c.dapatkan_bool("a").unwrap());
        assert!(!c.dapatkan_bool("b").unwrap());
    }

    #[test]
    fn fail_tidak_wujud() {
        let e = ConfigReader::dari_fail("fail_yang_tidak_wujud_12345.conf").unwrap_err();
        assert!(matches!(e, ConfigError::FailTidakWujud { .. }));
    }
}
```

</details>

`cargo test` menghasilkan `test result: ok. 7 passed; 0 failed; 0 ignored`.

**Kenapa begini:**

- **`dari_teks` berasingan daripada `dari_fail`.** Parsing diuji tanpa fail sementara; I/O
  hanya lapisan nipis di atasnya. `dari_fail` memeriksa `ErrorKind::NotFound` dahulu untuk
  mesej khusus, kemudian menukar ralat I/O lain dengan `.into()` melalui `From<io::Error>`.
- **`source()` pulangkan `e.source()` untuk `IoError`.** `Display` sudah menulis
  `"Ralat I/O: {e}"`; jika `source()` memulangkan `Some(e)`, pencetak rantai mencetak
  `e` sekali lagi. Varian lain tiada punca dalam, jadi `None`.
- **`NilaiTidakSah` membawa `kunci`, `nilai` dan `jangka`.** Mesej boleh dibaca pengguna dan
  boleh ditentukan oleh ujian tanpa bergantung pada `Display` sahaja.
- **`#[derive(Debug)]` pada `ConfigReader`.** Diperlukan oleh `.unwrap_err()` dalam ujian.
  Struct ini tiada rahsia; jika kemudiannya menyimpan kata laluan, tulis `Debug` manual
  (lihat [Configuration Management](config_management.md)).
- **Tujuh ujian** mengunci peraturan: parse, komen/baris kosong, kunci tiada, baris rosak
  dengan nombor baris, `u16` tidak sah, bool tanpa kes dan fail tiada.

## 🏆 Cabaran

1. **Konvensyen rantai.** Tukar `Display` untuk `IoError` menjadi `"gagal membaca fail
   config"` (tanpa `{e}`) dan `source()` pulangkan `Some(e)`. Cetak rantaian dengan loop
   `source()` dan bandingkan dengan output asal.
2. **`thiserror`.** Gantikan `Display`, `Error` dan `From` manual dengan
   `#[derive(Debug, thiserror::Error)]`, `#[error("...")]` dan `#[from]`. Bandingkan
   bilangan baris dan pastikan ketujuh-tujuh ujian masih lulus.
3. **Kunci berulang.** Putuskan tingkah laku: "yang terakhir menang" atau pulangkan
   `ConfigError::KunciBerulang { kunci, baris }`. Tulis ujian untuk pilihan anda.
4. **Nilai berpetikan dan komen inline.** Sokong `app_nama = "Portal API"` dan komen `#`
   di hujung baris (tetapi hanya bila `#` di luar petikan). Tambah ujian kes tepi.
5. **Helper generik.** Tulis `fn dapatkan_jenis<T: FromStr>(&self, kunci: &str) -> Result<T, ConfigError>`
   dan gunakan untuk `u16`, `u32` dan `bool` tanpa menduplikasi `map_err`.
6. **`anyhow` dalam `main`.** Gantikan `match` dalam `main` dengan `?` dan tambah
   `.context(...)` pada setiap panggilan; cetak rantaian dengan `{:#}` dan `{:?}`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
// Display
ConfigError::IoError(_) => write!(f, "gagal membaca fail config"),

// source
ConfigError::IoError(e) => Some(e),
```

```rust,ignore
fn cetak_rantaian(e: &dyn std::error::Error) {
    println!("{e}");
    let mut semasa = e;
    while let Some(punca) = semasa.source() {
        println!("  disebabkan: {punca}");
        semasa = punca;
    }
}
```

Untuk mencubanya, anda memerlukan ralat yang **bukan** `NotFound`. Tulis `fs::write("rosak.conf", b"\xff\xfe").unwrap()`, kemudian `dari_fail("rosak.conf")`: fail itu ada, tetapi bukan UTF-8.

```text
Asal:  Ralat I/O: stream did not contain valid UTF-8

Baru:  gagal membaca fail config
         disebabkan: stream did not contain valid UTF-8
```

Maklumatnya sama, tetapi setiap lapisan kini satu baris. Jika anda mengubah `source()` sahaja dan membiarkan `{e}` dalam `Display`, punca itu dicetak dua kali.

Harganya: `println!("{e}")` sahaja kini kehilangan punca. Setiap tempat yang mencetak ralat ini, termasuk `main` dalam makmal, mesti mencetak rantaiannya. Pilih konvensyen ini jika anda menggunakan `anyhow` atau pencetak seperti di atas.

</details>

<details><summary>Jawapan 2</summary>

`cargo add thiserror`, kemudian ganti enum dan ketiga-tiga `impl` itu. Ini menggunakan konvensyen jawapan 1:

```rust,ignore
#[derive(Debug, thiserror::Error)]
enum ConfigError {
    #[error("Fail config '{path}' tidak wujud")]
    FailTidakWujud { path: String },
    #[error("Format tidak sah pada baris {baris}: '{kandungan}'")]
    FormatTidakSah { baris: usize, kandungan: String },
    #[error("Nilai tidak sah untuk '{kunci}': '{nilai}' (jangka: {jangka})")]
    NilaiTidakSah { kunci: String, nilai: String, jangka: String },
    #[error("Kunci '{0}' tidak ditemui dalam config")]
    KunciTidakWujud(String),
    #[error("gagal membaca fail config")]
    IoError(#[from] io::Error),
}
```

49 baris menjadi 13, dan ketujuh-tujuh ujian lulus tanpa perubahan. `use std::fmt` boleh dibuang.

`#[from]` menghasilkan `From` **dan** `source()` yang memulangkan `Some(e)`. Jadi jangan tulis `"Ralat I/O: {0}"` di sini: punca akan dicetak dua kali oleh pencetak rantaian. Versi manual boleh memulangkan `e.source()`; `#[from]` tidak.

</details>

<details><summary>Jawapan 3</summary>

Pulangkan ralat. Dengan "yang terakhir menang", seseorang boleh membetulkan `db_host` di baris 5, sedangkan baris 80 yang digunakan. Tiada mesej, dan tetapan itu "tidak berkesan". TOML juga menolak kunci berulang.

```rust,ignore
    KunciBerulang { kunci: String, baris: usize },
```

```rust,ignore
// Display
ConfigError::KunciBerulang { kunci, baris } => {
    write!(f, "Kunci '{kunci}' berulang pada baris {baris}")
}
```

Dalam `dari_teks`, ganti `data.insert(kunci, nilai);`:

```rust,ignore
            if data.insert(kunci.clone(), nilai).is_some() {
                return Err(ConfigError::KunciBerulang { kunci, baris: no_baris + 1 });
            }
```

```rust,ignore
    #[test]
    fn kunci_berulang_ditolak() {
        let e = ConfigReader::dari_teks("a = 1\nb = 2\na = 3").unwrap_err();
        assert!(matches!(e, ConfigError::KunciBerulang { kunci, baris: 3 } if kunci == "a"));
    }
```

`HashMap::insert` memulangkan nilai lama, jadi satu panggilan sudah menyemak dan menyimpan. "Yang terakhir menang" sesuai apabila tetapan datang daripada **lapisan** yang berlainan, seperti fail kemudian environment. Dalam satu fail, ia hampir selalu satu kesilapan.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
/// Nilai selepas `=`: `"…"` atau teks biasa, dengan komen `#` di hujung (jika ada).
/// None: petikan tidak ditutup, atau ada teks lain selepas petikan.
fn bersih(mentah: &str) -> Option<&str> {
    let mentah = mentah.trim();
    let Some(isi) = mentah.strip_prefix('"') else {
        return Some(mentah.split_once('#').map_or(mentah, |(nilai, _)| nilai.trim_end()));
    };
    let (nilai, baki) = isi.split_once('"')?;
    let baki = baki.trim_start();
    (baki.is_empty() || baki.starts_with('#')).then_some(nilai)
}
```

Dalam `dari_teks`, ganti `let nilai = match …;`:

```rust,ignore
            let Some(nilai) = bahagian.next().and_then(bersih) else {
                return Err(ConfigError::FormatTidakSah {
                    baris: no_baris + 1,
                    kandungan: baris.to_string(),
                });
            };

            data.insert(kunci, nilai.to_string());
```

```rust,ignore
    #[test]
    fn petikan_dan_komen_hujung() {
        for (teks, jangka) in [
            ("a = \"Portal API\" # nama", "Portal API"),
            ("a = \"x # y\"", "x # y"),
            ("a = \"  ruang  \"", "  ruang  "),
            ("a = \"k=v\"", "k=v"),
            ("a = \"\"", ""),
            ("a = 8080 # port", "8080"),
            ("a = # kosong", ""),
        ] {
            assert_eq!(ConfigReader::dari_teks(teks).unwrap().dapatkan("a").unwrap(), jangka);
        }
        for rosak in ["a = \"tidak tutup", "a = \"x\" y"] {
            assert!(ConfigReader::dari_teks(rosak).is_err(), "{rosak}");
        }
    }
```

Peraturan baru ini mengubah makna fail lama. `kata_laluan = abc#123` kini menjadi `abc`, tanpa ralat. Nilai yang mengandungi `#` mesti berpetikan, jadi semak fail sedia ada sebelum menggunakannya. `\"` di dalam petikan belum disokong.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
    fn dapatkan_jenis<T: FromStr>(&self, kunci: &str) -> Result<T, ConfigError> {
        let nilai = self.dapatkan(kunci)?;
        nilai.parse().map_err(|_| ConfigError::NilaiTidakSah {
            kunci: kunci.to_string(),
            nilai: nilai.to_string(),
            jangka: std::any::type_name::<T>().to_string(),
        })
    }

    fn dapatkan_u16(&self, kunci: &str) -> Result<u16, ConfigError> {
        self.dapatkan_jenis(kunci)
    }

    fn dapatkan_bool(&self, kunci: &str) -> Result<bool, ConfigError> {
        self.dapatkan_jenis::<YaTidak>(kunci).map(|b| b.0)
    }
```

`dapatkan_jenis::<bool>` compile, tetapi `bool::from_str` hanya menerima `true` dan `false`. Ujian `bool_kes_insensitif` akan gagal pada `YES`. Peraturan kita bukan peraturan `std`, jadi ia memerlukan jenis sendiri:

```rust,ignore
use std::str::FromStr;

struct YaTidak(bool);

impl FromStr for YaTidak {
    type Err = ();
    fn from_str(teks: &str) -> Result<Self, ()> {
        match teks.to_lowercase().as_str() {
            "true" | "yes" | "1" => Ok(YaTidak(true)),
            "false" | "no" | "0" => Ok(YaTidak(false)),
            _ => Err(()),
        }
    }
}
```

`u32` kini percuma: `config.dapatkan_jenis::<u32>("cache_ttl")`.

Harganya ialah mesej. `(jangka: nombor 0-65535)` menjadi `(jangka: u16)`, dan untuk bool ia memaparkan nama jenis dalaman anda. Jika mesej itu dibaca oleh pengguna, tambah parameter `jangka: &str`, dan biar setiap `dapatkan_*` membekalkannya.

</details>

<details><summary>Jawapan 6</summary>

`main` dalam makmal sengaja meminta `kunci_tiada`, jadi `?` di situ akan menghentikan demo itu. Tulis `main` yang baru (`cargo add anyhow`):

```rust,ignore
use anyhow::Context;

fn jalankan(teks: &str) -> anyhow::Result<()> {
    let config = ConfigReader::dari_teks(teks).context("memuatkan tetapan")?;
    let nama = config.dapatkan("app_nama").context("membaca nama aplikasi")?;
    let port = config.dapatkan_u16("app_port").context("membaca port pelayan")?;
    println!("{nama} pada port {port}");
    Ok(())
}

fn main() {
    if let Err(e) = jalankan("app_nama = Portal\napp_port = abc") {
        println!("{e:#}\n---\n{e:?}");
    }
}
```

```text
membaca port pelayan: Nilai tidak sah untuk 'app_port': 'abc' (jangka: nombor 0-65535)
---
membaca port pelayan

Caused by:
    Nilai tidak sah untuk 'app_port': 'abc' (jangka: nombor 0-65535)
```

- `{:#}` satu baris, sesuai untuk log. `{:?}` berbilang baris, sesuai untuk manusia di terminal.
- `fn main() -> anyhow::Result<()>` mencetak bentuk `{:?}` itu sendiri ke stderr, dan keluar dengan kod 1.
- Tulis context sebagai **apa yang sedang dibuat**, bukan "gagal …" pada setiap lapisan. Puncanya sudah menyatakan kegagalan itu.
- Versi asal makmal dan jawapan 1 kedua-duanya selamat dengan `{:#}`. Yang berulang ialah campurannya: punca dalam `Display` **dan** dalam `source()`.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Yang mana patut menjadi `panic!` dan bukan `Result`?

- A) Fail config tiada
- B) Input pengguna `app_port = lapan`
- C) Kod sampai ke cabang `unreachable!()` kerana invariant dilanggar
- D) Permintaan rangkaian tamat masa

<details><summary>Jawapan</summary>

**C.** Invariant yang dilanggar ialah pepijat. A, B dan D ialah kegagalan yang dijangka dan
boleh dipulihkan, jadi `Result`. (Jika `unreachable!()` tercapai, itu tanda logik anda
salah, bukan input pengguna salah.)
</details>

**2. Pilihan berganda.** Apakah yang `impl From<io::Error> for ConfigError` benarkan?

- A) `ConfigError` mendapat `Display` automatik
- B) `?` dan `.into()` boleh menukar `io::Error` kepada `ConfigError`
- C) `ConfigError` menjadi `Send + Sync` secara automatik
- D) `panic!` dalam `ConfigError` ditangkap oleh `catch_unwind`

<details><summary>Jawapan</summary>

**B.** `?` memanggil `From::from` pada ralat. `Display` dan `Error` masih perlu ditulis
(atau dijana `thiserror`). `Send`/`Sync` bergantung pada medan.
</details>

**3. Pilihan berganda.** Sebuah library perlu membolehkan pemanggil membezakan
"fail tiada" daripada "nilai tidak sah". Jenis pulangan terbaik?

- A) `anyhow::Result<Config>`
- B) `Result<Config, String>`
- C) `Result<Config, ConfigError>` dengan enum `ConfigError` (`thiserror`)
- D) `Config` yang panic dengan mesej berbeza

<details><summary>Jawapan</summary>

**C.** Pemanggil boleh `match ConfigError::FailTidakWujud` dan
`ConfigError::NilaiTidakSah`. `anyhow` sesuai untuk aplikasi; `String` memaksa pemanggil
membanding teks; panic bukan kontrak ralat.
</details>

**4. Ramal output.** Apa yang dicetak program ini?

```rust
use std::error::Error;
use std::fmt;

#[derive(Debug)]
struct Luar {
    punca: std::io::Error,
}

impl fmt::Display for Luar {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "gagal baca config: {}", self.punca)
    }
}

impl Error for Luar {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        Some(&self.punca)
    }
}

fn main() {
    let e = Luar {
        punca: std::io::Error::new(std::io::ErrorKind::NotFound, "config.toml tiada"),
    };
    let mut semasa: &dyn Error = &e;
    println!("Ralat: {}", semasa);
    while let Some(p) = semasa.source() {
        println!("  disebabkan: {}", p);
        semasa = p;
    }
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
Ralat: gagal baca config: config.toml tiada
  disebabkan: config.toml tiada
```

Punca dicetak **dua kali**: sekali kerana `Display` `Luar` memasukkan `self.punca`, dan
sekali lagi kerana `source()` memulangkan ralat yang sama dan loop mencetaknya. Pilih satu:
sama ada `Display` konteks sahaja (`"gagal baca config"`), atau `source()` pulangkan punca
yang lebih dalam (`self.punca.source()`), seperti `ConfigReader` dalam makmal.
</details>

**5. Ramal output.** Apa yang dicetak oleh dua `println!` ini?

```rust
use anyhow::{Context, Result, anyhow};

fn sahkan(n: i32) -> Result<i32> {
    if n < 0 {
        return Err(anyhow!("nilai {n} negatif"));
    }
    Ok(n)
}

fn muat(n: i32) -> Result<i32> {
    sahkan(n).context("gagal mengesahkan config")
}

fn main() {
    let e = muat(-5).unwrap_err();
    println!("{}", e);
    println!("{:#}", e);
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
gagal mengesahkan config
gagal mengesahkan config: nilai -5 negatif
```

`{}` mencetak konteks luar sahaja; `{:#}` mencetak rantaian konteks dan punca dalam satu
baris. `{:?}` akan mencetak format berbilang baris dengan `Caused by:`.
</details>

**6. Cari bug.** Program ini compile dan mencetak `8080`. Di mana masalahnya?

```rust
fn baca_port(teks: &str) -> u16 {
    let mut port = 8080;
    for baris in teks.lines() {
        if let Some((k, v)) = baris.split_once('=') {
            if k.trim() == "app_port" {
                port = v.trim().parse().unwrap_or(8080);
            }
        }
    }
    port
}

fn main() {
    println!("{}", baca_port("app_port = lapan"));
}
```

<details><summary>Jawapan</summary>

`unwrap_or(8080)` melayan nilai **yang ada tetapi tidak sah** sama seperti nilai yang
**tiada**. Config `app_port = lapan` diterima sebagai 8080 tanpa amaran. Pulangkan `Result`
dan gunakan nilai lalai hanya apabila kunci tiada (contohnya di pemanggil melalui
`dapatkan_u16_atau`):

```rust
fn baca_port(teks: &str) -> Result<u16, String> {
    for baris in teks.lines() {
        if let Some((k, v)) = baris.split_once('=') {
            if k.trim() == "app_port" {
                return v.trim().parse::<u16>()
                    .map_err(|e| format!("app_port tidak sah: {e}"));
            }
        }
    }
    Ok(8080) // tiada dalam teks → lalai
}

fn main() {
    let hasil = baca_port("app_port = lapan");
    println!("{:?}", hasil);
}
```
</details>

**7. Terangkan.** Pasukan anda menulis library dengan API awam
`pub fn muat(path: &str) -> anyhow::Result<Config>`. Mengapa ini menyukarkan pemanggil yang
mahu `match` sebab ralat? Apakah pilihan yang lebih baik?

<details><summary>Jawapan</summary>

`anyhow::Error` menghapuskan jenis konkrit di sebalik pointer (`dyn Error + Send + Sync`).
Pemanggil tidak boleh `match` varian; mereka terpaksa `downcast_ref::<ConfigError>()` dan
bergantung pada knowing jenis dalaman. Untuk library, pulangkan `Result<Config, ConfigError>`
dengan enum `thiserror`; aplikasi yang memanggil library itu boleh membungkusnya dalam
`anyhow` dan menambah `.context(...)` di sempadan aplikasi.
</details>

---

# 📌 Intipati

- **`panic!`** untuk pepijat/invariant yang dilanggar; **`Result<T, E>`** untuk kegagalan
  yang dijangka (input, I/O, rangkaian). Jangan guna panic sebagai kawalan aliran.
- **`?`** memulangkan `Err(From::from(e))` awal. Ia melakukan satu penukaran `From`; jika
  tiada `From`, tulis `impl From` atau `map_err`.
- **Jenis ralat sendiri** perlukan `Debug`, `Display`, dan `impl std::error::Error`;
  `source()` mendedahkan rantaian punca. Jangan cetak punca dalam `Display` **dan**
  `source()` serentak — ia berganda.
- **`Box<dyn Error>`** pantas tetapi type-erased dan perlu `+ Send + Sync` merentas thread.
  Library sepatutnya pulangkan enum konkrit supaya pemanggil boleh `match`.
- **`thiserror`** untuk library (`#[derive(Error)]`, `#[error]`, `#[from]`);
  **`anyhow`** untuk aplikasi (`Context`, `bail!`, `ensure!`, `{:#}`, `{:?}`).
- **Jangan `unwrap()`** pada I/O/input production; `expect()` hanya untuk invariant yang
  benar-benar dijamin. `Result` ialah `#[must_use]` — `let _ =` menyenyapkan amaran tetapi
  bukan ralat.
- **Panic strategy:** `unwind` menjalankan `Drop` dan boleh ditangkap di sempadan tertentu;
  `abort` menamatkan proses serta-merta. `catch_unwind` bukan pengganti `Result`.
- **Kumpul semua ralat** apabila pengguna perlu membetulkan borang/config sekali gus
  (`Vec<String>` atau `Vec<FieldError>`).

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Option & Result](option_result.md) | Kanun `Option`/`Result`, method, mekanik `?`, corak `collect`/`ok_or` |
| [unwrap vs ?](unwrap_vs_question_mark.md) | Bila `unwrap`/`expect`/`?` boleh diterima; strategi ralat ikut lapisan |
| [Configuration Management](config_management.md) | Memuat config bertaip semasa startup, mengumpul semua ralat, rahsia dalam `Debug` |
| [Idiomatic Rust](idiomatic_rust.md) | Anti-pattern seperti pulang pada ralat pertama semasa validasi borang |
| [Type Conversions](type_conversions.md) | `From`/`Into`/`TryFrom` dan `FromStr` di sebalik `?` dan `parse` |
| [Generics](generics.md) | Trait bound `E: Debug` dalam helper retry dan jenis ralat generik |
| [Axum Guide](axum_guide.md) | Menukar `Result` kepada respons HTTP melalui `IntoResponse` |
| [Debugging Guide](debugging_guide.md) | Membaca mesej compiler, backtrace dan log |
| [Unit Testing](unit_testing.md) | Menguji laluan `Err` dengan `assert!(matches!(...))` |

---

# 📋 Rujukan Pantas — Error Handling Cheat Sheet

## Hierarki Keputusan

```text
Error boleh berlaku?
  ├── Boleh recovery?
  │     ├── Ya  → Result<T, E>
  │     └── Tidak → panic! / unreachable!
  │
  └── User input / I/O / Network?
        ├── Ya  → MESTI Result<T, E>
        └── Tidak → mungkin panic OK untuk bugs
```

## Pilih `panic!` atau `Result`

```text
panic! / unwrap / expect / assert  → pepijat, invariant, prototyping, ujian
Result<T, E>                       → input, fail, rangkaian, parse, sempadan API
```

## Cara Handle Result

```rust,ignore
// 1. match — paling eksplisit
match result {
    Ok(v)  => guna(v),
    Err(e) => handle(e),
}

// 2. if let — bila hanya kes Ok penting
if let Ok(v) = result { guna(v) }

// 3. ? — propagate ke caller (paling idiomatik)
let v = result?;

// 4. unwrap() — PANIC kalau Err (testing/prototyping sahaja)
let v = result.unwrap();

// 5. expect() — PANIC dengan mesej (lebih baik dari unwrap)
let v = result.expect("Mesej yang membantu");

// 6. unwrap_or() — nilai default kalau Err
let v = result.unwrap_or(default_val);

// 7. unwrap_or_else() — compute default lazily
let v = result.unwrap_or_else(|e| compute_default(e));
```

## Result Methods

```rust,ignore
result.is_ok()              // bool
result.is_err()             // bool
result.ok()                 // Option<T> (buang Err)
result.err()                // Option<E> (buang Ok)
result.map(|v| ...)         // transform Ok
result.map_err(|e| ...)     // transform Err
result.and_then(|v| ...)    // chain (flatMap)
result.or_else(|e| ...)     // recover dari Err
result.unwrap_or(default)   // T atau default
result.unwrap_or_else(f)    // T atau f(e)
result.context("...")       // anyhow: tambah konteks
```

## Error Traits

```rust,noplayground
// Minimum untuk custom error (Error perlukan Debug + Display)
#[derive(Debug)]
struct MyError { punca: std::io::Error }

impl std::fmt::Display for MyError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "gagal baca config")
    }
}

// Tiada punca? Cukup: impl std::error::Error for MyError {}
impl std::error::Error for MyError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        Some(&self.punca) // rantaian punca
    }
}

// Untuk ? conversion
impl From<std::io::Error> for MyError {
    fn from(e: std::io::Error) -> Self { MyError { punca: e } }
}
```

## thiserror & anyhow

```rust,noplayground
// Library — thiserror 2
#[derive(Debug, thiserror::Error)]
enum AppError {
    #[error("gagal baca fail: {0}")]
    Baca(#[from] std::io::Error),
    #[error("nilai {nilai} di luar julat [{min}, {max}]")]
    Julat { nilai: i32, min: i32, max: i32 },
    #[error(transparent)]
    Lain(#[from] Box<dyn std::error::Error + Send + Sync>),
}

// Aplikasi — anyhow 1
use anyhow::{Context, Result, bail, ensure, anyhow};
fn muat() -> Result<()> {
    let s = std::fs::read_to_string("app.conf").context("gagal baca config")?;
    ensure!(!s.is_empty(), "config kosong");
    if s.len() > 1_000_000 { bail!("config terlalu besar"); }
    let _e = anyhow!("ralat khusus");
    Ok(())
}
```

## Rantai ralat

```rust,ignore
// Traverse manually — e ialah jenis yang impl std::error::Error
let mut semasa: &dyn std::error::Error = &e;
while let Some(p) = semasa.source() {
    eprintln!("  disebabkan: {p}");
    semasa = p;
}

// anyhow — e ialah anyhow::Error, yang BUKAN std::error::Error: guna chain(), bukan &e
for p in e.chain().skip(1) {
    eprintln!("  disebabkan: {p}");
}
println!("{e}");    // mesej luar
println!("{e:#}");  // konteks: punca dalam satu baris
println!("{e:?}");  // berbilang baris dengan Caused by:
```

## Crates yang Berguna

```text
thiserror  → derive macro untuk Error, Display, From
anyhow     → application error (context, chain)
color-eyre → seperti anyhow tapi output cantik
miette     → diagnostic errors dengan source spans
snafu      → complex error hierarki
```

## Golden Rules

```text
✔ Guna Result untuk semua yang boleh gagal
✔ Guna ? untuk propagate (bukan match yang panjang)
✔ Guna thiserror untuk library errors
✔ Guna anyhow untuk application code
✔ expect() lebih baik dari unwrap() (tambah konteks)
✔ Collect semua error bila boleh (bukan fail-fast sahaja)
✔ Tulis impl From supaya ? boleh menukar ralat
✔ Uji laluan Err, bukan hanya laluan Ok
✘ Jangan unwrap() dalam production I/O code
✘ Jangan buat Result<T, String> dalam library (guna enum)
✘ Jangan ignore Result dengan let _ = fungsi()
✘ Jangan cetak punca dalam Display dan source() serentak
✘ Jangan guna Box<dyn Error> merentas thread tanpa Send + Sync
```

---

*Error Handling in Rust — dari `panic!` hingga `thiserror` dan custom error chains. Selamat belajar!* 🦀
