# ⚡ Async Rust Lanjutan: Apa Berlaku di `.await`?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Async/Await Asas](async.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan `poll`, waker dan *state machine*, dan tulis executor kecil
> - ukur saiz future, dan guna `pin!` atau `Box::pin` apabila perlu
> - bezakan serentak dengan selari: `join!` lawan `spawn`
> - kesan kod yang block, dan tahu had `spawn_blocking`
> - urus banyak task dengan `JoinSet`, aktor dan channel berhad
> - proses senarai panjang dengan `buffered` dan `buffer_unordered`
> - tulis kod yang selamat apabila dibatalkan di mana-mana `.await`
> - tutup pelayan dengan `CancellationToken`, `TaskTracker` dan had masa
> - uji pembatalan dan masa dengan jam palsu
> - baca dan betulkan 5 ralat async lanjutan
>
> ➡️ **Seterusnya:** [File Operations](file_operations.md) · 🔗 **Berkaitan:** [Async/Await Asas](async.md), [Axum Guide](axum_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi apa yang berlaku di belakang `.await`: `poll`, waker, *state machine*, `Pin`, runtime, blocking, `JoinSet`, stream, **pembatalan**, shutdown, dan ujian async.
> Sintaks, `spawn`, `join!`, `select!`, channel, Mutex dan Semaphore → [Async/Await Asas](async.md). Baca bab itu dahulu.
>
> Output daripada rustc 1.100.1, edition 2024, tokio 1.55, Windows 11 64-bit. Program yang lengkap juga dijalankan pada Ubuntu.

---

## 🎬 Senario: Wang Ditolak, Rekod Tiada

Setiap bulan, beberapa pelanggan mengadu: wang mereka ditolak, tetapi sistem kata mereka belum membayar. Log tiada ralat. Tiada panic. Kodnya kelihatan betul: debit, kemudian rekod.

```rust
use std::cell::RefCell;
use tokio::time::{sleep, timeout, Duration};

async fn bayar(log: &RefCell<Vec<String>>, n: u32, lambat: u64) {
    log.borrow_mut().push(format!("debit {n}"));
    sleep(Duration::from_millis(lambat)).await; // pangkalan data
    log.borrow_mut().push(format!("rekod {n}"));
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let log = RefCell::new(Vec::new());
    for (n, lambat) in [(1, 20), (2, 300), (3, 20)] {
        let had = Duration::from_millis(100);
        if timeout(had, bayar(&log, n, lambat)).await.is_err() {
            println!("bayaran {n}: tamat masa");
        }
    }
    println!("{:?}", log.borrow());
}
```

```text
bayaran 2: tamat masa
["debit 1", "rekod 1", "debit 2", "debit 3", "rekod 3"]
```

`debit 2` ada. `rekod 2` tiada, dan tidak akan pernah ada.

Apabila had masa tamat, `timeout` **membuang** future `bayar`. Fungsi itu berhenti di `.await`, dan baris seterusnya tidak wujud lagi. Bukan ralat, bukan panic, bukan `return`. Ia hanya hilang.

Pelayan web tidak memerlukan `timeout` pun untuk ini. Kami menguji axum 0.8: apabila pelanggan menutup sambungan di tengah permintaan, handler itu dibuang di `.await` semasa.

> **Tesis bab ini:** setiap `.await` ialah tempat fungsi anda boleh berhenti **selama-lamanya**. Untuk menulis kod yang selamat, anda perlu tahu siapa yang memegang future itu, dan bila ia dilepaskan.

> 🐘 **Dari PHP:** PHP juga boleh berhenti di tengah skrip apabila pelanggan memutuskan sambungan (`ignore_user_abort`), tetapi biasanya hanya semasa ia cuba menghantar output. Dalam Rust async, ia boleh berlaku di mana-mana `.await`.

> 💡 **Tentang `start_paused`.** Kebanyakan contoh di sini menggunakan jam palsu Tokio: apabila semua task menunggu, jam itu terus melompat ke hadapan. "300 ms" berlalu serta-merta, dan outputnya sama setiap kali. Ia memerlukan feature `test-util`, yang **tidak** termasuk dalam `full`. Ia untuk belajar dan ujian, bukan untuk production.

## 🤔 Fikir Dulu

1. Anda memanggil `kira()` (sebuah `async fn`) dan menyimpan hasilnya. Berapa baris di dalamnya yang sudah berjalan?
2. `tokio::join!(a, b)`, dan kedua-duanya kerja CPU 200 ms. Pada PC dengan 8 teras, berapa lama?
3. `timeout(1s, spawn_blocking(kerja_10_saat))`. Selepas satu saat, adakah kerja itu berhenti?

<details>
<summary>💡 Jawapan</summary>

1. Sifar. [Bab 1](#bab-1-futures-dari-dalam-).
2. Kira-kira 400 ms. `join!` menjalankan kedua-duanya pada **satu** thread. [Bab 3](#join-bukan-selari).
3. Tidak. Anda hanya berhenti menunggunya. [Bab 4](#spawn_blocking-tidak-boleh-dibatalkan).
</details>

## 🗺️ Visual: Siapa Memegang Future?

```text
   async fn bayar()          memanggilnya hanya MEMBINA satu nilai
          │
          ▼
     ┌─────────┐   poll    ┌──────────────┐
     │ future  │ ◄──────── │   executor   │ ◄──── waker: "sudah sedia, tanya lagi"
     │         │ ────────► │              │
     └─────────┘  Pending  └──────────────┘
          │       Ready(v)
          │
   Pemiliknya melepaskannya sebelum Ready?
          │
          ▼
     drop: pemboleh ubah tempatan dibuang,
           baris selepas .await TIDAK berjalan

   Pemilik           Bila ia melepaskan
   ───────────────   ─────────────────────────────────────
   timeout           had masa tamat
   select!           cabang lain menang
   try_join!         cabang lain gagal
   JoinSet           JoinSet dibuang
   axum              pelanggan memutuskan sambungan
   tokio::spawn      hampir tidak pernah (abort, atau runtime tutup)
```

## 📞 Analogi: Kerani dan Buku Nota

| Pejabat | Rust |
|---|---|
| Buku nota dengan penanda muka surat | future: state machine |
| Kerani membuka buku, bekerja, dan menutupnya apabila perlu menunggu | `poll` → `Pending` |
| Loceng "dokumen sudah sampai" | waker |
| Kerani yang tidur di meja sambil menunggu; barisan di belakangnya tidak bergerak | blocking |
| Buku nota dibuang ke tong sampah di tengah-tengah kerja | `drop`: pembatalan |
| Menyerahkan buku itu kepada jabatan lain | `tokio::spawn` |
| "Kaunter tutup. Yang sudah dalam barisan, kami layan." | graceful shutdown |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Apa yang sebenarnya memanggil future? |
| 2 | Apa yang disimpan antara dua `.await`, dan kenapa `Pin`? |
| 3 | Apa yang dilakukan oleh runtime? |
| 4 | Apa yang berlaku jika saya tidak pernah `.await`? |
| 5 | Bagaimana mengurus seribu task? |
| 6 | Bagaimana memproses aliran data, beberapa sekali gus? |
| 7 | Bagaimana kod saya selamat apabila dibatalkan? |
| 8 | Bagaimana menutup pelayan tanpa kehilangan kerja? |
| 9 | Bagaimana menguji semua ini tanpa menunggu? |

---

# BAB 1: Futures dari Dalam 🔬

Future ialah apa-apa yang boleh ditanya "sudah siap?":

```rust,ignore
pub trait Future {
    type Output;
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output>;
}

pub enum Poll<T> {
    Ready(T),
    Pending, // belum; saya akan memanggil waker apabila patut ditanya lagi
}
```

`.await` di dalam `async fn` lain hanyalah meneruskan soalan itu ke dalam. Seseorang di **luar** mesti bertanya dahulu. Orang itu ialah *executor*, dan ia lebih kecil daripada yang anda sangka. Ini satu, tanpa Tokio:

```rust
use std::future::Future;
use std::pin::{pin, Pin};
use std::sync::Arc;
use std::task::{Context, Poll, Wake, Waker};
use std::thread::{self, Thread};

/// Waker kita: bangunkan thread yang sedang tidur.
struct Loceng(Thread);

impl Wake for Loceng {
    fn wake(self: Arc<Self>) {
        self.0.unpark();
    }
}

/// Executor paling kecil: satu future, satu thread.
fn block_on<F: Future>(f: F) -> F::Output {
    let mut f = pin!(f);
    let waker = Waker::from(Arc::new(Loceng(thread::current())));
    let mut cx = Context::from_waker(&waker);
    loop {
        match f.as_mut().poll(&mut cx) {
            Poll::Ready(v) => return v,
            Poll::Pending => {
                println!("executor: Pending, tidur");
                thread::park(); // sehingga loceng berbunyi
            }
        }
    }
}

/// Memberi laluan sekali: Pending pada kali pertama, Ready pada kali kedua.
struct Berehat(bool);

impl Future for Berehat {
    type Output = ();
    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.0 {
            return Poll::Ready(());
        }
        self.0 = true;
        cx.waker().wake_by_ref(); // tanpa baris ini: tidur selama-lamanya
        Poll::Pending
    }
}

async fn kira() -> u32 {
    println!("  kira: mula");
    Berehat(false).await;
    println!("  kira: tengah");
    Berehat(false).await;
    println!("  kira: tamat");
    42
}

fn main() {
    let f = kira();
    println!("future sudah dibuat"); // "mula" belum dicetak
    println!("jawapan {}", block_on(f));
}
```

```text
future sudah dibuat
  kira: mula
executor: Pending, tidur
  kira: tengah
executor: Pending, tidur
  kira: tamat
jawapan 42
```

Tiga perkara yang boleh dilihat di sini:

1. **Memanggil `kira()` tidak menjalankan apa-apa.** Ia hanya membina nilai.
2. **Badan `kira` berjalan sekeping demi sekeping**, setiap kali `poll` dipanggil. Di antaranya, thread itu bebas.
3. **`Pending` ialah janji.** Sesiapa yang memulangkannya mesti mengaturkan supaya waker dipanggil. Jika terlupa, tiada ralat: program itu tidur, dan tidak bangun.

Anda jarang menulis `poll` sendiri. Tetapi apabila sesuatu "tersangkut" dalam production, soalannya sentiasa sama: **siapa yang patut membunyikan loceng?**

---

# BAB 2: Apa yang Disimpan 🧳

## State Machine di Bawah Tabir

Pengkompil menukar setiap `async fn` menjadi satu enum. Setiap `.await` ialah satu keadaan, dan keadaan itu menyimpan semua pemboleh ubah yang masih hidup:

```text
async fn contoh() {                    enum Contoh {
    let a = satu().await;      ──►         TungguSatu { f: Satu },
    let b = dua(&a).await;                 TungguDua  { a: String, f: Dua },
    println!("{a}{b}");                    Tamat,
}                                      }
```

Jadi future mempunyai **saiz**, dan saiznya boleh mengejutkan:

```rust
use std::hint::black_box;
use tokio::time::{sleep, Duration};

async fn kosong() {}

/// Buffer hidup merentasi .await
async fn besar() {
    let buf = [1u8; 4096];
    sleep(Duration::ZERO).await;
    black_box(&buf);
}

/// Buffer hilang sebelum .await
async fn kecil() {
    {
        let buf = [1u8; 4096];
        black_box(&buf);
    }
    sleep(Duration::ZERO).await;
}

/// Isinya di heap
async fn kotak() {
    Box::pin(besar()).await;
}

fn main() {
    println!("kosong  {}", size_of_val(&kosong()));
    println!("besar   lebih 4096? {}", size_of_val(&besar()) > 4096);
    println!("kecil   {}", size_of_val(&kecil()));
    println!("kotak   {}", size_of_val(&kotak()));
}
```

```text
kosong  1
besar   lebih 4096? true
kecil   120
kotak   16
```

(Nombor ini bergantung pada versi rustc dan tokio.)

Future yang memanggil future lain **mengandungi**nya, jadi saiz itu merebak ke atas. Jika anda mendapat *stack overflow* yang pelik dalam kod async, atau setiap sambungan memakan memori yang banyak, cari buffer besar yang hidup merentasi `.await`. Guna `Vec`, blok `{ }`, atau `Box::pin`.

## Pin dan Unpin — Kenapa Future Perlu Dipin

Lihat semula tandatangannya: `self: Pin<&mut Self>`, bukan `&mut self`. Sebabnya ialah kod biasa seperti ini:

```text
async fn baca() {
    let buf = [0u8; 1024];
    let r = &buf;            // r menunjuk ke buf
    io_lain().await;         // kedua-duanya disimpan dalam future
    guna(r);
}

┌──────────── future @ 0x1000 ────────────┐
│  buf  @ 0x1008                          │
│  r  = 0x1008 ──► menunjuk ke DALAM diri │
└─────────────────────────────────────────┘

Pindahkan future itu ke 0x5000, dan r masih 0x1008: menunjuk ke tempat yang salah.
```

Future yang dijana oleh `async` boleh menunjuk ke dalam dirinya sendiri. Jadi, selepas `poll` yang pertama, ia tidak boleh dipindahkan lagi.

- **`Pin<P>`** ialah janji itu, sebagai jenis: "nilai di sebalik `P` tidak akan dipindahkan".
- **`Unpin`** bermaksud "saya tidak kisah dipindahkan". Hampir semua jenis biasa ialah `Unpin`: `i32`, `String`, `Vec`, `Box`.
- Blok `async` dan `tokio::time::Sleep` **bukan** `Unpin`. Itulah maksud ralat [`PhantomPinned cannot be unpinned`](async.md#ralat-5-e0277--phantompinned-cannot-be-unpinned-dalam-select).

Anda hanya memerlukan dua alat:

| Situasi | Alat |
|---|---|
| menunggu future yang **sama** beberapa kali melalui `&mut` (biasanya `select!` dalam gelung) | `let mut f = std::pin::pin!(f);` |
| menyimpan atau memulangkan future yang berlainan jenis | `Box::pin(f)` → `Pin<Box<dyn Future<Output = T> + Send>>` |

```rust
use std::future::Future;
use std::pin::{pin, Pin};
use tokio::time::{sleep, Duration};

async fn harga_a() -> u32 {
    sleep(Duration::from_millis(10)).await;
    250
}

async fn harga_b() -> u32 {
    400
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    // pin!: satu had masa untuk SELURUH gelung, bukan had baharu setiap pusingan
    let mut had = pin!(sleep(Duration::from_millis(100)));
    let mut pusingan = 0;
    loop {
        tokio::select! {
            _ = &mut had => break,
            _ = sleep(Duration::from_millis(30)) => pusingan += 1,
        }
    }
    println!("{pusingan} pusingan sebelum had");

    // Box::pin: tiga jenis future dalam satu Vec
    let kerja: Vec<Pin<Box<dyn Future<Output = u32> + Send>>> =
        vec![Box::pin(harga_a()), Box::pin(harga_b()), Box::pin(async { 100 })];
    let jumlah: u32 = futures::future::join_all(kerja).await.into_iter().sum();
    println!("jumlah {jumlah}");
}
```

```text
3 pusingan sebelum had
jumlah 750
```

## 🧠 Brain Teaser #1

Kenapa `Vec<async block>` gagal compile walaupun kedua-dua blok berbunyi `async { 1 }`?

<details>
<summary>👀 Jawapan</summary>

Setiap blok `async` ialah enum tanpa nama yang tersendiri, sama seperti closure. Dua blok yang sama tulisannya masih dua jenis. [Ralat 4](#ralat-4-e0308--dua-blok-async-dua-jenis).
</details>

---

# BAB 3: Executors dan Runtimes ⚙️

`block_on` kita boleh menjalankan satu future. Runtime sebenar melakukan empat perkara:

| Bahagian | Tugas |
|---|---|
| **Executor** | banyak task dalam satu barisan, pada beberapa thread |
| **Driver I/O** | bertanya OS (epoll, kqueue, IOCP) soket mana yang sudah sedia, dan memanggil waker |
| **Driver masa** | `sleep`, `timeout`, `interval` |
| **Kolam blocking** | thread berasingan untuk `spawn_blocking` (lalai: sehingga 512) |

Rust sendiri tidak membawa runtime. Tokio ialah pilihan biasa. `#[tokio::main]` hanyalah jalan pintas untuk ini:

```rust
fn main() {
    let rt = tokio::runtime::Builder::new_multi_thread()
        .worker_threads(2) //  lalai: bilangan teras CPU
        .thread_name("kantin")
        .enable_all() //       driver I/O dan masa
        .build()
        .expect("gagal membina runtime");

    let nama = rt.block_on(async {
        tokio::spawn(async { std::thread::current().name().map(String::from) }).await.unwrap()
    });
    println!("task berjalan pada thread {nama:?}");
}
```

```text
task berjalan pada thread Some("kantin")
```

| | `multi_thread` (lalai) | `current_thread` |
|---|---|---|
| Thread | satu bagi setiap teras | satu |
| Task yang di-`spawn` | mesti `Send` | mesti `Send` juga (`spawn_local` tidak) |
| Satu task yang block | menahan satu worker | menahan **semuanya** |
| Sesuai untuk | pelayan | alat kecil, ujian |

## `join!` Bukan Selari

`join!` dan `select!` menjalankan semua cabangnya di dalam **satu** task. Satu task berada pada satu thread pada satu masa. Untuk I/O, itu cukup. Untuk CPU, tidak. Dua kerja CPU, build *release*:

| Kod | Masa |
|---|---|
| satu kerja | 193 ms |
| `tokio::join!(kerja, kerja)` | 390 ms |
| dua `tokio::spawn` | 194 ms |

| | `join!`, `select!` | `tokio::spawn` |
|---|---|---|
| Boleh meminjam pemboleh ubah tempatan | ya | tidak: `'static` |
| Berjalan pada teras lain | tidak | ya |
| Pemanggil dibuang | cabangnya dibuang | task **terus berjalan** |

Baris terakhir ialah kunci kepada [Bab 7](#bab-7-cancellation--dibatalkan-di-mana-mana-await-).

## Dua Panic Runtime

Kedua-duanya **compile**, dan gagal semasa berjalan.

```rust,should_panic,noplayground
fn main() {
    futures::executor::block_on(async {
        tokio::time::sleep(std::time::Duration::from_millis(1)).await;
    });
}
```

```text
there is no reactor running, must be called from the context of a Tokio 1.x runtime
```

`sleep` milik Tokio memerlukan driver masa Tokio. Jangan campurkan executor. Ia juga berlaku apabila anda memanggil `tokio::spawn` dari thread biasa: serahkan `Handle::current()` kepada thread itu.

```rust,should_panic,noplayground
#[tokio::main]
async fn main() {
    let rt = tokio::runtime::Runtime::new().unwrap();
    rt.block_on(async {});
}
```

```text
Cannot start a runtime from within a runtime. This happens because a function (like `block_on`) attempted to block the current thread while the thread is being used to drive asynchronous tasks. If you are in an async function, use `.await` on the future instead of blocking on it.
```

Biasanya ini datang daripada pustaka *sync* yang membina runtime sendiri di dalamnya (contohnya `reqwest::blocking`), dipanggil dari dalam handler. Guna versi async-nya, atau `spawn_blocking`.

---

# BAB 4: Blocking Pitfalls 🧱

Executor hanya boleh menukar task di `.await`. Kod yang tidak pernah sampai ke `.await` tidak pernah memberi laluan.

Di sini satu task lain cuba berdenyut setiap 10 ms, semasa kita "menunggu" 300 ms dengan tiga cara:

```rust
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::sync::Arc;
use std::time::Duration;

const LAMA: Duration = Duration::from_millis(300);

/// Berapa kali task lain sempat berjalan semasa `kerja`?
async fn denyutan(kerja: impl Future<Output = ()>) -> u32 {
    let n = Arc::new(AtomicU32::new(0));
    let n2 = Arc::clone(&n);
    let jantung = tokio::spawn(async move {
        loop {
            tokio::time::sleep(Duration::from_millis(10)).await;
            n2.fetch_add(1, Relaxed);
        }
    });
    kerja.await;
    jantung.abort();
    n.load(Relaxed)
}

#[tokio::main(flavor = "current_thread")]
async fn main() {
    let a = denyutan(async { std::thread::sleep(LAMA) }).await;
    let b = denyutan(async { tokio::time::sleep(LAMA).await }).await;
    let c = denyutan(async {
        tokio::task::spawn_blocking(|| std::thread::sleep(LAMA)).await.unwrap();
    })
    .await;

    println!("thread::sleep    {a}");
    println!("tokio sleep      lebih 5? {}", b > 5);
    println!("spawn_blocking   lebih 5? {}", c > 5);
}
```

```text
thread::sleep    0
tokio sleep      lebih 5? true
spawn_blocking   lebih 5? true
```

**Sifar.** Selama 300 ms, tiada task lain berjalan pada thread itu. Dalam pelayan, itu bermakna setiap permintaan lain, setiap `timeout`, dan pemeriksaan kesihatan.

Pada runtime multi-thread, satu task yang block menahan satu worker sahaja. Itu lebih berbahaya, bukan kurang: ia lulus ujian dengan seorang pengguna, dan membeku apabila bilangan permintaan serentak sampai ke bilangan teras.

| Anda ada | Guna |
|---|---|
| `std::thread::sleep` | `tokio::time::sleep` |
| `std::fs`, pustaka DB sync, `bcrypt`/`argon2` | `spawn_blocking` |
| banyak operasi fail kecil | **satu** `spawn_blocking` untuk semuanya ([kenapa](file_operations.md)) |
| CPU berat yang boleh dipecah | Rayon di dalam `spawn_blocking` |
| gelung CPU yang panjang dalam task | `tokio::task::yield_now().await` sekali-sekala |
| `std::sync::Mutex` | dibenarkan, jika kunci dilepaskan **sebelum** `.await` ([Ralat 4](async.md#ralat-4-future-cannot-be-sent-between-threads-safely)) |

Peraturan praktikal daripada Alice Ryhl, penyelenggara Tokio: tidak lebih 10 hingga 100 **mikro**saat antara dua `.await`.

## `spawn_blocking` Tidak Boleh Dibatalkan

```rust
use std::time::{Duration, Instant};
use tokio::time::timeout;

fn main() {
    let rt = tokio::runtime::Runtime::new().unwrap();
    let mula = Instant::now();

    rt.block_on(async {
        let kerja = tokio::task::spawn_blocking(|| {
            std::thread::sleep(Duration::from_millis(400));
            println!("kerja blocking siap juga");
        });
        let hasil = timeout(Duration::from_millis(50), kerja).await;
        println!("tamat masa? {}", hasil.is_err());
    });
    println!("block_on tamat sebelum 300 ms? {}", mula.elapsed().as_millis() < 300);

    drop(rt); // menunggu kerja blocking yang sudah bermula
    println!("runtime ditutup selepas 400 ms? {}", mula.elapsed().as_millis() >= 400);
}
```

```text
tamat masa? true
block_on tamat sebelum 300 ms? true
kerja blocking siap juga
runtime ditutup selepas 400 ms? true
```

`timeout` membuang `JoinHandle`. Thread itu tidak mempunyai `.await`, jadi tiada tempat untuk menghentikannya. Dua akibat:

- **Had masa tidak membebaskan sumber.** Seratus permintaan yang "tamat masa" masih memegang seratus thread.
- **Program anda enggan tutup** sehingga kerja itu siap. `Runtime::shutdown_timeout` memberi hadnya.

Untuk kerja yang panjang, hantar satu `AtomicBool` atau `CancellationToken` ke dalam closure itu dan semak `is_cancelled()` setiap beberapa pusingan.

---

# BAB 5: Banyak Task 👥

## Spawn Banyak Task & Kumpul Hasil

`JoinSet` memegang sekumpulan task, dan memberi hasil mengikut urutan **siap**:

```rust
use tokio::task::JoinSet;
use tokio::time::{sleep, Duration};

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let mut set = JoinSet::new();
    for id in [3u64, 1, 2] {
        set.spawn(async move {
            sleep(Duration::from_millis(id * 10)).await;
            if id == 2 {
                return Err(format!("task {id} gagal"));
            }
            Ok(id * 100)
        });
    }

    while let Some(hasil) = set.join_next().await {
        match hasil {
            Ok(Ok(n)) => println!("siap {n}"),
            Ok(Err(e)) => println!("ralat: {e}"),
            Err(e) if e.is_panic() => println!("task panik"),
            Err(_) => println!("task dibatalkan"),
        }
    }
}
```

```text
siap 100
ralat: task 2 gagal
siap 300
```

Ada **dua** lapisan `Result`: yang luar daripada Tokio (panik atau dibatalkan), yang dalam daripada kod anda.

> ⚠️ `while let Some(Ok(n)) = set.join_next().await` kelihatan kemas. Ia berhenti pada kegagalan **pertama**, kemudian `set` dibuang dan task yang tinggal dibatalkan. Tiada mesej.

## Task Yatim

Siapa yang membuang task apabila pemegangnya hilang?

```rust
use tokio::task::JoinSet;
use tokio::time::{sleep, Duration};

async fn kerja(nama: &str) {
    sleep(Duration::from_millis(5)).await;
    println!("{nama} siap");
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let h = tokio::spawn(kerja("spawn"));
    drop(h); // task terus berjalan, tanpa pemerhati

    let mut set = JoinSet::new();
    set.spawn(kerja("JoinSet"));
    drop(set); // semua task di dalamnya dibatalkan

    sleep(Duration::from_millis(50)).await;
    println!("tamat");
}
```

```text
spawn siap
tamat
```

| | `JoinHandle` dibuang | `JoinSet` dibuang |
|---|---|---|
| Task | terus berjalan | dibatalkan di `.await` seterusnya |
| Panic di dalamnya | dicetak ke stderr, dan tiada siapa yang tahu | – |
| Guna untuk | kerja yang **mesti** siap | kerja yang tidak berguna tanpa pemanggilnya |

Kedua-duanya memerlukan future yang `Send + 'static`: pindahkan data masuk dengan `move`, atau kongsi dengan `Arc`. Ralat yang akan anda jumpa: [E0373](async.md#ralat-3-e0373--task-meminjam-data-tempatan) dan [bukan `Send`](async.md#ralat-4-future-cannot-be-sent-between-threads-safely).

## Aktor: Satu Task, Satu Pemilik

Daripada berkongsi `Arc<Mutex<…>>`, beri data itu kepada **satu** task, dan hantar mesej kepadanya. Jawapan pulang melalui `oneshot`:

```rust
use tokio::sync::{mpsc, oneshot};

enum Pesan {
    Tambah(i32),
    Baki(oneshot::Sender<i32>),
}

async fn akaun(mut rx: mpsc::Receiver<Pesan>) {
    let mut baki = 0; // tiada Mutex: hanya task ini yang menyentuhnya
    while let Some(p) = rx.recv().await {
        match p {
            Pesan::Tambah(n) => baki += n,
            Pesan::Baki(balas) => {
                let _ = balas.send(baki); // penanya mungkin sudah pergi
            }
        }
    }
    println!("akaun ditutup dengan baki {baki}");
}

#[tokio::main]
async fn main() {
    let (tx, rx) = mpsc::channel(8);
    let aktor = tokio::spawn(akaun(rx));

    tx.send(Pesan::Tambah(10)).await.unwrap();
    tx.send(Pesan::Tambah(5)).await.unwrap();
    let (balas, jawapan) = oneshot::channel();
    tx.send(Pesan::Baki(balas)).await.unwrap();
    println!("baki {}", jawapan.await.unwrap());

    drop(tx); // tiada penghantar lagi: recv() memberi None, dan aktor tamat
    aktor.await.unwrap();
}
```

```text
baki 15
akaun ditutup dengan baki 15
```

Aktor mempunyai satu kelebihan yang jarang disebut: apabila **penanya** dibatalkan, aktor tidak. Datanya tidak pernah ditinggalkan separuh berubah.

## Had Keserentakan dan Backpressure

Tiga masalah yang selalu dikelirukan:

| Masalah | Soalan | Alat |
|---|---|---|
| **Had keserentakan** | berapa banyak *serentak*? | [`Semaphore`](async.md#semaphore--hadkan-concurrency), `buffered(n)` |
| **Had kadar** | berapa banyak *sesaat*? | [token bucket](web_security.md#bahagian-8-rate-limiting--brute-force-) |
| **Backpressure** | bagaimana jika pengeluar lebih laju daripada pengguna? | channel **berhad** |

Channel berhad menyelesaikan yang ketiga dengan sendirinya: apabila penuh, `send().await` menunggu.

```rust
use tokio::sync::mpsc;
use tokio::time::{sleep, Duration, Instant};

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let (tx, mut rx) = mpsc::channel(2);
    let mula = Instant::now();

    let pengeluar = tokio::spawn(async move {
        for i in 1..=5 {
            tx.send(i).await.unwrap();
            println!("{:>3} ms: hantar {i}", mula.elapsed().as_millis());
        }
    });

    while rx.recv().await.is_some() {
        sleep(Duration::from_millis(100)).await; // pengguna yang lambat
    }
    pengeluar.await.unwrap();
}
```

```text
  0 ms: hantar 1
  0 ms: hantar 2
  0 ms: hantar 3
100 ms: hantar 4
200 ms: hantar 5
```

Tiga yang pertama terus masuk, walaupun kapasitinya 2: pengguna sudah mengambil satu, dan dua lagi menunggu dalam channel. Selepas itu, pengeluar mengikut rentak pengguna.

`unbounded_channel` tidak pernah menunggu. Ia menyimpan. Jika data datang dari luar, seseorang boleh memenuhkan memori anda.

---

# BAB 6: Streams dan Async Data Flow 🌊

`Iterator` memberi banyak nilai **sekarang**. `Stream` memberi banyak nilai **dari semasa ke semasa**: `s.next().await` memulangkan `Option<T>`.

Kegunaan terbesarnya ialah memproses senarai yang panjang, **beberapa sekali gus**:

```rust
use futures::stream::{self, StreamExt};
use tokio::time::{sleep, Duration, Instant};

async fn ambil(id: u64) -> u64 {
    sleep(Duration::from_millis(if id == 1 { 100 } else { 20 })).await;
    id
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let mula = Instant::now();
    let a: Vec<u64> = stream::iter(1..=6).map(ambil).buffered(3).collect().await;
    println!("buffered           {a:?} {} ms", mula.elapsed().as_millis());

    let mula = Instant::now();
    let b: Vec<u64> = stream::iter(1..=6).map(ambil).buffer_unordered(3).collect().await;
    println!("buffer_unordered   {b:?} {} ms", mula.elapsed().as_millis());
}
```

```text
buffered           [1, 2, 3, 4, 5, 6] 120 ms
buffer_unordered   [2, 3, 4, 5, 6, 1] 100 ms
```

Kedua-duanya tidak pernah menjalankan lebih daripada 3 serentak.

- **`buffered`** mengekalkan urutan input. Hasil yang siap awal menunggu gilirannya, dan masih memegang satu slot. Di sini, id 1 menahan yang lain.
- **`buffer_unordered`** memberi hasil sebaik sahaja siap.

`map(ambil)` tidak memulakan apa-apa: ia hanya membina future. Semuanya berjalan di dalam **satu** task, jadi ia untuk I/O, bukan CPU.

| Sumber | Menjadi stream |
|---|---|
| koleksi | `stream::iter(v)` |
| `mpsc::Receiver` | `tokio_stream::wrappers::ReceiverStream::new(rx)`, atau `while let Some(x) = rx.recv().await` sahaja |
| jam | `IntervalStream`, atau `interval.tick().await` sahaja |
| baris dari pangkalan data | `sqlx::query(…).fetch(&pool)` |

> ⚠️ `futures` dan `tokio_stream` kedua-duanya mempunyai trait `StreamExt`. Import satu sahaja dalam satu fail, atau [`next` akan bertembung](advanced_traits.md#ralat-5-e0034--dua-method-satu-nama).

---
# BAB 7: Cancellation — Dibatalkan di Mana-mana `.await` ✂️

Membatalkan future dalam Rust bermaksud **membuangnya**. Tiada isyarat, tiada exception. Jadi soalan yang patut ditanya untuk setiap `.await` ialah:

> Jika fungsi ini berhenti di sini dan tidak pernah disambung, adakah dunia masih betul?

## Yang Masih Berjalan: `Drop`

Pemboleh ubah tempatan tetap dibuang, jadi `Drop` berjalan:

```rust
use tokio::time::{sleep, timeout, Duration};

struct Kunci(&'static str);

impl Drop for Kunci {
    fn drop(&mut self) {
        println!("kunci {} dilepaskan", self.0);
    }
}

async fn kemas_kini() {
    let _kunci = Kunci("stok");
    println!("mula");
    sleep(Duration::from_secs(10)).await;
    println!("siap"); // tidak dicetak
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let hasil = timeout(Duration::from_secs(1), kemas_kini()).await;
    println!("tamat masa? {}", hasil.is_err());
}
```

```text
mula
kunci stok dilepaskan
tamat masa? true
```

Sebab itulah `MutexGuard`, sambungan dalam *pool* dan transaksi `sqlx` selamat: masing-masing membersihkan diri melalui `Drop`. Transaksi yang tidak sempat `commit` akan di-*rollback*.

Hadnya: `drop` ialah fungsi biasa. **Anda tidak boleh `.await` di dalamnya.** Pembersihan yang memerlukan rangkaian mesti dibuat dalam task lain.

## Tiga Jawapan untuk Senario

| Cara | Bila |
|---|---|
| **Satu transaksi.** Debit dan rekod berjaya bersama, atau tidak langsung. | kedua-duanya dalam pangkalan data yang sama. Sentiasa pilihan pertama. |
| **`tokio::spawn` bahagian yang kritikal.** Membuang `JoinHandle` tidak membuang task. | dua sistem yang berlainan |
| **Idempotency key.** Pemanggil boleh mencuba semula dengan selamat. | sentiasa, untuk wang |

```rust
use std::sync::{Arc, Mutex};
use tokio::time::{sleep, timeout, Duration};

type Log = Arc<Mutex<Vec<String>>>;

async fn bayar(log: Log, n: u32, lambat: u64) {
    let kerja = tokio::spawn(async move {
        log.lock().unwrap().push(format!("debit {n}"));
        sleep(Duration::from_millis(lambat)).await;
        log.lock().unwrap().push(format!("rekod {n}"));
    });
    kerja.await.expect("task bayaran panik");
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let log = Log::default();
    let hasil = timeout(Duration::from_millis(100), bayar(log.clone(), 2, 300)).await;
    println!("tamat masa? {}  {:?}", hasil.is_err(), log.lock().unwrap());

    sleep(Duration::from_secs(1)).await;
    println!("sesaat kemudian  {:?}", log.lock().unwrap());
}
```

```text
tamat masa? true  ["debit 2"]
sesaat kemudian  ["debit 2", "rekod 2"]
```

> ⚠️ **Ini bukan penyelesaian penuh.** Pemanggil masih melihat "tamat masa" untuk bayaran yang kemudiannya **berjaya**. Jika ia mencuba semula, pelanggan ditolak dua kali: sebab itu idempotency key. Dan `spawn` tidak menyelamatkan apa-apa jika proses itu sendiri mati: sebab itu transaksi, dan [penutupan yang teratur](#bab-8-cancellation-dan-graceful-shutdown-).

## `select!` dalam Gelung

Setiap pusingan, `select!` membuang cabang yang kalah. Itu memberi dua pepijat yang klasik.

**Pepijat 1: jam yang sentiasa bermula semula.**

```rust
use tokio::sync::mpsc;
use tokio::time::{interval, sleep, Duration};

fn pengirim() -> mpsc::Receiver<u32> {
    let (tx, rx) = mpsc::channel(8);
    tokio::spawn(async move {
        for i in 0..10 {
            sleep(Duration::from_millis(50)).await;
            let _ = tx.send(i).await;
        }
    });
    rx
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let (mut rx, mut denyut) = (pengirim(), 0);
    loop {
        tokio::select! {
            m = rx.recv() => if m.is_none() { break },
            _ = sleep(Duration::from_millis(120)) => denyut += 1, // Sleep BAHARU setiap pusingan
        }
    }
    println!("sleep dalam gelung: {denyut} denyut");

    let (mut rx, mut denyut) = (pengirim(), 0);
    let mut jam = interval(Duration::from_millis(120)); // hidup di luar gelung
    jam.tick().await; // detik pertama serta-merta
    loop {
        tokio::select! {
            m = rx.recv() => if m.is_none() { break },
            _ = jam.tick() => denyut += 1,
        }
    }
    println!("interval di luar:   {denyut} denyut");
}
```

```text
sleep dalam gelung: 0 denyut
interval di luar:   4 denyut
```

Mesej tiba setiap 50 ms, jadi `sleep(120 ms)` dibuang sebelum sempat tamat, setiap kali. Dalam ujian dengan trafik rendah, ia berfungsi. Dalam production yang sibuk, denyutnya berhenti.

**Pepijat 2: data separuh siap yang hilang.** Jika cabang yang kalah sudah mengumpul sesuatu di dalam dirinya, benda itu dibuang bersama-samanya. Anda akan membetulkan satu dalam makmal.

Istilahnya ialah **cancellation safe**: membuang future itu dan memulakannya semula tidak kehilangan apa-apa. Daripada dokumentasi `tokio::select!`:

| Selamat | Tidak selamat |
|---|---|
| `mpsc::Receiver::recv` | `read_exact`, `read_to_end`, `read_to_string` |
| `broadcast` `recv`, `watch` `changed` | `write_all` |
| `TcpListener::accept` | `Mutex::lock`, `Semaphore::acquire`, `Notify::notified`: hilang **giliran**, bukan data |
| `read`, `write`, `StreamExt::next` | fungsi anda sendiri dengan keadaan tempatan dan lebih daripada satu `.await` |

Peraturannya: simpan keadaan di **luar** `select!`, dan letakkan hanya operasi yang selamat di dalamnya.

Dua butiran lagi:

- **Badan selepas `=>` tidak dibatalkan** oleh cabang lain. Pada masa itu perlumbaan sudah tamat. Anda boleh `.await` di situ.
- `select!` memilih secara **rawak** jika beberapa cabang sedia serentak. `biased;` di baris pertama menjadikannya dari atas ke bawah.

## `try_join!` Juga Membatalkan

```rust
use tokio::time::{sleep, Duration};

async fn cepat_gagal() -> Result<u32, &'static str> {
    sleep(Duration::from_millis(5)).await;
    Err("stok habis")
}

async fn lambat() -> Result<u32, &'static str> {
    sleep(Duration::from_millis(50)).await;
    println!("emel dihantar"); // tidak dicetak
    Ok(1)
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    println!("{:?}", tokio::try_join!(cepat_gagal(), lambat()));
}
```

```text
Err("stok habis")
```

Jika kedua-duanya mesti sampai ke penghujung, guna `join!` dan periksa setiap `Result` selepas itu.

---

# BAB 8: Cancellation dan Graceful Shutdown 🚪

Membunuh proses ialah pembatalan yang paling besar. Penutupan yang teratur mempunyai empat langkah:

```text
1. terima isyarat      Ctrl+C, SIGTERM
2. tutup pintu         jangan terima kerja baharu
3. habiskan baris      tunggu yang sudah bermula
4. had masa            jika terlalu lama, berhenti juga
```

`CancellationToken` memberitahu semua orang. `TaskTracker` tahu bila semuanya selesai:

```rust
use tokio::time::{sleep, timeout, Duration};
use tokio_util::{sync::CancellationToken, task::TaskTracker};

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let henti = CancellationToken::new();
    let task = TaskTracker::new();

    for i in 1..=3u64 {
        let henti = henti.clone();
        task.spawn(async move {
            henti.cancelled().await; // di sini: kerja biasa dalam select!
            sleep(Duration::from_millis(i * 100)).await; // mengemas
            println!("pekerja {i} selesai");
        });
    }

    sleep(Duration::from_millis(10)).await; // … pelayan berjalan …
    henti.cancel();
    task.close(); // tiada task baharu; wait() boleh tamat

    match timeout(Duration::from_millis(250), task.wait()).await {
        Ok(()) => println!("semua selesai"),
        Err(_) => println!("had masa, {} task ditinggalkan", task.len()),
    }
}
```

```text
pekerja 1 selesai
pekerja 2 selesai
had masa, 1 task ditinggalkan
```

Tanpa had masa, satu pekerja yang tersangkut menahan seluruh pelayan, dan pengurus servis akan membunuhnya juga, tanpa mencatat apa-apa.

## Graceful Shutdown — Signal OS

```rust,noplayground
async fn isyarat_tutup() {
    let ctrl_c = async { tokio::signal::ctrl_c().await.expect("tidak dapat mendengar Ctrl+C") };

    #[cfg(unix)]
    let sigterm = async {
        use tokio::signal::unix::{signal, SignalKind};
        signal(SignalKind::terminate()).expect("tidak dapat mendengar SIGTERM").recv().await;
    };
    #[cfg(not(unix))]
    let sigterm = std::future::pending::<()>(); // Windows tiada SIGTERM

    tokio::select! {
        _ = ctrl_c => {}
        _ = sigterm => {}
    }
}
```

Gunakannya sebelum `henti.cancel()`. **SIGTERM** ialah yang dihantar oleh systemd dan Docker; mendengar Ctrl+C sahaja berfungsi di PC anda dan tidak di pelayan.

axum mempunyai pintu yang sama: `axum::serve(…).with_graceful_shutdown(isyarat_tutup())`. Had masa pengurus servis, dan apa yang dilihat oleh pelanggan: [Deployment › Graceful Shutdown](deployment.md#graceful-shutdown).

---

# BAB 9: Testing Async Rust 🧪

Asasnya (`#[tokio::test]`, `start_paused`, task yang tidak ditunggu) ada dalam [Unit Testing › Async Tests](unit_testing.md#bahagian-6-async-tests-). Di sini, tiga perkara khusus.

## Uji Pembatalan

Kebanyakan ujian hanya memeriksa laluan yang siap. Untuk kod yang penting, uji laluan yang **dipotong**. Dengan jam palsu, anda boleh memotong di setiap titik:

```rust
use std::sync::{Arc, Mutex};
use tokio::time::{sleep, timeout, Duration};

type Log = Arc<Mutex<Vec<&'static str>>>;

async fn bayar(log: Log) {
    log.lock().unwrap().push("debit");
    sleep(Duration::from_millis(30)).await;
    log.lock().unwrap().push("rekod");
    sleep(Duration::from_millis(30)).await;
    log.lock().unwrap().push("emel");
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    for had in [10, 40, 70] {
        let log = Log::default();
        let _ = timeout(Duration::from_millis(had), bayar(log.clone())).await;
        let log = log.lock().unwrap();
        let seimbang = log.contains(&"debit") == log.contains(&"rekod");
        println!("dipotong pada {had} ms: {log:?} seimbang? {seimbang}");
    }
}
```

```text
dipotong pada 10 ms: ["debit"] seimbang? false
dipotong pada 40 ms: ["debit", "rekod"] seimbang? true
dipotong pada 70 ms: ["debit", "rekod", "emel"] seimbang? true
```

Dalam ujian sebenar, baris terakhir ialah `assert!(seimbang)`.

## Tunggu Isyarat, Bukan Masa

```rust
#[cfg(test)]
mod tests {
    use tokio::sync::oneshot;

    #[tokio::test]
    async fn tunggu_isyarat() {
        let (tx, rx) = oneshot::channel();
        tokio::spawn(async move {
            // … kerja sebenar …
            tx.send(42).unwrap();
        });
        assert_eq!(rx.await.unwrap(), 42); // bukan sleep(200 ms) dan harap
    }

    /// Lalai #[tokio::test] ialah satu thread. Untuk mencari race, minta lebih.
    #[tokio::test(flavor = "multi_thread", worker_threads = 4)]
    async fn beberapa_thread() {
        let h: Vec<_> = (0..4).map(|i| tokio::spawn(async move { i })).collect();
        let mut jumlah = 0;
        for h in h {
            jumlah += h.await.unwrap();
        }
        assert_eq!(jumlah, 6);
    }
}
```

## Ganti Rangkaian dengan Trait

`async fn` boleh ditulis terus dalam trait sejak Rust 1.75. Dengan generik, tiada crate tambahan diperlukan:

```rust
trait Harga {
    fn ambil(&self, id: u32) -> impl Future<Output = Result<u32, String>> + Send;
}

/// Kod sebenar: generik, jadi ia tidak tahu dengan siapa ia bercakap.
async fn jumlah(h: &impl Harga, id: &[u32]) -> Result<u32, String> {
    let mut n = 0;
    for &i in id {
        n += h.ambil(i).await?;
    }
    Ok(n)
}

struct Palsu;

impl Harga for Palsu {
    async fn ambil(&self, id: u32) -> Result<u32, String> {
        if id == 9 { Err("tiada item 9".into()) } else { Ok(id * 100) }
    }
}

#[tokio::main]
async fn main() {
    println!("{:?}", jumlah(&Palsu, &[1, 2]).await);
    println!("{:?}", jumlah(&Palsu, &[1, 9]).await);
}
```

```text
Ok(300)
Err("tiada item 9")
```

Bentuk `-> impl Future<…> + Send` dalam trait (bukan `async fn`) membolehkan fungsi generik di-`spawn`. `impl`-nya masih boleh ditulis sebagai `async fn`. Untuk `Box<dyn Harga>`, lihat [Ralat 5](#ralat-5-e0038--async-fn-dalam-dyn-trait).

---

# 🔬 Di Bawah Tabir: Dari Soket ke `.await` Anda

```text
soket.read(&mut buf).await
   │
   ├─ poll 1: cuba baca → OS kata "belum ada" → simpan waker, Pending
   │          thread mengambil task lain
   │
   │          … paket tiba …
   │
   ├─ OS (epoll/kqueue/IOCP) memberitahu driver I/O
   ├─ driver memanggil waker → task masuk semula ke barisan
   │
   └─ poll 2: cuba baca → ada data → Ready(n)
              mungkin pada thread yang LAIN
```

Tiga akibat:

- **Task yang menunggu tidak memegang thread.** Ia hanyalah beberapa ratus bait di heap.
- **Task boleh bertukar thread di setiap `.await`** pada runtime multi-thread. Itulah sebabnya future yang di-`spawn` mesti `Send`.
- **Adil hanya jika semua orang memberi laluan.** Tokio tidak boleh merampas thread daripada kod anda. OS boleh; executor tidak. (Tokio memaksa operasinya sendiri memberi laluan sekali-sekala, tetapi gelung CPU anda tidak termasuk.)

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Lima ralat async yang paling biasa (`.await` dalam fungsi biasa, `Send`, `'static`, `Unpin`) ada dalam [Async/Await Asas](async.md#-dari-salah-ke-betul-5-ralat-async-biasa). Ini lima yang seterusnya.

## Ralat 1: E0277 — bukan future

```rust,compile_fail,E0277
fn simpan(n: u32) -> u32 {
    n * 2
}

#[tokio::main]
async fn main() {
    let n = simpan(1).await;
    println!("{n}");
}
```

```text
error[E0277]: `u32` is not a future
 --> src\main.rs:7:23
  |
7 |     let n = simpan(1).await;
  |             --------- ^^^^^ `u32` is not a future
  |             |
  |             this call returns `u32`
  |
  = help: the trait `Future` is not implemented for `u32`
  = note: u32 must be a future or must implement `IntoFuture` to be awaited
  = note: required for `u32` to implement `IntoFuture`
help: remove the `.await`
  |
7 -     let n = simpan(1).await;
7 +     let n = simpan(1);
  |
help: alternatively, consider making `fn simpan` asynchronous
  |
1 | async fn simpan(n: u32) -> u32 {
  | +++++
```

`simpan` ialah fungsi biasa. Biasanya cadangan **pertama** betul: buang `.await`. Jangan jadikan fungsi itu `async` hanya supaya `.await` compile; tanpa I/O di dalamnya, `async` tidak memberi apa-apa.

## Ralat 2: E0733 — rekursi dalam `async fn`

```rust,compile_fail,E0733
async fn jumlah(n: u32) -> u32 {
    if n == 0 { 0 } else { n + jumlah(n - 1).await }
}

#[tokio::main]
async fn main() {
    println!("{}", jumlah(4).await);
}
```

```text
error[E0733]: recursion in an async fn requires boxing
 --> src\main.rs:1:1
  |
1 | async fn jumlah(n: u32) -> u32 {
  | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
2 |     if n == 0 { 0 } else { n + jumlah(n - 1).await }
  |                                ------------------- recursive call here
  |
  = note: a recursive `async fn` call must introduce indirection such as `Box::pin` to avoid an infinitely sized future
```

Future mengandungi future yang ditunggunya ([Bab 2](#state-machine-di-bawah-tabir)). Yang ini mengandungi dirinya, jadi saiznya tiada penghujung: masalah yang sama seperti [jenis rekursif](smart_pointers.md#ralat-1-e0072--jenis-rekursif-tanpa-indirection), dan jawapan yang sama:

```rust
async fn jumlah(n: u32) -> u32 {
    if n == 0 { 0 } else { n + Box::pin(jumlah(n - 1)).await }
}

#[tokio::main]
async fn main() {
    println!("{}", jumlah(4).await);
}
```

```text
10
```

## Ralat 3: E0282 — `?` dalam blok `async`

```rust,compile_fail,E0282
#[tokio::main]
async fn main() {
    let kerja = async {
        let n: u32 = "5".parse()?;
        Ok(n)
    };
    println!("{:?}", kerja.await);
}
```

```text
error[E0282]: type annotations needed
 --> src\main.rs:5:9
  |
5 |         Ok(n)
  |         ^^ cannot infer type of the type parameter `E` declared on the enum `Result`
  |
help: consider specifying the generic arguments
  |
5 |         Ok::<u32, E>(n)
  |           ++++++++++
```

Blok `async` tiada tempat untuk menulis `-> Result<…>`, jadi pengkompil tidak tahu jenis ralatnya. Nyatakan pada `Ok`, atau jadikan ia `async fn`:

```rust
use std::num::ParseIntError;

#[tokio::main]
async fn main() {
    let kerja = async {
        let n: u32 = "5".parse()?;
        Ok::<u32, ParseIntError>(n)
    };
    println!("{:?}", kerja.await);
}
```

```text
Ok(5)
```

## Ralat 4: E0308 — dua blok `async`, dua jenis

```rust,compile_fail,E0308
#[tokio::main]
async fn main() {
    let kerja = vec![async { 1 }, async { 2 }];
    for k in kerja {
        println!("{}", k.await);
    }
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:3:35
  |
3 |     let kerja = vec![async { 1 }, async { 2 }];
  |                      -----        ^^^^^^^^^^^ expected `async` block, found a different `async` block
  |                      |
  |                      the expected `async` block
  |
  = note: expected `async` block `{async block@src\main.rs:3:22: 3:27}`
             found `async` block `{async block@src\main.rs:3:35: 3:40}`
  = note: no two async blocks, even if identical, have the same type
  = help: consider pinning your async block and casting it to a trait object
```

Jika badannya sama dan hanya datanya berbeza, guna satu closure atau satu `async fn`: setiap panggilan memberi jenis yang sama. Jika badannya benar-benar berbeza, `Box::pin` seperti dalam [Bab 2](#pin-dan-unpin--kenapa-future-perlu-dipin).

```rust
#[tokio::main]
async fn main() {
    let kerja: Vec<_> = [1, 2].into_iter().map(|n| async move { n }).collect();
    for k in kerja {
        println!("{}", k.await);
    }
}
```

```text
1
2
```

## Ralat 5: E0038 — `async fn` dalam `dyn Trait`

```rust,compile_fail,E0038
trait Harga {
    async fn ambil(&self, id: u32) -> u32;
}

struct Tetap(u32);

impl Harga for Tetap {
    async fn ambil(&self, id: u32) -> u32 {
        self.0 * id
    }
}

#[tokio::main]
async fn main() {
    let sumber: Vec<Box<dyn Harga>> = vec![Box::new(Tetap(2))];
    println!("{}", sumber[0].ambil(3).await);
}
```

```text
error[E0038]: the trait `Harga` is not dyn compatible
  --> src\main.rs:15:29
   |
15 |     let sumber: Vec<Box<dyn Harga>> = vec![Box::new(Tetap(2))];
   |                             ^^^^^ `Harga` is not dyn compatible
   |
note: for a trait to be dyn compatible it needs to allow building a vtable
      for more information, visit <https://doc.rust-lang.org/reference/items/traits.html#dyn-compatibility>
  --> src\main.rs:2:14
   |
 1 | trait Harga {
   |       ----- this trait is not dyn compatible...
 2 |     async fn ambil(&self, id: u32) -> u32;
   |              ^^^^^ ...because method `ambil` is `async`
   = help: consider moving `ambil` to another trait
   = help: only type `Tetap` implements `Harga`; consider using it directly instead.
```

Setiap `impl` memulangkan future yang berlainan jenis dan saiz, dan `dyn` tidak boleh menyembunyikannya. Pulangkan future yang sudah di-*box*:

```rust
use futures::future::{BoxFuture, FutureExt};

trait Harga: Send + Sync {
    fn ambil(&self, id: u32) -> BoxFuture<'_, u32>;
}

struct Tetap(u32);

impl Harga for Tetap {
    fn ambil(&self, id: u32) -> BoxFuture<'_, u32> {
        async move { self.0 * id }.boxed()
    }
}

#[tokio::main]
async fn main() {
    let sumber: Vec<Box<dyn Harga>> = vec![Box::new(Tetap(2))];
    println!("{}", sumber[0].ambil(3).await);
}
```

```text
6
```

Crate `async-trait` menulis bentuk yang sama untuk anda, dengan satu atribut. Harganya satu alokasi setiap panggilan, yang tidak bermakna di sebelah permintaan rangkaian. Tidak memerlukan `dyn`? Generik, seperti dalam [Bab 9](#ganti-rangkaian-dengan-trait).

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …`timeout` pada fungsi yang menulis dua kali | tulisan kedua mungkin hilang | satu transaksi, atau `spawn` |
| …`sleep` di dalam `select!` di dalam `loop` | jam bermula semula setiap pusingan | `interval`, atau `pin!` di luar |
| …membuang `JoinHandle` | task terus berjalan, dan panicnya tidak dikendalikan | `JoinSet` atau `TaskTracker` |
| …`thread::sleep` dalam handler | satu worker beku | `tokio::time::sleep` |
| …`timeout` pada `spawn_blocking` | kerja itu terus berjalan | bendera yang disemak di dalam |
| …memegang `std::sync::MutexGuard` merentasi `.await` | tidak boleh di-`spawn`, atau deadlock | lepaskan dahulu |
| …`unbounded_channel` untuk data luar | memori naik sehingga proses mati | `channel(n)` |
| …`#[tokio::main]` tanpa `with_graceful_shutdown` | permintaan yang sedang berjalan dipotong | [Bab 8](#bab-8-cancellation-dan-graceful-shutdown-) |

---

# 🏗️ Makmal: Enam Pepijat di `.await`

> ⏱️ Kira-kira sejam. Semuanya berjalan tanpa rangkaian.

Enam fungsi async. Semuanya compile, dan semuanya kelihatan munasabah. Setiap satu kehilangan sesuatu: masa, wang, denyut, data, kerja, atau hasil.

## Kod Permulaan

`cargo new kerani`, kemudian `Cargo.toml`:

```toml
[dependencies]
tokio = { version = "1", features = ["full", "test-util"] }
tokio-util = "0.7"
futures = "0.3"     # untuk Tugasan 1
```

`src/main.rs`:

```rust
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use tokio::sync::mpsc;
use tokio::task::JoinSet;
use tokio::time::{interval, sleep, timeout, Duration, Instant};
use tokio_util::sync::CancellationToken;

type Log = Arc<Mutex<Vec<String>>>;

fn ms(n: u64) -> Duration {
    Duration::from_millis(n)
}

fn catat(log: &Log, teks: String) {
    log.lock().unwrap().push(teks);
}

static AKTIF: AtomicU32 = AtomicU32::new(0);
static PUNCAK: AtomicU32 = AtomicU32::new(0);

/// Pelayan harga. Ia menolak lebih daripada 3 permintaan serentak.
async fn harga(id: u32) -> u32 {
    PUNCAK.fetch_max(AKTIF.fetch_add(1, Relaxed) + 1, Relaxed);
    sleep(ms(if id % 3 == 1 { 60 } else { 40 })).await;
    AKTIF.fetch_sub(1, Relaxed);
    id * 100
}

/// Harga setiap id, mengikut susunan `id`. Paling banyak 3 serentak.
async fn semua_harga(id: Vec<u32>) -> Vec<u32> {
    let mut hasil = Vec::new();
    for i in id {
        hasil.push(harga(i).await);
    }
    hasil
}

/// Setiap debit mesti ada rekodnya, walaupun pemanggil berhenti menunggu.
async fn bayar(log: Log, n: u32, lambat: u64) {
    catat(&log, format!("debit {n}"));
    sleep(ms(lambat)).await; // pangkalan data
    catat(&log, format!("rekod {n}"));
}

/// Terima semua mesej, dan berdenyut setiap 120 ms. Pulangkan (mesej, denyut).
async fn dengar(mut rx: mpsc::Receiver<u32>) -> (u32, u32) {
    let (mut mesej, mut denyut) = (0, 0);
    loop {
        tokio::select! {
            m = rx.recv() => match m {
                Some(_) => mesej += 1,
                None => return (mesej, denyut),
            },
            _ = sleep(ms(120)) => denyut += 1,
        }
    }
}

async fn tiga(rx: &mut mpsc::Receiver<u32>) -> Vec<u32> {
    let mut kumpulan = Vec::new();
    while kumpulan.len() < 3 {
        match rx.recv().await {
            Some(n) => kumpulan.push(n),
            None => break,
        }
    }
    kumpulan
}

/// Simpan dalam kumpulan tiga, atau apa yang ada setiap 100 ms.
/// Tiada nombor boleh hilang.
async fn simpan_berkumpulan(mut rx: mpsc::Receiver<u32>) -> Vec<Vec<u32>> {
    let mut simpanan = Vec::new();
    let mut jam = interval(ms(100));
    jam.tick().await; // detik pertama serta-merta
    loop {
        tokio::select! {
            k = tiga(&mut rx) => {
                let habis = k.len() < 3;
                simpanan.push(k);
                if habis {
                    return simpanan;
                }
            }
            _ = jam.tick() => {} // belum cukup tiga: cuba lagi
        }
    }
}

/// Proses kerja sehingga diminta berhenti. Kerja yang sudah diterima mesti siap.
async fn pekerja(mut rx: mpsc::Receiver<u32>, henti: CancellationToken) -> u32 {
    let mut siap = 0;
    loop {
        tokio::select! {
            biased; // semak dari atas ke bawah, bukan rawak
            _ = henti.cancelled() => return siap,
            k = rx.recv() => match k {
                Some(_) => {
                    sleep(ms(10)).await;
                    siap += 1;
                }
                None => return siap,
            },
        }
    }
}

/// Hasil semua task yang berjaya, dan bilangan yang panik.
async fn kutip(mut set: JoinSet<u32>) -> (Vec<u32>, u32) {
    let mut hasil = Vec::new();
    while let Some(Ok(n)) = set.join_next().await {
        hasil.push(n);
    }
    (hasil, 0)
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let mut lulus = 0;
    let mut semak = |nama: &str, ok: bool, nampak: String| {
        lulus += ok as u32;
        println!("[{}] {nama}: {nampak}", if ok { 'x' } else { ' ' });
    };

    let mula = Instant::now();
    let h = semua_harga((1..=9).collect()).await;
    let (masa, puncak) = (mula.elapsed().as_millis(), PUNCAK.load(Relaxed));
    let tertib = h == (1..=9).map(|i| i * 100).collect::<Vec<_>>();
    semak("harga", tertib && puncak <= 3 && masa <= 200, format!("{masa} ms, puncak {puncak}, tertib {tertib}"));

    let log = Log::default();
    for (n, lambat) in [(1, 20), (2, 300), (3, 20)] {
        let _ = timeout(ms(100), bayar(log.clone(), n, lambat)).await;
    }
    let kira = |awal: &str| log.lock().unwrap().iter().filter(|s| s.starts_with(awal)).count();
    let awal = kira("rekod"); // bayaran 2 belum siap
    sleep(ms(1000)).await;
    let (debit, rekod) = (kira("debit"), kira("rekod"));
    semak("bayaran", debit == 3 && awal == 2 && rekod == 3, format!("{debit} debit, {awal} rekod, kemudian {rekod}"));

    let (tx, rx) = mpsc::channel(8);
    tokio::spawn(async move {
        for i in 0..10 {
            sleep(ms(50)).await;
            let _ = tx.send(i).await;
        }
    });
    let (mesej, denyut) = dengar(rx).await;
    semak("denyut", mesej == 10 && denyut == 4, format!("{mesej} mesej, {denyut} denyut"));

    let (tx, rx) = mpsc::channel(8);
    tokio::spawn(async move {
        for i in 1..=8 {
            sleep(ms(if i <= 5 { 15 } else { 60 })).await;
            let _ = tx.send(i).await;
        }
    });
    let k = simpan_berkumpulan(rx).await;
    semak("kumpulan", k == [vec![1, 2, 3], vec![4, 5], vec![6, 7], vec![8]], format!("{k:?}"));

    let (tx, rx) = mpsc::channel(32);
    let henti = CancellationToken::new();
    let kerja = tokio::spawn(pekerja(rx, henti.clone()));
    for i in 0..10 {
        tx.send(i).await.unwrap();
    }
    sleep(ms(35)).await;
    henti.cancel();
    sleep(ms(500)).await;
    let ditolak = tx.send(99).await.is_err();
    drop(tx);
    let siap = kerja.await.unwrap();
    semak("tutup", siap == 10 && ditolak, format!("{siap}/10 siap, kerja baharu ditolak: {ditolak}"));

    std::panic::set_hook(Box::new(|_| {})); // jangan cetak panik yang disengajakan
    let mut set = JoinSet::new();
    for i in 1..=5 {
        set.spawn(async move {
            sleep(ms(i as u64 * 10)).await;
            assert!(i != 3, "task 3 rosak");
            i
        });
    }
    let (hasil, panik) = kutip(set).await;
    semak("kutip", hasil == [1, 2, 4, 5] && panik == 1, format!("{hasil:?}, {panik} panik"));

    println!("{lulus}/6 lulus");
}
```

```text
[ ] harga: 420 ms, puncak 1, tertib true
[ ] bayaran: 3 debit, 2 rekod, kemudian 2
[ ] denyut: 10 mesej, 0 denyut
[ ] kumpulan: [[1, 2, 3], [8]]
[ ] tutup: 4/10 siap, kerja baharu ditolak: true
[ ] kutip: [1, 2], 0 panik
0/6 lulus
```

Jam palsu menjadikan output ini sama setiap kali, dan seluruh program tamat serta-merta.

## Tugasan

Jangan ubah `main` atau `harga`.

1. **`semua_harga`**: 9 permintaan dalam 200 ms atau kurang, tidak lebih 3 serentak, dan hasilnya mengikut susunan `id`.
2. **`bayar`**: setiap debit mesti ada rekodnya akhirnya. Rekod tidak boleh ditulis sebelum pangkalan data menjawab.
3. **`dengar`**: denyut setiap 120 ms, walaupun mesej tiba setiap 50 ms.
4. **`simpan_berkumpulan`**: 4, 5, 6 dan 7 hilang. Ke mana?
5. **`pekerja`**: apabila diminta berhenti, tolak kerja baharu, tetapi siapkan yang sudah ada dalam baris.
6. **`kutip`**: satu task panik. Empat yang lain tidak bersalah.

<details>
<summary>💡 Petunjuk 1: <code>semua_harga</code></summary>

`stream::iter(id).map(harga)`, kemudian `buffered` atau `buffer_unordered`? Yang mana mengekalkan susunan?
</details>

<details>
<summary>💡 Petunjuk 2: <code>simpan_berkumpulan</code></summary>

`tiga` menyimpan nombor dalam `Vec` **tempatannya**. Apabila jam berdetik, `select!` membuang `tiga`. Pindahkan `Vec` itu keluar, dan letakkan hanya `rx.recv()` di dalam `select!`.
</details>

<details>
<summary>💡 Petunjuk 3: <code>pekerja</code></summary>

`rx.close()` menutup pintu untuk penghantar, tetapi `recv()` masih memberi mesej yang sudah berada di dalam. `None` bermaksud barisan sudah kosong. Selepas `cancelled()` berlaku sekali, ia sentiasa sedia: tambah syarat `if !rx.is_closed()` pada cabang itu.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Tambah `use futures::stream::{self, StreamExt};` di atas, gantikan enam fungsi ini, dan padam `tiga`:

```rust,ignore
/// Harga setiap id, mengikut susunan `id`. Paling banyak 3 serentak.
async fn semua_harga(id: Vec<u32>) -> Vec<u32> {
    stream::iter(id).map(harga).buffered(3).collect().await
}

/// Setiap debit mesti ada rekodnya, walaupun pemanggil berhenti menunggu.
async fn bayar(log: Log, n: u32, lambat: u64) {
    let kerja = tokio::spawn(async move {
        catat(&log, format!("debit {n}"));
        sleep(ms(lambat)).await; // pangkalan data
        catat(&log, format!("rekod {n}"));
    });
    kerja.await.expect("task bayaran panik"); // dibatalkan? task itu tetap berjalan
}

/// Terima semua mesej, dan berdenyut setiap 120 ms. Pulangkan (mesej, denyut).
async fn dengar(mut rx: mpsc::Receiver<u32>) -> (u32, u32) {
    let (mut mesej, mut denyut) = (0, 0);
    let mut jam = interval(ms(120)); // di LUAR gelung
    jam.tick().await; // detik pertama serta-merta
    loop {
        tokio::select! {
            m = rx.recv() => match m {
                Some(_) => mesej += 1,
                None => return (mesej, denyut),
            },
            _ = jam.tick() => denyut += 1,
        }
    }
}

/// Simpan dalam kumpulan tiga, atau apa yang ada setiap 100 ms.
/// Tiada nombor boleh hilang.
async fn simpan_berkumpulan(mut rx: mpsc::Receiver<u32>) -> Vec<Vec<u32>> {
    let mut simpanan = Vec::new();
    let mut kumpulan = Vec::new(); // hidup di luar select!
    let mut jam = interval(ms(100));
    jam.tick().await; // detik pertama serta-merta
    loop {
        let habis = tokio::select! {
            k = rx.recv() => match k {
                Some(n) => {
                    kumpulan.push(n);
                    if kumpulan.len() < 3 {
                        continue;
                    }
                    false
                }
                None => true,
            },
            _ = jam.tick() => false,
        };
        if !kumpulan.is_empty() {
            simpanan.push(std::mem::take(&mut kumpulan));
        }
        if habis {
            return simpanan;
        }
    }
}

/// Proses kerja sehingga diminta berhenti. Kerja yang sudah diterima mesti siap.
async fn pekerja(mut rx: mpsc::Receiver<u32>, henti: CancellationToken) -> u32 {
    let mut siap = 0;
    loop {
        tokio::select! {
            biased; // semak dari atas ke bawah, bukan rawak
            _ = henti.cancelled(), if !rx.is_closed() => rx.close(), // tutup pintu, habiskan baris
            k = rx.recv() => match k {
                Some(_) => {
                    sleep(ms(10)).await;
                    siap += 1;
                }
                None => return siap,
            },
        }
    }
}

/// Hasil semua task yang berjaya, dan bilangan yang panik.
async fn kutip(mut set: JoinSet<u32>) -> (Vec<u32>, u32) {
    let (mut hasil, mut panik) = (Vec::new(), 0);
    while let Some(r) = set.join_next().await {
        match r {
            Ok(n) => hasil.push(n),
            Err(e) if e.is_panic() => panik += 1,
            Err(_) => {} // dibatalkan
        }
    }
    (hasil, panik)
}
```

```text
[x] harga: 180 ms, puncak 3, tertib true
[x] bayaran: 3 debit, 2 rekod, kemudian 3
[x] denyut: 10 mesej, 4 denyut
[x] kumpulan: [[1, 2, 3], [4, 5], [6, 7], [8]]
[x] tutup: 10/10 siap, kerja baharu ditolak: true
[x] kutip: [1, 2, 4, 5], 1 panik
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Kebanyakannya tidak akan kelihatan dalam ujian biasa.** Ia hanya muncul apabila ada yang lambat, sibuk, atau gagal.
- **Dalam `pekerja`, `sleep` di dalam badan `=>` selamat.** Badan itu tidak lagi berlumba. Hanya future di sebelah **kiri** `=>` yang boleh dibuang.
- **`bayar` memerlukan `log: Log`, bukan `&Log`.** `spawn` menuntut `'static`. Harga untuk hidup lebih lama daripada pemanggil ialah memiliki data sendiri.
- **Tiada `Mutex` async di mana-mana.** `std::sync::Mutex` mencukupi, kerana ia dilepaskan sebelum setiap `.await`.
- **Penyelesaian 2 masih boleh gagal jika proses mati.** Ujian ini tidak membuktikan sebaliknya.

## 🏆 Cabaran

1. Tukar `bayar` supaya task-nya didaftarkan dalam `TaskTracker`, dan tunggu tracker itu sebelum `main` tamat.
2. Tambah had masa keseluruhan kepada `semua_harga`: pulangkan apa yang sempat siap dalam 100 ms, dan senarai `id` yang tidak sempat.
3. Tulis `cuba_semula(n, async || { … })` yang menerima closure async, dengan jeda 100, 200, 400 ms. Uji dengan jam palsu. (Bandingkan dengan [Retry dengan Backoff](async.md#retry-dengan-backoff).)
4. Tambah `sleep` pada `block_on` dalam Bab 1: satu thread yang tidur dan memanggil waker. Kemudian, jalankan **dua** future serentak dengannya.
5. Tukar `flavor` makmal ini kepada `multi_thread`. Apa kata pengkompil atau Tokio tentang `start_paused`? Kenapa?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

`TaskTracker` memerlukan satu ciri crate itu: `tokio-util = { version = "0.7", features = ["rt"] }`. Kemudian `use tokio_util::task::TaskTracker;`:

```rust,ignore
async fn bayar(kerja: &TaskTracker, log: Log, n: u32, lambat: u64) {
    let tugas = kerja.spawn(async move {
        catat(&log, format!("debit {n}"));
        sleep(ms(lambat)).await; // pangkalan data
        catat(&log, format!("rekod {n}"));
    });
    tugas.await.expect("task bayaran panik");
}
```

Dalam `main`, cipta `let kerja = TaskTracker::new();`, hantar `&kerja` kepada `bayar`, dan ganti `sleep(ms(1000)).await;` dengan:

```rust,ignore
    kerja.close(); // tiada bayaran baharu selepas ini
    kerja.wait().await;
```

- `sleep(1000 ms)` ialah tekaan. `wait` tahu bila bayaran terakhir siap: di sini, 300 ms selepas ia bermula.
- `wait` menunggu dua perkara: tracker itu **ditutup**, dan kosong. Terlupa `close()`, dan program menunggu selama-lamanya.
- Tanpa menunggu, runtime membuang semua task apabila `main` tamat, dan bayaran 2 kehilangan rekodnya semula.

Dalam pelayan sebenar, bungkus `wait` dengan `timeout`. Pangkalan data yang tergantung tidak patut menghalang program daripada ditutup.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
/// Harga yang sempat siap dalam `had`, dan id yang tidak sempat. Paling banyak 3 serentak.
async fn semua_harga_dalam(id: Vec<u32>, had: Duration) -> (Vec<(u32, u32)>, Vec<u32>) {
    let tamat = Instant::now() + had;
    let mut hasil = vec![None; id.len()];
    let kerja = stream::iter(id.iter().copied().enumerate());
    let mut siap = kerja.map(|(k, i)| async move { (k, harga(i).await) }).buffer_unordered(3);

    while let Ok(Some((k, sen))) = timeout_at(tamat, siap.next()).await {
        hasil[k] = Some(sen);
    }
    let sempat = id.iter().zip(&hasil).filter_map(|(&i, h)| Some((i, (*h)?))).collect();
    let tidak = id.iter().zip(&hasil).filter(|(_, h)| h.is_none()).map(|(&i, _)| i).collect();
    (sempat, tidak)
}
```

Tambah `timeout_at` pada `use tokio::time`. Untuk `id` 1 hingga 9 dan 100 ms, id 1 hingga 6 sempat, dan `[7, 8, 9]` tidak.

- `timeout(had, semua_harga(id))` tidak memadai. Apabila masa tamat, future itu dibuang **bersama** harga yang sudah siap di dalamnya. Sebab itu `hasil` berada di luar.
- `timeout_at`, bukan `timeout`: hadnya satu saat yang tetap. `timeout(had, …)` dalam gelung memberi setiap item 100 ms yang baharu.
- `buffer_unordered`, bukan `buffered`: item yang siap di belakang item yang perlahan akan tersekat, dan dikira tidak sempat. Susunan dipulihkan melalui `k`.

</details>

<details><summary>Jawapan 3</summary>

```rust
use tokio::time::{sleep, Duration, Instant};

/// Cuba sehingga `n` kali. Jeda 100, 200, 400 … ms di antaranya.
async fn cuba_semula<T, E>(n: u32, mut kerja: impl AsyncFnMut() -> Result<T, E>) -> Result<T, E> {
    let mut jeda = Duration::from_millis(100);
    for _ in 1..n {
        if let Ok(v) = kerja().await {
            return Ok(v);
        }
        sleep(jeda).await;
        jeda *= 2;
    }
    kerja().await // yang terakhir: ralatnya dipulangkan, tanpa jeda lagi
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let (mut kali, mula) = (0, Instant::now());
    let hasil = cuba_semula(4, async || {
        kali += 1;
        if kali < 4 { Err("sibuk") } else { Ok(kali) }
    });
    assert_eq!(hasil.await, Ok(4));
    assert_eq!(mula.elapsed(), Duration::from_millis(100 + 200 + 400));

    let (mut kali, mula) = (0, Instant::now());
    let hasil: Result<(), _> = cuba_semula(3, async || {
        kali += 1;
        Err(kali)
    }).await;
    assert_eq!((hasil, mula.elapsed()), (Err(3), Duration::from_millis(300)));
}
```

Versi dalam bab Async menulis `F: FnMut(u32) -> Fut`. Bentuk itu tidak membenarkan future meminjam daripada closure, jadi `kali += 1` di dalamnya ditolak. Dengan `AsyncFnMut` dan `async ||`, pinjaman itu dibenarkan.

Fungsi ini mencuba semula **setiap** ralat. Dalam kod sebenar, berhenti segera bagi ralat yang tidak akan sembuh, seperti 404 atau kata laluan salah.

</details>

<details><summary>Jawapan 4</summary>

`Loceng` dan `block_on` daripada Bab 1 tidak berubah (tanpa `println!`):

```rust
# use std::future::Future;
# use std::pin::{pin, Pin};
# use std::sync::{Arc, Mutex};
# use std::task::{Context, Poll, Wake, Waker};
# use std::thread::{self, Thread};
# use std::time::{Duration, Instant};
# struct Loceng(Thread);
# impl Wake for Loceng {
#     fn wake(self: Arc<Self>) {
#         self.0.unpark();
#     }
# }
# fn block_on<F: Future>(f: F) -> F::Output {
#     let mut f = pin!(f);
#     let waker = Waker::from(Arc::new(Loceng(thread::current())));
#     let mut cx = Context::from_waker(&waker);
#     loop {
#         match f.as_mut().poll(&mut cx) {
#             Poll::Ready(v) => return v,
#             Poll::Pending => thread::park(),
#         }
#     }
# }
struct Tidur {
    tempoh: Duration,
    kongsi: Option<Arc<Mutex<(bool, Waker)>>>, // (sudah siap?, siapa mesti dibangunkan)
}

fn tidur(ms: u64) -> Tidur {
    Tidur { tempoh: Duration::from_millis(ms), kongsi: None }
}

impl Future for Tidur {
    type Output = ();
    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if let Some(kongsi) = &self.kongsi {
            let mut k = kongsi.lock().unwrap();
            k.1.clone_from(cx.waker()); // sentiasa waker yang terkini
            return if k.0 { Poll::Ready(()) } else { Poll::Pending };
        }
        // poll pertama: mulakan satu thread
        let kongsi = Arc::new(Mutex::new((false, cx.waker().clone())));
        self.kongsi = Some(Arc::clone(&kongsi));
        let tempoh = self.tempoh;
        thread::spawn(move || {
            thread::sleep(tempoh);
            let mut k = kongsi.lock().unwrap();
            k.0 = true;
            k.1.wake_by_ref();
        });
        Poll::Pending
    }
}

/// Siap apabila kedua-duanya siap. Setiap poll bertanya kepada kedua-duanya.
async fn dua(a: impl Future<Output = ()>, b: impl Future<Output = ()>) {
    let (mut a, mut b) = (pin!(a), pin!(b));
    let (mut a_siap, mut b_siap) = (false, false);
    std::future::poll_fn(|cx| {
        a_siap = a_siap || a.as_mut().poll(cx).is_ready(); // yang sudah siap tidak di-poll lagi
        b_siap = b_siap || b.as_mut().poll(cx).is_ready();
        if a_siap && b_siap { Poll::Ready(()) } else { Poll::Pending }
    })
    .await
}

fn main() {
    let mula = Instant::now();
    block_on(dua(tidur(300), tidur(300)));
    assert!(mula.elapsed() >= Duration::from_millis(300));
    assert!(mula.elapsed() < Duration::from_millis(600)); // serentak, bukan 300 + 300
}
```

`siap` dan waker berada di bawah **satu** kunci. Jika berasingan, thread itu boleh menandakan siap dan membunyikan waker lama tepat sebelum yang baharu disimpan, dan tiada siapa membangunkan executor.

`dua` ialah `join!` versi kecil. Satu thread bagi setiap `sleep` terlalu mahal untuk kerja sebenar: Tokio menyimpan semua masa tidur dalam satu jam, dan hanya bangun untuk yang terawal.

</details>

<details><summary>Jawapan 5</summary>

Ia tidak compile:

```text
error: The `start_paused` option requires the `current_thread` runtime flavor. Use `#[tokio::main(flavor = "current_thread")]`
```

Jika anda membina runtime sendiri dengan `Builder::new_multi_thread()…start_paused(true)`, ia compile, dan panic semasa runtime dibina:

```text
`time::pause()` requires the `current_thread` Tokio runtime. This is the default Runtime used by `#[tokio::test].
```

Jam palsu melompat ke masa tidur yang seterusnya apabila **tiada kerja lagi** yang boleh dibuat. Dengan satu thread, soalan itu mudah dijawab. Dengan beberapa thread, satu thread mungkin sedang mengira sementara yang lain menganggur, jadi "tiada kerja" tidak lagi jelas, dan lompatan itu boleh melangkau masa yang masih digunakan.

Buang `start_paused`, dan ia berjalan dengan masa sebenar. Di komputer kami, penyelesaian yang sama kini mendapat 4/6:

```text
[ ] denyut: 10 mesej, 5 denyut
[ ] kumpulan: [[1, 2, 3], [4], [5, 6], [7], [8]]
```

Tiada bug baharu. Angka yang dijangka itu mengandaikan jam yang tepat, dan `sleep` sebenar sentiasa lewat sedikit. Hasil anda mungkin berbeza setiap kali. Sebab itu ujian masa menggunakan satu thread dan jam palsu, dan ujian untuk mencari race menggunakan `multi_thread` tanpa jam palsu.

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.**

```rust,ignore
async fn a() { println!("a"); }

let f = a();
println!("b");
f.await;
drop(a());
```

<details><summary>Jawapan</summary>

`b`, kemudian `a`. Future yang kedua dibuang tanpa pernah ditanya, jadi ia tidak mencetak apa-apa.
</details>

**2. Pilihan berganda.** Pelanggan menutup pelayar di tengah permintaan. Apa yang masih berjalan?

- A) baris selepas `.await` dalam handler  B) `Drop` bagi pemboleh ubah tempatan  C) task yang sudah di-`spawn`  D) B dan C

<details><summary>Jawapan</summary>

**D.**
</details>

**3. Cari bug.**

```rust,ignore
loop {
    tokio::select! {
        _ = soket.read_exact(&mut kepala) => proses(&kepala),
        _ = jam.tick() => hantar_ping().await,
    }
}
```

<details><summary>Jawapan</summary>

`read_exact` tidak *cancellation safe*. Jika jam berdetik selepas separuh kepala dibaca, separuh itu hilang, dan bacaan seterusnya bermula di tengah mesej. Baca dengan `read_buf` ke dalam buffer di luar gelung, atau beri pembacaan itu task sendiri.
</details>

**4. Terangkan.** Kenapa `drop` pada `JoinHandle` tidak membatalkan task, tetapi `drop` pada future membatalkannya?

<details><summary>Jawapan</summary>

Future yang belum di-`spawn` dimiliki oleh anda; membuangnya membuang state machine itu. Selepas `spawn`, runtime ialah pemiliknya. `JoinHandle` hanyalah resit untuk menunggu hasilnya. `h.abort()` memintanya dibatalkan.
</details>

**5. Betulkan.** `let hash = argon2_hash(&kata_laluan);` di dalam handler axum mengambil 100 ms.

<details><summary>Jawapan</summary>

`tokio::task::spawn_blocking(move || argon2_hash(&kata_laluan)).await`. Itu kerja CPU: ia menahan satu worker selama 100 ms, dan beberapa log masuk serentak boleh membekukan pelayan.
</details>

**6. Senario.** Pelayan kadang-kadang berhenti menjawab selama beberapa saat, kemudian pulih. CPU rendah. Tiada ralat. Di mana anda mula?

<details><summary>Jawapan</summary>

Cari kod yang block: pustaka sync, `std::fs`, `thread::sleep`, atau `std::sync::Mutex` yang ditunggu oleh semua worker. CPU yang rendah bermaksud thread itu **menunggu**, bukan bekerja. `tokio-console` menunjukkan task yang lama tidak memberi laluan.
</details>

---

# 📌 Intipati

- Future ialah nilai. Ia tidak berjalan sehingga ditanya, dan ia hilang apabila dibuang.
- Setiap `.await` ialah tempat fungsi anda boleh berhenti selama-lamanya. Susun kod supaya itu selamat.
- Kerja yang mesti siap: satu transaksi. Jika tidak boleh, `spawn`, dan idempotency key.
- `select!` dalam gelung: keadaan dan jam di **luar**, operasi *cancellation safe* di dalam.
- Kod tanpa `.await` menahan thread. `spawn_blocking` memindahkannya, tetapi tidak boleh membatalkannya.
- `join!` ialah serentak, bukan selari.
- Channel berhad memberi *backpressure* percuma.
- Tutup dengan teratur: isyarat, pintu, baris, had masa.
- Uji laluan yang dipotong. Jam palsu menjadikannya murah.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [File Operations](file_operations.md) | **Seterusnya:** fail, dan bila `tokio::fs` berbaloi |
| [Async/Await Asas](async.md) | sintaks, channel, Mutex, Semaphore |
| [Axum Guide](axum_guide.md) | handler, state dan had masa dalam pelayan |
| [Deployment](deployment.md#graceful-shutdown) | shutdown di bawah systemd dan Windows |
| [Network Programming](network_programming.md) | had masa dan cuba semula |
| [Audit Trail & Logging](audit_trail_logging.md) | `tracing` dan `#[instrument]` |
| [Multithreading](multithreading.md) | apabila kerjanya CPU, bukan I/O |

---

# 📋 Rujukan Pantas: Async Lanjutan

| Saya mahu… | Guna |
|---|---|
| beberapa I/O serentak, dan tunggu semua | `join!`, `join_all` |
| senarai panjang, paling banyak `n` serentak | `stream::iter(v).map(f).buffered(n)` |
| hasil sebaik sahaja siap | `buffer_unordered(n)`, `JoinSet` |
| CPU pada teras lain | `spawn_blocking`, Rayon |
| kerja yang terus hidup tanpa pemanggil | `tokio::spawn` |
| kerja yang mati bersama pemanggil | `JoinSet`, atau tanpa `spawn` |
| had masa | `timeout(d, f)` |
| had masa untuk seluruh gelung | `let mut had = pin!(sleep(d));` dan `&mut had` |
| kerja berkala | `interval(d)` di luar gelung |
| memberitahu semua task supaya berhenti | `CancellationToken` |
| menunggu semua task selesai | `TaskTracker` |
| `dyn` dengan method async | `BoxFuture`, `async-trait` |

| Tindakan | Future / task itu |
|---|---|
| `drop(future)` | dibuang serta-merta |
| `timeout` tamat, kalah dalam `select!` | dibuang |
| `drop(JoinHandle)` | terus berjalan |
| `handle.abort()`, `drop(JoinSet)` | dibatalkan di `.await` seterusnya |
| `spawn_blocking` yang sudah bermula | tidak boleh dihentikan |
| runtime ditutup | task async dibuang; kerja blocking ditunggu |

```toml
[dependencies]
tokio = { version = "1", features = ["full"] }
tokio-util = "0.7"
futures = "0.3"

[dev-dependencies]
tokio = { version = "1", features = ["full", "test-util"] }
```

---

*Kod biasa bertanya "apa yang berlaku seterusnya?" Kod async bertanya "bagaimana jika tiada seterusnya?"* 🦀
