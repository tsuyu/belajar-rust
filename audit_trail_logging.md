# 🕵️ Audit Trail & Logging: Siapa Ubah Gaji Saya?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Axum Guide](axum_guide.md)
>
> 🎯 **Anda akan boleh:**
> - tulis log berstruktur dengan `tracing`, tanpa membocorkan argumen
> - ikat setiap baris log pada permintaannya dengan span dan ID
> - tulis audit di dalam transaksi yang sama dengan perubahan
> - lindungi jadual audit daripada aplikasi itu sendiri
>
> ➡️ **Seterusnya:** [Struktur Aplikasi](struktur_aplikasi.md) · 🔗 **Berkaitan:** [Web Security](web_security.md), [Debugging & Baca Error Compiler](debugging_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `tracing` dalam production (span, JSON, ID permintaan, fail log) dan bagi *audit trail* (reka bentuk, transaksi, perlindungan).
> Pengenalan `log` dan `tracing` → [Debugging](debugging_guide.md). Menyorok rahsia dengan `secrecy` → [Configuration](config_management.md). Unit systemd penuh → [Deployment](deployment.md). `sqlx` dan transaksi → [Prepared Statement](ps.md).
>
> Output daripada rustc 1.100.1, edition 2024, `tracing` 0.1, `tracing-subscriber` 0.3, `sqlx` 0.9. Setiap program dijalankan pada Windows 11 dan Ubuntu. Fakta MySQL diuji pada MySQL 8.4.5. Ralat pengkompil ialah petikan.

---

## 🎬 Senario: Siapa Ubah Gaji Saya?

Gaji seorang staf berubah daripada RM2,800 kepada RM9,900. Bahagian kewangan membuka jadual audit yang dibina tahun lepas. Setiap perubahan ada di situ. Kecuali yang ini.

```rust
use sqlx::{SqlitePool, sqlite::SqlitePoolOptions};

async fn audit(pool: &SqlitePool, oleh: &str, pelayar: &str) -> Result<(), sqlx::Error> {
    sqlx::query("INSERT INTO audit (oleh, pelayar) VALUES (?, ?)").bind(oleh).bind(pelayar).execute(pool).await?;
    Ok(())
}

async fn ubah_gaji(pool: &SqlitePool, oleh: &str, pelayar: &str, gaji: i64) -> Result<(), sqlx::Error> {
    sqlx::query("UPDATE staf SET gaji = ? WHERE id = 1").bind(gaji).execute(pool).await?;
    if let Err(e) = audit(pool, oleh, pelayar).await {
        println!("  ERROR audit gagal: {e}"); // "audit tidak patut mengganggu pengguna"
    }
    Ok(())
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = SqlitePoolOptions::new().connect("sqlite::memory:").await?;
    sqlx::raw_sql(
        "CREATE TABLE staf (id INTEGER PRIMARY KEY, gaji INTEGER);
         INSERT INTO staf VALUES (1, 2800);
         CREATE TABLE audit (oleh TEXT, pelayar TEXT CHECK (length(pelayar) <= 500));",
    )
    .execute(&pool)
    .await?;

    for (oleh, pelayar, gaji) in [("mei", "Firefox".to_string(), 2900), ("ali", "x".repeat(501), 9900)] {
        ubah_gaji(&pool, oleh, &pelayar, gaji).await?;
        let gaji: i64 = sqlx::query_scalar("SELECT gaji FROM staf").fetch_one(&pool).await?;
        let rekod: Vec<String> = sqlx::query_scalar("SELECT oleh FROM audit").fetch_all(&pool).await?;
        println!("gaji {gaji}, audit {rekod:?}");
    }
    Ok(())
}
```

```text
gaji 2900, audit ["mei"]
  ERROR audit gagal: error returned from database: (code: 275) CHECK constraint failed: length(pelayar) <= 500
gaji 9900, audit ["mei"]
```

`User-Agent` ialah teks yang dihantar oleh pelayar. Sesiapa boleh menulis apa-apa ke dalamnya. Ali menghantar 501 aksara, dan lajurnya hanya menerima 500.

Perubahan berjaya. Rekodnya gagal. Ralat itu pergi ke dalam log aplikasi, yang dibuang selepas 14 hari.

Dengan `VARCHAR(500)`, MySQL dalam mod ketat menolak baris itu juga: ralat 1406. Dan `User-Agent` hanya satu daripada banyak cara. Proses dimulakan semula pada saat yang salah pun sudah cukup.

> **Log** ialah catatan untuk pembangun. Sebahagiannya boleh hilang.
> **Audit** ialah bukti. Jika bukti gagal ditulis, **perbuatan itu tidak berlaku**.

> 🐘 **Dari PHP:** `error_log()` dan `INSERT INTO audit_log` di hujung skrip mempunyai masalah yang sama. Bezanya di sini ialah kemudahan Rust untuk "hantar ke latar belakang", yang menjadikannya lebih mudah untuk hilang.

## 🤔 Fikir Dulu

1. `#[instrument]` di atas `fn log_masuk(nama: &str, kata_laluan: &str)`. Apa yang muncul dalam log?
2. Anda lupa menetapkan `RUST_LOG` pada pelayan production. Log `info!` ke mana?
3. Pengguna biasa cuba mengubah gaji dan ditolak. Transaksi digulung balik. Patutkah rekod audit turut digulung balik?

<details>
<summary>💡 Jawapan</summary>

1. Kedua-dua argumen, termasuk kata laluan. [Bab 2](#bab-2-span-dan-id-permintaan-).
2. Tiada ke mana-mana, jika anda menggunakan `EnvFilter::from_default_env()`. Lalainya `error`. [Bab 1](#bab-1-log-asas-dengan-tracing-).
3. Tidak. Percubaan itulah yang anda mahu tahu. [Bab 6](#bab-6-audit-di-dalam-transaksi-).
</details>

## 🗺️ Visual: Dua Laluan

```text
                      permintaan: ubah gaji
                               │
             ┌─────────────────┴──────────────────┐
             ▼                                    ▼
   LOG  (untuk pembangun)               AUDIT  (untuk juruaudit)
   ─────────────────────                ────────────────────────
   info!(staf, ms, "siap")              BEGIN
             │                            UPDATE staf …
        penimbal                          INSERT INTO audit …   ◄── sama-sama
             │                          COMMIT                      berjaya, atau
   stdout → journald / Loki                                         sama-sama gagal
             │
   dibuang selepas 14 hari              disimpan ikut dasar organisasi
   hilang sedikit? tidak mengapa        hilang satu? itulah yang dicari
```

## 📌 Analogi: Kamera dan Buku Resit

| Kedai | Sistem |
|---|---|
| Kamera di siling | log: merakam semua, ditimpa setiap dua minggu |
| Buku resit bernombor | audit: satu bagi setiap jualan |
| "Tiada resit, tiada jualan" | audit dan perubahan dalam satu transaksi |
| Juruwang tidak boleh mengoyak muka surat | aplikasi tiada kebenaran `DELETE` |
| Menulis nombor kad pelanggan pada resit | menyimpan rahsia dalam log |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bagaimana menulis log yang boleh dicari? |
| 2 | Baris ini milik permintaan yang mana? |
| 3 | Apa yang tidak boleh masuk ke dalam log? |
| 4 | Ke mana log pergi, dan bila ia hilang? |
| 5 | Apa yang patut diaudit, dan dalam bentuk apa? |
| 6 | Bagaimana memastikan audit tidak hilang? |
| 7 | Bolehkah *middleware* melakukannya untuk saya? |
| 8 | Siapa yang mengawal pengawal? |
| 9 | Bagaimana jika ada sepuluh servis? |

---

# BAB 1: Log Asas dengan tracing ✍️

```bash
cargo add tracing
cargo add tracing-subscriber --features env-filter,json
```

```rust
use tracing::{debug, error, info, warn};
use tracing_subscriber::EnvFilter;

fn main() {
    // RUST_LOG jika ada dan sah. Jika tidak: info
    let tapis = EnvFilter::try_from_default_env().unwrap_or_else(|_| "info".into());
    tracing_subscriber::fmt().with_env_filter(tapis).with_ansi(false).without_time().with_target(false).init();

    let (staf, ms) = (1001, 7);
    info!(staf, ms, "gaji dikemas kini"); // medan, kemudian ayat yang tetap
    warn!(cuba_ke = 3, had = 5, "log masuk gagal");
    debug!("tidak kelihatan pada aras info");

    let ralat = std::io::Error::other("cakera penuh");
    error!(ralat = %ralat, "simpan gagal"); // % = Display, ? = Debug
}
```

```text
 INFO gaji dikemas kini staf=1001 ms=7
 WARN log masuk gagal cuba_ke=3 had=5
ERROR simpan gagal ralat=cakera penuh
```

(`without_time` hanya supaya output bab ini tidak berubah. Buang ia dalam projek sebenar.)

**Medan, bukan ayat.** `info!("staf {staf} siap dalam {ms} ms")` mudah dibaca oleh manusia. `info!(staf, ms, "siap")` boleh **dicari**: "semua dengan `ms > 500`".

> ⚠️ **`EnvFilter::from_default_env()` tanpa `RUST_LOG` bermaksud `error` sahaja.** Setiap `info!` dan `warn!` hilang tanpa sebarang tanda. Gunakan `try_from_default_env().unwrap_or_else(…)` seperti di atas.

### Aras yang mana?

| Aras | Soalan | Contoh |
|---|---|---|
| `error!` | Perlukah seseorang **bertindak**? | pangkalan data tidak dapat dihubungi |
| `warn!` | Pelik, tetapi sistem menanganinya | cuba semula kali ke-3; had kadar dicapai |
| `info!` | Peristiwa biasa yang anda akan cari nanti | pelayan bermula; import siap |
| `debug!` | Hanya semasa menyiasat | cache dijumpai |
| `trace!` | Setiap langkah | jarang diperlukan |

Kata laluan salah, atau token tamat tempoh, **bukan** `error!`. Pengguna melakukannya setiap hari. Jika `error!` berbunyi seratus kali sehari tanpa sebab, tiada siapa yang membukanya pada hari yang penting.

### JSON untuk mesin

```rust
use tracing::{field, info, info_span};

fn main() {
    tracing_subscriber::fmt().json().without_time().with_target(false).init();

    let span = info_span!("permintaan", id = "r-1", status = field::Empty);
    let _masuk = span.enter();
    span.record("status", 200); // medan yang nilainya baru diketahui
    info!(staf = 1001, ms = 7, "gaji dikemas kini");
}
```

```text
{"level":"INFO","fields":{"message":"gaji dikemas kini","staf":1001,"ms":7},"span":{"id":"r-1","status":200,"name":"permintaan"},"spans":[{"id":"r-1","status":200,"name":"permintaan"}]}
```

Satu baris, satu peristiwa. Ayat berada di `fields.message`. Medan yang diisi dengan `record` mesti diisytiharkan dahulu sebagai `field::Empty`.

---

# BAB 2: Span dan ID Permintaan 🧵

Seratus permintaan berjalan serentak, dan lognya bercampur. **Span** ialah konteks yang dilekatkan pada setiap baris di dalamnya.

### `#[instrument]` merekod semua argumen

```rust
use tracing::{info, instrument};

#[instrument]
fn cuai(nama: &str, kata_laluan: &str) -> bool {
    info!("semak");
    nama.len() == kata_laluan.len()
}

#[instrument(skip_all, fields(nama))]
fn separuh(nama: &str, kata_laluan: &str) -> bool {
    info!("semak");
    nama.len() == kata_laluan.len()
}

#[instrument(skip_all, fields(nama = nama))]
fn betul(nama: &str, kata_laluan: &str) -> bool {
    info!("semak");
    nama.len() == kata_laluan.len()
}

fn main() {
    tracing_subscriber::fmt().with_ansi(false).without_time().with_target(false).init();
    cuai("siti", "rahsia123");
    separuh("siti", "rahsia123");
    betul("siti", "rahsia123");
}
```

```text
 INFO cuai{nama="siti" kata_laluan="rahsia123"}: semak
 INFO separuh: semak
 INFO betul{nama="siti"}: semak
```

- **Baris 1: kata laluan dalam log**, pada setiap baris di dalam fungsi itu.
- **Baris 2: `fields(nama)` mengisytiharkan medan kosong.** Ia tidak mengambil argumen itu. Tulis `nama = nama`.
- **Baris 3:** jadikan `skip_all` tabiat, dan namakan apa yang anda mahu. Argumen baharu yang ditambah tahun depan tidak akan bocor.

`#[instrument]` tidak menulis "masuk" dan "keluar". Ia hanya memberi konteks. Fungsi tanpa peristiwa di dalamnya tidak menghasilkan apa-apa.

### Span dan `.await`

```rust
use std::time::Duration;
use tracing::{Instrument, info, info_span};

async fn kerja(n: u64) {
    info!("mula");
    tokio::time::sleep(Duration::from_millis(30 * n)).await;
    info!("tamat");
}

async fn salah(n: u64) {
    let span = info_span!("minta", n);
    let _masuk = span.enter(); // kekal "di dalam" semasa menunggu
    kerja(n).await;
}

async fn betul(n: u64) {
    kerja(n).instrument(info_span!("minta", n)).await;
}

#[tokio::main(flavor = "current_thread")]
async fn main() {
    tracing_subscriber::fmt().with_ansi(false).without_time().with_target(false).init();
    tokio::join!(salah(1), salah(2));
    println!("---");
    tokio::join!(betul(1), betul(2));
}
```

```text
 INFO minta{n=1}: mula
 INFO minta{n=1}:minta{n=2}: mula
 INFO minta{n=1}:minta{n=2}: tamat
 INFO minta{n=1}:minta{n=2}: tamat
---
 INFO minta{n=1}: mula
 INFO minta{n=2}: mula
 INFO minta{n=1}: tamat
 INFO minta{n=2}: tamat
```

Dalam bahagian pertama, `tamat` bagi permintaan 1 ditulis di bawah nama permintaan 2. Log yang salah nama lebih buruk daripada tiada log. Peraturan: **`.enter()` untuk kod biasa, `.instrument()` untuk `async`.** `#[instrument]` pada `async fn` sudah betul.

### ID bagi setiap permintaan

```rust
use axum::{Router, body::Body, extract::Request, http::HeaderValue, middleware, middleware::Next, response::Response, routing::get};
use tower::ServiceExt; // oneshot
use tracing::{Instrument, info, info_span};
use uuid::Uuid;

async fn id_permintaan(req: Request, next: Next) -> Response {
    // Terima ID daripada proksi hanya jika bentuknya munasabah
    let id = req
        .headers()
        .get("x-request-id")
        .and_then(|v| v.to_str().ok())
        .filter(|s| (1..=64).contains(&s.len()) && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-'))
        .map_or_else(|| Uuid::new_v4().to_string(), str::to_string);

    let span = info_span!("permintaan", %id, kaedah = %req.method(), laluan = req.uri().path());
    let mut balas = async {
        let balas = next.run(req).await;
        info!(status = balas.status().as_u16(), "siap");
        balas
    }
    .instrument(span)
    .await;
    if let Ok(nilai) = HeaderValue::from_str(&id) {
        balas.headers_mut().insert("x-request-id", nilai);
    }
    balas
}

async fn gaji() -> &'static str {
    info!("membaca gaji");
    "ok"
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt().with_ansi(false).without_time().with_target(false).init();
    let app = Router::new().route("/gaji", get(gaji)).layer(middleware::from_fn(id_permintaan));

    let minta = |id: &str| Request::get("/gaji?token=rahsia").header("x-request-id", id).body(Body::empty()).unwrap();
    app.clone().oneshot(minta("r-1")).await.unwrap();

    let balas = app.oneshot(minta("ID palsu; dengan ruang")).await.unwrap();
    println!("ID baharu: {} aksara", balas.headers()["x-request-id"].len());
}
```

```text
 INFO permintaan{id=r-1 kaedah=GET laluan="/gaji"}: membaca gaji
 INFO permintaan{id=r-1 kaedah=GET laluan="/gaji"}: siap status=200
 INFO permintaan{id=6fbc32e6-25df-40c6-8044-c441ec7671aa kaedah=GET laluan="/gaji"}: membaca gaji
 INFO permintaan{id=6fbc32e6-25df-40c6-8044-c441ec7671aa kaedah=GET laluan="/gaji"}: siap status=200
ID baharu: 36 aksara
```

(ID kedua rawak, jadi ID anda berbeza.) Handler tidak tahu tentang ID itu, tetapi barisnya membawanya. Pulangkan ID kepada pengguna pada halaman ralat: "Sebut kod ini kepada meja bantuan." Kemudian satu carian memberi keseluruhan cerita.

Perhatikan `uri().path()`, bukan `uri()`. *Query string* kerap membawa token.

---

# BAB 3: Apa yang Tidak Boleh Dilog 🤐

Log disalin ke pelayan lain, dibuka oleh ramai orang, dan masuk ke dalam sandaran. Anggap setiap baris akan dibaca oleh orang yang tidak sepatutnya.

| Jangan | Sebaliknya |
|---|---|
| kata laluan, walaupun yang salah | nama pengguna. Kata laluan yang "salah" biasanya salah ejaan satu huruf |
| token, cookie, header `Authorization` | id pengguna, atau id sesi yang disamarkan |
| badan permintaan penuh | medan yang anda pilih |
| nombor kad pengenalan, nombor kad | empat aksara akhir |
| `{:?}` bagi struct yang mengandungi rahsia | `SecretString`: [Configuration](config_management.md) |

### Menyamar tanpa panic

`&ic[..6]` panic jika teks itu terlalu pendek, atau jika ia memotong aksara. Dan enam digit pertama kad pengenalan ialah **tarikh lahir**.

```rust
fn samarkan(teks: &str) -> String {
    let n = teks.chars().count();
    if n < 8 {
        return "*".repeat(n); // terlalu pendek: empat aksara akhir ialah separuh rahsia
    }
    teks.chars().enumerate().map(|(i, c)| if i < n - 4 { '*' } else { c }).collect()
}

fn main() {
    for teks in ["900115035555", "4111 1111 1111 1234", "abc", ""] {
        println!("{teks:?} → {:?}", samarkan(teks));
    }
}
```

```text
"900115035555" → "********5555"
"4111 1111 1111 1234" → "***************1234"
"abc" → "***"
"" → ""
```

### Pengguna yang menulis log anda

```rust
use tracing::info;

fn main() {
    tracing_subscriber::fmt().with_ansi(false).without_time().with_target(false).init();
    let nama = "ali\n INFO log masuk berjaya nama=\"pentadbir\""; // daripada borang

    info!("cuba log masuk: {nama}");
    println!("---");
    info!(nama, "cuba log masuk");
}
```

```text
 INFO cuba log masuk: ali
 INFO log masuk berjaya nama="pentadbir"
---
 INFO cuba log masuk nama="ali\n INFO log masuk berjaya nama=\"pentadbir\""
```

Bahagian pertama mempunyai **dua** baris. Yang kedua tidak pernah berlaku. Medan `nama` ditulis dengan `\n` yang di-*escape*, jadi ia kekal satu baris. Tetapi `%nama` (Display) **tidak** meng-*escape*. Format JSON selamat dalam ketiga-tiga keadaan.

---

# BAB 4: Ke Mana Log Pergi 📦

**Tulis ke stdout.** systemd, Docker atau pembalut servis Windows menyimpan, memutar dan membuangnya. Aplikasi tidak perlu tahu.

### systemd / Docker Log

Unit penuh berada dalam [Deployment](deployment.md#bab-3-jalankan-sebagai-servis-). Yang berkaitan dengan log:

```ini
[Service]
SyslogIdentifier=api-staf
Environment=RUST_LOG=info
# Lebih daripada 1000 baris dalam 30 saat: selebihnya DIBUANG. Satu lagi sebab audit bukan log
LogRateLimitIntervalSec=30
LogRateLimitBurst=1000
```

```yaml
services:
  api-staf:
    environment: [RUST_LOG=info]
    logging:
      driver: json-file
      options: { max-size: "100m", max-file: "5" }   # tanpa ini, fail membesar tanpa had
```

Baca dengan `journalctl -u api-staf -o cat`, dan tapis JSON dengan `jq`.

### Jika mesti ke fail

```rust
use tracing::info;

fn sediakan_log() {
    let (penulis, _penjaga) = tracing_appender::non_blocking(tracing_appender::rolling::never("log", "app.log"));
    tracing_subscriber::fmt().with_writer(penulis).with_ansi(false).without_time().with_target(false).init();
    info!("log sedia");
} // _penjaga di-drop DI SINI, dan penulis latar belakang berhenti

fn main() -> std::io::Result<()> {
    sediakan_log();
    for i in 1..=5 {
        info!(i, "permintaan");
    }
    std::thread::sleep(std::time::Duration::from_millis(200));
    print!("{}", std::fs::read_to_string("log/app.log")?);
    std::fs::remove_dir_all("log")
}
```

```text
 INFO log sedia
```

Enam peristiwa. Satu dalam fail. Tiada ralat. Edisi lama bab ini mempunyai pepijat ini, betul-betul di atas komen yang berkata "PENTING: simpan _guard!".

**Pulangkan `WorkerGuard`**, dan simpan dalam `main`: `let _penjaga = sediakan_log();`. Jangan tulis `let _ = …`: ia men-*drop* serta-merta ([Drop](drop_lifecycle.md)).

Tiga perkara lain tentang `tracing-appender`:

- `rolling::daily` berputar pada tengah malam **UTC**, iaitu 8 pagi di Malaysia.
- Fail lama tidak dibuang. Gunakan `RollingFileAppender::builder().max_log_files(14)`.
- `non_blocking` membuang baris jika 128,000 baris sedang menunggu. Itu pilihan yang betul untuk log, dan pilihan yang salah untuk audit.

---
# BAB 5: Audit Trail — Reka Bentuk 🗄️

Satu rekod audit menjawab lima soalan: **siapa, buat apa, pada apa, bila, dan apa yang berubah**.

| Audit | Kenapa |
|---|---|
| log masuk, berjaya dan gagal; log keluar | akaun yang dicuri |
| tukar kata laluan, peranan, kebenaran | langkah pertama seorang penyerang |
| cipta, ubah, padam rekod penting | "siapa ubah gaji saya?" |
| **melihat** atau mengeksport data sensitif | membaca pun boleh menjadi pelanggaran |
| percubaan yang ditolak | seseorang sedang mencuba |

```sql
CREATE TABLE audit (
    id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    pada        TIMESTAMP(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    oleh_id     INT           NULL,          -- NULL: sistem, atau belum log masuk
    oleh_nama   VARCHAR(100)  NOT NULL,      -- salinan: akaun itu mungkin dipadam
    tindakan    VARCHAR(50)   NOT NULL,      -- 'UBAH_GAJI', bukan 'PUT'
    objek       VARCHAR(50)   NOT NULL,      -- 'staf'
    objek_id    VARCHAR(100)  NULL,
    lama        JSON          NULL,
    baharu      JSON          NULL,
    ip          VARCHAR(45)   NULL,          -- cukup untuk IPv6
    pelayar     VARCHAR(500)  NULL,          -- potong dalam Rust sebelum INSERT
    id_minta    VARCHAR(64)   NULL,          -- sama seperti dalam log
    INDEX (objek, objek_id, pada),
    INDEX (oleh_id, pada)
);
```

- **`TIMESTAMP`, bukan `DATETIME`.** Kod Rust dan PHP yang menulis ke jadual yang sama akan berbeza lapan jam dengan `DATETIME`: [Prepared Statement](ps.md#bab-6-dua-bahasa-satu-pangkalan-data-).
- **`tindakan` ialah `VARCHAR`, bukan `ENUM`.** Tindakan baharu dengan `ENUM` memerlukan `ALTER TABLE`, dan jika anda terlupa, rekodnya ditolak.
- **Simpan hanya medan yang berubah.** Jangan masukkan hash kata laluan dalam `lama` dan `baharu`. Jadual audit pun mengandungi data peribadi, jadi hadkan siapa yang boleh membacanya.

> ⚠️ **Nama varian bukan nama dalam pangkalan data.** Edisi lama menulis `format!("{:?}", tindakan).to_uppercase()`. `LoginBerjaya` menjadi `LOGINBERJAYA`, tetapi `ENUM` mengandungi `LOGIN_BERJAYA`. MySQL menolak setiap rekod log masuk (ralat 1265), dan kod itu hanya menulis `error!`. Tulis nama itu dengan `match`, dan uji setiap varian.

Berapa lama disimpan ialah keputusan organisasi, bukan pembangun. Tanya sebelum menulis skrip pembersihan.

---

# BAB 6: Audit di Dalam Transaksi 🔗

```rust
use sqlx::{SqliteConnection, SqlitePool, sqlite::SqlitePoolOptions};

async fn audit(db: &mut SqliteConnection, oleh: &str, lama: i64, baharu: i64) -> Result<(), sqlx::Error> {
    sqlx::query("INSERT INTO audit (oleh, lama, baharu) VALUES (?, ?, ?)")
        .bind(oleh)
        .bind(lama)
        .bind(baharu)
        .execute(db)
        .await?;
    Ok(())
}

async fn ubah_gaji(pool: &SqlitePool, oleh: &str, baharu: i64) -> Result<(), sqlx::Error> {
    let mut tx = pool.begin().await?;
    let lama: i64 = sqlx::query_scalar("SELECT gaji FROM staf WHERE id = 1").fetch_one(&mut *tx).await?;
    sqlx::query("UPDATE staf SET gaji = ? WHERE id = 1").bind(baharu).execute(&mut *tx).await?;
    audit(&mut tx, oleh, lama, baharu).await?; // `?`: tiada rekod, tiada perubahan
    tx.commit().await
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = SqlitePoolOptions::new().connect("sqlite::memory:").await?;
    sqlx::raw_sql(
        "CREATE TABLE staf (id INTEGER PRIMARY KEY, gaji INTEGER);
         INSERT INTO staf VALUES (1, 2800);
         CREATE TABLE audit (oleh TEXT CHECK (length(oleh) <= 20), lama INTEGER, baharu INTEGER);",
    )
    .execute(&pool)
    .await?;

    for (oleh, baharu) in [("mei", 2900), ("nama yang terlalu panjang", 9900)] {
        let hasil = ubah_gaji(&pool, oleh, baharu).await;
        let gaji: i64 = sqlx::query_scalar("SELECT gaji FROM staf").fetch_one(&pool).await?;
        let rekod: i64 = sqlx::query_scalar("SELECT COUNT(*) FROM audit").fetch_one(&pool).await?;
        println!("berjaya: {}, gaji {gaji}, rekod {rekod}", hasil.is_ok());
    }
    Ok(())
}
```

```text
berjaya: true, gaji 2900, rekod 1
berjaya: false, gaji 2900, rekod 1
```

`audit` menerima `&mut SqliteConnection`, **bukan** `&SqlitePool`. Itu yang membolehkannya menyertai transaksi pemanggil. Fungsi yang menerima kolam mengambil sambungan lain, dan sambungan lain ialah transaksi lain.

### Empat cara yang kelihatan baik

| Cara | Apabila aplikasi mati di tengah | Apabila `INSERT` audit gagal |
|---|---|---|
| `tokio::spawn(audit(…))` | perubahan ada, rekod tiada | sama, dan tiada siapa tahu |
| saluran `mpsc` ke penulis latar belakang | semua yang masih dalam saluran hilang | sama |
| `audit(pool).await` selepas `commit` | perubahan ada, rekod tiada | sama |
| **`audit(&mut tx).await?` sebelum `commit`** | kedua-duanya tiada | kedua-duanya tiada |

"Audit mesti *non-blocking* supaya permintaan tidak lambat" ialah nasihat biasa, dan edisi lama bab ini mengulanginya. Kosnya satu `INSERT` di dalam transaksi yang memang sudah terbuka. Jika rekod perlu dihantar ke sistem **lain**, tulis dahulu ke dalam jadual ini, kemudian biar satu tugas latar belakang membacanya dan menghantarnya. Corak itu bernama *outbox*.

### Nilai lama mesti dibaca dengan kunci

Dalam MySQL, `SELECT` biasa di dalam transaksi tidak mengunci baris. Dua orang mengubah gaji yang sama serentak:

| `SELECT gaji …` | Rekod pertama | Rekod kedua |
|---|---|---|
| tanpa kunci | 450000 → 460000 | **450000** → 470000 |
| `… FOR UPDATE` | 450000 → 460000 | 460000 → 470000 |

(Diuji pada MySQL 8.4.5.) Rantaian tanpa kunci mempunyai lubang: tiada siapa kelihatan menukar 460000. Tambah `FOR UPDATE` pada `SELECT` nilai lama. SQLite tidak mempunyainya; ia hanya membenarkan satu penulis pada satu masa.

### Yang ditolak ditulis di luar

Percubaan yang ditolak tidak mengubah apa-apa, jadi tiada transaksi untuk disertai. Tulis rekodnya **sendiri**, terus ke sambungan biasa. Jika ia berada di dalam transaksi yang digulung balik, percubaan itu turut hilang. Log masuk yang gagal juga begitu.

---

# BAB 7: Kenapa Bukan Middleware Sahaja 🚪

Satu middleware yang merekod setiap `POST`, `PUT` dan `DELETE` menarik: sekali tulis, semua laluan dilindungi. Tetapi middleware hanya nampak HTTP:

| Middleware tahu | Juruaudit bertanya |
|---|---|
| `PUT /api/staf/7` → 200 | gaji berubah **daripada berapa kepada berapa**? |
| `POST /api/kelulusan` | meluluskan, atau menolak? |
| 401 | kata laluan salah, atau sekadar sesi tamat tempoh? |
| laluan HTTP sahaja | import CSV pada pukul 2 pagi, yang tiada HTTP langsung? |

Dan apabila middleware menerima respons, transaksi sudah `COMMIT`. Ia terlambat untuk menggagalkan apa-apa.

Gunakan middleware untuk **log akses** (Bab 2), dan panggil `audit` dalam fungsi yang mengubah data. Middleware masih berguna untuk satu perkara: mengumpul siapa, IP dan ID permintaan ke dalam satu struct yang diberi kepada fungsi itu.

### IP yang dipalsukan

`X-Forwarded-For` ialah header biasa. Sesiapa boleh menghantar `X-Forwarded-For: 10.0.0.1`, dan rekod anda akan menuduh orang lain.

- Aplikasi yang terus menghadap internet: gunakan alamat sambungan (`ConnectInfo<SocketAddr>`), dan abaikan header itu.
- Di belakang proksi anda: percaya hanya nilai yang **ditambah oleh proksi itu**, iaitu yang paling **kanan**. Yang di kiri datang daripada pelanggan. Pastikan pelanggan tidak boleh memintas proksi.

---

# BAB 8: Rekod yang Tidak Boleh Diubah 🔒

Penyerang yang menguasai aplikasi mempunyai kuasa pengguna pangkalan data aplikasi itu. Jadi kurangkan kuasa itu:

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON portal.staf  TO 'aplikasi'@'localhost';
GRANT SELECT, INSERT                 ON portal.audit TO 'aplikasi'@'localhost';
```

Sebagai `aplikasi`, kami mencuba:

| Perintah | Jawapan MySQL |
|---|---|
| `INSERT INTO audit …` | berjaya |
| `UPDATE audit …` | `ERROR 1142: UPDATE command denied` |
| `DELETE FROM audit` | `ERROR 1142: DELETE command denied` |
| `TRUNCATE audit` | `ERROR 1142: DROP command denied` |

Ini hanya berfungsi jika kebenaran diberi **bagi setiap jadual**. `GRANT ALL ON portal.*` memberi semuanya semula. Migrasi memerlukan pengguna yang berasingan.

Ia tidak menghalang pentadbir pangkalan data. Untuk itu, salin rekod ke mesin lain yang ditadbir oleh orang lain, dengan kerap. Untuk **mengesan** perubahan, setiap rekod boleh menyimpan hash rekod sebelumnya (Cabaran 5).

### Siapa yang melihat?

Audit yang tidak pernah dibaca hanya berguna selepas kejadian. Dua pertanyaan yang patut berjalan setiap hari:

```sql
-- Satu akaun, banyak kegagalan
SELECT oleh_nama, COUNT(*) AS kali FROM audit
WHERE tindakan = 'LOG_MASUK_GAGAL' AND pada > NOW() - INTERVAL 1 HOUR
GROUP BY oleh_nama HAVING kali >= 10;

-- Perubahan antara 11 malam dan 6 pagi di Malaysia. Sambungan sqlx membaca TIMESTAMP sebagai UTC
SELECT * FROM audit WHERE tindakan = 'UBAH_GAJI' AND HOUR(pada) BETWEEN 15 AND 21;
```

Menyekat percubaan bertalu-talu ialah kerja lain: [Web Security](web_security.md).

---

# BAB 9: Distributed Tracing 🌐

Satu permintaan melalui lima servis. ID permintaan dalam Bab 2, yang dihantar terus dalam header kepada servis seterusnya, sudah menjawab "baris mana yang berkaitan". Mulakan di situ.

OpenTelemetry menjawab soalan seterusnya: **di mana masa dihabiskan?** Ia menghantar span anda kepada Jaeger, Tempo atau pengumpul lain. Pakejnya bergerak bersama; versi yang bercampur tidak mengkompil:

```toml
opentelemetry = "0.33"
opentelemetry_sdk = "0.33"
opentelemetry-otlp = { version = "0.33", features = ["grpc-tonic"] }
tracing-opentelemetry = "0.34"
```

```rust,ignore
use opentelemetry::trace::TracerProvider as _;
use opentelemetry_otlp::WithExportConfig;
use opentelemetry_sdk::{Resource, trace::SdkTracerProvider};
use tracing_subscriber::{EnvFilter, layer::SubscriberExt, util::SubscriberInitExt};

fn sediakan(servis: &'static str, alamat: &str) -> Result<SdkTracerProvider, Box<dyn std::error::Error>> {
    let pengeksport = opentelemetry_otlp::SpanExporter::builder().with_tonic().with_endpoint(alamat).build()?;
    let pembekal = SdkTracerProvider::builder()
        .with_batch_exporter(pengeksport)
        .with_resource(Resource::builder().with_service_name(servis).build())
        .build();
    tracing_subscriber::registry()
        .with(EnvFilter::try_from_default_env().unwrap_or_else(|_| "info".into()))
        .with(tracing_subscriber::fmt::layer())
        .with(tracing_opentelemetry::layer().with_tracer(pembekal.tracer(servis)))
        .init();
    Ok(pembekal)
}
```

Fungsi ini mengkompil dengan versi di atas. Kami tidak mengujinya dengan pengumpul sebenar. Tanpa pengumpul, log biasa terus berfungsi, tetapi `shutdown()` menunggu lima saat sebelum memulangkan `Err`.

Simpan `SdkTracerProvider` itu dan panggil `shutdown()` sebelum `main` tamat, atas sebab yang sama seperti `WorkerGuard`.

---

# 🔬 Di Bawah Tabir: Dari `info!` ke Skrin

1. **`info!` memeriksa aras dahulu.** Jika aras itu dimatikan, medannya tidak dinilai. `debug!(data = ?besar)` hampir percuma dalam production.
2. **Peristiwa pergi kepada *subscriber*.** Tanpa `.init()`, tiada subscriber, dan tiada log. Tiada ralat juga.
3. **`span.enter()` menukar pemboleh ubah bagi setiap *thread*.** `.await` boleh memberi *thread* itu kepada kerja lain, dan ia mewarisi span anda. `.instrument()` masuk dan keluar pada setiap *poll*.
4. **`log` turut ditangkap.** `tracing-subscriber` memasang jambatan daripada crate `log` semasa `.init()`, jadi crate lama muncul dalam log yang sama. Memanggil `LogTracer::init()` sekali lagi memulangkan `Err`.
5. **`&mut tx` menjadi `&mut SqliteConnection`** melalui `DerefMut`. Sebab itu `audit(&mut tx, …)` mengkompil, dan sebab itu `execute` memerlukan `&mut *tx`.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: E0277, `#[instrument]` pada jenis tanpa `Debug`

```rust,compile_fail,E0277
use tracing::instrument;

struct Borang {
    kata_laluan: String,
}

#[instrument]
fn log_masuk(borang: &Borang) -> bool {
    borang.kata_laluan == "betul"
}

fn main() {
    log_masuk(&Borang { kata_laluan: String::new() });
}
```

```text
error[E0277]: `Borang` doesn't implement `Debug`
   --> src\main.rs:7:1
    |
  7 | #[instrument]
    | ^^^^^^^^^^^^^ the trait `Debug` is not implemented for `Borang`
    = note: this error originates in the attribute macro `instrument` (in Nightly builds, run with -Z macro-backtrace for more info)
help: consider annotating `Borang` with `#[derive(Debug)]`
    |
  3 + #[derive(Debug)]
```

**Betulkan:** `#[instrument(skip_all)]`. Pengkompil mencadangkan `#[derive(Debug)]`. Kali ini, cadangan itu akan menulis kata laluan ke dalam log.

## Ralat 2: E0308, audit yang meminta kolam

```rust,compile_fail,E0308
use sqlx::SqlitePool;

async fn audit(pool: &SqlitePool, oleh: &str) -> Result<(), sqlx::Error> {
    sqlx::query("INSERT INTO audit (oleh) VALUES (?)").bind(oleh).execute(pool).await?;
    Ok(())
}

async fn ubah(pool: &SqlitePool) -> Result<(), sqlx::Error> {
    let mut tx = pool.begin().await?;
    sqlx::query("UPDATE staf SET gaji = 1").execute(&mut *tx).await?;
    audit(&mut tx, "mei").await?;
    tx.commit().await
}

fn main() {
    let _ = ubah;
}
```

```text
error[E0308]: mismatched types
  --> src\main.rs:11:11
   |
11 |     audit(&mut tx, "mei").await?;
   |     ----- ^^^^^^^ expected `&Pool<Sqlite>`, found `&mut Transaction<'_, Sqlite>`
   |     |
   |     arguments to this function are incorrect
```

**Betulkan:** tukar `audit` supaya menerima `&mut SqliteConnection`. Menukar panggilan kepada `audit(pool, …)` akan mengkompil, dan membuka semula lubang dalam senario.

## Ralat 3: E0382, `tx` digunakan selepas `commit`

```rust,compile_fail,E0382
use sqlx::{SqliteConnection, SqlitePool};

async fn audit(db: &mut SqliteConnection) -> Result<(), sqlx::Error> {
    sqlx::query("INSERT INTO audit (oleh) VALUES ('mei')").execute(db).await?;
    Ok(())
}

async fn ubah(pool: &SqlitePool) -> Result<(), sqlx::Error> {
    let mut tx = pool.begin().await?;
    sqlx::query("UPDATE staf SET gaji = 1").execute(&mut *tx).await?;
    tx.commit().await?;
    audit(&mut tx).await
}

fn main() {
    let _ = ubah;
}
```

```text
error[E0382]: borrow of moved value: `tx`
   --> src\main.rs:12:11
    |
  9 |     let mut tx = pool.begin().await?;
    |         ------ move occurs because `tx` has type `Transaction<'_, Sqlite>`, which does not implement the `Copy` trait
 10 |     sqlx::query("UPDATE staf SET gaji = 1").execute(&mut *tx).await?;
 11 |     tx.commit().await?;
    |        -------- `tx` moved due to this method call
 12 |     audit(&mut tx).await
    |           ^^^^^^^ value borrowed here after move
```

`commit(self)` mengambil transaksi itu. Pengkompil menghalang anda daripada menulis audit terlalu lewat. **Betulkan:** `audit` dahulu, `commit` terakhir.

## Ralat 4: panic, `init` dua kali

```text
Unable to install global subscriber: SetGlobalDefaultError("a global default trace dispatcher has already been set")
```

Biasa dalam ujian: setiap `#[test]` memanggil `.init()`. **Betulkan:** `.try_init().ok()`, atau `tracing::subscriber::with_default` untuk satu blok sahaja, seperti dalam makmal.

## Ralat 5: log yang tidak kelihatan

Tiada mesej. Semak mengikut turutan: adakah `.init()` dipanggil **sebelum** peristiwa itu? Adakah `RUST_LOG` ditetapkan **untuk servis itu**, bukan untuk terminal anda? Adakah `WorkerGuard` masih hidup? Adakah nama crate dalam `RUST_LOG=api_staf=debug` menggunakan `_`, bukan `-`?

---

# ❓ Apa Jadi Kalau…?

**…jadual audit penuh atau rosak?** Semua perubahan gagal. Itu disengajakan, dan itu bermakna jadual audit memerlukan pemantauan ruang cakera seperti jadual lain. Jika satu tindakan **mesti** berjalan walaupun tanpa rekod, itu keputusan perniagaan yang bertulis, bukan `if let Err`.

**…saya menulis audit dengan *trigger* pangkalan data?** Ia menangkap perubahan dari mana-mana, termasuk `UPDATE` manual. Tetapi ia hanya melihat pengguna `aplikasi`, bukan "Mei". Ada organisasi yang menggunakan kedua-duanya.

**…pengguna meminta datanya dipadam, tetapi audit menyebut namanya?** Dua kewajipan bertembung. Simpan id dan bukan butiran peribadi di dalam `lama`/`baharu`, dan tanya pegawai perlindungan data anda.

**…saya mahu log kata laluan "hanya semasa debug"?** Baris itu akan sampai ke production. Selalu begitu.

---

# 🏗️ Makmal: Siapa Ubah Gaji

Dua fungsi: `ubah_gaji` dan `log_masuk`. Kod permulaan ialah kod yang biasa ditemui dalam projek sebenar.

## Kod Permulaan

`cargo new siapa-ubah`, `cargo add sqlx --features sqlite,runtime-tokio`, `cargo add tokio --features full`, `cargo add tracing tracing-subscriber`, kemudian `src/main.rs`:

```rust
use sqlx::{Row, SqliteConnection, SqlitePool, sqlite::SqlitePoolOptions};

#[derive(Debug, PartialEq)]
enum Ralat {
    TidakDibenarkan,
    TiadaStaf,
    Db(String),
}

impl From<sqlx::Error> for Ralat {
    fn from(e: sqlx::Error) -> Self {
        Ralat::Db(e.to_string())
    }
}

/// Siapa yang meminta, dan dari mana.
#[derive(Clone, Copy)]
struct Pelaku<'a> {
    nama: &'a str,
    pentadbir: bool,
    pelayar: &'a str, // User-Agent: teks daripada penyerang
}

/// Tulis satu rekod audit. Lajur `pelayar` menerima paling banyak 40 aksara.
async fn audit(
    db: &mut SqliteConnection,
    p: Pelaku<'_>,
    tindakan: &str,
    staf: i64,
    lama: Option<i64>,
    baharu: Option<i64>,
) -> Result<(), Ralat> {
    sqlx::query("INSERT INTO audit (oleh, tindakan, staf, lama, baharu, pelayar) VALUES (?, ?, ?, ?, ?, ?)")
        .bind(p.nama)
        .bind(tindakan)
        .bind(staf)
        .bind(lama)
        .bind(baharu)
        .bind(p.pelayar)
        .execute(db)
        .await?;
    Ok(())
}

async fn ubah_gaji(pool: &SqlitePool, p: Pelaku<'_>, staf: i64, baharu: i64) -> Result<(), Ralat> {
    if !p.pentadbir {
        return Err(Ralat::TidakDibenarkan);
    }
    sqlx::query("UPDATE staf SET gaji_sen = ? WHERE id = ?").bind(baharu).bind(staf).execute(pool).await?;

    let mut db = pool.acquire().await?;
    if let Err(e) = audit(&mut db, p, "UBAH_GAJI", staf, None, Some(baharu)).await {
        tracing::error!(?e, "audit gagal"); // jangan ganggu pengguna
    }
    Ok(())
}

#[tracing::instrument]
fn log_masuk(nama: &str, kata_laluan: &str) -> bool {
    tracing::info!("cuba log masuk: {nama}");
    kata_laluan == "betul"
}

/// Jalankan `f`, dan pulangkan semua yang ditulisnya ke dalam log.
fn tangkap(f: impl FnOnce()) -> String {
    #[derive(Clone, Default)]
    struct Penampan(std::sync::Arc<std::sync::Mutex<Vec<u8>>>);
    impl std::io::Write for Penampan {
        fn write(&mut self, b: &[u8]) -> std::io::Result<usize> {
            self.0.lock().unwrap().extend(b);
            Ok(b.len())
        }
        fn flush(&mut self) -> std::io::Result<()> {
            Ok(())
        }
    }
    let penampan = Penampan::default();
    let klon = penampan.clone();
    let pelanggan = tracing_subscriber::fmt().with_ansi(false).with_writer(move || klon.clone()).finish();
    tracing::subscriber::with_default(pelanggan, f);
    String::from_utf8(penampan.0.lock().unwrap().clone()).unwrap()
}

/// Setiap rekod audit: "oleh tindakan staf lama>baharu".
async fn rekod(pool: &SqlitePool) -> Vec<String> {
    let baris = sqlx::query("SELECT oleh, tindakan, staf, lama, baharu FROM audit ORDER BY id").fetch_all(pool).await;
    let nilai = |r: &sqlx::sqlite::SqliteRow, l: &str| r.get::<Option<i64>, _>(l).map_or("-".into(), |n| n.to_string());
    let satu = |r: &sqlx::sqlite::SqliteRow| {
        let (oleh, tindakan): (String, String) = (r.get("oleh"), r.get("tindakan"));
        format!("{oleh} {tindakan} {} {}>{}", nilai(r, "staf"), nilai(r, "lama"), nilai(r, "baharu"))
    };
    baris.unwrap().iter().map(satu).collect()
}

async fn gaji(pool: &SqlitePool, staf: i64) -> i64 {
    sqlx::query_scalar("SELECT gaji_sen FROM staf WHERE id = ?").bind(staf).fetch_one(pool).await.unwrap()
}

async fn sql(pool: &SqlitePool, skrip: &'static str) {
    sqlx::raw_sql(skrip).execute(pool).await.unwrap();
}

#[tokio::main]
async fn main() {
    let pool = &SqlitePoolOptions::new().connect("sqlite::memory:").await.unwrap();
    sql(
        pool,
        "CREATE TABLE staf (id INTEGER PRIMARY KEY, gaji_sen INTEGER NOT NULL);
         INSERT INTO staf VALUES (1, 450000), (2, 280000);
         CREATE TABLE audit (
             id INTEGER PRIMARY KEY, oleh TEXT NOT NULL, tindakan TEXT NOT NULL, staf INTEGER NOT NULL,
             lama INTEGER, baharu INTEGER, pelayar TEXT NOT NULL CHECK (length(pelayar) <= 40)
         );",
    )
    .await;
    let mei = Pelaku { nama: "mei", pentadbir: true, pelayar: "Firefox" };
    let ali = Pelaku { nama: "ali", pentadbir: false, pelayar: "curl" };
    let panjang = "é".repeat(500);

    let biasa = ubah_gaji(pool, mei, 1, 460000).await;
    let selepas_biasa = rekod(pool).await;

    let sorok = ubah_gaji(pool, Pelaku { pelayar: &panjang, ..mei }, 2, 990000).await;
    let (gaji_sorok, selepas_sorok) = (gaji(pool, 2).await, rekod(pool).await);

    let ditolak = ubah_gaji(pool, ali, 1, 1).await;
    let (gaji_ditolak, selepas_ditolak) = (gaji(pool, 1).await, rekod(pool).await);

    let sama = ubah_gaji(pool, mei, 1, 460000).await;
    let tiada = ubah_gaji(pool, mei, 99, 1).await;
    let selepas_kosong = rekod(pool).await;

    sql(pool, "ALTER TABLE audit RENAME TO audit_rosak").await;
    let rosak = ubah_gaji(pool, mei, 1, 777).await;
    let gaji_rosak = gaji(pool, 1).await;

    let log = tangkap(|| {
        log_masuk("siti", "rahsia123");
        log_masuk("ali\n INFO log masuk berjaya: admin", "x");
    });

    let akhir = |r: &[String], n: usize, mahu: &str| r.len() == n && r.last().is_some_and(|x| x == mahu);
    let semakan = [
        ("nilai lama dan baharu", biasa.is_ok() && akhir(&selepas_biasa, 1, "mei UBAH_GAJI 1 450000>460000")),
        (
            "pelayar panjang tidak menyembunyikan rekod",
            sorok.is_ok() && gaji_sorok == 990000 && selepas_sorok.len() == selepas_biasa.len() + 1,
        ),
        (
            "percubaan yang ditolak direkod",
            ditolak == Err(Ralat::TidakDibenarkan)
                && gaji_ditolak == 460000
                && selepas_ditolak.last().is_some_and(|r| r == "ali DITOLAK 1 ->-"),
        ),
        (
            "tiada perubahan, tiada rekod",
            sama.is_ok() && tiada == Err(Ralat::TiadaStaf) && selepas_kosong == selepas_ditolak,
        ),
        ("audit rosak: gaji tidak berubah", matches!(rosak, Err(Ralat::Db(_))) && gaji_rosak == 460000),
        (
            "log: ada nama, tiada kata laluan, satu baris satu peristiwa",
            log.contains("siti") && !log.contains("rahsia123") && log.lines().count() == 2,
        ),
    ];
    for (nama, ok) in semakan {
        println!("[{}] {nama}", if ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
}
```

```text
[ ] nilai lama dan baharu
[ ] pelayar panjang tidak menyembunyikan rekod
[ ] percubaan yang ditolak direkod
[ ] tiada perubahan, tiada rekod
[ ] audit rosak: gaji tidak berubah
[ ] log: ada nama, tiada kata laluan, satu baris satu peristiwa
0/6 lulus
```

## Tugasan

Ubah `audit`, `ubah_gaji` dan `log_masuk`. Jangan ubah tandatangan atau pemeriksa.

1. Rekod mengandungi nilai lama dan baharu.
2. `pelayar` yang panjang dipotong. Rekod tetap ditulis.
3. Percubaan yang ditolak: rekod `DITOLAK`, tanpa nilai.
4. Gaji yang sama, atau staf yang tiada: tiada rekod. Staf yang tiada: `Err(TiadaStaf)`.
5. Jika audit gagal, gaji tidak berubah.
6. Log mempunyai nama tetapi bukan kata laluan, dan satu panggilan memberi tepat satu baris.

<details>
<summary>💡 Petunjuk 1: memotong teks</summary>

`&p.pelayar[..40]` panic di tengah `é`. `chars().take(40).collect::<String>()` mengira aksara, seperti `length()` dalam SQLite dan `VARCHAR(n)` dalam MySQL.
</details>

<details>
<summary>💡 Petunjuk 2: turutan dalam transaksi</summary>

`begin` → `SELECT` nilai lama → `UPDATE` → `audit(&mut tx, …).await?` → `commit`.
</details>

<details>
<summary>💡 Petunjuk 3: log</summary>

`skip_all`, kemudian `fields(nama = nama)`. Ayat dalam `info!` tetap, tanpa `{nama}`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan ketiga-tiga fungsi:

```rust,ignore
/// Tulis satu rekod audit. Lajur `pelayar` menerima paling banyak 40 aksara.
async fn audit(
    db: &mut SqliteConnection,
    p: Pelaku<'_>,
    tindakan: &str,
    staf: i64,
    lama: Option<i64>,
    baharu: Option<i64>,
) -> Result<(), Ralat> {
    sqlx::query("INSERT INTO audit (oleh, tindakan, staf, lama, baharu, pelayar) VALUES (?, ?, ?, ?, ?, ?)")
        .bind(p.nama)
        .bind(tindakan)
        .bind(staf)
        .bind(lama)
        .bind(baharu)
        .bind(p.pelayar.chars().take(40).collect::<String>())
        .execute(db)
        .await?;
    Ok(())
}

async fn ubah_gaji(pool: &SqlitePool, p: Pelaku<'_>, staf: i64, baharu: i64) -> Result<(), Ralat> {
    if !p.pentadbir {
        // Tiada perubahan untuk digulung balik, jadi rekod ini berdiri sendiri
        let mut db = pool.acquire().await?;
        audit(&mut db, p, "DITOLAK", staf, None, None).await?;
        return Err(Ralat::TidakDibenarkan);
    }

    let mut tx = pool.begin().await?;
    let lama: i64 = sqlx::query_scalar("SELECT gaji_sen FROM staf WHERE id = ?")
        .bind(staf)
        .fetch_optional(&mut *tx)
        .await?
        .ok_or(Ralat::TiadaStaf)?;
    if lama != baharu {
        sqlx::query("UPDATE staf SET gaji_sen = ? WHERE id = ?").bind(baharu).bind(staf).execute(&mut *tx).await?;
        audit(&mut tx, p, "UBAH_GAJI", staf, Some(lama), Some(baharu)).await?; // gagal? semuanya gagal
    }
    tx.commit().await?;
    Ok(())
}

#[tracing::instrument(skip_all, fields(nama = nama))]
fn log_masuk(nama: &str, kata_laluan: &str) -> bool {
    tracing::info!("cuba log masuk");
    kata_laluan == "betul"
}
```

```text
[x] nilai lama dan baharu
[x] pelayar panjang tidak menyembunyikan rekod
[x] percubaan yang ditolak direkod
[x] tiada perubahan, tiada rekod
[x] audit rosak: gaji tidak berubah
[x] log: ada nama, tiada kata laluan, satu baris satu peristiwa
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **`let _ = audit(&mut tx, …).await;` lulus lima daripada enam.** Hanya ujian yang **merosakkan** jadual audit menemuinya. Uji kegagalan dengan sengaja.
- **`tokio::spawn` pun lulus lima daripada enam** dalam larian kami. Pada komputer yang sihat ia nampak sempurna.
- **Meletakkan `DITOLAK` di dalam transaksi menghilangkannya.** Soalannya sentiasa: jika ini digulung balik, adakah rekod ini masih benar?
- `fields(nama = %nama)` hampir sama, dan gagal tugasan 6.

## 🏆 Cabaran

1. Tambah `id_minta` pada `Pelaku`, dan letakkan ia dalam rekod dan dalam log.
2. Tukar `lama` dan `baharu` kepada JSON, dan simpan hanya medan yang berubah daripada sebuah struct dengan lima medan.
3. Tulis `sejarah(pool, staf)` yang memulangkan ayat: "mei menukar 4500.00 kepada 4600.00 pada …".
4. Tambah *trigger* SQLite yang menolak `UPDATE` dan `DELETE` pada `audit` dengan `RAISE(ABORT, …)`.
5. Tambah lajur `hash`: SHA-256 bagi rekod ini dan `hash` sebelumnya. Tulis `semak_rantai` yang mencari rekod pertama yang diubah.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Tambah medan pada `Pelaku`, lajur `id_minta TEXT NOT NULL` dalam `CREATE TABLE audit`, dan `id_minta` pada `INSERT` dalam `audit` (satu lagi `?`, dan `.bind(p.id_minta)`):

```rust,ignore
#[derive(Clone, Copy)]
struct Pelaku<'a> {
    nama: &'a str,
    pentadbir: bool,
    pelayar: &'a str,
    id_minta: &'a str, // sudah disemak oleh middleware
}
```

Untuk log, letakkan ia pada span, bukan pada setiap `info!`:

```rust,ignore
#[tracing::instrument(skip_all, fields(id_minta = p.id_minta, staf = staf))]
async fn ubah_gaji(pool: &SqlitePool, p: Pelaku<'_>, staf: i64, baharu: i64) -> Result<(), Ralat> {
```

Dengan satu `tracing::info!("gaji diubah")` selepas `commit`:

```text
 INFO ubah_gaji{id_minta="r-1" staf=1}: gaji diubah
```

Dalam pemeriksa, `mei` dan `ali` memerlukan medan baharu itu. ID datang daripada middleware dalam [Bab 2](#id-bagi-setiap-permintaan), yang juga menghadkan bentuk dan panjangnya. Import malam tiada permintaan HTTP: jana satu ID bagi setiap larian.

Dengan ID yang sama di kedua-dua tempat, satu rekod audit yang pelik membawa anda terus ke semua baris log bagi permintaan itu.

</details>

<details><summary>Jawapan 2</summary>

`cargo add serde --features derive`, `cargo add serde_json`. Bahagian yang penting ialah satu fungsi:

```rust
use serde::Serialize;
use serde_json::{Map, Value, json};

#[derive(Clone, Serialize)]
struct Staf {
    nama: String,
    emel: String,
    jawatan: String,
    gaji_sen: i64,
    aktif: bool,
}

/// (lama, baharu), hanya medan yang berubah. `None` jika tiada.
fn beza(lama: &Staf, baharu: &Staf) -> Result<Option<(Value, Value)>, serde_json::Error> {
    let (lama, baharu) = (serde_json::to_value(lama)?, serde_json::to_value(baharu)?);
    let (mut l, mut b) = (Map::new(), Map::new());
    for (medan, nilai) in baharu.as_object().into_iter().flatten() {
        if lama[medan] != *nilai {
            l.insert(medan.clone(), lama[medan].clone());
            b.insert(medan.clone(), nilai.clone());
        }
    }
    Ok((!b.is_empty()).then(|| (l.into(), b.into())))
}

fn main() -> Result<(), serde_json::Error> {
    let lama = Staf {
        nama: "Siti".into(),
        emel: "siti@example.com".into(),
        jawatan: "Kerani".into(),
        gaji_sen: 280_000,
        aktif: true,
    };
    let baharu = Staf { jawatan: "Penyelia".into(), gaji_sen: 310_000, ..lama.clone() };

    let jangkaan = (
        json!({ "jawatan": "Kerani", "gaji_sen": 280_000 }),
        json!({ "jawatan": "Penyelia", "gaji_sen": 310_000 }),
    );
    assert_eq!(beza(&lama, &baharu)?, Some(jangkaan));
    assert_eq!(beza(&lama, &lama)?, None);
    Ok(())
}
```

`None` menggantikan `if lama != baharu` dalam `ubah_gaji`: tiada beza, tiada `UPDATE`, tiada rekod. Jika ada, bind kedua-duanya sebagai teks (`l.to_string()`). Lajurnya menjadi `TEXT` dalam SQLite, atau `JSON` dalam MySQL, dan `rekod` dalam pemeriksa mesti membacanya sebagai `String`.

Medan keenam yang ditambah bulan depan diaudit dengan sendirinya. Itu juga bahayanya: hash kata laluan **jangan** berada dalam struct ini. Untuk pertukaran kata laluan, tulis tindakan `TUKAR_KATA_LALUAN` tanpa nilai.

</details>

<details><summary>Jawapan 3</summary>

Jadual makmal tiada masa. Tambah lajur ini dalam `CREATE TABLE audit`:

```sql
pada TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
```

`cargo add chrono chrono-tz`, kemudian:

```rust,ignore
use chrono::NaiveDateTime;
use chrono_tz::Asia::Kuala_Lumpur;

type Baris = (String, String, Option<i64>, Option<i64>, String);

async fn sejarah(pool: &SqlitePool, staf: i64) -> Result<Vec<String>, Ralat> {
    let sql = "SELECT oleh, tindakan, lama, baharu, pada FROM audit WHERE staf = ? ORDER BY id";
    let baris: Vec<Baris> = sqlx::query_as(sql).bind(staf).fetch_all(pool).await?;
    let ringgit = |sen: i64| format!("{}.{:02}", sen / 100, sen % 100);

    let mut ayat = Vec::new();
    for (oleh, tindakan, lama, baharu, pada) in baris {
        let utc = NaiveDateTime::parse_from_str(&pada, "%Y-%m-%d %H:%M:%S").map_err(|e| Ralat::Db(e.to_string()))?;
        let pada = utc.and_utc().with_timezone(&Kuala_Lumpur).format("%d/%m/%Y %H:%M");
        ayat.push(match (lama, baharu) {
            (Some(l), Some(b)) => format!("{oleh} menukar {} kepada {} pada {pada}", ringgit(l), ringgit(b)),
            _ => format!("{oleh}: {tindakan} pada {pada}"), // DITOLAK tiada nilai
        });
    }
    Ok(ayat)
}
```

```text
mei menukar 4500.00 kepada 4600.00 pada 16/01/2026 01:30
ali: DITOLAK pada 16/01/2026 01:31
```

`CURRENT_TIMESTAMP` dalam SQLite ialah **UTC**. Tanpa `with_timezone`, ayat pertama menyebut 15 Januari, 17:30.

Biar pangkalan data mengisi masa, bukan pemanggil. Rekod yang ditolak mesti disebut juga. `unwrap_or(0)` akan menulis "ali menukar 0.00 kepada 0.00", sesuatu yang tidak pernah berlaku.

</details>

<details><summary>Jawapan 4</summary>

```sql
CREATE TRIGGER audit_tiada_update BEFORE UPDATE ON audit
BEGIN SELECT RAISE(ABORT, 'audit tidak boleh diubah'); END;

CREATE TRIGGER audit_tiada_delete BEFORE DELETE ON audit
BEGIN SELECT RAISE(ABORT, 'audit tidak boleh dipadam'); END;

CREATE TRIGGER audit_tiada_ganti BEFORE INSERT ON audit
WHEN EXISTS (SELECT 1 FROM audit WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'audit tidak boleh diganti'); END;
```

Trigger ketiga mudah terlepas. Hasil ujian kami:

| Perintah | Dua trigger | Tiga trigger |
|---|---|---|
| `UPDATE audit SET oleh = 'x'` | ditolak | ditolak |
| `DELETE FROM audit` | ditolak | ditolak |
| `INSERT OR REPLACE INTO audit (id, …) VALUES (1, …)` | **berjaya**: rekod 1 bertukar | ditolak |
| `DROP TABLE audit` | **berjaya** | **berjaya** |

`REPLACE` memadam baris lama tanpa menjalankan trigger `DELETE`, melainkan `PRAGMA recursive_triggers` dihidupkan pada sambungan itu.

Baris terakhir menunjukkan hadnya. Sesiapa yang boleh menulis ke fail SQLite boleh membuang jadual, atau trigger itu sendiri. Trigger menangkap kesilapan dan kod yang cuai. Untuk penyerang, gunakan `GRANT` pada pelayan pangkalan data ([Bab 8](#bab-8-rekod-yang-tidak-boleh-diubah-)) dan salinan di mesin lain.

</details>

<details><summary>Jawapan 5</summary>

`cargo add sha2`, dan `hash TEXT NOT NULL` dalam `CREATE TABLE audit`:

```rust,ignore
use sha2::{Digest, Sha256};

fn cincang(
    sebelum: &str,
    (oleh, tindakan, pelayar): (&str, &str, &str),
    (staf, lama, baharu): (i64, Option<i64>, Option<i64>),
) -> String {
    let nombor = |n: Option<i64>| n.map_or("-".to_string(), |n| n.to_string());
    let mut h = Sha256::new();
    for medan in [sebelum, oleh, tindakan, pelayar, &staf.to_string(), &nombor(lama), &nombor(baharu)] {
        h.update(format!("{}:{medan}", medan.len())); // panjang: ("ab", "c") bukan ("a", "bc")
    }
    h.finalize().iter().map(|b| format!("{b:02x}")).collect()
}
```

Badan `audit`:

```rust,ignore
    let pelayar: String = p.pelayar.chars().take(40).collect(); // hash apa yang DISIMPAN
    let sebelum: Option<String> =
        sqlx::query_scalar("SELECT hash FROM audit ORDER BY id DESC LIMIT 1").fetch_optional(&mut *db).await?;
    let hash = cincang(&sebelum.unwrap_or_default(), (p.nama, tindakan, &pelayar), (staf, lama, baharu));
    sqlx::query("INSERT INTO audit (oleh, tindakan, staf, lama, baharu, pelayar, hash) VALUES (?, ?, ?, ?, ?, ?, ?)")
        .bind(p.nama)
        .bind(tindakan)
        .bind(staf)
        .bind(lama)
        .bind(baharu)
        .bind(pelayar)
        .bind(hash)
        .execute(db)
        .await?;
    Ok(())
```

Kini `audit` membaca, kemudian menulis. Laluan `DITOLAK` memerlukan transaksinya sendiri, jika tidak dua penolakan serentak boleh menyambung kepada rekod yang sama:

```rust,ignore
        let mut tx = pool.begin_with("BEGIN IMMEDIATE").await?; // kunci penulis dahulu
        audit(&mut tx, p, "DITOLAK", staf, None, None).await?;
        tx.commit().await?;
        return Err(Ralat::TidakDibenarkan);
```

Gunakan `begin_with("BEGIN IMMEDIATE")` untuk transaksi `ubah_gaji` juga. Transaksi biasa bermula sebagai pembaca, dan dengan banyak permintaan serentak sebahagiannya gagal dengan `database is locked`.

```rust,ignore
type Rekod = (i64, String, String, String, i64, Option<i64>, Option<i64>, String);

/// `id` rekod pertama yang tidak sepadan. `None`: rantai utuh.
async fn semak_rantai(pool: &SqlitePool) -> Result<Option<i64>, Ralat> {
    let sql = "SELECT id, oleh, tindakan, pelayar, staf, lama, baharu, hash FROM audit ORDER BY id";
    let semua: Vec<Rekod> = sqlx::query_as(sql).fetch_all(pool).await?;
    let mut sebelum = String::new();
    for (id, oleh, tindakan, pelayar, staf, lama, baharu, hash) in semua {
        if hash != cincang(&sebelum, (&oleh, &tindakan, &pelayar), (staf, lama, baharu)) {
            return Ok(Some(id));
        }
        sebelum = hash;
    }
    Ok(None)
}
```

Rekod yang diubah ditemui pada `id`-nya sendiri. Rekod yang dipadam dari tengah ditemui pada rekod **selepasnya**.

Tiga perkara tidak ditemui:

- satu atau beberapa rekod **terakhir** yang dipadam;
- seluruh rantai yang dikira semula oleh orang yang tahu caranya, kerana SHA-256 tiada rahsia;
- lajur yang tidak masuk ke dalam `cincang`. Jika anda menambah `pada` atau `id_minta`, cincang ia juga. `pada` kemudian mesti diisi oleh Rust, supaya nilainya diketahui sebelum `INSERT`.

Hantar hash terakhir ke tempat lain setiap hari, atau gunakan HMAC dengan kunci yang tidak disimpan dalam pangkalan data itu.

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.** `RUST_LOG` tidak ditetapkan. `EnvFilter::from_default_env()`. Berapa baris daripada `error!`, `warn!`, `info!`?

<details><summary>Jawapan</summary>

Satu. Lalainya `error`.
</details>

**2. Pilihan berganda.** Di mana rekod audit bagi "pinjaman diluluskan" patut ditulis?

- A) middleware  B) `tokio::spawn` selepas `commit`  C) di dalam transaksi, sebelum `commit`  D) `info!`

<details><summary>Jawapan</summary>

**C.** Hanya ia menjamin kelulusan dan rekodnya wujud bersama.
</details>

**3. Cari bug.** `let _ = sediakan_log();`, dengan fungsi yang memulangkan `WorkerGuard`.

<details><summary>Jawapan</summary>

`_` men-*drop* nilai itu serta-merta. Log berhenti. Tulis `let _penjaga = …`.
</details>

**4. Betulkan.** `info!("Permintaan {} daripada {}", req.uri(), nama)`.

<details><summary>Jawapan</summary>

`info!(laluan = req.uri().path(), nama, "permintaan")`. Boleh dicari, tiada token daripada *query string*, dan `nama` tidak boleh memalsukan baris.
</details>

**5. Terangkan.** Kenapa `audit` menerima sambungan, bukan kolam?

<details><summary>Jawapan</summary>

Transaksi milik satu sambungan. Kolam memberi sambungan lain, jadi rekod itu tidak digulung balik atau disahkan bersama perubahan.
</details>

**6. Senario.** Audit menunjukkan semua perubahan datang daripada IP `127.0.0.1`.

<details><summary>Jawapan</summary>

Itu alamat proksi anda. Ambil nilai paling kanan dalam `X-Forwarded-For`, dan pastikan hanya proksi boleh menghubungi aplikasi.
</details>

---

# 📌 Intipati

- Log boleh hilang. Audit tidak.
- Audit ditulis **di dalam** transaksi perubahan. Yang ditolak ditulis di luar.
- `skip_all` dahulu, kemudian namakan medan.
- `.instrument()` untuk `async`.
- Data pengguna masuk sebagai **medan**, bukan di dalam ayat.
- `RUST_LOG` yang tertinggal bermaksud `error` sahaja, kecuali anda menetapkan lalai.
- Simpan `WorkerGuard` sehingga `main` tamat.
- Aplikasi boleh `INSERT` audit, tidak boleh `UPDATE` atau `DELETE`.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Struktur Aplikasi](struktur_aplikasi.md) | **Seterusnya:** di mana `audit` tinggal dalam projek besar |
| [Prepared Statement](ps.md) | transaksi, dan `NOW()` antara PHP dan Rust |
| [Web Security](web_security.md) | peristiwa keselamatan, had percubaan |
| [Debugging](debugging_guide.md) | `log`, `tracing` dan debugger |
| [Deployment](deployment.md) | journald, servis Windows |
| [Configuration](config_management.md) | `SecretString` |

---

# 📋 Rujukan Pantas: Log dan Audit

| Mahu | Tulis |
|---|---|
| mula | `tracing_subscriber::fmt().with_env_filter(EnvFilter::try_from_default_env().unwrap_or_else(\|_\| "info".into())).init()` |
| JSON | `.json()` |
| medan | `info!(staf, ms, "siap")` |
| `Display` / `Debug` | `%x` / `?x` |
| fungsi | `#[instrument(skip_all, fields(id = id))]` |
| blok `async` | `fut.instrument(info_span!("nama", id)).await` |
| medan lewat | `field::Empty`, kemudian `Span::current().record("status", 200)` |
| tapis | `RUST_LOG=info,api_staf=debug,sqlx=warn` |
| fail | `non_blocking(…)`, dan simpan `WorkerGuard` |
| audit | `audit(&mut tx, …).await?` sebelum `tx.commit().await?` |
| nilai lama (MySQL) | `SELECT … FOR UPDATE` |
| kunci jadual audit | `GRANT SELECT, INSERT ON db.audit` |

---

*"Siapa ubah gaji saya?" Satu query. Satu nama. Satu jawapan yang tidak boleh dipadam.* 🦀
