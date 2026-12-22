# 🦀 CRUD with SQLx + Askama using Rust

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Axum Guide](axum_guide.md), [Askama Templating](askama_guide.md), [Prepared Statement (MySQLi → SQLx)](ps.md)
>
> 🎯 **Anda akan boleh:**
> - bina aplikasi CRUD HTML dengan Axum + SQLx (MySQL) + Askama
> - guna Post/Redirect/Get, validasi dengan input asal (422), dan padam melalui POST
> - bezakan `query` + `.bind()` dengan `query!` (DATABASE_URL, `.sqlx/`)
> - elak XSS dalam konteks JavaScript walaupun template melakukan escape
> - uji handler CRUD dengan `oneshot` dan SQLite dalam memori
>
> ➡️ **Seterusnya:** [Redis Integration](redis_integration.md) · 🔗 **Berkaitan:** [Struktur Aplikasi](struktur_aplikasi.md), [Prepared Statement (MySQLi → SQLx)](ps.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk aplikasi CRUD berasaskan HTML: Axum + SQLx (MySQL) + Askama,
> dengan corak Post/Redirect/Get, validasi borang, dan ujian tanpa pelayan pangkalan data. API JSON
> ada dalam [Axum Guide](axum_guide.md); keselamatan (CSRF, XSS) dalam [Web Security](web_security.md);
> perbandingan prepared statement dalam [Prepared Statement](ps.md).
>
> Versi Rust bagi tutorial: [CRUD with MySQLi Prepared Statement using PHP](https://phppot.com/php/crud-with-mysqli-prepared-statement-using-php/).
> Versi: axum 0.8, sqlx 0.9, askama 0.16, rustc 1.100.1. Masih guna axum 0.7? Lihat jadual
> perbezaan dalam [Axum Guide](axum_guide.md#hello-world-minimum).

---

## 🎬 Senario: Menulis Semula `index.php`, `add.php`, `edit.php`, `delete.php`

Anda mewarisi aplikasi pekerja PHP berasaskan tutorial di atas: empat fail, MySQLi dengan prepared
statement, dan pautan "Padam" di setiap baris. Sebelum menulis semula dalam Rust, semakan kod
mendapati:

```text
1. Pautan Padam ialah GET: <a href="delete.php?id=7">. Pratonton pautan dalam aplikasi chat
   pernah memadam rekod, dan laman lain boleh membuat pelayar pengguna "mengklik" pautan itu.
2. onclick="return confirm('Pasti nak padam <?= $row['name'] ?>?')" — nama pekerja dimasukkan
   terus ke dalam JavaScript.
3. Selepas Kemaskini, menekan F5 menghantar borang sekali lagi.
4. Ralat MySQL dipaparkan terus kepada pengguna, termasuk nama jadual.
5. Borang yang gagal validasi dikosongkan; pengguna menaip semula semuanya.
```

Bab ini menulis semula aplikasi itu dengan Axum, SQLx dan Askama, membetulkan kelima-lima masalah,
dan mengujinya dalam makmal tanpa pelayan MySQL.

## 🤔 Fikir Dulu

1. Kenapa "padam" tidak patut menjadi pautan biasa, walaupun ada `confirm()`?
2. Askama melakukan escape secara automatik. Adakah itu bermakna `{{ nama }}` selamat di mana-mana
   sahaja dalam HTML?
3. Selepas `POST /add` berjaya, kenapa memulangkan **303 + Location** lebih baik daripada terus
   memaparkan halaman senarai?
4. `sqlx::query!` menyemak SQL semasa compile. Apa yang compiler perlukan untuk melakukannya?

## 🗺️ Visual: Post/Redirect/Get

```text
Pelayar                         Pelayan
───────                         ───────
GET  /add            ────────►  borang kosong (200)
POST /add  (borang)  ────────►  sahkan
                                 ├─ ralat → borang + mesej + INPUT ASAL (422)
                                 └─ OK    → INSERT → 303 See Other, Location: /?msg=added
GET  /?msg=added     ────────►  senarai + "Pekerja ditambah." (200)
F5 (muat semula)     ────────►  GET /?msg=added sekali lagi — TIADA INSERT berganda
```

## 🧾 Analogi: Kaunter Pendaftaran dan Resit

Anda menyerahkan borang di kaunter. Kalau borang tidak lengkap, kerani memulangkan **borang anda**
dengan bahagian yang salah ditanda (422 + input asal), bukan borang kosong. Kalau lengkap, kerani
merekodkannya dan memberi **resit bernombor giliran** (303 + Location). Menunjukkan resit itu sekali
lagi tidak mendaftarkan anda dua kali. Membatalkan pendaftaran (padam) dibuat di kaunter dengan
borang bertandatangan (POST), bukan dengan sesiapa sahaja yang menjerit nombor anda dari pintu (GET).

---

## Peta Pembelajaran

```text
Projek    → Perbandingan PHP → Rust, struktur, Cargo.toml, migrasi, template, kod sumber
Jalankan  → Cara Jalankan (sqlx-cli, migrasi)
🔬        → Di Bawah Tabir
🧪        → Dari Salah ke Betul: 5 ralat
🏗️        → Makmal: CRUD Diuji Tanpa MySQL
```

---

## Perbandingan Konsep PHP → Rust

| PHP (MySQLi) | Rust (SQLx + Axum + Askama) |
|---|---|
| `$conn->prepare("INSERT ... VALUES (?, ?, ?)")` | `sqlx::query("INSERT ... VALUES (?, ?, ?)")` |
| `$sql->bind_param("sss", ...)` | `.bind(v1).bind(v2).bind(v3)` |
| `$sql->execute()` | `.execute(&pool).await?` |
| `$result->fetch_assoc()` | `sqlx::query_as::<_, Employee>(..).fetch_all(&pool)` |
| `$sql->affected_rows` | `result.rows_affected()` (sqlx: baris **sepadan**, lihat Di Bawah Tabir) |
| `header('location:index.php')` | `Redirect::to("/")` (303) |
| `try/catch` (implisit) | `Result<T, AppError>` + `?` |
| `$_POST['name']` | `Form(form): Form<EmployeeForm>` |
| `$_GET['id']` | `Path(id): Path<i32>` |
| `echo $row["name"]` dalam `.php` | `{{ emp.name }}` dalam `.html` (escape automatik) |
| `<?php foreach($list as $e): ?>` | `{% for e in employees %}` |
| HTML + PHP bercampur | Template `.html` terpisah, disemak semasa compile |

---

## Struktur Projek

```text
crud-employee/
├── Cargo.toml
├── .env                         ← pembangunan sahaja; JANGAN commit
├── migrations/
│   └── 0001_create_employee.sql
├── templates/
│   ├── base.html                ← layout induk (extends)
│   ├── list.html                ← senarai + butang padam (POST)
│   └── form.html                ← SATU borang untuk tambah DAN edit
└── src/
    ├── main.rs                  ← nipis: panggil crud_employee::run()
    ├── lib.rs                   ← run(): config, pool, router
    ├── db.rs
    ├── error.rs
    ├── models.rs
    ├── templates.rs
    └── handlers.rs
```

Semua fail di bawah disemak sebagai satu projek dengan `cargo check` (rustc 1.100.1): tiada ralat dan
tiada amaran. Query menggunakan `sqlx::query`/`query_as` dengan `.bind()`, jadi projek boleh dibina
**tanpa** pangkalan data; versi `query!` yang disemak semasa compile diterangkan dalam Di Bawah Tabir.

---

## Cargo.toml

```toml
[package]
name = "crud-employee"
version = "0.1.0"
edition = "2024"

[dependencies]
axum = "0.8"
sqlx = { version = "0.9", features = ["mysql", "runtime-tokio", "migrate"] }
tokio = { version = "1", features = ["full"] }
serde = { version = "1", features = ["derive"] }
thiserror = "2"
dotenvy = "0.15"
tracing = "0.1"
tracing-subscriber = "0.3"
askama = "0.16"
```

## .env

```env
# Pengguna khas dengan kebenaran pada pangkalan data ini sahaja — bukan root
DATABASE_URL=mysql://crud_app:tukar-kata-laluan@localhost/crud_db
SERVER_ADDR=127.0.0.1:3000
```

## migrations/0001_create_employee.sql

```sql
-- PHP asal guna table: tbl_emp_details — skema yang sama
CREATE TABLE IF NOT EXISTS tbl_emp_details (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    department VARCHAR(100) NOT NULL,
    name       VARCHAR(100) NOT NULL,
    email      VARCHAR(150) NOT NULL
);
```

## templates/base.html

```html
<!DOCTYPE html>
<html lang="ms">
<head>
    <meta charset="UTF-8">
    <title>{% block title %}Pengurusan Pekerja{% endblock %}</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 40px auto; padding: 0 20px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { border: 1px solid #ccc; padding: 8px 12px; text-align: left; }
        .msg-success { color: green; padding: 8px; background: #e6ffe6; }
        .msg-error   { color: red;   padding: 8px; background: #ffe6e6; }
        form.inline { display: inline; }
    </style>
</head>
<body>
    <h1>🦀 Pengurusan Pekerja</h1>
    <hr>
    {% block content %}{% endblock %}
</body>
</html>
```

## templates/list.html

```html
{# PHP asal: index.php — papar senarai + edit/padam #}
{% extends "base.html" %}

{% block title %}Senarai Pekerja{% endblock %}

{% block content %}
{% if let Some(msg) = message %}<div class="msg-success">{{ msg }}</div>{% endif %}
<a href="/add">+ Tambah Pekerja Baru</a>

{% if employees.is_empty() %}
    <p>Tiada pekerja dalam sistem.</p>
{% else %}
<table>
    <tr><th>Jabatan</th><th>Nama</th><th>Email</th><th>Tindakan</th></tr>
    {% for emp in employees %}
    <tr>
        <td>{{ emp.department }}</td>
        <td>{{ emp.name }}</td>
        <td>{{ emp.email }}</td>
        <td>
            <a href="/edit/{{ emp.id }}">Edit</a>
            {# Padam = POST (bukan pautan GET). Tiada data pengguna di dalam JavaScript. #}
            <form class="inline" method="post" action="/delete/{{ emp.id }}">
                <button type="submit">Padam</button>
            </form>
        </td>
    </tr>
    {% endfor %}
</table>
{% endif %}
{% endblock %}
```

Butang **Padam** ialah borang `POST`. Tiada nama pekerja di dalam JavaScript (lihat Ralat 1). Kalau
mahu pengesahan, letak `onsubmit="return confirm('Padam pekerja ini?')"` dengan teks **tetap**, atau
halaman pengesahan berasingan.

## templates/form.html

```html
{# PHP asal: add.php DAN edit.php — satu template untuk kedua-duanya #}
{% extends "base.html" %}

{% block title %}{{ title }}{% endblock %}

{% block content %}
<a href="/">← Balik Senarai</a>
<h2>{{ title }}</h2>

{% if !errors.is_empty() %}
<ul class="msg-error">{% for e in errors %}<li>{{ e }}</li>{% endfor %}</ul>
{% endif %}

<form method="post" action="{{ action }}">
    <label>Jabatan <input type="text" name="department" value="{{ form.department }}" required></label>
    <label>Nama <input type="text" name="name" value="{{ form.name }}" required></label>
    <label>Email <input type="email" name="email" value="{{ form.email }}" required></label>
    <button type="submit">Simpan</button>
</form>
{% endblock %}
```

## src/models.rs

```rust,noplayground
use serde::Deserialize;

// PHP: array dari $result->fetch_assoc() — Rust: struct bertaip
#[derive(Debug, Clone, sqlx::FromRow)]
pub struct Employee {
    pub id: i32, // MySQL INT (bertanda) ↔ i32
    pub department: String,
    pub name: String,
    pub email: String,
}

// PHP: $_POST untuk borang tambah DAN edit
#[derive(Debug, Default, Deserialize)]
pub struct EmployeeForm {
    pub department: String,
    pub name: String,
    pub email: String,
}

impl EmployeeForm {
    /// Semua ralat sekali gus; borang dipapar semula dengan input asal.
    pub fn validate(&self) -> Vec<String> {
        let mut errors = Vec::new();
        if self.department.trim().is_empty() {
            errors.push("Jabatan tidak boleh kosong".to_string());
        }
        if self.name.trim().is_empty() {
            errors.push("Nama tidak boleh kosong".to_string());
        }
        if !self.email.contains('@') {
            errors.push("Email tidak sah".to_string());
        }
        for (field, value, max) in [("Jabatan", &self.department, 100), ("Nama", &self.name, 100), ("Email", &self.email, 150)] {
            if value.chars().count() > max {
                errors.push(format!("{field} melebihi {max} aksara"));
            }
        }
        errors
    }
}
```

## src/templates.rs

```rust,ignore
// Setiap struct = satu fail template; Askama menjana render() semasa COMPILE.
use askama::Template;

use crate::models::{Employee, EmployeeForm};

#[derive(Template)]
#[template(path = "list.html")]
pub struct ListTemplate {
    pub employees: Vec<Employee>,
    pub message: Option<&'static str>,
}

#[derive(Template)]
#[template(path = "form.html")]
pub struct FormTemplate {
    pub title: &'static str,
    pub action: String,
    pub form: EmployeeForm,
    pub errors: Vec<String>,
}
```

## src/error.rs

```rust,noplayground
use axum::{http::StatusCode, response::{IntoResponse, Response}};

#[derive(Debug, thiserror::Error)]
pub enum AppError {
    #[error("Pekerja tidak dijumpai: id={0}")]
    NotFound(i32),

    #[error("database: {0}")]
    Database(#[from] sqlx::Error),

    #[error("template: {0}")]
    Template(#[from] askama::Error),
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        match self {
            AppError::NotFound(_) => (StatusCode::NOT_FOUND, self.to_string()).into_response(),
            // Butiran ralat DB/template ke LOG sahaja — jangan dedahkan kepada pengguna
            other => {
                tracing::error!(error = %other, "ralat dalaman");
                (StatusCode::INTERNAL_SERVER_ERROR, "Ralat dalaman. Sila cuba lagi.").into_response()
            }
        }
    }
}

pub type Result<T> = std::result::Result<T, AppError>;
```

## src/db.rs

```rust,ignore
use std::time::Duration;

use sqlx::mysql::{MySqlPool, MySqlPoolOptions};

// PHP: require_once("db.php") + new mysqli(...) pada SETIAP permintaan
// Rust: satu pool dikongsi seluruh aplikasi
pub async fn connect(database_url: &str) -> Result<MySqlPool, sqlx::Error> {
    let pool = MySqlPoolOptions::new()
        .max_connections(10)
        .acquire_timeout(Duration::from_secs(5)) // jangan tunggu selama-lamanya bila DB sibuk
        .connect(database_url)
        .await?;
    sqlx::migrate!("./migrations").run(&pool).await?; // cipta jadual kalau belum ada
    Ok(pool)
}
```

## src/handlers.rs

```rust,ignore
use askama::Template; // perlu untuk .render()
use axum::{
    extract::{Form, Path, Query, State},
    http::StatusCode,
    response::{Html, IntoResponse, Redirect, Response},
};
use serde::Deserialize;
use sqlx::MySqlPool;

use crate::{
    error::{AppError, Result},
    models::{Employee, EmployeeForm},
    templates::{FormTemplate, ListTemplate},
};

#[derive(Deserialize)]
pub struct Flash {
    msg: Option<String>,
}

// READ — PHP: index.php → SELECT * + foreach
pub async fn list_employees(State(pool): State<MySqlPool>, Query(flash): Query<Flash>) -> Result<Html<String>> {
    let employees = sqlx::query_as::<_, Employee>(
        "SELECT id, department, name, email FROM tbl_emp_details ORDER BY name",
    )
    .fetch_all(&pool)
    .await?;
    // Hanya kod yang dikenali; teks bebas daripada URL tidak dipapar
    let message = match flash.msg.as_deref() {
        Some("added") => Some("Pekerja ditambah."),
        Some("updated") => Some("Pekerja dikemaskini."),
        Some("deleted") => Some("Pekerja dipadam."),
        _ => None,
    };
    Ok(Html(ListTemplate { employees, message }.render()?))
}

// CREATE (GET) — PHP: add.php tanpa $_POST
pub async fn show_create_form() -> Result<Html<String>> {
    let t = FormTemplate { title: "Tambah Pekerja", action: "/add".into(), form: EmployeeForm::default(), errors: vec![] };
    Ok(Html(t.render()?))
}

// CREATE (POST) — PHP: bind_param("sss", ...) + execute()
pub async fn create_employee(State(pool): State<MySqlPool>, Form(form): Form<EmployeeForm>) -> Result<Response> {
    let errors = form.validate();
    if !errors.is_empty() {
        let t = FormTemplate { title: "Tambah Pekerja", action: "/add".into(), form, errors };
        return Ok((StatusCode::UNPROCESSABLE_ENTITY, Html(t.render()?)).into_response());
    }
    sqlx::query("INSERT INTO tbl_emp_details (department, name, email) VALUES (?, ?, ?)")
        .bind(form.department.trim())
        .bind(form.name.trim())
        .bind(form.email.trim())
        .execute(&pool)
        .await?;
    tracing::info!(name = %form.name.trim(), "pekerja ditambah");
    // Post/Redirect/Get: muat semula halaman tidak menghantar borang sekali lagi
    Ok(Redirect::to("/?msg=added").into_response())
}

async fn find(pool: &MySqlPool, id: i32) -> Result<Employee> {
    sqlx::query_as::<_, Employee>("SELECT id, department, name, email FROM tbl_emp_details WHERE id = ?")
        .bind(id)
        .fetch_optional(pool)
        .await?
        .ok_or(AppError::NotFound(id))
}

// UPDATE (GET) — PHP: edit.php → SELECT WHERE id=?
pub async fn show_edit_form(State(pool): State<MySqlPool>, Path(id): Path<i32>) -> Result<Html<String>> {
    let e = find(&pool, id).await?;
    let form = EmployeeForm { department: e.department, name: e.name, email: e.email };
    let t = FormTemplate { title: "Edit Pekerja", action: format!("/edit/{id}"), form, errors: vec![] };
    Ok(Html(t.render()?))
}

// UPDATE (POST) — PHP: bind_param("sssi", ..., $_GET["id"])
pub async fn update_employee(
    State(pool): State<MySqlPool>,
    Path(id): Path<i32>,
    Form(form): Form<EmployeeForm>,
) -> Result<Response> {
    let errors = form.validate();
    if !errors.is_empty() {
        let t = FormTemplate { title: "Edit Pekerja", action: format!("/edit/{id}"), form, errors };
        return Ok((StatusCode::UNPROCESSABLE_ENTITY, Html(t.render()?)).into_response());
    }
    let result = sqlx::query("UPDATE tbl_emp_details SET department = ?, name = ?, email = ? WHERE id = ?")
        .bind(form.department.trim())
        .bind(form.name.trim())
        .bind(form.email.trim())
        .bind(id)
        .execute(&pool)
        .await?;
    // sqlx 0.9 MySQL: found_rows = true secara lalai → bilangan baris SEPADAN, bukan berubah
    if result.rows_affected() == 0 {
        return Err(AppError::NotFound(id));
    }
    Ok(Redirect::to("/?msg=updated").into_response())
}

// DELETE — PHP asal: delete.php melalui GET. Rust: POST sahaja.
pub async fn delete_employee(State(pool): State<MySqlPool>, Path(id): Path<i32>) -> Result<Redirect> {
    let result = sqlx::query("DELETE FROM tbl_emp_details WHERE id = ?").bind(id).execute(&pool).await?;
    if result.rows_affected() == 0 {
        return Err(AppError::NotFound(id));
    }
    tracing::info!(id, "pekerja dipadam");
    Ok(Redirect::to("/?msg=deleted"))
}
```

## src/lib.rs

```rust,ignore
use axum::{Router, routing::{get, post}};

mod db;
mod error;
mod handlers;
mod models;
mod templates;

pub async fn run() -> Result<(), Box<dyn std::error::Error>> {
    tracing_subscriber::fmt::init();

    // .env untuk pembangunan sahaja; abaikan HANYA "tiada fail" (Configuration Management › BAB 3)
    if let Err(e) = dotenvy::dotenv() {
        if !e.not_found() {
            return Err(e.into());
        }
    }
    let database_url = std::env::var("DATABASE_URL").map_err(|_| "DATABASE_URL mesti ditetapkan")?;
    let server_addr = std::env::var("SERVER_ADDR").unwrap_or_else(|_| "127.0.0.1:3000".to_string());

    let pool = db::connect(&database_url).await?;
    tracing::info!("pangkalan data bersambung");

    // PHP: setiap fail .php = satu laluan
    //   index.php  → GET  /            add.php    → GET /add  + POST /add
    //   edit.php   → GET  /edit/{id}  + POST /edit/{id}
    //   delete.php → POST /delete/{id}   (PHP asal guna GET — lihat Ralat 2)
    let app = Router::new()
        .route("/", get(handlers::list_employees))
        .route("/add", get(handlers::show_create_form).post(handlers::create_employee))
        .route("/edit/{id}", get(handlers::show_edit_form).post(handlers::update_employee))
        .route("/delete/{id}", post(handlers::delete_employee))
        .with_state(pool);

    let listener = tokio::net::TcpListener::bind(&server_addr).await?;
    tracing::info!("pelayan di http://{server_addr}");
    axum::serve(listener, app).await?;
    Ok(())
}
```

## src/main.rs

```rust,ignore
#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    crud_employee::run().await
}
```

`main.rs` hanya memanggil `run()` supaya ujian integrasi dalam `tests/` boleh mengakses kod aplikasi
melalui library ([Benchmarking › Ralat 2](benchmarking.md#ralat-2-e0432--benchmark-tidak-boleh-mengimport-fungsi-dari-mainrs)).

---

## Cara Jalankan

```bash
# 1. Pangkalan data dan pengguna khas (sekali sahaja)
mysql -u root -p -e "CREATE DATABASE crud_db;
  CREATE USER 'crud_app'@'localhost' IDENTIFIED BY 'tukar-kata-laluan';
  GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX ON crud_db.* TO 'crud_app'@'localhost';"

# 2. .env (pembangunan)
cp .env.example .env        # kemudian isi DATABASE_URL

# 3. Jalankan — migrasi dijalankan oleh db::connect() semasa startup
cargo run

# 4. Buka http://127.0.0.1:3000
```

Migrasi boleh juga diurus dengan `sqlx-cli` (`cargo install sqlx-cli`, kemudian `sqlx migrate add`
dan `sqlx migrate run`).

---

## Perbezaan Utama PHP vs Rust

| Aspek | PHP (MySQLi) | Rust (SQLx + Askama) |
|---|---|---|
| **Sambungan** | Baru untuk setiap permintaan | Pool dikongsi (`MySqlPoolOptions`) |
| **Prepared stmt** | `bind_param("sss", ...)` | `.bind(v1).bind(v2)` |
| **Baris** | `fetch_assoc()` → array | `query_as::<_, Employee>` → struct bertaip |
| **Tiada rekod** | `null`, mudah terlepas | `Option<T>` → `.ok_or(AppError::NotFound(id))?` |
| **Ralat** | `if($sql->execute())` manual | `?` + `AppError: IntoResponse` |
| **Keselamatan SQL** | Prepared stmt (kalau diingat) | Parameter `?` dengan `.bind()`; sqlx 0.9 menolak SQL dinamik tanpa `AssertSqlSafe` |
| **Template** | HTML + PHP bercampur | `.html` terpisah, escape HTML automatik |
| **Ralat template** | Runtime (halaman kosong / notice) | Compile-time: medan salah = build gagal (Ralat 3) |
| **Keserentakan** | Satu pekerja PHP-FPM bagi setiap permintaan | Async: ribuan permintaan dalam beberapa thread |

---

## 🧠 Brain Teaser

**Kenapa PHP boleh buat `$row["id"]` terus tapi Rust perlu `.ok_or(AppError::NotFound(id))?`?**

<details>
<summary>👀 Jawapan</summary>

PHP memulangkan `null` kalau tiada data, dan kalau tidak disemak, kod terus berjalan dengan `null`
(pepijat senyap). `fetch_optional` dalam Rust memulangkan `Option<Employee>`: compiler **memaksa**
anda mengendalikan `None` sebelum menggunakan data. `.ok_or(..)` menukar `None` kepada `Err(..)`, dan
`?` memulangkannya, yang kemudian menjadi 404 melalui `IntoResponse`.
</details>

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Langkah | Apa berlaku |
|---|---|
| **Startup** | `MySqlPoolOptions::connect` membuka sambungan (sehingga `max_connections`), kemudian `migrate!` menjalankan fail `migrations/` yang belum dijalankan dan merekodkannya dalam jadual `_sqlx_migrations` |
| **Setiap query** | Pool meminjamkan satu sambungan; `sqlx::query("… ?")` dihantar sebagai **prepared statement** dan nilai `.bind()` dihantar berasingan, jadi tidak pernah menjadi sebahagian daripada teks SQL |
| **Selesai** | Sambungan dipulangkan ke pool, bukan ditutup |
| **Render** | Template Askama di-compile menjadi kod Rust semasa `cargo build`; `{{ x }}` memanggil escape HTML |

Butiran yang patut anda tahu (semua disahkan):

1. **`rows_affected()` dalam sqlx MySQL = baris SEPADAN.** Kod sumber sqlx-mysql 0.9.1:
   `found_rows` lalainya `true` ("to return the number of found (matched) rows, and not the number of
   changed rows"). Jadi UPDATE dengan nilai yang sama tetap memulangkan 1, dan semakan 404 dalam
   `update_employee` betul. Dalam PHP mysqli, `affected_rows` biasanya 0 untuk kes itu.
2. **`query!` lawan `query`.** `sqlx::query!` dan `query_as!` menyemak SQL dan jenis lajur dengan
   pangkalan data sebenar semasa compile. Ia perlukan `DATABASE_URL` semasa build, atau cache
   luar talian yang dijana dengan `cargo sqlx prepare` (folder `.sqlx/`, di-commit). Tanpa kedua-duanya,
   build gagal (Ralat 4). `query` + `.bind()` (digunakan dalam bab ini) sama selamat daripada SQL
   injection, tetapi kesilapan nama lajur hanya ditemui semasa runtime.
3. **Askama escape untuk HTML, bukan JavaScript.** `'` menjadi `&#39;` dan `<` menjadi `&#60;`. Itu
   selamat dalam teks dan atribut HTML yang dipetik, tetapi pelayar **menyahkod** entiti dalam atribut
   sebelum menjalankan JavaScript `onclick` (Ralat 1).
4. **`MySQL INT` ↔ `i32`.** Lajur `INT` bertanda; `INT UNSIGNED` ↔ `u32`; `BIGINT` ↔ `i64`. Jenis yang
   tidak sepadan ialah ralat semasa `fetch` (atau semasa compile dengan `query_as!`).
5. **`sqlite::memory:` dalam sqlx** (digunakan dalam makmal) ditukar kepada pangkalan data dalam memori
   bernama dengan *shared cache*: semua sambungan dalam **pool yang sama** melihat data yang sama, dan
   setiap `connect` baharu mendapat pangkalan data baharu. Diuji: pool A melihat jadualnya; pool B
   memberi `no such table: pekerja`.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output sebenar (rustc 1.100.1, edition 2024, Windows).

## Ralat 1: XSS dalam `onclick` walaupun Askama melakukan escape

Template asal (versi PHP yang diterjemah terus):

```html
<a href="/delete/7" onclick="return confirm('Pasti nak padam {{ nama }}?')">Padam</a>
```

Dengan `nama = "Ali'); alert(document.cookie); ('"`, Askama 0.16 menghasilkan:

```text
<a href="/delete/7" onclick="return confirm('Pasti nak padam Ali&#39;); alert(document.cookie); (&#39;?')">Padam</a>
```

Nilai atribut itu selepas pelayar menyahkod entiti HTML (ditunjukkan dengan `html.unescape` Python,
yang mengikut peraturan nyahkod HTML yang sama), iaitu kod yang dijalankan oleh JavaScript:

```text
return confirm('Pasti nak padam Ali'); alert(document.cookie); ('?')
```

**Kenapa:** escape bergantung pada **konteks**. Escape HTML betul untuk teks dan atribut HTML, tetapi
di dalam JavaScript dalam atribut, `&#39;` kembali menjadi `'`. **Betulkan:** jangan letak data pengguna
dalam JavaScript sebaris. Guna teks pengesahan tetap, atau `data-` atribut yang dibaca oleh skrip
berasingan, dan CSP yang melarang skrip sebaris ([Web Security › XSS](web_security.md#bahagian-6-xss-prevention-)).
Dan padam melalui `POST`, bukan pautan (template `list.html` di atas).

## Ralat 2: padam melalui GET

Bukan ralat compile, tetapi kelemahan reka bentuk: pautan GET dipanggil oleh pratonton pautan,
*prefetch* pelayar, crawler, dan oleh laman lain melalui `<img src="…/delete/7">` (CSRF). Dalam makmal,
laluan padam hanya didaftarkan untuk `POST`, jadi GET ditolak oleh router:

```text
 7. GET  /pekerja/3/padam           → 405 Method Not Allowed
```

**Betulkan:** `.route("/delete/{id}", post(handlers::delete_employee))` dan borang `method="post"`.
Pasang juga pertahanan CSRF untuk semua POST ([Web Security › CSRF](web_security.md#bahagian-7-csrf-protection-)).

## Ralat 3: E0609 — medan yang salah dalam template

```html
<td>{{ emp.nama }}</td>
```

```text
error[E0609]: no field `nama` on type `Employee`
 --> src\bin\e_askama.rs:7:10
  |
7 | #[derive(Template)]
  |          ^^^^^^^^ unknown field
  |
  = note: this error originates in the derive macro `Template` (in Nightly builds, run with -Z macro-backtrace for more info)
```

**Kenapa:** Askama menjana kod Rust daripada template semasa compile, jadi medan yang salah ialah
ralat build, bukan halaman kosong dalam produksi. Mesej menunjuk ke `#[derive(Template)]`, bukan ke baris
dalam fail `.html`: cari nama medan itu dalam template. **Betulkan:** `{{ emp.name }}`.

## Ralat 4: `query!` tanpa `DATABASE_URL`

```rust,ignore
let n = sqlx::query!("SELECT 1 AS satu").fetch_one(&pool).await?;
```

```text
error: set `DATABASE_URL` to use query macros online, or run `cargo sqlx prepare` to update the query cache
 --> src\bin\e_macro.rs:4:13
  |
4 |     let n = sqlx::query!("SELECT 1 AS satu").fetch_one(&pool).await.unwrap();
  |             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

**Betulkan:** sama ada (a) tetapkan `DATABASE_URL` kepada pangkalan data pembangunan semasa build, dan
jalankan `cargo sqlx prepare` lalu commit folder `.sqlx/` supaya CI dan pelayan build tidak perlukan DB
(`SQLX_OFFLINE=true`); atau (b) guna `sqlx::query` + `.bind()` seperti bab ini.

## Ralat 5: 422 — medan borang yang hilang

Kalau HTML borang tertinggal satu `<input name="…">`, extractor `Form` menolak permintaan sebelum
handler berjalan:

```text
422 Unprocessable Entity | Failed to deserialize form body: missing field `email`
```

**Kenapa:** `EmployeeForm` memerlukan ketiga-tiga medan. **Betulkan:** semak nama `name="…"` dalam HTML
sepadan dengan medan struct. Untuk medan pilihan (kotak semak yang tidak ditanda tidak dihantar
langsung), guna `Option<T>` atau `#[serde(default)]`.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …padam melalui pautan GET | Pratonton pautan, prefetch atau CSRF memadam data | Borang POST + CSRF |
| …letak data pengguna dalam `onclick` | XSS walaupun Askama melakukan escape | Teks tetap; skrip luar; CSP |
| …render halaman terus selepas POST | F5 menghantar borang sekali lagi | 303 + Location (PRG) |
| …papar `sqlx::Error` kepada pengguna | Nama jadual dan struktur DB bocor | Log butiran; mesej umum (500) |
| …kosongkan borang bila validasi gagal | Pengguna menaip semula semuanya | Papar semula dengan input asal (422) |
| …papar teks `?msg=` terus | Teks sewenang-wenang dalam halaman anda (phishing) | Hanya kod yang dikenali → teks tetap |
| …sambung sebagai `root` | Aplikasi yang diceroboh mendapat seluruh pelayan MySQL | Pengguna khas dengan kebenaran minimum |
| …`query!` dalam CI tanpa DB | Build gagal (Ralat 4) | `.sqlx/` + `SQLX_OFFLINE=true` |
| …`Path<u32>` untuk lajur `INT` | Berfungsi, tetapi jenis tidak sepadan dengan `Employee.id: i32` | Jenis yang sama di seluruh kod |

---

# 🏗️ Makmal: CRUD Diuji Tanpa MySQL

> 🎯 **Objektif:** laksanakan handler CRUD dengan validasi (422 + input asal), Post/Redirect/Get (303),
> padam melalui POST, ralat 404/500 yang tidak membocorkan butiran, dan uji semuanya dengan `oneshot`
> menggunakan SQLite dalam memori. Query sama (`?` + `.bind()`) berfungsi untuk MySQL; hanya jenis pool
> (`SqlitePool` ↔ `MySqlPool`) dan jenis `id` yang berbeza.

```toml
[dependencies]
askama = "0.16"
axum = "0.8"
serde = { version = "1", features = ["derive"] }
sqlx = { version = "0.9", features = ["sqlite", "runtime-tokio"] }
thiserror = "2"
tokio = { version = "1", features = ["full"] }
tower = { version = "0.5", features = ["util"] }
```

**templates/senarai.html**

```html
<h1>Pekerja</h1>
{% if let Some(m) = mesej %}<p class="berjaya">{{ m }}</p>{% endif %}
<a href="/pekerja/baru">+ Tambah</a>
<table>
{% for p in pekerja %}
<tr><td>{{ p.department }}</td><td>{{ p.name }}</td><td>{{ p.email }}</td><td><a href="/pekerja/{{ p.id }}/edit">Edit</a> <form method="post" action="/pekerja/{{ p.id }}/padam"><button>Padam</button></form></td></tr>
{% endfor %}
</table>
```

**templates/borang.html**

```html
<h1>{{ tajuk }}</h1>
{% if !ralat.is_empty() %}<ul class="ralat">{% for r in ralat %}<li>{{ r }}</li>{% endfor %}</ul>{% endif %}
<form method="post" action="{{ tindakan }}">
  <input name="department" value="{{ borang.department }}">
  <input name="name" value="{{ borang.name }}">
  <input name="email" type="email" value="{{ borang.email }}">
  <button>Simpan</button>
</form>
```

**Kod permulaan** (`src/main.rs`). Compile tanpa amaran; panic pada langkah 1 sehingga setiap `todo!()`
diganti. Fungsi `hantar` ialah pemandu ujian yang meringkaskan respons HTML kepada beberapa baris.

```rust,ignore
use askama::Template;
use axum::{
    Form, Router,
    body::Body,
    extract::{Path, Query, State},
    http::{Request, StatusCode, header},
    response::{Html, IntoResponse, Redirect, Response},
    routing::{get, post},
};
use serde::Deserialize;
use sqlx::{FromRow, SqlitePool, sqlite::SqlitePoolOptions};
use tower::ServiceExt; // .oneshot()

// ─── Model ───────────────────────────────────────────────────────

#[derive(Debug, Clone, FromRow)]
struct Pekerja {
    id: i64,
    department: String,
    name: String,
    email: String,
}

#[derive(Debug, Default, Deserialize)]
struct BorangPekerja {
    department: String,
    name: String,
    email: String,
}

impl BorangPekerja {
    /// Pulangkan SEMUA ralat sekali gus (lihat Idiomatic › Anti-Pattern #5)
    fn sahkan(&self) -> Vec<String> {
        let mut ralat = Vec::new();
        if self.name.trim().is_empty() {
            ralat.push("Nama tidak boleh kosong".to_string());
        }
        if self.department.trim().is_empty() {
            ralat.push("Jabatan tidak boleh kosong".to_string());
        }
        if !self.email.contains('@') {
            ralat.push("Emel tidak sah".to_string());
        }
        for (medan, nilai) in [("Nama", &self.name), ("Jabatan", &self.department), ("Emel", &self.email)] {
            if nilai.chars().count() > 100 {
                ralat.push(format!("{medan} melebihi 100 aksara"));
            }
        }
        ralat
    }
}

// ─── Template ────────────────────────────────────────────────────

#[derive(Template)]
#[template(path = "senarai.html")]
struct SenaraiTemplate {
    pekerja: Vec<Pekerja>,
    mesej: Option<&'static str>,
}

#[derive(Template)]
#[template(path = "borang.html")]
struct BorangTemplate {
    tajuk: &'static str,
    tindakan: String,
    borang: BorangPekerja,
    ralat: Vec<String>,
}

// ─── Ralat aplikasi ──────────────────────────────────────────────

#[derive(Debug, thiserror::Error)]
enum AppError {
    #[error("Pekerja #{0} tidak dijumpai")]
    TidakDijumpai(i64),
    #[error("pangkalan data: {0}")]
    Db(#[from] sqlx::Error),
    #[error("template: {0}")]
    Template(#[from] askama::Error),
}

/// Tugasan 1: 404 dengan mesej; ralat lain → 500 dengan mesej UMUM (butiran ke log sahaja)
impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        // Tugasan 1: TidakDijumpai → 404 + mesej; selainnya → log butiran, 500 + mesej UMUM
        let _ = (self, StatusCode::NOT_FOUND, StatusCode::INTERNAL_SERVER_ERROR);
        todo!()
    }
}

type Hasil<T> = Result<T, AppError>;

// ─── Handler ─────────────────────────────────────────────────────

#[derive(Deserialize)]
struct Mesej {
    mesej: Option<String>,
}

/// Tugasan 2: senarai + mesej "flash" daripada ?mesej=… (hanya kod yang dikenali)
async fn senarai(State(pool): State<SqlitePool>, Query(q): Query<Mesej>) -> Hasil<Html<String>> {
    // Tugasan 2: SELECT ... ORDER BY id; peta kod ?mesej= kepada teks tetap (jangan papar teks bebas)
    let _ = (pool, q.mesej, SenaraiTemplate { pekerja: vec![], mesej: None });
    todo!()
}

async fn borang_baru() -> Hasil<Html<String>> {
    let t = BorangTemplate { tajuk: "Tambah Pekerja", tindakan: "/pekerja".into(), borang: BorangPekerja::default(), ralat: vec![] };
    Ok(Html(t.render()?))
}

/// Tugasan 3: sahkan → 422 + borang dengan input asal; berjaya → INSERT → 303 (PRG)
async fn cipta(State(pool): State<SqlitePool>, Form(b): Form<BorangPekerja>) -> Hasil<Response> {
    // Tugasan 3: b.sahkan(); ralat → 422 + borang dengan input asal; berjaya → INSERT + 303 ke /?mesej=ditambah
    let _ = (pool, b.sahkan());
    todo!()
}

async fn cari(pool: &SqlitePool, id: i64) -> Hasil<Pekerja> {
    sqlx::query_as::<_, Pekerja>("SELECT id, department, name, email FROM pekerja WHERE id = ?")
        .bind(id)
        .fetch_optional(pool)
        .await?
        .ok_or(AppError::TidakDijumpai(id))
}

async fn borang_edit(State(pool): State<SqlitePool>, Path(id): Path<i64>) -> Hasil<Html<String>> {
    let p = cari(&pool, id).await?;
    let borang = BorangPekerja { department: p.department, name: p.name, email: p.email };
    let t = BorangTemplate { tajuk: "Edit Pekerja", tindakan: format!("/pekerja/{id}"), borang, ralat: vec![] };
    Ok(Html(t.render()?))
}

/// Tugasan 4: UPDATE; 0 baris sepadan → 404; berjaya → 303
async fn kemas_kini(State(pool): State<SqlitePool>, Path(id): Path<i64>, Form(b): Form<BorangPekerja>) -> Hasil<Response> {
    // Tugasan 4: sahkan; UPDATE; rows_affected() == 0 → TidakDijumpai; berjaya → 303
    let _ = (pool, id, b);
    todo!()
}

/// Tugasan 5: padam melalui POST sahaja
async fn padam(State(pool): State<SqlitePool>, Path(id): Path<i64>) -> Hasil<Redirect> {
    // Tugasan 5: DELETE; 0 baris → TidakDijumpai; berjaya → Redirect::to("/?mesej=dipadam")
    let _ = (pool, id, Redirect::to("/"));
    todo!()
}

fn app(pool: SqlitePool) -> Router {
    Router::new()
        .route("/", get(senarai))
        .route("/pekerja", post(cipta))
        .route("/pekerja/baru", get(borang_baru))
        .route("/pekerja/{id}", post(kemas_kini))
        .route("/pekerja/{id}/edit", get(borang_edit))
        .route("/pekerja/{id}/padam", post(padam))
        .with_state(pool)
}

async fn pangkalan_data() -> SqlitePool {
    // sqlx: "sqlite::memory:" dikongsi oleh semua sambungan dalam POOL ini, dan setiap
    // connect() baharu mendapat pangkalan data baharu — setiap ujian bermula dengan data bersih.
    let pool = SqlitePoolOptions::new().connect("sqlite::memory:").await.unwrap();
    sqlx::raw_sql(
        "CREATE TABLE pekerja (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department TEXT NOT NULL, name TEXT NOT NULL, email TEXT NOT NULL);
         INSERT INTO pekerja (department, name, email) VALUES
            ('ICT', 'Ali', 'ali@example.com'), ('HR', 'Siti', 'siti@example.com');",
    )
    .execute(&pool)
    .await
    .unwrap();
    pool
}

// ─── Pemandu ujian ───────────────────────────────────────────────

async fn hantar(app: &Router, kaedah: &str, laluan: &str, borang: Option<&str>) -> String {
    let mut req = Request::builder().method(kaedah).uri(laluan);
    if borang.is_some() {
        req = req.header(header::CONTENT_TYPE, "application/x-www-form-urlencoded");
    }
    let badan = Body::from(borang.unwrap_or("").to_string());
    let res = app.clone().oneshot(req.body(badan).unwrap()).await.unwrap();
    let mut ringkasan = format!("{kaedah:<4} {laluan:<26} → {}", res.status());
    if let Some(lokasi) = res.headers().get(header::LOCATION) {
        ringkasan += &format!(" (Location: {})", lokasi.to_str().unwrap());
    }
    let bait = axum::body::to_bytes(res.into_body(), usize::MAX).await.unwrap();
    let html = String::from_utf8_lossy(&bait);
    for baris in html.lines() {
        let b = baris.trim();
        if b.starts_with("<tr>") || b.starts_with("<ul") || b.starts_with("{% ") || b.contains("class=\"berjaya\"")
            || b.starts_with("Pekerja #")
        {
            let teks: String = b.split("<button>").next().unwrap().replace("</td><td>", " | ");
            let mut bersih = String::new();
            let mut dalam_tag = false;
            for c in teks.chars() {
                match c {
                    '<' => dalam_tag = true,
                    '>' => { dalam_tag = false; bersih.push(' '); }
                    _ if !dalam_tag => bersih.push(c),
                    _ => {}
                }
            }
            ringkasan += &format!("\n     {}", bersih.split_whitespace().collect::<Vec<_>>().join(" "));
        }
    }
    ringkasan
}

#[tokio::main]
async fn main() {
    let app = app(pangkalan_data().await);
    let langkah: [(&str, &str, Option<&str>); 9] = [
        ("GET", "/", None),
        ("POST", "/pekerja", Some("department=ICT&name=+&email=amin")),
        ("POST", "/pekerja", Some("department=ICT&name=Amin&email=amin%40example.com")),
        ("GET", "/?mesej=ditambah", None),
        ("GET", "/pekerja/99/edit", None),
        ("POST", "/pekerja/2/padam", None),
        ("GET", "/pekerja/3/padam", None),
        ("POST", "/pekerja", Some("department=X&name=%3Cscript%3Ealert(1)%3C%2Fscript%3E&email=x%40example.com")),
        ("GET", "/", None),
    ];
    for (i, (k, l, b)) in langkah.iter().enumerate() {
        println!("{:>2}. {}", i + 1, hantar(&app, k, l, *b).await);
    }
}
```

(Blok ini ditag `ignore` kerana ia perlukan fail template di sebelahnya; ia telah dibina dan dijalankan
sebagai projek.)

**Tugasan:**

1. `impl IntoResponse for AppError`: `TidakDijumpai` → 404 dengan mesej; selainnya → log butiran
   (`eprintln!`/`tracing::error!`) dan 500 dengan mesej **umum**.
2. `senarai`: `query_as::<_, Pekerja>` dengan `ORDER BY id`; tukar `?mesej=` kepada teks **tetap**
   (hanya `ditambah`, `dikemaskini`, `dipadam`).
3. `cipta`: `b.sahkan()`; ralat → 422 dengan borang yang mengandungi input asal; berjaya → `INSERT` dengan
   `.bind()` dan 303 ke `/?mesej=ditambah`.
4. `kemas_kini`: seperti `cipta`, tetapi `UPDATE … WHERE id = ?`; `rows_affected() == 0` → 404.
5. `padam`: `DELETE`; 0 baris → 404; berjaya → 303 ke `/?mesej=dipadam`. Laluan didaftarkan untuk `POST`
   sahaja.

**Output yang dijangka:**

```text
 1. GET  /                          → 200 OK
     ICT | Ali | ali@example.com | Edit
     HR | Siti | siti@example.com | Edit
 2. POST /pekerja                   → 422 Unprocessable Entity
     Nama tidak boleh kosong Emel tidak sah
 3. POST /pekerja                   → 303 See Other (Location: /?mesej=ditambah)
 4. GET  /?mesej=ditambah           → 200 OK
     Pekerja ditambah.
     ICT | Ali | ali@example.com | Edit
     HR | Siti | siti@example.com | Edit
     ICT | Amin | amin@example.com | Edit
 5. GET  /pekerja/99/edit           → 404 Not Found
     Pekerja #99 tidak dijumpai
 6. POST /pekerja/2/padam           → 303 See Other (Location: /?mesej=dipadam)
 7. GET  /pekerja/3/padam           → 405 Method Not Allowed
 8. POST /pekerja                   → 303 See Other (Location: /?mesej=ditambah)
 9. GET  /                          → 200 OK
     ICT | Ali | ali@example.com | Edit
     ICT | Amin | amin@example.com | Edit
     X | &#60;script&#62;alert(1)&#60;/script&#62; | x@example.com | Edit
```

Perhatikan langkah 7 (GET ke laluan padam → **405**) dan langkah 9 (`<script>` disimpan, tetapi dipapar
sebagai teks `&#60;script&#62;`).

<details>
<summary>💡 Petunjuk 1 — kenapa 303, bukan 302?</summary>

`303 See Other` memberitahu pelayar supaya **sentiasa** menggunakan `GET` untuk Location, walaupun
permintaan asal `POST`. `Redirect::to` dalam axum memulangkan 303.
</details>

<details>
<summary>💡 Petunjuk 2 — kenapa `.trim()` semasa bind, bukan semasa sahkan sahaja?</summary>

Validasi menolak nama yang kosong selepas `trim`, tetapi nilai yang **disimpan** juga patut bersih,
supaya " Ali" dan "Ali" tidak menjadi dua entri berbeza.
</details>

<details>
<summary>✅ Penyelesaian — lima bahagian</summary>

```rust,ignore
/// Tugasan 1: 404 dengan mesej; ralat lain → 500 dengan mesej UMUM (butiran ke log sahaja)
impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        match self {
            AppError::TidakDijumpai(_) => (StatusCode::NOT_FOUND, self.to_string()).into_response(),
            lain => {
                eprintln!("[ralat dalaman] {lain}"); // produksi: tracing::error!
                (StatusCode::INTERNAL_SERVER_ERROR, "Ralat dalaman. Sila cuba lagi.").into_response()
            }
        }
    }
}

/// Tugasan 2: senarai + mesej "flash" daripada ?mesej=… (hanya kod yang dikenali)
async fn senarai(State(pool): State<SqlitePool>, Query(q): Query<Mesej>) -> Hasil<Html<String>> {
    let pekerja = sqlx::query_as::<_, Pekerja>("SELECT id, department, name, email FROM pekerja ORDER BY id")
        .fetch_all(&pool)
        .await?;
    let mesej = match q.mesej.as_deref() {
        Some("ditambah") => Some("Pekerja ditambah."),
        Some("dikemaskini") => Some("Pekerja dikemaskini."),
        Some("dipadam") => Some("Pekerja dipadam."),
        _ => None, // jangan sekali-kali papar teks bebas daripada URL
    };
    Ok(Html(SenaraiTemplate { pekerja, mesej }.render()?))
}

/// Tugasan 3: sahkan → 422 + borang dengan input asal; berjaya → INSERT → 303 (PRG)
async fn cipta(State(pool): State<SqlitePool>, Form(b): Form<BorangPekerja>) -> Hasil<Response> {
    let ralat = b.sahkan();
    if !ralat.is_empty() {
        let t = BorangTemplate { tajuk: "Tambah Pekerja", tindakan: "/pekerja".into(), borang: b, ralat };
        return Ok((StatusCode::UNPROCESSABLE_ENTITY, Html(t.render()?)).into_response());
    }
    sqlx::query("INSERT INTO pekerja (department, name, email) VALUES (?, ?, ?)")
        .bind(b.department.trim())
        .bind(b.name.trim())
        .bind(b.email.trim())
        .execute(&pool)
        .await?;
    Ok(Redirect::to("/?mesej=ditambah").into_response())
}

/// Tugasan 4: UPDATE; 0 baris sepadan → 404; berjaya → 303
async fn kemas_kini(State(pool): State<SqlitePool>, Path(id): Path<i64>, Form(b): Form<BorangPekerja>) -> Hasil<Response> {
    let ralat = b.sahkan();
    if !ralat.is_empty() {
        let t = BorangTemplate { tajuk: "Edit Pekerja", tindakan: format!("/pekerja/{id}"), borang: b, ralat };
        return Ok((StatusCode::UNPROCESSABLE_ENTITY, Html(t.render()?)).into_response());
    }
    let hasil = sqlx::query("UPDATE pekerja SET department = ?, name = ?, email = ? WHERE id = ?")
        .bind(b.department.trim())
        .bind(b.name.trim())
        .bind(b.email.trim())
        .bind(id)
        .execute(&pool)
        .await?;
    if hasil.rows_affected() == 0 {
        return Err(AppError::TidakDijumpai(id));
    }
    Ok(Redirect::to("/?mesej=dikemaskini").into_response())
}

/// Tugasan 5: padam melalui POST sahaja
async fn padam(State(pool): State<SqlitePool>, Path(id): Path<i64>) -> Hasil<Redirect> {
    let hasil = sqlx::query("DELETE FROM pekerja WHERE id = ?").bind(id).execute(&pool).await?;
    if hasil.rows_affected() == 0 {
        return Err(AppError::TidakDijumpai(id));
    }
    Ok(Redirect::to("/?mesej=dipadam"))
}
```

Ujian:

```rust,ignore
#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn borang_tidak_sah_kekalkan_input() {
        let app = app(pangkalan_data().await);
        let r = hantar(&app, "POST", "/pekerja", Some("department=ICT&name=Amin&email=salah")).await;
        assert!(r.contains("422"));
        assert!(r.contains("Emel tidak sah"));
    }

    #[tokio::test]
    async fn padam_melalui_get_ditolak() {
        let app = app(pangkalan_data().await);
        assert!(hantar(&app, "GET", "/pekerja/1/padam", None).await.contains("405"));
    }

    #[tokio::test]
    async fn kemas_kini_rekod_tiada() {
        let app = app(pangkalan_data().await);
        let r = hantar(&app, "POST", "/pekerja/42", Some("department=A&name=B&email=c%40d")).await;
        assert!(r.contains("404"));
    }
}
```

`cargo test` → `3 passed`.

**Kenapa begini:**

- 422 dengan **input asal** dan **semua** ralat: pengguna membetulkan sekali sahaja.
- 303 selepas setiap perubahan: muat semula tidak mengulang INSERT atau DELETE.
- `?mesej=` dipetakan ke teks tetap: URL tidak boleh menyuntik teks ke halaman.
- 500 dengan mesej umum: pengguna tidak melihat SQL atau nama jadual; pentadbir melihatnya dalam log.
</details>

## 🏆 Cabaran

1. **MySQL sebenar.** Tukar `SqlitePool` kepada `MySqlPool` dan `i64` kepada `i32`, jalankan terhadap MySQL
   pembangunan, dan pastikan ujian masih lulus (petunjuk: pangkalan data ujian berasingan).
2. **Token CSRF.** Tambah pengawal CSRF daripada [Web Security](web_security.md#bahagian-7-csrf-protection-)
   pada semua laluan POST.
3. **Halaman.** `GET /?halaman=2` dengan `LIMIT ? OFFSET ?`, dan pautan sebelum/seterusnya.
4. **Emel unik.** Tambah `UNIQUE` pada `email`; tukar ralat pelanggaran kekangan (`sqlx::Error::Database`)
   kepada mesej borang "Emel sudah digunakan", bukan 500.
5. **`query_as!`.** Tukar satu query kepada makro, jalankan `cargo sqlx prepare`, dan bina dengan
   `SQLX_OFFLINE=true`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Semua SQL dalam makmal ini kekal sama. Yang berubah:

| SQLite | MySQL |
|---|---|
| `features = ["sqlite", …]` | `features = ["mysql", …]` |
| `SqlitePool`, `SqlitePoolOptions` | `MySqlPool`, `MySqlPoolOptions` |
| `id: i64`, `Path<i64>`, `TidakDijumpai(i64)` | `i32` (lajur `INT`) |
| `INTEGER PRIMARY KEY AUTOINCREMENT`, `TEXT` | `INT AUTO_INCREMENT PRIMARY KEY`, `VARCHAR(100)` |

SQLite memberi setiap ujian pangkalan data kosong secara percuma. Dengan MySQL, `#[sqlx::test]` melakukannya: ia mencipta satu pangkalan data sementara bagi setiap ujian, menjalankan fail dalam `migrations/`, dan memadamnya selepas ujian lulus. Letakkan `CREATE TABLE` dan `INSERT` itu dalam `migrations/0001_pekerja.sql`, kemudian:

```rust,ignore
    #[sqlx::test]
    async fn kemas_kini_rekod_tiada(pool: MySqlPool) {
        let app = app(pool);
        let r = hantar(&app, "POST", "/pekerja/42", Some("department=A&name=B&email=c%40d")).await;
        assert!(r.contains("404"));
    }
```

`DATABASE_URL` mesti menunjuk ke pelayan **pembangunan**, dengan pengguna yang dibenarkan membuat `CREATE DATABASE`. Data sedia ada tidak disentuh.

</details>

<details><summary>Jawapan 2</summary>

Salin `pengawal_csrf` dan `ORIGIN_DIBENARKAN` dari [Web Security](web_security.md#lapisan-pertama-fetch-metadata-sec-fetch-site), kemudian pasang ia selepas semua laluan:

```rust,ignore
        .route("/pekerja/{id}/padam", post(padam))
        .layer(axum::middleware::from_fn(pengawal_csrf))
        .with_state(pool)
```

`GET` dibiarkan lalu, jadi satu `layer` untuk semua laluan sudah cukup. Laluan POST yang ditambah kemudian pun dilindungi, asalkan ia didaftarkan **sebelum** `.layer`.

Selepas ini `hantar` sendiri mendapat 403: ia tidak menghantar `Sec-Fetch-Site` atau `Origin`, tidak seperti pelayar. Tambah `.header("sec-fetch-site", "same-origin")` padanya, dan satu ujian untuk penyerang:

```rust,ignore
    #[tokio::test]
    async fn borang_dari_laman_lain_ditolak() {
        let app = app(pangkalan_data().await);
        let req = Request::post("/pekerja/1/padam").header("sec-fetch-site", "cross-site");
        let res = app.oneshot(req.body(Body::empty()).unwrap()).await.unwrap();
        assert_eq!(res.status(), StatusCode::FORBIDDEN);
    }
```

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
const SAIZ: i64 = 20;

#[derive(Deserialize)]
struct Tapisan {
    mesej: Option<String>,
    halaman: Option<i64>,
}

async fn senarai(State(pool): State<SqlitePool>, Query(q): Query<Tapisan>) -> Hasil<Html<String>> {
    let halaman = q.halaman.unwrap_or(1).clamp(1, 1_000_000);
    let mut pekerja = sqlx::query_as::<_, Pekerja>(
        "SELECT id, department, name, email FROM pekerja ORDER BY id LIMIT ? OFFSET ?",
    )
    .bind(SAIZ + 1) // satu lebih: adakah halaman seterusnya?
    .bind((halaman - 1) * SAIZ)
    .fetch_all(&pool)
    .await?;
    let ada_lagi = pekerja.len() as i64 > SAIZ;
    pekerja.truncate(SAIZ as usize);
    let mesej = match q.mesej.as_deref() {
        Some("ditambah") => Some("Pekerja ditambah."),
        Some("dikemaskini") => Some("Pekerja dikemaskini."),
        Some("dipadam") => Some("Pekerja dipadam."),
        _ => None,
    };
    Ok(Html(SenaraiTemplate { pekerja, mesej, halaman, ada_lagi }.render()?))
}
```

Tambah `halaman: i64` dan `ada_lagi: bool` pada `SenaraiTemplate`, dan pautannya di hujung `senarai.html`:

```html
{% if halaman > 1 %}<a href="/?halaman={{ halaman - 1 }}">Sebelum</a>{% endif %}
{% if ada_lagi %}<a href="/?halaman={{ halaman + 1 }}">Seterusnya</a>{% endif %}
```

- Tanpa `ORDER BY`, pangkalan data bebas menukar susunan antara dua permintaan, dan seorang pekerja boleh muncul pada dua halaman.
- `clamp` menolak halaman 0 dan nombor negatif, dan menghalang pendaraban itu daripada melimpah.
- Mengambil 21 baris menjimatkan satu `SELECT COUNT(*)`. Jika anda mahu memaparkan "halaman 2 daripada 9", anda tetap memerlukannya.

</details>

<details><summary>Jawapan 4</summary>

Tambah `UNIQUE` pada lajur `email`, kemudian kenali ralat itu:

```rust,ignore
fn berulang(e: &sqlx::Error) -> bool {
    e.as_database_error().is_some_and(|d| d.is_unique_violation())
}
```

Dalam `cipta`, ganti `.execute(&pool).await?;` dan baris terakhir:

```rust,ignore
    let hasil = sqlx::query("INSERT INTO pekerja (department, name, email) VALUES (?, ?, ?)")
        .bind(b.department.trim())
        .bind(b.name.trim())
        .bind(b.email.trim())
        .execute(&pool)
        .await;
    match hasil {
        Ok(_) => Ok(Redirect::to("/?mesej=ditambah").into_response()),
        Err(e) if berulang(&e) => {
            let ralat = vec!["Emel sudah digunakan".to_string()];
            let t = BorangTemplate { tajuk: "Tambah Pekerja", tindakan: "/pekerja".into(), borang: b, ralat };
            Ok((StatusCode::UNPROCESSABLE_ENTITY, Html(t.render()?)).into_response())
        }
        Err(e) => Err(e.into()),
    }
```

`kemas_kini` memerlukan perubahan yang sama: pengguna juga boleh menukar emel kepada emel orang lain.

Kenapa tidak `SELECT` dahulu? Dua borang yang dihantar serentak boleh lulus semakan itu bersama-sama. Hanya `UNIQUE` yang menjamin satu sahaja masuk. Ingat juga bahawa keunikan bergantung pada pangkalan data: collation lalai MySQL menganggap `Ali@…` dan `ali@…` sama, SQLite tidak.

</details>

<details><summary>Jawapan 5</summary>

Dalam `senarai`:

```rust,ignore
    let pekerja = sqlx::query_as!(Pekerja, "SELECT id, department, name, email FROM pekerja ORDER BY id")
        .fetch_all(&pool)
        .await?;
```

Makro itu memerlukan pangkalan data sebenar semasa compile, dan `sqlite::memory:` kosong. Letakkan `CREATE TABLE` dalam `migrations/0001_pekerja.sql`, kemudian:

```bash
cargo install sqlx-cli --version "^0.9" --no-default-features --features sqlite,rustls
export DATABASE_URL=sqlite:dev.db
cargo sqlx database create
cargo sqlx migrate run
cargo sqlx prepare          # menulis .sqlx/query-….json
unset DATABASE_URL
SQLX_OFFLINE=true cargo build
```

Commit `.sqlx/`, bukan `dev.db`. Cuba salah eja `email` dalam query itu sebelum `prepare`: ralatnya kini muncul semasa compile, bukan pada permintaan pertama.

Jika `sqlx-cli` memberi `no driver found for URL scheme "sqlite"`, ia dipasang tanpa ciri `sqlite`. Jika `SQLX_OFFLINE=true` tetap mengadu selepas anda mengubah query, jalankan `prepare` semula: setiap fail dalam `.sqlx/` milik satu teks SQL yang tepat.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Selepas `POST /add` berjaya, respons mana yang terbaik?

- A) 200 + halaman senarai  B) 201 + JSON  C) 303 + `Location: /?msg=added`  D) 204

<details><summary>Jawapan</summary>

**C.** Post/Redirect/Get. A menyebabkan F5 menghantar borang semula. B dan D untuk API, bukan halaman HTML.
</details>

**2. Pilihan berganda.** Di mana `{{ nama }}` Askama **tidak** selamat?

- A) `<td>{{ nama }}</td>`  B) `<input value="{{ nama }}">`  C) `<a onclick="f('{{ nama }}')">`  D) `<p title="{{ nama }}">`

<details><summary>Jawapan</summary>

**C.** JavaScript dalam atribut: entiti dinyahkod sebelum JavaScript berjalan (Ralat 1). A, B dan D ialah
konteks HTML yang dipetik.
</details>

**3. Ramal.** Dengan sqlx 0.9 MySQL, `UPDATE … SET name = 'Ali' WHERE id = 7` pada rekod yang namanya
sudah `Ali`. Apa `rows_affected()`?

<details><summary>Jawapan</summary>

**1.** sqlx menetapkan `CLIENT_FOUND_ROWS` secara lalai (`found_rows = true` dalam sqlx-mysql 0.9.1), jadi
nilainya ialah baris **sepadan**. Dalam PHP mysqli lalai, nilai yang sama ialah 0.
</details>

**4. Cari bug.** Pengguna melaporkan rekod "hilang sendiri" setiap pagi. Log menunjukkan permintaan
`GET /delete/{id}` daripada `User-Agent` sebuah perkhidmatan pratonton pautan. Kenapa?

```rust,ignore
.route("/delete/{id}", get(handlers::delete_employee))
```

<details><summary>Jawapan</summary>

Pautan padam ialah GET. Seseorang berkongsi halaman senarai dalam aplikasi chat; perkhidmatan pratonton
membuka setiap pautan di halaman itu, termasuk semua pautan Padam. Betulkan: `post(...)` dan borang
`method="post"`, dengan CSRF (Ralat 2).
</details>

**5. Terangkan.** Kenapa bab ini memilih `sqlx::query` + `.bind()` dan bukan `query!`?

<details><summary>Jawapan</summary>

Supaya projek boleh dibina tanpa pangkalan data (pembaca, CI). Kedua-duanya selamat daripada SQL
injection kerana nilai dihantar berasingan. `query!` menambah semakan nama lajur dan jenis semasa compile,
dengan kos memerlukan `DATABASE_URL` atau cache `.sqlx/` (Ralat 4).
</details>

**6. Senario.** Selepas deploy, halaman memaparkan "Ralat dalaman. Sila cuba lagi." untuk semua
permintaan. Di mana anda mencari puncanya?

<details><summary>Jawapan</summary>

Dalam log pelayan: `AppError` merekodkan butiran (`tracing::error!`) sebelum memulangkan mesej umum.
Punca biasa: `DATABASE_URL` salah, pengguna DB tiada kebenaran, atau migrasi gagal semasa startup
([Deployment › Troubleshooting](deployment.md#bab-7-troubleshooting-production-)).
</details>

---

# 📌 Intipati

- CRUD HTML = GET untuk membaca, **POST** untuk mengubah (termasuk padam), dan **303** selepas setiap POST
  yang berjaya.
- Validasi memulangkan **semua** ralat dengan **input asal** (422).
- `sqlx::query` + `.bind()` = prepared statement; `query!` menambah semakan compile-time tetapi perlukan
  `DATABASE_URL` atau `.sqlx/`.
- `rows_affected()` dalam sqlx MySQL mengira baris sepadan (`found_rows = true`).
- Askama melakukan escape untuk **HTML**; jangan letak data pengguna dalam JavaScript sebaris.
- Ralat DB ke log; pengguna melihat mesej umum.
- Uji handler dengan `oneshot` dan SQLite dalam memori; jalankan juga terhadap MySQL sebelum produksi.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Prepared Statement](ps.md) | MySQLi → SQLx dengan lebih terperinci |
| [Askama](askama_guide.md) | Template, inheritance, filter |
| [Axum Guide](axum_guide.md) | Router, extractor, `oneshot` |
| [Web Security](web_security.md) | CSRF, XSS, CSP, kebenaran |
| [Session Management](session_management.md) | Log masuk sebelum CRUD |
| [Configuration Management](config_management.md) | `DATABASE_URL`, rahsia |
| [Deployment](deployment.md) | Migrasi dan pelayan produksi |

---

*Rust CRUD — berdasarkan tutorial PHPpot, ditulis semula dengan idiom Rust: SQLx + Axum + Askama + thiserror.*
