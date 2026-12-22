# 🌐 Axum — Web Framework Rust yang Moden

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Async/Await Asas](async.md), [Error Handling](error_handling.md), [Serde (JSON/TOML)](serde.md)
>
> 🎯 **Anda akan boleh:**
> - bina REST API dengan router, extractor (susunan yang betul) dan state
> - reka satu `AppError` yang `IntoResponse` dan fahami penolakan automatik 400/415/422
> - susun middleware Tower dengan betul (`Router::layer` lawan `ServiceBuilder`)
> - uji Router tanpa rangkaian dengan `oneshot`
> - baca dan betulkan 5 ralat axum yang paling biasa
>
> ➡️ **Seterusnya:** [Askama Templating](askama_guide.md) · 🔗 **Berkaitan:** [Askama Templating](askama_guide.md), [Web Security](web_security.md), [Struktur Aplikasi](struktur_aplikasi.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk Axum 0.8: router, extractor, response (`IntoResponse`),
> state, ralat aplikasi, middleware Tower, WebSocket/SSE, dan menguji Router tanpa rangkaian.
> Sesi dan login ada dalam [Session Management](session_management.md); keselamatan (JWT, CSRF,
> header) dalam [Web Security](web_security.md); health check dan graceful shutdown dalam
> [Deployment](deployment.md); template HTML dalam [Askama](askama_guide.md).

---

## 🎬 Senario: API Pekerja daripada PHP ke Rust

Pasukan anda ada API pekerja dalam PHP: `GET /pekerja`, `POST /pekerja`, `DELETE /pekerja/{id}`.
Ia berfungsi, tetapi setiap minggu ada laporan seperti:

```text
- POST tanpa medan "gaji" diterima, dan rekod disimpan dengan gaji NULL.
- GET /pekerja/abc memulangkan 500 dengan stack trace penuh kepada pengguna.
- Seorang pembangun lupa semakan login pada satu laluan baru.
- Ralat ditulis dalam 3 format JSON yang berbeza, ikut siapa yang menulis kod.
```

Axum menyelesaikan masalah ini dengan **jenis**: badan permintaan di-parse terus ke struct
(medan yang hilang ditolak sebelum handler berjalan), parameter laluan mesti boleh ditukar ke
`u32`, middleware membungkus kumpulan laluan sekali gus, dan satu jenis `AppError` menentukan
format setiap ralat. Bab ini membina API itu dan mengujinya tanpa membuka port.

## 🤔 Fikir Dulu

1. Kalau parameter handler ialah `Json<BuatPekerja>` dan klien menghantar JSON tanpa satu medan,
   adakah kod handler anda dijalankan?
2. Kenapa `async fn kemaskini(Json(b): Json<X>, Path(id): Path<u32>)` ditolak oleh compiler,
   sedangkan susunan terbalik diterima?
3. Anda menambah `.layer(A)` kemudian `.layer(B)`. Mana yang melihat permintaan dahulu?
4. Laluan `"/pekerja/:id"` daripada tutorial lama. Apa yang berlaku dalam axum 0.8?

## 🗺️ Visual: Perjalanan Satu Permintaan

```text
GET /pekerja/7                                                        respons
    │                                                                    ▲
    ▼                                                                    │
┌─ layer paling luar (cth. Trace) ──────────────────────────────────────────┐
│ ┌─ layer dalam (cth. auth) ─────────────────────────────────────────────┐ │
│ │  Router: padankan laluan "/pekerja/{id}" + kaedah GET                 │ │
│ │     │                                                     ▲           │ │
│ │     ▼                                                     │           │ │
│ │  Extractor:  State<AppState>  Path<u32>  [Json<T> — TERAKHIR]         │ │
│ │     │  gagal? → penolakan automatik (400 / 415 / 422) ────┤           │ │
│ │     ▼                                                     │           │ │
│ │  handler(state, id) → Result<Json<Pekerja>, AppError> ──► IntoResponse│ │
│ └───────────────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────────────────┘
```

## 🏢 Analogi: Kaunter Perkhidmatan

- **Router** ialah papan tanda di lobi: "Permohonan cuti → kaunter 3".
- **Extractor** ialah kerani yang menyemak borang **sebelum** pegawai melihatnya. Borang tanpa
  tandatangan dipulangkan terus (penolakan 400/422); pegawai tidak pernah membuang masa.
- **State** ialah fail rujukan pejabat yang dikongsi semua kaunter (pool DB, config).
- **Middleware** ialah pengawal di pintu: pengawal luar mencatat semua yang masuk, pengawal dalam
  menyemak pas sebelum ke kaunter tertentu.
- **`IntoResponse`** ialah slip balasan bercetak: setiap kaunter memberi slip dalam format yang sama.

---

## Kenapa Axum?

```text
Axum = web framework dari tim Tokio
     = dibina di atas Tower (middleware ecosystem)
     = ergonomic, composable, production-ready

Keunggulan Axum:
  ✔ Extractor system — TypeSafe, ergonomic
  ✔ Tower compatibility — guna ribuan Tower middleware
  ✔ Error handling — type-safe, expressive
  ✔ Macroless routing — tiada proc macro
  ✔ Nested routing — compose router dengan mudah
  ✔ WebSocket (feature "ws") dan Server-Sent Events

Berbanding frameworks lain:
  Actix-web: Cepat tapi API lebih verbose, guna Actor model
  Rocket:    Ergonomic tapi guna proc macros, slower compile
  Warp:      Functional tapi API sukar untuk beginner
  Axum:      Balance antara ergonomics + composability + performance
```

---

## Peta Pembelajaran

```
Bahagian 1  → Setup & Hello World
Bahagian 2  → Routing
Bahagian 3  → Extractors — Baca Request
Bahagian 4  → Response — Hantar Balas
Bahagian 5  → State — Data Kongsi
Bahagian 6  → Error Handling
Bahagian 7  → Middleware & Layer
Bahagian 8  → Nested Router & Modular App
Bahagian 9  → WebSocket & SSE
🔬          → Di Bawah Tabir
🧪          → Dari Salah ke Betul: 5 ralat
🏗️          → Makmal: REST API Pekerja (diuji tanpa rangkaian)
```

---

# BAHAGIAN 1: Setup & Hello World 🚀

## Cargo.toml

```toml
[dependencies]
axum         = "0.8"
tokio        = { version = "1", features = ["full"] }
tower        = "0.5"
tower-http   = { version = "0.6", features = [
    "cors",
    "trace",
    "timeout",
    "compression-gzip",
    "set-header",
] }
serde        = { version = "1", features = ["derive"] }
serde_json   = "1"
tracing      = "0.1"
tracing-subscriber = { version = "0.3", features = ["env-filter"] }
```

> 📌 **Versi:** Panduan ini ditulis untuk **axum 0.8**. Kalau projek anda masih **axum 0.7**, ada 2 perbezaan utama:
>
> | Perkara | axum 0.7 | axum 0.8 |
> |---|---|---|
> | Path parameter | `"/pekerja/:id"` | `"/pekerja/{id}"` |
> | Wildcard | `"/static/*laluan"` | `"/static/{*laluan}"` |
> | Custom extractor (`FromRequestParts`) | perlu `#[async_trait]` | **tanpa** `#[async_trait]` (async fn dalam trait — Rust 1.75+) |
>
> Kalau tersilap guna syntax `:id` dalam 0.8, router **panic semasa startup**, bukan ralat compile
> (Ralat 1). Jadi semak semua route bila naik taraf.

## Hello World Minimum

```rust
// src/main.rs
use axum::{Router, routing::get};

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/", get(halaman_utama));

    let pendengar = tokio::net::TcpListener::bind("0.0.0.0:3000")
        .await
        .unwrap();

    println!("Server berjalan pada http://localhost:3000");
    axum::serve(pendengar, app).await.unwrap();
}

async fn halaman_utama() -> &'static str {
    "Halo dari Axum! 🦀"
}
```

---

## Handler — Anatomi Asas

```rust
use axum::{
    Router,
    routing::{get, post, put, delete, patch},
    response::IntoResponse,
    http::StatusCode,
};

// Handler boleh return apa-apa yang impl IntoResponse
async fn handler_string()    -> &'static str { "String" }
async fn handler_owned()     -> String       { "Owned String".into() }
async fn handler_status()    -> StatusCode   { StatusCode::OK }
async fn handler_tuple()     -> (StatusCode, &'static str) {
    (StatusCode::CREATED, "Berjaya dicipta")
}
async fn handler_impl_resp() -> impl IntoResponse {
    (StatusCode::OK, "Response via impl")
}

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/get",    get(handler_string))
        .route("/post",   post(handler_owned))
        .route("/put",    put(handler_status))
        .route("/delete", delete(handler_tuple))
        .route("/patch",  patch(handler_impl_resp))
        // Satu route boleh handle banyak method
        .route("/multi",  get(handler_string).post(handler_owned));

    axum::serve(
        tokio::net::TcpListener::bind("0.0.0.0:3000").await.unwrap(),
        app
    ).await.unwrap();
}
```

---

# BAHAGIAN 2: Routing 🗺️

## Route Patterns

```rust
use axum::{
    Router,
    routing::get,
    extract::Path,
};

async fn senarai()                   -> String { "Senarai".into() }
async fn dapatkan(Path(id): Path<u32>) -> String { format!("Item #{}", id) }
async fn versi_dua()                 -> String { "v2".into() }
async fn wildcard(Path(p): Path<String>) -> String { format!("Path: {}", p) }

#[tokio::main]
async fn main() {
    let app = Router::new()
        // ── Path biasa ──────────────────────────────────────
        .route("/pekerja",           get(senarai))
        .route("/pekerja/{id}",      get(dapatkan))

        // ── Wildcard (*) — match semua ──────────────────────
        .route("/static/{*laluan}",  get(wildcard))

        // ── Nested routes ───────────────────────────────────
        .nest("/api/v1", Router::new()
            .route("/pekerja",    get(senarai))
            .route("/pekerja/{id}", get(dapatkan))
        )
        .nest("/api/v2", Router::new()
            .route("/pekerja", get(versi_dua))
        )

        // ── Fallback ─────────────────────────────────────────
        .fallback(handler_404);

    axum::serve(
        tokio::net::TcpListener::bind("0.0.0.0:3000").await.unwrap(),
        app
    ).await.unwrap();
}

async fn handler_404() -> (axum::http::StatusCode, &'static str) {
    (axum::http::StatusCode::NOT_FOUND, "Halaman tidak dijumpai")
}
```

---

## Router Modular

```rust,ignore
// src/routes/pekerja.rs
use axum::{Router, routing::{get, post, put, delete}, extract::Path};

pub fn router() -> Router {
    Router::new()
        .route("/",    get(senarai).post(buat))
        .route("/{id}", get(dapatkan).put(kemaskini).delete(padam))
}

async fn senarai()                     -> String { "Senarai pekerja".into() }
async fn buat()                        -> String { "Buat pekerja".into() }
async fn dapatkan(Path(id): Path<u32>) -> String { format!("Pekerja #{}", id) }
async fn kemaskini(Path(id): Path<u32>) -> String { format!("Kemaskini #{}", id) }
async fn padam(Path(id): Path<u32>)    -> String { format!("Padam #{}", id) }

// src/main.rs
fn bina_app() -> Router {
    Router::new()
        .nest("/pekerja",   pekerja::router())
        .nest("/kehadiran", kehadiran::router())
}
```

---

## 🧠 Brain Teaser #1

Apakah perbezaan antara `.route()` dan `.nest()`?

<details>
<summary>👀 Jawapan</summary>

```rust,ignore
// .route() — match path TEPAT
router.route("/api/v1/pekerja", get(handler))
// Hanya match "/api/v1/pekerja" sahaja (exact match)

// .nest() — match path PREFIX dan strip prefix
router.nest("/api/v1", inner_router)
// Match "/api/v1/*" dan hantar ke inner_router
// TAPI prefix "/api/v1" di-strip dari path yang dihantar!

// Contoh:
// Request: GET /api/v1/pekerja
// Selepas .nest("/api/v1"):
// inner_router nampak: GET /pekerja
// (bukan GET /api/v1/pekerja)

// Implikasi:
// inner_router.route("/pekerja", handler)  ← BETUL
// inner_router.route("/api/v1/pekerja", handler)  ← TIDAK MATCH!

// Satu lagi perbezaan:
// .route() boleh ada multiple handlers untuk HTTP methods berbeza:
//   router.route("/x", get(a).post(b).delete(c))
//
// .nest() hanya satu router:
//   router.nest("/api", inner_router)
```
</details>

---

# BAHAGIAN 3: Extractors — Baca Request 📥

## Semua Extractor Utama

```rust
use axum::{
    Form, Json,
    body::Bytes,
    extract::{Path, Query},
    http::{HeaderMap, Method, Uri},
};
use serde::Deserialize;

// ── Path Extractor ────────────────────────────────────────────
async fn satu_param(Path(id): Path<u32>) -> String {
    format!("ID: {}", id)
}

async fn banyak_param(Path((bahagian, id)): Path<(String, u32)>) -> String {
    format!("{}/{}", bahagian, id)
}

// ── Query String Extractor ────────────────────────────────────
#[derive(Deserialize)]
struct QuerySaring {
    cari:     Option<String>,
    halaman:  Option<u32>,
    saiz:     Option<u32>,
    aktif:    Option<bool>,
}

async fn dengan_query(Query(q): Query<QuerySaring>) -> String {
    format!("Cari: {:?}, Halaman: {:?}",
        q.cari, q.halaman)
}

// ── JSON Body Extractor ───────────────────────────────────────
#[derive(Deserialize)]
struct BuatPekerja {
    nama:     String,
    bahagian: String,
    gaji:     f64,
}

async fn dari_json(Json(body): Json<BuatPekerja>) -> String {
    format!("Buat: {} di {}", body.nama, body.bahagian)
}

// ── Form Data Extractor ───────────────────────────────────────
#[derive(Deserialize)]
struct FormLogin {
    username: String,
    password: String,
}

async fn dari_form(Form(data): Form<FormLogin>) -> String {
    format!("Login: {}", data.username)
}

// ── Header Extractor ──────────────────────────────────────────
async fn dari_header(
    headers: HeaderMap,
) -> String {
    let ua = headers.get("user-agent")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("unknown");
    format!("User-Agent: {}", ua)
}

// ── Raw Request Info ─────────────────────────────────────────
async fn request_info(
    method:  Method,
    uri:     Uri,
    headers: HeaderMap,
    body:    Bytes,
) -> String {
    format!("{} {} ({} bytes)", method, uri, body.len())
}

// ── Optional Extractor ───────────────────────────────────────
async fn optional_query(
    Query(q): Query<QuerySaring>
) -> String {
    // QuerySaring dengan Option fields — tidak akan panic kalau kosong
    match q.cari {
        Some(c) => format!("Cari: {}", c),
        None    => "Tiada filter".into(),
    }
}
```

## Peraturan Susunan: Yang Memakan Body Mesti Terakhir

Badan permintaan hanya boleh dibaca **sekali**. Extractor yang membacanya (`Json`, `Form`, `Bytes`,
`String`, `Request`) melaksanakan `FromRequest` dan mesti menjadi **parameter terakhir**. Yang lain
(`Path`, `Query`, `State`, `HeaderMap`, `Method`) hanya membaca bahagian kepala (`FromRequestParts`)
dan boleh diletak di mana-mana sebelum itu. Melanggar peraturan ini memberi ralat compile yang
kabur (Ralat 2); tambah `#[axum::debug_handler]` pada handler untuk mesej yang jelas.

## Penolakan Automatik

Kalau extractor gagal, axum memulangkan respons ralat **tanpa memanggil handler**. Output sebenar
untuk `Json<BuatPekerja>` (medan `nama: String`, `gaji_sen: u64`) dan `Path<u32>`:

```text
POST /pekerja  (tiada Content-Type)        → 415 Unsupported Media Type | Expected request with `Content-Type: application/json`
POST /pekerja  {"nama":"Ali",              → 400 Bad Request | Failed to parse the request body as JSON: EOF while parsing a value at line 1 column 14
POST /pekerja  {"nama":"Ali"}              → 422 Unprocessable Entity | Failed to deserialize the JSON body into the target type: missing field `gaji_sen` at line 1 column 14
POST /pekerja  {..., "gaji_sen":-5}        → 422 Unprocessable Entity | Failed to deserialize the JSON body into the target type: gaji_sen: invalid value: integer `-5`, expected u64 at line 1 column 27
GET  /pekerja/abc                          → 400 Bad Request | Invalid URL: Cannot parse `abc` to a `u32`
```

Laporan "gaji NULL" dalam senario tidak boleh berlaku: struct tanpa `Option` menolak medan yang
hilang. Perhatikan respons penolakan ini **teks biasa**, bukan JSON API anda. Untuk format yang
seragam, balut extractor sendiri (lihat Cabaran dalam makmal).

---

## Custom Extractor

```rust
use axum::{
    extract::{FromRequestParts, FromRequest},
    http::{request::Parts, StatusCode, HeaderMap},
};
// axum 0.8: TIDAK perlu `async_trait` lagi — trait guna async fn native

// ── Extract Bearer Token ──────────────────────────────────────
struct BearerToken(String);

impl<S> FromRequestParts<S> for BearerToken
where
    S: Send + Sync,
{
    type Rejection = (StatusCode, &'static str);

    async fn from_request_parts(
        parts: &mut Parts,
        _state: &S,
    ) -> Result<Self, Self::Rejection> {
        let token = parts.headers
            .get("authorization")
            .and_then(|v| v.to_str().ok())
            .and_then(|s| s.strip_prefix("Bearer "))
            .ok_or((StatusCode::UNAUTHORIZED, "Token diperlukan"))?;

        Ok(BearerToken(token.to_string()))
    }
}

// Guna dalam handler
async fn endpoint_selamat(BearerToken(token): BearerToken) -> String {
    // Header HTTP ialah ASCII (to_str() menolak selainnya), jadi potongan ikut bait selamat di sini
    format!("Token: {}...", &token[..8.min(token.len())])
}

// ── Extract Claims dari JWT ───────────────────────────────────
#[derive(Clone)]
struct ClaimsUser {
    id:        u32,
    username:  String,
    peranan:   Vec<String>,
}

impl<S> FromRequestParts<S> for ClaimsUser
where
    S: Send + Sync,
{
    type Rejection = (StatusCode, &'static str);

    async fn from_request_parts(
        parts: &mut Parts,
        _state: &S,
    ) -> Result<Self, Self::Rejection> {
        // Ambil dari extension (diset oleh auth middleware)
        parts.extensions
            .get::<ClaimsUser>()
            .cloned()
            .ok_or((StatusCode::UNAUTHORIZED, "Tidak log masuk"))
    }
}

async fn profil(pengguna: ClaimsUser) -> String {
    format!("Halo, {}!", pengguna.username)
}
```

---

# BAHAGIAN 4: Response — Hantar Balas 📤

## Semua Cara Hantar Response

```rust
use axum::{
    response::{IntoResponse, Response, Json, Html, Redirect},
    http::{StatusCode, header, HeaderValue},
};
use serde::Serialize;

// ── String / bytes ────────────────────────────────────────────
async fn teks()  -> &'static str { "Teks biasa" }
async fn owned() -> String       { "Owned string".into() }

// ── Status code ───────────────────────────────────────────────
async fn kosong()  -> StatusCode { StatusCode::NO_CONTENT }
async fn ralat()   -> StatusCode { StatusCode::INTERNAL_SERVER_ERROR }

// ── Tuple (status + body) ─────────────────────────────────────
async fn tuple_resp() -> (StatusCode, String) {
    (StatusCode::CREATED, "Berjaya!".into())
}

// ── JSON Response ─────────────────────────────────────────────
#[derive(Serialize)]
struct ApiOk<T: Serialize> {
    berjaya: bool,
    data:    T,
}

async fn json_resp() -> Json<ApiOk<Vec<&'static str>>> {
    Json(ApiOk {
        berjaya: true,
        data:    vec!["ali", "siti"],
    })
}

// ── HTML Response ─────────────────────────────────────────────
async fn html_resp() -> Html<String> {
    Html("<h1>Halo HTML!</h1>".into())
}

// ── Redirect ──────────────────────────────────────────────────
async fn redirect() -> Redirect {
    Redirect::to("/halaman-baru")
}

// ── Custom headers ────────────────────────────────────────────
async fn dengan_header() -> impl IntoResponse {
    (
        StatusCode::OK,
        [(header::CONTENT_TYPE, "application/json"),
         (header::CACHE_CONTROL, "no-cache")],
        r#"{"mesej":"ok"}"#,
    )
}

// ── Custom Response builder ───────────────────────────────────
async fn custom_resp() -> Response {
    Response::builder()
        .status(StatusCode::OK)
        .header(header::CONTENT_TYPE, "text/plain")
        .header("x-custom", "nilai")
        .body(axum::body::Body::from("Custom body"))
        .unwrap()
}

// ── File download ─────────────────────────────────────────────
async fn download() -> impl IntoResponse {
    let data = b"Kandungan fail...".to_vec();
    (
        StatusCode::OK,
        [
            (header::CONTENT_TYPE,        "application/octet-stream"),
            (header::CONTENT_DISPOSITION, "attachment; filename=\"data.txt\""),
        ],
        data,
    )
}
```

---

# BAHAGIAN 5: State — Data Kongsi 🏛️

## AppState Pattern

```rust
use axum::{Router, routing::get, extract::State};
use sqlx::MySqlPool;
use std::sync::Arc;

// ── State struct ──────────────────────────────────────────────
#[derive(Clone)]
struct AppState {
    db:     MySqlPool,
    config: Arc<Config>,
}

#[derive(Debug)]
struct Config {
    nama_app: String,
    versi:    String,
    debug:    bool,
}

// ── State dalam handler ───────────────────────────────────────
async fn dengan_state(
    State(state): State<AppState>,
) -> String {
    format!("{} v{}", state.config.nama_app, state.config.versi)
}

// ── State extraction berbeza ──────────────────────────────────

// Cara 1: Extract seluruh state
async fn handler_penuh(State(state): State<AppState>) -> String {
    state.config.nama_app.clone()
}

// Cara 2: Subset state (impl FromRef)
use axum::extract::FromRef;

#[derive(Clone)]
struct DbState(MySqlPool);

impl FromRef<AppState> for DbState {
    fn from_ref(state: &AppState) -> Self {
        DbState(state.db.clone())
    }
}

async fn handler_db(State(db): State<DbState>) -> String {
    // Hanya perlu DB, bukan seluruh AppState
    "DB handler".into()
}

// ── Setup ─────────────────────────────────────────────────────
async fn setup() {
    let state = AppState {
        db:     MySqlPool::connect("mysql://localhost/db").await.unwrap(),
        config: Arc::new(Config {
            nama_app: "API Pekerja".into(),
            versi:    "2.0".into(),
            debug:    false,
        }),
    };

    let app = Router::new()
        .route("/",   get(dengan_state))
        .route("/db", get(handler_db))
        .with_state(state);

    axum::serve(
        tokio::net::TcpListener::bind("0.0.0.0:3000").await.unwrap(),
        app
    ).await.unwrap();
}
```

---

## Multiple State Types

```rust
use axum::{Router, routing::get, extract::State};
use std::sync::Arc;
use deadpool_redis::Pool as RedisPool;

#[derive(Clone)]
struct AppState {
    db:    Arc<sqlx::MySqlPool>,
    redis: RedisPool,
    jwt:   Arc<JwtConfig>,
}

struct JwtConfig {
    rahsia: String,
    tamat:  u64,
}

// Extrak bahagian state sahaja
use axum::extract::FromRef;

impl FromRef<AppState> for Arc<sqlx::MySqlPool> {
    fn from_ref(s: &AppState) -> Self { Arc::clone(&s.db) }
}

impl FromRef<AppState> for RedisPool {
    fn from_ref(s: &AppState) -> Self { s.redis.clone() }
}

impl FromRef<AppState> for Arc<JwtConfig> {
    fn from_ref(s: &AppState) -> Self { Arc::clone(&s.jwt) }
}

// Handler boleh minta bahagian yang perlu sahaja!
async fn hanya_db(State(db): State<Arc<sqlx::MySqlPool>>) -> String {
    "DB handler".into()
}

async fn hanya_redis(State(redis): State<RedisPool>) -> String {
    "Redis handler".into()
}

async fn semua(State(state): State<AppState>) -> String {
    "Full state".into()
}
```

---

# BAHAGIAN 6: Error Handling ⚠️

## AppError dengan IntoResponse

```rust
use axum::{
    response::{IntoResponse, Response, Json},
    http::StatusCode,
};
use serde_json::json;
use thiserror::Error;

// ── Define error types ────────────────────────────────────────
#[derive(Debug, Error)]
pub enum AppError {
    #[error("Tidak dijumpai: {0}")]
    TidakJumpai(String),

    #[error("Input tidak sah: {0}")]
    InputTidakSah(String),

    #[error("Tidak dibenarkan")]
    TidakDibenarkan,

    #[error("Dilarang: {0}")]
    Dilarang(String),

    #[error("Konflik: {0}")]
    Konflik(String),

    #[error("Database error: {0}")]
    Database(#[from] sqlx::Error),

    #[error("Ralat dalaman")]
    Dalaman(#[source] Box<dyn std::error::Error + Send + Sync>),
}

// ── Implement IntoResponse ────────────────────────────────────
impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let (status, kod, mesej) = match &self {
            AppError::TidakJumpai(m)    => (StatusCode::NOT_FOUND,            404, m.clone()),
            AppError::InputTidakSah(m)  => (StatusCode::UNPROCESSABLE_ENTITY, 422, m.clone()),
            AppError::TidakDibenarkan   => (StatusCode::UNAUTHORIZED,         401, "Tidak dibenarkan".into()),
            AppError::Dilarang(m)       => (StatusCode::FORBIDDEN,            403, m.clone()),
            AppError::Konflik(m)        => (StatusCode::CONFLICT,             409, m.clone()),
            AppError::Database(e) => {
                tracing::error!("DB error: {}", e);
                (StatusCode::INTERNAL_SERVER_ERROR, 500, "Ralat pangkalan data".into())
            }
            AppError::Dalaman(e) => {
                tracing::error!("Ralat: {}", e);
                (StatusCode::INTERNAL_SERVER_ERROR, 500, "Ralat dalaman".into())
            }
        };

        (status, Json(json!({
            "berjaya": false,
            "kod":     kod,
            "ralat":   mesej,
        }))).into_response()
    }
}

pub type AppResult<T> = Result<T, AppError>;

// ── Guna dalam handler ────────────────────────────────────────
async fn dapatkan_pekerja(
    axum::extract::Path(id): axum::extract::Path<u32>,
) -> AppResult<Json<serde_json::Value>> {
    if id == 0 {
        return Err(AppError::InputTidakSah("ID mesti lebih dari 0".into()));
    }

    if id > 1000 {
        return Err(AppError::TidakJumpai(format!("Pekerja #{}", id)));
    }

    Ok(Json(json!({ "id": id, "nama": "Ali Ahmad" })))
}
```

---

## Validation Error Response

```rust
use validator::{Validate, ValidationErrors};
use axum::{response::{IntoResponse, Json}, http::StatusCode};
use serde_json::{json, Value};

fn validation_error_ke_json(errors: ValidationErrors) -> Value {
    let mut mesej_list = Vec::new();

    for (field, errors) in errors.field_errors() {
        for error in errors {
            mesej_list.push(json!({
                "field": field,
                "kod":   error.code.to_string(),
                "mesej": error.message.as_deref().unwrap_or("Tidak sah"),
            }));
        }
    }

    json!({
        "berjaya":  false,
        "kod":      422,
        "ralat":    "Input tidak sah",
        "butiran":  mesej_list,
    })
}

#[derive(serde::Deserialize, Validate)]
struct BuatPekerja {
    #[validate(length(min = 2, max = 100))]
    nama: String,

    #[validate(email)]
    emel: String,

    #[validate(range(min = 1))]
    gaji_sen: u64, // wang dalam sen, bukan f64
}

async fn buat_pekerja(
    Json(body): Json<BuatPekerja>,
) -> impl IntoResponse {
    match body.validate() {
        Ok(_)       => (StatusCode::CREATED, Json(json!({"mesej": "Berjaya"}))).into_response(),
        Err(errors) => (StatusCode::UNPROCESSABLE_ENTITY,
                        Json(validation_error_ke_json(errors))).into_response(),
    }
}
```

---

# BAHAGIAN 7: Middleware & Layer 🔧

## Tower Middleware

Contoh di bawah ialah serpihan daripada aplikasi sebenar (ia merujuk `AppState` dan `state.jwt`
yang ditakrif di tempat lain):

```rust,ignore
use axum::{
    Router,
    middleware::{self, Next},
    extract::{Request, State},
    response::Response,
    routing::get,
    http::{StatusCode, header},
};
use tower::ServiceBuilder;
use axum::http::HeaderValue;
use tower_http::{
    cors::CorsLayer,
    trace::TraceLayer,
    timeout::TimeoutLayer,
    compression::CompressionLayer,
};
use std::time::Duration;

// ── Custom Middleware Functions ───────────────────────────────

// 1. Log setiap request
async fn log_middleware(
    req: Request,
    next: Next,
) -> Response {
    let method = req.method().clone();
    let uri    = req.uri().clone();
    let mula   = std::time::Instant::now();

    let resp = next.run(req).await;

    tracing::info!(
        method = %method,
        uri    = %uri,
        status = resp.status().as_u16(),
        masa   = mula.elapsed().as_millis(),
        "Request"
    );

    resp
}

// 2. Tambah correlation ID
async fn correlation_id(
    mut req: Request,
    next: Next,
) -> Response {
    let id = req.headers()
        .get("x-correlation-id")
        .and_then(|v| v.to_str().ok())
        .map(String::from)
        .unwrap_or_else(|| uuid::Uuid::new_v4().to_string());

    // Inject ke extension
    req.extensions_mut().insert(id.clone());

    let mut resp = next.run(req).await;

    // Tambah ke response header
    resp.headers_mut().insert(
        "x-correlation-id",
        id.parse().unwrap(),
    );

    resp
}

// 3. Auth middleware
async fn semak_auth(
    State(state): State<AppState>,
    mut req: Request,
    next: Next,
) -> Result<Response, StatusCode> {
    let token = req.headers()
        .get(header::AUTHORIZATION)
        .and_then(|v| v.to_str().ok())
        .and_then(|s| s.strip_prefix("Bearer "))
        .ok_or(StatusCode::UNAUTHORIZED)?;

    let claims = state.jwt.verify(token)
        .map_err(|_| StatusCode::UNAUTHORIZED)?;

    req.extensions_mut().insert(claims);
    Ok(next.run(req).await)
}

// ── Security headers ──────────────────────────────────────────
async fn security_headers(req: Request, next: Next) -> Response {
    let mut resp = next.run(req).await;
    let h = resp.headers_mut();

    h.insert("x-frame-options",         "DENY".parse().unwrap());
    h.insert("x-content-type-options",  "nosniff".parse().unwrap());
    h.insert("referrer-policy",         "strict-origin-when-cross-origin".parse().unwrap());
    // x-xss-protection sudah lapuk (pelayar moden mengabaikannya); guna Content-Security-Policy.
    // Senarai penuh header keselamatan: Web Security › Security Headers
    h.remove("server");

    resp
}

// ── Susun semua middleware ────────────────────────────────────
fn bina_app(state: AppState) -> Router {
    // Routes yang perlu auth
    let route_lindung = Router::new()
        .route("/profil", get(profil_handler))
        .layer(middleware::from_fn_with_state(
            state.clone(),
            semak_auth,
        ));

    Router::new()
        .route("/sihat", get(sihat_handler))
        .merge(route_lindung)
        // Tower middleware layers
        .layer(
            ServiceBuilder::new()
                // DALAM ServiceBuilder: yang PERTAMA ditulis = paling luar (lihat Brain Teaser #2)
                .layer(TraceLayer::new_for_http())
                .layer(middleware::from_fn(log_middleware))
                .layer(middleware::from_fn(correlation_id))
                .layer(middleware::from_fn(security_headers))
                // TimeoutLayer::new sudah deprecated dalam tower-http 0.6.11
                .layer(TimeoutLayer::with_status_code(StatusCode::REQUEST_TIMEOUT, Duration::from_secs(30)))
                .layer(CompressionLayer::new())
                // CORS: senaraikan origin yang dibenarkan. `Any` membuka API kepada semua laman.
                .layer(CorsLayer::new().allow_origin(
                    "https://portal.example.com".parse::<HeaderValue>().unwrap(),
                ))
        )
        .with_state(state)
}

async fn sihat_handler()  -> &'static str { "OK" }
async fn profil_handler() -> &'static str { "Profil" }
```

---

## 🧠 Brain Teaser #2

Dua middleware `A` dan `B` mencetak "masuk" dan "keluar". Ramalkan susunan output untuk dua cara
memasangnya:

```rust,ignore
// Cara 1: .layer() terus pada Router
Router::new().route("/", get(handler))
    .layer(middleware::from_fn(a))
    .layer(middleware::from_fn(b));

// Cara 2: melalui ServiceBuilder
Router::new().route("/", get(handler))
    .layer(ServiceBuilder::new().layer(middleware::from_fn(a)).layer(middleware::from_fn(b)));
```

<details>
<summary>👀 Jawapan (output sebenar, axum 0.8)</summary>

```text
Router::new().route(..).layer(A).layer(B):
  B masuk
  A masuk
  handler
  A keluar
  B keluar
Router::new().route(..).layer(ServiceBuilder::new().layer(A).layer(B)):
  A masuk
  B masuk
  handler
  B keluar
  A keluar
```

- **`Router::layer`:** setiap panggilan membalut semua yang sudah ada, jadi yang **terakhir** ditulis
  ialah yang **paling luar**.
- **`ServiceBuilder`:** dibaca dari atas ke bawah seperti senarai lapisan; yang **pertama** ditulis
  ialah yang **paling luar**.

Implikasi praktikal:

- Log/trace patut **paling luar**, supaya permintaan yang ditolak oleh auth pun tercatat.
- Auth patut dipasang pada **kumpulan laluan** yang dilindungi (`route_layer` atau `.layer` pada
  sub-router sebelum `.merge`), bukan pada seluruh aplikasi, supaya `/sihat` kekal terbuka.
- `.layer()` hanya membalut laluan yang **sudah** ditambah sebelum panggilan itu.
</details>

---

# BAHAGIAN 8: Nested Router & Modular App 🏗️

## Struktur App Modular

```rust,ignore
// src/handlers/pekerja.rs
use axum::{Router, routing::{get, post, put, delete}, extract::{Path, State, Json, Query}};
use serde::{Serialize, Deserialize};
use crate::{state::AppState, error::AppResult};

pub fn router() -> Router<AppState> {
    Router::new()
        .route("/",    get(senarai).post(buat))
        .route("/{id}", get(dapatkan).put(kemaskini).delete(padam))
}

#[derive(Serialize, Deserialize)]
pub struct Pekerja {
    pub id:   u32,
    pub nama: String,
}

#[derive(Deserialize)]
pub struct BuatPekerja { pub nama: String }

#[derive(Deserialize)]
pub struct QueryFilter { pub aktif: Option<bool> }

pub async fn senarai(
    State(_state): State<AppState>,
    Query(q): Query<QueryFilter>,
) -> AppResult<Json<Vec<Pekerja>>> {
    Ok(Json(vec![Pekerja { id: 1, nama: "Ali".into() }]))
}

pub async fn buat(
    State(_state): State<AppState>,
    Json(body): Json<BuatPekerja>,
) -> AppResult<Json<Pekerja>> {
    Ok(Json(Pekerja { id: 999, nama: body.nama }))
}

pub async fn dapatkan(
    State(_state): State<AppState>,
    Path(id): Path<u32>,
) -> AppResult<Json<Pekerja>> {
    Ok(Json(Pekerja { id, nama: "Ali".into() }))
}

pub async fn kemaskini(
    State(_state): State<AppState>,
    Path(id): Path<u32>,
    Json(body): Json<BuatPekerja>,
) -> AppResult<Json<Pekerja>> {
    Ok(Json(Pekerja { id, nama: body.nama }))
}

pub async fn padam(
    State(_state): State<AppState>,
    Path(id): Path<u32>,
) -> AppResult<axum::http::StatusCode> {
    Ok(axum::http::StatusCode::NO_CONTENT)
}
```

```rust,ignore
// src/routes.rs
use axum::Router;
use crate::state::AppState;

pub fn bina_router(state: AppState) -> Router {
    Router::new()
        .route("/sihat", axum::routing::get(sihat))
        .nest("/api/v1", api_v1())
        .with_state(state)
}

fn api_v1() -> Router<AppState> {
    Router::new()
        .nest("/pekerja",   crate::handlers::pekerja::router())
        .nest("/kehadiran", crate::handlers::kehadiran::router())
        .nest("/auth",      crate::handlers::auth::router())
}

async fn sihat() -> &'static str { "OK" }
```

---

# BAHAGIAN 9: WebSocket & SSE 🔄

## WebSocket Handler

```rust
use axum::{
    Router,
    routing::get,
    extract::{
        ws::{WebSocket, WebSocketUpgrade, Message},
        State,
    },
    response::IntoResponse,
};
use futures::{StreamExt, SinkExt};

#[derive(Clone)]
struct AppState; // ganti dengan state aplikasi anda

async fn ws_upgrade(
    ws: WebSocketUpgrade,
    State(state): State<AppState>,
) -> impl IntoResponse {
    ws.on_upgrade(|soket| kendalikan_ws(soket, state))
}

async fn kendalikan_ws(mut soket: WebSocket, _state: AppState) {
    // Hantar selamat datang
    soket.send(Message::Text("Sambungan berjaya!".into()))
        .await
        .ok();

    // Loop terima-balas
    while let Some(msg) = soket.recv().await {
        match msg {
            Ok(Message::Text(teks)) => {
                tracing::info!("WS terima: {}", teks);
                // Echo balik
                // axum 0.8: Message::Text simpan `Utf8Bytes`, bukan String → guna .into()
                if soket.send(Message::Text(
                    format!("Echo: {}", teks).into()
                )).await.is_err() {
                    break; // klien putus
                }
            }
            Ok(Message::Binary(data)) => {
                soket.send(Message::Binary(data)).await.ok();
            }
            Ok(Message::Close(_)) | Err(_) => break,
            _ => {}
        }
    }

    tracing::info!("WS klien putus");
}

// ── WebSocket dengan broadcast (chat room) ────────────────────
use tokio::sync::broadcast;
use std::sync::Arc;

struct ChatState {
    tx: broadcast::Sender<String>,
}

async fn ws_chat(
    ws: WebSocketUpgrade,
    State(state): State<Arc<ChatState>>,
) -> impl IntoResponse {
    ws.on_upgrade(|soket| bilik_chat(soket, state))
}

async fn bilik_chat(soket: WebSocket, state: Arc<ChatState>) {
    let (mut pengirim, mut penerima) = soket.split();
    let mut rx = state.tx.subscribe();

    // Task: broadcast → klien
    let mut send_task = tokio::spawn(async move {
        while let Ok(mesej) = rx.recv().await {
            if pengirim.send(Message::Text(mesej.into())).await.is_err() {
                break;
            }
        }
    });

    // Task: klien → broadcast
    let tx = state.tx.clone();
    let mut recv_task = tokio::spawn(async move {
        while let Some(Ok(Message::Text(teks))) = penerima.next().await {
            tx.send(teks.to_string()).ok(); // Utf8Bytes → String
        }
    });

    tokio::select! {
        _ = &mut send_task  => recv_task.abort(),
        _ = &mut recv_task  => send_task.abort(),
    }
}
```

---

## Server-Sent Events (SSE)

```rust
use axum::{
    response::sse::{Event, Sse},
    routing::get,
};
use futures::stream::{self, Stream};
use std::{convert::Infallible, time::Duration};
use tokio_stream::StreamExt as _;

async fn sse_handler() -> Sse<impl Stream<Item = Result<Event, Infallible>>> {
    // Jana events setiap saat
    let strim = stream::repeat_with(|| {
        let masa = chrono::Utc::now().to_rfc3339();
        Event::default()
            .data(format!(r#"{{"masa":"{}"}}"#, masa))
            .event("kemas_kini")
    })
    .map(Ok)
    .throttle(Duration::from_secs(1));

    Sse::new(strim).keep_alive(
        axum::response::sse::KeepAlive::new()
            .interval(Duration::from_secs(30))
            .text("ping"),
    )
}
```

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | Fungsi `async` menjadi handler hanya kalau setiap parameter melaksanakan `FromRequestParts`, kecuali yang terakhir boleh `FromRequest`, dan jenis pulangan melaksanakan `IntoResponse`. Axum menjana impl `Handler` untuk fungsi hingga 16 parameter; kalau syarat gagal, ralatnya "`Handler<_, _>` is not satisfied" (Ralat 2) |
| **Masa compile** | `Router<S>`: `S` ialah state yang **belum** diberi. `.with_state(state)` menukarnya kepada `Router<()>`, dan hanya `Router<()>` boleh diserahkan kepada `axum::serve` (Ralat 3) |
| **Startup** | Laluan disusun ke dalam pokok carian (crate `matchit`). Sintaks salah seperti `:id` ialah *panic* pada saat `.route()` dipanggil (Ralat 1) |
| **Setiap permintaan** | Layer (Tower `Service`) dijalankan dari luar ke dalam; router memilih handler; extractor dijalankan mengikut susunan parameter; penolakan pertama terus menjadi respons |
| **Setiap sambungan** | `axum::serve` mengendalikan setiap sambungan dalam tugas Tokio sendiri. Handler yang panic menutup sambungan itu sahaja ([Deployment](deployment.md)) |

Butiran yang patut anda tahu:

1. **`Result<T, E>` ialah respons** bila `T` dan `E` kedua-duanya `IntoResponse`. Sebab itu `?`
   berfungsi dalam handler: ralat ditukar kepada respons oleh `impl IntoResponse for AppError`.
2. **`Option<T>` bukan respons** (Ralat 4): axum tidak meneka sama ada `None` bermaksud 404, 204
   atau 500. Tukar secara eksplisit: `.ok_or(AppError::TidakDijumpai(id))`.
3. **State diklon untuk setiap permintaan.** Simpan benda mahal di sebalik `Arc` atau dalam jenis
   yang murah diklon (pool DB sudah begitu).
4. **`std::sync::RwLock` dalam handler OK** selagi kunci tidak dipegang merentas `.await`. Kalau perlu
   `.await` semasa memegang kunci, guna `tokio::sync::RwLock` ([Async](async.md)).
5. **Menguji tanpa rangkaian:** `Router` ialah Tower `Service`, jadi `tower::ServiceExt::oneshot`
   menghantar `Request` terus kepadanya dan memulangkan `Response`. Itulah cara makmal di bawah diuji.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output di bawah ialah output sebenar (axum 0.8.9, rustc 1.100.1, edition 2024, Windows). Laluan ke
kod sumber crate dipendekkan kepada `<registry>`, dan nota "full name for the type has been written
to …" dibuang.

## Ralat 1: laluan gaya axum 0.7 — panic semasa startup

```rust,should_panic
use axum::{Router, routing::get};

#[tokio::main]
async fn main() {
    let _app: Router = Router::new().route("/pekerja/:id", get(|| async { "x" }));
    println!("router dibina");
}
```

```text
thread 'main' (37896) panicked at src\bin\p_route07.rs:5:38:
Path segments must not start with `:`. For capture groups, use `{capture}`. If you meant to literally match a segment starting with a colon, call `without_v07_checks` on the router.
```

**Kenapa:** axum 0.8 menukar sintaks tangkapan kepada `{id}` dan `{*laluan}`. Compile berjaya;
panic hanya berlaku bila aplikasi bermula. **Betulkan:** `"/pekerja/{id}"`. Jalankan aplikasi (atau
ujian yang membina `Router`) dalam CI supaya panic ini ditangkap sebelum deploy.

## Ralat 2: E0277 — `Json` bukan parameter terakhir

```rust,compile_fail,E0277
use axum::{Json, Router, extract::Path, routing::put};
use serde::Deserialize;

#[derive(Deserialize)]
struct Kemaskini {
    nama: String,
}

async fn kemaskini(Json(body): Json<Kemaskini>, Path(id): Path<u32>) -> String {
    format!("{id}: {}", body.nama)
}

#[tokio::main]
async fn main() {
    let _app: Router = Router::new().route("/pekerja/{id}", put(kemaskini));
}
```

```text
error[E0277]: the trait bound `fn(Json<Kemaskini>, Path<u32>) -> _ {kemaskini}: Handler<_, _>` is not satisfied
   --> src\bin\e_order.rs:15:65
    |
 15 |     let _app: Router = Router::new().route("/pekerja/{id}", put(kemaskini));
    |                                                             --- ^^^^^^^^^ unsatisfied trait bound
    |                                                             |
    |                                                             required by a bound introduced by this call
    |
    = help: the trait `Handler<_, _>` is not implemented for fn item `fn(Json<Kemaskini>, axum::extract::Path<u32>) -> impl Future<Output = String> {kemaskini}`
    = note: Consider using `#[axum::debug_handler]` to improve the error message
note: required by a bound in `put`
   --> <registry>\axum-0.8.9\src\routing\method_routing.rs:167:16
...
```

Ikut nota itu: dengan `#[axum::debug_handler]` pada `kemaskini` (feature `macros`), mesejnya jelas:

```text
error: `Json<_>` consumes the request body and thus must be the last argument to the handler function
  --> src\bin\e_order_dbg.rs:10:32
   |
10 | async fn kemaskini(Json(body): Json<Kemaskini>, Path(id): Path<u32>) -> String {
   |                                ^^^^
```

**Betulkan:** `async fn kemaskini(Path(id): Path<u32>, Json(body): Json<Kemaskini>)`.

## Ralat 3: E0277 — lupa `.with_state(...)`

```rust,compile_fail,E0277
use axum::{Router, extract::State, routing::get};

#[derive(Clone)]
struct AppState {
    nama_app: String,
}

async fn utama(State(s): State<AppState>) -> String {
    s.nama_app.clone()
}

#[tokio::main]
async fn main() {
    let app = Router::new().route("/", get(utama));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
```

```text
error[E0277]: the trait bound `for<'a> Router<AppState>: tower_service::Service<IncomingStream<'a, tokio::net::TcpListener>>` is not satisfied
   --> src\bin\e_state.rs:16:27
    |
 16 |     axum::serve(listener, app).await.unwrap();
    |     -----------           ^^^ the trait `for<'a> tower_service::Service<IncomingStream<'a, tokio::net::TcpListener>>` is not implemented for `Router<AppState>`
    |     |
    |     required by a bound introduced by this call
    |
help: `Router` implements trait `tower_service::Service<Request>`
   --> <registry>\axum-0.8.9\src\routing\mod.rs:549:5
    |
549 | /     impl<L> Service<serve::IncomingStream<'_, L>> for Router<()>
...
```

**Kenapa:** kunci ralat ialah `Router<AppState>` lawan `Router<()>`: router itu masih menunggu state.
**Betulkan:** `let app = Router::new().route("/", get(utama)).with_state(AppState { nama_app: "API".into() });`

## Ralat 4: E0277 — jenis pulangan bukan `IntoResponse`

```rust,compile_fail,E0277
use axum::{Router, routing::get};

async fn cari() -> Option<String> {
    Some("Ali".to_string())
}

#[tokio::main]
async fn main() {
    let _app: Router = Router::new().route("/cari", get(cari));
}
```

Tanpa `#[debug_handler]` ralatnya sama kabur seperti Ralat 2. Dengan `#[debug_handler]`:

```text
error[E0277]: the trait bound `Option<String>: IntoResponse` is not satisfied
 --> src\bin\e_option_dbg.rs:4:20
  |
4 | async fn cari() -> Option<String> {
  |                    ^^^^^^ the trait `IntoResponse` is not implemented for `Option<String>`
  |
  = help: the following other types implement trait `IntoResponse`:
            ()
            (R,)
            (Response<()>, R)
            (StatusCode, R)
            (T1, R)
            (axum::http::response::Parts, R)
            (Response<()>, T1, R)
            (StatusCode, T1, R)
          and 120 others
```

**Betulkan:** putuskan maksud `None`, contohnya `Result<String, AppError>` dengan
`.ok_or(AppError::TidakDijumpai(..))`, atau `Result<String, StatusCode>`.

## Ralat 5: 415, 400 dan 422 — klien menghantar permintaan yang tidak sepadan

Bukan ralat compile, tetapi laporan paling kerap daripada pembangun frontend: "API pulangkan 415!".
Lihat [Penolakan Automatik](#penolakan-automatik):

- **415:** tiada header `Content-Type: application/json`. Perbetulkan klien (`fetch` dengan
  `headers: {"Content-Type": "application/json"}`).
- **400:** JSON tidak sah dari segi sintaks.
- **422:** JSON sah, tetapi bentuknya tidak sepadan dengan struct (medan hilang, jenis salah).

Mesej penolakan menyebut medan dan kedudukan dengan tepat, jadi baca badan respons sebelum
mengubah kod pelayan.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …guna `"/x/:id"` dalam axum 0.8 | Panic semasa startup (Ralat 1) | `"/x/{id}"` |
| …letak `Json` sebelum `Path` | E0277 yang kabur (Ralat 2) | `Json` terakhir; `#[debug_handler]` semasa pembangunan |
| …lupa `.with_state()` | E0277 pada `axum::serve` (Ralat 3) | `.with_state(state)` di hujung router |
| …pulangkan `Option<T>` | E0277 (Ralat 4) | `Result<T, AppError>` |
| …`CorsLayer` dengan `Any` untuk semua | Mana-mana laman boleh memanggil API dari pelayar pengguna | Senaraikan origin |
| …`.layer(auth)` pada seluruh router | `/sihat` dan halaman login juga perlu token | Auth pada sub-router laluan dilindungi |
| …pegang `std::sync::RwLock` merentas `.await` | Future handler bukan `Send`, jadi axum menolaknya semasa compile | Lepaskan kunci sebelum `.await`, atau `tokio::sync::RwLock` |
| …`unwrap()` dalam handler | Panic menutup sambungan itu; klien tiada respons yang berguna | `?` dengan `AppError` |
| …dedahkan mesej `sqlx::Error` dalam respons | Nama jadual dan struktur DB bocor kepada klien | Log butiran; pulangkan mesej umum (Bahagian 6) |
| …guna `TimeoutLayer::new` | Amaran deprecated (tower-http 0.6.11) | `TimeoutLayer::with_status_code(..)` |

---

# 🏗️ Makmal: REST API Pekerja

> 🎯 **Objektif:** bina API CRUD dengan `State`, `Path`, `Query`, `Json`, satu jenis `AppError` yang
> melaksanakan `IntoResponse`, dan uji semuanya dengan `oneshot` tanpa membuka port. Data disimpan
> dalam memori; versi pangkalan data ada dalam [CRUD](crud.md).

```toml
[dependencies]
axum = "0.8"
tokio = { version = "1", features = ["full"] }
tower = { version = "0.5", features = ["util"] }
serde = { version = "1", features = ["derive"] }
serde_json = "1"
thiserror = "2"
```

**Kod permulaan.** Compile tanpa amaran; panic pada langkah 1 sehingga setiap `todo!()` diganti.
Pemandu ujian (`hantar`) dan `main` sudah lengkap.

```rust
use std::collections::BTreeMap;
use std::sync::{Arc, RwLock};

use axum::{
    Json, Router,
    body::Body,
    extract::{Path, Query, State},
    http::{Request, StatusCode, header},
    response::{IntoResponse, Response},
    routing::get,
};
use serde::{Deserialize, Serialize};
use serde_json::json;
use tower::ServiceExt; // .oneshot()

// ─── Model ───────────────────────────────────────────────────────

#[derive(Debug, Clone, Serialize)]
struct Pekerja {
    id: u32,
    no_pekerja: String,
    nama: String,
    bahagian: String,
    gaji_sen: u64,
}

#[derive(Deserialize)]
struct BuatPekerja {
    no_pekerja: String,
    nama: String,
    bahagian: String,
    gaji_sen: u64,
}

#[derive(Deserialize)]
struct Tapisan {
    bahagian: Option<String>,
}

// ─── State ───────────────────────────────────────────────────────

#[derive(Default)]
struct Stor {
    seterusnya: u32,
    pekerja: BTreeMap<u32, Pekerja>, // BTreeMap: senarai sentiasa tersusun ikut id
}

#[derive(Clone)]
struct AppState {
    stor: Arc<RwLock<Stor>>,
}

impl AppState {
    fn dengan_data_awal() -> Self {
        let mut stor = Stor::default();
        for (no, nama, bahagian, gaji_sen) in [("P001", "Ali", "ICT", 450_000), ("P002", "Siti", "HR", 380_000)] {
            stor.seterusnya += 1;
            let id = stor.seterusnya;
            let p = Pekerja { id, no_pekerja: no.into(), nama: nama.into(), bahagian: bahagian.into(), gaji_sen };
            stor.pekerja.insert(id, p);
        }
        AppState { stor: Arc::new(RwLock::new(stor)) }
    }
}

// ─── Ralat aplikasi ──────────────────────────────────────────────

#[derive(Debug, thiserror::Error)]
enum AppError {
    #[error("Pekerja #{0} tidak dijumpai")]
    TidakDijumpai(u32),
    #[error("No pekerja '{0}' sudah wujud")]
    Konflik(String),
    #[error("{0}")]
    InputTidakSah(String),
}

/// Tugasan 1: ralat → status HTTP + JSON {"berjaya": false, "ralat": ...}
impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        // Tugasan 1: TidakDijumpai → 404, Konflik → 409, InputTidakSah → 422
        let _ = self;
        todo!()
    }
}

// ─── Handler ─────────────────────────────────────────────────────

/// Tugasan 2: senarai, ditapis ikut ?bahagian= (kalau ada)
async fn senarai(State(state): State<AppState>, Query(t): Query<Tapisan>) -> Json<Vec<Pekerja>> {
    // Tugasan 2: tapis ikut t.bahagian kalau Some
    let _ = (state.stor, t.bahagian);
    todo!()
}

/// Tugasan 3: dapatkan satu pekerja
async fn dapatkan(State(state): State<AppState>, Path(id): Path<u32>) -> Result<Json<Pekerja>, AppError> {
    // Tugasan 3
    let _ = (state.stor, AppError::TidakDijumpai(id));
    todo!()
}

/// Tugasan 4: cipta pekerja — sahkan input, tolak no_pekerja berganda, pulangkan 201
async fn buat(
    State(state): State<AppState>,
    Json(b): Json<BuatPekerja>, // Json mesti PARAMETER TERAKHIR: ia menggunakan body
) -> Result<(StatusCode, Json<Pekerja>), AppError> {
    // Tugasan 4: nama kosong → InputTidakSah; no_pekerja berganda → Konflik; berjaya → 201
    let _ = (state.stor, AppError::Konflik(b.no_pekerja), AppError::InputTidakSah(b.nama));
    let _ = (b.bahagian, b.gaji_sen);
    todo!()
}

/// Tugasan 5: padam — 204 kalau berjaya
async fn padam(State(state): State<AppState>, Path(id): Path<u32>) -> Result<StatusCode, AppError> {
    // Tugasan 5: 204 kalau berjaya, TidakDijumpai kalau tiada
    let _ = (state.stor, id);
    todo!()
}

async fn tiada_laluan() -> (StatusCode, Json<serde_json::Value>) {
    (StatusCode::NOT_FOUND, Json(json!({ "berjaya": false, "ralat": "Laluan tidak wujud" })))
}

fn app(state: AppState) -> Router {
    Router::new()
        .route("/pekerja", get(senarai).post(buat))
        .route("/pekerja/{id}", get(dapatkan).delete(padam))
        .fallback(tiada_laluan)
        .with_state(state)
}

// ─── Pemandu ujian: permintaan terus ke Router, tanpa rangkaian ───

async fn hantar(app: &Router, kaedah: &str, laluan: &str, json_badan: Option<&str>) -> (StatusCode, String) {
    let mut req = Request::builder().method(kaedah).uri(laluan);
    let badan = match json_badan {
        Some(teks) => {
            req = req.header(header::CONTENT_TYPE, "application/json");
            Body::from(teks.to_string())
        }
        None => Body::empty(),
    };
    let res = app.clone().oneshot(req.body(badan).unwrap()).await.unwrap();
    let status = res.status();
    let bait = axum::body::to_bytes(res.into_body(), usize::MAX).await.unwrap();
    (status, String::from_utf8_lossy(&bait).into_owned())
}

#[tokio::main]
async fn main() {
    let app = app(AppState::dengan_data_awal());
    let baru = r#"{"no_pekerja":"P003","nama":"Amin","bahagian":"ICT","gaji_sen":420000}"#;

    let langkah: [(&str, &str, Option<&str>); 10] = [
        ("GET", "/pekerja", None),
        ("GET", "/pekerja?bahagian=ICT", None),
        ("POST", "/pekerja", Some(baru)),
        ("POST", "/pekerja", Some(baru)),
        ("POST", "/pekerja", Some(r#"{"no_pekerja":"P004","nama":" ","bahagian":"HR","gaji_sen":1}"#)),
        ("POST", "/pekerja", Some(r#"{"no_pekerja":"P005","nama":"Zara"}"#)),
        ("GET", "/pekerja/99", None),
        ("GET", "/pekerja/abc", None),
        ("DELETE", "/pekerja/3", None),
        ("GET", "/tiada", None),
    ];

    for (i, (kaedah, laluan, badan)) in langkah.iter().enumerate() {
        let (status, teks) = hantar(&app, kaedah, laluan, *badan).await;
        println!("{:>2}. {kaedah:<6} {laluan:<22} → {status}", i + 1);
        if !teks.is_empty() {
            println!("    {teks}");
        }
    }
}
```

**Tugasan:**

1. `impl IntoResponse for AppError`: `TidakDijumpai` → 404, `Konflik` → 409, `InputTidakSah` → 422,
   dengan badan `{"berjaya": false, "ralat": "<mesej Display>"}`.
2. `senarai`: tapis ikut `t.bahagian` kalau ada (`Option::is_none_or` sesuai di sini).
3. `dapatkan`: `stor.pekerja.get(&id)`; tiada → `AppError::TidakDijumpai(id)`.
4. `buat`: nama kosong (selepas `trim`) → 422; `no_pekerja` sudah wujud → 409; berjaya → 201 dengan
   pekerja baru (id seterusnya).
5. `padam`: 204 kalau dibuang, 404 kalau tiada.

**Output yang dijangka:**

```text
 1. GET    /pekerja               → 200 OK
    [{"id":1,"no_pekerja":"P001","nama":"Ali","bahagian":"ICT","gaji_sen":450000},{"id":2,"no_pekerja":"P002","nama":"Siti","bahagian":"HR","gaji_sen":380000}]
 2. GET    /pekerja?bahagian=ICT  → 200 OK
    [{"id":1,"no_pekerja":"P001","nama":"Ali","bahagian":"ICT","gaji_sen":450000}]
 3. POST   /pekerja               → 201 Created
    {"id":3,"no_pekerja":"P003","nama":"Amin","bahagian":"ICT","gaji_sen":420000}
 4. POST   /pekerja               → 409 Conflict
    {"berjaya":false,"ralat":"No pekerja 'P003' sudah wujud"}
 5. POST   /pekerja               → 422 Unprocessable Entity
    {"berjaya":false,"ralat":"Nama tidak boleh kosong"}
 6. POST   /pekerja               → 422 Unprocessable Entity
    Failed to deserialize the JSON body into the target type: missing field `bahagian` at line 1 column 35
 7. GET    /pekerja/99            → 404 Not Found
    {"berjaya":false,"ralat":"Pekerja #99 tidak dijumpai"}
 8. GET    /pekerja/abc           → 400 Bad Request
    Invalid URL: Cannot parse `abc` to a `u32`
 9. DELETE /pekerja/3             → 204 No Content
10. GET    /tiada                 → 404 Not Found
    {"berjaya":false,"ralat":"Laluan tidak wujud"}
```

Langkah 6 dan 8 ialah **penolakan axum**, bukan kod anda: ia berlaku sebelum handler dipanggil, dan
formatnya teks biasa. Lihat Cabaran 1.

<details>
<summary>💡 Petunjuk 1 — kenapa `Json(b)` diletak terakhir dalam `buat`?</summary>

`Json` membaca badan permintaan. Kalau ia sebelum `State`, compiler memberi Ralat 2.
</details>

<details>
<summary>💡 Petunjuk 2 — kenapa `BTreeMap`, bukan `HashMap`?</summary>

`HashMap` tidak menjamin susunan, jadi `GET /pekerja` boleh memulangkan Siti sebelum Ali pada larian
lain, dan ujian yang membandingkan output menjadi tidak stabil. `BTreeMap` sentiasa tersusun ikut kunci.
</details>

<details>
<summary>✅ Penyelesaian — lima bahagian</summary>

```rust,ignore
/// Tugasan 1: ralat → status HTTP + JSON {"berjaya": false, "ralat": ...}
impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let status = match &self {
            AppError::TidakDijumpai(_) => StatusCode::NOT_FOUND,
            AppError::Konflik(_) => StatusCode::CONFLICT,
            AppError::InputTidakSah(_) => StatusCode::UNPROCESSABLE_ENTITY,
        };
        (status, Json(json!({ "berjaya": false, "ralat": self.to_string() }))).into_response()
    }
}

/// Tugasan 2: senarai, ditapis ikut ?bahagian= (kalau ada)
async fn senarai(State(state): State<AppState>, Query(t): Query<Tapisan>) -> Json<Vec<Pekerja>> {
    let stor = state.stor.read().unwrap();
    let hasil = stor
        .pekerja
        .values()
        .filter(|p| t.bahagian.as_deref().is_none_or(|b| p.bahagian == b))
        .cloned()
        .collect();
    Json(hasil)
}

/// Tugasan 3: dapatkan satu pekerja
async fn dapatkan(State(state): State<AppState>, Path(id): Path<u32>) -> Result<Json<Pekerja>, AppError> {
    let stor = state.stor.read().unwrap();
    stor.pekerja.get(&id).cloned().map(Json).ok_or(AppError::TidakDijumpai(id))
}

/// Tugasan 4: cipta pekerja — sahkan input, tolak no_pekerja berganda, pulangkan 201
async fn buat(
    State(state): State<AppState>,
    Json(b): Json<BuatPekerja>, // Json mesti PARAMETER TERAKHIR: ia menggunakan body
) -> Result<(StatusCode, Json<Pekerja>), AppError> {
    if b.nama.trim().is_empty() {
        return Err(AppError::InputTidakSah("Nama tidak boleh kosong".into()));
    }
    let mut stor = state.stor.write().unwrap();
    if stor.pekerja.values().any(|p| p.no_pekerja == b.no_pekerja) {
        return Err(AppError::Konflik(b.no_pekerja));
    }
    stor.seterusnya += 1;
    let id = stor.seterusnya;
    let p = Pekerja { id, no_pekerja: b.no_pekerja, nama: b.nama, bahagian: b.bahagian, gaji_sen: b.gaji_sen };
    stor.pekerja.insert(id, p.clone());
    Ok((StatusCode::CREATED, Json(p)))
}

/// Tugasan 5: padam — 204 kalau berjaya
async fn padam(State(state): State<AppState>, Path(id): Path<u32>) -> Result<StatusCode, AppError> {
    let mut stor = state.stor.write().unwrap();
    stor.pekerja.remove(&id).map(|_| StatusCode::NO_CONTENT).ok_or(AppError::TidakDijumpai(id))
}
```

Ujian (letak di hujung fail; jalankan dengan `cargo test`):

```rust,ignore
#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn cipta_kemudian_dapatkan() {
        let app = app(AppState::dengan_data_awal());
        let baru = r#"{"no_pekerja":"P009","nama":"Nora","bahagian":"HR","gaji_sen":1}"#;
        let (s, _) = hantar(&app, "POST", "/pekerja", Some(baru)).await;
        assert_eq!(s, StatusCode::CREATED);
        let (s, teks) = hantar(&app, "GET", "/pekerja/3", None).await;
        assert_eq!(s, StatusCode::OK);
        assert!(teks.contains("Nora"));
    }

    #[tokio::test]
    async fn no_pekerja_berganda_ditolak() {
        let app = app(AppState::dengan_data_awal());
        let sama = r#"{"no_pekerja":"P001","nama":"X","bahagian":"ICT","gaji_sen":1}"#;
        let (s, _) = hantar(&app, "POST", "/pekerja", Some(sama)).await;
        assert_eq!(s, StatusCode::CONFLICT);
    }

    #[tokio::test]
    async fn padam_dua_kali() {
        let app = app(AppState::dengan_data_awal());
        assert_eq!(hantar(&app, "DELETE", "/pekerja/1", None).await.0, StatusCode::NO_CONTENT);
        assert_eq!(hantar(&app, "DELETE", "/pekerja/1", None).await.0, StatusCode::NOT_FOUND);
    }
}
```

`cargo test` → `3 passed`.

**Kenapa begini:**

- Setiap handler memulangkan `Result<_, AppError>`, jadi format ralat ditentukan di satu tempat sahaja.
- Kunci `RwLock` dilepaskan sebelum handler pulang dan tiada `.await` semasa memegangnya, jadi
  `std::sync::RwLock` mencukupi.
- `buat` memulangkan `(StatusCode::CREATED, Json(p))`: tuple `(StatusCode, T)` ialah `IntoResponse`.
- Ujian menggunakan `oneshot` pada `Router` yang sama dengan aplikasi sebenar, jadi routing, extractor
  dan penolakan semuanya turut diuji.
</details>

## 🏆 Cabaran

1. **Penolakan dalam format JSON.** Buat extractor `JsonApi<T>` yang membalut `Json<T>` dan menukar
   `JsonRejection` kepada `AppError::InputTidakSah`, supaya langkah 6 memulangkan JSON yang seragam.
2. **`PUT /pekerja/{id}`.** Kemas kini separa dengan struct yang semua medannya `Option`.
3. **Halaman.** `GET /pekerja?halaman=2&saiz=10`, dengan had maksimum `saiz`.
4. **Pangkalan data.** Gantikan `Stor` dengan pool SQLx ([CRUD](crud.md)) tanpa mengubah tandatangan handler,
   kecuali `senarai`, yang kini boleh gagal.
5. **Middleware.** Tambah layer yang mengira permintaan dan memulangkan nilainya pada `GET /metrik`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
use axum::extract::{FromRequest, rejection::JsonRejection};

struct JsonApi<T>(T);

impl<S, T> FromRequest<S> for JsonApi<T>
where
    S: Send + Sync,
    Json<T>: FromRequest<S, Rejection = JsonRejection>,
{
    type Rejection = AppError;

    async fn from_request(req: axum::extract::Request, state: &S) -> Result<Self, AppError> {
        match Json::<T>::from_request(req, state).await {
            Ok(Json(nilai)) => Ok(JsonApi(nilai)),
            Err(r) => Err(AppError::InputTidakSah(r.body_text())),
        }
    }
}
```

Dalam `buat`, tukar satu baris: `JsonApi(b): JsonApi<BuatPekerja>`. Langkah 6 kini memberi:

```text
 6. POST   /pekerja               → 422 Unprocessable Entity
    {"berjaya":false,"ralat":"Failed to deserialize the JSON body into the target type: missing field `bahagian` at line 1 column 35"}
```

Kerja sebenar masih dibuat oleh `Json<T>`. `JsonApi` hanya menukar bentuk penolakannya.

Harganya: JSON yang terpotong (asalnya 400) dan `Content-Type` yang salah (asalnya 415) turut menjadi 422. Jika klien anda membezakan ketiga-tiganya, tambah varian `AppError::Permintaan(StatusCode, String)`, dan isi dengan `r.status()` dan `r.body_text()`.

Langkah 8 masih teks biasa. `Path` dan `Query` mempunyai penolakan sendiri (`PathRejection`, `QueryRejection`), dan memerlukan pembalut yang sama.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct KemasPekerja {
    no_pekerja: Option<String>,
    nama: Option<String>,
    bahagian: Option<String>,
    gaji_sen: Option<u64>,
}

async fn kemas(
    State(state): State<AppState>,
    Path(id): Path<u32>,
    Json(b): Json<KemasPekerja>,
) -> Result<Json<Pekerja>, AppError> {
    if b.nama.as_deref().is_some_and(|n| n.trim().is_empty()) {
        return Err(AppError::InputTidakSah("Nama tidak boleh kosong".into()));
    }
    let mut stor = state.stor.write().unwrap();
    let lama = stor.pekerja.get(&id).cloned().ok_or(AppError::TidakDijumpai(id))?;
    let p = Pekerja {
        id,
        no_pekerja: b.no_pekerja.unwrap_or(lama.no_pekerja),
        nama: b.nama.unwrap_or(lama.nama),
        bahagian: b.bahagian.unwrap_or(lama.bahagian),
        gaji_sen: b.gaji_sen.unwrap_or(lama.gaji_sen),
    };
    if stor.pekerja.values().any(|x| x.id != id && x.no_pekerja == p.no_pekerja) {
        return Err(AppError::Konflik(p.no_pekerja));
    }
    stor.pekerja.insert(id, p.clone());
    Ok(Json(p))
}
```

Laluannya: `.route("/pekerja/{id}", get(dapatkan).put(kemas).delete(padam))`.

- Rekod baharu dibina sepenuhnya, disemak, kemudian disimpan. Permintaan yang ditolak tidak meninggalkan rekod separuh berubah.
- `x.id != id` penting. Tanpanya, menghantar semula `no_pekerja` sendiri memberi 409.
- `deny_unknown_fields` menolak `{"gaji": 500000}`. Tanpanya, medan yang salah eja diabaikan, dan klien menerima 200 walaupun tiada apa-apa berubah.
- Mengikut HTTP, `PUT` menggantikan **seluruh** rekod, dan kemas kini separa ialah `PATCH`. Handler yang sama boleh didaftarkan dengan `.patch(kemas)`.

</details>

<details><summary>Jawapan 3</summary>

Tambah `halaman: Option<usize>` dan `saiz: Option<usize>` pada `Tapisan`, kemudian:

```rust,ignore
const SAIZ_MAKS: usize = 100;

async fn senarai(State(state): State<AppState>, Query(t): Query<Tapisan>) -> Json<Vec<Pekerja>> {
    let saiz = t.saiz.unwrap_or(20).clamp(1, SAIZ_MAKS);
    let langkau = (t.halaman.unwrap_or(1).max(1) - 1).saturating_mul(saiz);
    let stor = state.stor.read().unwrap();
    let hasil = stor
        .pekerja
        .values()
        .filter(|p| t.bahagian.as_deref().is_none_or(|b| p.bahagian == b))
        .skip(langkau)
        .take(saiz)
        .cloned()
        .collect();
    Json(hasil)
}
```

- `filter` sebelum `skip`. Jika terbalik, halaman 1 bagi `?bahagian=HR` boleh kosong walaupun ada pekerja HR.
- Tanpa had maksimum, `?saiz=100000000` membuat satu permintaan menyalin seluruh jadual. `clamp` lebih mesra daripada 422 di sini: klien tetap menerima data, hanya kurang daripada yang diminta.
- `BTreeMap` memberi susunan yang tetap. Dengan `HashMap`, pekerja yang sama boleh muncul pada dua halaman. Dalam SQL, `ORDER BY` memainkan peranan itu.

</details>

<details><summary>Jawapan 4</summary>

`dapatkan`, `buat` dan `padam` sudah memulangkan `Result<_, AppError>`, jadi tandatangannya kekal. `senarai` tidak: ia tiada tempat untuk melaporkan pangkalan data yang gagal, jadi pulangannya menjadi `Result<Json<Vec<Pekerja>>, AppError>`.

`cargo add sqlx --features sqlite,runtime-tokio`. State, model dan ralat:

```rust,ignore
#[derive(Clone)]
struct AppState {
    pool: SqlitePool, // sudah Arc di dalam
}

#[derive(Debug, Clone, Serialize, sqlx::FromRow)]
struct Pekerja {
    id: u32,
    no_pekerja: String,
    nama: String,
    bahagian: String,
    gaji_sen: u64,
}
```

```rust,ignore
    #[error("Ralat dalaman")] // butiran SQL tidak sampai kepada klien
    Db(#[from] sqlx::Error),
```

```rust,ignore
            AppError::Db(e) => {
                eprintln!("pangkalan data: {e}");
                StatusCode::INTERNAL_SERVER_ERROR
            }
```

Handler yang paling banyak berubah ialah `buat`:

```rust,ignore
async fn buat(
    State(state): State<AppState>,
    Json(b): Json<BuatPekerja>,
) -> Result<(StatusCode, Json<Pekerja>), AppError> {
    if b.nama.trim().is_empty() {
        return Err(AppError::InputTidakSah("Nama tidak boleh kosong".into()));
    }
    let gaji = i64::try_from(b.gaji_sen).map_err(|_| AppError::InputTidakSah("Gaji terlalu besar".into()))?;
    let hasil = sqlx::query_as(
        "INSERT INTO pekerja (no_pekerja, nama, bahagian, gaji_sen) VALUES (?, ?, ?, ?) RETURNING *",
    )
    .bind(&b.no_pekerja)
    .bind(&b.nama)
    .bind(&b.bahagian)
    .bind(gaji)
    .fetch_one(&state.pool)
    .await;
    match hasil {
        Ok(p) => Ok((StatusCode::CREATED, Json(p))),
        Err(e) if e.as_database_error().is_some_and(|d| d.is_unique_violation()) => {
            Err(AppError::Konflik(b.no_pekerja))
        }
        Err(e) => Err(e.into()),
    }
}
```

| Bahagian | SQL |
|---|---|
| jadual | `CREATE TABLE pekerja (id INTEGER PRIMARY KEY AUTOINCREMENT, no_pekerja TEXT NOT NULL UNIQUE, nama TEXT NOT NULL, bahagian TEXT NOT NULL, gaji_sen INTEGER NOT NULL)` |
| `senarai` | `SELECT * FROM pekerja WHERE ?1 IS NULL OR bahagian = ?1 ORDER BY id` |
| `dapatkan` | `SELECT * FROM pekerja WHERE id = ?`, dengan `fetch_optional` |
| `padam` | `DELETE FROM pekerja WHERE id = ?`; `rows_affected() == 0` bermaksud 404 |

`INTEGER` dalam SQLite ialah `i64`. sqlx boleh **membaca** `u64` daripadanya, tetapi `.bind(b.gaji_sen)` tidak compile. Sebab itu ada `i64::try_from`.

`UNIQUE` menggantikan `RwLock` sebagai penjaga `no_pekerja`. Ia masih menjaga apabila anda menjalankan dua proses, sedangkan `RwLock` tidak. Bagi ujian, `sqlite::memory:` dengan `max_connections(1)`: setiap sambungan baharu ke `:memory:` mendapat pangkalan data kosongnya sendiri.

</details>

<details><summary>Jawapan 5</summary>

Tambah `permintaan: Arc<AtomicU64>` pada `AppState`, kemudian:

```rust,ignore
use axum::middleware::{Next, from_fn_with_state};
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};

async fn kira(State(state): State<AppState>, req: axum::extract::Request, next: Next) -> Response {
    state.permintaan.fetch_add(1, Relaxed);
    next.run(req).await
}

async fn metrik(State(state): State<AppState>) -> String {
    format!("permintaan {}\n", state.permintaan.load(Relaxed))
}

fn app(state: AppState) -> Router {
    Router::new()
        .route("/pekerja", get(senarai).post(buat))
        .route("/pekerja/{id}", get(dapatkan).delete(padam))
        .fallback(tiada_laluan)
        .layer(from_fn_with_state(state.clone(), kira))
        .route("/metrik", get(metrik)) // selepas .layer: tidak dikira
        .with_state(state)
}
```

Selepas sepuluh langkah makmal, `GET /metrik` memberi `permintaan 10`. Permintaan yang ditolak dengan 404, 409 dan 422 turut dikira, kerana layer berjalan sebelum laluan dan extractor.

`.layer` hanya membungkus apa yang sudah didaftarkan **di atasnya**. Kami meletakkan `/metrik` di bawah, kerana sistem pemantauan memanggilnya setiap beberapa saat, dan panggilan itu bukan trafik pengguna.

`Relaxed` mencukupi: tiada data lain bergantung pada nombor ini. Kaunter ini milik satu proses, dan kembali ke 0 selepas mula semula.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Tandatangan handler mana yang **diterima**?

- A) `async fn h(Json(b): Json<X>, State(s): State<S>)`
- B) `async fn h(State(s): State<S>, Json(b): Json<X>)`
- C) `async fn h(Json(a): Json<X>, Json(b): Json<Y>)`
- D) `async fn h(b: String, Path(id): Path<u32>)`

