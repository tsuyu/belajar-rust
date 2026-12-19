# ⚠️ unwrap() vs ? — Panduan Lengkap Error Handling Rust

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Option & Result](option_result.md)
>
> 🎯 **Anda akan boleh:**
> - tentukan bila `unwrap`/`expect` boleh diterima
> - sebarkan ralat dengan `?`, `map_err` dan konteks
> - reka strategi ralat mengikut lapisan aplikasi
>
> ➡️ **Seterusnya:** [Error Handling](error_handling.md) · 🔗 **Berkaitan:** [Error Handling](error_handling.md), [Option & Result](option_result.md)
<!-- meta:end -->

> "unwrap() bukan jahat. ? bukan sentiasa lebih baik."
> Faham bila guna mana, cara propagate errors, dan
> bagaimana bina error handling yang robust.

---

## Premis: Dua Sekolah Pemikiran

```
Pemula Rust:
  "Tambah .unwrap() sehingga compile, debug kemudian"

Veteran Rust:
  "Tambah ? sehingga propagate, handle di atas"

Pragmatik Rust:
  "Faham apa yang berlaku untuk SETIAP kes.
   unwrap() ada tempatnya. ? ada tempatnya.
   expect() ada tempatnya. match ada tempatnya."

Realiti:
  unwrap() dalam production code = tanda bahaya
  ? dalam main() tanpa context = output buruk
  Tiada satu saiz untuk semua
```

---

## Peta Pembelajaran

```
Bab 1  → Ulang kaji: Option & Result
Bab 2  → unwrap(), expect(), dan panic!
Bab 3  → Operator ? (rujukan)
Bab 4  → Kos & Manfaat: unwrap vs ?
Bab 5  → match & if let (rujukan)
Bab 6  → Error Propagation Patterns
Bab 7–8 → Jenis ralat sendiri, thiserror & anyhow (rujukan)
Bab 9  → Strategi Error Handling Mengikut Layer
Bab 10 → Mini Project: Error Handling yang Betul
```

---

# BAB 1: Ulang Kaji — Option & Result 🧱

Asas kedua-dua jenis, dan semua cara membaca nilainya, ada dalam
[Option & Result](option_result.md). Bab ini menjawab satu soalan sahaja: **bila** guna
`unwrap`/`expect`, bila `?`, bila `match`.

| Alat | Bila `None`/`Err` | Kos kepada pemanggil |
|---|---|---|
| `unwrap()` | Panic, mesej generik | Tiada pilihan: program terhenti |
| `expect("…")` | Panic, mesej anda | Sama, tetapi lebih mudah didiagnosis |
| `?` | Pulangkan ralat kepada pemanggil | Pemanggil memutuskan |
| `match` / `if let` / `let else` | Anda tangani di sini | Kawalan penuh |
| `unwrap_or(…)` / `unwrap_or_default()` | Guna nilai lalai | Ralat **disenyapkan**: pastikan itu memang betul |

---

# BAB 2: unwrap(), expect(), dan panic! 💥

## Bila unwrap() SELAMAT

```rust,ignore
// ── Kes yang betul guna unwrap() ─────────────────────────────

// 1. Dalam test code — panic adalah OK dalam test
#[test]
fn test_parsing() {
    let n: i32 = "42".parse().unwrap(); // BETUL dalam test
    assert_eq!(n, 42);
}

// 2. Bila logik membuktikan ia tidak boleh fail
fn main() {
    // Kita tahu "42" boleh di-parse sebagai i32
    let n: i32 = "42".parse().unwrap(); // OK — string literal tidak akan fail

    // Kita tahu Vec tidak kosong selepas semak
    let v = vec![1, 2, 3];
    assert!(!v.is_empty());
    let _ = v.first().unwrap(); // OK — sudah semak tidak kosong

    // Regex yang di-compile dari static string
    let re = regex::Regex::new(r"^\d+$").unwrap(); // OK — pattern betul
}

// 3. Prototyping / exploration
fn main_proto() {
    let hasil = buat_sesuatu().unwrap(); // OK semasa prototype
    println!("{}", hasil);
    // TODO: handle error properly before production
}

// 4. Bila error bermaksud bug, bukan user error
fn indeks_betul(v: &[i32], i: usize) -> i32 {
    // Caller patut pastikan i dalam julat
    // Kalau tidak → ia adalah BUG dalam caller
    *v.get(i).expect("Indeks di luar julat — ini adalah BUG!")
}

// 5. Bila mutex poisoned adalah tidak mungkin dalam konteks kita
use std::sync::Mutex;
static DATA: Mutex<Vec<i32>> = Mutex::new(Vec::new());

fn tambah(nilai: i32) {
    DATA.lock().unwrap().push(nilai); // unwrap OK kalau tahu tiada panic dalam lock
}
```

