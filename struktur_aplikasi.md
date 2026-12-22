# 🏗️ Struktur Aplikasi: Satu Peraturan, Dua Pintu

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Modules & Struktur Projek](modules_project_structure.md), [Axum Guide](axum_guide.md)
>
> 🎯 **Anda akan boleh:**
> - letakkan peraturan perniagaan di tempat yang dilalui oleh setiap pintu
> - susun projek API, web dan CLI dengan arah kebergantungan yang betul
> - tulis `main.rs` nipis supaya ujian dan binari lain boleh menggunakan kod anda
> - tentukan bila satu crate cukup, dan bila workspace berbaloi
>
> ➡️ **Seterusnya:** [Deployment, CI/CD & Troubleshooting](deployment.md) · 🔗 **Berkaitan:** [Modules & Struktur Projek](modules_project_structure.md), [Cargo & Projek](cargo.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi susunan **aplikasi**: lapisan mana memanggil lapisan mana, dan di mana setiap fail tinggal, bagi API, web, CLI dan workspace.
> `mod`, `pub` dan `use` → [Modules](modules_project_structure.md). `[workspace]` → [Cargo](cargo.md). Tetapan dan rahsia → [Configuration](config_management.md). Selepas ia siap → [Deployment](deployment.md).
>
> Output daripada rustc 1.100.1, edition 2024. Projek `api-staf` dalam bab ini dibina, diuji dan dijalankan sebagai projek sebenar pada Windows 11 dengan MySQL 8.4.5. Program lain dijalankan pada Windows 11 dan Ubuntu.

---

## 🎬 Senario: Pintu Belakang

Syarikat mempunyai satu peraturan: gaji minimum RM1,700. Peraturan itu ditulis, diuji, dan berfungsi. Enam bulan kemudian, 38 staf mempunyai gaji RM17.

Borang web menolaknya. Import CSV setiap malam tidak.

```rust
#[derive(Clone)]
struct Staf {
    nama: String,
    gaji_sen: i64,
}

// handlers/staf.rs, ditulis pada bulan Januari
fn handler_web(simpanan: &mut Vec<Staf>, s: Staf) -> u16 {
    if s.gaji_sen < 170_000 {
        return 422;
    }
    simpanan.push(s);
    201
}

// bin/import.rs, ditulis pada bulan Julai oleh orang lain
fn import_malam(simpanan: &mut Vec<Staf>, fail: &[Staf]) {
    for s in fail {
        simpanan.push(s.clone());
    }
}

fn main() {
    let mut simpanan = Vec::new();
    let ali = Staf { nama: "Ali".into(), gaji_sen: 1_700 }; // ringgit, bukan sen

    println!("web    → {}", handler_web(&mut simpanan, ali.clone()));
    import_malam(&mut simpanan, &[ali]);
    for s in &simpanan {
        println!("import → {} disimpan dengan RM{}", s.nama, s.gaji_sen / 100);
    }
}
```

```text
web    → 422
import → Ali disimpan dengan RM17
```

Tiada siapa menulis pepijat. Peraturan itu hanya tinggal di tempat yang salah: di dalam **satu pintu**, dan bukan di dalam rumah.

Struktur aplikasi bukan tentang nama folder. Ia menjawab satu soalan: **apabila pintu baharu dibuka, adakah peraturan mengikutnya?**

> 🐘 **Dari PHP:** `simpan_staf.php` dan `cron_import.php`, masing-masing dengan `INSERT` sendiri. Masalah yang sama, dan penyelesaian yang sama. Rust menambah satu perkara: `mod` dan `pub` membolehkan pengkompil menolak jalan pintas ke fungsi `db`.

## 🤔 Fikir Dulu

1. Fungsi yang menyemak gaji minimum memulangkan `StatusCode::UNPROCESSABLE_ENTITY`. Apa masalahnya apabila import memanggilnya?
2. Semua kod anda berada di bawah `main.rs`. Bolehkah `tests/staf.rs` memanggilnya?
3. `.gitignore` anda mengandungi `.env`. Adakah `.env.production` selamat?

<details>
<summary>💡 Jawapan</summary>

1. Import tiada HTTP. Peraturan yang bercakap HTTP hanya boleh digunakan oleh satu pintu. [Bab 1](#bab-1-arah-kebergantungan-).
2. Tidak. [Struktur 1](#struktur-1-rest-api--axum--sqlx-).
3. Tidak. Git akan menyimpannya. [Konvensyen](#konvensyen-fail-env).
</details>

## 🗺️ Visual: Satu Rumah, Banyak Pintu

```text
     PINTU                      PERATURAN                STORAN
     tahu HTTP / CSV / clap     tahu perniagaan          tahu SQL

  handlers/staf.rs ──────┐
     JSON → DaftarStaf   │
                         ├──►  services/staf.rs  ──►  db/staf.rs  ──►  MySQL
  bin/import.rs ─────────┤       daftar()                simpan()
     CSV → DaftarStaf    │       dapatkan()              cari()
                         │
  tests/staf.rs ─────────┘
                              ◄── Err(Ralat::TidakSah) ──
  422 + JSON  ◄── handlers     tiada nombor HTTP
  "rekod 2: …" ◄── import

  Anak panah pergi ke KANAN sahaja. services tidak pernah `use axum`.
```

## 📌 Analogi: Restoran

| Restoran | Aplikasi |
|---|---|
| Kaunter, *drive-through*, aplikasi telefon | handler, import, CLI |
| Dapur dengan satu buku resipi | `services` |
| Bilik stor | `db` |
| Pelayan menyampaikan "ikan habis" dengan sopan | handler menukar `Ralat` kepada 409 |
| Tukang masak tidak bertanya anda datang dari kaunter mana | `services` tidak tahu tentang HTTP |
| Pelanggan tidak masuk ke bilik stor | `mod db;` tanpa `pub` |

---

## Peta Pembelajaran

| Bahagian | Soalan |
|---|---|
| Bab 1 | Lapisan mana boleh memanggil lapisan mana? |
| Struktur 1 | Bagaimana sebuah REST API disusun, fail demi fail? |
| Struktur 2 | Apa yang bertambah untuk laman HTML? |
| Struktur 3 | Bagaimana dengan alat CLI? |
| Struktur 4 | Bila satu crate tidak lagi cukup? |
| Konvensyen | Nama, `.env`, `.gitignore` dan ujian |

---

# BAB 1: Arah Kebergantungan 🧭

| Lapisan | Kerja | Boleh `use` | Tidak boleh |
|---|---|---|---|
| `handlers/` | terjemah HTTP masuk dan keluar | `services`, `models`, `axum` | SQL, peraturan |
| `services/` | peraturan, turutan kerja, transaksi | `db`, `models` | `axum`, `clap` |
| `db/` | SQL | `sqlx`, `models` | peraturan, HTTP |
| `models/` | struct yang dikongsi | hampir tiada apa-apa | semua lapisan di atas |

Projek lain menggunakan nama lain: `controllers` dan `repository`, contohnya. Nama tidak penting. **Arah** yang penting.

Tiga soalan untuk menentukan tempat:

1. *Adakah import malam memerlukannya juga?* Ya → `services`.
2. *Adakah ia masih benar jika tiada web?* Ya → `services`.
3. *Adakah ia menyebut nama lajur?* Ya → `db`.

Semakan yang pantas, dan sesuai untuk CI:

```bash
grep -rnE 'axum|StatusCode' src/services src/db src/error.rs && echo "HTTP bocor ke dalam"
```

### Ralat juga mempunyai arah

`services` memulangkan ralat **perniagaan**: `EmelDigunakan`. Pintu memutuskan maksudnya: 409 bagi HTTP, "rekod 3: …" bagi import. Jika `services` memulangkan `StatusCode`, setiap pintu lain mesti memahami HTTP.

### Bila lapisan itu terlalu banyak?

Aplikasi dengan tiga laluan dan satu jadual tidak memerlukan empat folder. Mulakan dengan `main.rs`, `lib.rs`, dan satu fail bagi setiap bahagian. Pecahkan apabila anda **berasa sakit**: pintu kedua muncul, atau fail melebihi beberapa ratus baris.

`services` yang hanya memanggil `db` tanpa menambah apa-apa pun boleh diterima, seperti `dapatkan` di bawah. Ia menyimpan tempat untuk peraturan yang akan datang. *Trait* `StafRepository` dengan satu pelaksanaan sahaja lebih sukar dipertahankan. Tambah *trait* apabila pelaksanaan kedua benar-benar wujud.

---

# STRUKTUR 1: REST API — Axum + SQLx 🌐

```text
api-staf/
├── Cargo.toml
├── .env.example              ← di-commit. .env tidak
├── migrations/
│   └── 0001_staf.sql
├── src/
│   ├── main.rs               ← 4 baris
│   ├── lib.rs                ← run(): segala yang berlaku semasa mula
│   ├── config.rs             ← satu-satunya std::env::var
│   ├── state.rs              ← AppState
│   ├── error.rs              ← Ralat perniagaan
│   ├── routes.rs             ← senarai laluan
│   ├── handlers/{mod,staf}.rs
│   ├── services/{mod,staf}.rs
│   ├── db/{mod,staf}.rs
│   ├── models/{mod,staf}.rs
│   └── bin/import.rs         ← pintu kedua
└── tests/staf.rs
```

Setiap `mod.rs` hanya mengandungi `pub mod staf;`, kecuali `handlers/mod.rs`. Semua fail di bawah disalin daripada projek yang kami jalankan.

```toml
[package]
name = "api-staf"
version = "0.1.0"
edition = "2024"
default-run = "api-staf"

[dependencies]
anyhow = "1"
axum = "0.8"
csv = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
sqlx = { version = "0.9", features = ["mysql", "runtime-tokio", "tls-rustls"] }
thiserror = "2"
tokio = { version = "1", features = ["full"] }
tracing = "0.1"
tracing-subscriber = { version = "0.3", features = ["env-filter"] }

[dev-dependencies]
tower = { version = "0.5", features = ["util"] }
```

### Permulaan: `main.rs` nipis, `lib.rs` memegang semuanya

```rust,ignore
// src/main.rs
#[tokio::main]
async fn main() -> anyhow::Result<()> {
    api_staf::run().await
}
```

```rust,ignore
// src/lib.rs
pub mod config;
mod db;
pub mod error;
mod handlers;
pub mod models;
mod routes;
pub mod services;
pub mod state;

pub use routes::router;

use tracing_subscriber::EnvFilter;

/// Segala yang berlaku semasa mula. `main` hanya memanggil fungsi ini.
pub async fn run() -> anyhow::Result<()> {
    let tapis = EnvFilter::try_from_default_env().unwrap_or_else(|_| "info".into());
    tracing_subscriber::fmt().with_env_filter(tapis).init();

    let config = config::Config::dari_env()?;
    let state = state::AppState::baru(&config).await?;
    sqlx::migrate!().run(&state.db).await?;

    let pendengar = tokio::net::TcpListener::bind(config.alamat).await?;
    tracing::info!(alamat = %config.alamat, "sedia");
    axum::serve(pendengar, router(state))
        .with_graceful_shutdown(async {
            let _ = tokio::signal::ctrl_c().await;
        })
        .await?;
    Ok(())
}
```

Ujian dalam `tests/` ialah crate yang berasingan. Ia hanya boleh melihat **library**. Kod yang tinggal di bawah `main.rs` tidak boleh diuji dari situ, dan `bin/import.rs` pun tidak boleh menggunakannya ([Ralat 1](#ralat-1-e0433-ujian-yang-tidak-nampak-kod-anda)).

`mod db;` dan `mod handlers;` tanpa `pub`: import **tidak boleh** memanggil `db::staf::simpan` terus. Jalan pintas dalam senario kini ditolak oleh pengkompil. Ia bukan tembok penuh: `AppState.db` masih `pub`, jadi import yang degil boleh menulis `INSERT` sendiri melalui kolam itu. Semakan kod masih diperlukan.

```rust,noplayground
// src/config.rs
use anyhow::Context;
use std::net::SocketAddr;

/// Satu-satunya fail yang memanggil `std::env::var`. Tiada `Debug`: ada rahsia di dalamnya.
pub struct Config {
    pub alamat: SocketAddr,
    pub database_url: String,
}

impl Config {
    pub fn dari_env() -> anyhow::Result<Self> {
        let alamat = std::env::var("ALAMAT").unwrap_or_else(|_| "127.0.0.1:3000".into());
        Ok(Config {
            alamat: alamat.parse().context("ALAMAT mesti seperti 127.0.0.1:3000")?,
            database_url: std::env::var("DATABASE_URL").context("DATABASE_URL belum ditetapkan")?,
        })
    }
}
```

```rust,ignore
// src/state.rs
use crate::config::Config;
use sqlx::MySqlPool;

/// Apa yang dikongsi oleh semua handler. Murah untuk di-`clone`: kolam ialah `Arc`.
#[derive(Clone)]
pub struct AppState {
    pub db: MySqlPool,
}

impl AppState {
    pub async fn baru(config: &Config) -> anyhow::Result<Self> {
        Ok(AppState { db: MySqlPool::connect(&config.database_url).await? })
    }
}
```

`run()` membaca persekitaran sebenar. Ia **tidak** memuatkan `.env`. Semasa pembangunan:

```bash
DATABASE_URL='mysql://buku:kata@127.0.0.1:3306/latihan' cargo run          # Bash
$env:DATABASE_URL = 'mysql://buku:kata@127.0.0.1:3306/latihan'; cargo run  # PowerShell
```

Mahu fail `.env`? Tambah `dotenvy` pada baris pertama `run()`, dengan cara yang betul: [Configuration › Bab 3](config_management.md#bab-3-fail-env-dengan-dotenvy-).

Lalai `127.0.0.1`, bukan `0.0.0.0`: aplikasi yang baru dimuat turun tidak patut terus terbuka kepada rangkaian. Untuk `SecretString` dan mengumpul semua ralat tetapan sekali gus: [Configuration](config_management.md).

### Dalam: model, ralat, peraturan, SQL

```rust,noplayground
// src/models/staf.rs
use serde::{Deserialize, Serialize};

/// Baris dalam jadual.
#[derive(Debug, Serialize, sqlx::FromRow)]
pub struct Staf {
    pub id: i32,
    pub nama: String,
    pub emel: String,
    pub gaji_sen: i64,
}

/// Permintaan untuk mendaftar. Datang daripada JSON **atau** CSV.
#[derive(Debug, Deserialize)]
pub struct DaftarStaf {
    pub nama: String,
    pub emel: String,
    pub gaji_sen: i64,
}
```

```rust,noplayground
// src/error.rs
/// Apa yang boleh gagal dalam perniagaan ini. Tiada nombor HTTP di sini.
#[derive(Debug, thiserror::Error)]
pub enum Ralat {
    #[error("{0}")]
    TidakSah(&'static str),
    #[error("staf tidak dijumpai")]
    TiadaStaf,
    #[error("emel sudah digunakan")]
    EmelDigunakan,
    #[error("ralat pangkalan data")]
    Db(#[from] sqlx::Error),
}
```

```rust,ignore
// src/services/staf.rs
use crate::{db, error::Ralat, models::staf::*};
use sqlx::MySqlPool;

pub const GAJI_MIN_SEN: i64 = 170_000;

/// Satu-satunya cara seorang staf didaftarkan, dari mana-mana pintu.
pub async fn daftar(pool: &MySqlPool, mut baharu: DaftarStaf) -> Result<Staf, Ralat> {
    baharu.nama = baharu.nama.trim().to_string();
    baharu.emel = baharu.emel.trim().to_lowercase();
    if baharu.nama.is_empty() {
        return Err(Ralat::TidakSah("nama diperlukan"));
    }
    if !baharu.emel.contains('@') {
        return Err(Ralat::TidakSah("emel tidak sah"));
    }
    if baharu.gaji_sen < GAJI_MIN_SEN {
        return Err(Ralat::TidakSah("gaji di bawah minimum"));
    }
    let id = db::staf::simpan(pool, &baharu).await?;
    Ok(Staf { id, nama: baharu.nama, emel: baharu.emel, gaji_sen: baharu.gaji_sen })
}

pub async fn dapatkan(pool: &MySqlPool, id: i32) -> Result<Staf, Ralat> {
    db::staf::cari(pool, id).await?.ok_or(Ralat::TiadaStaf)
}
```

```rust,ignore
// src/db/staf.rs
use crate::{error::Ralat, models::staf::*};
use sqlx::MySqlPool;

pub async fn cari(pool: &MySqlPool, id: i32) -> Result<Option<Staf>, Ralat> {
    let staf = sqlx::query_as("SELECT id, nama, emel, gaji_sen FROM staf WHERE id = ?")
        .bind(id)
        .fetch_optional(pool)
        .await?;
    Ok(staf)
}

pub async fn simpan(pool: &MySqlPool, s: &DaftarStaf) -> Result<i32, Ralat> {
    let hasil = sqlx::query("INSERT INTO staf (nama, emel, gaji_sen) VALUES (?, ?, ?)")
        .bind(&s.nama)
        .bind(&s.emel)
        .bind(s.gaji_sen)
        .execute(pool)
        .await
        .map_err(|e| match e.as_database_error() {
            Some(d) if d.is_unique_violation() => Ralat::EmelDigunakan,
            _ => Ralat::Db(e),
        })?;
    i32::try_from(hasil.last_insert_id()).map_err(|e| Ralat::Db(sqlx::Error::Decode(e.into())))
}
```

```sql
-- migrations/0001_staf.sql
CREATE TABLE staf (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    nama     VARCHAR(100) NOT NULL,
    emel     VARCHAR(190) NOT NULL UNIQUE,
    gaji_sen BIGINT       NOT NULL
);
```

Tiga pilihan yang mudah terlepas pandang:

- **`gaji_sen: i64`**, bukan `gaji: f64`. [Currency](currency_handling_rust.md).
- **Emel berulang ditangkap daripada kekangan `UNIQUE`**, bukan dengan `SELECT` dahulu. Dua permintaan serentak boleh lulus `SELECT` bersama-sama.
- **Kekangan itu diterjemah di dalam `db`**, kerana hanya `db` yang tahu tentang indeks.

### Pintu pertama: HTTP

```rust,ignore
// src/handlers/mod.rs
pub mod staf;

use crate::error::Ralat;
use axum::{Json, http::StatusCode, response::IntoResponse, response::Response};

/// Di SINI ralat perniagaan menjadi HTTP. Tiada fail lain yang tahu nombor-nombor ini.
impl IntoResponse for Ralat {
    fn into_response(self) -> Response {
        let status = match &self {
            Ralat::TidakSah(_) => StatusCode::UNPROCESSABLE_ENTITY,
            Ralat::TiadaStaf => StatusCode::NOT_FOUND,
            Ralat::EmelDigunakan => StatusCode::CONFLICT,
            Ralat::Db(e) => {
                tracing::error!(ralat = ?e, "pangkalan data"); // butiran ke log sahaja
                StatusCode::INTERNAL_SERVER_ERROR
            }
        };
        (status, Json(serde_json::json!({ "ralat": self.to_string() }))).into_response()
    }
}
```

```rust,ignore
// src/handlers/staf.rs
use crate::{error::Ralat, models::staf::*, services, state::AppState};
use axum::{
    Json,
    extract::{Path, State},
    http::StatusCode,
};

pub async fn daftar(
    State(s): State<AppState>,
    Json(baharu): Json<DaftarStaf>,
) -> Result<(StatusCode, Json<Staf>), Ralat> {
    Ok((StatusCode::CREATED, Json(services::staf::daftar(&s.db, baharu).await?)))
}

pub async fn dapatkan(State(s): State<AppState>, Path(id): Path<i32>) -> Result<Json<Staf>, Ralat> {
    Ok(Json(services::staf::dapatkan(&s.db, id).await?))
}
```

```rust,ignore
// src/routes.rs
use crate::{handlers::staf, state::AppState};
use axum::{
    Router,
    routing::{get, post},
};

pub fn router(state: AppState) -> Router {
    Router::new()
        .route("/api/staf", post(staf::daftar))
        .route("/api/staf/{id}", get(staf::dapatkan))
        .with_state(state)
}
```

Handler itu satu baris. Itu tandanya ia di tempat yang betul. `impl IntoResponse` berada di `handlers`, bukan `error.rs`, jadi `error.rs` kekal bebas daripada HTTP.

### Pintu kedua: import

```rust,ignore
// src/bin/import.rs
//! Pintu kedua: `import < staf.csv`
use api_staf::{config::Config, models::staf::DaftarStaf, services, state::AppState};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let state = AppState::baru(&Config::dari_env()?).await?;
    let mut fail = csv::Reader::from_reader(std::io::stdin());
    for (i, baris) in fail.deserialize::<DaftarStaf>().enumerate() {
        match services::staf::daftar(&state.db, baris?).await {
            Ok(s) => println!("{}: id {}", s.nama, s.id),
            Err(e) => eprintln!("rekod {}: {e}", i + 1),
        }
    }
    Ok(())
}
```

Kami menjalankan pelayan, kemudian menghantar rekod yang sama melalui kedua-dua pintu:

```text
$ cargo run --bin import < staf.csv
Amin: id 1
rekod 2: gaji di bawah minimum
rekod 3: emel sudah digunakan

$ curl -X POST http://127.0.0.1:3000/api/staf … '{"nama":"Mei","emel":"mei@example.com","gaji_sen":1}'
{"ralat":"gaji di bawah minimum"}        (422)
```

Satu peraturan. Dua pintu. Dua bahasa.

### Ujian ikut lapisan

```rust,ignore
// tests/staf.rs
use api_staf::{error::Ralat, models::staf::DaftarStaf, router, services, state::AppState};
use axum::{
    body::Body,
    http::{Request, StatusCode},
};
use sqlx::MySqlPool;
use tower::ServiceExt; // oneshot

fn siti(gaji_sen: i64) -> DaftarStaf {
    DaftarStaf { nama: " Siti ".into(), emel: "SITI@example.com".into(), gaji_sen }
}

/// Peraturan diuji TANPA HTTP.
#[sqlx::test]
async fn gaji_di_bawah_minimum_ditolak(pool: MySqlPool) {
    assert!(matches!(services::staf::daftar(&pool, siti(1)).await, Err(Ralat::TidakSah(_))));
}

#[sqlx::test]
async fn emel_yang_sama_ditolak(pool: MySqlPool) -> Result<(), Ralat> {
    let s = services::staf::daftar(&pool, siti(200_000)).await?;
    assert_eq!((s.nama.as_str(), s.emel.as_str()), ("Siti", "siti@example.com"));
    assert!(matches!(services::staf::daftar(&pool, siti(200_000)).await, Err(Ralat::EmelDigunakan)));
    Ok(())
}

/// HTTP hanya diuji untuk terjemahannya.
#[sqlx::test]
async fn ralat_menjadi_status(pool: MySqlPool) {
    let app = router(AppState { db: pool });
    let hantar = |gaji: i64| {
        let badan = format!(r#"{{"nama":"Siti","emel":"siti@example.com","gaji_sen":{gaji}}}"#);
        let req = Request::post("/api/staf").header("content-type", "application/json").body(Body::from(badan)).unwrap();
        app.clone().oneshot(req)
    };
    assert_eq!(hantar(1).await.unwrap().status(), StatusCode::UNPROCESSABLE_ENTITY);
    assert_eq!(hantar(200_000).await.unwrap().status(), StatusCode::CREATED);
    assert_eq!(hantar(200_000).await.unwrap().status(), StatusCode::CONFLICT);

    let req = Request::get("/api/staf/99").body(Body::empty()).unwrap();
    assert_eq!(app.oneshot(req).await.unwrap().status(), StatusCode::NOT_FOUND);
}
```

`#[sqlx::test]` membuat satu pangkalan data baharu bagi **setiap** ujian, menjalankan `migrations/`, dan membuangnya jika ujian itu lulus. Pengguna MySQL anda memerlukan kebenaran untuk pangkalan data yang bernama `_sqlx_test_…`:

```sql
GRANT ALL ON `\_sqlx\_test\_%`.* TO 'buku'@'localhost';   -- pelayan pembangunan SAHAJA
```

Tanpanya: `Access denied for user … to database '_sqlx_test_…'`. Lagi tentang ujian: [Unit Testing](unit_testing.md).

---
# STRUKTUR 2: Web App — Axum + Askama + SQLx 🖥️

Lapisan dalam tidak berubah. Hanya pintunya bertukar daripada JSON kepada HTML:

```text
portal-staf/
├── askama.toml               ← pilihan
├── migrations/
├── static/{css,js,vendor}/   ← pustaka JS disimpan sendiri, bukan dari CDN
├── templates/
│   ├── asas.html             ← kerangka: {% block isi %}
│   ├── ralat.html
│   └── staf/{senarai,borang}.html
└── src/
    ├── main.rs  lib.rs  config.rs  state.rs  error.rs  routes.rs
    ├── filters.rs            ← penapis Askama
    ├── templates/staf.rs     ← struct #[derive(Template)]
    ├── handlers/
    │   ├── staf.rs
    │   ├── auth.rs
    │   └── api/staf.rs       ← JSON, jika perlu
    └── services/  db/  models/
```

- **Dua folder `templates`.** Yang di akar memegang `.html`. Yang di dalam `src` memegang struct Rust.
- **Handler halaman dan handler API memanggil `services` yang sama.** Bezanya hanya pada bentuk jawapan.
- **Struct template hanya mempunyai medan yang dipaparkan.** Jangan beri `Staf` penuh jika halaman itu tidak memaparkan gaji.

Projek penuh yang boleh dijalankan: [CRUD](crud.md). Template: [Askama](askama_guide.md). Log masuk dan sesi: [Session](session_management.md).

---

# STRUKTUR 3: CLI Tool 💻

```text
alat-staf/
└── src/
    ├── main.rs               ← 4 baris
    ├── lib.rs                ← run(args)
    ├── args.rs               ← struct clap sahaja
    ├── arahan/{import,eksport}.rs
    └── services/
```

Di sini, `clap` ialah pintunya. Definisi argumen dan kerja sebenar berada dalam fail yang berlainan:

```rust
use clap::{Parser, Subcommand, ValueEnum};
use std::path::PathBuf;

#[derive(Parser)]
#[command(name = "alat-staf")]
struct Args {
    #[command(subcommand)]
    arahan: Arahan,
}

#[derive(Subcommand)]
enum Arahan {
    /// Import staf daripada CSV
    Import {
        fail: PathBuf,
        /// Semak sahaja, jangan simpan
        #[arg(long)]
        cuba: bool,
    },
    /// Eksport semua staf
    Eksport {
        #[arg(long, value_enum, default_value_t = Format::Csv)]
        format: Format,
    },
}

#[derive(Clone, Copy, Debug, ValueEnum)]
enum Format {
    Csv,
    Json,
}

fn run(args: Args) -> String {
    match args.arahan {
        Arahan::Import { fail, cuba } => format!("import {} (cuba: {cuba})", fail.display()),
        Arahan::Eksport { format } => format!("eksport sebagai {format:?}"),
    }
}

fn main() {
    // Projek sebenar: run(Args::parse()). Di sini kami memberi argumen sendiri
    for baris in ["alat-staf import staf.csv --cuba", "alat-staf eksport", "alat-staf eksport --format xml"] {
        match Args::try_parse_from(baris.split(' ')) {
            Ok(args) => println!("{}", run(args)),
            Err(e) => println!("{}", e.to_string().lines().next().unwrap_or_default()),
        }
    }
}
```

```text
import staf.csv (cuba: true)
eksport sebagai Csv
error: invalid value 'xml' for '--format <FORMAT>'
```

`format: String` memaksa anda menyemak ejaan di dalam program. `ValueEnum` menolaknya di pintu, dan `--help` menyenaraikan pilihannya. Kerana `run` menerima `Args`, ujian boleh memanggilnya tanpa melancarkan proses.

Rahsia tidak patut menjadi argumen: ia kelihatan dalam senarai proses. Baca daripada persekitaran.

---

# STRUKTUR 4: Workspace Besar 🏢

> **Canonical:** [Cargo › Bahagian 7](cargo.md#bahagian-7-workspace-) menerangkan `[workspace]`, `[workspace.dependencies]`, `[workspace.lints]` dan perintahnya. Bahagian ini hanya menjawab **bila** dan **di mana garisnya**.

```text
platform/
├── Cargo.toml                ← [workspace], resolver = "3", members = ["crates/*"]
├── Cargo.lock                ← satu untuk semua
└── crates/
    ├── teras/                ← services + models + error. Tiada axum, tiada clap
    ├── storan/               ← db + migrations
    ├── api/                  ← bin: axum
    ├── portal/               ← bin: axum + askama
    ├── pekerja/              ← bin: kerja berjadual
    └── alat/                 ← bin: clap
```

Lapisan yang sama. Kini garisnya dijaga oleh `Cargo.toml`: `teras` tidak boleh `use axum`, kerana ia tidak menyenaraikannya.

| Tanda anda memerlukannya | Bukan tanda |
|---|---|
| dua binari dengan kebergantungan yang sangat berbeza | "projek ini akan menjadi besar" |
| satu pasukan bagi setiap binari | lebih daripada 20 fail |
| `teras` digunakan oleh repo lain | mahu nampak kemas |

`src/bin/import.rs` dalam satu crate sudah memberi anda dua binari dan satu `services`. Kebanyakan aplikasi berhenti di situ.

---

# KONVENSYEN & AMALAN TERBAIK 📋

## Penamaan

| Benda | Bentuk | Contoh |
|---|---|---|
| crate, folder projek | `kebab-case` | `api-staf`, dan `use api_staf::…` dalam kod |
| fail, module, fungsi | `snake_case` | `jadual_syif.rs`, `daftar` |
| struct, enum, trait | `PascalCase` | `DaftarStaf` |
| pemalar | `SCREAMING_SNAKE_CASE` | `GAJI_MIN_SEN` |
| struct ikut peranan | akhiran atau awalan yang sama di seluruh projek | `Staf` (baris), `DaftarStaf` (permintaan) |

Nama module sudah memberi konteks: `services::staf::daftar`, bukan `services::staf::daftar_staf_service`. Pilih satu bahasa untuk nama domain, dan ikut nama dalam pangkalan data.

## Konvensyen Fail .env

`.env.example` di-commit, dengan nama tetapan dan nilai **palsu**. Selebihnya tidak. Perangkap `dotenvy`: [Configuration › Bab 3](config_management.md#bab-3-fail-env-dengan-dotenvy-).

Edisi lama bab ini mencadangkan `.env` dan `*.env` dalam `.gitignore`. Kami mengujinya dengan `git check-ignore`:

| Fail | `.env` + `*.env` | `.env*` + `!.env.example` |
|---|---|---|
| `.env` | diabaikan | diabaikan |
| `.env.production` | **di-commit** | diabaikan |
| `.env.local` | **di-commit** | diabaikan |
| `.env.example` | di-commit | di-commit |

```gitignore
/target
.env*
!.env.example
*.pem
*.key
*.log
```

`Cargo.lock` **di-commit**. Folder `.sqlx/` juga, jika anda menggunakan `query!`.

Rahsia yang pernah di-commit kekal dalam sejarah. Memadam fail itu tidak mencukupi. **Tukar rahsia itu.**

## Bermula

```bash
cargo new api-staf && cd api-staf
printf '/target\n.env*\n!.env.example\n' > .gitignore
cargo add axum anyhow csv serde_json thiserror tracing
cargo add tokio --features full
cargo add serde --features derive
cargo add tracing-subscriber --features env-filter
cargo add sqlx --features mysql,runtime-tokio,tls-rustls
cargo add tower --dev --features util
```

Satu baris bagi setiap crate yang mempunyai `--features`: [Ralat 3](#ralat-3-cargo-add-dengan-dua-crate-dan-satu-ciri).

---

# 🔬 Di Bawah Tabir: Satu Pakej, Beberapa Crate

Dalam `api-staf`, `cargo test` membina empat crate yang berasingan:

| Fail akar | Crate | Melihat |
|---|---|---|
| `src/lib.rs` | library `api_staf` | semua module |
| `src/main.rs` | binari `api-staf` | hanya yang `pub` dalam library |
| `src/bin/import.rs` | binari `import` | hanya yang `pub` dalam library |
| `tests/staf.rs` | ujian `staf` | hanya yang `pub` dalam library, dan `dev-dependencies` |

1. **`mod x;` dalam `main.rs` dan sekali lagi dalam `lib.rs`** mengkompil fail itu **dua kali**, sebagai dua jenis yang berlainan. `main.rs` patut menulis `api_staf::…`: [Modules](modules_project_structure.md).
2. **`tests/bantuan.rs` ialah satu lagi crate ujian.** Kod bantuan yang dikongsi berada dalam `tests/bantuan/mod.rs`.
3. **`mod db;` tanpa `pub` dalam library** memberi amaran `dead_code` bagi fungsi yang tidak lagi dipanggil. Dengan `pub mod db;`, pengkompil mengandaikan ada orang luar yang menggunakannya.
4. **`sqlx::migrate!()` membaca `migrations/` semasa compile** dan menyimpannya di dalam binari. Pelayan tidak memerlukan folder itu.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: E0433, ujian yang tidak nampak kod anda

Projek dengan `src/main.rs` sahaja, dan `tests/staf.rs` yang memanggil `api_staf::sah(1)`:

```text
error[E0433]: cannot find module or crate `api_staf` in this scope
 --> tests\staf.rs:3:14
  |
3 |     assert!(!api_staf::sah(1));
  |              ^^^^^^^^ use of unresolved module or unlinked crate `api_staf`
  |
  = help: if you wanted to use a crate named `api_staf`, use `cargo add api_staf` to add it to your `Cargo.toml`
```

Cadangan `cargo add api_staf` itu menyesatkan, dan berbahaya: ia mencari crate orang lain dengan nama itu. **Betulkan:** cipta `src/lib.rs`, pindahkan kod ke situ, dan jadikannya `pub`.

## Ralat 2: E0603, pintu belakang yang tertutup

```rust,compile_fail,E0603
mod aplikasi {
    pub mod services {
        pub fn daftar(gaji_sen: i64) -> bool {
            gaji_sen >= 170_000 && super::db::simpan(gaji_sen)
        }
    }
    mod db {
        pub fn simpan(gaji_sen: i64) -> bool {
            gaji_sen > 0
        }
    }
}

fn main() {
    println!("{}", aplikasi::services::daftar(200_000));
    println!("{}", aplikasi::db::simpan(1)); // import malam
}
```

```text
error[E0603]: module `db` is private
  --> src\main.rs:16:30
   |
16 |     println!("{}", aplikasi::db::simpan(1)); // import malam
   |                              ^^  ------ function `simpan` is not publicly re-exported
   |                              |
   |                              private module
   |
```

Ini ralat yang **anda mahu**. **Betulkan** pemanggilnya, bukan `mod db`.

## Ralat 3: `cargo add` dengan dua crate dan satu ciri

```text
$ cargo add tracing tracing-subscriber --features env-filter
error: feature `env-filter` must be qualified by the dependency it's being activated for, like `tracing/env-filter`, `tracing-subscriber/env-filter`
```

Baris ini berada dalam edisi lama bab ini. **Betulkan:** dua perintah, atau `--features tracing-subscriber/env-filter`.

## Ralat 4: binari yang diisytiharkan tetapi tiada

```text
error: can't find bin `migrate` at path `…\src\bin\migrate.rs`
```

`[[bin]]` dalam `Cargo.toml` menunjuk ke fail yang belum ditulis, dan **seluruh** projek berhenti dibina. **Betulkan:** buang `[[bin]]`. Cargo menemui `src/main.rs` dan setiap fail dalam `src/bin/` dengan sendirinya.

## Ralat 5: E0117, menterjemah ralat milik orang lain

```rust,compile_fail,E0117
use axum::{http::StatusCode, response::IntoResponse, response::Response};

impl IntoResponse for std::io::Error {
    fn into_response(self) -> Response {
        StatusCode::INTERNAL_SERVER_ERROR.into_response()
    }
}

fn main() {}
```

```text
error[E0117]: only traits defined in the current crate can be implemented for types defined outside of the crate
 --> src\main.rs:3:1
  |
3 | impl IntoResponse for std::io::Error {
  | ^^^^^^^^^^^^^^^^^^^^^^--------------
  |                       |
  |                       `std::io::Error` is not defined in the current crate
  |
```

**Betulkan:** `enum Ralat` sendiri dengan `#[from]`, seperti `error.rs`. Lagi: [Orphan Rule](orphan_rule.md).

---

# ❓ Apa Jadi Kalau…?

**…satu tindakan memerlukan dua jadual?** `services` membuka transaksi, dan setiap fungsi `db` menerima `&mut MySqlConnection`. Audit masuk ke dalam transaksi yang sama: [Audit Trail](audit_trail_logging.md).

**…`services/staf.rs` menjadi 900 baris?** Pecahkan ikut **kerja**: `services/staf/daftar.rs`, `services/staf/cuti.rs`. Bukan ikut jenis: `structs.rs`, `helpers.rs`.

**…saya mahu susunan ikut ciri (`staf/handler.rs`, `staf/service.rs`)?** Baik juga, terutamanya apabila ada banyak ciri. Arah kebergantungan tetap sama. [Modules](modules_project_structure.md#ikut-lapisan-atau-ikut-ciri) membandingkannya.

**…halaman dikira dengan `(halaman - 1) * saiz` dalam `u32`?** `?halaman=4294967295` melimpah: panic dalam debug, nombor yang salah dalam release. Hadkan `halaman` di pintu.

**…validasi: di pintu atau di dalam?** Bentuk di pintu: JSON yang sah, nombor yang benar nombor. Peraturan di dalam. `Path<i32>` ialah semakan bentuk; "gaji minimum" ialah peraturan.

---

# 🏗️ Makmal: Dua Pintu, Satu Peraturan

Tempahan bilik mesyuarat. HTTP menyemak masa dan pertindihan. Import tidak menyemak apa-apa, dan membuang ralat. Satu fail sahaja; setiap `mod` di bawah ialah satu folder dalam projek sebenar.

Peraturannya: dari jam 8 hingga 18, paling lama 4 jam, dan tiada pertindihan dalam bilik yang sama. Tempahan yang bermula tepat apabila yang lain tamat **dibenarkan**.

## Kod Permulaan

`cargo new bilik`, `cargo add axum serde_json`, `cargo add serde --features derive`, `cargo add tokio --features full`, `cargo add tower --features util`, kemudian `src/main.rs`:

```rust
use axum::{Json, Router, extract::State, http::StatusCode, response::IntoResponse, response::Response, routing::post};
use serde::{Deserialize, Serialize};
use std::sync::{Arc, Mutex};

/// Satu tempahan bilik mesyuarat, dalam jam penuh: 9 hingga 11.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
struct Tempahan {
    bilik: String,
    mula: u8,
    tamat: u8,
}

/// Lapisan storan. Dalam projek sebenar: `db/tempahan.rs` dengan SQL.
mod storan {
    use super::Tempahan;

    #[derive(Default)]
    pub struct Storan {
        pub senarai: Vec<Tempahan>,
        pub rosak: bool,
    }

    impl Storan {
        pub fn simpan(&mut self, t: Tempahan) -> Result<(), String> {
            if self.rosak {
                return Err("cakera /data/tempahan.db penuh".into());
            }
            self.senarai.push(t);
            Ok(())
        }
    }
}
use storan::Storan;

type Kongsi = Arc<Mutex<Storan>>;

#[derive(Debug, PartialEq)]
enum Ralat {
    Storan(String),
}

/// Peraturan perniagaan. Tiada HTTP, tiada CSV.
mod perkhidmatan {
    use super::*;

    pub fn tempah(storan: &Mutex<Storan>, t: Tempahan) -> Result<(), Ralat> {
        storan.lock().unwrap().simpan(t).map_err(Ralat::Storan) // TODO: peraturan
    }
}

/// Pintu 1: HTTP.
mod http {
    use super::*;

    async fn tempah(State(s): State<Kongsi>, Json(t): Json<Tempahan>) -> Response {
        if t.mula < 8 || t.tamat > 18 || t.mula >= t.tamat || t.tamat - t.mula > 4 {
            return (StatusCode::BAD_REQUEST, "masa tidak sah").into_response();
        }
        if s.lock().unwrap().senarai.iter().any(|x| x.bilik == t.bilik && x.mula < t.tamat && t.mula < x.tamat) {
            return (StatusCode::BAD_REQUEST, "bilik sudah ditempah").into_response();
        }
        match perkhidmatan::tempah(&s, t) {
            Ok(()) => StatusCode::CREATED.into_response(),
            Err(e) => (StatusCode::INTERNAL_SERVER_ERROR, format!("{e:?}")).into_response(),
        }
    }

    pub fn router(s: Kongsi) -> Router {
        Router::new().route("/tempahan", post(tempah)).with_state(s)
    }
}

/// Pintu 2: import malam. Setiap baris: `bilik,mula,tamat`. Pulangkan mesej bagi baris yang gagal.
mod import {
    use super::*;

    pub fn jalankan(storan: &Mutex<Storan>, csv: &str) -> Vec<String> {
        let mut gagal = Vec::new();
        for (i, baris) in csv.lines().enumerate() {
            let medan: Vec<&str> = baris.split(',').collect();
            let [bilik, mula, tamat] = medan[..] else {
                gagal.push(format!("baris {}: perlu tiga medan", i + 1));
                continue;
            };
            let (Ok(mula), Ok(tamat)) = (mula.parse(), tamat.parse()) else {
                gagal.push(format!("baris {}: jam bukan nombor", i + 1));
                continue;
            };
            let _ = perkhidmatan::tempah(storan, Tempahan { bilik: bilik.into(), mula, tamat });
        }
        gagal
    }
}

#[tokio::main]
async fn main() {
    use tower::ServiceExt; // oneshot

    let hantar = async |s: &Kongsi, bilik: &str, mula: u8, tamat: u8| {
        let badan = serde_json::json!({ "bilik": bilik, "mula": mula, "tamat": tamat }).to_string();
        let req = axum::http::Request::post("/tempahan").header("content-type", "application/json").body(badan).unwrap();
        let r = http::router(s.clone()).oneshot(req).await.unwrap();
        let status = r.status().as_u16();
        let badan = axum::body::to_bytes(r.into_body(), 10_000).await.unwrap();
        (status, String::from_utf8_lossy(&badan).into_owned())
    };
    let ralat = |r: &(u16, String), status: u16, mesej: &str| {
        let json: serde_json::Value = serde_json::from_str(&r.1).unwrap_or_default();
        r.0 == status && json["ralat"] == mesej
    };
    let t = |bilik: &str, mula, tamat| Tempahan { bilik: bilik.into(), mula, tamat };

    // Perkhidmatan sahaja: tiada HTTP
    let s = Kongsi::default();
    let salah = [(7, 9), (17, 19), (10, 10), (11, 10), (8, 13)].map(|(a, b)| perkhidmatan::tempah(&s, t("A", a, b)));
    let betul = [(8, 10), (10, 14), (17, 18)].map(|(a, b)| perkhidmatan::tempah(&s, t("A", a, b)));
    let bertindih = perkhidmatan::tempah(&s, t("A", 9, 11));
    let bilik_lain = perkhidmatan::tempah(&s, t("B", 9, 11));
    let jumlah = s.lock().unwrap().senarai.len();

    // HTTP
    let h = Kongsi::default();
    let (cipta, awal) = (hantar(&h, "A", 9, 11).await, hantar(&h, "A", 6, 7).await);
    let (dua, jumlah_h) = (hantar(&h, "A", 10, 12).await, h.lock().unwrap().senarai.len());
    h.lock().unwrap().rosak = true;
    let rosak = hantar(&h, "B", 9, 11).await;

    // Import
    let i = Kongsi::default();
    let gagal = import::jalankan(&i, "A,9,11\nA,10,12\nB,3,4\nC,x,9\nB,9,10");
    let jumlah_i = i.lock().unwrap().senarai.len();

    let semakan = [
        ("perkhidmatan: masa", salah.iter().all(Result::is_err) && betul.iter().all(Result::is_ok)),
        ("perkhidmatan: bertindih", bertindih.is_err() && bilik_lain.is_ok() && jumlah == 4),
        (
            "HTTP: 201, 422 dan 409 dengan JSON",
            cipta.0 == 201 && ralat(&awal, 422, "masa tidak sah") && ralat(&dua, 409, "bilik sudah ditempah"),
        ),
        ("HTTP: ralat storan tidak bocor", ralat(&rosak, 500, "ralat dalaman") && jumlah_h == 1),
        ("import: peraturan yang sama", jumlah_i == 2),
        (
            "import: setiap baris yang gagal dilaporkan",
            gagal == ["baris 2: bilik sudah ditempah", "baris 3: masa tidak sah", "baris 4: jam bukan nombor"],
        ),
    ];
    for (nama, ok) in semakan {
        println!("[{}] {nama}", if ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
}
```

```text
[ ] perkhidmatan: masa
[ ] perkhidmatan: bertindih
[ ] HTTP: 201, 422 dan 409 dengan JSON
[ ] HTTP: ralat storan tidak bocor
[ ] import: peraturan yang sama
[ ] import: setiap baris yang gagal dilaporkan
0/6 lulus
```

## Tugasan

Ubah `Ralat`, `perkhidmatan`, `http` dan `import`. Jangan ubah `storan` atau pemeriksa.

1. `perkhidmatan::tempah` menolak masa yang tidak sah.
2. Ia menolak pertindihan. Semakan dan simpanan berada di bawah **satu** kunci.
3. HTTP: 201, 422 (`masa tidak sah`) dan 409 (`bilik sudah ditempah`), sebagai `{"ralat": "…"}`.
4. Ralat storan: 500 dengan `ralat dalaman`. Butirannya ke log sahaja.
5. Import mengikut peraturan yang sama.
6. Import melaporkan setiap baris yang gagal: `baris 2: bilik sudah ditempah`.

<details>
<summary>💡 Petunjuk 1: mula dari dalam</summary>

Tambah `MasaTidakSah` dan `Bertindih` pada `Ralat`. Pindahkan dua `if` daripada `http` ke `perkhidmatan`. Tugasan 5 siap dengan sendirinya.
</details>

<details>
<summary>💡 Petunjuk 2: satu kunci</summary>

`let mut storan = storan.lock().unwrap();` sebelum semakan pertindihan, dan `storan.simpan(t)` pada pembolehubah yang sama.
</details>

<details>
<summary>💡 Petunjuk 3: dua bahasa</summary>

`impl Display for Ralat` untuk manusia. `impl IntoResponse for Ralat` di dalam `mod http`, untuk status. Import hanya memerlukan `to_string()`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan semuanya di antara `type Kongsi` dan pemeriksa:

```rust,ignore
#[derive(Debug, PartialEq)]
enum Ralat {
    MasaTidakSah,
    Bertindih,
    Storan(String),
}

/// Untuk pengguna. Butiran storan tidak disebut.
impl std::fmt::Display for Ralat {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        f.write_str(match self {
            Ralat::MasaTidakSah => "masa tidak sah",
            Ralat::Bertindih => "bilik sudah ditempah",
            Ralat::Storan(_) => "ralat dalaman",
        })
    }
}

/// Peraturan perniagaan. Tiada HTTP, tiada CSV.
mod perkhidmatan {
    use super::*;

    const BUKA: u8 = 8;
    const TUTUP: u8 = 18;
    const PALING_LAMA: u8 = 4;

    pub fn tempah(storan: &Mutex<Storan>, t: Tempahan) -> Result<(), Ralat> {
        if t.mula < BUKA || t.tamat > TUTUP || t.mula >= t.tamat || t.tamat - t.mula > PALING_LAMA {
            return Err(Ralat::MasaTidakSah);
        }
        // Satu kunci bagi semakan DAN simpanan: tiada siapa boleh mencelah di antaranya
        let mut storan = storan.lock().unwrap();
        if storan.senarai.iter().any(|x| x.bilik == t.bilik && x.mula < t.tamat && t.mula < x.tamat) {
            return Err(Ralat::Bertindih);
        }
        storan.simpan(t).map_err(Ralat::Storan)
    }
}

/// Pintu 1: HTTP.
mod http {
    use super::*;

    impl IntoResponse for Ralat {
        fn into_response(self) -> Response {
            let status = match &self {
                Ralat::MasaTidakSah => StatusCode::UNPROCESSABLE_ENTITY,
                Ralat::Bertindih => StatusCode::CONFLICT,
                Ralat::Storan(butiran) => {
                    eprintln!("ERROR storan: {butiran}"); // projek sebenar: tracing::error!
                    StatusCode::INTERNAL_SERVER_ERROR
                }
            };
            (status, Json(serde_json::json!({ "ralat": self.to_string() }))).into_response()
        }
    }

    async fn tempah(State(s): State<Kongsi>, Json(t): Json<Tempahan>) -> Result<StatusCode, Ralat> {
        perkhidmatan::tempah(&s, t)?;
        Ok(StatusCode::CREATED)
    }

    pub fn router(s: Kongsi) -> Router {
        Router::new().route("/tempahan", post(tempah)).with_state(s)
    }
}

/// Pintu 2: import malam. Setiap baris: `bilik,mula,tamat`. Pulangkan mesej bagi baris yang gagal.
mod import {
    use super::*;

    fn satu(storan: &Mutex<Storan>, baris: &str) -> Result<(), String> {
        let medan: Vec<&str> = baris.split(',').collect();
        let [bilik, mula, tamat] = medan[..] else {
            return Err("perlu tiga medan".into());
        };
        let (Ok(mula), Ok(tamat)) = (mula.parse(), tamat.parse()) else {
            return Err("jam bukan nombor".into());
        };
        perkhidmatan::tempah(storan, Tempahan { bilik: bilik.into(), mula, tamat }).map_err(|e| e.to_string())
    }

    pub fn jalankan(storan: &Mutex<Storan>, csv: &str) -> Vec<String> {
        let hasil = csv.lines().map(|b| satu(storan, b)).enumerate();
        hasil.filter_map(|(i, r)| r.err().map(|e| format!("baris {}: {e}", i + 1))).collect()
    }
}
```

```text
[x] perkhidmatan: masa
[x] perkhidmatan: bertindih
[x] HTTP: 201, 422 dan 409 dengan JSON
[x] HTTP: ralat storan tidak bocor
[x] import: peraturan yang sama
[x] import: setiap baris yang gagal dilaporkan
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Handler menjadi dua baris.** Tiada `if` yang tinggal di dalamnya.
- **Import dibetulkan tanpa menulis satu peraturan pun.** Pintu ketiga pun akan begitu.
- **Dua ujian pertama tidak menggunakan HTTP.** Ia pendek, pantas, dan menyebut peraturan dengan jelas.
- **`peraturan` yang disimpan dalam `http`** masih lulus kedua-dua ujian HTTP. Hanya ujian terhadap `perkhidmatan` dan `import` yang menemuinya.

## 🏆 Cabaran

1. Pecahkan fail ini kepada `lib.rs`, `services/`, `handlers/` dan `bin/import.rs`. Jadikan `storan` tidak `pub`.
2. Tambah pintu ketiga: `batal`, melalui HTTP dan CLI. Siapa yang boleh membatalkan? Di mana peraturan itu tinggal?
3. Gantikan `Vec` dengan SQLite. Fail mana yang berubah?
4. Import kini menyimpan baris yang baik dan melangkau yang buruk. Tambah mod "semua atau tiada".
5. Ambil satu projek PHP lama anda. Lukis pintunya. Berapa kali setiap peraturan ditulis?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```text
bilik/
├── Cargo.toml                default-run = "bilik"
└── src/
    ├── main.rs               bilik::run().await
    ├── lib.rs                AppState, run()
    ├── models.rs             Tempahan
    ├── error.rs              Ralat dan Display-nya. Tiada axum
    ├── storan.rs             Storan
    ├── services/mod.rs       pub mod tempahan;
    ├── services/tempahan.rs  mod perkhidmatan
    ├── handlers/mod.rs       mod tempahan; impl IntoResponse, router
    ├── handlers/tempahan.rs  satu handler
    └── bin/import.rs         pintu kedua
```

Kebanyakannya salin dan tampal, dengan `pub` dan `use crate::…`. Dua fail memerlukan pemikiran:

```rust,ignore
// src/lib.rs
pub mod error;
mod handlers;
pub mod models;
pub mod services;
mod storan; // tanpa pub

pub use handlers::router;
use std::sync::{Arc, Mutex};

/// Pintu boleh memegangnya, tetapi tidak boleh melihat ke dalam.
#[derive(Clone, Default)]
pub struct AppState {
    storan: Arc<Mutex<storan::Storan>>,
}

pub async fn run() -> std::io::Result<()> {
    let pendengar = tokio::net::TcpListener::bind("127.0.0.1:3000").await?;
    axum::serve(pendengar, router(AppState::default())).await
}
```

```rust,ignore
// src/bin/import.rs
use bilik::{AppState, models::Tempahan, services::tempahan};

fn urai(baris: &str) -> Result<Tempahan, String> {
    let medan: Vec<&str> = baris.split(',').collect();
    let [bilik, mula, tamat] = medan[..] else {
        return Err("perlu tiga medan".into());
    };
    let (Ok(mula), Ok(tamat)) = (mula.parse(), tamat.parse()) else {
        return Err("jam bukan nombor".into());
    };
    Ok(Tempahan { bilik: bilik.into(), mula, tamat })
}

fn main() -> std::io::Result<()> {
    let state = AppState::default();
    for (i, baris) in std::io::stdin().lines().enumerate() {
        let hasil = urai(&baris?).and_then(|t| tempahan::tempah(&state, t).map_err(|e| e.to_string()));
        if let Err(e) = hasil {
            eprintln!("baris {}: {e}", i + 1);
        }
    }
    Ok(())
}
```

`services::tempahan::tempah` kini menerima `&AppState`, dan mengunci `state.storan`. `mod storan;` sahaja tidak mencukupi. Jika medan itu `pub`, import masih boleh memanggil `state.storan.lock().unwrap().simpan(…)`, walaupun ia tidak boleh menyebut nama `Storan`. Dengan medan peribadi, kedua-dua jalan ditutup:

```text
error[E0603]: module `storan` is private
error[E0616]: field `storan` of struct `AppState` is private
```

- Semakan makmal yang membaca `senarai` atau menetapkan `rosak` menjadi ujian **di dalam** crate, dalam `services/tempahan.rs` dan `handlers/mod.rs`. Selebihnya boleh duduk dalam `tests/`.
- Import dan pelayan ialah dua **proses**. Setiap satu mempunyai `Vec` sendiri, jadi tempahan yang diimport hilang apabila import tamat. Jawapan 3 membetulkannya.

</details>

<details><summary>Jawapan 2</summary>

Keputusan kami: pemilik tempahan, atau pentadbir. Peraturan itu tinggal dalam `services`, kerana kedua-dua pintu melaluinya. Di atas jawapan 1:

```rust,ignore
// src/models.rs: siapa yang meminta. Diisi oleh pintu, tidak pernah oleh JSON
#[derive(Clone, Debug)]
pub struct Pelaku {
    pub nama: String,
    pub pentadbir: bool,
}
```

Tambah `#[serde(skip)] pub oleh: String` pada `Tempahan`. `tempah` menerima `&Pelaku`, dan menulis `t.oleh = pelaku.nama.clone()` sendiri. Import menggunakan `Pelaku` bernama `import`. Tanpa `skip`, sesiapa boleh menempah atas nama orang lain dengan `{"oleh":"bos"}`.

```rust,ignore
// src/services/tempahan.rs
pub fn batal(state: &AppState, pelaku: &Pelaku, bilik: &str, mula: u8) -> Result<(), Ralat> {
    let mut storan = state.storan.lock().unwrap(); // semak dan buang di bawah satu kunci
    let i = storan.senarai.iter().position(|t| t.bilik == bilik && t.mula == mula).ok_or(Ralat::TiadaTempahan)?;
    if storan.senarai[i].oleh != pelaku.nama && !pelaku.pentadbir {
        return Err(Ralat::TidakDibenarkan);
    }
    storan.senarai.remove(i);
    Ok(())
}
```

```rust,ignore
// src/handlers/tempahan.rs, untuk .route("/tempahan/{bilik}/{mula}", delete(tempahan::batal))
pub async fn batal(
    State(s): State<AppState>,
    Extension(pelaku): Extension<Pelaku>,
    Path((bilik, mula)): Path<(String, u8)>,
) -> Result<StatusCode, Ralat> {
    services::tempahan::batal(&s, &pelaku, &bilik, mula)?;
    Ok(StatusCode::NO_CONTENT)
}
```

Tambah `TiadaTempahan` dan `TidakDibenarkan` pada `Ralat`. Compiler kemudian membawa anda ke dua `match`: `Display`, dan status dalam `handlers/mod.rs` (404 dan 403). Handler `tempah` yang lama juga menerima `Extension<Pelaku>` sekarang.

Pintu menjawab "siapa ini?", dan `services` menjawab "bolehkah dia?":

- **HTTP:** `Pelaku` dimasukkan oleh middleware yang sudah mengesahkan [sesi](session_management.md), bukan daripada badan permintaan atau header biasa. Jika middleware itu terlupa dipasang, `Extension` memberi 500. Pintu itu gagal dalam keadaan tertutup.
- **CLI:** `src/bin/batal.rs` membina `Pelaku { nama: "cli".into(), pentadbir: true }`. Sesiapa yang boleh menjalankannya di pelayan sudah boleh membuka pangkalan data. Ia hanya berguna selepas jawapan 3, apabila storan dikongsi antara proses.

</details>

<details><summary>Jawapan 3</summary>

Di atas jawapan 1, dengan `cargo add sqlx --features sqlite,runtime-tokio`:

| Fail | Perubahan |
|---|---|
| `storan.rs` | ditulis semula: SQL |
| `migrations/0001_tempahan.sql` | baharu |
| `lib.rs`, `main.rs` | `AppState` memegang `SqlitePool`, tiada lagi `Default`; `run()` membukanya dan menjalankan migrasi, jadi jenis ralatnya berubah |
| `error.rs` | `impl From<sqlx::Error> for Ralat` |
| `services/tempahan.rs` | `async`, dan `lock()` menjadi transaksi. **Peraturan masa tidak berubah** |
| `handlers/tempahan.rs` | satu `.await` |
| `bin/import.rs` | `#[tokio::main]`, buka pangkalan data, dan `match` menggantikan `and_then` kerana closure biasa tidak boleh `.await` |
| `models.rs`, `handlers/mod.rs` | tiada |

```rust,ignore
// src/storan.rs
use crate::models::Tempahan;
use sqlx::SqliteConnection;

pub async fn bertindih(db: &mut SqliteConnection, t: &Tempahan) -> Result<bool, sqlx::Error> {
    sqlx::query_scalar("SELECT EXISTS (SELECT 1 FROM tempahan WHERE bilik = ? AND mula < ? AND ? < tamat)")
        .bind(&t.bilik)
        .bind(t.tamat)
        .bind(t.mula)
        .fetch_one(db)
        .await
}

pub async fn simpan(db: &mut SqliteConnection, t: &Tempahan) -> Result<(), sqlx::Error> {
    sqlx::query("INSERT INTO tempahan (bilik, mula, tamat) VALUES (?, ?, ?)")
        .bind(&t.bilik)
        .bind(t.mula)
        .bind(t.tamat)
        .execute(db)
        .await?;
    Ok(())
}
```

Hujung `tempah`, selepas semakan masa:

```rust,ignore
    // Dahulu: storan.lock(). Kini kunci itu milik pangkalan data
    let mut tx = state.db.begin_with("BEGIN IMMEDIATE").await?;
    if storan::bertindih(&mut tx, &t).await? {
        return Err(Ralat::Bertindih); // drop menggulung balik
    }
    storan::simpan(&mut tx, &t).await?;
    tx.commit().await?;
    Ok(())
```

Harapan biasa ialah "hanya `storan` berubah". Itu benar bagi **SQL**, tetapi `async` merebak kepada setiap pemanggil, dan jaminan "tiada siapa mencelah" mesti dibina semula. `BEGIN IMMEDIATE` mengambil kunci penulis sebelum semakan. Kami menghantar lapan tempahan yang sama serentak, 50 kali: setiap kali, tepat satu berjaya.

Kini import dan pelayan membuka fail yang sama, dan melihat tempahan yang sama.

</details>

<details><summary>Jawapan 4</summary>

"Semua atau tiada" ialah peraturan, jadi ia tinggal dalam `services`. Di atas jawapan 1, asingkan bahagian yang memerlukan kunci yang **sudah** dipegang:

```rust,ignore
// src/services/tempahan.rs
pub fn tempah(state: &AppState, t: Tempahan) -> Result<(), Ralat> {
    satu(&mut state.storan.lock().unwrap(), t)
}

/// Semua disimpan, atau tiada langsung. `Err`: indeks dan sebab bagi setiap yang gagal.
pub fn tempah_semua(state: &AppState, semua: Vec<Tempahan>) -> Result<(), Vec<(usize, Ralat)>> {
    let mut storan = state.storan.lock().unwrap();
    let asal = storan.senarai.len();
    let hasil = semua.into_iter().map(|t| satu(&mut storan, t)).enumerate();
    let gagal: Vec<_> = hasil.filter_map(|(i, r)| r.err().map(|e| (i, e))).collect();
    if gagal.is_empty() {
        return Ok(());
    }
    storan.senarai.truncate(asal); // buang apa yang sempat ditambah
    Err(gagal)
}

fn satu(storan: &mut Storan, t: Tempahan) -> Result<(), Ralat> {
    if t.mula < BUKA || t.tamat > TUTUP || t.mula >= t.tamat || t.tamat - t.mula > PALING_LAMA {
        return Err(Ralat::MasaTidakSah);
    }
    if storan.senarai.iter().any(|x| x.bilik == t.bilik && x.mula < t.tamat && t.mula < x.tamat) {
        return Err(Ralat::Bertindih);
    }
    storan.simpan(t).map_err(Ralat::Storan)
}
```

- **Kunci dipegang sepanjang kerja.** Tanpa itu, orang lain boleh menempah di tengah-tengah, dan `truncate` memadam tempahan **mereka**.
- **Jangan panggil `tempah` di dalam `tempah_semua`.** Ia mengunci `Mutex` yang sama sekali lagi, dan program tergantung atau panic.
- Setiap baris disimpan dahulu, kemudian dibuang jika perlu. Dengan cara itu, dua baris yang bertindih **sesama sendiri** dalam fail turut ditemui, dan semua ralat dilaporkan sekali gus.

Import membaca semua baris dahulu. Jika satu pun tidak boleh dibaca, ia melaporkannya dan berhenti sebelum memanggil `tempah_semua`. Pilih mod itu dengan satu bendera, seperti `--semua`. Selepas jawapan 3, `truncate` tidak diperlukan lagi: satu transaksi bagi semua baris, dan tiada `commit` jika ada yang gagal.

</details>

<details><summary>Jawapan 5</summary>

Mula daripada jadual, bukan daripada menu. Setiap fail yang **menulis** ke jadual itu ialah satu pintu, termasuk kerja cron dan skrip yang dijalankan dengan tangan:

```bash
grep -rlE '(INSERT INTO|UPDATE|DELETE FROM) staf' --include='*.php' .
```

Kemudian pilih satu peraturan, dan cari pintu yang tidak menyebutnya:

```bash
grep -rlE '(INSERT INTO|UPDATE|DELETE FROM) staf' --include='*.php' . | xargs grep -L '1700'
```

Kami mencubanya pada dua fail kecil yang meniru senario bab ini. Yang pertama memberi `simpan_staf.php` dan `cron_import.php`. Yang kedua memberi `cron_import.php` sahaja: pintu belakang itu. Lukis hasil anda sebagai jadual:

| Peraturan | `simpan_staf.php` | `cron_import.php` |
|---|---|---|
| gaji minimum | baris 2 | **tiada** |

Cara membaca jadual anda sendiri:

- **Sel kosong** ialah pepijat yang mungkin sudah berlaku. Semak data dalam jadual itu, bukan kodnya sahaja.
- **Dua sel dengan nilai berbeza**, seperti 1700 dan 1500, bermakna satu daripadanya sudah lapuk.
- **Peraturan yang hanya ada dalam JavaScript** dikira sebagai tiada.

`grep` hanya menemui apa yang anda terfikir untuk mencari. Peraturan yang ditulis sebagai `$gajiMin` atau disimpan dalam pangkalan data memerlukan pembacaan.

Anda tidak perlu menunggu Rust. Satu fungsi PHP `daftar_staf()` yang dipanggil oleh kedua-dua fail sudah menutup pintu itu, dan ia kemudian menjadi `services::staf::daftar`.

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.** `src/main.rs` mengandungi `mod services;`, dan `src/lib.rs` juga. Berapa kali `services` dikompil?

<details><summary>Jawapan</summary>

Dua kali, sebagai dua module yang berasingan. `services::Staf` dalam `main` bukan jenis yang sama dengan `api_staf::services::Staf`.
</details>

**2. Pilihan berganda.** "Staf dalam tempoh percubaan tidak boleh memohon cuti." Di mana?

- A) JavaScript dalam borang  B) handler  C) `services`  D) `WHERE` dalam `db`

<details><summary>Jawapan</summary>

**C.** A boleh dipintas. B hanya melindungi satu pintu. D menyembunyikan peraturan itu di dalam SQL, dan hasilnya kelihatan seperti "staf tidak dijumpai".
</details>

**3. Cari bug.** `services::staf::daftar` memulangkan `Result<Json<Staf>, StatusCode>`.

<details><summary>Jawapan</summary>

Kedua-dua jenis itu ialah HTTP. Import mesti membuka `Json` dan mentafsir 409. Pulangkan `Result<Staf, Ralat>`.
</details>

**4. Betulkan.** Fail `.env.production` dengan kata laluan sebenar berada dalam repo sejak setahun lalu.

<details><summary>Jawapan</summary>

Tukar kata laluan itu dahulu. Kemudian `git rm --cached .env.production`, dan `.env*` dengan `!.env.example` dalam `.gitignore`. Sejarah masih menyimpannya, sebab itu langkah pertama ialah menukar.
</details>

**5. Terangkan.** Kenapa `main.rs` patut hanya memanggil `run()`?

<details><summary>Jawapan</summary>

Kerana `tests/` dan binari lain hanya boleh melihat library. Apa-apa yang tinggal dalam `main.rs` tidak boleh diuji atau digunakan semula.
</details>

**6. Senario.** Rakan sekerja mahu enam crate dalam workspace untuk sebuah laman dengan empat halaman.

<details><summary>Jawapan</summary>

Tanya masalah yang diselesaikan. Module dengan `pub` yang betul sudah menjaga garis itu. Memecahkan kemudian adalah mudah **jika** arah kebergantungan sudah betul. Menggabungkan enam `Cargo.toml` tidak semudah itu.
</details>

---

# 📌 Intipati

- Peraturan tinggal di tempat yang dilalui oleh **setiap** pintu.
- Anak panah pergi satu arah: pintu → `services` → `db`.
- `services` tidak tahu HTTP. `db` tidak tahu peraturan.
- `main.rs` memanggil `run()`. Selebihnya dalam `lib.rs`.
- `mod db;` tanpa `pub` menolak jalan pintas ke SQL.
- `.env*` dan `!.env.example`, bukan `.env` sahaja.
- Mulakan kecil. Pecahkan apabila pintu kedua tiba.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Deployment](deployment.md) | **Seterusnya:** jalankan ia di pelayan |
| [CRUD](crud.md) | web app penuh dengan susunan ini |
| [Modules](modules_project_structure.md) | `pub`, `pub(crate)` dan fasad |
| [Cargo](cargo.md) | workspace dan ciri |
| [Error Handling](error_handling.md) | mereka bentuk `Ralat` |
| [Audit Trail](audit_trail_logging.md) | transaksi yang merentas beberapa fungsi `db` |

---

# 📋 Rujukan Pantas: Di Mana Saya Letak Ini?

| Kod | Tempat |
|---|---|
| membaca `std::env::var` | `config.rs` sahaja |
| kolam, pelanggan HTTP | `state.rs` |
| senarai laluan | `routes.rs` |
| `Json`, `Path`, `StatusCode`, `Redirect` | `handlers/` |
| "tidak boleh", "mesti", "paling banyak" | `services/` |
| `SELECT`, `INSERT` | `db/` |
| kekangan `UNIQUE` → ralat perniagaan | `db/` |
| ralat perniagaan → status | `handlers/mod.rs` |
| struct yang dikongsi | `models/` |
| kerja berjadual, import | `src/bin/` atau subarahan `clap` |
| ujian peraturan | terhadap `services` |
| ujian laluan | `tests/`, dengan `oneshot` |

### Sebelum production

- [ ] Tiada rahsia dalam repo; `git check-ignore .env.production` memberi jawapan
- [ ] Setiap laluan yang mengubah data memeriksa siapa pemanggilnya: [Web Security](web_security.md)
- [ ] Ralat 500 tidak menyebut SQL, laluan fail atau nama pelayan
- [ ] `cargo clippy --all-targets -- -D warnings` dan `cargo test` lulus
- [ ] Perubahan penting diaudit: [Audit Trail](audit_trail_logging.md)
- [ ] *Health check*, penutupan yang sopan dan cara berpatah balik: [Deployment](deployment.md)

---

*Pintu baharu akan sentiasa dibuka. Pastikan peraturannya sudah berada di dalam rumah.* 🦀