<details><summary>Jawapan</summary>

**B.** Hanya satu extractor yang memakan body dibenarkan, dan ia mesti terakhir. A dan D meletakkannya
lebih awal; C memakan body dua kali.
</details>

**2. Pilihan berganda.** `Router::new().route(..).layer(Trace).layer(Auth)`. Siapa melihat permintaan dahulu?

- A) Trace  B) Auth  C) Handler  D) Bergantung pada laluan

<details><summary>Jawapan</summary>

**B.** Dengan `Router::layer`, yang terakhir ditulis ialah yang paling luar. Akibatnya, permintaan yang
ditolak oleh Auth tidak pernah sampai ke Trace dan tidak dilog. Dalam `ServiceBuilder`, susunannya terbalik.
</details>

**3. Ramal.** Klien menghantar `POST /pekerja` dengan badan `{"nama":"Ali"}` dan header JSON yang betul.
Struct ialah `BuatPekerja { nama: String, gaji_sen: u64 }`. Apa status dan adakah handler berjalan?

<details><summary>Jawapan (output sebenar)</summary>

`422 Unprocessable Entity` dengan badan `Failed to deserialize the JSON body into the target type:
missing field `gaji_sen` at line 1 column 14`. Handler **tidak** berjalan.
</details>

**4. Cari bug.** Selepas deploy, load balancer menandakan aplikasi "mati" kerana `GET /sihat` memulangkan
401. Kenapa?