---

## expect() — unwrap() yang Lebih Informatif

```rust,ignore
// expect() = unwrap() + mesej yang bermakna

// ❌ BURUK — mesej tidak membantu
let fail = std::fs::File::open("data.txt").unwrap();
// Kalau gagal: "called `Result::unwrap()` on an `Err` value: Os { code: 2, ... }"
// → Tidak tahu fail MANA, KENAPA perlu, dalam KONTEKS apa

// ✔ BAIK — mesej yang berguna
let fail = std::fs::File::open("data.txt")
    .expect("Fail konfigurasi 'data.txt' diperlukan dalam direktori semasa");
// Kalau gagal: "Fail konfigurasi 'data.txt' diperlukan dalam direktori semasa: Os { ... }"
// → Jelas apa yang gagal dan kenapa!

// Panduan mesej expect() yang baik:
// ✔ Terangkan APAKAH yang sepatutnya benar
// ✔ Terangkan KENAPA ia diperlukan
// ✗ Jangan: "unwrap failed" atau "should work" — tidak berguna!

// Contoh-contoh baik:
"jwt_secret" .parse::<u64>()
    .expect("JWT_SECRET dalam .env mesti nombor");

std::env::var("DATABASE_URL")
    .expect("DATABASE_URL mesti ditetapkan dalam .env");

v.first()
    .expect("Vec tidak sepatutnya kosong — sudah disemak di atas");
```

---

## 🧠 Brain Teaser #1

Apakah perbezaan output dan implikasi?

```rust
fn main() {
    let v: Vec<i32> = vec![];

    // A
    let _ = v[0];                        // cara A

    // B
    let _ = v.get(0).unwrap();           // cara B

    // C
    let _ = v.get(0).expect("Vec kosong!"); // cara C
}
```

<details>
<summary>👀 Jawapan</summary>

```
A: v[0] → PANIC dengan "index out of bounds: the len is 0 but the index is 0"
   → Rust runtime semak bounds
   → Tiada cara nak handle, terus panic

B: v.get(0) → return Option: None
   .unwrap() → PANIC dengan "called `Option::unwrap()` on a `None` value"
   → Mesej tidak berguna — tidak tahu KENAPA kosong, dari mana

C: v.get(0) → return Option: None
   .expect("Vec kosong!") → PANIC dengan "Vec kosong!" (Option::expect hanya cetak mesej anda;
                            Result::expect pula tambah ": {ralat:?}")
   → Mesej lebih berguna, tahu konteks

PERBEZAAN KRITIKAL:
   Ketiga-tiganya melaporkan fail:baris:lajur kod ANDA (indeks, unwrap dan
   expect guna #[track_caller]). Bezanya ialah KENAPA:
   A  → mesej "index out of bounds" sahaja
   B  → mesej generik "called `Option::unwrap()` on a `None` value"
   C  → mesej anda sendiri menerangkan andaian yang gagal
   D (tidak dalam soal) = handle dengan ? atau match → terbaik!

IMPLIKASI:
   .get() lebih selamat dari [] kerana return Option
   Dapat handle None dengan betul
   [] untuk kes yang kita PASTI indeks betul (dan terima panic kalau tidak)
```
</details>

---

# BAB 3: Operator `?` — Rujukan 🪄

