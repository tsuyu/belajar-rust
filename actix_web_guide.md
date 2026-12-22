# ⚡ Actix Web: Satu Program, Banyak App

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Async/Await Asas](async.md), [Serde (JSON/TOML)](serde.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan kenapa `HttpServer::new` menerima kilang, bukan `App`
> - kongsi keadaan dengan `web::Data` merentasi semua pekerja
> - susun laluan dan `scope` supaya semuanya boleh dicapai
> - tukar ralat kepada respons dengan `ResponseError`
> - pindahkan kerja berat ke `web::block`
> - tulis middleware dengan `from_fn` dan extractor sendiri
> - pilih antara Actix dan Axum dengan sebab yang jelas
> - baca dan betulkan 5 ralat Actix
>
> ➡️ **Seterusnya:** [Prepared Statement (MySQLi → SQLx)](ps.md) · 🔗 **Berkaitan:** [Axum Guide](axum_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi Actix Web 4: apa yang **berbeza** daripada Axum, dan perangkapnya.
> Reka bentuk REST, extractor dan `AppError` secara umum → [Axum](axum_guide.md). HTML → [Askama](askama_guide.md). Pangkalan data → [Prepared Statement](ps.md). CSRF, CORS dan muat naik yang selamat → [Web Security](web_security.md).
>
> Output daripada rustc 1.100.1, edition 2024, `actix-web` 4. Setiap program dijalankan pada Windows 11 dan pada Ubuntu. Ralat pengkompil ialah petikan.
>
> **Projek baharu?** Buku ini menggunakan Axum. Baca bab ini jika anda menyelenggara projek Actix, atau sedang memilih.

---

## 🎬 Senario: Kaunter yang Tidak Pandai Mengira

Mesin nombor giliran sebuah pejabat. Ujian di komputer anda: 1, 2, 3. Pada hari pertama, dua orang memegang nombor 1.

```rust
use actix_web::{App, HttpServer, web};
use std::io::{Read, Write};
use std::net::{SocketAddr, TcpStream};
use std::sync::Mutex;

async fn ambil(kaunter: web::Data<Mutex<u32>>) -> String {
    let mut no = kaunter.lock().unwrap();
    *no += 1;
    no.to_string()
}

/// Seorang pelawat: satu sambungan, satu permintaan.
fn pelawat(alamat: SocketAddr) -> String {
    let mut strim = TcpStream::connect(alamat).unwrap();
    strim.write_all(b"GET / HTTP/1.1\r\nhost: x\r\nconnection: close\r\n\r\n").unwrap();
    let mut balas = String::new();
    strim.read_to_string(&mut balas).unwrap();
    balas.lines().last().unwrap().to_string()
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    let pelayan = HttpServer::new(|| {
        App::new()
            .app_data(web::Data::new(Mutex::new(0_u32))) // kaunter bermula dari 0
            .route("/", web::get().to(ambil))
    })
    .workers(4)
    .bind("127.0.0.1:0")?;
    let alamat = pelayan.addrs()[0];
    let pelayan = pelayan.run();
    let kawalan = pelayan.handle();
    actix_web::rt::spawn(pelayan);

    let mut nombor = web::block(move || (0..8).map(|_| pelawat(alamat)).collect::<Vec<_>>()).await.unwrap();
    nombor.sort();
    println!("{}", nombor.join(" "));
    kawalan.stop(true).await;
    Ok(())
}
```

```text
1 1 1 1 2 2 2 2
```

Ada `Mutex`. Ada `Data`, yang sebenarnya `Arc`. Tiada *data race*. Tetapi ada **empat kaunter**.

Closure yang diberi kepada `HttpServer::new` ialah **kilang**. Actix memanggilnya sekali bagi setiap pekerja, dan setiap pekerja mendapat `App` sendiri. Apa-apa yang dibuat **di dalam** closure itu tidak dikongsi. Komputer dengan 16 teras membuat 16 kaunter. Ujian yang menggunakan satu `App` tidak akan menemuinya.

Bab ini tentang satu idea itu, dan semua yang datang bersamanya.

> 🐘 **Dari PHP:** PHP-FPM pun mempunyai banyak pekerja, tetapi setiap permintaan bermula dari kosong, jadi anda tidak pernah menyimpan kaunter dalam memori. Actix menyimpan memori antara permintaan. Itu kekuatan dan perangkapnya.

## 🤔 Fikir Dulu

1. Anda terlupa `.app_data(…)`. Bila anda mengetahuinya: semasa compile, semasa mula, atau semasa permintaan pertama?
2. `/giliran/{no}` didaftarkan sebelum `/giliran/terkini`. Apa jawapan kepada `GET /giliran/terkini`?
3. `thread::sleep(500 ms)` di dalam satu handler. Siapa yang menunggu?

<details>
<summary>💡 Jawapan</summary>

1. Semasa permintaan pertama, sebagai 500. [Bab 3](#bab-3-keadaan-yang-dikongsi-).
2. 404. Laluan pertama yang sepadan menang. [Bab 2](#bab-2-laluan-yang-pertama-menang-).
3. Semua orang yang berada pada pekerja yang sama. [Bab 5](#bab-5-jangan-sekat-pekerja-).
</details>

## 🗺️ Visual: Kilang dan Pekerja

```text
  main()                                     HttpServer
  ──────                                     ──────────
  let kaunter = Data::new(…);   ◄── SATU     ┌─ pekerja 1 ─ App ─ kaunter.clone() ─┐
                                             ├─ pekerja 2 ─ App ─ kaunter.clone() ─┤
  HttpServer::new(move || {     ─ kilang ──► ├─ pekerja 3 ─ App ─ kaunter.clone() ─┼─► nilai yang SAMA
      App::new()                 dipanggil   └─ pekerja 4 ─ App ─ kaunter.clone() ─┘
          .app_data(kaunter.clone())
  })                                         dibuat DI DALAM closure? empat nilai berasingan
```

## 📌 Analogi: Rantaian Kedai Kopi

| Kedai | Actix |
|---|---|
| Buku panduan membuka cawangan | closure `HttpServer::new(\|\| …)` |
| Setiap cawangan | satu pekerja, satu *thread*, satu `App` |
| Tabung derma di setiap kaunter | nilai yang dibuat di dalam closure |
| Akaun bank syarikat | `web::Data` yang dibuat **di luar** |
| Barista yang memasak nasi, dan barisan berhenti | kerja yang menyekat |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bagaimana bentuk satu aplikasi Actix? |
| 2 | Laluan mana yang menang? |
| 3 | Bagaimana berkongsi keadaan? |
| 4 | Bagaimana ralat menjadi respons? |
| 5 | Apa yang tidak boleh dibuat di dalam handler? |
| 6 | Bagaimana menulis middleware? |
| 7 | Fail statik dan muat naik? |
| 8 | Actix atau Axum? |

---

# BAB 1: Satu Aplikasi 🚀

```bash
cargo add actix-web
cargo add serde --features derive
```

Tulis laluan dalam satu fungsi. Pelayan sebenar dan ujian menggunakan fungsi yang sama:

```rust
use actix_web::{App, HttpResponse, Responder, test, web};
use serde::{Deserialize, Serialize};

#[derive(Serialize)]
struct Pekerja {
    id: u32,
    nama: String,
}

#[derive(Deserialize)]
struct Tapis {
    bahagian: Option<String>,
}

async fn satu(id: web::Path<u32>) -> web::Json<Pekerja> {
    web::Json(Pekerja { id: id.into_inner(), nama: "Siti".into() })
}

async fn senarai(tapis: web::Query<Tapis>) -> impl Responder {
    let bahagian = tapis.bahagian.as_deref().unwrap_or("semua");
    HttpResponse::Ok().insert_header(("x-jumlah", "0")).body(format!("bahagian: {bahagian}"))
}

fn laluan(cfg: &mut web::ServiceConfig) {
    cfg.service(
        web::scope("/api/pekerja")
            .route("", web::get().to(senarai))
            .route("/{id}", web::get().to(satu)),
    );
}

#[actix_web::main]
async fn main() {
    // Pelayan: HttpServer::new(|| App::new().configure(laluan)).bind("127.0.0.1:8080")?.run().await
    let app = test::init_service(App::new().configure(laluan)).await;
    for uri in ["/api/pekerja/7", "/api/pekerja?bahagian=ICT", "/api/pekerja/tujuh", "/api/pekerja/"] {
        let r = test::call_service(&app, test::TestRequest::get().uri(uri).to_request()).await;
        let status = r.status().as_u16();
        println!("{status} {uri} → {:?}", test::read_body(r).await);
    }
}
```

```text
200 /api/pekerja/7 → b"{\"id\":7,\"nama\":\"Siti\"}"
200 /api/pekerja?bahagian=ICT → b"bahagian: ICT"
404 /api/pekerja/tujuh → b"can not parse \"tujuh\" to a u32"
404 /api/pekerja/ → b""
```

| Extractor | Membaca |
|---|---|
| `web::Path<T>` | `{id}`. Gagal menghurai memberi **404** (Axum memberi 400) |
| `web::Query<T>` | `?bahagian=ICT` |
| `web::Json<T>` | badan JSON, sehingga 2 MB. Perlu `content-type` yang betul |
| `web::Form<T>` | borang HTML |
| `web::Data<T>` | keadaan yang dikongsi |
| `HttpRequest` | segala-galanya yang lain: header, alamat |

`/api/pekerja/` dan `/api/pekerja` ialah dua laluan berlainan. `middleware::NormalizePath::trim()` menyamakannya.

---

# BAB 2: Laluan: Yang Pertama Menang 🚦

```rust
use actix_web::{App, test, web};

#[actix_web::main]
async fn main() {
    let app = test::init_service(
        App::new()
            .route("/giliran/{no}", web::get().to(|no: web::Path<u32>| async move { format!("tiket {no}") }))
            .route("/giliran/terkini", web::get().to(|| async { "terkini" }))
            .service(web::scope("/api").route("/staf", web::get().to(|| async { "staf" })))
            .service(web::scope("/api").route("/cuti", web::get().to(|| async { "cuti" }))),
    )
    .await;
    for uri in ["/giliran/3", "/giliran/terkini", "/api/staf", "/api/cuti"] {
        let r = test::call_service(&app, test::TestRequest::get().uri(uri).to_request()).await;
        println!("{} {uri}", r.status().as_u16());
    }
}
```

```text
200 /giliran/3
404 /giliran/terkini
200 /api/staf
404 /api/cuti
```

Dua laluan yang didaftarkan dengan betul, dan tidak pernah dicapai:

- **`{no}` menelan `terkini`.** Actix mencuba mengikut susunan pendaftaran. Axum pula sentiasa mengutamakan teks tetap. Daftarkan yang khusus dahulu, atau hadkan corak: `/giliran/{no:\d+}`.
- **Dua `scope` dengan awalan yang sama.** Yang pertama memiliki seluruh `/api`. Letakkan semuanya dalam satu `scope`, dan pecahkan dengan `.configure(…)`.

Tiada amaran untuk kedua-duanya. Uji setiap laluan sekali.

---

# BAB 3: Keadaan yang Dikongsi 🏛️

Pembetulan bagi mesin giliran itu ialah **satu baris yang berpindah**:

```rust,ignore
let kaunter = web::Data::new(Mutex::new(0_u32)); // di luar: sekali

HttpServer::new(move || {
    App::new()
        .app_data(kaunter.clone())              // di dalam: salin Arc
        .route("/", web::get().to(ambil))
})
```

| Di dalam kilang | Di luar kilang |
|---|---|
| laluan, middleware, `JsonConfig` | kaunter, cache, had kadar |
| | kolam pangkalan data. Jika di dalam, 16 pekerja membuka 16 kolam |

**`web::Data<T>` sudah mengandungi `Arc`.** `Data<Arc<T>>` membungkus dua kali. Jika anda sudah memegang `Arc<T>`, guna `web::Data::from(arc)`.

## Terlupa `app_data`

```rust
use actix_web::{App, test, web};

struct Tetapan {
    nama: &'static str,
}

async fn utama(t: web::Data<Tetapan>) -> &'static str {
    t.nama
}

#[actix_web::main]
async fn main() {
    // Bukan Data<Tetapan>: jenisnya mesti sama tepat
    let app = test::init_service(
        App::new().app_data(Tetapan { nama: "Portal" }).route("/", web::get().to(utama)),
    )
    .await;
    let r = test::call_service(&app, test::TestRequest::get().uri("/").to_request()).await;
    println!("{}", r.status());
    println!("{:?}", test::read_body(r).await);
}
```

```text
500 Internal Server Error
b"Requested application data is not configured correctly. View/enable debug logs for more details."
```

Ia compile, dan pelayan bermula seperti biasa. Axum menangkap kesilapan yang sama **semasa compile**, kerana jenis `State` ialah sebahagian daripada jenis `Router`. Dalam Actix, satu ujian yang memanggil setiap laluan ialah penggantinya.

> Kami sendiri terkena semasa menulis senario bab ini. `Mutex::new(0)` ialah `Mutex<i32>`. Handler meminta `Data<Mutex<u32>>`, dan semua lapan pelawat menerima 500. Sebab itu contoh tadi menulis `0_u32`.

---

# BAB 4: Ralat Menjadi Respons 🚨

Laksanakan `ResponseError`, dan `?` berfungsi dalam handler:

```rust
use actix_web::http::StatusCode;
use actix_web::{App, HttpResponse, ResponseError, test, web};
use std::fmt;

#[derive(Debug)]
enum Ralat {
    Tiada(u32),
    Dalaman(std::io::Error),
}

impl fmt::Display for Ralat {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Ralat::Tiada(id) => write!(f, "pekerja {id} tiada"),
            Ralat::Dalaman(_) => write!(f, "ralat dalaman"), // butiran ke log sahaja
        }
    }
}

impl From<std::io::Error> for Ralat {
    fn from(e: std::io::Error) -> Self {
        Ralat::Dalaman(e)
    }
}

impl ResponseError for Ralat {
    fn status_code(&self) -> StatusCode {
        match self {
            Ralat::Tiada(_) => StatusCode::NOT_FOUND,
            Ralat::Dalaman(_) => StatusCode::INTERNAL_SERVER_ERROR,
        }
    }
    fn error_response(&self) -> HttpResponse {
        if let Ralat::Dalaman(e) = self {
            println!("LOG: {:?}", e.kind());
        }
        HttpResponse::build(self.status_code()).json(serde_json::json!({ "ralat": self.to_string() }))
    }
}

async fn cari(id: web::Path<u32>) -> Result<String, Ralat> {
    match id.into_inner() {
        1 => Ok(std::fs::read_to_string("tiada-fail-ini.txt")?),
        id => Err(Ralat::Tiada(id)),
    }
}

#[actix_web::main]
async fn main() {
    let app = test::init_service(App::new().route("/{id}", web::get().to(cari))).await;
    for uri in ["/9", "/1"] {
        let r = test::call_service(&app, test::TestRequest::get().uri(uri).to_request()).await;
        println!("{} {:?}", r.status().as_u16(), test::read_body(r).await);
    }
}
```

```text
404 b"{\"ralat\":\"pekerja 9 tiada\"}"
LOG: NotFound
500 b"{\"ralat\":\"ralat dalaman\"}"
```

**Dua kaedah, dua tugas.** Jika anda menulis `error_response` sahaja, `status_code()` kekal 500 secara lalai. Log dan middleware yang membaca `status_code()` akan melaporkan nombor yang salah.

## Extractor Pun Boleh Gagal

JSON yang rosak ditolak **sebelum** handler anda, dengan teks biasa dan bukan JSON. `JsonConfig` menukarnya:

```rust,ignore
.app_data(web::JsonConfig::default()
    .limit(64 * 1024)
    .error_handler(|e, _permintaan| Ralat::Json(e.to_string()).into()))
```

`QueryConfig`, `PathConfig` dan `FormConfig` ada juga. Tanpa ketiga-tiganya, klien API anda menerima dua bentuk ralat.

---

# BAB 5: Jangan Sekat Pekerja 🐌

Satu pekerja ialah **satu *thread***. Selagi handler anda tidak sampai ke `.await`, tiada permintaan lain pada pekerja itu bergerak.

```rust
use actix_web::{App, HttpServer, web};
use std::io::{Read, Write};
use std::net::{SocketAddr, TcpStream};
use std::time::{Duration, Instant};

const LAMA: Duration = Duration::from_millis(500);

fn minta(alamat: SocketAddr, laluan: &str) {
    let mut s = TcpStream::connect(alamat).unwrap();
    write!(s, "GET {laluan} HTTP/1.1\r\nhost: x\r\nconnection: close\r\n\r\n").unwrap();
    s.read_to_end(&mut Vec::new()).unwrap();
}

/// Seorang meminta laporan. 100 ms kemudian, orang lain membuka halaman utama.
fn ukur(alamat: SocketAddr, laporan: &'static str) -> bool {
    let lain = std::thread::spawn(move || minta(alamat, laporan));
    std::thread::sleep(Duration::from_millis(100));
    let mula = Instant::now();
    minta(alamat, "/");
    let tersekat = mula.elapsed() > Duration::from_millis(250);
    lain.join().unwrap();
    tersekat
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    let pelayan = HttpServer::new(|| {
        App::new()
            .route("/", web::get().to(|| async { "utama" }))
            .route("/salah", web::get().to(|| async {
                std::thread::sleep(LAMA); // kerja berat, terus dalam handler
                "siap"
            }))
            .route("/betul", web::get().to(|| async {
                web::block(|| std::thread::sleep(LAMA)).await.unwrap(); // pada kolam lain
                "siap"
            }))
    })
    .workers(1)
    .bind("127.0.0.1:0")?;
    let alamat = pelayan.addrs()[0];
    let pelayan = pelayan.run();
    let kawalan = pelayan.handle();
    actix_web::rt::spawn(pelayan);

    for laporan in ["/salah", "/betul"] {
        let tersekat = web::block(move || ukur(alamat, laporan)).await.unwrap();
        println!("{laporan}: halaman utama tersekat? {tersekat}");
    }
    kawalan.stop(true).await;
    Ok(())
}
```

```text
/salah: halaman utama tersekat? true
/betul: halaman utama tersekat? false
```

`web::block` untuk: *hash* kata laluan, membaca fail besar dengan `std::fs`, mengecilkan gambar, dan pustaka pangkalan data yang bukan `async`. `sqlx` tidak memerlukannya.

## `Send` Tidak Diperlukan, dan Itu Dua Mata

Tugas Actix tidak berpindah *thread*. Jadi `Rc` boleh digunakan merentasi `.await`. Tetapi begitu juga `std::sync::MutexGuard`: Axum menolaknya semasa compile, dan Actix **menerimanya**.

```rust,ignore
let mut no = kaunter.lock().unwrap();
simpan_ke_db(*no).await;     // ❌ kunci masih dipegang. Permintaan lain menyekat thread ini,
*no += 1;                    //    dan tugas pertama tidak dapat disambung. Beku.
```

Tutup skop kunci sebelum `.await`. Clippy menangkapnya: `await_holding_lock`.

---

# BAB 6: Middleware 🧅

```rust
use actix_web::body::MessageBody;
use actix_web::dev::{ServiceRequest, ServiceResponse};
use actix_web::middleware::{Next, from_fn};
use actix_web::{App, Error, HttpResponse, test, web};

async fn catat(
    lapisan: &'static str,
    req: ServiceRequest,
    next: Next<impl MessageBody>,
) -> Result<ServiceResponse<impl MessageBody>, Error> {
    println!("  → {lapisan}");
    let r = next.call(req).await?;
    println!("  ← {lapisan} {}", r.status().as_u16());
    Ok(r)
}

/// Berhenti di sini, atau teruskan ke dalam.
async fn perlu_kunci(
    req: ServiceRequest,
    next: Next<impl MessageBody + 'static>,
) -> Result<ServiceResponse<impl MessageBody>, Error> {
    if req.headers().contains_key("x-kunci") {
        Ok(next.call(req).await?.map_into_boxed_body())
    } else {
        Ok(req.into_response(HttpResponse::Unauthorized().finish()))
    }
}

#[actix_web::main]
async fn main() {
    let app = test::init_service(
        App::new()
            .wrap(from_fn(|r, n| catat("didaftar pertama", r, n)))
            .wrap(from_fn(|r, n| catat("didaftar kedua", r, n)))
            .service(
                web::scope("/admin").wrap(from_fn(perlu_kunci)).route("", web::get().to(|| async { "ok" })),
            )
            .route("/", web::get().to(|| async { "utama" })),
    )
    .await;
    for uri in ["/", "/admin"] {
        println!("{uri}");
        test::call_service(&app, test::TestRequest::get().uri(uri).to_request()).await;
    }
}
```

```text
/
  → didaftar kedua
  → didaftar pertama
  ← didaftar pertama 200
  ← didaftar kedua 200
/admin
  → didaftar kedua
  → didaftar pertama
  ← didaftar pertama 401
  ← didaftar kedua 401
```

**Yang didaftarkan terakhir berjalan dahulu.** Setiap `wrap` membungkus apa yang sudah ada, seperti lapisan bawang.

- `middleware::Logger`, `Compress`, `DefaultHeaders` dan `NormalizePath` sudah tersedia.
- `from_fn` (sejak 4.9) menggantikan `Transform` dan `Service` yang panjang dalam tutorial lama.
- Untuk "handler ini memerlukan pengguna", **extractor** selalunya lebih baik daripada middleware: tandatangan fungsi menunjukkannya, dan anda tidak boleh terlupa. Makmal menggunakan cara itu.

---

# BAB 7: Fail Statik dan Muat Naik 📁

`actix-files` menghantar satu folder:

```rust,ignore
.service(actix_files::Files::new("/static", "static").use_last_modified(true))
```

Kami mencuba `/static/../rahsia.txt` dan versi yang di-*encode*. Semuanya ditolak. Tetapi **jangan tambah `.show_files_listing()`** dalam production: ia memaparkan setiap nama fail. Dan daftarkan `Files::new("/", …)` **selepas** semua laluan lain, kerana ia menelan semuanya.

Muat naik (`actix-multipart`) mempunyai perangkap yang jauh lebih besar:

```rust,ignore
let nama = field.content_disposition().get_filename().unwrap();
let laluan = format!("uploads/{nama}");   // ❌ nama = "../../portal.exe"
```

Nama itu ditulis oleh **penyerang**. Jangan gunakannya sebagai laluan. Jana nama sendiri, hadkan saiz semasa membaca, dan semak isi fail: [Web Security](web_security.md).

---

# BAB 8: Actix atau Axum? ⚖️

| | Actix Web | Axum |
|---|---|---|
| Terlupa keadaan | 500 semasa berjalan | tidak compile |
| Susunan laluan | penting | teks tetap menang |
| *Future* mesti `Send` | tidak | ya |
| Middleware | sistem sendiri | Tower, dikongsi dengan pustaka lain |
| Berhenti dengan sopan | terbina: Ctrl+C dan SIGTERM | anda tulis `with_graceful_shutdown` |
| Pekerja | satu `App` setiap *thread* | satu `Router` dikongsi |
| Ralat | `ResponseError` | `IntoResponse` |

**Prestasi bukan sebabnya.** Dalam aplikasi yang bercakap dengan pangkalan data, masa framework jauh lebih kecil daripada masa satu pertanyaan. Ukur aplikasi **anda** jika ragu: [Benchmarking](benchmarking.md).

Pilih yang sudah diketahui oleh pasukan anda. Untuk projek baharu tanpa sejarah, buku ini mencadangkan Axum, kerana lebih banyak kesilapan ditangkap semasa compile.

---
# 🔬 Di Bawah Tabir

```text
          ┌─ pekerja 1: thread + runtime Tokio sendiri (satu thread) ─ App
 accept ──┼─ pekerja 2:                    "                         ─ App
 (thread  ├─ pekerja 3:                    "                         ─ App
 berasingan) └─ …  bilangan lalai = bilangan teras
```

1. Satu *thread* menerima sambungan, dan mengagihkannya kepada pekerja.
2. Sambungan itu **kekal** pada pekerja yang sama sehingga ditutup. Klien `keep-alive` sentiasa bertemu kaunter yang sama. Itulah sebabnya pepijat senario tadi sukar dilihat dengan pelayar.
3. Setiap pekerja mempunyai runtime sendiri, jadi `App` tidak perlu `Send`. Kilang itu pula mesti `Send + Clone`, kerana ia dihantar ke setiap *thread*.
4. `Data<T>` mencari nilainya mengikut **jenis** (`TypeId`) dalam sebuah peta semasa permintaan tiba. Sebab itu jenis yang salah ialah ralat masa larian.

`#[actix_web::main]` memulakan runtime itu. `#[tokio::main]` juga berfungsi untuk `HttpServer`, tetapi `actix_web::rt::spawn` dan tugas yang tidak `Send` memerlukan yang pertama.

Actix Web 4 tidak menggunakan *actor*. Nama itu tinggal daripada versi awal. Untuk WebSocket, guna `actix-ws`, bukan `actix-web-actors`.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Memindahkan Keadaan Keluar dari Kilang

```rust,compile_fail,E0507
use actix_web::{App, HttpServer, web};
use std::sync::Mutex;

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    let kaunter = web::Data::new(Mutex::new(0));
    HttpServer::new(move || App::new().app_data(kaunter)).bind("127.0.0.1:0")?.run().await
}
```

```text
error[E0507]: cannot move out of `kaunter`, a captured variable in an `Fn` closure
   --> src\main.rs:7:49
    |
  6 |     let kaunter = web::Data::new(Mutex::new(0));
    |         -------   ----------------------------- move occurs because `kaunter` has type `Data<std::sync::Mutex<i32>>`, which does not implement the `Copy` trait
    |         |
  7 |     HttpServer::new(move || App::new().app_data(kaunter)).bind("127.0.0.1:0")?.run().await
    |                     -------                     ^^^^^^^ `kaunter` is moved here
    |                     |
    |                     captured by this `Fn` closure
```

**Kenapa:** kilang dipanggil berkali-kali (`Fn`), dan `kaunter` hanya boleh dipindahkan sekali.

**Betulkan:** `.app_data(kaunter.clone())`. Jangan "betulkan" dengan membuat `Data::new(…)` di dalam closure. Itulah senario kita.

## Ralat 2: Memulangkan Struct Biasa

```rust,compile_fail,E0277
use actix_web::{App, web};

#[derive(serde::Serialize)]
struct Pekerja {
    nama: String,
}

async fn satu() -> Pekerja {
    Pekerja { nama: "Siti".into() }
}

fn main() {
    let _ = App::new().route("/", web::get().to(satu));
}
```

```text
error[E0277]: the trait bound `Pekerja: Responder` is not satisfied
   --> src\main.rs:13:49
    |
 13 |     let _ = App::new().route("/", web::get().to(satu));
    |                                              -- ^^^^ unsatisfied trait bound
    |                                              |
    |                                              required by a bound introduced by this call
    |
help: the trait `Responder` is not implemented for `Pekerja`
```

**Betulkan:** `web::Json<Pekerja>`, atau `HttpResponse::Ok().json(…)`.

## Ralat 3: Parameter yang Bukan Extractor

```rust,compile_fail,E0277
use actix_web::{App, web};

#[derive(serde::Deserialize)]
struct Baharu {
    nama: String,
}

async fn cipta(baharu: Baharu) -> String {
    baharu.nama
}

fn main() {
    let _ = App::new().route("/", web::post().to(cipta));
}
```

```text
error[E0277]: the trait bound `Baharu: FromRequest` is not satisfied
   --> src\main.rs:13:47
    |
 13 |     let _ = App::new().route("/", web::post().to(cipta));
    |                                               ^^ unsatisfied trait bound
    |
help: the trait `FromRequest` is not implemented for `Baharu`
   --> src\main.rs:4:1
```

**Kenapa:** setiap parameter handler mesti tahu cara membaca dirinya daripada permintaan. `Deserialize` sahaja tidak menyatakan **dari mana**: JSON, borang, atau pertanyaan?

**Betulkan:** `baharu: web::Json<Baharu>`.

## Ralat 4: `?` Tanpa `ResponseError`

```rust,compile_fail,E0277
use actix_web::HttpResponse;

async fn baca() -> Result<HttpResponse, actix_web::Error> {
    let n: u32 = "abc".parse()?;
    Ok(HttpResponse::Ok().body(n.to_string()))
}

fn main() {
    let _ = baca;
}
```

```text
error[E0277]: `?` couldn't convert the error: `ParseIntError: ResponseError` is not satisfied
 --> src\main.rs:4:31
  |
4 |     let n: u32 = "abc".parse()?;
  |                        -------^ the trait `ResponseError` is not implemented for `ParseIntError`
  = note: the question mark operation (`?`) implicitly performs a conversion on the error value using the `From` trait
```

**Kenapa:** Actix tidak tahu status apa untuk `ParseIntError`. **Betulkan:** `.map_err(actix_web::error::ErrorBadRequest)?`, atau `enum` ralat anda sendiri. `Box<dyn Error>` diterima juga, tetapi ia sentiasa menjadi 500.

## Ralat 5: Gaya Axum untuk Dua Kaedah

```rust,compile_fail,E0599
use actix_web::web;

fn main() {
    let _ = web::get().to(|| async { "senarai" }).post(|| async { "cipta" });
}
```

```text
error[E0599]: no method named `post` found for struct `Route` in the current scope
 --> src\main.rs:4:51
  |
4 |     let _ = web::get().to(|| async { "senarai" }).post(|| async { "cipta" });
  |                                                   ^^^^ method not found in `Route`
```

**Betulkan:** daftarkan dua kali, atau `web::resource("/pekerja").route(web::get().to(a)).route(web::post().to(b))`.

---

# ❓ Apa Jadi Kalau…?

| Soalan | Jawapan |
|---|---|
| …`DELETE` pada laluan yang hanya ada `GET`? | 405 |
| …klien menghantar JSON tanpa `content-type`? | 415 |
| …badan JSON melebihi 2 MB? | 413. Ubah dengan `JsonConfig::limit` |
| …satu handler panik? | Sambungan itu terputus. Pekerja terus hidup, tetapi `Mutex` yang dipegangnya menjadi [*poisoned*](multithreading.md). |
| …saya menekan Ctrl+C? | Actix berhenti menerima, dan menunggu permintaan yang sedang berjalan (lalai 30 saat). |
| …saya menjalankan dua proses di belakang load balancer? | Kaunter dalam memori berpecah semula. Guna [Redis](redis_integration.md) atau pangkalan data. |

---

# 🏗️ Makmal: Mesin Giliran

Mesin yang sama, kini dengan carian tiket dan butang kosongkan. Pemeriksa membuat **dua pekerja**, seperti `HttpServer`.

## Kod Permulaan

`cargo new giliran`, `cargo add actix-web serde_json`, `cargo add serde --features derive`, kemudian `src/main.rs`:

```rust
use actix_web::http::StatusCode;
use actix_web::web::{Data, Json, Path, ServiceConfig};
use actix_web::{App, HttpResponse, test, web};
use serde::{Deserialize, Serialize};
use std::sync::Mutex;

/// Tiket ke-1 berada pada indeks 0.
#[derive(Default)]
struct Kaunter {
    tiket: Mutex<Vec<String>>,
}

#[derive(Serialize)]
struct Tiket {
    no: usize,
    nama: String,
}

#[derive(Deserialize)]
struct Baharu {
    nama: String,
}

async fn ambil(kaunter: Data<Kaunter>, baharu: Json<Baharu>) -> HttpResponse {
    let nama = baharu.into_inner().nama;
    let mut tiket = kaunter.tiket.lock().unwrap();
    tiket.push(nama.clone());
    HttpResponse::Created().json(Tiket { no: tiket.len(), nama })
}

async fn terkini(kaunter: Data<Kaunter>) -> HttpResponse {
    let no = kaunter.tiket.lock().unwrap().len();
    HttpResponse::Ok().json(serde_json::json!({ "no": no }))
}

async fn cari(kaunter: Data<Kaunter>, no: Path<usize>) -> HttpResponse {
    let no = no.into_inner();
    let tiket = kaunter.tiket.lock().unwrap();
    let nama = tiket.get(no.wrapping_sub(1)).cloned().unwrap_or_default();
    HttpResponse::Ok().json(Tiket { no, nama })
}

async fn kosongkan(kaunter: Data<Kaunter>) -> HttpResponse {
    kaunter.tiket.lock().unwrap().clear();
    HttpResponse::NoContent().finish()
}

fn laluan(cfg: &mut ServiceConfig, _kaunter: Data<Kaunter>) {
    cfg.app_data(Data::new(Kaunter::default()))
        .route("/giliran", web::post().to(ambil))
        .route("/giliran/{no}", web::get().to(cari))
        .route("/giliran/terkini", web::get().to(terkini))
        .route("/admin/giliran", web::delete().to(kosongkan));
}

#[actix_web::main]
async fn main() {
    // Dua pekerja, seperti yang dibuat oleh HttpServer: kilang dipanggil dua kali
    let kaunter = Data::new(Kaunter::default());
    let a = test::init_service(App::new().configure(|c| laluan(c, kaunter.clone()))).await;
    let b = test::init_service(App::new().configure(|c| laluan(c, kaunter.clone()))).await;

    // Hantar satu permintaan. Pulangkan status dan JSON (Null jika bukan JSON)
    macro_rules! minta {
        ($app:expr, $kaedah:ident $uri:expr $(, $badan:expr)? $(; $kunci:expr)?) => {{
            let req = test::TestRequest::$kaedah().uri($uri);
            $(let req = req.insert_header(("content-type", "application/json")).set_payload($badan);)?
            $(let req = req.insert_header(("x-kunci", $kunci));)?
            let r = test::call_service($app, req.to_request()).await;
            let status = r.status();
            (status, serde_json::from_slice(&test::read_body(r).await).unwrap_or(serde_json::Value::Null))
        }};
    }
    let ada_ralat = |r: &(StatusCode, serde_json::Value), s: StatusCode| r.0 == s && r.1["ralat"].is_string();

    let satu = minta!(&a, post "/giliran", r#"{"nama":"Siti"}"#);
    let dua = minta!(&b, post "/giliran", r#"{"nama":"Ali"}"#);
    let terkini = minta!(&a, get "/giliran/terkini");
    let (sifar, sembilan) = (minta!(&a, get "/giliran/0"), minta!(&a, get "/giliran/9"));
    let ada = minta!(&a, get "/giliran/1");
    let rosak = minta!(&a, post "/giliran", r#"{"nama":"#);
    let kosong = minta!(&a, post "/giliran", r#"{"nama":"  "}"#);
    let selepas_kosong = minta!(&a, get "/giliran/terkini");
    let (tanpa, salah) = (minta!(&a, delete "/admin/giliran"), minta!(&a, delete "/admin/giliran"; "cuba"));
    let betul = minta!(&a, delete "/admin/giliran"; "kunci-makmal");
    let selepas_padam = minta!(&b, get "/giliran/terkini");

    let semakan = [
        ("dua pekerja, satu kaunter", satu.1["no"] == 1 && dua.1["no"] == 2 && dua.0 == StatusCode::CREATED),
        ("/giliran/terkini dijumpai", terkini.0 == StatusCode::OK && terkini.1["no"].is_u64()),
        (
            "tiket yang tiada: 404 dengan JSON",
            ada_ralat(&sifar, StatusCode::NOT_FOUND)
                && ada_ralat(&sembilan, StatusCode::NOT_FOUND)
                && ada.1["nama"] == "Siti",
        ),
        ("JSON rosak: 400 dengan JSON", ada_ralat(&rosak, StatusCode::BAD_REQUEST)),
        (
            "nama kosong: 422, tiada tiket digunakan",
            ada_ralat(&kosong, StatusCode::UNPROCESSABLE_ENTITY) && selepas_kosong.1 == terkini.1,
        ),
        (
            "kosongkan: pentadbir sahaja",
            ada_ralat(&tanpa, StatusCode::UNAUTHORIZED)
                && ada_ralat(&salah, StatusCode::UNAUTHORIZED)
                && betul.0 == StatusCode::NO_CONTENT
                && selepas_padam.1["no"] == 0,
        ),
    ];
    for (nama, ok) in semakan {
        println!("[{}] {nama}", if ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
}
```

```text
[ ] dua pekerja, satu kaunter
[ ] /giliran/terkini dijumpai
[ ] tiket yang tiada: 404 dengan JSON
[ ] JSON rosak: 400 dengan JSON
[ ] nama kosong: 422, tiada tiket digunakan
[ ] kosongkan: pentadbir sahaja
0/6 lulus
```

## Tugasan

Ubah handler dan `laluan`. Setiap ralat berbentuk `{"ralat": "…"}`. Jangan ubah pemeriksa.

1. Kedua-dua pekerja berkongsi satu kaunter.
2. `GET /giliran/terkini` berfungsi.
3. Tiket yang tiada, termasuk `0`: 404.
4. JSON yang rosak: 400, dalam bentuk yang sama.
5. Nama kosong atau ruang sahaja: 422, dan tiada nombor digunakan.
6. `DELETE /admin/giliran` memerlukan header `x-kunci: kunci-makmal`. Tanpanya: 401.

<details>
<summary>💡 Petunjuk 1: kaunter</summary>

`laluan` sudah menerima `kaunter` yang betul. Ia hanya tidak digunakan.
</details>

<details>
<summary>💡 Petunjuk 2: ralat</summary>

Satu `enum Ralat` dengan `Display` dan `ResponseError`. Handler memulangkan `Result<_, Ralat>`. Untuk JSON, `web::JsonConfig::default().error_handler(|e, _| Ralat::Json(e.to_string()).into())`.
</details>

<details>
<summary>💡 Petunjuk 3: kunci</summary>

`struct Admin;` dengan `impl FromRequest`. `type Future = std::future::Ready<Result<Admin, Ralat>>`. Kemudian `async fn kosongkan(_: Admin, …)`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan semuanya di antara `struct Baharu` dan pemeriksa:

```rust,ignore
#[derive(Debug)]
enum Ralat {
    TiadaTiket(usize),
    NamaKosong,
    PerluKunci,
    Json(String),
}

impl std::fmt::Display for Ralat {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        match self {
            Ralat::TiadaTiket(no) => write!(f, "tiket {no} tiada"),
            Ralat::NamaKosong => write!(f, "nama diperlukan"),
            Ralat::PerluKunci => write!(f, "kunci pentadbir diperlukan"),
            Ralat::Json(sebab) => write!(f, "JSON tidak sah: {sebab}"),
        }
    }
}

impl actix_web::ResponseError for Ralat {
    fn status_code(&self) -> StatusCode {
        match self {
            Ralat::TiadaTiket(_) => StatusCode::NOT_FOUND,
            Ralat::NamaKosong => StatusCode::UNPROCESSABLE_ENTITY,
            Ralat::PerluKunci => StatusCode::UNAUTHORIZED,
            Ralat::Json(_) => StatusCode::BAD_REQUEST,
        }
    }
    fn error_response(&self) -> HttpResponse {
        HttpResponse::build(self.status_code()).json(serde_json::json!({ "ralat": self.to_string() }))
    }
}

/// Handler yang meminta `Admin` tidak akan dipanggil tanpa kunci.
struct Admin;

impl actix_web::FromRequest for Admin {
    type Error = Ralat;
    type Future = std::future::Ready<Result<Admin, Ralat>>;

    fn from_request(req: &actix_web::HttpRequest, _: &mut actix_web::dev::Payload) -> Self::Future {
        let betul = req.headers().get("x-kunci").is_some_and(|k| k == "kunci-makmal");
        std::future::ready(if betul { Ok(Admin) } else { Err(Ralat::PerluKunci) })
    }
}

async fn ambil(kaunter: Data<Kaunter>, baharu: Json<Baharu>) -> Result<HttpResponse, Ralat> {
    let nama = baharu.nama.trim().to_string();
    if nama.is_empty() {
        return Err(Ralat::NamaKosong);
    }
    let mut tiket = kaunter.tiket.lock().unwrap();
    tiket.push(nama.clone());
    Ok(HttpResponse::Created().json(Tiket { no: tiket.len(), nama }))
}

async fn terkini(kaunter: Data<Kaunter>) -> HttpResponse {
    let no = kaunter.tiket.lock().unwrap().len();
    HttpResponse::Ok().json(serde_json::json!({ "no": no }))
}

async fn cari(kaunter: Data<Kaunter>, no: Path<usize>) -> Result<Json<Tiket>, Ralat> {
    let no = no.into_inner();
    let tiket = kaunter.tiket.lock().unwrap();
    let nama = no.checked_sub(1).and_then(|i| tiket.get(i)).ok_or(Ralat::TiadaTiket(no))?;
    Ok(Json(Tiket { no, nama: nama.clone() }))
}

async fn kosongkan(_: Admin, kaunter: Data<Kaunter>) -> HttpResponse {
    kaunter.tiket.lock().unwrap().clear();
    HttpResponse::NoContent().finish()
}

fn laluan(cfg: &mut ServiceConfig, kaunter: Data<Kaunter>) {
    cfg.app_data(kaunter) // yang DIBERI: dikongsi oleh semua pekerja
        .app_data(web::JsonConfig::default().error_handler(|e, _| Ralat::Json(e.to_string()).into()))
        .route("/giliran", web::post().to(ambil))
        .route("/giliran/terkini", web::get().to(terkini)) // sebelum {no}
        .route("/giliran/{no}", web::get().to(cari))
        .route("/admin/giliran", web::delete().to(kosongkan));
}
```

```text
[x] dua pekerja, satu kaunter
[x] /giliran/terkini dijumpai
[x] tiket yang tiada: 404 dengan JSON
[x] JSON rosak: 400 dengan JSON
[x] nama kosong: 422, tiada tiket digunakan
[x] kosongkan: pentadbir sahaja
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Tugasan 1 memadam kod.** Bukan `Mutex` atau `Arc` yang kurang. Hanya tempat ia dibuat.
- **`_: Admin` tidak boleh dilupakan secara senyap.** Tandatangan fungsi memberitahu pembaca siapa yang boleh memanggilnya.
- **Tiada pelayan dijalankan.** `test::init_service` memanggil laluan terus, jadi ujian ini pantas dan tidak memerlukan port.
- Kunci tetap dalam kod hanya untuk makmal. Dalam projek sebenar, ambil dari [tetapan](config_management.md), dan bandingkan dalam masa yang tetap: [Web Security](web_security.md).

## 🏆 Cabaran

1. Tulis `main` yang sebenar dengan `HttpServer`, dan buktikan dengan `curl` bahawa nombor tidak berulang.
2. Tambah `GET /giliran?halaman=2`, dengan had 20 setiap halaman.
3. Tambah middleware yang mencatat kaedah, laluan, status dan tempoh.
4. Simpan tiket dalam SQLite dengan `sqlx`. Di mana kolam itu patut dibuat?
5. Pindahkan makmal ini ke Axum. Tugasan mana yang hilang dengan sendirinya?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Pindahkan pemeriksa ke dalam `#[actix_web::test] async fn semak()`, bersama `use actix_web::test`. Kemudian tulis `main` yang baharu:

```rust,ignore
#[actix_web::main]
async fn main() -> std::io::Result<()> {
    let kaunter = Data::new(Kaunter::default()); // sekali, di luar kilang
    actix_web::HttpServer::new(move || App::new().configure(|c| laluan(c, kaunter.clone())))
        .bind("127.0.0.1:8080")?
        .run()
        .await
}
```

Dalam terminal lain, ambil 50 tiket dengan 10 `curl` serentak, dan cetak hanya nombor yang **berulang**:

```bash
seq 50 | xargs -P 10 -I% curl -s -w '\n' -H 'content-type: application/json' \
  -d '{"nama":"%"}' http://127.0.0.1:8080/giliran | grep -o '"no":[0-9]*' | sort | uniq -d
```

Tiada output bermaksud tiada nombor berulang. Sekarang pindahkan `Data::new` ke dalam closure, dan ulang. Di komputer kami, `"no":1` dan `"no":2` keluar: setiap pekerja mengira sendiri.

Setiap `curl` membuka sambungan baharu, dan itu penting. Satu sambungan kekal pada satu pekerja, jadi 50 permintaan melalui satu sambungan tidak akan mendedahkan pepijat itu.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
const SAIZ: usize = 20;

#[derive(Deserialize)]
struct Halaman {
    halaman: Option<usize>,
}

async fn senarai(kaunter: Data<Kaunter>, q: web::Query<Halaman>) -> Json<Vec<Tiket>> {
    let langkau = (q.halaman.unwrap_or(1).max(1) - 1).saturating_mul(SAIZ);
    let tiket = kaunter.tiket.lock().unwrap();
    let halaman = tiket.iter().enumerate().skip(langkau).take(SAIZ);
    Json(halaman.map(|(i, nama)| Tiket { no: i + 1, nama: nama.clone() }).collect())
}
```

Dalam `laluan`, tambah satu laluan dan satu tetapan:

```rust,ignore
        .app_data(web::QueryConfig::default().error_handler(|e, _| Ralat::Query(e.to_string()).into()))
        .route("/giliran", web::get().to(senarai))
```

`Ralat::Query(String)` ialah varian baharu dengan status 400. Tanpa `QueryConfig`, `?halaman=abc` memberi teks biasa, dan klien anda menerima dua bentuk ralat.

- `max(1)` menjadikan halaman 0 halaman pertama. `saturating_mul` menghalang nombor yang sangat besar daripada melimpah.
- Halaman selepas yang terakhir memberi `[]`, bukan 404. Senarai kosong ialah jawapan yang sah.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
use actix_web::body::MessageBody;
use actix_web::dev::{ServiceRequest, ServiceResponse};
use actix_web::middleware::{Next, from_fn};

async fn catat(
    req: ServiceRequest,
    next: Next<impl MessageBody>,
) -> Result<ServiceResponse<impl MessageBody>, actix_web::Error> {
    let mula = std::time::Instant::now();
    let (kaedah, laluan) = (req.method().clone(), req.path().to_string());
    let hasil = next.call(req).await;
    let status = match &hasil {
        Ok(r) => r.status(),
        Err(e) => e.as_response_error().status_code(),
    };
    println!("{kaedah} {laluan} {} {:?}", status.as_u16(), mula.elapsed());
    hasil
}
```

Pasang ia **terakhir**, supaya ia menjadi lapisan paling luar: `App::new().configure(…).wrap(from_fn(catat))`.

- Kaedah dan laluan disalin **sebelum** `next.call(req)`, kerana `req` dipindahkan ke dalam.
- `next.call(req).await?` akan melangkau catatan apabila middleware di dalam memulangkan `Err`. Permintaan yang gagal ialah yang paling anda mahu lihat. Ralat daripada handler dan extractor sudah menjadi respons biasa, jadi ia tiba sebagai `Ok`.
- `req.path()` tidak mengandungi `?…`. Itu disengajakan: query selalunya membawa nama, carian atau token.

Untuk projek sebenar, `middleware::Logger` yang tersedia sudah mencukupi. Middleware lain dan susunannya: [BAB 6](#bab-6-middleware-).

</details>

<details><summary>Jawapan 4</summary>

Dalam `main`, **sebelum** `HttpServer::new`. Closure itu berjalan sekali bagi setiap pekerja, jadi kolam yang dibuat di dalamnya menjadi satu kolam bagi setiap pekerja.

`cargo add sqlx --features sqlite,runtime-tokio`, kemudian `SqlitePool` menggantikan `Kaunter`:

```rust,ignore
use sqlx::sqlite::{SqliteConnectOptions, SqlitePool};

async fn buka(fail: &str) -> Result<SqlitePool, sqlx::Error> {
    let pilihan = SqliteConnectOptions::new().filename(fail).create_if_missing(true);
    let kolam = SqlitePool::connect_with(pilihan).await?;
    sqlx::query("CREATE TABLE IF NOT EXISTS tiket (no INTEGER PRIMARY KEY, nama TEXT NOT NULL)")
        .execute(&kolam)
        .await?;
    Ok(kolam)
}

async fn ambil(kolam: Data<SqlitePool>, baharu: Json<Baharu>) -> Result<HttpResponse, Ralat> {
    let nama = baharu.nama.trim().to_string();
    if nama.is_empty() {
        return Err(Ralat::NamaKosong);
    }
    let no: i64 = sqlx::query_scalar("INSERT INTO tiket (nama) VALUES (?) RETURNING no")
        .bind(&nama)
        .fetch_one(kolam.get_ref())
        .await?;
    Ok(HttpResponse::Created().json(Tiket { no, nama }))
}

#[actix_web::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let kolam = Data::new(buka("giliran.db").await?);
    actix_web::HttpServer::new(move || App::new().configure(|c| laluan(c, kolam.clone())))
        .bind("127.0.0.1:8080")?
        .run()
        .await?;
    Ok(())
}
```

`?` itu memerlukan varian baharu. Butirannya pergi ke log, bukan kepada klien:

```rust,ignore
impl From<sqlx::Error> for Ralat {
    fn from(e: sqlx::Error) -> Self {
        eprintln!("pangkalan data: {e}");
        Ralat::Dalaman // 500, "ralat dalaman"
    }
}
```

Handler yang lain menjadi satu query setiap satu, dan `no` menjadi `i64`:

| Handler | SQL |
|---|---|
| `terkini` | `SELECT COALESCE(MAX(no), 0) FROM tiket` |
| `cari` | `SELECT nama FROM tiket WHERE no = ?`, dengan `fetch_optional` |
| `kosongkan` | `DELETE FROM tiket` |

Nombor itu datang daripada SQLite melalui `RETURNING`. `SELECT MAX(no) + 1` diikuti `INSERT` ialah dua langkah, dan dua pekerja boleh mendapat nombor yang sama di antaranya. Tanpa `AUTOINCREMENT`, nombor bermula semula dari 1 selepas `kosongkan`, seperti `Vec` dalam makmal.

</details>

<details><summary>Jawapan 5</summary>

Dua tugasan hilang:

- **Tugasan 1.** Tiada kilang. Satu `Router` dikongsi oleh semua thread, jadi hanya ada satu kaunter. Terlupa `.with_state` tidak compile.
- **Tugasan 2.** `/giliran/terkini` menang ke atas `/giliran/{no}`, walau apa pun susunannya.

```rust,ignore
fn laluan(kaunter: Arc<Kaunter>) -> Router {
    Router::new()
        .route("/giliran", post(ambil))
        .route("/giliran/{no}", get(cari))
        .route("/giliran/terkini", get(terkini)) // selepas {no}, dan tetap dijumpai
        .route("/admin/giliran", delete(kosongkan))
        .with_state(kaunter)
}

async fn cari(State(k): State<Arc<Kaunter>>, Path(no): Path<usize>) -> Result<Json<Tiket>, Ralat> {
    let tiket = k.tiket.lock().unwrap();
    let nama = no.checked_sub(1).and_then(|i| tiket.get(i)).ok_or(Ralat::TiadaTiket(no))?;
    Ok(Json(Tiket { no, nama: nama.clone() }))
}

impl<S: Send + Sync> FromRequestParts<S> for Admin {
    type Rejection = Ralat;

    async fn from_request_parts(bahagian: &mut Parts, _: &S) -> Result<Self, Ralat> {
        let betul = bahagian.headers.get("x-kunci").is_some_and(|k| k == "kunci-makmal");
        if betul { Ok(Admin) } else { Err(Ralat::PerluKunci) }
    }
}
```

Yang lain kekal, dengan nama baharu:

| Actix | Axum |
|---|---|
| `Data<Kaunter>` | `State<Arc<Kaunter>>` |
| `HttpResponse::Created().json(x)` | `(StatusCode::CREATED, Json(x))` |
| `impl ResponseError` | `impl IntoResponse` |
| `FromRequest` dengan `Ready<…>` | `FromRequestParts` dengan `async fn` |
| `JsonConfig::error_handler` | extractor sendiri: [Axum, Cabaran 1](axum_guide.md#-cabaran) |

Tugasan 3, 5 dan 6 ialah peraturan perniagaan. Tiada framework yang menulisnya untuk anda. Tugasan 4 juga kekal: Axum pun menolak JSON yang rosak dengan teks biasa.

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.** `workers(3)`, dan setiap pekerja membuat `Data::new(Mutex::new(0))` sendiri. Enam sambungan baharu, seorang demi seorang. Nombor apa yang keluar?

<details><summary>Jawapan</summary>

`1 1 1 2 2 2`, jika sambungan diagihkan sama rata. Sepatutnya 1 hingga 6.
</details>

**2. Pilihan berganda.** Di mana kolam `sqlx` patut dibuat?

- A) dalam setiap handler  B) dalam closure `HttpServer::new`  C) dalam `main`, sebelum `HttpServer::new`  D) dalam middleware

<details><summary>Jawapan</summary>

**C.** Dengan B, bilangan sambungan didarab dengan bilangan pekerja, dan MySQL menolak sambungan pada waktu sibuk.
</details>

**3. Cari bug.** `.app_data(Tetapan::baca())`, dengan handler yang menerima `web::Data<Tetapan>`.

<details><summary>Jawapan</summary>

Jenisnya berbeza. Setiap permintaan memberi 500. Tulis `.app_data(web::Data::new(Tetapan::baca()))`, dengan `Data` itu dibuat di luar kilang.
</details>

**4. Betulkan.** Log masuk mengambil 300 ms kerana Argon2, dan seluruh laman terasa perlahan pada pukul 8 pagi.

<details><summary>Jawapan</summary>

`web::block(move || sahkan(&kata, &hash)).await`. Tanpanya, setiap log masuk membekukan satu pekerja.
</details>

**5. Terangkan.** Kenapa `curl` berkali-kali menunjukkan pepijat kaunter, tetapi menekan "muat semula" dalam pelayar mungkin tidak?

<details><summary>Jawapan</summary>

Setiap `curl` membuka sambungan baharu, yang mungkin pergi ke pekerja lain. Pelayar mengekalkan sambungan, jadi ia sentiasa bertemu pekerja yang sama.
</details>

**6. Senario.** Projek lama anda dalam Actix berfungsi dengan baik. Seseorang mencadangkan menulis semula dalam Axum "supaya moden". Apa jawapan anda?

<details><summary>Jawapan</summary>

Tanya masalah apa yang diselesaikan. Logik perniagaan sepatutnya tidak bergantung pada framework: [Struktur Aplikasi](struktur_aplikasi.md). Jika ia sudah terpisah, pertukaran itu murah, dan boleh ditangguhkan. Jika belum, pisahkan dahulu.
</details>

---

# 📌 Intipati

- Closure `HttpServer::new` ialah kilang. Ia dipanggil sekali bagi setiap pekerja.
- Buat keadaan **di luar**, dan `clone` di dalam.
- `Data` yang tertinggal ialah 500, bukan ralat compile. Uji setiap laluan.
- Laluan pertama yang sepadan menang. Satu awalan, satu `scope`.
- Kerja berat pergi ke `web::block`.
- `wrap` terakhir berjalan dahulu.
- Nama fail yang dimuat naik ialah input penyerang.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Prepared Statement](ps.md) | **Seterusnya:** simpan tiket dalam pangkalan data |
| [Axum](axum_guide.md) | idea yang sama, dengan semakan compile |
| [Multithreading](multithreading.md) | `Arc`, `Mutex` dan *poison* |
| [Async](async.md) | kenapa menyekat itu mahal |
| [Unit Testing](unit_testing.md) | ujian integrasi |
| [Deployment](deployment.md) | jalankan sebagai servis |

---

# 📋 Rujukan Pantas: Actix Web

| Mahu | Tulis |
|---|---|
| pelayan | `HttpServer::new(move \|\| App::new().app_data(d.clone()).configure(laluan)).bind("127.0.0.1:8080")?.run().await` |
| laluan | `.route("/x/{id}", web::get().to(f))` |
| kumpulan | `web::scope("/api").configure(laluan)` |
| dua kaedah | `web::resource("/x").route(web::get().to(a)).route(web::post().to(b))` |
| nilai laluan | `id: web::Path<u32>`, `id.into_inner()` |
| JSON masuk / keluar | `web::Json<T>` |
| keadaan | `web::Data<T>` |
| status | `HttpResponse::Created().json(x)` |
| ubah hala | `HttpResponse::SeeOther().insert_header(("location", "/")).finish()` |
| ralat | `impl ResponseError`: `status_code` dan `error_response` |
| 404 sendiri | `.default_service(web::to(tiada))` |
| middleware | `.wrap(from_fn(f))` |
| kerja berat | `web::block(\|\| …).await` |
| ujian | `test::init_service(App::new().configure(laluan)).await` |

---

*Pelawat kelapan menekan butang. Pekerja ketiga menjawab: nombor 8.* 🦀
