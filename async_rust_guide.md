# ⚡ Async Rust — Panduan Lengkap

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Async/Await Asas](async.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan trait Future, polling, waker dan state machine
> - faham kenapa future perlu di-`Pin` dan bila guna `pin!` atau `Box::pin`
> - elak blocking dalam async dan urus banyak task dengan `JoinSet`
> - urus cancellation, graceful shutdown dan testing async
>
> ➡️ **Seterusnya:** [File Operations](file_operations.md) · 🔗 **Berkaitan:** [Async/Await Asas](async.md), [Axum Guide](axum_guide.md)
<!-- meta:end -->

> Dari mindset async hingga production systems.
> Faham bukan sekadar syntax — faham *mengapa* dan *bagaimana*.

> 🧭 **Pasangan bab:** sintaks dan alat harian (`async fn`, `.await`, setup Tokio, `spawn`,
> `join!`, `try_join!`, `select!`, channel, Mutex, Semaphore) diterangkan sekali sahaja
> dalam [Async/Await Asas](async.md). Bab ini rumah **canonical** untuk apa yang berlaku
> di bawah tabir dan amalan lanjutan: trait `Future`, polling dan waker, state machine,
> **`Pin`/`Unpin`**, executor, perangkap blocking, `JoinSet`, `'static + Send` dalam task,
> pola actor, Stream, cancellation, testing async dan amalan production.

---

## Kandungan

| # | Topik |
|---|-------|
| 1 | [The Async Mindset](#1-the-async-mindset) |
| 2 | [Futures Explained Clearly](#2-futures-explained-clearly) |
| 3 | [async dan .await](#3-async-dan-await) |
| 4 | [Executors dan Runtimes](#4-executors-dan-runtimes) |
| 5 | [Task Spawning dan Orchestration](#5-task-spawning-dan-orchestration) |
| 6 | [Blocking Pitfalls dan Performance Traps](#6-blocking-pitfalls-dan-performance-traps) |
| 7 | [Shared State, Channels, dan Synchronization](#7-shared-state-channels-dan-synchronization) |
| 8 | [Streams dan Async Data Flow](#8-streams-dan-async-data-flow) |
| 9 | [Cancellation dan Graceful Shutdown](#9-cancellation-dan-graceful-shutdown) |
| 10 | [Testing Async Rust](#10-testing-async-rust) |
| 11 | [Production-Oriented Guidance](#11-production-oriented-guidance) |

---

# 1. The Async Mindset

## Kenapa Async Wujud?

```
Masalah asas: I/O adalah LAMBAT berbanding CPU

Masa operasi (anggaran):
  CPU instruction      →  0.3 nanosaat
  L1 cache access      →  1 nanosaat
  RAM access           →  100 nanosaat
  SSD read             →  100,000 nanosaat  (0.1ms)
  Network (same DC)    →  500,000 nanosaat  (0.5ms)
  Network (internet)   →  150,000,000 ns    (150ms)
  Database query       →  1,000,000+ ns     (1ms+)

Semasa tunggu network → CPU duduk kosong.
Async = manfaatkan masa menunggu itu.
```

## Tiga Pilihan: Blocking, Thread, Async

```rust
// ── Cara 1: BLOCKING (synchronous) ───────────────────────────
// Mudah ditulis, tapi thread tersekat semasa tunggu
fn proses_blocking() {
    let data = std::fs::read_to_string("fail.txt").unwrap(); // BLOCK!
    println!("{}", data);
    // Thread tidak boleh buat apa-apa semasa baca fail
}

// ── Cara 2: THREADS (OS threads) ─────────────────────────────
// Setiap request dapat thread sendiri
// Masalah: setiap thread merizab ruang stack (2 MB untuk thread Rust secara
// default). Memori sebenar yang digunakan lebih kecil, tetapi 10,000 thread
// bermakna kos context switch, penjadualan OS dan had bilangan thread.
fn proses_dengan_thread() {
    let handle = std::thread::spawn(|| {
        let data = std::fs::read_to_string("fail.txt").unwrap();
        println!("{}", data);
    });
    handle.join().unwrap();
}

// ── Cara 3: ASYNC ─────────────────────────────────────────────
// Satu thread boleh handle ribuan request serentak
// Semasa tunggu I/O, thread buat kerja lain
async fn proses_async() {
    let data = tokio::fs::read_to_string("fail.txt").await.unwrap();
    println!("{}", data);
    // Semasa `await`, thread bebas handle request lain!
}
```

## Bila Guna Apa?

```
BLOCKING (std biasa):
  ✔ Skrip CLI, tools mudah
  ✔ CPU-bound work (computation intensif)
  ✔ Bila simplicity lebih penting dari performance
  ✔ Prototype awal
  ✗ Jangan: server dengan banyak concurrent connections

THREADS (std::thread):
  ✔ CPU-bound parallelism (rayon, compute)
  ✔ Kerja yang perlu isolation sebenar
  ✔ Legacy code integration
  ✗ Jangan: ribuan concurrent I/O operations

ASYNC (tokio, smol):
  ✔ I/O-bound workload (network, database, file)
  ✔ Web servers, API servers
  ✔ Ribuan concurrent connections
  ✔ Microservices
  ✗ Jangan: CPU-heavy work dalam async context
  ✗ Jangan: kalau async complexity tidak berbaloi
```

## Model Mental Async

```
Synchronous:    [Task A ====blocking====] [Task B ====blocking====]
                ─────────────────────────────────────────────────→ masa

Thread per req: Thread 1: [Task A =====] (idle selama I/O)
                Thread 2: [Task B =====] (idle selama I/O)
                Thread 3: [Task C =====] (idle selama I/O)
                ─────────────────────────────────────────────────→ masa

Async:          Thread 1:  [A-work][B-work][C-work][A-work][A-done]
                             ↑         ↑         ↑
                           A tunggu  B tunggu  C tunggu I/O
                ─────────────────────────────────────────────────→ masa
                Satu thread, banyak task, tiada idle!
```

---

# 2. Futures Explained Clearly

## Apa itu Future?

```rust
// Future = "janji nilai yang akan ada pada masa hadapan"
// Ia LAZY — tidak buat apa-apa sampai di-poll

// Trait Future (dari std):
// pub trait Future {
//     type Output;
//     fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output>;
// }

// Poll ada dua nilai:
// enum Poll<T> {
//     Ready(T),    // selesai, ada nilai
//     Pending,     // belum selesai, cuba lagi kemudian
// }
```

## Future adalah LAZY

Sudah dibincang dalam [Async/Await Asas › Future Tidak Buat Apa-Apa Tanpa .await](async.md#future-tidak-buat-apa-apa-tanpa-await).
Dari sudut trait di atas: memanggil `async fn` hanya mencipta struct. Tiada kod badan
fungsi berjalan sehingga *seseorang* (executor, melalui `.await`, `spawn` atau
`block_on`) memanggil `poll()`.

## Bagaimana Polling Berfungsi?

```rust
// Visualisasi proses polling:
//
// Executor:  "Future A, adakah kau selesai?"
// Future A:  Poll::Pending  ← "Belum, tunggu network"
//
// Executor:  "Future B, adakah kau selesai?"
// Future B:  Poll::Pending  ← "Belum, tunggu database"
//
// [Network response tiba untuk A]
// Waker:     "Executor! Future A dah boleh dilayan!"
//
// Executor:  "Future A, adakah kau selesai?"
// Future A:  Poll::Ready("data")  ← "Ya! Ini hasilnya"

// Waker adalah kunci — ia memberitahu executor bila nak poll semula
// Tanpa waker yang betul, Future akan "hilang" dalam queue

use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};
use std::time::{Duration, Instant};

// Contoh Future mudah dari scratch.
// (Demo sahaja: ia spawn satu thread setiap kali Pending. Timer sebenar
//  dalam Tokio didaftarkan dengan driver masa, bukan thread baru.)
struct TungguDua {
    mula: Instant,
}

impl TungguDua {
    fn new() -> Self {
        TungguDua { mula: Instant::now() }
    }
}

impl Future for TungguDua {
    type Output = ();

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.mula.elapsed() >= Duration::from_secs(2) {
            Poll::Ready(())
        } else {
            // Jadualkan wake selepas 2 saat
            let waker = cx.waker().clone();
            std::thread::spawn(move || {
                std::thread::sleep(Duration::from_secs(2));
                waker.wake();
            });
            Poll::Pending
        }
    }
}
```

## State Machine di Bawah Tabir

```rust,ignore
// Semasa compile, async fn ditukar kepada state machine!

async fn contoh() {
    let a = langkah_satu().await;   // titik suspend #1
    let b = langkah_dua(a).await;   // titik suspend #2
    println!("{}", b);
}

// Compiler hasilkan sesuatu seperti ini:
enum ContohStateMachine {
    Mula,
    TungguLangkahSatu { future: LangkahSatuFuture },
    TungguLangkahDua  { a: String, future: LangkahDuaFuture },
    Selesai,
}

// Setiap kali .await → simpan state semasa
// Setiap kali poll → teruskan dari state tersimpan
```

## Pin dan Unpin — Kenapa Future Perlu Dipin

Perhatikan tandatangan `poll` di atas: `self: Pin<&mut Self>`, bukan `&mut self`.
Sebabnya ada pada state machine itu sendiri.

```text
async fn baca() {
    let buf = [0u8; 1024];
    let r = &buf;          // r menunjuk ke buf, dan KEDUA-DUANYA disimpan
    io_lain().await;       // dalam state future kerana hidup merentas .await
    guna(r);
}

State future selepas poll pertama:
┌──────────────── future @ alamat 0x1000 ─────────────────┐
│ buf: [0; 1024]      @ 0x1008                             │
│ r:   0x1008  ───────┘  (menunjuk ke dalam dirinya sendiri)│
└──────────────────────────────────────────────────────────┘

Kalau future ini DIPINDAH (move) ke alamat 0x5000, `r` masih
menyimpan 0x1008 → dangling pointer!
```

Future yang dijana oleh `async` boleh jadi **merujuk diri sendiri** (*self-referential*).
Selepas ia mula di-poll, ia tidak boleh dipindah lagi.

- **`Pin<P>`** ialah janji pada jenis: "nilai yang ditunjuk oleh pointer `P` tidak akan
  dipindah lagi". Selepas di-pin, kod biasa tak dapat `&mut T` (yang membolehkan
  `std::mem::swap`) melainkan jenis itu `Unpin`.
- **`Unpin`** ialah auto trait yang bermaksud "selamat dipindah walaupun di-pin". Hampir
  semua jenis biasa (`i32`, `String`, `Vec<T>`, `Box<T>`) ialah `Unpin`, jadi `Pin` tiada
  kesan pada mereka.
- Future yang dijana compiler, dan sesetengah future pustaka seperti `tokio::time::Sleep`,
  **bukan** `Unpin`. Sebab itu ralat dalam
  [Async/Await Asas › Ralat 5](async.md#ralat-5-e0277--phantompinned-cannot-be-unpinned-dalam-select)
  menyebut `PhantomPinned`: itulah penanda "jenis ini tidak `Unpin`".

**Bila anda akan berjumpa `Pin` dalam kod biasa:**

| Situasi | Alat |
|---|---|
| Poll future yang sama berulang kali melalui `&mut` (contoh dalam `select!` dalam loop) | `std::pin::pin!(fut)` atau `tokio::pin!(fut)` — pin di stack |
| Simpan future berlainan jenis dalam satu koleksi, atau pulangkan `dyn Future` | `Box::pin(fut)` → `Pin<Box<dyn Future<Output = T> + Send>>` |
| Tulis `impl Future` sendiri | `self: Pin<&mut Self>`; guna `Box::pin` atau crate `pin-project` untuk akses field |

```rust
use std::future::Future;
use std::pin::Pin;
use tokio::time::{sleep, Duration};

async fn harga_a() -> u32 {
    sleep(Duration::from_millis(10)).await;
    250
}

async fn harga_b() -> u32 {
    400
}

#[tokio::main]
async fn main() {
    // 1. pin! — pin di STACK, untuk future yang di-poll melalui &mut
    let mut tamat = std::pin::pin!(sleep(Duration::from_millis(50)));
    tokio::select! {
        _ = &mut tamat => println!("tamat dulu"),
        _ = sleep(Duration::from_millis(500)) => println!("tak sepatutnya"),
    }

    // 2. Box::pin — future BERLAINAN jenis dalam satu Vec
    let kerja: Vec<Pin<Box<dyn Future<Output = u32> + Send>>> = vec![
        Box::pin(harga_a()),
        Box::pin(harga_b()),
        Box::pin(async { 100 }),
    ];
    let jumlah: u32 = futures::future::join_all(kerja).await.into_iter().sum();
    println!("jumlah: {jumlah}");
}
```

Output sebenar:

```text
tamat dulu
jumlah: 750
```

> 💡 **Peraturan praktikal:** `pin!` bila future hanya hidup dalam fungsi semasa (tiada
> alokasi); `Box::pin` bila perlu menyimpan atau memulangkannya. Kebanyakan kod aplikasi
> tidak perlu lebih daripada dua alat ini. `std::pin::pin!` stabil sejak Rust 1.68.

---

# 3. async dan .await

## Apa yang Sebenarnya Berlaku?

```rust
use tokio::time::{sleep, Duration};

// `async fn` = fungsi yang return impl Future
// Badan fungsi tidak berjalan terus — ia cipta state machine

async fn satu() -> u32 { 1 }

// Equivalent kepada:
// fn satu() -> impl Future<Output = u32> {
//     async { 1 }
// }

// `.await` = "poll future ini sampai Ready, dan beri nilai output"
// TETAPI: semasa Pending, yield balik ke executor

async fn guna_await() {
    // Semasa `sleep(...).await`:
    //   1. Poll Future sleep
    //   2. Dapat Pending → yield ke executor
    //   3. Executor buat kerja lain
    //   4. Timer habis → Waker dipanggil
    //   5. Executor poll semula → Ready
    //   6. Teruskan selepas await
    sleep(Duration::from_millis(100)).await;
    println!("Selepas await!");
}
```

## await hanya boleh dalam async fn

Ralat sebenar dan pembetulannya: [Async/Await Asas › Ralat 2 (E0728)](async.md#ralat-2-e0728--await-dalam-fungsi-biasa).
Poin di sini: blok `async` boleh ditulis dalam fungsi biasa, tetapi ia hanya *mencipta*
future; sesuatu masih perlu menjalankannya.

```rust,ignore
// ❌ TIDAK BOLEH dalam fungsi biasa
// fn bukan_async() {
//     let val = some_future().await; // ERROR E0728
// }

// ✔ MESTI dalam async fn atau async block
async fn boleh_await() {
    let val = some_future().await; // OK
}

fn dalam_sync() {
    // Guna async block kalau perlu
    let _future = async {
        let val = some_future().await; // OK dalam async block
        val
    };
    // Tapi masih perlu executor untuk jalankan!
}
```

## async Block dan Return Types

Sintaks `async { }`, `async move { }` dan jenis pulangan `async fn` diterangkan dalam
[Async/Await Asas › async Block](async.md#async-block). Yang penting dari sudut dalaman:

- `async fn f() -> T` ialah gula sintaks untuk `fn f() -> impl Future<Output = T>`.
- Setiap blok `async` ialah **jenis tanpa nama yang unik**. Dua blok `async { 1 }` yang
  serupa tetap jenis berbeza. Sebab itu `Vec` future berlainan memerlukan
  `Box::pin` + `dyn Future` (lihat [Pin dan Unpin](#pin-dan-unpin--kenapa-future-perlu-dipin)).

---

# 4. Executors dan Runtimes

## Apa itu Runtime?

```
Runtime = Jentera yang jalankan futures

Komponen utama:
  1. Executor   — poll futures, uruskan task queue
  2. Reactor    — monitor I/O events (epoll/kqueue/IOCP)
  3. Timer      — urus sleep, timeout, deadline
  4. Thread pool — worker threads (untuk async I/O + blocking tasks)

Rust tiada runtime built-in!
Perlu pilih: Tokio (paling luas digunakan), smol, dll.
(async-std kini deprecated; penyelenggaranya mengesyorkan smol.)
```

## Tokio — Apa Yang `#[tokio::main]` Sebenarnya Buat

Setup asas (`Cargo.toml`, `#[tokio::main]`, `flavor = "current_thread"`): lihat
[Async/Await Asas › Setup Tokio](async.md#setup-tokio). Di sebalik makro itu:

```rust,ignore
// #[tokio::main]
// async fn main() { kod_anda().await }
//
// mengembang (lebih kurang) kepada:
fn main() {
    tokio::runtime::Builder::new_multi_thread()
        .enable_all()          // driver I/O + timer
        .build()
        .unwrap()
        .block_on(async {
            kod_anda().await
        })
}
```

Bina runtime sendiri bila perlu kawalan lebih:

```rust
fn main() {
    let rt = tokio::runtime::Builder::new_multi_thread()
        .worker_threads(4)                    // 4 worker threads
        .max_blocking_threads(128)            // thread pool untuk spawn_blocking
        .thread_name("worker")                // nama thread (berguna dalam profiler)
        .on_thread_start(|| println!("Thread dimulakan"))
        .enable_io()                          // I/O driver
        .enable_time()                        // timer driver
        .build()
        .unwrap();

    rt.block_on(run());
}

async fn run() {
    println!("Berjalan dengan konfigurasi custom!");
}
```

## Bagaimana Executor Bekerja?

```
Executor loop (ringkasan):

loop {
    1. Semak task queue — ada task yang ready?
       → Ya: poll task
         → Task return Ready → selesai
         → Task return Pending → simpan semula, tunggu Waker
       → Tidak: idle

    2. Semak I/O events (epoll/kqueue)
       → Network data tiba? → wake task berkenaan
       → Timer habis?       → wake task berkenaan

    3. Ulangi
}

PENTING:
  - Executor berjalan pada thread
  - Multi-thread runtime: banyak executor thread
  - Task boleh "steal" antara thread (work stealing)
```

---

# 5. Task Spawning dan Orchestration

## Ulang Kaji: spawn, join!, try_join!, select!

Diterangkan penuh dalam [Async/Await Asas › Bab 3–4](async.md#bab-3-async-functions--tasks-).
Bezanya dari sudut executor:

| Alat | Berapa task? | Boleh selari di teras lain? | Bila future di-drop |
|---|---|---|---|
| `join!` / `try_join!` | Semua dalam **task semasa** | Tidak (serentak, bukan selari) | Semua cabang dibatalkan |
| `select!` | Semua dalam task semasa | Tidak | Cabang yang kalah dibatalkan |
| `spawn` | Satu **task baru** setiap panggilan | Ya, pada runtime multi-thread | `JoinHandle` di-drop → task **terus** berjalan |

## Spawn Banyak Task & Kumpul Hasil

```rust
use tokio::task::JoinSet;

#[tokio::main]
async fn main() {
    let mut set = JoinSet::new();

    // Spawn 10 task serentak
    for i in 0..10 {
        set.spawn(async move {
            tokio::time::sleep(tokio::time::Duration::from_millis(i * 10)).await;
            i * i // return kuasa dua
        });
    }

    // Kumpul hasil mengikut urutan selesai (bukan urutan spawn)
    let mut hasil = Vec::new();
    while let Some(res) = set.join_next().await {
        hasil.push(res.unwrap());
    }

    println!("Semua selesai: {:?}", hasil);
}
```

## Ownership dalam Async Tasks

```rust
use std::sync::Arc;
use tokio::sync::Mutex;

// Task yang di-spawn perlu 'static + Send
// 'static = tidak ada borrowed reference yang expired
// Send = selamat hantar ke thread lain

async fn contoh_ownership() {
    let data = String::from("hello");

    // ❌ TIDAK boleh borrow ke dalam spawn
    // tokio::spawn(async {
    //     println!("{}", data); // ERROR: borrowed data may outlive task
    // });

    // ✔ MOVE ke dalam task
    tokio::spawn(async move {
        println!("{}", data); // OK: data dipindah masuk
    });

    // ✔ Guna Arc untuk share antara task
    let shared = Arc::new(Mutex::new(vec![1, 2, 3]));
    let klon = Arc::clone(&shared);

    tokio::spawn(async move {
        klon.lock().await.push(4);
    }).await.unwrap();

    println!("{:?}", shared.lock().await);
}
```

---

# 6. Blocking Pitfalls dan Performance Traps

## Bahaya Blocking dalam Async Context

```rust
use tokio::time::Duration;

// ❌ MASALAH: blocking call dalam async task
// Ini "freeze" seluruh thread executor!
async fn blocking_buruk() {
    // std::fs berjalan secara synchronous — BLOCK thread!
    let data = std::fs::read_to_string("fail.txt").unwrap();

    // std::thread::sleep juga block!
    std::thread::sleep(Duration::from_secs(5)); // JANGAN!

    // Computation berat pun block
    let hasil = (0..1_000_000_000u64).sum::<u64>(); // JANGAN dalam async!
}

// Analogi:
// Executor = pelayan restoran
// Task = meja yang perlu dilayan
// Blocking call = pelayan terpaksa masak sendiri (bukan hantar ke dapur)
//                 Semua meja lain tersekat!
```

## Penyelesaian: spawn_blocking

```rust
use std::time::Duration;

#[tokio::main]
async fn main() {
    // ✔ Hantar blocking work ke thread pool yang berbeza
    let data = tokio::task::spawn_blocking(|| {
        // Ini berjalan dalam thread pool khas (bukan executor thread)
        std::fs::read_to_string("fail.txt").unwrap()
    }).await.unwrap();

    println!("{}", data);

    // ✔ Guna async versi library
    let data2 = tokio::fs::read_to_string("fail.txt").await.unwrap();
    // tokio::fs = async wrapper untuk file I/O

    // ✔ Sleep guna tokio, bukan std::thread
    tokio::time::sleep(Duration::from_secs(1)).await; // OK!
    // std::thread::sleep(...) // JANGAN!
}
```

## Computation Berat

```rust
// CPU-bound work akan block executor thread!
// Penyelesaian: spawn_blocking atau rayon

#[tokio::main]
async fn main() {
    // ❌ BURUK: CPU bound dalam async task
    let hasil = compute_berat().await;

    // ✔ BAIK: pindah ke blocking thread pool
    let hasil = tokio::task::spawn_blocking(|| {
        (0..1_000_000u64).map(|n| n * n).sum::<u64>()
    }).await.unwrap();

    println!("{}", hasil);

    // ✔ JUGA BAIK: guna rayon untuk CPU parallelism
    let hasil = tokio::task::spawn_blocking(|| {
        use rayon::prelude::*;
        (0u64..1_000_000).into_par_iter().map(|n| n * n).sum::<u64>()
    }).await.unwrap();

    println!("{}", hasil);
}

async fn compute_berat() -> u64 {
    // ❌ JANGAN: ini block executor!
    (0..1_000_000u64).map(|n| n * n).sum()
}
```

## Perangkap Biasa

```rust
use tokio::time::Duration;

// ❌ PERANGKAP 1: Mutex std dalam async
use std::sync::Mutex;

async fn mutex_std_buruk() {
    let m = Mutex::new(0);
    let guard = m.lock().unwrap();
    tokio::time::sleep(Duration::from_secs(1)).await; // BAHAYA!
    // MutexGuard merentasi await point:
    //  - future ini jadi tidak `Send`, jadi tokio::spawn akan menolaknya
    //    (lihat Async/Await Asas › Ralat 4);
    //  - task lain yang mahu lock ini akan BLOCK thread executor semasa
    //    menunggu; pada runtime satu-thread itu deadlock.
    drop(guard);
}

// ✔ Guna tokio::sync::Mutex untuk async context
use tokio::sync::Mutex as AsyncMutex;

async fn mutex_async_betul() {
    let m = AsyncMutex::new(0);
    {
        let mut guard = m.lock().await;
        *guard += 1;
    } // guard di-drop sebelum sleep
    tokio::time::sleep(Duration::from_secs(1)).await; // OK
}

// ⚠️ PERANGKAP 2: spawn untuk kerja yang tiada I/O langsung
// Task Tokio murah (tutorial Tokio: "a single allocation and 64 bytes
// of memory"), jadi spawn 1000 task bukan masalah. Tetapi untuk kerja yang
// sangat kecil dan tiada .await, spawn tidak memberi faedah, dan
// JoinHandle yang dibuang bermakna hasilnya hilang.
async fn spawn_tanpa_faedah() {
    for i in 0..1000 {
        tokio::spawn(async move { i + 1 }); // hasil dibuang, tiada I/O
    }
}

// ✔ Untuk banyak future kecil dalam SATU task (serentak, bukan selari):
//   FuturesUnordered. Perlu selari di banyak teras? Kekalkan spawn
//   (atau JoinSet) dan kumpul hasilnya.
use futures::stream::{FuturesUnordered, StreamExt};

async fn lebih_cekap() {
    let mut futures = FuturesUnordered::new();
    for i in 0..1000 {
        futures.push(async move { i + 1 });
    }
    while let Some(_) = futures.next().await {}
}
```

---

# 7. Shared State, Channels, dan Synchronization

## Prinsip: Prefer Message Passing

```
"Do not communicate by sharing memory;
 instead, share memory by communicating."

Bila guna Channel:
  ✔ Hantar kerja antara task
  ✔ Event notification
  ✔ Producer-consumer pattern
  ✔ Bila ownership perlu berpindah

Bila guna Shared State (Mutex/RwLock):
  ✔ Data yang dibaca/ditulis dari mana-mana sahaja
  ✔ Cache atau registry
  ✔ State yang perlu atomic update
```

## Ulang Kaji: Channel dan Lock

Contoh setiap satu ada dalam [Async/Await Asas › Bab 5–6](async.md#bab-5-channels--komunikasi-antara-tasks-).
Ringkasan untuk memilih:

| Perlu… | Guna |
|---|---|
| Banyak penghantar → satu penerima (queue kerja) | `mpsc` |
| Satu jawapan sekali sahaja (request → response) | `oneshot` |
| Setiap mesej kepada **semua** pelanggan | `broadcast` |
| Pelanggan hanya peduli nilai **terkini** | `watch` |
| Kongsi state, lock pendek tanpa `.await` | `std::sync::Mutex` dalam `Arc` |
| Kongsi state, perlu `.await` semasa pegang lock | `tokio::sync::Mutex` / `RwLock` |
| Hadkan bilangan kerja serentak | `Semaphore` |

Pola di bawah menggabungkan `mpsc` dan `oneshot` untuk mengelak lock langsung.

## Pattern: Actor dengan Channel

```rust
use tokio::sync::{mpsc, oneshot};

// Actor pattern: state dilindungi dalam satu task
// Komunikasi melalui message (channel)

enum PesananAktor {
    Tambah { nilai: i32 },
    Dapatkan { balasan: oneshot::Sender<i32> },
    Henti,
}

async fn jalankan_aktor(mut rx: mpsc::Receiver<PesananAktor>) {
    let mut state = 0i32;
    while let Some(pesanan) = rx.recv().await {
        match pesanan {
            PesananAktor::Tambah { nilai } => {
                state += nilai;
            }
            PesananAktor::Dapatkan { balasan } => {
                let _ = balasan.send(state);
            }
            PesananAktor::Henti => break,
        }
    }
}

#[tokio::main]
async fn main() {
    let (tx, rx) = mpsc::channel(32);
    tokio::spawn(jalankan_aktor(rx));

    tx.send(PesananAktor::Tambah { nilai: 10 }).await.unwrap();
    tx.send(PesananAktor::Tambah { nilai: 5 }).await.unwrap();

    let (btx, brx) = oneshot::channel();
    tx.send(PesananAktor::Dapatkan { balasan: btx }).await.unwrap();
    println!("State: {}", brx.await.unwrap()); // 15

    tx.send(PesananAktor::Henti).await.unwrap();
}
```

---

# 8. Streams dan Async Data Flow

## Apa itu Stream?

```rust
// Future = satu nilai pada masa hadapan
// Stream = banyak nilai pada masa hadapan (async iterator)

// trait Stream {
//     type Item;
//     fn poll_next(self: Pin<&mut Self>, cx: &mut Context<'_>)
//         -> Poll<Option<Self::Item>>;
// }

// Anggap: Iterator::next() → Option<T>
//         Stream::poll_next() → Poll<Option<T>>
```

## Guna Stream

```rust
use tokio_stream::{self as stream, StreamExt};
use tokio::time::{interval, Duration};

#[tokio::main]
async fn main() {
    // ── Stream dari iterator biasa ─────────────────────────────
    let mut s = stream::iter(vec![1, 2, 3, 4, 5]);
    while let Some(val) = s.next().await {
        println!("{}", val);
    }

    // ── Stream dengan adapter (macam Iterator) ─────────────────
    let jumlah: i32 = stream::iter(1..=10)
        .filter(|x| x % 2 == 0)
        .map(|x| x * x)
        .fold(0, |acc, x| acc + x)
        .await;
    // Nak proses banyak FUTURE serentak dalam stream (contoh: 4 request
    // HTTP sekali gus)? Itu buffer_unordered(4) daripada crate `futures`
    // (futures::StreamExt), bukan tokio_stream. Jangan import kedua-dua
    // trait StreamExt dalam skop yang sama: nama method bertembung.

    println!("Jumlah: {}", jumlah);

    // ── Stream dari channel ────────────────────────────────────
    let (tx, rx) = tokio::sync::mpsc::channel(10);

    tokio::spawn(async move {
        for i in 0..5 {
            tx.send(i).await.unwrap();
            tokio::time::sleep(Duration::from_millis(100)).await;
        }
    });

    let mut rx_stream = tokio_stream::wrappers::ReceiverStream::new(rx);
    while let Some(val) = rx_stream.next().await {
        println!("Stream: {}", val);
    }

    // ── Interval stream ────────────────────────────────────────
    let mut ticker = interval(Duration::from_millis(500));
    for _ in 0..3 {
        ticker.tick().await;
        println!("Tick!");
    }
}
```

## Proses Stream Serentak

```rust
use futures::stream::{self, StreamExt};

#[tokio::main]
async fn main() {
    let url_list = vec!["url1", "url2", "url3", "url4", "url5"];

    // buffer_unordered = proses N serentak, hasilkan ikut turutan siap
    let hasil: Vec<_> = stream::iter(url_list)
        .map(|url| async move {
            // Simulate HTTP request
            tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
            format!("Data dari {}", url)
        })
        .buffer_unordered(3) // max 3 serentak
        .collect()
        .await;

    println!("{:?}", hasil);

    // buffered = sama tapi kekalkan urutan input
    let hasil_tertib: Vec<_> = stream::iter(vec![1, 2, 3])
        .map(|n| async move { n * 2 })
        .buffered(2)
        .collect()
        .await;

    println!("{:?}", hasil_tertib); // [2, 4, 6] — dalam urutan
}
```

---

# 9. Cancellation dan Graceful Shutdown

## Cancellation dalam Async Rust

```rust
use tokio::time::{sleep, Duration};

// Apabila Future di-drop → ia di-cancel!
// Ini adalah "cancellation by drop"

async fn task_yang_boleh_cancel() {
    println!("Mula");
    sleep(Duration::from_secs(10)).await; // boleh di-cancel di sini
    println!("Selesai"); // mungkin tidak dicapai!
}

#[tokio::main]
async fn main() {
    // select! cancel future yang kalah
    tokio::select! {
        _ = task_yang_boleh_cancel() => println!("Task selesai"),
        _ = sleep(Duration::from_secs(1)) => println!("Timeout — task di-cancel!"),
    }
    // task_yang_boleh_cancel di-drop apabila timeout menang
}
```

## CancellationToken — Cancel Eksplisit

```toml
tokio-util = "0.7"
```

```rust
use tokio_util::sync::CancellationToken;
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    let token = CancellationToken::new();

    // Spawn beberapa task yang akan cancel bila diminta
    for i in 0..3 {
        let t = token.clone();
        tokio::spawn(async move {
            tokio::select! {
                _ = t.cancelled() => {
                    println!("Task {} di-cancel", i);
                }
                _ = buat_kerja(i) => {
                    println!("Task {} selesai", i);
                }
            }
        });
    }

    sleep(Duration::from_millis(500)).await;

    // Cancel semua task
    println!("Menghantar signal cancel...");
    token.cancel();

    sleep(Duration::from_millis(100)).await;
    println!("Selesai");
}

async fn buat_kerja(id: usize) {
    sleep(Duration::from_secs(10)).await;
    println!("Kerja {} selesai (tidak akan capai ini)", id);
}
```

## Graceful Shutdown — Signal OS

> Untuk pelayan Axum (`with_graceful_shutdown`, stop timeout pengurus servis, apa yang klien
> lihat bila proses dibunuh): [Deployment › Graceful Shutdown](deployment.md#graceful-shutdown).

```rust
use tokio::signal;
use tokio::sync::broadcast;

#[tokio::main]
async fn main() {
    let (shutdown_tx, _) = broadcast::channel::<()>(1);

    // Spawn worker tasks (simpan handle supaya boleh tunggu mereka berhenti)
    let mut handles = Vec::new();
    for i in 0..3 {
        let mut rx = shutdown_tx.subscribe();
        handles.push(tokio::spawn(async move {
            loop {
                tokio::select! {
                    _ = rx.recv() => {
                        println!("Worker {} menerima shutdown signal", i);
                        // Buat cleanup di sini
                        break;
                    }
                    _ = buat_kerja_berterusan(i) => {}
                }
            }
            println!("Worker {} berhenti dengan bersih", i);
        }));
    }

    // Tunggu signal dari OS (Ctrl+C atau SIGTERM)
    tokio::select! {
        _ = signal::ctrl_c() => {
            println!("\nCtrl+C diterima!");
        }
        _ = signal_sigterm() => {
            println!("SIGTERM diterima!");
        }
    }

    println!("Menghantar shutdown signal kepada semua worker...");
    let _ = shutdown_tx.send(());

    // Tunggu SETIAP worker habis cleanup. (Jangan "sleep 5 saat dan harap":
    // terlalu singkat = cleanup terpotong, terlalu lama = shutdown lambat.)
    // Production: bungkus dengan tokio::time::timeout sebagai had atas.
    for h in handles {
        let _ = h.await;
    }
    println!("Shutdown selesai.");
}

async fn buat_kerja_berterusan(id: usize) {
    tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
}

#[cfg(unix)]
async fn signal_sigterm() {
    use tokio::signal::unix::{signal, SignalKind};
    let mut stream = signal(SignalKind::terminate()).unwrap();
    stream.recv().await;
}

#[cfg(not(unix))]
async fn signal_sigterm() {
    // Windows tiada SIGTERM — tunggu selamanya
    std::future::pending::<()>().await;
}
```

## Cleanup yang Selamat Semasa Cancel

```rust
use tokio::time::{sleep, Duration};

// AWAS: Bila Future di-cancel, kod selepas .await MUNGKIN tidak berjalan
// Guna Drop trait untuk pastikan cleanup berlaku

struct Sambungan {
    id: u32,
}

impl Sambungan {
    async fn buat(id: u32) -> Self {
        println!("Membuka sambungan {}", id);
        sleep(Duration::from_millis(10)).await;
        Sambungan { id }
    }

    async fn guna(&self) {
        println!("Menggunakan sambungan {}", self.id);
        sleep(Duration::from_secs(5)).await; // boleh di-cancel di sini
        println!("Selesai guna sambungan {}", self.id); // mungkin tidak dicapai
    }
}

// Drop dipanggil bila nilai di-drop — termasuk bila future di-cancel.
// (Pengecualian: nilai yang dibocorkan dengan mem::forget, atau proses yang
//  ditamatkan secara paksa.)
impl Drop for Sambungan {
    fn drop(&mut self) {
        println!("Sambungan {} ditutup (Drop dipanggil)", self.id);
        // Cleanup synchronous boleh dibuat di sini
        // TAPI: tidak boleh .await dalam Drop!
    }
}

#[tokio::main]
async fn main() {
    let sambungan = Sambungan::buat(1).await;

    tokio::select! {
        _ = sambungan.guna() => println!("Selesai"),
        _ = sleep(Duration::from_millis(500)) => println!("Timeout"),
    }
    // sambungan di-drop di hujung main → Drop berjalan, walaupun guna() di-cancel
}
```

---

# 10. Testing Async Rust

## Test Asas

```rust
// Tambah #[tokio::test] untuk async test
#[cfg(test)]
mod tests {
    use super::*;
    use tokio::time::{sleep, Duration};

    #[tokio::test]
    async fn test_mudah() {
        let hasil = fungsi_async().await;
        assert_eq!(hasil, 42);
    }

    #[tokio::test]
    async fn test_dengan_timeout() {
        // Test gagal kalau lebih 1 saat
        let hasil = tokio::time::timeout(
            Duration::from_secs(1),
            fungsi_yang_sepatutnya_pantas()
        ).await;

        assert!(hasil.is_ok(), "Test timeout!");
    }

    // Runtime current_thread untuk test yang tidak perlu multi-thread
    #[tokio::test(flavor = "current_thread")]
    async fn test_single_thread() {
        assert_eq!(1 + 1, 2);
    }

    // Multi-thread dengan bilangan thread tertentu
    #[tokio::test(flavor = "multi_thread", worker_threads = 2)]
    async fn test_multi_thread() {
        let handle1 = tokio::spawn(async { 1 });
        let handle2 = tokio::spawn(async { 2 });
        let (a, b) = tokio::join!(handle1, handle2);
        assert_eq!(a.unwrap() + b.unwrap(), 3);
    }
}

async fn fungsi_async() -> i32 { 42 }
async fn fungsi_yang_sepatutnya_pantas() -> i32 { 1 }
```

## Mock dan Dependency Injection

> 💡 Sejak **Rust 1.75**, `async fn` boleh ditulis terus dalam trait **tanpa** crate `async_trait`.
> Tetapi trait itu belum boleh digunakan sebagai `dyn Trait` (contoh `Box<dyn HttpClient>` di bawah).
> Untuk `dyn`, crate `async_trait` masih diperlukan. Kalau guna generic (`Servis<C: HttpClient>`), tak perlu.

```rust
use async_trait::async_trait;

// Guna trait untuk dependency injection dalam async
// #[async_trait] diperlukan di sini kerana kita guna Box<dyn HttpClient>
#[async_trait]
pub trait HttpClient: Send + Sync {
    async fn get(&self, url: &str) -> Result<String, String>;
}

pub struct Servis {
    client: Box<dyn HttpClient>,
}

impl Servis {
    pub fn baru(client: Box<dyn HttpClient>) -> Self {
        Servis { client }
    }

    pub async fn dapatkan_data(&self, id: u32) -> Result<String, String> {
        let url = format!("https://api.example.com/data/{}", id);
        self.client.get(&url).await
    }
}

// Mock untuk testing
struct MockClient {
    respons: String,
}

#[async_trait]
impl HttpClient for MockClient {
    async fn get(&self, _url: &str) -> Result<String, String> {
        Ok(self.respons.clone())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_servis_dengan_mock() {
        let mock = MockClient { respons: r#"{"id":1,"nama":"Ali"}"#.into() };
        let servis = Servis::baru(Box::new(mock));

        let hasil = servis.dapatkan_data(1).await.unwrap();
        assert!(hasil.contains("Ali"));
    }
}
```

## Test Masa (Time Manipulation)

> ⚠️ `pause()` dan `advance()` perlukan feature **`test-util`**, yang **tidak** termasuk
> dalam `full`. Tambah dalam `Cargo.toml`:
> `[dev-dependencies] tokio = { version = "1", features = ["full", "test-util"] }`.

```rust
#[cfg(test)]
mod tests {
    use tokio::time::{pause, advance, Duration, Instant};

    #[tokio::test]
    async fn test_dengan_masa_palsu() {
        // pause() hentikan masa sebenar
        tokio::time::pause();

        let mula = Instant::now();

        // advance() gerakkan masa ke hadapan tanpa tunggu sebenar
        tokio::time::advance(Duration::from_secs(60)).await;

        let berlalu = mula.elapsed();
        assert!(berlalu >= Duration::from_secs(60));
        // Test berlaku SEGERA walaupun "60 saat" berlalu!
    }

    #[tokio::test]
    async fn test_cache_expire() {
        tokio::time::pause();

        let cache = Cache::baru(Duration::from_secs(30));
        cache.simpan("kunci", "nilai");

        assert!(cache.dapatkan("kunci").is_some());

        // Simulasi masa berlalu 31 saat
        tokio::time::advance(Duration::from_secs(31)).await;

        assert!(cache.dapatkan("kunci").is_none()); // expired!
    }
}
```

## Hindari Test yang Fragile

```rust
// ❌ FRAGILE: bergantung pada timing sebenar
#[tokio::test]
async fn test_fragile() {
    tokio::spawn(async {
        tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
        // update global state
    });

    tokio::time::sleep(tokio::time::Duration::from_millis(200)).await; // harap cukup masa
    // Bergantung pada timing! Boleh gagal dalam CI yang lambat
}

// ✔ KUKUH: guna synchronization
#[tokio::test]
async fn test_kukuh() {
    let (tx, rx) = tokio::sync::oneshot::channel();

    tokio::spawn(async move {
        tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
        tx.send(()).unwrap(); // signal bila selesai
    });

    rx.await.unwrap(); // tunggu signal, bukan timing
    // Test ini sentiasa betul tanpa mengira kelajuan sistem!
}
```

---

# 11. Production-Oriented Guidance

## Structured Logging dalam Async

```toml
[dependencies]
tracing = "0.1"
tracing-subscriber = { version = "0.3", features = ["env-filter"] }
```

```rust
use tracing::{info, warn, error, instrument, Span};
use uuid::Uuid;

// #[instrument] tambah span untuk setiap fungsi
#[instrument(fields(request_id = %Uuid::new_v4()))]
async fn tangani_request(pengguna_id: u32) -> Result<String, String> {
    info!("Mula proses request untuk pengguna {}", pengguna_id);

    let data = ambil_data(pengguna_id).await?;

    info!("Berjaya ambil data");
    Ok(data)
}

#[instrument(skip(id), fields(id = id))]
async fn ambil_data(id: u32) -> Result<String, String> {
    // Span otomatik merekod masa
    tokio::time::sleep(tokio::time::Duration::from_millis(10)).await;
    Ok(format!("Data untuk {}", id))
}

fn setup_tracing() {
    tracing_subscriber::fmt()
        .with_env_filter("info")  // RUST_LOG=debug untuk debug
        .json()                    // JSON untuk production
        .init();
}
```

## Metrics dan Observability

```rust
// Guna tokio-metrics untuk memantau task
// Cargo.toml: tokio-metrics = "0.4"
use tokio_metrics::TaskMonitor;

async fn dengan_metrics() {
    let monitor = TaskMonitor::new();

    // Instrument task
    let handle = tokio::spawn(monitor.instrument(async {
        // kerja task
    }));

    handle.await.unwrap();

    // Baca metrics
    let metrics = monitor.cumulative();
    println!("Mean poll duration: {:?}", metrics.mean_poll_duration());
    println!("Slow polls: {}", metrics.total_slow_poll_count);
}
```

## Configuration Best Practices

```rust
// Konfigurasi runtime untuk production

fn bina_runtime() -> tokio::runtime::Runtime {
    tokio::runtime::Builder::new_multi_thread()
        // Bilangan thread = bilangan teras CPU. Ini sudah default Tokio;
        // ditulis di sini supaya jelas. std sudah ada fungsinya (tiada crate num_cpus).
        .worker_threads(std::thread::available_parallelism().map_or(1, |n| n.get()))
        // Thread pool untuk blocking tasks
        .max_blocking_threads(512)
        // Nama thread untuk debugging
        .thread_name("tokio-worker")
        // Hook untuk monitoring
        .on_thread_start(|| {
            tracing::debug!("Worker thread dimulakan");
        })
        .on_thread_stop(|| {
            tracing::debug!("Worker thread dihentikan");
        })
        .enable_all()
        .build()
        .expect("Gagal bina Tokio runtime")
}
```

## Pengendalian Panic

```rust
// Panic dalam spawn task tidak propagate secara automatik!
// Perlu tangkap sendiri

#[tokio::main]
async fn main() {
    let handle = tokio::spawn(async {
        panic!("Task panic!"); // ini TIDAK crash program terus
    });

    // Tangkap panic dari task
    match handle.await {
        Ok(nilai)  => println!("Task selesai: {:?}", nilai),
        Err(e) if e.is_panic() => {
            eprintln!("Task panic: {:?}", e);
            // Log, alert, restart task jika perlu
        }
        Err(e) => eprintln!("Task error: {:?}", e),
    }
}
```

## Had Keserentakan dan Backpressure

Dua masalah berbeza yang selalu dikelirukan:

| Masalah | Soalan | Alat |
|---|---|---|
| **Had keserentakan** | "Berapa banyak kerja boleh berjalan *serentak*?" (contoh: maks 10 sambungan DB) | `Semaphore` — contoh dan makmal dalam [Async/Await Asas › Semaphore](async.md#semaphore--hadkan-concurrency) |
| **Had kadar** (*rate limit*) | "Berapa banyak permintaan *sesaat*?" | Token bucket — lihat [Web Security › Rate Limiting](web_security.md#bahagian-8-rate-limiting--brute-force-) |
| **Backpressure** | "Apa jadi bila pengeluar lebih laju daripada pengguna?" | Channel **berhad** (`mpsc::channel(n)`): `send().await` menunggu bila penuh, jadi pengeluar diperlahankan secara semula jadi |

Elak `mpsc::unbounded_channel` untuk data dari luar (contohnya permintaan rangkaian):
kalau pengguna lambat, memori akan terus membesar tanpa had.

## Panduan Ringkas Production

```
1. LOGGING
   ✔ Guna tracing, bukan println!
   ✔ Structured logging (JSON) untuk production
   ✔ Masukkan trace_id/request_id dalam setiap log
   ✔ Asingkan log level (ERROR untuk alert, INFO untuk audit)

2. ERROR HANDLING
   ✔ Jangan unwrap() dalam production code
   ✔ Tangkap panic dari spawn task
   ✔ Tambah context ke setiap error (anyhow::Context)
   ✔ Distinguish recoverable vs unrecoverable errors

3. PERFORMANCE
   ✔ Profile dulu, optimize kemudian
   ✔ Elak blocking dalam async context
   ✔ Guna spawn_blocking untuk CPU work
   ✔ Pantau slow poll: peraturan praktikal Alice Ryhl (penyelenggara Tokio,
     "Async: What is blocking?") ialah tidak lebih 10–100 µs antara setiap
     .await, bergantung pada jenis aplikasi
   ✔ Buffer channel yang sesuai (jangan terlalu besar/kecil)

4. RELIABILITY
   ✔ Implement graceful shutdown
   ✔ Guna timeout untuk semua I/O
   ✔ Retry dengan exponential backoff
   ✔ Circuit breaker untuk dependencies

5. TESTING
   ✔ Test async code dengan #[tokio::test]
   ✔ Guna tokio::time::pause() untuk time-based tests
   ✔ Mock external dependencies
   ✔ Test cancellation paths

6. DEBUGGING
   ✔ tokio-console untuk lihat task secara langsung: tambah crate
     console-subscriber, bina dengan RUSTFLAGS="--cfg tokio_unstable",
     kemudian jalankan arahan `tokio-console`
   ✔ Log task lifecycle events
```

---

# ✅ Semak Kefahaman

**1.** Kenapa `poll` menerima `self: Pin<&mut Self>` dan bukan `&mut self`?

<details><summary>Jawapan</summary>

Future yang dijana `async` mungkin menyimpan reference ke dalam dirinya sendiri merentas
`.await`. `Pin` menjamin future itu tidak dipindah selepas mula di-poll, jadi reference
dalaman kekal sah.
</details>

**2.** `tokio::join!(a, b)` atau `tokio::spawn(a); tokio::spawn(b)`: yang mana boleh
menggunakan dua teras CPU serentak?

<details><summary>Jawapan</summary>

`spawn` (pada runtime multi-thread). `join!` menjalankan kedua-duanya dalam task yang
sama: serentak, tetapi tidak selari.
</details>

**3.** Anda drop `JoinHandle` tanpa `.await`. Adakah task itu dibatalkan?

<details><summary>Jawapan</summary>

Tidak. Task Tokio terus berjalan sehingga siap; hanya hasilnya yang hilang. Untuk
membatalkan, guna `JoinHandle::abort()`, `JoinSet` (abort semua bila di-drop) atau
`CancellationToken`.
</details>

# 📌 Intipati

- Future ialah state machine yang di-`poll` oleh executor; `Pending` + waker = "panggil
  saya semula bila sedia".
- Future yang dijana `async` mungkin merujuk diri sendiri, sebab itu ia perlu di-**pin**
  sebelum di-poll melalui `&mut`. `pin!` untuk stack, `Box::pin` untuk simpan/pulang.
- Kod yang **block** (I/O std, `thread::sleep`, kerja CPU) menghentikan thread executor:
  `spawn_blocking`, versi async, atau Rayon.
- Task yang di-spawn mesti `'static + Send`; `JoinSet` untuk mengurus banyak task.
- Future yang di-drop dibatalkan di titik `.await` terakhirnya: reka kod supaya
  pembatalan di mana-mana `.await` selamat.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Async/Await Asas](async.md) | Sintaks, alat harian, makmal dan ralat biasa |
| [Smart Pointers](smart_pointers.md) | `Box`, `Arc` yang digunakan bersama `Pin` dan task |
| [Data Race Detection › Send & Sync](data_race_detection.md#bab-1-garanti-compiler--send--sync-) | Asas `Send`/`Sync` untuk task |
| [Unit Testing › Async Tests](unit_testing.md#bahagian-6-async-tests-) | `#[tokio::test]` |
| [Audit Trail & Logging](audit_trail_logging.md) | `tracing` dan `#[instrument]` dalam kod async |
| [Axum Guide](axum_guide.md) | Graceful shutdown dan state dalam pelayan HTTP |

---

# 📋 Rujukan Pantas

### Pilih Synchronization Primitive

```
Bila data hanya perlu dibaca → Arc<T>
Bila data perlu ditulis, async context → Arc<tokio::sync::Mutex<T>>
Bila data perlu ditulis, sync context → Arc<std::sync::Mutex<T>>
Bila banyak reader, sikit writer → Arc<tokio::sync::RwLock<T>>
Hantar nilai satu kali → oneshot::channel
Hantar banyak nilai (1 producer) → mpsc::channel
Hantar banyak nilai (N producer) → mpsc::channel + tx.clone()
Broadcast ke semua → broadcast::channel
Nilai terkini sahaja → watch::channel
```

### Cargo.toml untuk Async Rust

```toml
[dependencies]
tokio        = { version = "1", features = ["full"] }
tokio-stream = "0.1"
tokio-util   = "0.7"
futures      = "0.3"
async-trait  = "0.1"
tracing      = "0.1"

[dev-dependencies]
tokio        = { version = "1", features = ["full", "test-util"] }
tracing-subscriber = { version = "0.3", features = ["env-filter"] }
```

---

*Async Rust: kompleks di permukaan, kukuh di dalam.*
*Faham model mental — selebihnya adalah detail.* 🦀