Apa yang `?` buat (pulangkan awal, tukar ralat melalui `From`, berfungsi untuk Option dan
Result) diterangkan dalam [Option & Result › B4: Operator ?](option_result.md#b4-operator---cara-idiomatik).
Menulis `impl From` supaya `?` boleh menukar ralat: [Error Handling › From Trait](error_handling.md#from-trait-untuk-error-conversion).

---

# BAB 4: Kos & Manfaat — unwrap vs ? ⚖️

## Perbandingan Sebenar

```
UNWRAP():
  Pros:
    ✔ Ringkas untuk prototype
    ✔ Jelas "ini tidak sepatutnya fail"
    ✔ Fail cepat dengan lokasi yang jelas (dengan backtrace)
    ✔ Sesuai dalam test, main, dan CLI tools sederhana

  Cons:
    ✗ Panic — bukan untuk dipulihkan (catch_unwind wujud, tetapi bukan alat
      pengendalian ralat)
    ✗ Mesej generik (tanpa expect)
    ✗ Tidak memaksa caller untuk fikir tentang ralat
    ✗ Berbahaya dalam library code
    ✗ Dalam web server: permintaan itu gagal, Mutex boleh jadi "poisoned",
      dan dengan panic = "abort" seluruh proses mati

? OPERATOR:
  Pros:
    ✔ Propagate error — caller boleh handle
    ✔ Force API user untuk acknowledge ralat
    ✔ Composable — chain operasi yang boleh fail
    ✔ Sesuai untuk library dan application core code

  Cons:
    ✗ Fungsi mesti return Result/Option
    ✗ Error types perlu compatible (atau ada From impl)
    ✗ Boleh "hide" ralat kalau tidak di-handle di atas
    ✗ Dalam main(), perlu handle output ralat dengan baik

PANDUAN RINGKAS:
  Library code        → ? sentiasa
  Application core    → ? dengan custom error
  Binary/CLI main()   → ? atau anyhow, handle output
  Test code           → unwrap()/expect() boleh
  Prototype           → unwrap() boleh, TODO sebelum production
  Web server handler  → ? dengan AppError yang impl IntoResponse
  Setup/init          → expect() dengan mesej yang bermakna
```

---

# BAB 5: match & if let — Rujukan 🎛️

`match`, `if let` dan `let else` pada Option/Result, serta senarai penuh method
(`map`, `map_err`, `and_then`, `or_else`, `ok`, `ok_or`…):
[Option & Result › A3](option_result.md#a3-baca-nilai-dari-option),
[B3](option_result.md#b3-handle-result) dan
[B5](option_result.md#b5-method-method-result-penting).

---

# BAB 6: Error Propagation Patterns 🔄

## Pattern 1: Chain dengan ?

```rust
use std::{fs, io, path::Path};
use serde::Deserialize;

#[derive(Deserialize, Debug)]
struct KonfigDB { host: String, port: u16, nama_db: String }

fn muat_konfig(laluan: &Path) -> Result<KonfigDB, Box<dyn std::error::Error>> {
    let kandungan = fs::read_to_string(laluan)?;  // io::Error
    let konfig: KonfigDB = serde_json::from_str(&kandungan)?; // serde::Error
    Ok(konfig)
}
// Box<dyn Error> = boleh terima apa-apa error. Jenis asal masih boleh diperiksa
// dengan e.downcast_ref::<T>(). Untuk thread/tokio::spawn guna
// Box<dyn Error + Send + Sync> (Box<dyn Error> biasa bukan Send).
```

---

## Pattern 2: map_err untuk Convert

```rust
fn ambil_port() -> Result<u16, String> {
    let s = std::env::var("PORT")
        .map_err(|_| "PORT tidak ditetapkan dalam env".to_string())?;

    let port: u16 = s.parse()
        .map_err(|_| format!("PORT '{}' bukan nombor yang sah", s))?;

    if port < 1024 {
        return Err(format!("Port {} tidak dibenarkan (< 1024)", port));
    }

    Ok(port)
}
```

---

## Pattern 3: Fallback dengan or_else

```rust
fn muat_konfigurasi(laluan_utama: &str, laluan_backup: &str) -> String {
    std::fs::read_to_string(laluan_utama)
        .or_else(|_| std::fs::read_to_string(laluan_backup))
        .unwrap_or_else(|_| "konfigurasi lalai".into())
}
```

---

## Pattern 4: Context dengan anyhow

```rust
use anyhow::{Context, Result, bail, ensure};

fn proses_data(laluan: &str) -> Result<Vec<i32>> {
    let kandungan = std::fs::read_to_string(laluan)
        .with_context(|| format!("Gagal baca fail '{}'", laluan))?;
    //              ↑ tambah context ke error tanpa hilang original!

    kandungan
        .lines()
        .enumerate()
        .map(|(i, baris)| {
            baris.trim().parse::<i32>()
                .with_context(|| format!("Baris {} '{}' bukan integer", i + 1, baris))
        })
        .collect()
}

fn sahkan_umur(umur: i32) -> Result<()> {
    ensure!(umur >= 0,   "Umur tidak boleh negatif: {}", umur);
    ensure!(umur <= 150, "Umur tidak munasabah: {}", umur);
    Ok(())
}

fn status_aktif(aktif: bool) -> Result<()> {
    if !aktif { bail!("Pengguna tidak aktif"); }
    Ok(())
}

fn main() -> Result<()> {
    // Bila main pulangkan Err(anyhow::Error), output sebenar (Windows):
    //   Error: Gagal baca fail 'data.txt'
    //
    //   Caused by:
    //       The system cannot find the file specified. (os error 2)
    // (Linux/macOS: "No such file or directory (os error 2)")
    let data = proses_data("data.txt")?;
    println!("{:?}", data);
    Ok(())
}
```

---

## 🧠 Brain Teaser #2

Kod ini ada masalah. Apa masalahnya dan bagaimana betulkan?

```rust
fn proses(senarai: &[&str]) -> Result<Vec<i32>, String> {
    let mut hasil = Vec::new();
    for s in senarai {
        match s.parse::<i32>() {
            Ok(n)  => hasil.push(n),
            Err(e) => return Err(e.to_string()),
        }
    }
    Ok(hasil)
}

fn main() {
    let data = vec!["1", "2", "abc", "4"];
    match proses(&data) {
        Ok(v)  => println!("OK: {:?}", v),
        Err(e) => println!("Ralat: {}", e),
    }
}
```

Mesej ralat tidak berguna: "invalid digit found in string"
Tidak tahu MANA yang gagal!

<details>
<summary>👀 Jawapan</summary>

```rust
// MASALAH: Error message tidak ada konteks — "invalid digit found in string"
// Tidak tahu indeks atau nilai yang gagal!

// ✔ PENYELESAIAN 1: Tambah konteks ke error
fn proses_v1(senarai: &[&str]) -> Result<Vec<i32>, String> {
    senarai.iter().enumerate()
        .map(|(i, s)| {
            s.parse::<i32>()
                .map_err(|e| format!("Indeks {}: '{}' — {}", i, s, e))
        })
        .collect::<Result<Vec<_>, _>>()
}

// ✔ PENYELESAIAN 2: Guna anyhow untuk context chain
use anyhow::{Context, Result};

fn proses_v2(senarai: &[&str]) -> Result<Vec<i32>> {
    senarai.iter().enumerate()
        .map(|(i, s)| {
            s.parse::<i32>()
                .with_context(|| format!("Item ke-{} '{}' bukan integer", i + 1, s))
        })
        .collect()
}

fn main() {
    let data = vec!["1", "2", "abc", "4"];

    // Output yang berguna:
    // "Item ke-3 'abc' bukan integer: invalid digit found in string"
    match proses_v2(&data) {
        Ok(v)  => println!("{:?}", v),
        Err(e) => println!("Ralat: {:#}", e), // {:#} untuk full chain
    }
}

// PELAJARAN: Error handling yang baik = konteks yang cukup
// untuk debug tanpa membuka source code.
// Soal: "Boleh saya debug ini dari error message sahaja?"
// Kalau tidak → tambah konteks!
```
</details>

---

# BAB 7–8: Jenis Ralat Sendiri, thiserror & anyhow — Rujukan 🏗️

Diterangkan sekali sahaja dalam [Error Handling](error_handling.md):
[trait Error](error_handling.md#error-trait),
[thiserror](error_handling.md#thiserror--custom-errors-tanpa-boilerplate) dan
[anyhow](error_handling.md#anyhow--error-handling-mudah). Peraturan ringkas yang dipakai
dalam Bab 9 di bawah: **library → `thiserror`** (pemanggil boleh `match` jenis ralat),
**aplikasi → `anyhow`** (tambah konteks, cetak rantai ralat di `main`).

---

# BAB 9: Strategi Mengikut Layer 🏛️

## Error Handling Berbeza untuk Layer Berbeza

```rust,ignore
use thiserror::Error;
use axum::{response::{IntoResponse, Json}, http::StatusCode};
use anyhow::Context;

// ── Layer 1: Database / Repository ────────────────────────────
// Guna ? dan return Result<T, sqlx::Error> atau custom DbError

#[derive(Debug, Error)]
pub enum DbError {
    #[error("Rekod tidak dijumpai: id={0}")]
    TidakJumpai(u32),
    #[error("Ralat pangkalan data: {0}")]
    Sqlx(#[from] sqlx::Error),
}

async fn cari_pekerja_db(
    pool: &sqlx::MySqlPool,
    id: u32,
) -> Result<Pekerja, DbError> {
    sqlx::query_as!(Pekerja, "SELECT * FROM pekerja WHERE id = ?", id)
        .fetch_optional(pool)
        .await? // sqlx::Error → DbError::Sqlx
        .ok_or(DbError::TidakJumpai(id))
}

// ── Layer 2: Service / Business Logic ─────────────────────────
// Convert domain error, tambah business context

#[derive(Debug, Error)]
pub enum ServiceError {
    #[error("Pekerja {id} tidak dijumpai")]
    PekerjaTidakJumpai { id: u32 },
    #[error("Pekerja tidak aktif")]
    PekerjaAktif,
    #[error("Ralat sistem: {0}")]
    Sistem(#[from] DbError),
}

async fn dapatkan_pekerja_aktif(
    pool: &sqlx::MySqlPool,
    id: u32,
) -> Result<Pekerja, ServiceError> {
    let pekerja = cari_pekerja_db(pool, id)
        .await
        .map_err(|e| match e {
            DbError::TidakJumpai(id) => ServiceError::PekerjaTidakJumpai { id },
            e => ServiceError::Sistem(e),
        })?;

    if !pekerja.aktif {
        return Err(ServiceError::PekerjaAktif);
    }

    Ok(pekerja)
}

// ── Layer 3: Handler (API) ─────────────────────────────────────
// Convert ke HTTP response

#[derive(Debug, Error)]
pub enum AppError {
    #[error("{0}")]
    Service(#[from] ServiceError),
}

impl IntoResponse for AppError {
    fn into_response(self) -> axum::response::Response {
        let (status, mesej) = match &self {
            AppError::Service(ServiceError::PekerjaTidakJumpai { id }) =>
                (StatusCode::NOT_FOUND, format!("Pekerja {} tidak dijumpai", id)),
            AppError::Service(ServiceError::PekerjaAktif) =>
                (StatusCode::FORBIDDEN, "Pekerja tidak aktif".into()),
            AppError::Service(ServiceError::Sistem(e)) => {
                // Jangan telan ralat: log butiran untuk pasukan, beri mesej
                // umum kepada pengguna (Golden Rule 9)
                tracing::error!(error = ?e, "ralat sistem");
                (StatusCode::INTERNAL_SERVER_ERROR, "Ralat sistem".into())
            }
        };

        (status, Json(serde_json::json!({ "ralat": mesej }))).into_response()
    }
}

// Handler bersih — hanya ? tanpa penuh match
async fn handler_pekerja(
    State(pool): State<sqlx::MySqlPool>,
    Path(id): Path<u32>,
) -> Result<Json<Pekerja>, AppError> {
    let pekerja = dapatkan_pekerja_aktif(&pool, id).await?;
    Ok(Json(pekerja))
}

struct Pekerja { id: u32, nama: String, aktif: bool }
```

---

# BAB 10: Mini Project — Error Handling yang Betul 🏗️

```rust
use std::path::{Path, PathBuf};
use std::collections::HashMap;
use thiserror::Error;
use anyhow::Context;

// ─── Error Types ──────────────────────────────────────────────

#[derive(Debug, Error)]
pub enum KonfigurasError {
    #[error("Fail konfigurasi '{laluan}' tidak dijumpai")]
    FailTidakJumpai { laluan: PathBuf },

    #[error("Format JSON tidak sah dalam '{laluan}': {punca}")]
    FormatTidakSah { laluan: PathBuf, punca: serde_json::Error },

    #[error("Kunci wajib '{kunci}' tidak ada dalam konfigurasi")]
    KunciTiada { kunci: String },

    #[error("Nilai '{nilai}' untuk '{kunci}' tidak sah: {sebab}")]
    NilaiTidakSah { kunci: String, nilai: String, sebab: String },

    // transparent: Display dan source() diserahkan terus kepada ralat dalaman,
    // jadi punca tidak dicetak dua kali bila rantai ralat dipaparkan
    #[error(transparent)]
    Io(#[from] std::io::Error),
}

#[derive(Debug, Error)]
pub enum AppError {
    #[error(transparent)]
    Konfigurasi(#[from] KonfigurasError),

    #[error("Operasi tidak dibenarkan: {0}")]
    Kebenaran(String),

    #[error(transparent)]
    Lain(#[from] anyhow::Error),
}

// ─── Config Loader ────────────────────────────────────────────

#[derive(Debug, Clone)]
pub struct Konfigurasi {
    pub host:       String,
    pub port:       u16,
    pub log_level:  String,
    pub pekerja:    u32,
}

impl Konfigurasi {
    pub fn muat(laluan: &Path) -> Result<Self, KonfigurasError> {
        // Baca terus dan periksa JENIS ralat. (Semak `exists()` dahulu ialah
        // race condition: fail boleh dipadam di antara semakan dan bacaan, dan
        // exists() pulangkan false juga untuk ralat kebenaran.)
        let kandungan = match std::fs::read_to_string(laluan) {
            Ok(k) => k,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
                return Err(KonfigurasError::FailTidakJumpai {
                    laluan: laluan.to_owned()
                });
            }
            Err(e) => return Err(e.into()), // ralat IO lain → KonfigurasError::Io
        };

        // Parse JSON
        let peta: HashMap<String, serde_json::Value> =
            serde_json::from_str(&kandungan).map_err(|e| {
                KonfigurasError::FormatTidakSah {
                    laluan: laluan.to_owned(),
                    punca: e,
                }
            })?;

        // Extract fields dengan context
        let host = Self::ambil_string(&peta, "host")?;
        let port = Self::ambil_u16(&peta, "port")?;
        let log_level = Self::ambil_string(&peta, "log_level")?;
        let pekerja = Self::ambil_u32(&peta, "workers")?;

        Ok(Konfigurasi { host, port, log_level, pekerja })
    }

    fn ambil_string(
        peta:  &HashMap<String, serde_json::Value>,
        kunci: &str,
    ) -> Result<String, KonfigurasError> {
        peta.get(kunci)
            .ok_or_else(|| KonfigurasError::KunciTiada {
                kunci: kunci.into()
            })?
            .as_str()
            .ok_or_else(|| KonfigurasError::NilaiTidakSah {
                kunci: kunci.into(),
                nilai: peta[kunci].to_string(),
                sebab: "dijangka string".into(),
            })
            .map(|s| s.to_owned())
    }

    fn ambil_u16(
        peta:  &HashMap<String, serde_json::Value>,
        kunci: &str,
    ) -> Result<u16, KonfigurasError> {
        let n = peta.get(kunci)
            .ok_or_else(|| KonfigurasError::KunciTiada { kunci: kunci.into() })?
            .as_u64()
            .ok_or_else(|| KonfigurasError::NilaiTidakSah {
                kunci: kunci.into(),
                nilai: peta[kunci].to_string(),
                sebab: "dijangka nombor".into(),
            })?;

        if n > u16::MAX as u64 {
            return Err(KonfigurasError::NilaiTidakSah {
                kunci: kunci.into(),
                nilai: n.to_string(),
                sebab: format!("mestilah 0-{}", u16::MAX),
            });
        }

        Ok(n as u16)
    }

    fn ambil_u32(
        peta:  &HashMap<String, serde_json::Value>,
        kunci: &str,
    ) -> Result<u32, KonfigurasError> {
        let n = peta.get(kunci)
            .ok_or_else(|| KonfigurasError::KunciTiada { kunci: kunci.into() })?
            .as_u64()
            .ok_or_else(|| KonfigurasError::NilaiTidakSah {
                kunci: kunci.into(),
                nilai: peta[kunci].to_string(),
                sebab: "dijangka nombor positif".into(),
            })?;
        // try_from, bukan `as`: `as` akan memotong nilai > u32::MAX secara senyap
        u32::try_from(n).map_err(|_| KonfigurasError::NilaiTidakSah {
            kunci: kunci.into(),
            nilai: n.to_string(),
            sebab: "terlalu besar untuk u32".into(),
        })
    }
}

// ─── Penggunaan ────────────────────────────────────────────────

fn jalankan_app() -> Result<(), AppError> {
    let laluan = Path::new("konfig.json");

    // Error dari konfigurasi auto-convert ke AppError::Konfigurasi
    let konfig = Konfigurasi::muat(laluan)?;

    println!("Server: {}:{}", konfig.host, konfig.port);
    println!("Workers: {}", konfig.pekerja);

    Ok(())
}

fn main() {
    match jalankan_app() {
        Ok(())  => println!("Berjaya!"),
        Err(AppError::Konfigurasi(KonfigurasError::FailTidakJumpai { laluan })) => {
            eprintln!("❌ Fail '{}' tidak dijumpai.", laluan.display());
            eprintln!("   Salin 'konfig.json.example' ke 'konfig.json' dan isi nilai.");
            std::process::exit(1);
        }
        Err(AppError::Konfigurasi(e)) => {
            eprintln!("❌ Masalah konfigurasi: {}", e);
            std::process::exit(1);
        }
        Err(e) => {
            eprintln!("❌ Ralat tidak dijangka: {}", e);
            std::process::exit(2);
        }
    }
}
```

---

# 📋 Rujukan Pantas

## Carta Keputusan

```
Nak handle error bagaimana?

 Fail → OK untuk program berhenti?
   YA  → unwrap() atau expect("konteks bermakna")
   TIDAK → teruskan...

 Boleh handle di sini?
   YA → match/if let dengan logik spesifik
   TIDAK → teruskan...

 Perlu tambah context?
   YA → .with_context(|| "...") (anyhow)
        atau .map_err(|e| MyError::dari(e))
   TIDAK → teruskan...

 Return type adalah Result/Option?
   YA → guna ?
   TIDAK → perlu ubah return type atau handle di sini
```

## Kaedah-kaedah Penting

```rust,ignore
// UNWRAP variants
.unwrap()                    // panic kalau None/Err
.expect("mesej")             // panic + mesej berguna
.unwrap_or(value)            // nilai default kalau None/Err
.unwrap_or_else(|| compute())// Option: closure tanpa hujah
.unwrap_or_else(|e| compute(e))// Result: closure terima ralat
.unwrap_or_default()         // Default::default()

// TRANSFORM
.map(|v| ...)                // ubah Ok/Some
.map_err(|e| ...)            // ubah Err
.and_then(|v| ...)           // chain mungkin-fail
.or_else(|e| ...)            // fallback (Result; untuk Option: || ...)

// PROPAGATE
expr?                        // propagate kalau Err/None
.context("...")              // anyhow: tambah context
.with_context(|| "...")      // anyhow: lazy context

// CONVERT
.ok()                        // Result → Option (buang error)
.ok_or(err)                  // Option → Result
.ok_or_else(|| err)          // Option → Result (lazy)

// COLLECT
.collect::<Result<Vec<_>,_>>()  // Vec<Result> → Result<Vec>
.collect::<Option<Vec<_>>>()    // Vec<Option> → Option<Vec>
```

## Golden Rules

```
1. unwrap() dalam test = OK
2. unwrap() dalam prototype = OK (tandakan TODO)
3. unwrap() dalam production = BAHAYA (kecuali kes spesifik)
4. expect() > unwrap() bila terpaksa guna
5. ? dalam library code = sentiasa
6. ? dalam handler = dengan AppError yang impl IntoResponse
7. Error message yang baik = boleh debug tanpa source code
8. Tambah context pada setiap boundary (IO → Service → API)
9. Log error sebelum convert ke generic response
10. Fail fast dengan panic HANYA untuk programming errors/bugs
```

---

*unwrap() dan ? adalah alat yang berbeza untuk situasi berbeza.*
*Guna dengan sedar — tahu apa yang berlaku bila ralat muncul.*
*Error yang baik = debug yang mudah = production yang stabil.* 🦀
