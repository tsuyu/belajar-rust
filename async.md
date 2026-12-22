# ⚡ Async/Await dalam Rust — Asas dengan Tokio

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md), [Closures & Iterators](closures_iterators.md), [Error Handling](error_handling.md)
>
> 🎯 **Anda akan boleh:**
> - tulis kod `async`/`.await` dengan Tokio dan terangkan kenapa future malas
> - jalankan kerja serentak dengan `spawn`, `join!`, `select!` dan `timeout`
> - hadkan keserentakan dengan `Semaphore` dan pilih channel/Mutex yang betul
> - baca dan betulkan 5 ralat async yang paling biasa
>
> ➡️ **Seterusnya:** [Async Rust Lanjutan](async_rust_guide.md) · 🔗 **Berkaitan:** [Async Rust Lanjutan](async_rust_guide.md), [Multithreading](multithreading.md)
<!-- meta:end -->

> Async/await dengan Tokio, langkah demi langkah.
> Bab ini rumah **canonical** untuk: `async fn`/`.await`, setup Tokio, `spawn`, `join!`,
> `try_join!`, `select!`, `timeout`, channel async (mpsc, oneshot, broadcast, watch),
> Mutex/RwLock async, Semaphore dan retry.

> 🧭 **Pasangan bab:** apa yang berlaku *di bawah tabir* (trait `Future`, polling, waker,
> state machine, `Pin`, executor), perangkap blocking, `JoinSet`, Stream, cancellation,
> penutupan yang teratur dan testing ada dalam [Async Rust Lanjutan](async_rust_guide.md).
> Belum biasa dengan thread? Baca [Multithreading](multithreading.md) dulu.

---

## 🎬 Senario: Satu Kaunter, Lapan Pesanan

Kedai anda terima 8 pesanan online serentak. Setiap pesanan perlu "tanya gudang" sama ada
stok ada, dan setiap pertanyaan ambil kira-kira 100 ms (masa rangkaian).

```text
Cara 1 — satu per satu:     8 × 100 ms = 800 ms. CPU hampir sepanjang masa menganggur.
Cara 2 — satu thread setiap pesanan: laju, tetapi 10 000 pesanan = 10 000 thread OS.
Cara 3 — async:             semua 8 pertanyaan "menunggu" serentak dalam beberapa
                            thread sahaja; siap dalam ~100 ms.
```

Tetapi kalau anda hantar **semua** 10 000 pertanyaan serentak, gudang pula akan tumbang.
Bab ini ajar cara menjalankan kerja serentak, mengehadkannya, meletakkan had masa, dan
mengumpul hasilnya. Makmal di hujung bab ialah sistem pesanan ini.

## 🤔 Fikir Dulu

1. Kalau anda panggil `async fn` tetapi tidak menulis `.await`, adakah kod di dalamnya
   berjalan?
2. Apa beza "serentak" (*concurrent*) dengan "selari" (*parallel*)?
3. Apa jadi kalau satu task async memanggil `std::thread::sleep(5 saat)`?

<details>
<summary>💡 Petunjuk</summary>