```rust,ignore
let app = Router::new()
    .route("/sihat", get(sihat))
    .route("/pekerja", get(senarai))
    .layer(middleware::from_fn(semak_token))   // 401 kalau tiada header Authorization
    .route("/login", post(login));
```

<details><summary>Jawapan (output sebenar)</summary>

`.layer()` membalut semua laluan yang **sudah** ditambah sebelum panggilan itu, termasuk `/sihat`, dan juga
*fallback* untuk laluan yang tiada. Ujian tanpa header `Authorization`:

```text
GET  /sihat    → 401 Unauthorized
GET  /pekerja  → 401 Unauthorized
POST /login    → 200 OK
GET  /tiada    → 401 Unauthorized
```

Betulkan dengan mengumpulkan laluan dilindungi dalam sub-router sendiri:

```rust,ignore
let dilindungi = Router::new()
    .route("/pekerja", get(senarai))
    .route_layer(middleware::from_fn(semak_token));

let app = Router::new()
    .route("/sihat", get(sihat))
    .route("/login", post(login))
    .merge(dilindungi);
```

`route_layer` hanya dijalankan bila laluan itu padan, jadi laluan yang tiada tetap 404, bukan 401.
</details>

**5. Terangkan.** Kenapa `axum::serve(listener, app)` ditolak bila `app` ialah `Router<AppState>`?

