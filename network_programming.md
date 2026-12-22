# 🌐 Networking: Satu Hantar, Berapa Terima?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Async/Await Asas](async.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan kenapa satu `write` bukan satu `read`
> - tanda sempadan mesej, dengan had saiz
> - kesan sambungan yang mati secara senyap
> - layan ramai klien, termasuk yang diam
> - pilih antara TCP, UDP, HTTP, WebSocket dan gRPC
> - panggil API dengan `reqwest`: had masa, status, satu `Client`
> - terangkan apa yang disemak oleh TLS
> - baca dan betulkan 5 ralat rangkaian
>
> ➡️ **Seterusnya:** [Axum Guide](axum_guide.md) · 🔗 **Berkaitan:** [Axum Guide](axum_guide.md), [Async Rust Lanjutan](async_rust_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi TCP, UDP, had masa rangkaian, klien HTTP (`reqwest`) dan TLS.
> Pelayan HTTP, WebSocket dan SSE → [Axum](axum_guide.md). `spawn`, `select!` dan `Semaphore` → [Async](async.md). Tutup pelayan dengan sopan, dan reverse proxy → [Deployment](deployment.md).
>
> Output daripada rustc 1.100.1, edition 2024, `tokio` 1, `reqwest` 0.13. Semua contoh bercakap dengan diri sendiri melalui `127.0.0.1`, jadi anda tidak memerlukan Internet. Setiap program dijalankan pada Windows 11 dan pada Ubuntu. Ralat pengkompil ialah petikan.

---

## 🎬 Senario: `BAYAR 100` + `BAYAR 200` = ?

Sebuah kaunter menghantar arahan bayaran kepada pelayan. Dua `write`, jadi pelayan akan menerima dua mesej. Ia berfungsi sepanjang minggu semasa ujian.

```rust
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::thread;

fn main() -> std::io::Result<()> {
    let pendengar = TcpListener::bind("127.0.0.1:0")?;
    let alamat = pendengar.local_addr()?;

    let kaunter = thread::spawn(move || {
        let mut strim = TcpStream::connect(alamat).unwrap();
        strim.write_all(b"BAYAR 100\n").unwrap();
        strim.write_all(b"BAYAR 200\n").unwrap();
    });
    kaunter.join().unwrap(); // pelayan sibuk sebentar

    let (mut strim, _) = pendengar.accept()?;
    let mut buf = [0; 12];
    loop {
        let n = strim.read(&mut buf)?;
        println!("{n:>2} bait: {:?}", String::from_utf8_lossy(&buf[..n]));
        if n == 0 {
            return Ok(());
        }
    }
}
```

```text
12 bait: "BAYAR 100\nBA"
 8 bait: "YAR 200\n"
 0 bait: ""
```

Tiada bait yang hilang, dan susunannya betul. Tetapi **sempadan mesej sudah tiada**. Satu `write` boleh sampai sebagai separuh `read`, atau sebagai sebahagian daripada `read` yang sama dengan mesej lain.

TCP menghantar **aliran bait**, bukan mesej. Itu satu daripada dua perkara yang mengejutkan semua orang. Yang kedua: apabila rangkaian putus, selalunya **tiada siapa memberitahu anda**. Bab ini tentang kedua-duanya.

> 🐘 **Dari PHP:** `file_get_contents('https://…')` dan `curl` menyembunyikan semua ini. Strim PHP pun ada had masa lalai (`default_socket_timeout`, 60 saat). Dalam Rust, had masa ialah tugas anda.

## 🤔 Fikir Dulu

1. `write_all` memulangkan `Ok(())`. Adakah pelayan di sebelah sana sudah menerima data itu?
2. Klien menyambung, kemudian kabelnya dicabut. Berapa lama `read()` menunggu?
3. `reqwest` menerima `404 Not Found`. Adakah `send().await?` memberi ralat?

<details>
<summary>💡 Jawapan</summary>

1. Belum tentu. Data itu baru masuk ke penimbal sistem operasi anda. [Bab 3](#ok-bukan-bermaksud-sampai).
2. Selama-lamanya, jika anda tidak menetapkan had. [Bab 3](#bab-3-had-masa-dan-kematian-senyap-).
3. Tidak. Pelayan menjawab, jadi permintaan itu "berjaya". [Bab 6](#404-bukan-err).
</details>

## 🗺️ Visual: Aliran, Bukan Bungkusan

```text
  klien                      TCP                          pelayan
  write "BAYAR 100\n" ─┐
                       ├─►  B A Y A R _ 1 0 0 \n B A Y A R _ 2 0 0 \n
  write "BAYAR 200\n" ─┘    └──────── read ─────────┘└───── read ─────┘
                               12 bait                  8 bait

  klien                      UDP                          pelayan
  send "satu" ───────►  [ satu ]  ───────────────────►  recv "satu"
  send "dua"  ───────►  [ dua  ]  ────── ✗ hilang
  send "tiga" ───────►  [ tiga ]  ───────────────────►  recv "tiga"
```

## 📌 Analogi: Paip dan Poskad

| Dunia sebenar | Rangkaian |
|---|---|
| Tuang dua gelas air ke dalam paip. Di hujung sana, tiada "gelas" | TCP |
| Letak **botol bertanda** di dalam paip | *framing*: baris baharu, atau panjang di depan |
| Poskad: setiap satu utuh, mungkin hilang, mungkin tidak ikut giliran | UDP |
| Telefon senyap: dia berfikir, atau talian putus? | sebab adanya had masa |
| Sampul berlak dengan nama penerima | TLS |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Siapa boleh menyambung ke pelayan saya? |
| 2 | Di mana satu mesej berakhir? |
| 3 | Bagaimana jika sebelah sana senyap? |
| 4 | Bagaimana melayan ramai klien? |
| 5 | Bila UDP? |
| 6 | Bagaimana memanggil API orang lain? |
| 7 | Apa yang TLS semak? |
| 8 | Protokol mana untuk projek saya? |

---

# BAB 1: Alamat, Port, Pintu 🚪

```rust
use std::net::{IpAddr, SocketAddr, TcpListener, TcpStream, ToSocketAddrs};

fn main() -> std::io::Result<()> {
    let pendengar = TcpListener::bind("127.0.0.1:0")?; // port 0: "beri saya mana-mana yang kosong"
    let alamat: SocketAddr = pendengar.local_addr()?;
    println!("port diberi: {}", alamat.port() != 0);

    println!("bind sekali lagi: {:?}", TcpListener::bind(alamat).map_err(|e| e.kind()).err());

    drop(pendengar);
    println!("tiada pendengar:  {:?}", TcpStream::connect(alamat).map_err(|e| e.kind()).err());

    // Nama → alamat. Ini bertanya kepada sistem operasi, dan boleh menyekat
    let jumpa = ("localhost", 80).to_socket_addrs()?.any(|a| a.ip().is_loopback());
    println!("localhost: {jumpa}");
    println!("{:?}", "localhost".parse::<IpAddr>()); // `parse` tidak bertanya DNS
    Ok(())
}
```

```text
port diberi: true
bind sekali lagi: Some(AddrInUse)
tiada pendengar:  Some(ConnectionRefused)
localhost: true
Err(AddrParseError(Ip))
```

| `bind` kepada | Siapa boleh menyambung |
|---|---|
| `127.0.0.1:3000` | program pada komputer yang sama sahaja |
| `0.0.0.0:3000` | sesiapa yang boleh sampai ke komputer itu |
| `[::1]:3000` | komputer yang sama, melalui IPv6 |

Mula dengan `127.0.0.1`. `0.0.0.0` membuka pintu ke rangkaian. Ia diperlukan dalam bekas Docker, dan pada pelayan ia biasanya tidak diperlukan jika [reverse proxy](deployment.md) berada di depan.

**`localhost` boleh bermaksud dua alamat.** Pada Windows kami, ia memberi `[::1]` dahulu, kemudian `127.0.0.1`. `TcpStream::connect` mencuba kesemuanya. Pelayan yang hanya `bind` pada satu daripadanya tidak kelihatan melalui yang lain.

---

# BAB 2: Di Mana Mesej Berakhir? ✂️

Dua cara menanda sempadan (*framing*):

| | Baris | Panjang di depan |
|---|---|---|
| Rupa | `BAYAR 100\n` | `00 00 00 09` `BAYAR 100` |
| Isi | teks tanpa `\n` | apa-apa bait |
| Boleh ditaip dengan tangan | ya | tidak |
| Digunakan oleh | SMTP, Redis (sebahagian), log | HTTP/2, protokol pangkalan data |

Untuk baris, `BufReader` sudah tahu caranya:

```rust
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::thread;

const HAD: u64 = 64;

/// `None` di hujung sambungan.
fn baca_baris(r: &mut impl BufRead) -> io::Result<Option<String>> {
    let mut baris = String::new();
    let n = r.by_ref().take(HAD).read_line(&mut baris)?;
    match baris.strip_suffix('\n') {
        _ if n == 0 => Ok(None),
        Some(isi) => Ok(Some(isi.trim_end_matches('\r').to_string())),
        None => Err(io::Error::new(io::ErrorKind::InvalidData, "baris terputus atau terlalu panjang")),
    }
}

fn main() -> io::Result<()> {
    let pendengar = TcpListener::bind("127.0.0.1:0")?;
    let alamat = pendengar.local_addr()?;
    let kaunter = thread::spawn(move || {
        let mut strim = TcpStream::connect(alamat).unwrap();
        for cebisan in ["BAYAR 1", "00\nBAYAR 200\r\nBA", "YAR 300\n", &"x".repeat(500)] {
            strim.write_all(cebisan.as_bytes()).unwrap();
        }
    });

    let (strim, _) = pendengar.accept()?;
    let mut pembaca = BufReader::new(strim);
    loop {
        match baca_baris(&mut pembaca) {
            Ok(Some(baris)) => println!("{baris:?}"),
            Ok(None) => break,
            Err(e) => {
                println!("ralat: {e}");
                break;
            }
        }
    }
    kaunter.join().unwrap();
    Ok(())
}
```

```text
"BAYAR 100"
"BAYAR 200"
"BAYAR 300"
ralat: baris terputus atau terlalu panjang
```

- **`BufReader` mengumpul cebisan** sehingga ia menemui `\n`. Buat **satu** `BufReader` bagi setiap sambungan. Yang kedua akan kehilangan bait yang sudah disimpan oleh yang pertama.
- **`take(HAD)` bukan pilihan.** Tanpa had, `read_line` membaca sehingga `\n` muncul. Klien yang tidak pernah menghantar `\n` akan memenuhkan memori anda.
- **Selepas satu bingkai rosak, tutup sambungan itu.** Anda tidak lagi tahu di mana mesej seterusnya bermula.
- `read_exact(&mut buf)` ialah pasangannya untuk protokol berpanjang: ia menunggu sehingga `buf` penuh. Anda akan menulisnya dalam [Makmal](#-makmal-pelayan-kaunter).

---

# BAB 3: Had Masa dan Kematian Senyap ⏳

```rust
use std::io::{ErrorKind, Read};
use std::net::{TcpListener, TcpStream};
use std::time::Duration;

fn main() -> std::io::Result<()> {
    let pendengar = TcpListener::bind("127.0.0.1:0")?;
    let mut klien = TcpStream::connect(pendengar.local_addr()?)?;
    let (pelayan, _) = pendengar.accept()?;
    let mut buf = [0; 64];

    // Pelayan hidup, tetapi tidak berkata apa-apa
    klien.set_read_timeout(Some(Duration::from_millis(100)))?;
    let e = klien.read(&mut buf).unwrap_err();
    println!("had masa: {}", matches!(e.kind(), ErrorKind::TimedOut | ErrorKind::WouldBlock));

    drop(pelayan); // pelayan menutup sambungan
    println!("ditutup:  {:?}", klien.read(&mut buf)?);
    Ok(())
}
```

```text
had masa: true
ditutup:  0
```

**Semak kedua-dua jenis.** Had masa yang sama memberi `TimedOut` pada Windows, dan `WouldBlock` pada Linux.

`Ok(0)` bermaksud sebelah sana sudah selesai menghantar. Ia bukan "tiada data buat masa ini". Gelung yang mengabaikan `Ok(0)` akan berpusing pada 100% CPU.

| Apa yang berlaku | Apa yang anda nampak |
|---|---|
| Tiada program pada port itu | `ConnectionRefused` |
| Firewall membuang paket | `connect` menunggu berpuluh saat. Guna `connect_timeout` |
| Nama salah | ralat daripada `to_socket_addrs`, dengan teks yang berbeza bagi setiap OS |
| Sebelah sana menutup | `read` memberi `Ok(0)` |
| Proses sebelah sana mati mengejut | `ConnectionReset`, atau `Ok(0)` |
| Kabel dicabut, komputer padam | **tiada apa-apa**. Hanya had masa yang akan memberitahu anda |

Kami mengukur satu perbezaan lagi: sambungan ke port `127.0.0.1` yang tertutup ditolak dalam 0.05 ms pada Ubuntu, dan dalam **2 saat** pada Windows, kerana Windows mencuba semula sendiri.

## `Ok` Bukan Bermaksud Sampai

```rust
use std::io::Write;
use std::net::{TcpListener, TcpStream};
use std::time::Duration;

fn main() -> std::io::Result<()> {
    let pendengar = TcpListener::bind("127.0.0.1:0")?;
    let mut klien = TcpStream::connect(pendengar.local_addr()?)?;
    let (pelayan, _) = pendengar.accept()?;
    drop(pelayan); // pelayan sudah tiada
    std::thread::sleep(Duration::from_millis(100));

    println!("bayaran pertama: {}", klien.write_all(b"BAYAR 100\n").is_ok());
    std::thread::sleep(Duration::from_millis(100));
    println!("bayaran kedua:   {}", klien.write_all(b"BAYAR 200\n").is_ok());
    Ok(())
}
```

```text
bayaran pertama: true
bayaran kedua:   false
```

Bayaran pertama "berjaya" dihantar kepada pelayan yang sudah tiada. `write` hanya menyerahkan bait kepada sistem operasi. **Satu-satunya bukti ialah balasan** daripada aplikasi di sebelah sana: "BAYAR 100 diterima".

## Cuba Semula, dengan Berhati-hati

Balasan tidak sampai. Adakah bayaran itu diproses? Anda **tidak tahu**. Mungkin permintaan yang hilang, atau mungkin balasannya.

| Permintaan | Cuba semula? |
|---|---|
| "Beri baki akaun 42" | Ya. Dua kali sama seperti sekali (*idempotent*) |
| "Tetapkan alamat kepada X" | Ya |
| "Tolak RM100" | **Tidak**, kecuali setiap permintaan membawa ID unik, dan pelayan menolak ID yang sudah diproses |

Kemudian, tiga peraturan untuk gelung itu: ada **had** kali, tunggu yang **berganda** (1 s, 2 s, 4 s), dan sedikit **rawak** supaya seribu klien tidak kembali serentak. Jangan cuba semula ralat yang tidak akan sembuh, seperti `404` atau kata laluan salah.

---

# BAB 4: Ramai Klien 👥

Pelayan yang melayan seorang demi seorang akan tersekat pada klien pertama yang diam. Dua penyelesaian:

| | Satu *thread* setiap sambungan | Tokio |
|---|---|---|
| Kod | `std` sahaja, mudah | `async` |
| Beratus sambungan | baik | baik |
| Beribu sambungan yang kebanyakannya diam | mahal | itulah tujuannya |

```rust
use std::io;
use std::sync::Arc;
use std::time::Duration;
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::Semaphore;
use tokio::time::timeout;

const SABAR: Duration = Duration::from_millis(200);

async fn layan(mut strim: TcpStream) -> io::Result<()> {
    let (baca, mut tulis) = strim.split();
    let mut pembaca = BufReader::new(baca);
    loop {
        let mut baris = String::new();
        // Had masa DAN had saiz bagi setiap baris
        let n = timeout(SABAR, (&mut pembaca).take(1024).read_line(&mut baris)).await??;
        if n == 0 {
            return Ok(());
        }
        timeout(SABAR, tulis.write_all(baris.to_uppercase().as_bytes())).await??;
    }
}

async fn pelayan(pendengar: TcpListener) {
    let tempat = Arc::new(Semaphore::new(100)); // paling banyak 100 klien serentak
    loop {
        let izin = tempat.clone().acquire_owned().await.expect("semaphore tidak ditutup");
        let Ok((strim, dari)) = pendengar.accept().await else { continue };
        tokio::spawn(async move {
            if let Err(e) = layan(strim).await {
                println!("pelayan: {} diputuskan: {:?}", dari.ip(), e.kind());
            }
            drop(izin);
        });
    }
}

#[tokio::main]
async fn main() -> io::Result<()> {
    let pendengar = TcpListener::bind("127.0.0.1:0").await?;
    let alamat = pendengar.local_addr()?;
    tokio::spawn(pelayan(pendengar));

    let mut diam = TcpStream::connect(alamat).await?; // menyambung, kemudian tidak berkata apa-apa

    let mut rajin = BufReader::new(TcpStream::connect(alamat).await?);
    rajin.write_all(b"apa khabar\n").await?;
    let mut balas = String::new();
    rajin.read_line(&mut balas).await?;
    println!("rajin: {balas:?}");
    drop(rajin);

    println!("diam:  {:?}", diam.read(&mut [0; 8]).await?);
    Ok(())
}
```

```text
rajin: "APA KHABAR\n"
pelayan: 127.0.0.1 diputuskan: TimedOut
diam:  0
```

- **`.await??`**: lapisan pertama ialah had masa, lapisan kedua ialah ralat I/O. [Ralat 5](#ralat-5-timeout-membungkus-result) menunjukkan apa yang berlaku jika anda terlupa satu.
- **Ralat satu klien berakhir dalam tugasnya sendiri.** `unwrap()` di dalam `layan` hanya mematikan tugas itu, tetapi `?` dalam gelung `accept` mematikan pelayan.
- **`accept` pun boleh gagal**, contohnya apabila proses kehabisan pemegang fail. Jangan keluar daripada gelung. Pelayan sebenar menunggu sebentar sebelum mencuba lagi.
- **`Semaphore`** menghalang satu lakaran serangan yang mudah: buka sambungan sehingga memori habis.

---

# BAB 5: UDP: Poskad 📮

```rust
use std::net::UdpSocket;
use std::time::Duration;

fn main() -> std::io::Result<()> {
    let penerima = UdpSocket::bind("127.0.0.1:0")?;
    penerima.set_read_timeout(Some(Duration::from_millis(500)))?;
    let sensor = UdpSocket::bind("127.0.0.1:0")?;

    for bacaan in ["suhu=27.5", "suhu=27.6"] {
        sensor.send_to(bacaan.as_bytes(), penerima.local_addr()?)?;
    }

    let mut buf = [0; 1500];
    for _ in 0..2 {
        let (n, dari) = penerima.recv_from(&mut buf)?;
        println!("{:?} dari {}", String::from_utf8_lossy(&buf[..n]), dari.ip());
    }

    drop(penerima);
    // Tiada siapa mendengar
    println!("{:?}", sensor.send_to(b"suhu=27.7", "127.0.0.1:9")?);
    Ok(())
}
```

```text
"suhu=27.5" dari 127.0.0.1
"suhu=27.6" dari 127.0.0.1
9
```

Dua `send`, dua `recv`: sempadan dikekalkan. Tetapi hantaran terakhir kepada port yang kosong pun memberi `Ok(9)`.

| | TCP | UDP |
|---|---|---|
| Sampai? | ya, atau ralat akhirnya | mungkin |
| Mengikut susunan? | ya | mungkin tidak |
| Dua kali? | tidak | boleh berlaku |
| Sempadan mesej | tiada | ada |
| Guna untuk | hampir semua perkara | bacaan sensor, DNS, suara dan video langsung |

- **Datagram yang lebih besar daripada `buf`** dipotong senyap pada Linux. Pada Windows, `recv_from` memberi ralat. Beri `buf` yang cukup besar.
- Kekalkan isi di bawah kira-kira 1,200 bait. Yang lebih besar mungkin dipecahkan dalam perjalanan, dan satu serpihan yang hilang membuang semuanya.
- **Alamat pengirim boleh dipalsukan.** Jangan guna `dari` sebagai bukti identiti.
- Jika anda mula menambah nombor turutan dan hantar semula di atas UDP, berhenti. Itu TCP, atau QUIC.

---

# BAB 6: Klien HTTP dengan reqwest 📥

```bash
cargo add reqwest --features json
cargo add tokio --features full
cargo add serde --features derive
```

```rust
use axum::{Json, Router, http::StatusCode, routing::get};
use serde::{Deserialize, Serialize};
use std::time::Duration;

#[derive(Debug, Serialize, Deserialize)]
struct Pekerja {
    nama: String,
}

/// API orang lain, untuk contoh ini.
async fn api_palsu() -> std::io::Result<String> {
    let app = Router::new()
        .route("/pekerja/1", get(|| async { Json(Pekerja { nama: "Siti".into() }) }))
        .route("/lambat", get(|| async { tokio::time::sleep(Duration::from_secs(5)).await }))
        .fallback(|| async { (StatusCode::NOT_FOUND, "tiada di sini") });
    let pendengar = tokio::net::TcpListener::bind("127.0.0.1:0").await?;
    let alamat = pendengar.local_addr()?;
    tokio::spawn(async move { axum::serve(pendengar, app).await });
    Ok(format!("http://{alamat}"))
}

async fn cari(klien: &reqwest::Client, url: String) -> Result<Pekerja, reqwest::Error> {
    klien.get(url).send().await?.error_for_status()?.json().await
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let asas = api_palsu().await?;
    let klien = reqwest::Client::builder()
        .connect_timeout(Duration::from_secs(3))
        .timeout(Duration::from_millis(500)) // seluruh permintaan, termasuk membaca isi
        .build()?;

    println!("{:?}", cari(&klien, format!("{asas}/pekerja/1")).await?);

    let e = cari(&klien, format!("{asas}/pekerja/9")).await.unwrap_err();
    println!("status {:?}, had masa {}", e.status(), e.is_timeout());

    let e = cari(&klien, format!("{asas}/lambat")).await.unwrap_err();
    println!("status {:?}, had masa {}", e.status(), e.is_timeout());

    // Tanpa error_for_status
    let r = klien.get(format!("{asas}/pekerja/9")).send().await?;
    println!("{} → {}", r.status(), r.json::<Pekerja>().await.unwrap_err().is_decode());
    Ok(())
}
```

```text
Pekerja { nama: "Siti" }
status Some(404), had masa false
status None, had masa true
404 Not Found → true
```

## 404 Bukan `Err`

`send().await?` gagal hanya jika **tiada jawapan**: sambungan ditolak, had masa, TLS. `404` dan `500` ialah jawapan. Tanpa `error_for_status()`, anda akan cuba menghurai halaman ralat sebagai `Pekerja`, dan mesejnya bercakap tentang JSON, bukan tentang 404.

Jika API itu menghantar butiran ralat dalam isi, semak `status()` dahulu, kemudian baca isi mengikut jenis yang sesuai.

## Lima Tabiat

1. **Satu `Client` untuk seluruh program.** Ia menyimpan kumpulan sambungan. `reqwest::get(…)` membuat yang baharu setiap kali. `clone()` murah.
2. **Sentiasa tetapkan `timeout`.** `reqwest` tiada had keseluruhan secara lalai.
3. **Jangan cetak ralat mentah kepada pengguna.** Ia mengandungi URL penuh, mungkin dengan token dalam pertanyaan. `e.without_url()` membuangnya.
4. **Bina pertanyaan dengan `.query(&[…])`**, bukan `format!`. Ia meng-*encode* `&` dan ruang. Dalam 0.13, tambah ciri `query`. (`.form` pula memerlukan ciri `form`.)
5. **Hadkan apa yang anda baca.** `.json()` dan `.bytes()` memuatkan seluruh isi ke memori. Untuk fail besar, baca `chunk().await?` dalam gelung, tulis setiap satu ke fail, dan berhenti jika jumlahnya melebihi had.

> 🔒 **URL daripada pengguna ialah pintu masuk.** "Beri kami URL gambar profil" membolehkan orang luar menyuruh **pelayan anda** membuka `http://127.0.0.1:6379/`, atau alamat dalaman yang lain. Serangan ini dinamakan SSRF. Terima hanya hos dalam senarai yang anda tulis, dan matikan ubah hala dengan `redirect(Policy::none())`, kerana hos yang dibenarkan boleh mengubah hala ke alamat dalaman.

---

# BAB 7: TLS: Siapa di Sebelah Sana? 🔐

TLS melakukan **dua** perkara: menyulitkan data, dan membuktikan identiti pelayan. Orang selalu lupa yang kedua.

```rust
use std::error::Error;
use std::sync::Arc;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio_rustls::TlsAcceptor;
use tokio_rustls::rustls::ServerConfig;
use tokio_rustls::rustls::pki_types::PrivateKeyDer;

/// Pelayan HTTPS dengan sijil yang ia tandatangani sendiri, untuk nama "localhost".
async fn pelayan() -> Result<(u16, String), Box<dyn Error>> {
    let sijil = rcgen::generate_simple_self_signed(vec!["localhost".to_string()])?;
    let kunci = PrivateKeyDer::try_from(sijil.signing_key.serialize_der())?;
    let kripto = Arc::new(tokio_rustls::rustls::crypto::aws_lc_rs::default_provider());
    let tetapan = ServerConfig::builder_with_provider(kripto)
        .with_safe_default_protocol_versions()?
        .with_no_client_auth()
        .with_single_cert(vec![sijil.cert.der().clone()], kunci)?;
    let penerima = TlsAcceptor::from(Arc::new(tetapan));

    let pendengar = tokio::net::TcpListener::bind("127.0.0.1:0").await?;
    let port = pendengar.local_addr()?.port();
    tokio::spawn(async move {
        while let Ok((strim, _)) = pendengar.accept().await {
            if let Ok(mut tls) = penerima.accept(strim).await {
                let _ = tls.read(&mut [0; 1024]).await;
                let _ = tls.write_all(b"HTTP/1.1 200 OK\r\ncontent-length: 5\r\n\r\nrahsa").await;
                let _ = tls.shutdown().await;
            }
        }
    });
    Ok((port, sijil.cert.pem()))
}

/// Punca sebenar berada di hujung rantai `source()`.
fn punca(e: &dyn Error) -> String {
    match e.source() {
        Some(dalam) => punca(dalam),
        None => e.to_string().chars().take(46).collect(),
    }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let (port, pem) = pelayan().await?;
    let url = format!("https://localhost:{port}/");

    println!("{}", punca(&reqwest::get(&url).await.unwrap_err()));

    let sijil = reqwest::Certificate::from_pem(pem.as_bytes())?;
    let klien = reqwest::Client::builder().tls_certs_merge([sijil]).build()?;
    println!("{:?}", klien.get(&url).send().await?.text().await?);

    // Sijil dipercayai, nama tidak sepadan
    let salah = klien.get(format!("https://127.0.0.1:{port}/")).send().await.unwrap_err();
    println!("nama salah ditolak: {}", punca(&salah).starts_with("invalid peer certificate"));
    Ok(())
}
```

```text
invalid peer certificate: UnknownIssuer
"rahsa"
nama salah ditolak: true
```

| Mesej | Maksud | Betulkan |
|---|---|---|
| `UnknownIssuer` | tiada siapa yang anda percayai menandatangani sijil itu | tambah sijil CA **itu** pada klien |
| nama tidak sah | sijil untuk hos lain | guna nama yang ada dalam sijil |
| `Expired` | sijil tamat, atau jam komputer salah | perbaharui, atau betulkan jam |

**Jangan guna `tls_danger_accept_invalid_certs(true)`.** Ia masih menyulitkan data, tetapi sesiapa di tengah jalan boleh menjadi "pelayan". Dalam pembangunan pun, tambah sijil itu seperti di atas. Tetapan sementara itulah yang sampai ke production.

Untuk **pelayan** anda sendiri, cara biasa ialah membiarkan nginx, Caddy atau IIS memegang sijil, dan aplikasi mendengar pada `127.0.0.1`: [Deployment](deployment.md).

---

# BAB 8: Pilih Protokol ⚖️

| Keperluan | Pilih |
|---|---|
| Pelayar web, aplikasi mudah alih, rakan niaga | HTTP dan JSON: [Axum](axum_guide.md) |
| Pelayan menolak kemas kini kepada pelayar | SSE. Dua hala: WebSocket. Kedua-duanya dalam [Axum](axum_guide.md) |
| Banyak servis dalaman, kontrak yang ketat, strim | gRPC (`tonic`): jenis dijana daripada fail `.proto` |
| Kerja yang mesti selesai walaupun penerima sedang mati | baris gilir: [Redis](redis_integration.md) |
| Peranti lama dengan protokol sendiri | TCP mentah, seperti bab ini |
| Bacaan yang cepat basi | UDP |

Jangan cipta protokol sendiri jika HTTP mencukupi. HTTP sudah ada framing, had masa, cache, log, pemampatan dan alat nyahpepijat.

---
# 🔬 Di Bawah Tabir

## Ke Mana Perginya `write`?

```text
  aplikasi anda        kernel anda            rangkaian          kernel sana         aplikasi sana
  ─────────────        ───────────            ─────────          ───────────         ─────────────
  write_all(…) ───►  penimbal hantar  ───►  segmen, ACK,  ───►  penimbal terima ───► read(…)
       │                    │              hantar semula               │
       └─ Ok(()) di sini    └─ penuh? write menunggu                  └─ penuh? penghantar diperlahankan
```

- `Ok(())` diberi sebaik sahaja bait masuk ke penimbal **pertama**.
- Kernel bebas menggabungkan atau memecahkan. Sebab itulah sempadan `write` hilang.
- Jika aplikasi sana tidak membaca, kedua-dua penimbal penuh, dan `write` anda **tersekat**. Itulah tekanan balik (*backpressure*). Sebab itu juga `write` memerlukan had masa.

## `TcpStream` ialah Satu Nombor

`TcpStream` hanya memegang pemegang soket daripada OS. `drop` menutupnya, seperti [fail](file_operations.md). `Read` dan `Write` dilaksanakan untuk `&TcpStream` juga, jadi dua *thread* boleh berkongsi satu sambungan: satu membaca, satu menulis.

`try_clone()` membuat pemegang kedua kepada sambungan yang **sama**. Sambungan itu ditutup hanya apabila kedua-duanya dilepaskan. Untuk menamatkan arah penghantaran sahaja, panggil `shutdown(Shutdown::Write)`.

## Kenapa Kadang-kadang Lewat 40 ms?

Kernel boleh menahan segmen kecil sebentar, dengan harapan dapat menggabungkannya (algoritma Nagle). Protokol yang bertukar mesej kecil pergi balik boleh terasa lambat. `set_nodelay(true)` mematikannya. Lebih baik lagi: bina seluruh bingkai dalam satu `Vec<u8>`, kemudian panggil `write_all` **sekali**.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: `BufReader` Mengambil Strim

```rust,compile_fail,E0382
use std::io::{BufRead, BufReader, Write};
use std::net::TcpStream;

fn layan(mut strim: TcpStream) -> std::io::Result<()> {
    let mut pembaca = BufReader::new(strim);
    let mut baris = String::new();
    pembaca.read_line(&mut baris)?;
    strim.write_all(baris.as_bytes())
}

fn main() {
    let _ = layan;
}
```

```text
error[E0382]: borrow of moved value: `strim`
 --> src\main.rs:8:5
  |
4 | fn layan(mut strim: TcpStream) -> std::io::Result<()> {
  |          --------- move occurs because `strim` has type `TcpStream`, which does not implement the `Copy` trait
5 |     let mut pembaca = BufReader::new(strim);
  |                                      ----- value moved here
...
8 |     strim.write_all(baris.as_bytes())
  |     ^^^^^ value borrowed here after move
```

**Betulkan:** `BufReader::new(&strim)`, kemudian `(&strim).write_all(…)`. `&TcpStream` boleh membaca dan menulis. Untuk dua *thread*, guna `try_clone()`.

## Ralat 2: `write_all` Tidak Dijumpai

```rust,compile_fail,E0599
use std::net::TcpStream;

fn main() -> std::io::Result<()> {
    let mut strim = TcpStream::connect("127.0.0.1:7878")?;
    strim.write_all(b"BAYAR 100\n")?;
    Ok(())
}
```

```text
error[E0599]: no method named `write_all` found for struct `TcpStream` in the current scope
   --> src\main.rs:5:11
    |
  5 |     strim.write_all(b"BAYAR 100\n")?;
    |           ^^^^^^^^^
    = help: items from traits can only be used if the trait is in scope
help: trait `Write` which provides `write_all` is implemented but not in scope; perhaps you want to import it
    |
  1 + use std::io::Write;
```

**Kenapa:** `write_all` milik trait `Write`. **Betulkan:** `use std::io::Write;`. Untuk Tokio pula, `use tokio::io::AsyncWriteExt;`.

## Ralat 3: Teks Bukan Bait

```rust,compile_fail,E0308
use std::io::Write;
use std::net::TcpStream;

fn main() -> std::io::Result<()> {
    let mut strim = TcpStream::connect("127.0.0.1:7878")?;
    strim.write_all("BAYAR 100\n")?;
    Ok(())
}
```

```text
error[E0308]: mismatched types
   --> src\main.rs:6:21
    |
  6 |     strim.write_all("BAYAR 100\n")?;
    |           --------- ^^^^^^^^^^^^^ expected `&[u8]`, found `&str`
    |           |
    |           arguments to this method are incorrect
help: consider adding a leading `b`
    |
  6 |     strim.write_all(b"BAYAR 100\n")?;
    |                     +
```

**Betulkan:** `b"BAYAR 100\n"`, atau `teks.as_bytes()`. Rangkaian hanya kenal bait. `writeln!(strim, "BAYAR {jumlah}")` pun boleh, tetapi ia mungkin memanggil `write` beberapa kali.

## Ralat 4: Terlupa `.await`

```rust,compile_fail,E0277
use tokio::net::TcpStream;

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let strim = TcpStream::connect("127.0.0.1:7878")?;
    println!("{:?}", strim.peer_addr());
    Ok(())
}
```

```text
error[E0277]: the `?` operator can only be applied to values that implement `Try`
 --> src\main.rs:5:17
  |
5 |     let strim = TcpStream::connect("127.0.0.1:7878")?;
  |                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ the `?` operator cannot be applied to type `impl Future<Output = Result<tokio::net::TcpStream, std::io::Error>>`
help: consider `await`ing on the `Future`
  |
5 |     let strim = TcpStream::connect("127.0.0.1:7878").await?;
  |                                                     ++++++
```

**Kenapa:** `connect` dalam Tokio memulangkan `Future`, bukan `Result`. **Betulkan:** `.await?`.

## Ralat 5: `timeout` Membungkus `Result`

```rust,compile_fail,E0599
use std::time::Duration;
use tokio::io::AsyncWriteExt;
use tokio::net::TcpStream;
use tokio::time::timeout;

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let mut strim = timeout(Duration::from_secs(3), TcpStream::connect("127.0.0.1:7878")).await?;
    strim.write_all(b"BAYAR 100\n").await?;
    Ok(())
}
```

```text
error[E0599]: the method `write_all` exists for enum `Result<tokio::net::TcpStream, std::io::Error>`, but its trait bounds were not satisfied
   --> src\main.rs:9:11
    |
  9 |     strim.write_all(b"BAYAR 100\n").await?;
    |           ^^^^^^^^^ method cannot be called on `Result<tokio::net::TcpStream, std::io::Error>` due to unsatisfied trait bounds
help: consider using `Result::expect` to unwrap the `tokio::net::TcpStream` value, panicking if the value is a `Result::Err`
    |
  9 |     strim.expect("REASON").write_all(b"BAYAR 100\n").await?;
    |          +++++++++++++++++
```

**Kenapa:** satu `?` membuka had masa. Di dalamnya masih ada `Result` daripada `connect`.

**Betulkan:** `.await??`. Cadangan pengkompil (`expect`) akan compile, tetapi pelayan yang mati akan menjadi panik dalam program anda.

---

# ❓ Apa Jadi Kalau…?

| Soalan | Jawapan |
|---|---|
| …`bind` memberi `AddrInUse`? | Program lain, atau salinan lama program anda, masih memegang port itu. |
| …`bind` pada port 80 memberi `PermissionDenied`? | Pada Linux, port di bawah 1024 memerlukan keizinan khas. Guna reverse proxy. |
| …saya guna `write` dan bukan `write_all`? | Ia boleh menulis sebahagian sahaja. Clippy menolaknya: `unused_io_amount`. |
| …saya panggil `std::net` di dalam `async fn`? | *Thread* Tokio itu tersekat sepanjang masa menunggu: [Async Lanjutan](async_rust_guide.md). |
| …berfungsi dengan `127.0.0.1`, gagal dari komputer lain? | `bind("127.0.0.1")`, atau firewall. |
| …dua proses memerlukan port yang sama dalam ujian? | Guna port 0, dan baca `local_addr()`. |
| …mesej perlu dirahsiakan pada LAN sendiri? | Guna TLS juga. "Rangkaian dalaman" bukan penyulitan. |

---

# 🏗️ Makmal: Pelayan Kaunter

Protokol kaunter itu ditulis semula: 4 bait panjang, kemudian isi. Pelayan membalas dalam huruf besar. Kod permulaan berfungsi untuk satu klien yang sopan pada rangkaian yang sempurna.

## Kod Permulaan

`cargo new kaunter`, kemudian `src/main.rs`. Tiada crate tambahan:

```rust
//! Protokol: 4 bait panjang (big-endian), kemudian isi. Pelayan membalas isi itu dalam huruf besar.
use std::io::{self, Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::thread;
use std::time::{Duration, Instant};

/// Isi paling panjang yang diterima, dalam bait.
const HAD: usize = 1024;
/// Klien yang diam selama ini diputuskan.
const SABAR: Duration = Duration::from_millis(600);

fn tulis_mesej(w: &mut impl Write, isi: &[u8]) -> io::Result<()> {
    w.write(isi)?;
    Ok(())
}

/// `None`: klien menutup sambungan dengan sopan, di antara dua mesej.
fn baca_mesej(r: &mut impl Read) -> io::Result<Option<Vec<u8>>> {
    let mut buf = vec![0; HAD];
    let n = r.read(&mut buf)?;
    buf.truncate(n);
    Ok(Some(buf))
}

fn layan(mut strim: TcpStream) -> io::Result<()> {
    let _ = SABAR;
    while let Some(isi) = baca_mesej(&mut strim)? {
        tulis_mesej(&mut strim, &isi.to_ascii_uppercase())?;
    }
    Ok(())
}

fn pelayan(pendengar: TcpListener) {
    while let Ok((strim, _)) = pendengar.accept() {
        if layan(strim).is_err() {
            return;
        }
    }
}

/// Cuba sehingga `kali` kali. Tunggu `mula`, kemudian dua kali ganda setiap kali.
fn cuba<T>(kali: u32, mula: Duration, mut kerja: impl FnMut() -> io::Result<T>) -> io::Result<T> {
    let _ = (kali, mula);
    kerja()
}

/// Rangkaian yang teruk: satu bait setiap kali.
struct Sebait<T>(T);
impl<T: Read> Read for Sebait<T> {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        let n = buf.len().min(1);
        self.0.read(&mut buf[..n])
    }
}
impl<T: Write> Write for Sebait<T> {
    fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
        self.0.write(&buf[..buf.len().min(1)])
    }
    fn flush(&mut self) -> io::Result<()> {
        self.0.flush()
    }
}

fn hidupkan() -> SocketAddr {
    let pendengar = TcpListener::bind("127.0.0.1:0").unwrap();
    let alamat = pendengar.local_addr().unwrap();
    thread::spawn(move || pelayan(pendengar));
    alamat
}

/// Hantar satu bingkai yang betul, dan tunggu balasan tidak lebih daripada 300 ms.
fn tanya(alamat: SocketAddr, isi: &str) -> io::Result<String> {
    let mut strim = TcpStream::connect(alamat)?;
    strim.set_read_timeout(Some(Duration::from_millis(300)))?;
    strim.write_all(&(isi.len() as u32).to_be_bytes())?;
    strim.write_all(isi.as_bytes())?;
    let mut balas = vec![0; 4 + isi.len()];
    strim.read_exact(&mut balas)?;
    Ok(String::from_utf8_lossy(&balas[4..]).into_owned())
}

fn main() {
    let jenis = |bait: &[u8]| baca_mesej(&mut Sebait(bait)).map_err(|e| e.kind());

    let mut wayar = Sebait(Vec::new());
    for isi in ["bayar 100", "", "bayar 200"] {
        tulis_mesej(&mut wayar, isi.as_bytes()).unwrap();
    }
    let mut terima = Sebait(wayar.0.as_slice());
    let mesej: Vec<_> = (0..4).map(|_| baca_mesej(&mut terima).ok().flatten()).collect();

    let rosak = hidupkan();
    TcpStream::connect(rosak).unwrap().write_all(b"GET / HTTP/1.1\r\n\r\n").unwrap();
    thread::sleep(Duration::from_millis(50));
    let selepas_rosak = tanya(rosak, "apa khabar");

    let sibuk = hidupkan();
    let mut diam = TcpStream::connect(sibuk).unwrap();
    diam.set_read_timeout(Some(Duration::from_secs(2))).unwrap();
    thread::sleep(Duration::from_millis(50));
    let orang_lain = tanya(sibuk, "saya dahulu");
    let diputuskan = diam.read(&mut [0; 1]);

    let gagal = |jenis: io::ErrorKind, sembuh_pada: u32| {
        let (mut n, mula) = (0, Instant::now());
        let hasil = cuba(4, Duration::from_millis(20), || {
            n += 1;
            if n < sembuh_pada { Err(io::Error::from(jenis)) } else { Ok(n) }
        });
        (hasil.ok(), n, mula.elapsed() >= Duration::from_millis(60))
    };

    let semakan = [
        (
            "mesej sampai utuh, sebait demi sebait",
            mesej == [Some(b"bayar 100".to_vec()), Some(vec![]), Some(b"bayar 200".to_vec()), None],
        ),
        (
            "panjang palsu ditolak",
            jenis(&[255, 255, 255, 255, 1]) == Err(io::ErrorKind::InvalidData)
                && jenis(&[0, 0, 4, 1]) == Err(io::ErrorKind::InvalidData),
        ),
        (
            "putus di tengah mesej ialah ralat",
            jenis(&[]) == Ok(None)
                && jenis(&[0, 0]) == Err(io::ErrorKind::UnexpectedEof)
                && jenis(&[0, 0, 0, 5, b'a', b'b']) == Err(io::ErrorKind::UnexpectedEof),
        ),
        ("klien rosak tidak menjatuhkan pelayan", selepas_rosak.is_ok_and(|b| b == "APA KHABAR")),
        (
            "klien diam tidak menghalang orang lain, dan diputuskan",
            orang_lain.is_ok_and(|b| b == "SAYA DAHULU") && matches!(diputuskan, Ok(0)),
        ),
        (
            "cuba semula: ada had, dan hanya jika berbaloi",
            gagal(io::ErrorKind::ConnectionRefused, 3) == (Some(3), 3, true)
                && gagal(io::ErrorKind::TimedOut, 99) == (None, 4, true)
                && gagal(io::ErrorKind::PermissionDenied, 3) == (None, 1, false),
        ),
    ];
    for (nama, ok) in &semakan {
        println!("[{}] {nama}", if *ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
}
```

```text
[ ] mesej sampai utuh, sebait demi sebait
[ ] panjang palsu ditolak
[ ] putus di tengah mesej ialah ralat
[ ] klien rosak tidak menjatuhkan pelayan
[ ] klien diam tidak menghalang orang lain, dan diputuskan
[ ] cuba semula: ada had, dan hanya jika berbaloi
0/6 lulus
```

## Tugasan

Ubah lima fungsi itu. Jangan ubah pemeriksa.

1. **`tulis_mesej`** dan **`baca_mesej`**: 4 bait `u32` big-endian, kemudian isi. Pemeriksa memberi satu bait setiap kali.
2. **`baca_mesej`**: panjang melebihi `HAD` ialah `InvalidData`. Semak sebelum memperuntukkan memori.
3. **`baca_mesej`**: putus sebelum bait pertama ialah `Ok(None)`. Putus selepas itu ialah `UnexpectedEof`.
4. **`pelayan`**: ralat satu klien tidak menghentikan gelung.
5. **`layan`** dan **`pelayan`**: klien yang diam tidak menghalang orang lain, dan diputuskan selepas `SABAR`.
6. **`cuba`**: ada had kali, tunggu berganda, dan berhenti segera bagi ralat yang tidak akan sembuh.

<details>
<summary>💡 Petunjuk 1: membaca dengan tepat</summary>

`read_exact` mengisi seluruh penimbal, atau memberi `UnexpectedEof`. Tetapi ia tidak dapat membezakan "tiada mesej lagi" daripada "separuh mesej". Baca bait **pertama** dengan `read`, dan semak `0`.
</details>

<details>
<summary>💡 Petunjuk 2: klien diam</summary>

`thread::spawn` bagi setiap sambungan, dan `set_read_timeout` di permulaan `layan`. Had masa menjadi `Err`, `?` keluar daripada `layan`, dan `drop` menutup sambungan.
</details>

<details>
<summary>💡 Petunjuk 3: cuba</summary>

Gelung `1..kali` untuk percubaan yang boleh gagal, dan satu panggilan terakhir di luar gelung. Ralat percubaan terakhir itulah yang dipulangkan.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan lima fungsi itu:

```rust,ignore
fn tulis_mesej(w: &mut impl Write, isi: &[u8]) -> io::Result<()> {
    let panjang = u32::try_from(isi.len()).map_err(|_| io::ErrorKind::InvalidInput)?;
    let mut bingkai = panjang.to_be_bytes().to_vec();
    bingkai.extend_from_slice(isi);
    w.write_all(&bingkai)
}

/// `None`: klien menutup sambungan dengan sopan, di antara dua mesej.
fn baca_mesej(r: &mut impl Read) -> io::Result<Option<Vec<u8>>> {
    let mut kepala = [0; 4];
    if r.read(&mut kepala[..1])? == 0 {
        return Ok(None);
    }
    r.read_exact(&mut kepala[1..])?;

    let panjang = u32::from_be_bytes(kepala) as usize;
    if panjang > HAD {
        // Semak SEBELUM memperuntukkan memori
        return Err(io::Error::new(io::ErrorKind::InvalidData, format!("mesej {panjang} bait")));
    }
    let mut isi = vec![0; panjang];
    r.read_exact(&mut isi)?;
    Ok(Some(isi))
}

fn layan(mut strim: TcpStream) -> io::Result<()> {
    strim.set_read_timeout(Some(SABAR))?;
    strim.set_write_timeout(Some(SABAR))?;
    while let Some(isi) = baca_mesej(&mut strim)? {
        tulis_mesej(&mut strim, &isi.to_ascii_uppercase())?;
    }
    Ok(())
}

fn pelayan(pendengar: TcpListener) {
    for strim in pendengar.incoming() {
        let Ok(strim) = strim else { continue };
        thread::spawn(move || {
            let _ = layan(strim); // satu klien gagal: log di sini, dan teruskan
        });
    }
}

/// Cuba sehingga `kali` kali. Tunggu `mula`, kemudian dua kali ganda setiap kali.
fn cuba<T>(kali: u32, mula: Duration, mut kerja: impl FnMut() -> io::Result<T>) -> io::Result<T> {
    use io::ErrorKind::{ConnectionRefused, ConnectionReset, TimedOut, WouldBlock};
    let mut tunggu = mula;
    for _ in 1..kali {
        match kerja() {
            Err(e) if matches!(e.kind(), ConnectionRefused | ConnectionReset | TimedOut | WouldBlock) => {
                thread::sleep(tunggu);
                tunggu *= 2;
            }
            siap => return siap, // berjaya, atau ralat yang tidak akan sembuh
        }
    }
    kerja()
}
```

```text
[x] mesej sampai utuh, sebait demi sebait
[x] panjang palsu ditolak
[x] putus di tengah mesej ialah ralat
[x] klien rosak tidak menjatuhkan pelayan
[x] klien diam tidak menghalang orang lain, dan diputuskan
[x] cuba semula: ada had, dan hanya jika berbaloi
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **`baca_mesej` menerima `impl Read`**, bukan `TcpStream`. Sebab itu ia boleh diuji dengan tatasusunan bait, tanpa rangkaian. Pemeriksa `Sebait` mencipta rangkaian paling teruk di dunia dalam sepuluh baris.
- **Klien rosak itu menghantar HTTP.** `GET ` dibaca sebagai panjang 1,195,725,856 bait. Tanpa had, pelayan memperuntukkan 1.1 GB untuk satu pelayar yang tersesat.
- **Satu had masa menyelesaikan dua masalah**: klien yang diam, dan komputer yang dicabut kabelnya.
- `cuba` tidak tahu apa-apa tentang rangkaian. Ia menerima apa-apa `FnMut` yang memulangkan `io::Result`.

## 🏆 Cabaran

1. Tukar `pelayan` kepada Tokio, dengan `Semaphore` dari [Bab 4](#bab-4-ramai-klien-).
2. Tambah ID permintaan 8 bait di depan setiap mesej. Pelayan mengingati ID yang sudah diproses, dan memulangkan balasan yang sama.
3. Tambah rawak pada masa menunggu dalam `cuba`.
4. Klien menghantar satu bait setiap 500 ms. `SABAR` tidak pernah tercapai. Bagaimana anda menghadkan **seluruh mesej**?
5. Tulis proksi TCP: terima sambungan, sambung ke pelayan lain, dan salin kedua-dua arah dengan `tokio::io::copy_bidirectional`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

`cargo add tokio --features full`. `tulis_mesej` dan `cuba` tidak berubah. Kekalkan `baca_mesej` yang lama untuk pemeriksa, dan tambah versi async di sebelahnya:

```rust,ignore
async fn baca_mesej_async(r: &mut (impl AsyncRead + Unpin)) -> io::Result<Option<Vec<u8>>> {
    let mut kepala = [0; 4];
    if r.read(&mut kepala[..1]).await? == 0 {
        return Ok(None);
    }
    r.read_exact(&mut kepala[1..]).await?;
    let panjang = u32::from_be_bytes(kepala) as usize;
    if panjang > HAD {
        return Err(io::Error::new(io::ErrorKind::InvalidData, format!("mesej {panjang} bait")));
    }
    let mut isi = vec![0; panjang];
    r.read_exact(&mut isi).await?;
    Ok(Some(isi))
}

async fn layan(mut strim: tokio::net::TcpStream) -> io::Result<()> {
    while let Some(isi) = timeout(SABAR, baca_mesej_async(&mut strim)).await?? {
        let mut bingkai = Vec::new();
        tulis_mesej(&mut bingkai, &isi.to_ascii_uppercase())?; // Vec pun `Write`
        timeout(SABAR, strim.write_all(&bingkai)).await??;
    }
    Ok(())
}

#[tokio::main]
async fn pelayan(pendengar: TcpListener) {
    pendengar.set_nonblocking(true).unwrap(); // wajib sebelum from_std
    let pendengar = tokio::net::TcpListener::from_std(pendengar).unwrap();
    let tempat = Arc::new(Semaphore::new(100));
    loop {
        let izin = tempat.clone().acquire_owned().await.expect("semaphore tidak ditutup");
        let Ok((strim, _)) = pendengar.accept().await else { continue };
        tokio::spawn(async move {
            let _ = layan(strim).await;
            drop(izin); // tempat dipulangkan selepas klien pergi
        });
    }
}
```

```rust,ignore
use std::sync::Arc;
use tokio::io::{AsyncRead, AsyncReadExt, AsyncWriteExt};
use tokio::sync::Semaphore;
use tokio::time::timeout;
```

`#[tokio::main]` pada fungsi selain `main` menjadikannya fungsi biasa yang membina runtime sendiri. Jadi `hidupkan` masih boleh memanggilnya dalam thread, dan pemeriksa lulus 6/6 tanpa diubah. Dalam program sebenar, letakkannya pada `main` sahaja.

Izin diambil **sebelum** `accept`. Klien ke-101 menunggu dalam barisan sistem operasi, dan tidak menggunakan memori anda. Dengan `Semaphore::new(1)`, klien yang diam menghalang semua orang semula.

</details>

<details><summary>Jawapan 2</summary>

Letakkan ID itu dalam 8 bait pertama **isi**. `tulis_mesej` dan `baca_mesej` tidak perlu tahu tentangnya:

```rust,ignore
type Ingatan = Arc<Mutex<HashMap<u64, Vec<u8>>>>;

/// Isi = 8 bait ID + permintaan. ID yang sama mendapat balasan yang sama, tanpa kerja semula.
fn jawab(ingatan: &Ingatan, isi: &[u8], kerja: impl FnOnce(&[u8]) -> Vec<u8>) -> io::Result<Vec<u8>> {
    let (id, permintaan) = isi.split_first_chunk::<8>().ok_or(io::ErrorKind::InvalidData)?;
    let mut ingatan = ingatan.lock().unwrap();
    let balasan = ingatan.entry(u64::from_be_bytes(*id)).or_insert_with(|| kerja(permintaan));
    Ok([id.as_slice(), balasan].concat())
}
```

Cipta satu `Ingatan::default()` dalam `pelayan`, beri setiap thread satu `clone`, dan dalam `layan`:

```rust,ignore
        tulis_mesej(&mut strim, &jawab(&ingatan, &isi, |p| p.to_ascii_uppercase())?)?;
```

```rust,ignore
    #[test]
    fn id_sama_kerja_sekali() {
        let (ingatan, mut kali) = (Ingatan::default(), 0);
        let isi = [&7u64.to_be_bytes()[..], b"bayar 100"].concat();
        for _ in 0..2 {
            let balas = jawab(&ingatan, &isi, |_| { kali += 1; b"ok".to_vec() }).unwrap();
            assert_eq!(balas[8..], *b"ok");
        }
        assert_eq!(kali, 1);
        assert!(jawab(&ingatan, b"pendek", |_| vec![]).is_err());
    }
```

- Ingatan itu dikongsi oleh **semua** sambungan. Klien yang mencuba semula biasanya datang melalui sambungan baharu.
- Kunci dipegang semasa `kerja`. Jika tidak, dua permintaan dengan ID yang sama boleh lulus semakan itu serentak. Harganya: semua orang menunggu satu kerja yang perlahan. Jika kerja itu lama, beri setiap ID [kuncinya sendiri](interior_mutability.md#-cabaran).
- `tanya` dalam pemeriksa mesti menghantar ID juga, dan melangkau 8 bait dalam balasan.
- Peta ini hanya membesar, dan hilang apabila pelayan dimulakan semula. Untuk wang, simpan ID dalam pangkalan data, dalam **transaksi yang sama** dengan bayaran itu, dan padam yang lama.

</details>

<details><summary>Jawapan 3</summary>

`cargo add rand`, kemudian ganti baris `thread::sleep` dalam `cuba`:

```rust,ignore
                thread::sleep(tunggu + rand::random_range(Duration::ZERO..=tunggu / 2));
```

Apabila pelayan mati, seribu klien gagal pada saat yang sama. Tanpa rawak, mereka kembali serentak selepas 1 s, kemudian 2 s, dan menjatuhkannya semula setiap kali. Rawak menyebarkan mereka.

Rawak itu **ditambah** di atas `tunggu`, jadi masa menunggu paling sedikit tidak berubah, dan pemeriksa (sekurang-kurangnya 60 ms) kekal lulus. Pilihan lain ialah `random_range(Duration::ZERO..=tunggu)` sahaja. Ia menyebarkan klien dengan lebih rata, tetapi seorang klien yang malang boleh menghabiskan semua percubaannya hampir serta-merta.

</details>

<details><summary>Jawapan 4</summary>

`set_read_timeout` mengehadkan setiap `read`, dan setiap bait yang tiba memulakan jam semula. Dengan 1,028 bait dan 500 ms setiap satu, satu mesej boleh memegang thread anda lebih lapan minit. Simpan satu **saat tamat**, dan kira bakinya sebelum setiap `read`:

```rust,ignore
/// Membaca daripada strim, sehingga `tamat` sahaja.
struct Sebelum<'a> {
    strim: &'a mut TcpStream,
    tamat: Instant,
}

impl Read for Sebelum<'_> {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        let baki = self.tamat.saturating_duration_since(Instant::now());
        if baki.is_zero() {
            return Err(io::ErrorKind::TimedOut.into());
        }
        self.strim.set_read_timeout(Some(baki))?;
        self.strim.read(buf)
    }
}

fn layan(mut strim: TcpStream) -> io::Result<()> {
    strim.set_write_timeout(Some(SABAR))?;
    while let Some(isi) = baca_mesej(&mut Sebelum { tamat: Instant::now() + SABAR, strim: &mut strim })? {
        tulis_mesej(&mut strim, &isi.to_ascii_uppercase())?;
    }
    Ok(())
}
```

`baca_mesej` tidak berubah, kerana ia menerima apa-apa `impl Read`. Klien yang perlahan itu kini diputuskan selepas 600 ms, dan pemeriksa kekal 6/6.

- Semakan `is_zero` perlu: `set_read_timeout(Some(Duration::ZERO))` ialah ralat.
- Jam bermula semasa menunggu mesej, jadi masa klien berdiam antara dua mesej turut dikira. Jika klien anda memang lama diam, guna dua had: satu yang panjang untuk bait pertama, dan satu yang pendek selepasnya.
- Dalam Tokio, `timeout(SABAR, baca_mesej_async(…))` (jawapan 1) sudah mengehadkan seluruh mesej. Tiada kod tambahan.

</details>

<details><summary>Jawapan 5</summary>

```rust
use std::net::SocketAddr;
use tokio::io::{copy_bidirectional, AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};

async fn proksi(pendengar: TcpListener, tujuan: SocketAddr) {
    loop {
        let Ok((mut klien, _)) = pendengar.accept().await else { continue };
        tokio::spawn(async move {
            let Ok(mut pelayan) = TcpStream::connect(tujuan).await else { return };
            let _ = copy_bidirectional(&mut klien, &mut pelayan).await; // Ok((naik, turun)) dalam bait
        });
    }
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    // Pelayan sebenar: baca sehingga habis, balas dalam huruf besar
    let belakang = TcpListener::bind("127.0.0.1:0").await?;
    let tujuan = belakang.local_addr()?;
    tokio::spawn(async move {
        let (mut strim, _) = belakang.accept().await.unwrap();
        let mut isi = Vec::new();
        strim.read_to_end(&mut isi).await.unwrap();
        strim.write_all(&isi.to_ascii_uppercase()).await.unwrap();
    });

    let depan = TcpListener::bind("127.0.0.1:0").await?;
    let alamat = depan.local_addr()?;
    tokio::spawn(proksi(depan, tujuan));

    let mut klien = TcpStream::connect(alamat).await?;
    klien.write_all(b"apa khabar").await?;
    klien.shutdown().await?; // habis menulis, tetapi masih membaca
    let mut balas = String::new();
    klien.read_to_string(&mut balas).await?;
    assert_eq!(balas, "APA KHABAR");
    Ok(())
}
```

Proksi itu tidak memahami protokolnya. Ia menyalin bait, jadi ia juga berfungsi untuk pelayan makmal ini. `copy_bidirectional` meneruskan penutupan **satu arah**: apabila klien selesai menulis, pelayan melihat hujung strim, tetapi balasannya masih boleh pulang. Dua `tokio::io::copy` di dalam `select!` akan memotong balasan itu.

Yang masih kurang: had masa untuk `connect`, had bilangan klien, dan had untuk pasangan yang diam. Pelayan di belakang juga melihat alamat **proksi**, bukan alamat klien.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Klien memanggil `write_all` tiga kali. Berapa kali `read` pelayan akan berjaya?

- A) tepat 3  B) sekurang-kurangnya 3  C) paling banyak 3  D) tidak dapat ditentukan

<details><summary>Jawapan</summary>

**D.** Satu `read` boleh mengambil semuanya, dan satu `write` boleh dibaca dalam banyak cebisan.
</details>

**2. Cari bug.**

```rust,ignore
let mut buf = [0; 1024];
strim.read(&mut buf)?;
let teks = String::from_utf8_lossy(&buf);
```

<details><summary>Jawapan</summary>

Tiga bug. Bilangan bait dibuang, jadi `teks` mengandungi ratusan `\0`. Satu `read` mungkin bukan seluruh mesej. Dan `Ok(0)` tidak dikendalikan.
</details>

**3. Betulkan.** Klien API anda memberi "error decoding response body" pada waktu malam.

<details><summary>Jawapan</summary>

Kemungkinan besar API itu menghantar halaman ralat HTML dengan status 502 atau 503. Tambah `error_for_status()?` sebelum `.json()`, dan log status itu.
</details>

**4. Terangkan.** Kenapa `connect_timeout` sahaja tidak cukup?

<details><summary>Jawapan</summary>

Ia hanya meliputi jabat tangan. Pelayan boleh menerima sambungan, kemudian diam. `read` dan `write` memerlukan had masing-masing, atau satu had untuk seluruh permintaan.
</details>

**5. Senario.** Pembayaran RM500 mendapat had masa. Pengguna menekan "Cuba lagi". Apa yang perlu ada sebelum butang itu selamat?

<details><summary>Jawapan</summary>

Satu ID unik yang dijana **sebelum** percubaan pertama, dan dihantar dengan kedua-dua percubaan. Pelayan menyimpannya bersama keputusan. Percubaan kedua dengan ID yang sama memulangkan keputusan pertama, bukan membuat bayaran baharu.
</details>

**6. Betul atau salah?** "Sambungan itu HTTPS, jadi saya boleh abaikan ralat sijil dalam rangkaian pejabat."

<details><summary>Jawapan</summary>

**Salah.** Tanpa semakan sijil, anda menyulitkan data kepada sesiapa sahaja yang menjawab. Tambah sijil CA pejabat pada klien.
</details>

---

# 📌 Intipati

- TCP ialah aliran bait. Anda yang menanda sempadan mesej.
- Setiap bacaan ada **had masa** dan **had saiz**.
- `Ok` daripada `write` bukan resit. Hanya balasan aplikasi ialah bukti.
- `Ok(0)` ialah penamat. Had masa ialah `TimedOut` atau `WouldBlock`.
- Cuba semula hanya apa yang selamat dibuat dua kali.
- `reqwest`: satu `Client`, `timeout`, `error_for_status`.
- TLS membuktikan **siapa**. Jangan matikan semakan itu.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Axum](axum_guide.md) | **Seterusnya:** biar HTTP menguruskan framing |
| [Async](async.md) | `spawn`, `select!`, `Semaphore` |
| [Async Lanjutan](async_rust_guide.md) | pembatalan, dan kod yang menyekat |
| [File Operations](file_operations.md) | `Read`, `Write` dan `BufReader` |
| [Error Handling](error_handling.md) | ralat dengan konteks |
| [Web Security](web_security.md) | sisi pelayan |
| [Deployment](deployment.md) | TLS di reverse proxy, dan tutup dengan sopan |

---

# 📋 Rujukan Pantas: Networking

| Mahu | Tulis |
|---|---|
| dengar | `TcpListener::bind("127.0.0.1:3000")?` |
| port kosong untuk ujian | `bind("127.0.0.1:0")?`, `local_addr()?` |
| sambung dengan had | `TcpStream::connect_timeout(&alamat, d)?` |
| had baca / tulis | `set_read_timeout(Some(d))?`, `set_write_timeout(Some(d))?` |
| baris, dengan had | `pembaca.by_ref().take(HAD).read_line(&mut s)?` |
| tepat n bait | `read_exact(&mut buf)?` |
| u32 ke wayar | `n.to_be_bytes()`, `u32::from_be_bytes(b)` |
| tamat menghantar | `shutdown(Shutdown::Write)?` |
| Tokio: had masa | `timeout(d, kerja).await??` |
| UDP | `send_to(b, alamat)?`, `recv_from(&mut buf)?` |
| GET JSON | `klien.get(u).send().await?.error_for_status()?.json::<T>().await?` |
| POST JSON | `klien.post(u).json(&data).send().await?` |
| token | `.bearer_auth(token)` |
| percaya satu CA | `.tls_certs_merge([Certificate::from_pem(…)?])` |

---

*Di sebelah sana, seseorang mencabut kabel. Pelayan menunggu enam ratus milisaat, menutup sambungan itu, dan terus melayan orang lain.* 🦀