1. Tidak. Future dalam Rust malas (*lazy*). Lihat [Bab 1](#future-tidak-buat-apa-apa-tanpa-await).
2. Serentak = banyak kerja *bergilir* semasa menunggu; selari = banyak kerja berjalan
   pada teras CPU berbeza pada saat yang sama. Async memberi serentak; thread memberi
   selari.
3. Seluruh thread executor tersekat, jadi task lain pada thread itu turut terhenti. Lihat
   [Cari bug](#-semak-kefahaman) dan [Async Rust Lanjutan › Blocking](async_rust_guide.md#bab-4-blocking-pitfalls-).
</details>

---

## Apa Itu Async Programming?

```
SYNCHRONOUS (blocking) — satu kerja selesai dulu, baru yang lain:

  Thread 1: ──[Baca fail A]──────────────[Baca fail B]──────────────▶
                              tunggu...                   tunggu...
  Masa:      0ms             500ms        500ms           1000ms    1000ms

ASYNCHRONOUS (non-blocking) — tunggu sambil buat kerja lain:

  Task 1:   ──[Mula baca A]──[...]──────────────────[Dapat A]──────▶
                 ↓ yield                                 ↑
  Task 2:         ──[Mula baca B]──[...]──────[Dapat B]────────────▶

  Masa:      0ms              500ms (siap KEDUA-DUA!)

Async = Buat banyak kerja dalam masa yang sama, tanpa thread baru!
```

---

## Kenapa Async dalam Rust?

```text
Masalah:
  Server web perlu layan 10,000 sambungan serentak.

  Cara lama (1 thread OS per sambungan):
    Setiap thread rizab ruang stack (contohnya 2 MB untuk thread Rust,
    8 MB untuk thread utama Linux). Memori sebenar yang digunakan lebih
    kecil, tetapi 10,000 thread bermakna banyak context switch, kos
    penjadualan oleh OS, dan had bilangan thread sistem.

  Cara async:
    Beberapa thread OS (biasanya satu setiap teras CPU) menjalankan
    ribuan task. Task yang menunggu I/O tidak menggunakan thread langsung;
    ia hanya state kecil dalam memori.
```

| | Thread OS | Task async (Tokio) |
|---|---|---|
| Siapa jadualkan | Kernel OS | Runtime (executor) dalam program anda |
| Kos mencipta | Panggilan sistem + rizab stack | Satu alokasi kecil (state future) |
| Bila menunggu I/O | Thread tidur, OS tukar thread | Task "yield", thread ambil task lain |
| Sesuai untuk | Kerja CPU (selari) | Banyak I/O serentak (rangkaian, DB, fail) |
| Bahaya utama | Terlalu banyak thread | Kod yang *block* thread executor |

Kelebihan async Rust:

- **Tiada alokasi tersembunyi dalam `async fn`.** Compiler tukar fungsi kepada state
  machine bersaiz tetap. Kos runtime datang daripada executor yang anda pilih (contohnya
  Tokio), bukan daripada bahasa.
- **Keselamatan memori yang sama** seperti kod biasa: borrow checker dan `Send`/`Sync`
  tetap disemak.
- **Tiada garbage collector**, jadi latency lebih mudah dijangka.

## 🍽️ Analogi: Restoran dengan Seorang Pelayan

| Konsep | Analogi | Dalam Rust |
|---|---|---|
| **Task** | Satu meja pelanggan | `tokio::spawn(...)` |
| **Executor** | Pelayan yang bergerak dari meja ke meja | Runtime Tokio |
| **`.await`** | "Saya tunggu makanan; layan meja lain dulu" | `fut.await` |
| **I/O** | Dapur yang memasak | Rangkaian, cakera, timer |
| **Waker** | Loceng dapur: "meja 3, makanan siap!" | Waker memberitahu executor |
| **Blocking** | Pelayan masuk dapur dan masak sendiri | `std::thread::sleep`, kerja CPU berat |

Seorang pelayan boleh layan 20 meja kerana kebanyakan masa setiap meja sedang *menunggu*.
Tetapi kalau pelayan itu berhenti untuk memasak (blocking), semua meja lain terbiar.

---

## Peta Pembelajaran

```
Bab 1  → Future & async/await Asas
Bab 2  → Tokio Runtime
Bab 3  → async Functions & Tasks
Bab 4  → join! & select! — Concurrent Execution
Bab 5  → Channels — Komunikasi Antara Tasks
Bab 6  → Mutex & Shared State
Bab 7  → Async I/O — Fail & Network
Bab 8  → Error Handling dalam Async
Bab 9  → Pattern Lanjutan: Semaphore & Retry
🔬     → Di Bawah Tabir (ringkas)
🧪     → Dari Salah ke Betul: 5 ralat async biasa
❓     → Apa Jadi Kalau…?
🏗️     → Makmal: Pemproses Pesanan Serentak (offline)
🌐     → Projek Sebenar: Async Web Scraper (perlu internet)
🏆     → Cabaran · ✅ Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan
```

---

# BAB 1: Future & async/await Asas 🌱

## Apa Itu Future?

```
Future<Output = T> adalah "janji" bahawa nilai T akan wujud pada masa depan.

Macam pesan makanan di restoran:
  - Pesan (create Future)   → dapat resit/nombor
  - Tunggu (await)          → duduk, boleh buat benda lain
  - Dapat makanan (resolve) → Future selesai, dapat nilai T

Berbeza dengan blocking:
  - Blocking: Berdiri depan dapur, halang semua orang lain
  - Async:    Duduk, bagi tempat orang lain, tunggu panggilan
```

```rust
// Cara declare async function
async fn sapa(nama: &str) -> String {
    format!("Hello, {}!", nama)
    // Rust transform ini kepada:
    // fn sapa(nama: &str) -> impl Future<Output = String>
}

// MESTI await untuk dapat nilai
#[tokio::main]
async fn main() {
    let mesej = sapa("Ali").await; // .await = tunggu future selesai
    println!("{}", mesej);         // "Hello, Ali!"

    // Tanpa .await — dapat Future, BUKAN nilai!
    let future = sapa("Siti");     // belum jalan lagi!
    let nilai  = future.await;     // baru jalan dan tunggu
    println!("{}", nilai);
}
```

---

## Future Tidak Buat Apa-Apa Tanpa .await

```rust
use tokio::time::{sleep, Duration};

async fn cetak_selepas(ms: u64, mesej: &str) {
    sleep(Duration::from_millis(ms)).await;
    println!("{}", mesej);
}

#[tokio::main]
async fn main() {
    // ⚠ INI TIDAK AKAN PRINT APA-APA!
    let _ = cetak_selepas(100, "Helo"); // create future tapi tak await!

    // ✔ Ini betul
    cetak_selepas(100, "Helo").await;
    println!("Selesai");
}
```

> 💡 **Peraturan #1:** Future dalam Rust adalah **lazy** — ia tidak lakukan apa-apa sehingga di-`await`.
> Ini berbeza dengan JavaScript `Promise` yang terus mula bila dibuat!

---

## async Block

```rust
#[tokio::main]
async fn main() {
    // async block — inline future
    let hasil = async {
        let a = 10;
        let b = 20;
        a + b  // return value dari async block
    }.await;

    println!("Hasil: {}", hasil); // 30

    // async block boleh capture variables
    let nama = "Ali";
    let sapa = async move {
        format!("Salam, {}!", nama) // capture nama dengan move
    }.await;
    println!("{}", sapa);
}
```

---

## 🧠 Brain Teaser #1

Apa output kod ini, dan mengapa?

```rust
use tokio::time::{sleep, Duration};

async fn tugas(id: u32) {
    println!("Mula tugas {}", id);
    sleep(Duration::from_millis(100)).await;
    println!("Siap tugas {}", id);
}

#[tokio::main]
async fn main() {
    tugas(1).await;
    tugas(2).await;
    println!("Semua siap!");
}
```

<details>
<summary>👀 Jawapan</summary>

Output:
```
Mula tugas 1
Siap tugas 1
Mula tugas 2
Siap tugas 2
Semua siap!
```

`.await` satu-satu bermakna **sequential** — tugas 1 mesti siap dulu, baru tugas 2 mula. Walaupun ini async, ia tidak concurrent! Untuk concurrent, guna `tokio::join!` atau `tokio::spawn`.
</details>

---

# BAB 2: Tokio Runtime ⚙️

## Setup Tokio

```toml
# Cargo.toml
[dependencies]
tokio = { version = "1", features = ["full"] }
```

```rust,ignore
// Cara 1: #[tokio::main] macro — paling biasa
#[tokio::main]
async fn main() {
    println!("Dalam tokio runtime!");
}

// Cara 2: Manual runtime — untuk kawalan lebih
use tokio::runtime::Runtime;

fn main() {
    let rt = Runtime::new().unwrap();
    rt.block_on(async {
        println!("Dalam runtime manual!");
    });
}

// Cara 3: multi-thread runtime
#[tokio::main(flavor = "multi_thread", worker_threads = 4)]
async fn main() {
    println!("4 worker threads!");
}

// Cara 4: single-thread runtime (untuk embedded / testing)
#[tokio::main(flavor = "current_thread")]
async fn main() {
    println!("Single thread runtime!");
}
```

---

## Cara Tokio Bekerja

```
Tokio Runtime:

  ┌─────────────────────────────────────────────────┐
  │                  TOKIO RUNTIME                  │
  │                                                 │
  │  Thread Pool (worker threads)                   │
  │  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐       │
  │  │  T1  │  │  T2  │  │  T3  │  │  T4  │       │
  │  └──┬───┘  └──┬───┘  └──┬───┘  └──┬───┘       │
  │     │         │          │          │           │
  │  Task Queue (work-stealing)                     │
  │  ┌───────┬───────┬───────┬───────┬───────┐     │
  │  │Task A │Task B │Task C │Task D │Task E │     │
  │  └───────┴───────┴───────┴───────┴───────┘     │
  │                                                 │
  │  I/O Event Loop (epoll/kqueue/IOCP)             │
  └─────────────────────────────────────────────────┘

  Bila task .await (tunggu I/O):
  1. Task yield — bagi thread kepada task lain
  2. I/O event loop pantau descriptor
  3. Bila I/O siap → task masuk queue semula
  4. Worker thread ambil dan teruskan task
```

---

## tokio::spawn — Buat Task Baru

```rust
use tokio::time::{sleep, Duration};

async fn kerja(id: u32, ms: u64) -> String {
    println!("  Task {} mula", id);
    sleep(Duration::from_millis(ms)).await;
    println!("  Task {} siap", id);
    format!("Hasil task {}", id)
}

#[tokio::main]
async fn main() {
    // spawn — jalankan task secara concurrent (tidak tunggu)
    let handle1 = tokio::spawn(kerja(1, 300));
    let handle2 = tokio::spawn(kerja(2, 100));
    let handle3 = tokio::spawn(kerja(3, 200));

    // .await pada JoinHandle untuk tunggu dan dapat hasil
    let r1 = handle1.await.unwrap();
    let r2 = handle2.await.unwrap();
    let r3 = handle3.await.unwrap();

    println!("{}", r1);
    println!("{}", r2);
    println!("{}", r3);

    // Output: Task 2 siap dulu (paling cepat 100ms)
    //         Task 3 siap (200ms)
    //         Task 1 siap (300ms)
    //         — bukan mengikut urutan spawn!
}
```

---

# BAB 3: async Functions & Tasks 🔨

## Sequential vs Concurrent

```rust
use tokio::time::{sleep, Duration, Instant};

async fn muat_turun(nama: &str, ms: u64) -> String {
    println!("  ⬇ Muat turun {} dimulakan...", nama);
    sleep(Duration::from_millis(ms)).await;
    println!("  ✔ {} siap!", nama);
    format!("data:{}", nama)
}

#[tokio::main]
async fn main() {
    // ❌ SEQUENTIAL — lambat!
    let mula = Instant::now();
    let a = muat_turun("fail_A", 300).await;
    let b = muat_turun("fail_B", 200).await;
    let c = muat_turun("fail_C", 100).await;
    println!("Sequential: {}ms\n", mula.elapsed().as_millis()); // ~600ms

    // ✔ CONCURRENT — laju!
    let mula = Instant::now();
    let (a, b, c) = tokio::join!(
        muat_turun("fail_A", 300),
        muat_turun("fail_B", 200),
        muat_turun("fail_C", 100),
    );
    println!("Concurrent: {}ms", mula.elapsed().as_millis()); // ~300ms!
}
```

```
Sequential (total ~600ms):
  [──A 300ms──][──B 200ms──][──C 100ms──]

Concurrent (total ~300ms):
  [──────A 300ms──────]
  [────B 200ms────]
  [──C 100ms──]
  Semua jalan serentak, tunggu yang paling lambat!
```

---

## Perbezaan spawn vs join

```rust
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    // tokio::join! — tunggu SEMUA selesai, jalankan dalam task yang sama
    let (a, b) = tokio::join!(
        async { sleep(Duration::from_millis(100)).await; "A" },
        async { sleep(Duration::from_millis(200)).await; "B" },
    );
    println!("join: {}, {}", a, b);

    // tokio::spawn — buat task BEBAS, boleh jalan di thread lain
    // Lebih overhead tapi lebih fleksibel
    let h1 = tokio::spawn(async { "spawn A" });
    let h2 = tokio::spawn(async { "spawn B" });
    println!("spawn: {}, {}", h1.await.unwrap(), h2.await.unwrap());

    // Bila guna apa:
    // join! → task berkaitan, nak semua hasil, dalam satu fungsi
    // spawn → task bebas, nak jalankan "background task", thread lain
}
```

---

## 🧠 Brain Teaser #2

Berapa lama (anggaran) masa yang diambil?

```rust
use tokio::time::{sleep, Duration, Instant};

async fn lambat(ms: u64) -> u64 { sleep(Duration::from_millis(ms)).await; ms }

#[tokio::main]
async fn main() {
    let mula = Instant::now();

    let h1 = tokio::spawn(lambat(500));
    let h2 = tokio::spawn(lambat(300));

    let a = lambat(200).await;
    let r1 = h1.await.unwrap();
    let r2 = h2.await.unwrap();

    println!("{}ms", mula.elapsed().as_millis());
}
```

<details>
<summary>👀 Jawapan</summary>

**~500ms**

- `h1` dan `h2` di-spawn serentak (concurrent)
- `lambat(200).await` mula sambil h1 dan h2 jalan
- Selepas 200ms, lambat(200) siap
- `h1.await` — h1 masih jalan, tunggu sehingga 500ms
- `h2.await` — h2 dah siap (300ms < 500ms), terus return

Total = max(500, 300, 200) = **~500ms**

Kalau semua sequential: 500 + 300 + 200 = 1000ms!
</details>

---

# BAB 4: join! & select! — Concurrent Execution 🔀

## tokio::join! — Tunggu Semua

```rust
use tokio::time::{sleep, Duration};

async fn api_pengguna(id: u32) -> String {
    sleep(Duration::from_millis(100)).await;
    format!("Pengguna {}", id)
}

async fn api_pesanan(id: u32) -> Vec<String> {
    sleep(Duration::from_millis(150)).await;
    vec![format!("Pesanan A dari {}", id), format!("Pesanan B dari {}", id)]
}

async fn api_alamat(id: u32) -> String {
    sleep(Duration::from_millis(80)).await;
    format!("Jalan Maju, KL (user {})", id)
}

#[tokio::main]
async fn main() {
    let user_id = 42;

    // Buat 3 API call serentak — selesai dalam ~150ms (paling lambat)
    let (pengguna, pesanan, alamat) = tokio::join!(
        api_pengguna(user_id),
        api_pesanan(user_id),
        api_alamat(user_id),
    );

    println!("Pengguna: {}", pengguna);
    println!("Alamat:   {}", alamat);
    println!("Pesanan:  {:?}", pesanan);

    // join! dengan error handling — guna try_join!
    use tokio::try_join;

    async fn boleh_gagal(gagal: bool) -> Result<&'static str, &'static str> {
        if gagal { Err("Gagal!") } else { Ok("Berjaya") }
    }

    match try_join!(boleh_gagal(false), boleh_gagal(false)) {
        Ok((a, b)) => println!("try_join OK: {}, {}", a, b),
        Err(e)     => println!("try_join ERR: {}", e),
    }

    match try_join!(boleh_gagal(false), boleh_gagal(true)) {
        Ok(_)  => println!("OK"),
        Err(e) => println!("try_join gagal: {}", e), // "Gagal!"
    }
}
```

---

## tokio::select! — Ambil Yang Pertama Siap

```rust
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    // select! — ambil branch PERTAMA yang selesai, cancel yang lain
    tokio::select! {
        val = async { sleep(Duration::from_millis(200)).await; "lambat" } => {
            println!("Lambat menang: {}", val);
        }
        val = async { sleep(Duration::from_millis(100)).await; "cepat" } => {
            println!("Cepat menang: {}", val); // ← ini yang print!
        }
    }

    // select! dengan timeout pattern
    use tokio::time::timeout;

    let hasil = timeout(
        Duration::from_millis(50),
        async { sleep(Duration::from_millis(200)).await; "data" }
    ).await;

    match hasil {
        Ok(data)   => println!("Dapat: {}", data),
        Err(_)     => println!("Timeout! Terlalu lambat."), // ← ini
    }

    // select! dalam loop dengan had masa KESELURUHAN.
    // Future `tamat` mesti dicipta SEKALI di luar loop. Kalau ditulis
    // `sleep(500ms)` terus dalam select!, ia dicipta semula setiap pusingan
    // dan tidak akan pernah tercetus.
    // pin! diperlukan kerana select! hanya meminjam (&mut) future itu;
    // sebabnya diterangkan dalam Async Rust Lanjutan › Pin dan Unpin.
    let tamat = sleep(Duration::from_millis(350));
    tokio::pin!(tamat);
    let mut kiraan = 0u32;
    loop {
        tokio::select! {
            _ = sleep(Duration::from_millis(100)) => {
                kiraan += 1;
                println!("Tick #{}", kiraan);
            }
            _ = &mut tamat => {
                println!("Had masa keseluruhan tamat selepas {} tick", kiraan);
                break;
            }
        }
    }
}
```

---

## join! vs select! vs spawn

```
join!(a, b, c)    → Tunggu SEMUA selesai
                    Cancel mana-mana = semua dibatalkan
                    Guna: muat data dari pelbagai sumber

try_join!(a, b)   → Tunggu SEMUA, tapi stop bila ada Error
                    Guna: semua mesti berjaya untuk terus

select!(a, b, c)  → Ambil yang PERTAMA selesai, cancel lain
                    Guna: timeout, race condition, "mana cepat menang"

spawn(a); spawn(b)→ Jalankan BEBAS, boleh await kemudian
                    Guna: background tasks, long-running jobs
```

---

# BAB 5: Channels — Komunikasi Antara Tasks 📬

## mpsc — Multi-Producer Single-Consumer

```
Producer1 ──┐
Producer2 ──┼──▶  [ Channel Buffer ]  ──▶  Consumer
Producer3 ──┘
```

```rust
use tokio::sync::mpsc;
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    // Buat channel dengan buffer saiz 32
    let (tx, mut rx) = mpsc::channel::<String>(32);

    // Clone tx untuk beberapa producer
    let tx1 = tx.clone();
    let tx2 = tx.clone();
    drop(tx); // drop tx asal — hanya guna clone

    // Producer 1
    tokio::spawn(async move {
        for i in 1..=3 {
            let mesej = format!("P1: Mesej {}", i);
            tx1.send(mesej).await.unwrap();
            sleep(Duration::from_millis(100)).await;
        }
        println!("Producer 1 selesai");
    });

    // Producer 2
    tokio::spawn(async move {
        for i in 1..=3 {
            let mesej = format!("P2: Mesej {}", i);
            tx2.send(mesej).await.unwrap();
            sleep(Duration::from_millis(150)).await;
        }
        println!("Producer 2 selesai");
    });

    // Consumer — terima sehingga semua sender drop
    while let Some(mesej) = rx.recv().await {
        println!("Terima: {}", mesej);
    }
    println!("Channel ditutup, semua producer selesai");
}
```

---

## oneshot — Satu Nilai Sahaja

```rust
use tokio::sync::oneshot;

async fn buat_kiraan() -> u32 {
    tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
    42 // "jawapan kepada segala-galanya"
}

#[tokio::main]
async fn main() {
    // oneshot — hantar SATU nilai dari satu task ke satu task lain
    let (tx, rx) = oneshot::channel::<u32>();

    tokio::spawn(async move {
        let hasil = buat_kiraan().await;
        tx.send(hasil).unwrap(); // hantar sekali
    });

    match rx.await {
        Ok(nilai) => println!("Dapat: {}", nilai), // 42
        Err(_)    => println!("Sender di-drop!"),
    }
}
```

---

## broadcast — Satu ke Semua

```rust
use tokio::sync::broadcast;
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    // broadcast — banyak sender (Sender boleh di-clone), banyak receiver;
    // SETIAP receiver dapat SETIAP mesej
    let (tx, _) = broadcast::channel::<String>(16);

    // Buat 3 subscriber
    for i in 1..=3 {
        let mut rx = tx.subscribe();
        tokio::spawn(async move {
            while let Ok(msg) = rx.recv().await {
                println!("  Subscriber {}: terima '{}'", i, msg);
            }
        });
    }

    // Broadcast mesej
    sleep(Duration::from_millis(10)).await; // bagi masa subscriber ready
    tx.send("Salam semua!".to_string()).unwrap();
    tx.send("Mesej kedua".to_string()).unwrap();

    sleep(Duration::from_millis(100)).await;
    // Semua 3 subscriber dapat kedua-dua mesej!
}
```

---

## watch — Track Nilai Terkini

```rust
use tokio::sync::watch;
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    // watch — subscriber selalu dapat NILAI TERKINI (bukan semua nilai)
    let (tx, rx) = watch::channel("status: starting".to_string());

    // Buat watcher
    let mut rx_clone = rx.clone();
    tokio::spawn(async move {
        loop {
            // changed() — tunggu sehingga nilai berubah
            if rx_clone.changed().await.is_err() { break; }
            println!("  Status berubah: {}", *rx_clone.borrow());
        }
    });

    sleep(Duration::from_millis(50)).await;
    tx.send("status: running".to_string()).unwrap();
    sleep(Duration::from_millis(50)).await;
    tx.send("status: stopping".to_string()).unwrap();
    sleep(Duration::from_millis(50)).await;
    tx.send("status: stopped".to_string()).unwrap();
    sleep(Duration::from_millis(50)).await;
}
```

### Pilih Channel Yang Mana?

```
mpsc (multi-producer, single-consumer):
  → Hantar banyak item dari banyak task ke satu consumer
  → Queue, work dispatch, logging

oneshot:
  → Hantar SATU hasil dari task ke caller
  → Request-response pattern, "future-like" manual

broadcast:
  → Satu mesej ke SEMUA subscriber
  → Event notification, pub/sub

watch:
  → Pantau NILAI TERKINI, subscriber boleh miss intermediate values
  → Config updates, status monitoring
```

---

## 🧠 Brain Teaser #3

Apakah perbezaan antara `mpsc::channel` dan `broadcast::channel`?

```rust
// Senario: 3 subscriber, sender hantar "Hello"
// Guna mpsc vs broadcast — siapa dapat mesej?
```

<details>
<summary>👀 Jawapan</summary>

```
mpsc (multi-producer, single-consumer):
  → Hanya SATU consumer boleh ada
  → "Hello" pergi ke SATU receiver sahaja
  → Macam beli online — satu pembeli dapat barang

broadcast:
  → SEMUA subscriber dapat salinan mesej
  → "Hello" pergi ke subscriber 1, 2, DAN 3
  → Macam siaran radio — semua pendengar dengar sama

mpsc boleh ada BANYAK sender (clone tx):
  Sender1 ──┐
  Sender2 ──┼──▶ [buffer] ──▶ Satu Receiver
  Sender3 ──┘

broadcast: BANYAK sender (clone tx) dan BANYAK receiver;
setiap receiver dapat salinan SETIAP mesej:
  Sender1 ──┐              ──▶ Receiver 1
            ├──▶ [buffer]  ──▶ Receiver 2
  Sender2 ──┘              ──▶ Receiver 3
```
</details>

---

# BAB 6: Mutex & Shared State 🔒

## Async Mutex

```rust
use tokio::sync::Mutex;
use std::sync::Arc;

#[tokio::main]
async fn main() {
    // Arc<Mutex<T>> — shared mutable state antara tasks
    let kaunter = Arc::new(Mutex::new(0u32));

    let mut handles = vec![];

    // Spawn 10 tasks, semua tambah kaunter
    for i in 0..10 {
        let kaunter_clone = Arc::clone(&kaunter);
        let handle = tokio::spawn(async move {
            let mut guard = kaunter_clone.lock().await; // ambil lock
            *guard += 1;
            println!("  Task {} → kaunter = {}", i, *guard);
            // guard di-drop di sini → lock dilepaskan
        });
        handles.push(handle);
    }

    // Tunggu semua tasks
    for h in handles {
        h.await.unwrap();
    }

    println!("Nilai akhir: {}", *kaunter.lock().await); // 10
}
```

---

## std::sync::Mutex vs tokio::sync::Mutex

```rust
use std::sync::Mutex as StdMutex;
use tokio::sync::Mutex as TokioMutex;

// std::sync::Mutex — untuk operasi CEPAT (tidak ada .await dalam lock)
fn guna_std_mutex() {
    let m = StdMutex::new(0);
    let mut g = m.lock().unwrap(); // blocking lock
    *g += 1;
    // Jangan .await ketika memegang lock ini!
}

// tokio::sync::Mutex — untuk operasi yang ada .await dalam lock
async fn guna_tokio_mutex() {
    let m = TokioMutex::new(0);
    let mut g = m.lock().await; // async lock
    // BOLEH .await di sini — yield kepada task lain tanpa deadlock
    tokio::time::sleep(tokio::time::Duration::from_millis(10)).await;
    *g += 1;
}
```

### Panduan Mutex

```
std::sync::Mutex  → Lock untuk operasi singkat, tiada .await dalam lock scope
tokio::sync::Mutex → Lock yang perlu .await dalam scope (lebih overhead)
RwLock            → Banyak reader OK serentak, hanya satu writer
```

---

## RwLock — Read-Write Lock

```rust
use tokio::sync::RwLock;
use std::sync::Arc;

#[tokio::main]
async fn main() {
    // RwLock: banyak reader serentak, hanya satu writer
    let data = Arc::new(RwLock::new(vec![1, 2, 3]));

    // Banyak reader — boleh concurrent!
    let mut readers = vec![];
    for i in 0..3 {
        let d = Arc::clone(&data);
        readers.push(tokio::spawn(async move {
            let guard = d.read().await; // shared read lock
            println!("  Reader {}: {:?}", i, *guard);
        }));
    }

    for r in readers { r.await.unwrap(); }

    // Writer — exclusive
    {
        let mut guard = data.write().await;
        guard.push(4);
        println!("  Writer tambah 4");
    }

    println!("Data akhir: {:?}", *data.read().await); // [1,2,3,4]
}
```

---

# BAB 7: Async I/O — Fail & Network 🌐

## Baca/Tulis Fail Secara Async

```toml
# Cargo.toml
[dependencies]
tokio = { version = "1", features = ["full"] }
```

```rust
use tokio::fs;
use tokio::io::{AsyncReadExt, AsyncWriteExt};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Tulis fail
    fs::write("test.txt", "Hello, Async Rust!\nBaris kedua\n").await?;
    println!("Fail ditulis");

    // Baca fail (semua sekaligus)
    let kandungan = fs::read_to_string("test.txt").await?;
    println!("Kandungan:\n{}", kandungan);

    // Baca fail dengan File handle (untuk fail besar)
    let mut fail = fs::File::open("test.txt").await?;
    let mut buffer = Vec::new();
    fail.read_to_end(&mut buffer).await?;
    println!("Bytes: {}", buffer.len());

    // Tulis dengan File handle
    let mut output = fs::File::create("output.txt").await?;
    output.write_all(b"Ditulis dengan async!").await?;
    output.flush().await?;

    // Operasi fail lain
    let metadata = fs::metadata("test.txt").await?;
    println!("Saiz fail: {} bytes", metadata.len());

    fs::remove_file("test.txt").await?;
    fs::remove_file("output.txt").await?;
    println!("Fail dipadam");

    Ok(())
}
```

---

## TCP Server & Client

```rust
use tokio::net::{TcpListener, TcpStream};
use tokio::io::{AsyncReadExt, AsyncWriteExt};

// Server
async fn jalankan_server() -> Result<(), Box<dyn std::error::Error>> {
    let listener = TcpListener::bind("127.0.0.1:8080").await?;
    println!("Server mendengar pada port 8080");

    loop {
        let (mut socket, addr) = listener.accept().await?;
        println!("Sambungan baru dari {}", addr);

        // Spawn task untuk setiap connection
        tokio::spawn(async move {
            let mut buf = vec![0; 1024];

            loop {
                match socket.read(&mut buf).await {
                    Ok(0) => {
                        println!("{} putuskan sambungan", addr);
                        break;
                    }
                    Ok(n) => {
                        // Echo balik apa yang diterima
                        let data = &buf[..n];
                        println!("  Terima dari {}: {:?}",
                            addr, String::from_utf8_lossy(data));
                        socket.write_all(data).await.unwrap();
                    }
                    Err(e) => {
                        eprintln!("Error dari {}: {}", addr, e);
                        break;
                    }
                }
            }
        });
    }
}

// Client
async fn jalankan_client() -> Result<(), Box<dyn std::error::Error>> {
    let mut stream = TcpStream::connect("127.0.0.1:8080").await?;
    println!("Disambung ke server");

    stream.write_all(b"Hello, server!").await?;

    let mut buf = vec![0; 1024];
    let n = stream.read(&mut buf).await?;
    println!("Terima echo: {}", String::from_utf8_lossy(&buf[..n]));

    Ok(())
}
```

---

## HTTP Request dengan reqwest

```toml
[dependencies]
tokio  = { version = "1", features = ["full"] }
reqwest = { version = "0.13", features = ["json"] }
serde  = { version = "1", features = ["derive"] }
```

```rust
use reqwest;
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Post {
    id:    u32,
    title: String,
    body:  String,
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let client = reqwest::Client::new();

    // GET request
    let post: Post = client
        .get("https://jsonplaceholder.typicode.com/posts/1")
        .send()
        .await?
        .json()
        .await?;
    println!("Post: {}", post.title);

    // Buat banyak request serentak
    let urls: Vec<String> = (1..=5)
        .map(|i| format!("https://jsonplaceholder.typicode.com/posts/{}", i))
        .collect();

    let futures: Vec<_> = urls.iter()
        .map(|url| {
            let client = client.clone();
            let url = url.clone();
            tokio::spawn(async move {
                client.get(&url).send().await?.json::<Post>().await
            })
        })
        .collect();

    for future in futures {
        match future.await? {
            Ok(post)  => println!("  ID {}: {}", post.id, post.title),
            Err(e)    => eprintln!("  Error: {}", e),
        }
    }

    Ok(())
}
```

---

# BAB 8: Error Handling dalam Async ⚠️

## ? Operator dalam Async

```rust
use tokio::fs;

// async function yang return Result
async fn baca_dan_proses(path: &str) -> Result<usize, std::io::Error> {
    let kandungan = fs::read_to_string(path).await?; // ? bekerja dalam async!
    let baris = kandungan.lines().count();
    Ok(baris)
}

#[tokio::main]
async fn main() {
    match baca_dan_proses("ada.txt").await {
        Ok(n)  => println!("Fail ada {} baris", n),
        Err(e) => println!("Error: {}", e),
    }
}
```

---

## Custom Error dalam Async

```rust
use thiserror::Error;
use tokio::fs;

#[derive(Debug, Error)]
enum AppError {
    #[error("Fail error: {0}")]
    Io(#[from] std::io::Error),

    #[error("Parse error: {0}")]
    Parse(#[from] std::num::ParseIntError),

    #[error("Nilai terlalu besar: {0}")]
    NilaiTerlaluBesar(u32),
}

async fn proses_fail(path: &str) -> Result<u32, AppError> {
    let kandungan = fs::read_to_string(path).await?;      // io::Error → AppError::Io
    let nombor: u32 = kandungan.trim().parse()?;           // ParseIntError → AppError::Parse

    if nombor > 1000 {
        return Err(AppError::NilaiTerlaluBesar(nombor));   // custom error
    }

    Ok(nombor * 2)
}

#[tokio::main]
async fn main() {
    match proses_fail("nombor.txt").await {
        Ok(n)                          => println!("Hasil: {}", n),
        Err(AppError::Io(e))           => println!("Fail error: {}", e),
        Err(AppError::Parse(e))        => println!("Bukan nombor: {}", e),
        Err(AppError::NilaiTerlaluBesar(n)) => println!("{} terlalu besar!", n),
    }
}
```

---

## JoinHandle Error Handling

```rust
use tokio::task::JoinError;

#[tokio::main]
async fn main() {
    // Task yang mungkin panic
    let handle = tokio::spawn(async {
        panic!("Task ini panic!");
    });

    match handle.await {
        Ok(_)  => println!("Task OK"),
        Err(e) if e.is_panic() => println!("Task panic: {:?}", e),
        Err(e) if e.is_cancelled() => println!("Task dibatal"),
        Err(e) => println!("Error lain: {:?}", e),
    }

    // Task yang return Result
    let handle2 = tokio::spawn(async {
        Ok::<i32, &str>(42)
    });

    match handle2.await {
        Ok(Ok(val))   => println!("Dapat: {}", val),  // nested Result!
        Ok(Err(e))    => println!("Task error: {}", e),
        Err(join_err) => println!("Join error: {:?}", join_err),
    }
}
```

---

## 🧠 Brain Teaser #4

Apakah masalah dengan kod ini?

```rust,compile_fail
use std::sync::Mutex;
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    let m = Mutex::new(0);

    tokio::spawn(async move {
        let mut guard = m.lock().unwrap();
        sleep(Duration::from_millis(100)).await; // ← masalah di sini!
        *guard += 1;
    }).await.unwrap();
}
```

<details>
<summary>👀 Jawapan</summary>

**Masalah:** `std::sync::Mutex` lock dipegang merentasi `.await`, dan kod ini **gagal
compile**. Output penuh compiler ada di [Ralat 4](#ralat-4-future-cannot-be-sent-between-threads-safely).

- `tokio::spawn` mahu future yang `Send` (boleh dipindah antara thread executor).
- `std::sync::MutexGuard` bukan `Send`. Kalau ia masih hidup semasa `.await`, ia menjadi
  sebahagian daripada state future, jadi future itu juga bukan `Send`.
- Walaupun compiler membenarkannya (contohnya tanpa `spawn`), memegang lock std semasa
  task tidur bermakna task lain yang mahu lock itu akan *block* thread executor, dan pada
  runtime satu-thread itu deadlock.

**Penyelesaian 1:** Guna `tokio::sync::Mutex`
```rust,ignore
use tokio::sync::Mutex;
let m = Mutex::new(0);
let mut guard = m.lock().await;  // async lock
sleep(...).await;                // OK — yield tapi lock masih "async"
*guard += 1;
```

**Penyelesaian 2:** Lepaskan lock sebelum `.await`
```rust,ignore
{
    let mut guard = m.lock().unwrap();
    *guard += 1;
} // guard di-drop di sini, lock dilepaskan
sleep(...).await; // OK — lock dah bebas
```

**Peraturan:** Jangan pegang `std::sync::Mutex` merentasi `.await`!
</details>

---

# BAB 9: Pattern Lanjutan 🎯

## Semaphore — Hadkan Concurrency

```rust
use tokio::sync::Semaphore;
use std::sync::Arc;
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    // Hadkan kepada 3 request serentak sahaja
    let semaphore = Arc::new(Semaphore::new(3));

    let mut handles = vec![];

    for i in 0..10 {
        let sem = Arc::clone(&semaphore);
        let handle = tokio::spawn(async move {
            let _permit = sem.acquire().await.unwrap(); // tunggu permit
            println!("  Task {} mula (permit diambil)", i);
            sleep(Duration::from_millis(200)).await;
            println!("  Task {} siap (permit dilepas)", i);
            // _permit di-drop → permit kembali ke semaphore
        });
        handles.push(handle);
    }

    for h in handles { h.await.unwrap(); }
    println!("Semua task selesai!");
}
```

---

## Retry dengan Backoff

```rust
use tokio::time::{sleep, Duration};

async fn operasi_yang_mungkin_gagal(percubaan: u32) -> Result<String, String> {
    if percubaan < 3 {
        Err(format!("Gagal percubaan {}", percubaan))
    } else {
        Ok("Berjaya!".to_string())
    }
}

async fn dengan_retry<F, Fut, T, E>(
    mut fungsi: F,
    maks_cuba: u32,
) -> Result<T, E>
where
    F: FnMut(u32) -> Fut,
    Fut: std::future::Future<Output = Result<T, E>>,
    E: std::fmt::Debug,
{
    let mut cuba = 0;
    loop {
        match fungsi(cuba).await {
            Ok(val) => return Ok(val),
            Err(e) if cuba < maks_cuba => {
                let tunggu = Duration::from_millis(100 * 2u64.pow(cuba));
                println!("  Gagal: {:?}. Cuba semula dalam {:?}...", e, tunggu);
                sleep(tunggu).await;
                cuba += 1;
            }
            Err(e) => return Err(e),
        }
    }
}

#[tokio::main]
async fn main() {
    match dengan_retry(operasi_yang_mungkin_gagal, 5).await {
        Ok(v)  => println!("Hasil: {}", v),  // "Berjaya!"
        Err(e) => println!("Gagal semua: {:?}", e),
    }
}
```

---

## Cancellation & Stream → Async Rust Lanjutan

Dua topik ini ada rumah sendiri dalam bab lanjutan, kerana kedua-duanya bergantung pada
cara future di-poll dan di-drop:

| Topik | Ringkasan | Penerangan penuh |
|---|---|---|
| **Cancellation** | Future yang di-drop berhenti di titik `.await` terakhirnya. `select!` dan `timeout` membatalkan cabang yang kalah dengan cara ini. Untuk membatalkan task secara eksplisit, guna `CancellationToken` (crate `tokio-util`) | [Cancellation dan Graceful Shutdown](async_rust_guide.md#bab-7-cancellation--dibatalkan-di-mana-mana-await-) |
| **Stream** | "Iterator async": banyak nilai dari masa ke masa (`while let Some(x) = s.next().await`) | [Streams dan Async Data Flow](async_rust_guide.md#bab-6-streams-dan-async-data-flow-) |

---

# 🔬 Di Bawah Tabir (Ringkas)

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | Setiap `async fn` ditukar menjadi *state machine*: satu struct yang menyimpan pemboleh ubah tempatan yang perlu hidup merentas setiap `.await` |
| **Masa compile** | Compiler semak `Send` dan `'static` untuk future yang dihantar ke `tokio::spawn` (lihat Ralat 3 dan 4 di bawah) |
| **Masa runtime** | Executor memanggil `poll()` pada future. Jawapannya `Ready(nilai)` atau `Pending` |
| **Masa runtime** | Bila `Pending`, future menyimpan *waker*. Bila I/O atau timer siap, waker memberitahu executor supaya poll sekali lagi |
| **Masa runtime** | Task yang menunggu tidak memakai thread. Thread executor bebas menjalankan task lain |

**Implikasi prestasi:**

- Saiz future = saiz state machine-nya. Pemboleh ubah besar yang hidup merentas `.await`
  menjadikan setiap task besar; `Box::pin` future besar kalau perlu.
- Menunggu I/O hampir tiada kos. Kerja **CPU** dalam task async pula menghalang thread
  executor: pindahkan ke `spawn_blocking` atau Rayon.

Penerangan penuh (trait `Future`, waker, state machine, `Pin`, executor):
[Async Rust Lanjutan › Futures Explained](async_rust_guide.md#bab-1-futures-dari-dalam-).

---

# 🧪 Dari Salah ke Betul: 5 Ralat Async Biasa

Output di bawah ialah **output sebenar** `cargo build` dengan rustc 1.100.1, edition 2024
dan tokio 1.54 (pada Windows laluan dipapar sebagai `src\main.rs`).

## Ralat 1: Lupa `.await` (amaran, bukan ralat!)

```rust
async fn simpan_pesanan(id: u32) {
    println!("Pesanan {id} disimpan");
}

#[tokio::main]
async fn main() {
    simpan_pesanan(1);
    println!("Selesai");
}
```

```text
warning: unused implementer of `Future` that must be used
 --> src/main.rs:7:5
  |
7 |     simpan_pesanan(1);
  |     ^^^^^^^^^^^^^^^^^
  |
  = note: futures do nothing unless you `.await` or poll them
  = note: `#[warn(unused_must_use)]` (part of `#[warn(unused)]`) on by default
```

Program ini compile dan berjalan, tetapi **hanya mencetak "Selesai"**: future dicipta
lalu dibuang tanpa pernah di-poll. Inilah sebab amaran compiler patut dibaca.

```rust
async fn simpan_pesanan(id: u32) {
    println!("Pesanan {id} disimpan");
}

#[tokio::main]
async fn main() {
    simpan_pesanan(1).await;
    println!("Selesai");
}
```

**Prinsip:** future malas. Tiada `.await` (atau `spawn`), tiada kerja.

## Ralat 2: E0728 — `.await` dalam fungsi biasa

```rust,compile_fail,E0728
async fn ambil_harga() -> u32 {
    250
}

fn kira_jumlah() -> u32 {
    ambil_harga().await * 2
}

#[tokio::main]
async fn main() {
    println!("{}", kira_jumlah());
}
```

```text
error[E0728]: `await` is only allowed inside `async` functions and blocks
 --> src/main.rs:6:19
  |
5 | fn kira_jumlah() -> u32 {
  | ----------------------- this is not `async`
6 |     ambil_harga().await * 2
  |                   ^^^^^ only allowed inside `async` functions and blocks
```

```rust
async fn ambil_harga() -> u32 {
    250
}

async fn kira_jumlah() -> u32 {
    ambil_harga().await * 2
}

#[tokio::main]
async fn main() {
    println!("{}", kira_jumlah().await);
}
```

**Prinsip:** async "merebak" ke atas: pemanggil mesti juga async (atau guna
`Runtime::block_on` di sempadan kod sync).

## Ralat 3: E0373 — task meminjam data tempatan

```rust,compile_fail,E0373
#[tokio::main]
async fn main() {
    let nama = String::from("Aminah");
    let handle = tokio::spawn(async {
        println!("Memproses pesanan untuk {nama}");
    });
    handle.await.unwrap();
}
```

```text
error[E0373]: async block may outlive the current function, but it borrows `nama`, which is owned by the current function
 --> src/main.rs:4:31
  |
4 |     let handle = tokio::spawn(async {
  |                               ^^^^^ may outlive borrowed value `nama`
5 |         println!("Memproses pesanan untuk {nama}");
  |                                            ---- `nama` is borrowed here
  |
  = note: async blocks are not executed immediately and must either take a reference or ownership of outside variables they use
help: to force the async block to take ownership of `nama` (and any other referenced variables), use the `move` keyword
  |
4 |     let handle = tokio::spawn(async move {
  |                                     ++++
```

**Kenapa:** task yang di-spawn boleh hidup lebih lama daripada fungsi yang
menciptanya (`spawn` mahu `'static`). Pinjaman ke `nama` mungkin jadi dangling.

```rust
#[tokio::main]
async fn main() {
    let nama = String::from("Aminah");
    let handle = tokio::spawn(async move {
        println!("Memproses pesanan untuk {nama}");
    });
    handle.await.unwrap();
}
```

**Prinsip:** `async move` memindahkan data ke dalam task. Perlu kongsi data dengan banyak
task? Beri setiap task salinan `Arc` sendiri (lihat Makmal). Ini [ownership](ownership.md)
yang sama, cuma merentas task.

## Ralat 4: future cannot be sent between threads safely

Kod: [Brain Teaser #4](#-brain-teaser-4). Ralat ini tiada kod `E`.

```text
error: future cannot be sent between threads safely
   --> src/main.rs:8:5
    |
  8 | /     tokio::spawn(async move {
  9 | |         let mut guard = m.lock().unwrap();
 10 | |         sleep(Duration::from_millis(100)).await;
 11 | |         *guard += 1;
 12 | |     }).await.unwrap();
    | |______^ future created by async block is not `Send`
    |
    = help: within `{async block@src/main.rs:8:18: 8:28}`, the trait `Send` is not implemented for `std::sync::MutexGuard<'_, i32>`
note: future is not `Send` as this value is used across an await
   --> src/main.rs:10:43
    |
  9 |         let mut guard = m.lock().unwrap();
    |             --------- has type `std::sync::MutexGuard<'_, i32>` which is not `Send`
 10 |         sleep(Duration::from_millis(100)).await;
    |                                           ^^^^^ await occurs here, with `mut guard` maybe used later
note: required by a bound in `tokio::spawn`
   --> ~/.cargo/registry/src/…/tokio-1.54.2/src/task/spawn.rs:176:21
    |
174 |     pub fn spawn<F>(future: F) -> JoinHandle<F::Output>
175 |     where
176 |         F: Future + Send + 'static,
    |                     ^^^^ required by this bound in `spawn`
```

(Laluan registry dipendekkan.) Baca dari `note:` paling bawah ke atas: `spawn` perlukan
`Send` → future tidak `Send` → sebabnya `guard` hidup merentas `.await` di baris 10.

```rust
use std::sync::Mutex;
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    let m = Mutex::new(0);

    tokio::spawn(async move {
        {
            let mut guard = m.lock().unwrap();
            *guard += 1;
        } // guard di-drop di sini, SEBELUM .await
        sleep(Duration::from_millis(100)).await;
    }).await.unwrap();
}
```

**Prinsip:** lepaskan lock `std::sync::Mutex` sebelum `.await`. Perlu pegang lock
merentas `.await`? Guna `tokio::sync::Mutex`.

## Ralat 5: E0277 — `` `PhantomPinned` cannot be unpinned `` dalam `select!`

```rust,compile_fail,E0277
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    let tamat = sleep(Duration::from_millis(500));
    loop {
        tokio::select! {
            _ = sleep(Duration::from_millis(100)) => println!("tick"),
            _ = &mut tamat => break,
        }
    }
}
```

Compiler melaporkan ralat yang sama tiga kali; yang pertama:

```text
error[E0277]: `PhantomPinned` cannot be unpinned
  --> src/main.rs:7:9
   |
 7 | /         tokio::select! {
 8 | |             _ = sleep(Duration::from_millis(100)) => println!("tick"),
 9 | |             _ = &mut tamat => break,
10 | |         }
   | |         ^
   | |         |
   | |_________within `(PhantomData<&()>, PhantomPinned)`, the trait `Unpin` is not implemented for `PhantomPinned`
   |           required by a bound introduced by this call
   |
   = note: consider using the `pin!` macro
           consider using `Box::pin` if you need to access the pinned value outside of the current scope
   = note: required because it appears within the type `(PhantomData<&()>, PhantomPinned)`
   = note: required for `Sleep` to implement `Unpin`
   = note: required for `&mut Sleep` to implement `Future`
```

Mesejnya menakutkan, tetapi `note` pertama sudah memberi jawapan: **guna `pin!`**.

```rust
use tokio::time::{sleep, Duration};

#[tokio::main]
async fn main() {
    let tamat = sleep(Duration::from_millis(350));
    tokio::pin!(tamat); // kini `tamat` ialah Pin<&mut Sleep>
    loop {
        tokio::select! {
            _ = sleep(Duration::from_millis(100)) => println!("tick"),
            _ = &mut tamat => break,
        }
    }
}
```

**Prinsip:** future yang di-poll melalui `&mut` (supaya boleh digunakan semula dalam loop)
mesti di-*pin* dulu. Kenapa? Lihat [Async Rust Lanjutan › Pin dan Unpin](async_rust_guide.md#pin-dan-unpin--kenapa-future-perlu-dipin).

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …`.await` satu per satu dalam loop untuk 100 permintaan | Betul, tetapi berjujukan: 100 × masa satu permintaan | `join_all`, `JoinSet` atau `spawn` + kumpul handle |
| …`spawn` 10 000 permintaan HTTP serentak tanpa had | Pelayan sasaran (atau had fail OS anda) mungkin tumbang | `Semaphore` (Bab 9) atau `buffer_unordered(n)` |
| …panggil `std::thread::sleep` / `std::fs` dalam task | Thread executor tersekat; task lain pada thread itu terhenti | `tokio::time::sleep`, `tokio::fs`, `spawn_blocking` |
| …buat kerja CPU berat (contoh hash 1 GB) dalam `async fn` | Sama: executor tersekat sepanjang pengiraan | `spawn_blocking` atau Rayon |
| …guna `tokio::sync::Mutex` di mana-mana "untuk selamat" | Berfungsi, tetapi lebih perlahan daripada `std::sync::Mutex` untuk bahagian kritikal yang pendek | `std::sync::Mutex` jika tiada `.await` semasa memegang lock |
| …drop `JoinHandle` tanpa `.await` | Task **terus berjalan** di latar (tidak dibatalkan) dan hasilnya hilang | Simpan handle, atau guna `JoinSet` / `CancellationToken` |

---

# 🏗️ Makmal: Pemproses Pesanan Serentak

> 🎯 **Objektif:** jalankan banyak kerja async serentak dengan `tokio::spawn`, hadkan
> bilangan serentak dengan `Semaphore`, letak had masa dengan `timeout`, dan kongsi data
> antara task dengan `Arc`.

Tiada internet diperlukan: "gudang" disimulasikan dengan `sleep`.

**Kod permulaan.** Kod ini compile, tetapi akan *panic* bila dijalankan sehingga dua
`todo!()` diganti.

```rust
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use tokio::sync::Semaphore;
use tokio::time::{sleep, timeout, Duration};

/// Wang dalam sen (integer), bukan f64.
fn rm(sen: u64) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

#[derive(Debug)]
enum Hasil {
    Berjaya { id: u32, jumlah_sen: u64 },
    Gagal { id: u32, sebab: String },
    TamatMasa { id: u32 },
}

impl Hasil {
    fn id(&self) -> u32 {
        match self {
            Hasil::Berjaya { id, .. } | Hasil::Gagal { id, .. } | Hasil::TamatMasa { id } => *id,
        }
    }
}

/// "Gudang" palsu: setiap semakan stok ambil masa (seperti panggilan rangkaian).
async fn semak_stok(id: u32) -> Result<u64, String> {
    let lengah = if id == 7 { 300 } else { 50 + (id as u64 % 3) * 20 };
    sleep(Duration::from_millis(lengah)).await;
    if id == 5 {
        Err("stok habis".to_string())
    } else {
        Ok(id as u64 * 250) // harga dalam sen
    }
}

// Tugasan 1
async fn proses_satu(id: u32, had: Arc<Semaphore>, aktif: Arc<AtomicUsize>, maks: Arc<AtomicUsize>) -> Hasil {
    todo!()
}

// Tugasan 2
async fn proses_semua(ids: Vec<u32>, serentak: usize) -> (Vec<Hasil>, usize) {
    todo!()
}

#[tokio::main]
async fn main() {
    let (hasil, maks_serentak) = proses_semua((1..=8).collect(), 3).await;

    let mut jumlah = 0;
    let (mut ok, mut gagal, mut tamat) = (0, 0, 0);
    for h in &hasil {
        match h {
            Hasil::Berjaya { id, jumlah_sen } => {
                println!("#{id} ✔ {}", rm(*jumlah_sen));
                jumlah += jumlah_sen;
                ok += 1;
            }
            Hasil::Gagal { id, sebab } => {
                println!("#{id} ✘ {sebab}");
                gagal += 1;
            }
            Hasil::TamatMasa { id } => {
                println!("#{id} ⏱ tamat masa");
                tamat += 1;
            }
        }
    }
    println!("Ringkasan: {ok} berjaya, {gagal} gagal, {tamat} tamat masa");
    println!("Jumlah jualan: {}", rm(jumlah));
    println!("Maks serentak: {maks_serentak}");
}
```

**Tugasan:**

1. `proses_satu`:
   - ambil permit daripada `had` (`acquire().await`) dan simpan dalam pemboleh ubah
     supaya permit hidup sehingga hujung fungsi;
   - naikkan `aktif` dengan `fetch_add`, dan rekod nilai tertinggi dengan
     `maks.fetch_max(...)`;
   - panggil `semak_stok(id)` dalam `timeout(Duration::from_millis(200), ...)`, dan
     tukar `Ok(Ok(_))`, `Ok(Err(_))`, `Err(_)` kepada varian `Hasil` yang betul;
   - turunkan `aktif` sebelum pulang.
2. `proses_semua`:
   - cipta `Semaphore::new(serentak)` dan dua `AtomicUsize`, setiap satu dalam `Arc`;
   - `tokio::spawn` satu task bagi setiap id. Setiap task perlukan **salinan `Arc`
     sendiri**: kenapa?
   - `.await` setiap `JoinHandle`, kumpul hasil, susun ikut `id()`, dan pulangkan
     bersama nilai `maks`.
3. **Soalan:** kenapa hasil perlu disusun? Kenapa pesanan #7 tamat masa tetapi #5 tidak?
4. **Bonus:** tukar `serentak` kepada 8. Apa berubah pada output, dan berapa lama program
   kini berjalan?

**Tingkah laku dijangka** (output sebenar penyelesaian; sama setiap larian):

```text
#1 ✔ RM2.50
#2 ✔ RM5.00
#3 ✔ RM7.50
#4 ✔ RM10.00
#5 ✘ stok habis
#6 ✔ RM15.00
#7 ⏱ tamat masa
#8 ✔ RM20.00
Ringkasan: 6 berjaya, 1 gagal, 1 tamat masa
Jumlah jualan: RM60.00
Maks serentak: 3
```

<details>
<summary>💡 Petunjuk</summary>

- `let _permit = had.acquire().await.expect("...");` — nama `_permit` (bukan `_`) supaya
  permit **tidak** di-drop serta-merta.
- `timeout(dur, fut).await` pulangkan `Result<T, Elapsed>`. Di sini `T` sendiri ialah
  `Result<u64, String>`, jadi anda dapat `Result<Result<u64, String>, Elapsed>`.
- Dalam loop: `let (had, aktif, maks) = (had.clone(), aktif.clone(), maks.clone());`
  kemudian `tokio::spawn(proses_satu(id, had, aktif, maks))`.
- `Vec::sort_by_key(|h| h.id())`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use tokio::sync::Semaphore;
use tokio::time::{sleep, timeout, Duration};

/// Wang dalam sen (integer), bukan f64.
fn rm(sen: u64) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

#[derive(Debug)]
enum Hasil {
    Berjaya { id: u32, jumlah_sen: u64 },
    Gagal { id: u32, sebab: String },
    TamatMasa { id: u32 },
}

impl Hasil {
    fn id(&self) -> u32 {
        match self {
            Hasil::Berjaya { id, .. } | Hasil::Gagal { id, .. } | Hasil::TamatMasa { id } => *id,
        }
    }
}

/// "Gudang" palsu: setiap semakan stok ambil masa (seperti panggilan rangkaian).
async fn semak_stok(id: u32) -> Result<u64, String> {
    let lengah = if id == 7 { 300 } else { 50 + (id as u64 % 3) * 20 };
    sleep(Duration::from_millis(lengah)).await;
    if id == 5 {
        Err("stok habis".to_string())
    } else {
        Ok(id as u64 * 250) // harga dalam sen
    }
}

/// Proses SATU pesanan: ambil permit, semak stok dengan had masa 200 ms.
async fn proses_satu(id: u32, had: Arc<Semaphore>, aktif: Arc<AtomicUsize>, maks: Arc<AtomicUsize>) -> Hasil {
    let _permit = had.acquire().await.expect("semaphore ditutup");
    let sekarang = aktif.fetch_add(1, Ordering::SeqCst) + 1;
    maks.fetch_max(sekarang, Ordering::SeqCst);

    let hasil = match timeout(Duration::from_millis(200), semak_stok(id)).await {
        Ok(Ok(jumlah_sen)) => Hasil::Berjaya { id, jumlah_sen },
        Ok(Err(sebab)) => Hasil::Gagal { id, sebab },
        Err(_) => Hasil::TamatMasa { id },
    };

    aktif.fetch_sub(1, Ordering::SeqCst);
    hasil
} // _permit di-drop di sini → slot dipulangkan kepada semaphore

/// Proses SEMUA pesanan serentak, maksimum `serentak` pada satu masa.
async fn proses_semua(ids: Vec<u32>, serentak: usize) -> (Vec<Hasil>, usize) {
    let had = Arc::new(Semaphore::new(serentak));
    let aktif = Arc::new(AtomicUsize::new(0));
    let maks = Arc::new(AtomicUsize::new(0));

    let mut handles = Vec::new();
    for id in ids {
        // Setiap task perlu SALINAN Arc sendiri (task mesti 'static)
        let (had, aktif, maks) = (had.clone(), aktif.clone(), maks.clone());
        handles.push(tokio::spawn(proses_satu(id, had, aktif, maks)));
    }

    let mut semua = Vec::new();
    for h in handles {
        semua.push(h.await.expect("task panic"));
    }
    semua.sort_by_key(|h| h.id()); // susunan siap tidak tetap; susun ikut id
    (semua, maks.load(Ordering::SeqCst))
}

#[tokio::main]
async fn main() {
    let (hasil, maks_serentak) = proses_semua((1..=8).collect(), 3).await;

    let mut jumlah = 0;
    let (mut ok, mut gagal, mut tamat) = (0, 0, 0);
    for h in &hasil {
        match h {
            Hasil::Berjaya { id, jumlah_sen } => {
                println!("#{id} ✔ {}", rm(*jumlah_sen));
                jumlah += jumlah_sen;
                ok += 1;
            }
            Hasil::Gagal { id, sebab } => {
                println!("#{id} ✘ {sebab}");
                gagal += 1;
            }
            Hasil::TamatMasa { id } => {
                println!("#{id} ⏱ tamat masa");
                tamat += 1;
            }
        }
    }
    println!("Ringkasan: {ok} berjaya, {gagal} gagal, {tamat} tamat masa");
    println!("Jumlah jualan: {}", rm(jumlah));
    println!("Maks serentak: {maks_serentak}");
}
```

**Jawapan soalan:**

- **Salinan `Arc`:** `tokio::spawn` mahu future `'static`, jadi task tidak boleh meminjam
  pemboleh ubah tempatan `proses_semua`. Setiap task memiliki satu `Arc` (pengira rujukan
  dinaikkan); data sebenar dikongsi.
- **Kenapa susun:** task siap mengikut masa, bukan mengikut urutan spawn.
- **#7 vs #5:** #7 ambil 300 ms, melebihi had 200 ms, jadi `timeout` membatalkannya. #5
  siap dalam masa, cuma hasilnya ralat ("stok habis").
- **Bonus:** "Maks serentak" jadi 8, dan program siap dalam ~200 ms (had masa pesanan
  paling perlahan), berbanding ~250 ms dengan 3 serentak (diukur; angka sebenar anda
  mungkin berbeza sedikit).
</details>

---

# 🌐 Projek Sebenar: Async Web Scraper (perlu internet)

> Projek ini memanggil API awam `jsonplaceholder.typicode.com`, jadi outputnya bergantung
> pada rangkaian dan masa. Ia menggabungkan `Semaphore`, cache `Mutex` dan `join_all`
> dengan HTTP sebenar. Untuk latihan yang outputnya boleh disemak, buat
> [Makmal](#-makmal-pemproses-pesanan-serentak) dulu.

```toml
[dependencies]
tokio   = { version = "1", features = ["full"] }
reqwest = { version = "0.13", features = ["json"] }
serde   = { version = "1", features = ["derive"] }
thiserror = "2"
futures = "0.3"
```

```rust
use reqwest::Client;
use serde::Deserialize;
use std::sync::Arc;
use tokio::sync::{Mutex, Semaphore};
use tokio::time::{sleep, Duration, Instant};
use thiserror::Error;

// ─── Error Types ──────────────────────────────────────

#[derive(Debug, Error)]
enum ScraperError {
    #[error("HTTP error: {0}")]
    Http(#[from] reqwest::Error),
    #[error("Timeout selepas {0}ms")]
    Timeout(u64),
    #[error("Status {0}: {1}")]
    StatusKod(u16, String),
}

// ─── Data Models ──────────────────────────────────────

#[derive(Debug, Deserialize, Clone)]
struct Post {
    id:     u32,
    title:  String,
    #[serde(rename = "userId")]
    user_id: u32,
}

#[derive(Debug, Deserialize, Clone)]
struct User {
    id:    u32,
    name:  String,
    email: String,
}

#[derive(Debug)]
struct HasilScrape {
    post:  Post,
    user:  User,
    masa:  u128, // ms
}

// ─── Scraper ──────────────────────────────────────────

struct Scraper {
    client:    Client,
    semaphore: Arc<Semaphore>,       // hadkan concurrent request
    cache:     Arc<Mutex<std::collections::HashMap<u32, User>>>,
    statistik: Arc<Mutex<Statistik>>,
}

#[derive(Debug, Default)]
struct Statistik {
    berjaya: u32,
    gagal:   u32,
    jumlah_ms: u128,
}

impl Scraper {
    fn baru(maks_concurrent: usize) -> Self {
        Scraper {
            client:    Client::builder()
                .timeout(Duration::from_secs(10))
                .build()
                .unwrap(),
            semaphore: Arc::new(Semaphore::new(maks_concurrent)),
            cache:     Arc::new(Mutex::new(std::collections::HashMap::new())),
            statistik: Arc::new(Mutex::new(Statistik::default())),
        }
    }

    async fn ambil_post(&self, id: u32) -> Result<Post, ScraperError> {
        let url = format!(
            "https://jsonplaceholder.typicode.com/posts/{}", id
        );
        let resp = self.client.get(&url).send().await?;

        if !resp.status().is_success() {
            return Err(ScraperError::StatusKod(
                resp.status().as_u16(),
                resp.status().to_string(),
            ));
        }

        Ok(resp.json::<Post>().await?)
    }

    async fn ambil_user(&self, id: u32) -> Result<User, ScraperError> {
        // Semak cache dulu
        {
            let cache = self.cache.lock().await;
            if let Some(user) = cache.get(&id) {
                return Ok(user.clone());
            }
        }

        let url = format!(
            "https://jsonplaceholder.typicode.com/users/{}", id
        );
        let user: User = self.client.get(&url)
            .send().await?
            .json().await?;

        // Simpan dalam cache
        self.cache.lock().await.insert(id, user.clone());
        Ok(user)
    }

    async fn scrape_satu(&self, post_id: u32) -> Result<HasilScrape, ScraperError> {
        let _permit = self.semaphore.acquire().await.unwrap();
        let mula    = Instant::now();

        // Ambil post dan user serentak
        let (post, _) = tokio::join!(
            self.ambil_post(post_id),
            sleep(Duration::from_millis(10)), // simulasi delay
        );
        let post = post?;

        let user = self.ambil_user(post.user_id).await?;
        let masa = mula.elapsed().as_millis();

        // Kemaskini statistik
        let mut stat = self.statistik.lock().await;
        stat.berjaya  += 1;
        stat.jumlah_ms += masa;

        Ok(HasilScrape { post, user, masa })
    }

    async fn scrape_banyak(&self, ids: Vec<u32>) -> Vec<Result<HasilScrape, ScraperError>> {
        // join_all jalankan semua future SERENTAK dalam task yang sama.
        // Tiada tokio::spawn, jadi &self boleh dipinjam terus: tak perlu
        // Arc, dan tak perlu raw pointer + unsafe (yang tak selamat kerana
        // task yang di-spawn boleh hidup lebih lama daripada &self).
        // Semaphore dalam scrape_satu masih hadkan bilangan request serentak.
        let kerja = ids.into_iter().map(|id| self.scrape_satu(id));
        let hasil = futures::future::join_all(kerja).await;

        // Kira kegagalan di sini (scrape_satu hanya mengira yang berjaya)
        let gagal = hasil.iter().filter(|h| h.is_err()).count() as u32;
        self.statistik.lock().await.gagal += gagal;
        hasil
    }

    async fn laporan(&self) {
        let stat = self.statistik.lock().await;
        let cache = self.cache.lock().await;

        println!("\n{}", "═".repeat(50));
        println!("{:^50}", "LAPORAN SCRAPER");
        println!("{}", "═".repeat(50));
        println!("Berjaya:     {}", stat.berjaya);
        println!("Gagal:       {}", stat.gagal);
        println!("Saiz cache:  {} pengguna", cache.len());
        if stat.berjaya > 0 {
            println!("Purata masa: {}ms per request",
                stat.jumlah_ms / stat.berjaya as u128);
        }
    }
}

// ─── Main ─────────────────────────────────────────────

#[tokio::main]
async fn main() {
    println!("🕷️  Async Web Scraper");
    println!("{}", "─".repeat(40));

    let scraper = Scraper::baru(5); // maks 5 concurrent requests
    let mula    = Instant::now();

    // Scrape 10 posts serentak
    let post_ids: Vec<u32> = (1..=10).collect();
    println!("Mula scrape {} posts dengan maks 5 concurrent...\n", post_ids.len());

    let semua_hasil = scraper.scrape_banyak(post_ids).await;

    println!("\n{}", "─".repeat(40));
    println!("Keputusan:");

    let mut berjaya = vec![];
    let mut gagal   = vec![];

    for hasil in semua_hasil {
        match hasil {
            Ok(h)  => berjaya.push(h),
            Err(e) => gagal.push(e),
        }
    }

    // Sort by post id
    berjaya.sort_by_key(|h| h.post.id);

    for h in &berjaya {
        println!("  [{}] {} — oleh {} ({}ms)",
            h.post.id,
            &h.post.title[..h.post.title.len().min(40)],
            h.user.name,
            h.masa);
    }

    if !gagal.is_empty() {
        println!("\nGagal:");
        for e in &gagal {
            println!("  ❌ {}", e);
        }
    }

    println!("\nMasa total: {}ms", mula.elapsed().as_millis());
    scraper.laporan().await;
}
```

---

## 🏆 Cabaran Akhir

Cuba bina salah satu:

1. **Async Download Manager** — muat turun banyak fail serentak, progress bar, retry
2. **Chat Server** — TCP server dengan broadcast channel, banyak client serentak
3. **Rate Limiter** — Semaphore + token bucket untuk hadkan API calls per saat
4. **Async Job Queue** — mpsc channel, worker pool, priority queue dengan [BinaryHeap](binaryheap.md)
5. **Health Checker** — check banyak URL serentak, laporan status, alerting

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Rangka: dua fail serentak, setiap keping dicuba semula, dan satu future lain mencetak kemajuan. "Pelayan" di sini palsu, jadi tiada rangkaian diperlukan.

```rust
use futures::stream::{self, StreamExt};
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use tokio::time::{sleep, Duration};

/// Pelayan palsu: 4 keping setiap fail. b.zip putus sekali, c.zip sentiasa gagal.
async fn keping(fail: &str, k: u32, cubaan: u32) -> Result<(), String> {
    sleep(Duration::from_millis(50)).await;
    match fail {
        "b.zip" if k == 2 && cubaan == 0 => Err("putus".into()),
        "c.zip" => Err("404".into()),
        _ => Ok(()),
    }
}

async fn muat(fail: &str, siap: &AtomicU32) -> Result<(), String> {
    for k in 0..4 {
        let mut cubaan = 0;
        while let Err(e) = keping(fail, k, cubaan).await {
            cubaan += 1;
            if cubaan == 3 {
                return Err(e);
            }
            sleep(Duration::from_millis(100) * cubaan).await;
        }
        siap.fetch_add(1, Relaxed); // dikira selepas keping itu benar-benar siap
    }
    Ok(())
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let (fail, siap) = (["a.zip", "b.zip", "c.zip"], &AtomicU32::new(0));
    let kerja = stream::iter(fail)
        .map(|f| async move { (f, muat(f, siap).await) })
        .buffer_unordered(2)
        .collect::<Vec<_>>();
    let bar = async {
        loop {
            sleep(Duration::from_millis(100)).await;
            println!("{}/12 keping", siap.load(Relaxed));
        }
    };
    let mut hasil = tokio::select! { h = kerja => h, _ = bar => unreachable!() };
    hasil.sort();
    assert_eq!(hasil, [("a.zip", Ok(())), ("b.zip", Ok(())), ("c.zip", Err("404".into()))]);
}
```

**Seterusnya:** ganti `keping` dengan `bytes_stream()` daripada reqwest, tulis ke `nama.part`, dan tukar namanya hanya selepas semua siap. Jangan cuba semula 404.

</details>

<details><summary>Jawapan 2</summary>

Rangka: satu task bagi setiap klien, dan satu `broadcast` yang dikongsi.

```rust
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::broadcast::{self, error::RecvError};

async fn layan(mut strim: TcpStream, bilik: broadcast::Sender<String>) -> std::io::Result<()> {
    let mut terima = bilik.subscribe(); // sebelum menyapa, supaya tiada mesej terlepas
    let (baca, mut tulis) = strim.split();
    let mut baris = BufReader::new(baca).lines();
    tulis.write_all(b"selamat datang\n").await?;
    loop {
        tokio::select! {
            b = baris.next_line() => match b? {
                Some(teks) => { let _ = bilik.send(teks + "\n"); }
                None => return Ok(()), // klien keluar
            },
            m = terima.recv() => match m {
                Ok(teks) => tulis.write_all(teks.as_bytes()).await?,
                Err(RecvError::Lagged(n)) => tulis.write_all(format!("({n} terlepas)\n").as_bytes()).await?,
                Err(RecvError::Closed) => return Ok(()),
            },
        }
    }
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let pendengar = TcpListener::bind("127.0.0.1:0").await?;
    let alamat = pendengar.local_addr()?;
    let (bilik, _) = broadcast::channel(64);
    tokio::spawn(async move {
        while let Ok((strim, _)) = pendengar.accept().await {
            tokio::spawn(layan(strim, bilik.clone()));
        }
    });

    let mut ali = BufReader::new(TcpStream::connect(alamat).await?).lines();
    let mut mei = BufReader::new(TcpStream::connect(alamat).await?).lines();
    for klien in [&mut ali, &mut mei] {
        assert_eq!(klien.next_line().await?.as_deref(), Some("selamat datang"));
    }
    ali.get_mut().write_all(b"ali: salam\n").await?;
    for klien in [&mut ali, &mut mei] {
        assert_eq!(klien.next_line().await?.as_deref(), Some("ali: salam"));
    }
    Ok(())
}
```

`next_line` boleh dibatalkan dengan selamat oleh `select!`: baris yang separuh tiba kekal dalam `baris`. `read_line` tidak menjamin itu.

**Seterusnya:** nama panggilan, had panjang baris, dan had masa untuk `write_all`, supaya klien yang tidak membaca akhirnya diputuskan.

</details>

<details><summary>Jawapan 3</summary>

Rangka *token bucket*: `Semaphore` memegang token, dan satu task menambah satu token setiap selang.

```rust
use std::sync::Arc;
use tokio::sync::Semaphore;
use tokio::time::{interval, Duration, Instant};

struct Pengehad(Arc<Semaphore>);

impl Pengehad {
    /// `sesaat` panggilan sesaat, dan boleh menyimpan sehingga `muatan` token.
    fn baharu(sesaat: u32, muatan: usize) -> Self {
        let token = Arc::new(Semaphore::new(muatan));
        let t = Arc::downgrade(&token);
        tokio::spawn(async move {
            let mut jam = interval(Duration::from_secs(1) / sesaat);
            jam.tick().await; // detik pertama serta-merta
            loop {
                jam.tick().await;
                let Some(t) = t.upgrade() else { return }; // pengehad sudah dibuang
                if t.available_permits() < muatan {
                    t.add_permits(1);
                }
            }
        });
        Pengehad(token)
    }

    async fn tunggu(&self) {
        self.0.acquire().await.unwrap().forget(); // token habis digunakan, bukan dipulangkan
    }
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let (had, mula) = (Pengehad::baharu(10, 3), Instant::now());
    let mut masa = Vec::new();
    for _ in 0..6 {
        had.tunggu().await;
        masa.push(mula.elapsed().as_millis());
    }
    assert_eq!(masa, [0, 0, 0, 100, 200, 300]); // 3 serentak, kemudian 10 sesaat
}
```

`forget` ialah perbezaan utamanya. Tanpanya, permit dipulangkan sebaik sahaja `tunggu` tamat, dan tiada had langsung. `Semaphore` biasa mengehadkan berapa banyak **serentak**; ini mengehadkan berapa banyak **sesaat**. API sebenar selalunya memerlukan kedua-duanya.

**Seterusnya:** satu baldi bagi setiap pengguna. Untuk production, lihat crate `governor`.

</details>

<details><summary>Jawapan 4</summary>

Rangka: satu pengagih memiliki heap, dan memulakan kerja hanya apabila ada pekerja yang kosong.

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;
use tokio::sync::mpsc;
use tokio::task::JoinSet;
use tokio::time::{sleep, Duration};

type Kerja = (u8, &'static str); // (keutamaan, nama)

/// Pulangkan nama kerja mengikut susunan ia dimulakan.
async fn pengagih(mut rx: mpsc::Receiver<Kerja>, pekerja: usize) -> Vec<&'static str> {
    let (mut heap, mut jalan, mut dimulakan) = (BinaryHeap::new(), JoinSet::new(), Vec::new());
    let (mut nombor, mut buka) = (0u64, true);
    loop {
        tokio::select! {
            biased; // terima yang sudah menunggu dahulu, baru memilih
            k = rx.recv(), if buka && heap.len() < 100 => match k {
                Some((utama, nama)) => {
                    nombor += 1;
                    heap.push((utama, Reverse(nombor), nama)); // seri: yang awal dahulu
                }
                None => buka = false,
            },
            _ = async {}, if jalan.len() < pekerja && !heap.is_empty() => {
                let Some((_, _, nama)) = heap.pop() else { continue };
                dimulakan.push(nama);
                jalan.spawn(sleep(Duration::from_millis(50))); // kerja sebenar di sini
            }
            Some(_) = jalan.join_next() => {} // seorang pekerja kosong semula
            else => return dimulakan, // tiada penghantar, tiada baris, tiada yang berjalan
        }
    }
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let (tx, rx) = mpsc::channel(16);
    for k in [(1, "laporan"), (5, "kod OTP"), (1, "surat berita"), (5, "amaran")] {
        tx.send(k).await.unwrap();
    }
    drop(tx);
    assert_eq!(pengagih(rx, 1).await, ["kod OTP", "amaran", "laporan", "surat berita"]);
}
```

Jika pekerja membaca `mpsc` secara terus, keutamaan hilang: channel sentiasa memberi yang paling awal masuk. Had `heap.len() < 100` mengekalkan tekanan balik. Tanpanya, heap membesar tanpa had walaupun channel itu ada had.

**Seterusnya:** kerja sebagai enum atau `Box<dyn …>`, `Err(e)` daripada `join_next` untuk kerja yang panic, dan cubaan semula dengan keutamaan yang lebih rendah.

</details>

<details><summary>Jawapan 5</summary>

Rangka: semua servis disemak serentak dengan had masa, dan amaran hanya apabila status **berubah**.

```rust
use futures::future::join_all;
use std::collections::HashMap;
use tokio::time::{interval, sleep, timeout, Duration};

/// Semakan palsu: "api" mati pada pusingan 2 dan 3; "lapuk" tidak pernah menjawab.
async fn semak(nama: &str, pusingan: u32) -> bool {
    sleep(Duration::from_secs(if nama == "lapuk" { 60 } else { 1 })).await;
    !(nama == "api" && (2..=3).contains(&pusingan))
}

async fn pantau(servis: &[&'static str], pusingan: u32) -> Vec<String> {
    let mut hidup_dahulu: HashMap<&str, bool> = HashMap::new();
    let mut amaran = Vec::new();
    let mut jam = interval(Duration::from_secs(30));
    for p in 1..=pusingan {
        jam.tick().await;
        let semakan = servis.iter().map(|&nama| async move {
            let hidup = timeout(Duration::from_secs(3), semak(nama, p)).await.unwrap_or(false);
            (nama, hidup)
        });
        for (nama, hidup) in join_all(semakan).await {
            if hidup_dahulu.insert(nama, hidup).unwrap_or(true) != hidup {
                amaran.push(format!("{p}: {nama} {}", if hidup { "PULIH" } else { "MATI" }));
            }
        }
    }
    amaran
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    let amaran = pantau(&["web", "api", "lapuk"], 5).await;
    assert_eq!(amaran, ["1: lapuk MATI", "2: api MATI", "4: api PULIH"]);
}
```

`lapuk` mati selama lima pusingan, tetapi hanya memberi satu amaran. Amaran yang berulang setiap 30 saat akan diabaikan orang. Had masa 3 saat mesti lebih pendek daripada selang 30 saat, supaya satu servis yang tergantung tidak melambatkan pusingan seterusnya.

**Seterusnya:** ganti `semak` dengan satu `reqwest::Client` yang dikongsi dan `error_for_status()`, dan beri amaran hanya selepas dua kegagalan berturut-turut.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Apa yang berlaku bila anda tulis `let f = muat_turun();` (fungsi
async) tanpa `.await`?

- A) Muat turun bermula di latar  B) Muat turun berjalan dan hasil dibuang
- C) Tiada apa berlaku sehingga `f` di-await atau di-spawn  D) Ralat compile

<details><summary>Jawapan</summary>

**C.** Future malas. (Compiler beri amaran `unused_must_use` hanya jika future itu tidak
disimpan langsung.)
</details>

**2. Pilihan berganda.** Anda perlu hasil daripada 3 API, dan **semua** mesti berjaya.
Yang mana paling sesuai?

- A) `select!`  B) `try_join!`  C) `spawn` tanpa `.await`  D) `broadcast::channel`

<details><summary>Jawapan</summary>

**B.** `try_join!` tunggu semua dan berhenti awal pada `Err` pertama. `select!` hanya
ambil yang pertama siap.
</details>

**3. Pilihan berganda.** Bila `std::sync::Mutex` lebih baik daripada `tokio::sync::Mutex`?

- A) Tidak pernah dalam kod async  B) Bila tiada `.await` semasa lock dipegang
- C) Bila lock dipegang lama  D) Bila ada banyak thread

<details><summary>Jawapan</summary>

**B.** Untuk bahagian kritikal yang pendek tanpa `.await`, Mutex std lebih ringan.
Dokumentasi `tokio::sync::Mutex` sendiri menyatakan Mutex std "ok and often preferred"
untuk kes ini.
</details>

**4. Ramal output.**

```rust
async fn salam(nama: &str) {
    println!("salam, {nama}");
}

#[tokio::main]
async fn main() {
    let f = salam("Ali");
    println!("satu");
    f.await;
    println!("dua");
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
satu
salam, Ali
dua
```

Memanggil `salam("Ali")` hanya mencipta future. Badan fungsi berjalan bila `f.await`.
(Dalam JavaScript, `Promise` mula berjalan serta-merta, jadi "salam" akan keluar dulu.)
</details>

**5. Cari bug.** Program ini compile tanpa amaran. Tiga semakan harga dijalankan dengan
`join!`, tetapi masa keseluruhan ~300 ms, bukan ~100 ms. Kenapa?

```rust
use std::time::{Duration, Instant};

async fn semak_harga(kedai: &str) -> u32 {
    std::thread::sleep(Duration::from_millis(100)); // "simulasi" panggilan rangkaian
    println!("{kedai} siap");
    250
}

#[tokio::main(flavor = "current_thread")]
async fn main() {
    let mula = Instant::now();
    let (a, b, c) = tokio::join!(semak_harga("A"), semak_harga("B"), semak_harga("C"));
    println!("jumlah {} dalam ~{} ms", a + b + c, mula.elapsed().as_millis() / 100 * 100);
}
```

<details><summary>Jawapan</summary>

Output sebenar:

```text
A siap
B siap
C siap
jumlah 750 dalam ~300 ms
```

`std::thread::sleep` **block thread**. `join!` menjalankan ketiga-tiga future secara
serentak *dalam satu task*, jadi bila satu future memegang thread selama 100 ms, yang lain
tidak dapat di-poll. Tiada `.await` dalam `semak_harga`, jadi ia tidak pernah memberi
peluang kepada yang lain. Guna sleep async:

```rust
use std::time::Instant;
use tokio::time::{sleep, Duration};

async fn semak_harga(kedai: &str) -> u32 {
    sleep(Duration::from_millis(100)).await; // tidak block thread
    println!("{kedai} siap");
    250
}

#[tokio::main(flavor = "current_thread")]
async fn main() {
    let mula = Instant::now();
    let (a, b, c) = tokio::join!(semak_harga("A"), semak_harga("B"), semak_harga("C"));
    println!("jumlah {} dalam ~{} ms", a + b + c, mula.elapsed().as_millis() / 100 * 100);
}
```

Kini ia siap dalam ~100 ms. (Urutan baris "siap" boleh berbeza kerana ketiga-tiganya
selesai hampir serentak.)
</details>

**6. Terangkan ralat compiler.** Kenapa [Ralat 3](#ralat-3-e0373--task-meminjam-data-tempatan)
(E0373) berlaku untuk `tokio::spawn` tetapi tidak untuk `tokio::join!` dengan async block
yang sama?

<details><summary>Jawapan</summary>

`join!` menjalankan future di dalam fungsi semasa dan menunggu semuanya sebelum fungsi
itu meneruskan, jadi pinjaman sentiasa sah. `spawn` menyerahkan future kepada runtime yang
mungkin menjalankannya selepas fungsi semasa pulang, jadi ia mahu `'static`: tiada
pinjaman ke pemboleh ubah tempatan.
</details>

**7. Senario.** Servis anda perlu menghantar status "sedang berjalan / berhenti" kepada 20
task pekerja, dan setiap pekerja hanya peduli status **terkini**. Channel mana?

<details><summary>Jawapan</summary>

`watch`. Ia menyimpan nilai terkini sahaja; pekerja yang terlepas perubahan perantaraan
terus nampak nilai terbaru. `broadcast` menghantar setiap mesej kepada semua (boleh
ketinggalan jika penerima lambat), dan `mpsc` hanya ada satu penerima.
</details>

---

# 📌 Intipati

- `async fn` pulangkan **future**, dan future **malas**: tiada `.await`/`spawn`, tiada kerja.
- `.await` berturut-turut = berjujukan. Untuk serentak: `join!`/`try_join!` (dalam task
  yang sama) atau `spawn` (task berasingan).
- `select!` ambil yang pertama siap dan **membatalkan** yang lain. `timeout` ialah
  `select!` dengan timer.
- Task yang di-spawn mesti `'static` + `Send`: guna `async move` dan `Arc`.
- Jangan **block** thread executor: tiada `std::thread::sleep`, I/O std atau kerja CPU
  berat dalam task. Guna versi async atau `spawn_blocking`.
- `std::sync::Mutex` untuk lock pendek tanpa `.await`; `tokio::sync::Mutex` bila perlu
  `.await` semasa memegang lock.
- Hadkan keserentakan dengan `Semaphore`; dunia luar (API, DB) ada had juga.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Async Rust Lanjutan](async_rust_guide.md) | Future/poll/waker, `Pin`, executor, blocking, `JoinSet`, Stream, cancellation, testing |
| [Ownership](ownership.md) | `async move` ialah move biasa; E0373 ialah peraturan pinjaman yang sama |
| [Multithreading](multithreading.md) | Thread OS untuk kerja CPU; `Send`/`Sync`; `Arc` |
| [Data Race Detection › Send & Sync](data_race_detection.md#bab-1-garanti-compiler--send--sync-) | Kenapa `MutexGuard` tidak `Send` |
| [Error Handling](error_handling.md) | `?`, `thiserror` dan `anyhow` dalam fungsi async |
| [Axum Guide](axum_guide.md) | Setiap handler HTTP ialah `async fn` yang dijalankan oleh Tokio |
| [Redis Integration](redis_integration.md) | Pool sambungan async dan pipeline |

---

# 📋 Rujukan Pantas — Async Cheat Sheet

## Keywords & Concepts

```
async fn f() → {...}   — declare async function
.await                 — tunggu future selesai
tokio::spawn(fut)      — jalankan future sebagai task bebas
tokio::join!(a, b)     — tunggu SEMUA concurrent
tokio::select!(a, b)   — ambil yang PERTAMA siap
try_join!(a, b)        — tunggu semua, cancel bila ada Err
```

## Channels

```
mpsc::channel(n)       — multi-producer, single-consumer, buffered
oneshot::channel()     — hantar satu nilai
broadcast::channel(n)  — banyak sender, banyak receiver; semua receiver dapat setiap mesej
watch::channel(val)    — pantau nilai terkini
```

## Synchronization

```
Mutex<T>               — exclusive access, tokio version untuk .await dalam lock
RwLock<T>              — banyak reader, satu writer
Semaphore::new(n)      — hadkan concurrent access
Arc<T>                 — shared ownership merentasi tasks
```

## Cargo.toml Dependencies

```toml
tokio      = { version = "1", features = ["full"] }
tokio-stream = "0.1"
reqwest    = { version = "0.13", features = ["json"] }
thiserror  = "2"
```

## Peraturan Penting

```
✔ Selalu .await pada Future — ia lazy, tak jalan tanpa await
✔ Guna tokio::sync::Mutex bila ada .await dalam lock scope
✔ Guna tokio::join! untuk concurrent, bukan sequential .await
✔ Arc<T> untuk share data antara tasks
✔ Clone tx untuk mpsc multi-producer
✘ Jangan pegang std::Mutex merentasi .await
✘ Jangan block thread dengan std::thread::sleep — guna tokio::time::sleep
✘ Jangan buat heavy CPU work dalam async fn — guna spawn_blocking
```

## spawn vs join! vs select!

```
tokio::spawn → Task bebas, background, boleh di-cancel
tokio::join! → Semua mesti siap, dalam task yang sama
tokio::select! → Race antara futures, ambil yang pertama
```

---

*Async Programming in Rust — dari `async fn` hingga concurrent patterns production-ready.* 🦀
