# ⚙️ Configuration Management — Env, `.env`, Rahsia & Lapisan Config

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Serde (JSON/TOML)](serde.md), [Error Handling](error_handling.md)
>
> 🎯 **Anda akan boleh:**
> - baca env var dan bezakan nilai tiada dengan nilai salah
> - bina struct config bertaip yang disahkan semasa startup dan mengumpul semua ralat
> - guna `.env` dengan `dotenvy` dengan selamat
> - simpan rahsia dengan `secrecy` dan elak kebocoran melalui `Debug`
> - gabung config berlapis dengan `figment`
>
> ➡️ **Seterusnya:** [Web Security](web_security.md) · 🔗 **Berkaitan:** [Struktur Aplikasi](struktur_aplikasi.md), [Serde (JSON/TOML)](serde.md), [Web Security](web_security.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk: membaca pembolehubah persekitaran (env var), fail
> `.env` dengan `dotenvy`, struct config bertaip yang disahkan semasa startup, menyimpan
> rahsia dengan selamat (`secrecy`, `Debug` yang disorok), dan config berlapis dengan
> `figment`. Cara **mem-parse** format fail (TOML, JSON) ada dalam [Serde](serde.md);
> susun atur projek ada dalam [Struktur Aplikasi](struktur_aplikasi.md).

---

## 🎬 Senario: Tiga Persekitaran, Satu Binari

Aplikasi anda berjalan di tiga tempat: laptop pembangun, pelayan staging dan pelayan
production. Kodnya sama, tetapi setiap tempat perlukan pangkalan data, port dan tahap log
yang berbeza. Dalam sebulan, tiga perkara berlaku:

```text
Isnin     Seorang pembangun commit fail .env. Kata laluan DB production kini dalam sejarah git.
Rabu      Log production mencetak {:?} struct Config — termasuk DATABASE_URL dan kata laluannya.
Sabtu     Deploy baru. Health check lulus. Jam 2 pagi, permintaan pertama yang perlukan
          KUNCI_API membuat aplikasi panic: KUNCI_API tidak pernah ditetapkan di pelayan itu.
```

Ketiga-tiganya ialah masalah **config**, bukan logik perniagaan. Bab ini menunjukkan cara
Rust membantu anda mengelakkannya:

- config dibaca **sekali** semasa startup, disahkan, dan gagal **awal** dengan mesej jelas;
- rahsia disimpan dalam jenis yang tidak boleh dicetak secara tidak sengaja;
- nilai lalai, fail dan env var digabung dalam susunan yang jelas.

## 🤔 Fikir Dulu

1. `APP_PORT=lapan`. Kod anda membuat `.parse().ok().unwrap_or(8080)`. Apa yang berlaku, dan
   adakah itu yang anda mahu?
2. Kenapa `std::env::set_var` memerlukan blok `unsafe` dalam edition 2024?
3. Kalau `APP_PORT` sudah ditetapkan dalam sistem dan juga ada dalam `.env`, nilai mana yang
   menang?
4. Apa beza `env!("X")` dengan `std::env::var("X")`?

---

## 🗺️ Visual: Aliran Config

```text
 SUMBER (yang kemudian MENANG)                    STARTUP                     RUNTIME
 ─────────────────────────────                    ───────                     ───────
 1. nilai lalai dalam kod      ─┐
 2. fail config (app.toml)     ─┼─► gabung ─► parse ke struct ─► sahkan ─┬─► Arc<Config> dalam AppState
 3. env var (APP_PORT=…)       ─┤               bertaip          semua   │      ↓
    (.env hanya untuk dev)     ─┘                                medan   │   handler baca config.port
                                                                         │   (TIADA env::var di sini)
                                                                         └─► ✗ ralat: senarai SEMUA
                                                                               masalah, kemudian exit(1)
```

## 🛂 Analogi: Kaunter Pendaftaran

Config ialah borang yang diisi **sekali** di kaunter pendaftaran (startup). Kerani menyemak
setiap medan, dan memulangkan borang dengan **semua** kesilapan ditanda, bukan satu demi
satu. Hanya selepas borang lulus, anda diberi pas masuk (struct `Config`). Di dalam
bangunan, tiada siapa bertanya semula; mereka hanya melihat pas anda.

Membaca `std::env::var` di dalam handler pula seperti setiap bilik menyoal anda semula:
lambat, tidak konsisten, dan kesilapan hanya ditemui bila anda sampai ke bilik itu.

---

## Peta Pembelajaran

```text
Bab 1  → Env var: std::env::var, VarError, env! vs env::var
Bab 2  → Struct config bertaip: lalai untuk TIADA, ralat untuk SALAH
Bab 3  → Fail .env dengan dotenvy (dan perangkap muat separuh)
Bab 4  → Rahsia: secrecy, Debug yang disorok, apa yang tidak boleh dilog
Bab 5  → Config berlapis dengan figment
Bab 6  → Guna config dalam aplikasi: sekali, awal, dalam AppState
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 5 ralat
🏗️     → Makmal: Pemuat Config yang Mengumpul Semua Ralat
```

---

# BAB 1: Pembolehubah Persekitaran (Env Var) 🌍

## `std::env::var`

Setiap proses mempunyai senarai pasangan `NAMA=nilai` yang diwarisi daripada proses yang
memulakannya (terminal, systemd, pengurus servis Windows). Rust membacanya dengan
`std::env::var`, yang memulangkan `Result<String, VarError>`:

```rust
use std::env::{self, VarError};

fn main() {
    match env::var("DATABASE_URL") {
        Ok(_) => println!("DATABASE_URL ditetapkan"), // jangan cetak nilainya: ia rahsia
        Err(VarError::NotPresent) => println!("DATABASE_URL tidak ditetapkan"),
        Err(VarError::NotUnicode(_)) => println!("DATABASE_URL bukan teks UTF-8 yang sah"),
    }
}
```

Cara menetapkan env var semasa mencuba:

```text
PowerShell:   $env:DATABASE_URL = "mysql://app:rahsia@localhost/app"; cargo run
Bash:         DATABASE_URL="mysql://app:rahsia@localhost/app" cargo run
```

Nama env var adalah **case-sensitive** di Linux/macOS, tetapi tidak di Windows. Guna
huruf besar (`APP_PORT`) di mana-mana supaya selamat.

## Lalai untuk TIADA, Ralat untuk SALAH

Corak ini kelihatan kemas, tetapi menyembunyikan kesilapan:

```rust,noplayground
// ❌ APP_PORT=lapan → senyap-senyap guna 8080. Tiada siapa tahu config salah.
let port: u16 = std::env::var("APP_PORT").ok().and_then(|s| s.parse().ok()).unwrap_or(8080);
```

Nilai lalai patut digunakan bila pembolehubah **tiada**. Bila pembolehubah **ada tetapi
salah**, itu ralat yang patut menghentikan startup:

```rust
fn port_dari(teks: Option<String>) -> Result<u16, String> {
    match teks {
        None => Ok(8080),                     // tiada → lalai
        Some(t) => t                          // ada → mesti sah
            .trim()
            .parse()
            .map_err(|_| format!("APP_PORT: '{t}' bukan port yang sah")),
    }
}

fn main() {
    println!("{:?}", port_dari(None));
    println!("{:?}", port_dari(Some("9443".into())));
    println!("{:?}", port_dari(Some("lapan".into())));
    // Dalam aplikasi: port_dari(std::env::var("APP_PORT").ok())
}
```

Output:

```text
Ok(8080)
Ok(9443)
Err("APP_PORT: 'lapan' bukan port yang sah")
```

Perhatikan bahawa `port_dari` menerima `Option<String>`, bukan membaca env sendiri. Itu
menjadikannya mudah diuji tanpa mengubah env proses (lihat Bab 2 dan Ralat 1).

## `env!` vs `std::env::var`

| | `env!("X")` | `std::env::var("X")` |
|---|---|---|
| Dibaca bila | Semasa **compile** | Semasa **runtime** |
| Nilai disimpan | Dalam binari (sesiapa yang ada binari boleh membacanya) | Dalam memori proses sahaja |
| Kalau tiada | Build gagal | `Err(VarError::NotPresent)` |
| Guna untuk | Maklumat build: `env!("CARGO_PKG_VERSION")` | Config yang berbeza ikut pelayan |

```rust
fn main() {
    println!("Versi aplikasi: {}", env!("CARGO_PKG_VERSION")); // ditetapkan oleh Cargo
    println!("Commit: {}", option_env!("GIT_SHA").unwrap_or("tidak diketahui"));
}
```

**Jangan sekali-kali** gunakan `env!` untuk rahsia: nilainya tertanam dalam binari.

---

# BAB 2: Struct Config Bertaip 🧾

Daripada memanggil `env::var` di sana sini, kumpulkan semua config dalam satu struct, dan
bina struct itu dalam satu fungsi:

```rust,ignore
pub struct Config {
    pub port: u16,
    pub log_level: String,
    pub pool_saiz: u32,
    pub database_url: SecretString, // Bab 4
}

impl Config {
    pub fn muat(cari: impl Fn(&str) -> Option<String>) -> Result<Config, Vec<String>> {
        // baca, parse dan sahkan SETIAP medan; kumpul semua ralat
    }
}

// Dalam aplikasi:      Config::muat(|k| std::env::var(k).ok())
// Dalam ujian:         Config::muat(|k| peta_ujian.get(k).cloned())
```

Tiga keputusan reka bentuk di sini:

1. **Jenis sebenar, bukan `String`.** `port: u16` bermakna port yang tidak sah tidak boleh
   wujud selepas startup. Kod lain tidak perlu parse lagi.
2. **Kumpul semua ralat.** Pentadbir pelayan mahu melihat **semua** kesilapan dalam satu
   deploy, bukan membetulkan satu, deploy semula, dan baru nampak yang seterusnya. Ini
   sama seperti validasi borang dalam [Idiomatic Rust › Anti-Pattern #5](idiomatic_rust.md#anti-pattern-5-pulang-pada-ralat-pertama-dalam-validasi-borang).
3. **Sumber disuntik (`cari`).** Fungsi menerima "cara mencari nilai", bukan terus membaca
   env proses. Ujian boleh memberi `HashMap` sendiri, tanpa `set_var` yang `unsafe` dan
   berkongsi keadaan antara ujian yang berjalan serentak.

Pelaksanaan penuh ialah [Makmal](#-makmal-pemuat-config-yang-mengumpul-semua-ralat) bab ini.

**Apa yang patut disahkan semasa startup:**

- Medan wajib wujud (`DATABASE_URL`).
- Nombor dalam julat (port 1–65535, saiz pool 1–100).
- Format asas (URL bermula dengan `mysql://`, tahap log dikenali).
- Gabungan yang mustahil (production dengan DB `localhost`, mod debug di production).

Yang **tidak** perlu disahkan di sini: sama ada DB benar-benar boleh dihubungi. Itu tugas
langkah sambungan seterusnya, yang juga patut gagal semasa startup.

---

# BAB 3: Fail `.env` dengan `dotenvy` 📄

`.env` ialah fail teks `NAMA=nilai` yang dimuatkan ke dalam env proses semasa startup. Ia
memudahkan pembangunan: anda tidak perlu menetapkan 10 env var setiap kali membuka terminal.

```toml
[dependencies]
dotenvy = "0.15"
```

```text
.env.example   → COMMIT. Senarai semua pembolehubah, dengan nilai contoh yang palsu.
.env           → JANGAN commit. Nilai sebenar untuk laptop anda. Dalam .gitignore, tulis `.env*` dan
                 `!.env.example`: `.env` sahaja tidak mengabaikan `.env.production`.
production     → Tiada .env. Env var ditetapkan oleh pengurus servis (systemd, servis
                 Windows, platform kontena) atau sistem pengurusan rahsia.
```

## Tiga Tingkah Laku yang Perlu Anda Tahu

Semua di bawah diuji dengan `dotenvy` 0.15.7 dan fail `.env` berikut:

```text
APP_PORT=9000
NAMA_APP=dari-dotenv
```

**1. Env var yang sudah wujud TIDAK ditimpa.** Dengan `APP_PORT=7000` sudah ditetapkan
dalam terminal, `dotenvy::dotenv()` mengekalkan 7000:

```text
dimuat: .env
APP_PORT = Ok("7000")
NAMA_APP = Ok("dari-dotenv")
```

Ini memang disengajakan: config sebenar di pelayan sentiasa mengatasi `.env` yang
tertinggal secara tidak sengaja.

**2. Tiada fail `.env` ialah ralat "not found".** `dotenvy::dotenv()` memulangkan
`Err` dengan mesej `path not found`. Di production, itu keadaan biasa.

**3. Fail `.env` yang rosak dimuat SEPARUH.** Dengan baris kedua `RALAT BARIS` (tanpa `=`),
`APP_PORT=9000` sudah dimuat sebelum ralat ditemui:

```text
tiada .env: Error parsing line: 'RALAT BARIS', error at line index: 6
APP_PORT = Ok("9000")
NAMA_APP = Err(NotPresent)
```

Sebab itu corak biasa `dotenvy::dotenv().ok();` berbahaya: ia menelan ralat parse, dan
aplikasi berjalan dengan config separuh. Abaikan **hanya** ralat "not found":

```rust
fn muat_dotenv() -> Result<(), dotenvy::Error> {
    match dotenvy::dotenv() {
        Ok(_) => Ok(()),
        Err(e) if e.not_found() => Ok(()), // tiada .env: biasa di production
        Err(e) => Err(e),                  // .env ADA tetapi rosak: berhenti
    }
}

fn main() {
    if let Err(e) = muat_dotenv() {
        eprintln!("Ralat .env: {e}");
        std::process::exit(1);
    }
    println!("APP_PORT = {:?}", std::env::var("APP_PORT"));
}
```

Dengan fail rosak tadi, program ini mencetak `Ralat .env: Error parsing line: 'RALAT BARIS', error at line index: 6`
dan keluar dengan kod 1.

**Bila memanggilnya:** sekali, pada awal startup, sebelum config dibaca. `dotenvy` menulis
ke env proses (dengan `set_var`), jadi panggil seawal mungkin, sebelum anda memulakan thread
atau tugas lain yang mungkin membaca env (lihat [Di Bawah Tabir](#-di-bawah-tabir-apa-sebenarnya-berlaku)).

---

# BAB 4: Rahsia 🔐

Rahsia ialah nilai yang memberi akses: kata laluan DB, kunci API, kunci tandatangan JWT,
kunci sesi. Peraturan asas:

| Jangan | Kenapa | Buat |
|---|---|---|
| Commit `.env` atau rahsia dalam kod | Sejarah git kekal selama-lamanya, walaupun fail dipadam kemudian | `.gitignore`; kalau sudah ter-commit, **tukar rahsia itu** |
| `#[derive(Debug)]` pada struct yang ada rahsia | Satu `{:?}` dalam log mendedahkan semuanya | `SecretString`, atau `Debug` manual yang menyorok medan |
| Hantar rahsia sebagai argumen command line | Argumen proses boleh dilihat oleh pengguna lain (`ps`, Task Manager) | Env var atau fail dengan kebenaran terhad |
| Cetak nilai dalam mesej ralat config | Mesej ralat selalunya masuk ke log | Sebut **nama** medan sahaja |
| `env!("KUNCI")` | Nilai tertanam dalam binari | `std::env::var` semasa runtime |

## `secrecy::SecretString`

```toml
[dependencies]
secrecy = "0.10"
```

```rust
use secrecy::{ExposeSecret, SecretString};

#[derive(Debug)]
struct ConfigBocor {
    port: u16,
    database_url: String,
}

#[derive(Debug)]
struct ConfigSelamat {
    port: u16,
    database_url: SecretString,
}

fn main() {
    let url = "mysql://app:rahsia123@db/app";
    let a = ConfigBocor { port: 8080, database_url: url.into() };
    let b = ConfigSelamat { port: 8080, database_url: SecretString::from(url) };

    println!("{a:?}");
    println!("{b:?}");

    // Nilai sebenar hanya boleh diambil dengan panggilan yang jelas kelihatan:
    println!("port {}, URL {} aksara", b.port, b.database_url.expose_secret().len());
    let _ = (a.port, &a.database_url);
}
```

Output sebenar (`secrecy` 0.10.3):

```text
ConfigBocor { port: 8080, database_url: "mysql://app:rahsia123@db/app" }
ConfigSelamat { port: 8080, database_url: SecretBox<str>([REDACTED]) }
port 8080, URL 28 aksara
```

Apa yang `SecretString` beri:

- `Debug` menyorok nilainya, jadi `{:?}` dan `tracing::info!(?config)` selamat.
- Tiada `Display`, jadi `println!("{rahsia}")` ialah ralat **compile** (Ralat 3).
- `expose_secret()` mudah dicari dalam semakan kod: setiap tempat rahsia didedahkan
  kelihatan jelas.
- Memori dikosongkan (*zeroize*) bila nilai di-drop.

Tanpa crate tambahan, tulis `impl fmt::Debug` sendiri yang mencetak `"[DISOROK]"` untuk
medan rahsia. Itulah yang dibuat dalam makmal.

---

# BAB 5: Config Berlapis dengan `figment` 🧅

Untuk aplikasi kecil, env var sahaja sudah cukup. Bila config mula banyak dan bersarang
(contohnya senarai pelayan atau tetapan per modul), fail TOML lebih mudah dibaca. `figment`
menggabungkan beberapa sumber, dan sumber yang kemudian **menang**:

```toml
[dependencies]
figment = { version = "0.10", features = ["toml", "env"] }
serde = { version = "1", features = ["derive"] }
```

```rust
use figment::{
    Figment,
    providers::{Env, Format, Serialized, Toml},
};
use serde::{Deserialize, Serialize};

#[derive(Debug, Deserialize, Serialize)]
struct Config {
    port: u16,
    log_level: String,
    pool_saiz: u32,
}

impl Default for Config {
    fn default() -> Self {
        Config { port: 8080, log_level: "info".into(), pool_saiz: 10 }
    }
}

fn muat(fail: &str) -> Result<Config, figment::Error> {
    Figment::from(Serialized::defaults(Config::default())) // 1. nilai lalai dalam kod
        .merge(Toml::file(fail))                           // 2. fail (kalau ada)
        .merge(Env::prefixed("APP_"))                      // 3. env: APP_PORT, APP_LOG_LEVEL, ...
        .extract()
}

fn main() {
    match muat("fig/app.toml") {
        Ok(c) => println!("{c:?}"),
        Err(e) => println!("Ralat config: {e}"),
    }
}
```

Dengan `fig/app.toml`:

```toml
log_level = "debug"
pool_saiz = 20
```

Output sebenar (`figment` 0.10.19):

```text
Tanpa env var:            Config { port: 8080, log_level: "debug", pool_saiz: 20 }
APP_PORT=9443:            Config { port: 9443, log_level: "debug", pool_saiz: 20 }
APP_PORT=lapan:           Ralat config: invalid type: found string "lapan", expected u16 for key "PORT" in `APP_` environment variable(s)
fail fig/bad.toml dengan
pool_saiz = "dua puluh":  Ralat config: invalid type: found string "dua puluh", expected u32 for key "default.pool_saiz" in fig\bad.toml TOML file
```

Mesej ralat `figment` menyebut **dari sumber mana** nilai yang salah itu datang. Itu sangat
membantu bila config datang dari tiga tempat.

⚠️ `Toml::file` yang tidak wujud **diabaikan tanpa ralat**: tanpa fail, anda dapat
`Config { port: 8080, log_level: "info", pool_saiz: 10 }`. Salah eja nama fail = config
lalai secara senyap. Kalau fail itu wajib, semak `Path::new(fail).exists()` dahulu.

**Pembahagian yang disyorkan:** tetapan bukan rahsia dan bersarang dalam fail TOML (boleh
di-commit); rahsia dalam env var sahaja.

> Alternatif: crate `config` melakukan perkara yang sama (lalai, fail, env). Pilih satu
> untuk satu projek. Untuk aplikasi yang semua config-nya env var, struct tulisan sendiri
> seperti dalam makmal sudah memadai, tanpa kebergantungan tambahan.

---

# BAB 6: Guna Config dalam Aplikasi 🏗️

```rust,ignore
// src/lib.rs
pub async fn run() -> anyhow::Result<()> {
    muat_dotenv()?;                                          // 1. dev sahaja; ralat parse = berhenti
    let config = Config::muat(|k| std::env::var(k).ok())     // 2. baca + sahkan SEMUA medan
        .map_err(|ralat| anyhow::anyhow!("Config tidak sah:\n  {}", ralat.join("\n  ")))?;
    tracing::info!(?config, "config dimuat");                // 3. selamat: rahsia disorok

    let pool = sambung_db(config.database_url.expose_secret()).await?;   // 4. gagal awal juga
    let state = AppState { config: Arc::new(config), pool };
    // ... bina router dengan state, kemudian serve
    Ok(())
}
```

Peraturan:

- **Sekali, awal.** Semua env var dibaca dalam satu fungsi semasa startup. Kalau ada yang
  salah, aplikasi tidak pernah mula menerima permintaan, dan deploy itu dikesan serta-merta.
- **Dalam `AppState`, bukan global.** Handler menerima config melalui state
  (`State(state): State<AppState>`), jadi ujian boleh memberi config sendiri. Lihat
  [Axum Guide](axum_guide.md).
- **Jangan baca `env::var` dalam handler.** Setiap panggilan membaca env proses semula, nilai
  boleh berbeza antara permintaan, dan kesilapan hanya muncul bila laluan itu dilawati.
- **Jangan muat config wajib secara malas (`LazyLock`).** `LazyLock` hanya menilai kali
  pertama ia digunakan, jadi nilai yang hilang lulus startup dan health check (Ralat 5).

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Bila | Apa berlaku |
|---|---|
| **Proses bermula** | Sistem pengendalian menyalin blok env proses induk ke proses baru. Perubahan pada env induk selepas itu **tidak** dilihat; servis perlu dimulakan semula |
| **`env::var`** | Membaca blok env proses pada setiap panggilan, kemudian menyemak nilai itu UTF-8 yang sah |
| **`dotenvy::dotenv()`** | Membaca fail baris demi baris dan memanggil `set_var` untuk setiap nama yang belum wujud. Berhenti pada baris rosak pertama (baris sebelumnya sudah ditetapkan) |
| **`env!`** | Compiler membaca env **mesin build** dan menanam rentetan itu dalam binari |
| **`SecretString` di-drop** | Kandungan memori ditulis semula dengan sifar sebelum dibebaskan |

Butiran yang patut anda tahu:

1. **Kenapa `set_var` `unsafe` sejak edition 2024.** Pada kebanyakan sistem Unix, membaca dan
   menulis env proses dari dua thread serentak ialah *undefined behaviour*: fungsi C `getenv`
   dan `setenv` tidak selamat untuk thread, dan library C (contohnya resolver DNS) membaca
   env tanpa kunci Rust. Rust tidak dapat menjamin tiada thread lain sedang membaca, jadi
   tanggungjawab itu dipindahkan kepada anda melalui `unsafe`. Implikasinya: jangan ubah env
   semasa runtime; suntik nilai seperti dalam Bab 2.
2. **`VarError::NotUnicode` membawa nilai mentah.** `Display` untuk varian itu mencetak
   nilainya (`environment variable was not valid unicode: {:?}`). Untuk rahsia, jangan
   rantaikan `VarError` terus ke dalam mesej ralat; tulis mesej sendiri yang hanya menyebut
   nama pembolehubah.
3. **`env::var(k).ok()` menyamakan "bukan UTF-8" dengan "tiada".** Untuk config biasa itu
   boleh diterima. Kalau anda perlu membezakannya, `match` pada `VarError` seperti Bab 1.
4. **`#[tokio::main]` sudah memulakan thread runtime sebelum badan `main` berjalan.** Thread
   itu tidak membaca env sendiri, jadi memanggil `dotenvy` di awal `run()` ialah amalan biasa.
   Yang perlu dielakkan ialah menulis env selepas tugas lain mula berjalan.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output ralat compile di bawah ialah output sebenar `cargo build` dengan rustc 1.100.1,
edition 2024, pada Windows. Setiap contoh ialah fail `src\bin\…` dalam projek ujian.

## Ralat 1: E0133 — `set_var` perlukan `unsafe`

```rust,compile_fail,E0133
fn main() {
    std::env::set_var("APP_PORT", "8080");
    println!("{:?}", std::env::var("APP_PORT"));
}
```

```text
error[E0133]: call to unsafe function `set_var` is unsafe and requires unsafe block
 --> src\bin\e_setvar.rs:2:5
  |
2 |     std::env::set_var("APP_PORT", "8080");
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ call to unsafe function
  |
  = note: consult the function's documentation for information on how to avoid undefined behavior
```

**Kenapa:** lihat Di Bawah Tabir, perkara 1. Kod yang biasanya mencetuskan ralat ini ialah
ujian yang cuba "menetapkan config" sebelum memanggil fungsi.

**Betulkan:** jangan ubah env. Beri nilai terus kepada fungsi:

```rust
fn port_dari(teks: Option<String>) -> Result<u16, String> {
    match teks {
        None => Ok(8080),
        Some(t) => t.trim().parse().map_err(|_| format!("APP_PORT: '{t}' tidak sah")),
    }
}

fn main() {
    // Ujian: tiada set_var, tiada unsafe, tiada keadaan dikongsi antara ujian
    assert_eq!(port_dari(Some("9000".into())), Ok(9000));
    assert_eq!(port_dari(None), Ok(8080));
    println!("ok");
}
```

## Ralat 2: E0284 — `parse()` tidak tahu jenis sasaran

```rust,compile_fail,E0284
fn main() {
    let port = std::env::var("APP_PORT").unwrap_or("8080".to_string()).parse().unwrap();
    println!("Port: {port}");
}
```

Output (laluan ke sumber `std` dipendekkan kepada `…\library`):

```text
error[E0284]: type annotations needed
    --> src\bin\e_parse.rs:2:9
     |
   2 |     let port = std::env::var("APP_PORT").unwrap_or("8080".to_string()).parse().unwrap();
     |         ^^^^                                                           ----- type must be known at this point
     |
     = note: cannot satisfy `<_ as FromStr>::Err == _`
     = note: the type must also implement `FromStr`
note: required by a bound in `core::str::<impl str>::parse`
    --> …\library/core\src\str\mod.rs:2776:21
     |
 131 | impl str {
...
2776 |     pub fn parse<F: FromStr>(&self) -> Result<F, F::Err> {
     |                     ^^^^^^^ required by this bound in `core::str::<impl str>::parse`
help: consider giving `port` an explicit type
     |
   2 |     let port: /* Type */ = std::env::var("APP_PORT").unwrap_or("8080".to_string()).parse().unwrap();
     |             ++++++++++++
```

**Kenapa:** `parse` boleh menghasilkan apa-apa jenis yang melaksanakan `FromStr`. `u16`?
`i64`? `IpAddr`? Compiler tidak meneka.

**Betulkan:** tulis jenisnya, dan sekali gus elak `unwrap` pada input luar:

```rust
fn main() {
    let teks = std::env::var("APP_PORT").unwrap_or_else(|_| "8080".to_string());
    let port: u16 = match teks.trim().parse() {
        Ok(p) => p,
        Err(_) => {
            eprintln!("APP_PORT: '{teks}' bukan port yang sah");
            std::process::exit(1);
        }
    };
    println!("Port: {port}");
}
```

## Ralat 3: E0277 — `SecretString` tidak boleh dicetak

```rust,compile_fail,E0277
use secrecy::SecretString;

fn main() {
    let kata_laluan = SecretString::from("rahsia123");
    println!("Sambung dengan kata laluan {kata_laluan}");
}
```

```text
error[E0277]: `SecretBox<str>` doesn't implement `std::fmt::Display`
 --> src\bin\e_secret.rs:5:42
  |
5 |     println!("Sambung dengan kata laluan {kata_laluan}");
  |                                          ^^^^^^^^^^^^^ `SecretBox<str>` cannot be formatted with the default formatter
  |
  = help: the trait `std::fmt::Display` is not implemented for `SecretBox<str>`
  = note: in format strings you may be able to use `{:?}` (or `{:#?}` for pretty-print) instead
```

**Ini bukan pepijat: inilah perlindungannya.** Jangan "betulkan" dengan
`expose_secret()` dalam `println!`. Dedahkan nilai hanya di tempat ia benar-benar diperlukan,
seperti fungsi yang membuka sambungan DB. Cadangan compiler untuk guna `{:?}` selamat di sini:
ia mencetak `SecretBox<str>([REDACTED])`.

## Ralat 4: `env!` — pembolehubah tiada semasa compile

```rust,compile_fail,noplayground
fn main() {
    let kunci = env!("KUNCI_API_YANG_TIADA");
    println!("{kunci}");
}
```

```text
error: environment variable `KUNCI_API_YANG_TIADA` not defined at compile time
 --> src\bin\e_envmacro.rs:2:17
  |
2 |     let kunci = env!("KUNCI_API_YANG_TIADA");
  |                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  |
  = help: use `std::env::var("KUNCI_API_YANG_TIADA")` to read the variable at run time
```

(Blok ini ditag `ignore` kerana keputusannya bergantung pada env mesin yang membina buku.)

**Kenapa:** `env!` dinilai semasa build. Ikut cadangan compiler: config dan rahsia dibaca
semasa runtime dengan `std::env::var`. Lebih teruk daripada ralat ini ialah bila build
**berjaya** kerana pembolehubah itu kebetulan ada di mesin build: rahsia kini tertanam dalam
binari.

## Ralat 5: config wajib dimuat secara malas — panic berjam-jam selepas deploy

Kod ini compile tanpa amaran:

```rust,should_panic
use std::sync::LazyLock;

static KUNCI_API: LazyLock<String> = LazyLock::new(|| {
    std::env::var("KUNCI_API").expect("KUNCI_API mesti ditetapkan")
});

fn main() {
    println!("Pelayan dimulakan. Health check: OK");
    // ... beberapa jam kemudian, permintaan pertama yang memerlukan kunci itu:
    println!("Panjang kunci: {}", KUNCI_API.len());
}
```

Output sebenar tanpa `KUNCI_API`:

```text
Pelayan dimulakan. Health check: OK

thread 'main' (63404) panicked at src\bin\r_lazy.rs:4:32:
KUNCI_API mesti ditetapkan: NotPresent
```

**Kenapa:** `LazyLock` menilai kali pertama ia digunakan, bukan semasa startup. Deploy
kelihatan berjaya; kegagalan muncul kemudian, pada pengguna sebenar.

**Betulkan:** baca semua config wajib dalam `Config::muat` semasa startup, dan simpan dalam
`AppState`. Aplikasi yang tidak lengkap config-nya tidak sepatutnya mula sama sekali.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …`.parse().ok().unwrap_or(lalai)` | Nilai salah (`lapan`) diganti lalai tanpa sesiapa tahu | Lalai untuk **tiada**, ralat untuk **salah** (Bab 1) |
| …`dotenvy::dotenv().ok()` dengan `.env` rosak | Config dimuat **separuh**, tiada ralat | Abaikan hanya `e.not_found()` (Bab 3) |
| …ada `APP_PORT` dalam sistem dan dalam `.env` | Nilai sistem menang; `.env` tidak menimpa | Ini yang anda mahu: pelayan mengatasi fail dev |
| …`#[derive(Debug)]` pada `Config` yang ada kata laluan | `{:?}` mencetak kata laluan ke log | `SecretString` atau `Debug` manual |
| …ter-commit `.env` | Rahsia kekal dalam sejarah git walaupun fail dipadam | **Tukar rahsia** itu, kemudian bersihkan sejarah kalau perlu |
| …salah eja nama fail dalam `Toml::file` | `figment` mengabaikannya; config lalai digunakan senyap | Semak fail wujud kalau ia wajib |
| …ubah env selepas servis berjalan | Proses tidak nampak perubahan itu | Mulakan semula servis |
| …baca `env::var` dalam setiap handler | Kerja berulang, nilai boleh berubah antara permintaan, ralat lambat dikesan | Satu `Config` dalam `AppState` |

---

# 🏗️ Makmal: Pemuat Config yang Mengumpul Semua Ralat

> 🎯 **Objektif:** bina `Config::muat` yang membaca dari sumber yang disuntik, mengguna
> nilai lalai hanya bila medan tiada, mengumpul **semua** ralat, dan tidak pernah mencetak
> rahsia. Hanya `std`; tiada crate.

**Peraturan:**

| Pembolehubah | Wajib? | Lalai | Peraturan |
|---|---|---|---|
| `APP_ENV` | Tidak | `development` | `development` atau `production` (abaikan huruf besar/kecil) |
| `APP_PORT` | Tidak | `8080` | Nombor `u16`, bukan 0 |
| `POOL_SAIZ` | Tidak | `10` | 1–100 |
| `DATABASE_URL` | **Ya** | — | Bermula dengan `mysql://`; di production tidak boleh mengandungi `localhost`. Mesej ralat tidak boleh memaparkan nilainya |

**Kod permulaan.** Kod ini compile, tetapi panic bila dijalankan sehingga setiap `todo!()`
diganti.

```rust
use std::collections::HashMap;
use std::fmt;

#[derive(Debug, Clone, Copy, PartialEq)]
enum Persekitaran {
    Development,
    Production,
}

struct Config {
    persekitaran: Persekitaran,
    port: u16,
    database_url: String, // rahsia: mengandungi kata laluan
    pool_saiz: u32,
}

impl fmt::Debug for Config {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        // Tugasan 1: cetak semua medan, tetapi database_url sebagai "[DISOROK]"
        let _ = (f, self.persekitaran, self.port, &self.database_url, self.pool_saiz);
        todo!()
    }
}

/// Nombor pilihan: tiada → nilai lalai; ada tetapi tidak sah → catat ralat.
fn nombor<T: std::str::FromStr>(
    cari: &impl Fn(&str) -> Option<String>,
    kunci: &str,
    lalai: T,
    ralat: &mut Vec<String>,
) -> T {
    // Tugasan 2
    let _ = (cari, kunci, ralat);
    let _ = lalai;
    todo!()
}

fn muat(cari: impl Fn(&str) -> Option<String>) -> Result<Config, Vec<String>> {
    // Tugasan 3: baca dan sahkan setiap medan; kumpul SEMUA ralat
    let _ = (Persekitaran::Development, Persekitaran::Production);
    let mut ralat = Vec::new();
    let _port: u16 = nombor(&cari, "APP_PORT", 8080, &mut ralat);
    todo!()
}

fn main() {
    // Tugasan 4: jalankan tiga senario dan cetak hasilnya (lihat output yang dijangka)
    let env: HashMap<&str, &str> = [("DATABASE_URL", "mysql://app:rahsia123@localhost/app")]
        .into_iter()
        .collect();
    match muat(|k| env.get(k).map(|v| v.to_string())) {
        Ok(config) => println!("{config:?} ({} aksara)", config.database_url.len()),
        Err(senarai) => println!("{senarai:?}"),
    }
}
```

**Tugasan:**

1. `impl Debug`: guna `f.debug_struct("Config").field(...)`, dengan `&"[DISOROK]"` untuk URL.
2. `nombor`: `None` → `lalai`. `Some(teks)` → `teks.trim().parse()`; kalau gagal, tolak
   mesej `"{kunci}: '{teks}' bukan nombor yang sah"` ke `ralat` dan pulangkan `lalai`.
3. `muat`: ikut jadual peraturan. Jangan `return` pada ralat pertama.
4. `main`: jalankan tiga senario: laptop pembangun (hanya `DATABASE_URL` localhost); config
   bersepah (`APP_ENV=staging`, `APP_PORT=lapan`, `POOL_SAIZ=0`, tiada `DATABASE_URL`);
   production tersilap (`APP_ENV=PRODUCTION`, `APP_PORT=443`, `DATABASE_URL` localhost).

**Output yang dijangka:**

```text
== Laptop pembangun
  OK: Config { persekitaran: Development, port: 8080, database_url: "[DISOROK]", pool_saiz: 10 }
  sambung DB dengan URL 35 aksara
== Config bersepah
  ✗ APP_ENV: 'staging' tidak dikenali (development atau production)
  ✗ APP_PORT: 'lapan' bukan nombor yang sah
  ✗ POOL_SAIZ: 0 di luar julat 1–100
  ✗ DATABASE_URL: wajib ditetapkan
== Production tersilap
  ✗ DATABASE_URL: production tidak boleh guna localhost
```

<details>
<summary>💡 Petunjuk 1 — APP_ENV</summary>

`let app_env = cari("APP_ENV").unwrap_or_else(|| "development".to_string());` kemudian
`match app_env.to_ascii_lowercase().as_str() { ... }`. Untuk nilai tidak dikenali, catat
ralat dan teruskan dengan `Development` supaya semakan medan lain masih berjalan.
</details>

<details>
<summary>💡 Petunjuk 2 — senario dalam main</summary>

Simpan setiap senario sebagai `(&str, &[(&str, &str)])`, kemudian
`let env: HashMap<&str, &str> = pasangan.iter().copied().collect();`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::collections::HashMap;
use std::fmt;

#[derive(Debug, Clone, Copy, PartialEq)]
enum Persekitaran {
    Development,
    Production,
}

struct Config {
    persekitaran: Persekitaran,
    port: u16,
    database_url: String, // rahsia: mengandungi kata laluan
    pool_saiz: u32,
}

impl fmt::Debug for Config {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Config")
            .field("persekitaran", &self.persekitaran)
            .field("port", &self.port)
            .field("database_url", &"[DISOROK]")
            .field("pool_saiz", &self.pool_saiz)
            .finish()
    }
}

/// Nombor pilihan: tiada → nilai lalai; ada tetapi tidak sah → catat ralat.
fn nombor<T: std::str::FromStr>(
    cari: &impl Fn(&str) -> Option<String>,
    kunci: &str,
    lalai: T,
    ralat: &mut Vec<String>,
) -> T {
    match cari(kunci) {
        None => lalai,
        Some(teks) => match teks.trim().parse() {
            Ok(n) => n,
            Err(_) => {
                ralat.push(format!("{kunci}: '{teks}' bukan nombor yang sah"));
                lalai
            }
        },
    }
}

fn muat(cari: impl Fn(&str) -> Option<String>) -> Result<Config, Vec<String>> {
    let mut ralat = Vec::new();

    let app_env = cari("APP_ENV").unwrap_or_else(|| "development".to_string());
    let persekitaran = match app_env.to_ascii_lowercase().as_str() {
        "development" => Persekitaran::Development,
        "production" => Persekitaran::Production,
        _ => {
            ralat.push(format!("APP_ENV: '{app_env}' tidak dikenali (development atau production)"));
            Persekitaran::Development
        }
    };

    let port: u16 = nombor(&cari, "APP_PORT", 8080, &mut ralat);
    if port == 0 {
        ralat.push("APP_PORT: mesti antara 1 dan 65535".to_string());
    }

    let pool_saiz: u32 = nombor(&cari, "POOL_SAIZ", 10, &mut ralat);
    if !(1..=100).contains(&pool_saiz) {
        ralat.push(format!("POOL_SAIZ: {pool_saiz} di luar julat 1–100"));
    }

    // Mesej ralat untuk DATABASE_URL TIDAK memaparkan nilainya: ia rahsia.
    let database_url = cari("DATABASE_URL").unwrap_or_default();
    if database_url.is_empty() {
        ralat.push("DATABASE_URL: wajib ditetapkan".to_string());
    } else if !database_url.starts_with("mysql://") {
        ralat.push("DATABASE_URL: mesti bermula dengan mysql://".to_string());
    } else if persekitaran == Persekitaran::Production && database_url.contains("localhost") {
        ralat.push("DATABASE_URL: production tidak boleh guna localhost".to_string());
    }

    if ralat.is_empty() {
        Ok(Config { persekitaran, port, database_url, pool_saiz })
    } else {
        Err(ralat)
    }
}

fn main() {
    let senario: [(&str, &[(&str, &str)]); 3] = [
        ("Laptop pembangun", &[("DATABASE_URL", "mysql://app:rahsia123@localhost/app")]),
        ("Config bersepah", &[("APP_ENV", "staging"), ("APP_PORT", "lapan"), ("POOL_SAIZ", "0")]),
        (
            "Production tersilap",
            &[
                ("APP_ENV", "PRODUCTION"),
                ("APP_PORT", "443"),
                ("DATABASE_URL", "mysql://app:rahsia123@localhost/app"),
            ],
        ),
    ];

    for (nama, pasangan) in senario {
        let env: HashMap<&str, &str> = pasangan.iter().copied().collect();
        println!("== {nama}");
        match muat(|k| env.get(k).map(|v| v.to_string())) {
            Ok(config) => {
                println!("  OK: {config:?}");
                // Hanya kod sambungan DB yang menyentuh nilai sebenar:
                println!("  sambung DB dengan URL {} aksara", config.database_url.len());
            }
            Err(senarai) => {
                for r in senarai {
                    println!("  ✗ {r}");
                }
            }
        }
    }
    // Dalam aplikasi sebenar: muat(|k| std::env::var(k).ok())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn dari(pasangan: &[(&str, &str)]) -> impl Fn(&str) -> Option<String> {
        let env: HashMap<String, String> =
            pasangan.iter().map(|(k, v)| (k.to_string(), v.to_string())).collect();
        move |k| env.get(k).cloned()
    }

    #[test]
    fn nilai_lalai_digunakan() {
        let c = muat(dari(&[("DATABASE_URL", "mysql://u:p@db/app")])).unwrap();
        assert_eq!(c.port, 8080);
        assert_eq!(c.pool_saiz, 10);
        assert_eq!(c.persekitaran, Persekitaran::Development);
    }

    #[test]
    fn semua_ralat_dikumpul() {
        let r = muat(dari(&[("APP_PORT", "lapan"), ("POOL_SAIZ", "0")])).unwrap_err();
        assert_eq!(r.len(), 3); // APP_PORT, POOL_SAIZ, DATABASE_URL
    }

    #[test]
    fn debug_tidak_membocorkan_rahsia() {
        let c = muat(dari(&[("DATABASE_URL", "mysql://u:rahsia123@db/app")])).unwrap();
        assert!(!format!("{c:?}").contains("rahsia123"));
    }
}
```

`cargo test` → `test result: ok. 3 passed`. Ujian tidak menyentuh env proses langsung,
jadi boleh berjalan serentak tanpa saling mengganggu.

**Kenapa begini:**

- `cari` disuntik, jadi `main` sebenar memberi `|k| std::env::var(k).ok()` dan ujian memberi
  `HashMap`.
- Satu `Vec<String>` mengumpul semua masalah; pentadbir membetulkan semuanya dalam satu deploy.
- `Debug` manual menjamin `{:?}` tidak pernah mendedahkan URL, dan ujian ketiga mengunci
  janji itu supaya perubahan masa depan tidak memecahkannya tanpa disedari.
</details>

## 🏆 Cabaran

1. **Tukar ke `SecretString`.** Ganti `database_url: String` dengan `secrecy::SecretString`
   dan buang `Debug` manual. Apa yang perlu diubah dalam `main` dan ujian?
2. **Fail `.env`.** Panggil `muat_dotenv()` (Bab 3) sebelum `muat`, dan buktikan dengan
   fail rosak bahawa aplikasi berhenti.
3. **Tahap log.** Tambah `LOG_LEVEL` (lalai `info`; hanya `error`, `warn`, `info`, `debug`,
   `trace`). Simpan sebagai `enum`, bukan `String`.
4. **figment.** Tulis semula `muat` dengan `figment` (lalai → `app.toml` → `APP_`), kemudian
   bandingkan mesej ralatnya dengan versi tulisan sendiri.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Buang `impl fmt::Debug for Config` dan `use std::fmt`, kemudian:

```rust,ignore
use secrecy::{ExposeSecret, SecretString};

#[derive(Debug)]
struct Config {
    persekitaran: Persekitaran,
    port: u16,
    database_url: SecretString,
    pool_saiz: u32,
}
```

| Tempat | Perubahan |
|---|---|
| hujung `muat` | `Ok(Config { persekitaran, port, database_url: SecretString::from(database_url), pool_saiz })` |
| `main` | `config.database_url.expose_secret().len()` |
| ujian | tiada |

Output `{:?}` kini `database_url: SecretBox<str>([REDACTED])`. Compiler juga mula menegur bahawa tiga medan lain tidak pernah dibaca: ia mengabaikan `Debug` yang di-derive. Amaran itu hilang apabila aplikasi sebenar menggunakannya.

Semakan dalam `muat` masih menggunakan `String` biasa. Nilai itu dibungkus di baris terakhir, selepas semua semakan selesai.

Ujian ketiga patut dikekalkan walaupun ia nampak berlebihan. Ia menguji **janji** ("rahsia tidak keluar melalui `{:?}`"), bukan cara janji itu ditepati. Jika seseorang menukar medan itu kembali kepada `String`, ujian itu gagal.

Kelebihan sebenar muncul apabila medan ditambah. Dengan `Debug` manual, medan rahsia baharu selamat hanya jika anda ingat menyoroknya. Dengan `SecretString`, jenisnya yang mengingat.

</details>

<details><summary>Jawapan 2</summary>

Salin `muat_dotenv` daripada [Bab 3](#tiga-tingkah-laku-yang-perlu-anda-tahu), dan baca env sebenar:

```rust,ignore
fn main() {
    if let Err(e) = muat_dotenv() {
        eprintln!("Ralat .env: {e}");
        std::process::exit(1);
    }
    match muat(|k| std::env::var(k).ok()) {
        Ok(config) => println!("OK: {config:?}"),
        Err(senarai) => {
            for r in senarai {
                eprintln!("✗ {r}");
            }
            std::process::exit(1);
        }
    }
}
```

Fail `.env` yang rosak pada baris kedua:

```text
DATABASE_URL=mysql://app:rahsia123@localhost/app
RALAT BARIS
POOL_SAIZ=50
```

```text
Ralat .env: Error parsing line: 'RALAT BARIS', error at line index: 6
```

Kod keluarnya 1. Sekarang tukar `muat_dotenv()` kepada `dotenvy::dotenv().ok();` dan jalankan semula:

```text
OK: Config { persekitaran: Development, port: 8080, database_url: "[DISOROK]", pool_saiz: 10 }
```

Aplikasi bermula dengan 10 sambungan, bukan 50, dan tiada sesiapa diberitahu. Semakan dalam `muat` tidak boleh menangkapnya: baginya, `POOL_SAIZ` memang tiada, dan lalai ialah jawapan yang betul.

Satu perkara lagi: mesej dotenvy memaparkan **isi** baris yang rosak. Jika baris itu ialah `DATABASE_URL mysql://app:rahsia123@…` tanpa `=`, kata laluan masuk ke log. Untuk mengelakkannya, cetak mesej sendiri bagi varian `dotenvy::Error::LineParse(..)`.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
#[derive(Debug, Clone, Copy, PartialEq)]
enum TahapLog {
    Error,
    Warn,
    Info,
    Debug,
    Trace,
}

impl std::str::FromStr for TahapLog {
    type Err = ();

    fn from_str(teks: &str) -> Result<Self, ()> {
        Ok(match teks.trim().to_ascii_lowercase().as_str() {
            "error" => TahapLog::Error,
            "warn" => TahapLog::Warn,
            "info" => TahapLog::Info,
            "debug" => TahapLog::Debug,
            "trace" => TahapLog::Trace,
            _ => return Err(()),
        })
    }
}
```

Dalam `muat`, sebelum `if ralat.is_empty()`:

```rust,ignore
    let tahap_log = match cari("LOG_LEVEL") {
        None => TahapLog::Info,
        Some(teks) => teks.parse().unwrap_or_else(|()| {
            ralat.push(format!("LOG_LEVEL: '{teks}' tidak dikenali (error, warn, info, debug atau trace)"));
            TahapLog::Info
        }),
    };
```

Tambah `tahap_log: TahapLog` pada `Config`, dan satu `.field("tahap_log", &self.tahap_log)` dalam `Debug`.

`nombor` boleh menghurai apa-apa jenis dengan `FromStr`, jadi `nombor(&cari, "LOG_LEVEL", TahapLog::Info, &mut ralat)` compile. Tetapi mesejnya ialah `'bising' bukan nombor yang sah`, dan itu mengelirukan pentadbir.

Dengan `String`, `LOG_LEVEL=wrn` diterima semasa startup, dan masalahnya hanya muncul di tempat ia digunakan. Dengan `enum`, nilai yang salah tidak boleh wujud selepas `muat`, dan setiap `match` pada tahap itu mesti lengkap.

Had cara ini: `tracing-subscriber` menerima penapis seperti `info,sqlx=warn`, dan `enum` ini tidak. Jika anda memerlukannya, simpan `EnvFilter` yang sudah dihurai. Prinsipnya sama: hurai semasa startup.

</details>

<details><summary>Jawapan 4</summary>

Hanya `APP_ENV` dan `APP_PORT` bermula dengan `APP_`. Dua yang lain perlu disebut namanya:

```rust,ignore
use figment::{Figment, providers::{Env, Format, Serialized, Toml}};
use serde::Deserialize;

#[derive(Debug, Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "lowercase")]
enum Persekitaran {
    Development,
    Production,
}

#[derive(Deserialize)]
struct Config {
    #[serde(rename = "env")] // APP_ENV tanpa awalan
    persekitaran: Persekitaran,
    port: u16,
    database_url: String,
    pool_saiz: u32,
}

fn muat(fail: &str) -> Result<Config, figment::Error> {
    Figment::new()
        .merge(Serialized::default("env", "development"))
        .merge(Serialized::default("port", 8080))
        .merge(Serialized::default("pool_saiz", 10))
        .merge(Toml::file(fail))
        .merge(Env::prefixed("APP_"))
        .merge(Env::raw().only(&["POOL_SAIZ", "DATABASE_URL"]))
        .extract()
}
```

Config bersepah yang sama (`APP_ENV=staging`, `APP_PORT=lapan`, `POOL_SAIZ=0`, tiada `DATABASE_URL`):

```text
unknown variant: found `staging`, expected ``development` or `production`` for key "ENV" in `APP_` environment variable(s)
```

| | Tulisan sendiri | figment |
|---|---|---|
| Ralat yang dilaporkan | keempat-empatnya | **satu**. Betulkan, jalankan semula, jumpa yang berikutnya |
| Dari mana nilai itu datang | tidak disebut | disebut: env atau nama fail |
| `POOL_SAIZ=0` | ditolak | **diterima**: 0 ialah `u32` yang sah |
| production dengan `localhost` | ditolak | diterima |
| `APP_ENV=PRODUCTION` | diterima | ditolak: hanya huruf kecil |
| Fail TOML dan medan bersarang | anda tulis | percuma |

figment menyemak **jenis**, bukan peraturan anda. Selepas `extract()`, anda masih memerlukan fungsi `sahkan(&Config) -> Vec<String>` bagi julat dan `localhost`, dan fungsi itu boleh mengumpul semua ralatnya.

Satu perangkap: figment meneka jenis nilai env. `DATABASE_URL=123456` ditolak dengan `found unsigned int`, kerana ia dibaca sebagai nombor. Kata laluan yang semuanya digit akan terkena perkara yang sama, dan mesej ralat itu memaparkan nilainya. Dalam env, tulis `"123456"` bersama petikannya.

Pilih figment apabila config mempunyai beberapa sumber atau medan bersarang. Untuk empat pembolehubah env, versi tulisan sendiri memberi mesej yang lebih baik tanpa crate tambahan.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `APP_PORT=7000` ditetapkan dalam terminal, dan `.env` mengandungi
`APP_PORT=9000`. Selepas `dotenvy::dotenv()`, apa nilai `APP_PORT`?

- A) 9000  B) 7000  C) Ralat konflik  D) Bergantung pada susunan baris

<details><summary>Jawapan</summary>

**B.** `dotenvy::dotenv()` tidak menimpa env var yang sudah wujud (diuji dengan 0.15.7).
</details>

**2. Pilihan berganda.** Yang mana sesuai untuk `env!`?

- A) `DATABASE_URL`  B) `JWT_SECRET`  C) `CARGO_PKG_VERSION`  D) `APP_PORT`

<details><summary>Jawapan</summary>

**C.** Ia maklumat build. A dan B ialah rahsia (akan tertanam dalam binari). D berbeza ikut
pelayan, jadi patut dibaca semasa runtime.
</details>

**3. Ramal output.** Apa yang dicetak?

```rust
fn port_dari(teks: Option<&str>) -> Result<u16, String> {
    match teks {
        None => Ok(8080),
        Some(t) => t.trim().parse().map_err(|_| format!("'{t}' tidak sah")),
    }
}

fn main() {
    println!("{:?}", port_dari(Some(" 443 ")));
    println!("{:?}", port_dari(Some("70000")));
    println!("{:?}", port_dari(None));
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
Ok(443)
Err("'70000' tidak sah")
Ok(8080)
```

`trim()` membuang ruang. 70000 melebihi had `u16` (65535), jadi `parse` gagal.
</details>

**4. Cari bug.** Kod ini lulus semua ujian di laptop, tetapi seorang pentadbir melaporkan
kata laluan DB muncul dalam log production. Di mana?

```rust,ignore
#[derive(Debug, Clone)]
pub struct Config {
    pub port: u16,
    pub database_url: String,
}

pub async fn run() -> anyhow::Result<()> {
    let config = Config::muat(|k| std::env::var(k).ok())
        .map_err(|ralat| anyhow::anyhow!("Config tidak sah:\n  {}", ralat.join("\n  ")))?;
    tracing::info!(?config, "config dimuat");
    // ...
}
```

<details><summary>Jawapan</summary>

`#[derive(Debug)]` mencetak `database_url` penuh, dan `tracing::info!(?config)` menggunakan
`Debug`. Guna `SecretString` untuk medan itu, atau `impl Debug` manual. Tambah ujian
"debug tidak membocorkan rahsia" seperti dalam makmal.
</details>

**5. Terangkan.** Kenapa `std::env::set_var` `unsafe` dalam edition 2024, sedangkan
`std::env::var` tidak?

<details><summary>Jawapan</summary>

Menulis env semasa thread lain membaca ialah *undefined behaviour* pada kebanyakan sistem
Unix, kerana `getenv`/`setenv` dalam C tidak selamat untuk thread dan library C membaca env
tanpa melalui kunci Rust. Rust tidak dapat membuktikan tiada pembaca serentak, jadi
penulisan memerlukan `unsafe`. Membaca sahaja (dari Rust) dilindungi oleh kunci dalaman
Rust, jadi selamat.
</details>

**6. Senario.** Pasukan anda mahu "mudah": setiap handler memanggil
`std::env::var("KUNCI_API")` bila perlu. Berikan dua sebab untuk tidak berbuat begitu.

<details><summary>Jawapan</summary>

1. Kunci yang hilang hanya ditemui bila laluan itu dilawati, mungkin berjam-jam selepas
   deploy, oleh pengguna sebenar.
2. Handler bergantung pada keadaan global proses, jadi sukar diuji (ujian perlukan `set_var`,
   yang `unsafe` dan berkongsi keadaan antara ujian). Selain itu nilai boleh berbeza antara
   permintaan, dan kerja membaca diulang setiap kali.

Baca sekali semasa startup ke dalam `Config`, kemudian kongsi melalui `AppState`.
</details>

---

# 📌 Intipati

- Baca config **sekali, semasa startup**, ke dalam satu struct bertaip. Gagal awal, dengan
  **semua** ralat sekali gus.
- Nilai lalai untuk medan yang **tiada**; ralat untuk medan yang **ada tetapi salah**.
- Suntik sumber config (`impl Fn(&str) -> Option<String>`) supaya ujian tidak perlukan
  `set_var` (yang `unsafe` sejak edition 2024).
- `.env` untuk pembangunan sahaja. Ia tidak menimpa env sedia ada. Abaikan hanya ralat
  "not found", kerana fail rosak dimuat separuh.
- Rahsia dalam `SecretString` (atau `Debug` manual): tiada `Display`, `Debug` disorok,
  `expose_secret()` jelas kelihatan. Jangan sekali-kali dalam `env!`, argumen CLI atau git.
- `figment` untuk config berlapis (lalai → fail → env), dengan mesej ralat yang menyebut
  sumber. Fail yang tiada diabaikan senyap.
- Simpan `Config` dalam `AppState`. Jangan baca env dalam handler, dan jangan muat config
  wajib dengan `LazyLock`.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Serde](serde.md) | Parse format fail config (TOML, JSON) ke struct |
| [Error Handling](error_handling.md) | Jenis ralat config dengan `thiserror`/`anyhow`; projek mini File Config Reader |
| [Struktur Aplikasi](struktur_aplikasi.md) | Di mana `config.rs` duduk dalam projek, konvensyen `.env.example` |
| [Axum Guide](axum_guide.md) | Menghantar config ke handler melalui `State` |
| [Web Security](web_security.md) | Rahsia JWT, kata laluan dan pengurusan kunci |
| [Interior Mutability](interior_mutability.md) | `LazyLock`/`OnceLock`, dan kenapa ia bukan tempat config wajib |
| [Unit Testing](unit_testing.md) | Menguji kod yang bergantung pada config tanpa mengubah env proses |

---

# 📋 Rujukan Pantas — Config

```text
BACA ENV
  std::env::var("X")            → Result<String, VarError>   (NotPresent | NotUnicode)
  std::env::var("X").ok()       → Option<String>
  env!("X")                     → &'static str semasa COMPILE (bukan untuk rahsia)
  option_env!("X")              → Option<&'static str> semasa compile
  unsafe { std::env::set_var }  → edition 2024: elak; suntik nilai sebagai ganti

CORAK
  None      → nilai lalai
  Some(bad) → ralat (jangan senyap guna lalai)
  kumpul semua ralat → Vec<String> → cetak semua → exit(1)
  fn muat(cari: impl Fn(&str) -> Option<String>) -> Result<Config, Vec<String>>

.ENV (dotenvy 0.15)
  .env.example commit · .env* dalam .gitignore · production tanpa .env
  tidak menimpa env sedia ada · fail rosak = dimuat separuh
  Err(e) if e.not_found() => Ok(())

RAHSIA (secrecy 0.10)
  SecretString::from(s)    Debug → SecretBox<str>([REDACTED])    tiada Display
  rahsia.expose_secret()   → &str, hanya di tempat sambungan dibuat

FIGMENT 0.10 (features = ["toml", "env"])
  Figment::from(Serialized::defaults(Config::default()))
      .merge(Toml::file("app.toml"))     // tiada fail → diabaikan senyap
      .merge(Env::prefixed("APP_"))      // APP_PORT → port
      .extract::<Config>()
```