<details><summary>Jawapan</summary>

`Router<S>` bermaksud "router yang masih menunggu state jenis `S`". Hanya `Router<()>` melaksanakan
`Service` yang diperlukan oleh `serve`. `.with_state(state)` membekalkan state dan menukar jenisnya
kepada `Router<()>` (Ralat 3).
</details>

**6. Senario.** Frontend melaporkan `415 Unsupported Media Type` pada `POST /pekerja`, tetapi `curl`
anda berjaya. Apa yang anda semak dahulu?

<details><summary>Jawapan</summary>

Header `Content-Type` permintaan frontend. Extractor `Json` memerlukan `application/json`; `curl -d`
tanpa `-H` pun akan gagal, jadi `curl` anda mungkin menghantar header itu manakala `fetch` frontend tidak.
Badan respons 415 menyatakannya: `Expected request with Content-Type: application/json`.
</details>

---

# 📌 Intipati

- Handler ialah `async fn` yang parameternya extractor dan pulangannya `IntoResponse`. Yang memakan body
  (`Json`, `Form`, `Bytes`) mesti terakhir; `#[debug_handler]` menjelaskan ralat handler.
- Extractor yang gagal menolak permintaan **sebelum** handler berjalan (400/415/422).
- `Router<S>` + `.with_state()` → `Router<()>` yang boleh di-`serve`.
- Satu `AppError: IntoResponse` untuk semua ralat; jangan dedahkan butiran dalaman.
- `Router::layer`: terakhir = paling luar. `ServiceBuilder`: pertama = paling luar.
- axum 0.8: `{id}` dan `{*laluan}`; sintaks lama `:id` panic semasa startup.
- Uji Router dengan `tower::ServiceExt::oneshot`, tanpa port.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Async](async.md) | Tokio, `async fn`, kunci merentas `.await` |
| [Error Handling](error_handling.md) | `thiserror`, reka bentuk jenis ralat |
| [Serde](serde.md) | Bentuk JSON permintaan dan respons |
| [Session Management](session_management.md) | Login dan sesi dengan `tower-sessions` |
| [Web Security](web_security.md) | JWT, CSRF, header keselamatan, rate limit |
| [CRUD](crud.md) | Versi makmal ini dengan SQLx dan Askama |
| [Configuration Management](config_management.md) | Config dalam `AppState` |
| [Deployment](deployment.md) | Health check, graceful shutdown, servis |

---

# 📋 Rujukan Pantas — Axum Cheat Sheet

## Routing

```text
Router::new()
    .route("/path",     get(h).post(h).put(h).delete(h))
    .route("/{id}",     get(h))              // path param (axum 0.7: "/:id")
    .route("/{*laluan}", get(h))              // wildcard   (axum 0.7: "/*laluan")
    .nest("/api", inner_router)              // prefix + strip
    .merge(other_router)                     // merge tanpa prefix
    .fallback(handler_404)                   // 404 handler
    .with_state(state)                       // inject state
    .layer(middleware)                       // tower middleware
```

## Extractors

```text
Path(id): Path<u32>                          // /path/{id}
Path((a, b)): Path<(String, u32)>           // /path/{a}/{b}
Query(q): Query<MyStruct>                    // ?key=val
Json(body): Json<MyStruct>                  // JSON body
Form(data): Form<MyStruct>                  // form data
State(state): State<AppState>               // shared state
Extension(ext): Extension<T>                // request extension
HeaderMap                                    // all headers
Method, Uri, Request                         // raw request
Bytes                                        // raw body
```

## Response

```text
"string"                                     // text/plain
StatusCode::OK                               // status sahaja
(StatusCode, body)                           // status + body
Json(data)                                   // JSON response
Html("<h1>Hi</h1>")                         // HTML response
Redirect::to("/new")                         // redirect
impl IntoResponse                            // custom
```

## Middleware Order

```text
Router::layer — yang KEMUDIAN = lebih luar
  .layer(A)   // dalam
  .layer(B)   // tengah
  .layer(C)   // luar — melihat permintaan PERTAMA

ServiceBuilder — yang PERTAMA = paling luar
  ServiceBuilder::new().layer(C).layer(B).layer(A)   // sama dengan di atas

Request masuk: Luar → Dalam → Handler
Response keluar: Handler → Dalam → Luar
```

---

*Axum = kelajuan + keselamatan + ergonomics.*
*Tower ecosystem memberi ribuan middleware sedia pakai.*
*Type-safe extractors memastikan bug di-tangkap sebelum production.* 🦀
