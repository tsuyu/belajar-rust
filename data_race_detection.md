# 🏁 Data Race: Selamat, tetapi Salah

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Multithreading](multithreading.md)
>
> 🎯 **Anda akan boleh:**
> - bezakan data race dengan race condition
> - terangkan bagaimana `Send`, `Sync` dan borrow checker menghalang data race
> - kenal tiga bentuk race logik, dan baiki setiap satu
> - pilih antara satu operasi atomic, satu `Mutex`, dan satu pernyataan SQL
> - baca laporan Miri dan ThreadSanitizer
> - tulis ujian Loom yang mencuba semua susunan thread
> - kenal apa yang setiap alat **tidak** nampak
> - baca dan betulkan 5 ralat `Send`/`Sync` yang halus
>
> ➡️ **Seterusnya:** [Atomic & Cache](atomic_cache.md) · 🔗 **Berkaitan:** [Multithreading](multithreading.md), [Unsafe Rust](unsafe_rust.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `Send` dan `Sync`, beza data race dengan race condition, dan tiga alat yang mencarinya: Miri, ThreadSanitizer dan Loom.
> Thread, kunci, *poisoning* dan deadlock → [Multithreading](multithreading.md). Jenis atomic, CAS dan memory ordering → [Atomic & Cache](atomic_cache.md). `unsafe` dan *undefined behavior* → [Unsafe Rust](unsafe_rust.md).
>
> Output daripada rustc 1.100.1, edition 2024, Windows. Miri dan ThreadSanitizer daripada nightly 1.103.0 (2026-12-21); ThreadSanitizer dijalankan dalam Ubuntu 24.04 (WSL). Loom 0.7.3. Ralat dan laporan ialah petikan: kami membuang alamat memori, nombor alokasi, ID proses, ID thread dan laluan fail yang panjang.

---

## 🎬 Senario: Tiket Terakhir, Dua Pembeli

Tinggal satu tiket konsert. Dua orang menekan "Beli" pada saat yang sama. Kodnya tiada `unsafe`, dan setiap akses menggunakan atomic yang paling ketat, `SeqCst`:

```rust
use std::sync::Barrier;
use std::sync::atomic::{AtomicU32, Ordering::SeqCst};
use std::thread;

fn main() {
    let baki = AtomicU32::new(1);
    let kedua_dua_sudah_semak = Barrier::new(2); // memaksa saat malang itu berlaku

    let beli = || {
        if baki.load(SeqCst) == 0 {
            return false;
        }
        kedua_dua_sudah_semak.wait();
        baki.fetch_sub(1, SeqCst);
        true
    };

    let hasil = thread::scope(|s| {
        let ali = s.spawn(beli);
        let siti = s.spawn(beli);
        (ali.join().unwrap(), siti.join().unwrap())
    });
    println!("{hasil:?}, baki {}", baki.load(SeqCst));
}
```

```text
(true, true), baki 4294967295
```

Dua resit untuk satu kerusi. Baki pula menjadi 4.29 bilion, kerana `0 - 1` berpusing ke nombor terbesar `u32`.

Sekarang bahagian yang menakutkan:

| Siapa memeriksa | Apa katanya |
|---|---|
| Compiler | tiada ralat, tiada amaran |
| Miri | tiada aduan |
| ThreadSanitizer | tiada aduan |
| Ujian biasa, tanpa `Barrier` di tengah | gagal 6 kali dalam 10,000 (debug), 0 kali (release) |

Alat-alat itu tidak rosak. Program ini memang **tiada data race**. Ia ada **race condition**, dan itu dua perkara yang berbeza. Bab ini tentang beza itu, dan tentang alat yang sesuai untuk setiap satu.

## 🤔 Fikir Dulu

1. Semua akses dalam program di atas atomic. Jadi di mana salahnya?
2. "Rust menghalang data race." Bolehkah program Rust yang compile masih mempunyai data race?
3. Ujian anda lulus 300 kali berturut-turut. Apa yang sudah anda buktikan?

<details>
<summary>💡 Jawapan</summary>

1. Setiap operasi selamat, tetapi ada **jarak** antara `load` dengan `fetch_sub`. Orang lain boleh masuk di situ. [Bab 2](#bab-2-data-race-lawan-race-condition-).
2. Ya, melalui `unsafe`: kod anda sendiri, atau library yang salah. [Bab 4](#bab-4-bila-janji-itu-palsu-).
3. Bahawa saat malang itu tidak berlaku dalam 300 larian itu. [Bab 7](#bab-7-loom-cuba-semua-susunan-) menunjukkan cara yang lebih baik.
</details>

## 🗺️ Visual: Jarak Antara Dua Langkah

```text
 baki = 1
          ALI                          SITI
           │ load → 1  (ada!)           │
           │                            │ load → 1  (ada!)
           │ fetch_sub → 0              │
           │ "terjual"                  │ fetch_sub → 4294967295
           ▼                            ▼ "terjual"

 Setiap kotak kecil: selamat.
 Jarak antara load dengan fetch_sub: tiada sesiapa menjaganya.
```

## 🎟️ Analogi: Kaunter Tiket

| Kaunter | Rust |
|---|---|
| Dua kerani menulis pada baris buku yang sama, serentak: tulisan bertindih, tidak boleh dibaca | data race |
| Setiap kerani menulis dengan kemas, tetapi kedua-duanya sudah menjual kerusi yang sama | race condition |
| Peraturan "seorang satu pen, seorang satu baris" | `Send`, `Sync`, borrow checker |
| Kerani menyemak **dan** mencoret dalam satu gerakan | `try_update`, atau satu kunci |
| Penyelia yang mencuba setiap urutan giliran yang mungkin | Loom |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Apa yang compiler jamin, dan bagaimana? |
| 2–3 | Apa yang ia tidak jamin, dan bagaimana membaikinya? |
| 4 | Bila jaminan itu sendiri boleh pecah? |
| 5–7 | Bagaimana setiap alat mencari, dan apa yang ia terlepas? |
| 8 | Alat mana untuk projek saya? |

---

# BAB 1: Garanti Compiler — Send & Sync 🛡️

**Data race** berlaku apabila semua ini benar serentak:

1. Dua thread mengakses lokasi memori yang sama.
2. Sekurang-kurangnya satu **menulis**.
3. Sekurang-kurangnya satu akses itu **bukan atomic**.
4. Tiada apa-apa yang menentukan siapa dahulu: tiada kunci, `join` atau channel di antaranya.

Data race ialah *undefined behavior*. Rust menghalangnya dengan menutup syarat itu satu demi satu:

| Penjaga | Apa yang dijaga | Ralat |
|---|---|---|
| Borrow checker | satu `&mut`, atau banyak `&`, bukan kedua-duanya | E0499, E0502, E0506 |
| `Send` | bolehkah nilai ini **berpindah** ke thread lain? | E0277 |
| `Sync` | bolehkah `&T` **dikongsi** antara thread? | E0277 |

`T` ialah `Sync` tepat apabila `&T` ialah `Send`. Compiler memberi kedua-duanya secara automatik jika **setiap medan** memilikinya ([auto trait](trait_system.md#bab-7-auto-traits--send--sync-)). Satu medan yang salah menjangkiti seluruh struct.

| Jenis | `Send` | `Sync` | Kenapa |
|---|---|---|---|
| `i32`, `String`, `Vec<i32>` | ✅ | ✅ | `&` tidak boleh mengubahnya |
| `Arc<T>`, `Mutex<T>`, `AtomicU32` | ✅ | ✅ | dibina untuk ini (`Arc` memerlukan `T: Send + Sync`, `Mutex` memerlukan `T: Send`) |
| `Cell<i32>`, `RefCell<i32>` | ✅ | ❌ | mengubah melalui `&` tanpa kunci |
| `Rc<T>` | ❌ | ❌ | kiraannya bukan atomic |
| `MutexGuard<T>` | ❌ | ✅ | kunci mesti dilepaskan oleh thread yang mengambilnya |
| `*const T`, `*mut T` | ❌ | ❌ | compiler tidak tahu apa yang ditunjuk |

(`MutexGuard` ialah `Sync` jika `T: Sync`.)

## Uji Janji Itu Semasa Compile

Struct anda `Sync` hari ini. Enam bulan lagi, seseorang menambah medan `Rc`, dan ralatnya muncul di tempat yang jauh. Letakkan penjaga di sebelah struct:

```rust
use std::sync::Mutex;
use std::thread;

struct Sesi {
    id: u32,
    token: Mutex<String>,
}

// Tidak menghasilkan kod. Ia hanya gagal compile jika Sesi hilang Send atau Sync.
const _: () = {
    const fn boleh_dikongsi<T: Send + Sync>() {}
    boleh_dikongsi::<Sesi>();
};

fn main() {
    let sesi = Sesi { id: 7, token: Mutex::new("lama".into()) };
    thread::scope(|s| {
        s.spawn(|| *sesi.token.lock().unwrap() = "baharu".into());
    });
    println!("sesi {}: {}", sesi.id, sesi.token.lock().unwrap());
}
```

```text
sesi 7: baharu
```

[Ralat 1](#ralat-1-satu-medan-menjangkiti-seluruh-struct) menunjukkan mesejnya. Cara menggunakan jenis-jenis ini dalam thread ada di [Multithreading](multithreading.md#bab-5-mutex--thread-safe-mutability-).

---

# BAB 2: Data Race lawan Race Condition 🏁

| | Data race | Race condition |
|---|---|---|
| Apa | dua akses memori yang bertembung | keputusan bergantung pada siapa sampai dahulu |
| Akibat | *undefined behavior*: apa-apa boleh berlaku | jawapan salah, tetapi program masih "betul" di mata compiler |
| Rust tanpa `unsafe` | **mustahil**, jika library yang digunakan betul | **mungkin** |
| Siapa tahu ia salah | Rust: peraturannya sama untuk semua program | hanya anda: "satu tiket, satu pembeli" ialah peraturan **anda** |

Baris terakhir itu menjelaskan segalanya. Tiada alat boleh tahu tiket tidak boleh dijual dua kali, kecuali anda menulisnya sebagai `assert!`.

## Tiga Bentuk yang Biasa

| Bentuk | Kod | Apa yang hilang |
|---|---|---|
| **Kemas kini hilang** | baca `n`, kemudian tulis `n + 1` | tambahan orang lain |
| **Semak, kemudian buat** | `if ada { ambil }` | syarat itu sudah basi |
| **Bacaan koyak** | baca `a`, kemudian baca `b` | `a` dan `b` daripada dua saat berbeza |

Yang pertama ada di [Interior Mutability](interior_mutability.md#dua-kunci-yang-betul-satu-kiraan-yang-salah), dengan `Mutex`. Yang kedua ialah Senario. Ini yang ketiga:

```rust
use std::sync::Barrier;
use std::sync::atomic::{AtomicU32, Ordering::SeqCst};
use std::thread;

fn main() {
    let bilangan = AtomicU32::new(0);
    let kutipan = AtomicU32::new(0);
    let separuh_jalan = Barrier::new(2);

    thread::scope(|s| {
        s.spawn(|| {
            bilangan.fetch_add(1, SeqCst);
            separuh_jalan.wait(); // laporan dibaca di sini
            separuh_jalan.wait();
            kutipan.fetch_add(50, SeqCst);
        });
        separuh_jalan.wait();
        println!("{} jualan, RM{}", bilangan.load(SeqCst), kutipan.load(SeqCst));
        separuh_jalan.wait();
    });
}
```

```text
1 jualan, RM0
```

Laporan itu menunjukkan keadaan yang tidak patut dilihat oleh sesiapa. `SeqCst` tidak membantu: ia menyusun operasi, tetapi tidak **menggabungkannya**.

## Race di Luar Program

Dua pelayan, atau dua salinan aplikasi yang sama, juga boleh berlumba. Di situ `Mutex` tidak membantu, kerana setiap proses mempunyai `Mutex` sendiri. Dua permintaan PHP yang serentak mempunyai masalah yang sama.

| Tempat | Salah | Betul |
|---|---|---|
| Pangkalan data | `SELECT baki`, semak dalam kod, kemudian `UPDATE` | `UPDATE tiket SET baki = baki - 1 WHERE id = ? AND baki > 0`, kemudian semak **satu** baris berubah |
| Fail | `if !path.exists() { File::create(path) }` | `File::create_new(path)`: `Err(AlreadyExists)` jika orang lain dahulu |
| Pendaftaran | `SELECT` e-mel, kemudian `INSERT` | kekangan `UNIQUE`, dan tangani ralatnya |

Polanya sama: serahkan semakan dan perubahan kepada **satu** operasi, di tempat data itu tinggal.

---

# BAB 3: Baiki Race Logik 🔧

Dua cara yang paling biasa: satu operasi atomic, atau satu kunci yang meliputi semuanya. (Cara ketiga: beri data itu kepada [satu thread sahaja](multithreading.md#satu-pemilik-banyak-peminta), dan yang lain meminta melalui channel.)

```rust
use std::sync::atomic::{AtomicU32, Ordering::SeqCst};
use std::thread;

fn beli(baki: &AtomicU32) -> bool {
    // checked_sub memberi None apabila baki 0, dan try_update tidak mengubah apa-apa
    baki.try_update(SeqCst, SeqCst, |n| n.checked_sub(1)).is_ok()
}

fn main() {
    let baki = AtomicU32::new(50);
    let terjual: u32 = thread::scope(|s| {
        let pembeli: Vec<_> = (0..200).map(|_| s.spawn(|| beli(&baki))).collect();
        pembeli.into_iter().map(|p| u32::from(p.join().unwrap())).sum()
    });
    println!("terjual {terjual}, baki {}", baki.load(SeqCst));
}
```

```text
terjual 50, baki 0
```

`try_update` membaca, memanggil closure anda, dan menulis **hanya jika** nilainya masih sama seperti yang dibaca tadi. Jika tidak, ia mengulang. Jadi closure itu mungkin dipanggil beberapa kali: jangan cetak atau hantar apa-apa di dalamnya.

> `try_update` stabil sejak Rust 1.95. Dalam versi lebih lama namanya `fetch_update`, yang ditandakan *deprecated* sejak 1.99.

| Anda menulis | Tukar kepada |
|---|---|
| `load`, kemudian `store(n + 1)` | `fetch_add(1, …)` |
| `if x > maks.load(…) { maks.store(x) }` | `fetch_max(x, …)` |
| `if !siap.load(…) { siap.store(true); … }` | `if !siap.swap(true, …) { … }` |
| semak, kemudian tolak | `try_update(…, \|n\| n.checked_sub(1))` |
| dua atomic yang mesti sepadan | satu `Mutex` yang memegang kedua-duanya |
| satu nombor yang boleh dikira daripada yang lain | simpan satu sahaja |

`Mutex` pun boleh salah, jika kunci diambil dua kali:

```rust,ignore
if *baki.lock().unwrap() > 0 {
    // kunci sudah dilepaskan di sini
    *baki.lock().unwrap() -= 1;
}
```

Ambil sekali, simpan guard itu, semak dan ubah melaluinya:

```rust,ignore
let mut baki = baki.lock().unwrap();
if *baki > 0 {
    *baki -= 1;
}
```

---

# BAB 4: Bila Janji Itu Palsu ⚠️

Compiler menghalang data race dengan mempercayai `Send` dan `Sync`. `unsafe impl` membolehkan anda **menipunya**. Kotak ini menghantar satu nombor dengan bendera "sudah sedia":

```rust
use std::cell::UnsafeCell;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::thread;

struct Kotak {
    sedia: AtomicBool,
    data: UnsafeCell<u32>,
}

// SAFETY (kononnya): data hanya dibaca selepas `sedia` menjadi true.
unsafe impl Sync for Kotak {}

impl Kotak {
    fn isi(&self, n: u32) {
        unsafe { *self.data.get() = n };
        self.sedia.store(true, Relaxed);
    }

    fn ambil(&self) -> Option<u32> {
        if !self.sedia.load(Relaxed) {
            return None;
        }
        Some(unsafe { *self.data.get() })
    }
}

fn main() {
    let kotak = Kotak { sedia: AtomicBool::new(false), data: UnsafeCell::new(0) };
    thread::scope(|s| {
        s.spawn(|| kotak.isi(42));
        s.spawn(|| {
            loop {
                if let Some(n) = kotak.ambil() {
                    println!("{n}");
                    break;
                }
                thread::yield_now();
            }
        });
    });
}
```

```text
42
```

Betul! Kami menjalankannya 20,000 kali dalam release, dan setiap kali jawapannya 42. **Ia tetap data race.**

`Relaxed` hanya menjamin bendera itu sendiri. Ia tidak menjanjikan bahawa thread yang nampak `sedia = true` juga nampak `data = 42`. Pada CPU x86, perkakasan kebetulan lebih ketat daripada janji itu. Pada ARM, atau dengan compiler yang lain, tiada jaminan.

Pembetulannya: `store(true, Release)` dan `load(Acquire)`. Pasangan itulah yang bermaksud "semua yang saya tulis sebelum ini, anda akan nampak". Penerangan penuh ada di [Atomic & Cache](atomic_cache.md#a3-memory-ordering--yang-paling-mengelirukan-).

Pembetulan yang lebih baik: buang `unsafe`. `OnceLock` ialah `Kotak` yang sudah diuji orang lain:

```rust
use std::sync::OnceLock;
use std::thread;

fn main() {
    let kotak = OnceLock::new();
    thread::scope(|s| {
        s.spawn(|| kotak.set(42).unwrap());
        s.spawn(|| println!("{}", kotak.wait()));
    });
}
```

```text
42
```

## Perlukah Saya Risau?

Data race hanya boleh datang daripada `unsafe`. Cari dalam projek anda:

```bash
grep -rnE "unsafe|static mut" src/
```

Jika kosong, kunci keadaan itu dengan satu baris di atas `main.rs` atau `lib.rs`:

```rust,ignore
#![forbid(unsafe_code)]
```

Sekarang data race hanya boleh datang daripada library. Race logik pula masih sepenuhnya tanggungjawab anda. Janji palsu yang lain, seperti `Cell` yang dipaksa menjadi `Sync`, ada di [Unsafe Rust](unsafe_rust.md).

---

# BAB 5: Miri, Penterjemah yang Curiga 🧪

Miri menjalankan program anda langkah demi langkah, dan mengingati thread mana menyentuh setiap bait. Ia memerlukan nightly ([pemasangan](unsafe_rust.md#miri-penyemak-janji)):

```bash
cargo +nightly miri run
cargo +nightly miri test
```

Pada `Kotak` tadi, yang memberi 42 sebanyak 20,000 kali, satu larian sudah cukup:

```text
error: Undefined Behavior: Data race detected between (1) non-atomic write on thread `unnamed-1` and (2) non-atomic read on thread `unnamed-2` at alloc
  --> src/main.rs:23:23
   |
23 |         Some(unsafe { *self.data.get() })
   |                       ^^^^^^^^^^^^^^^^ (2) just happened here
   |
help: and (1) occurred earlier here
  --> src/main.rs:15:18
   |
15 |         unsafe { *self.data.get() = n };
   |                  ^^^^^^^^^^^^^^^^^^^^
```

Ia menunjukkan kedua-dua belah: siapa menulis, dan siapa membaca. Dengan `Release`/`Acquire`, Miri senyap.

## Banyak Jadual

Satu larian Miri mencuba satu jadual thread. `-Zmiri-many-seeds` mencuba banyak:

```bash
MIRIFLAGS="-Zmiri-many-seeds=0..256" cargo +nightly miri run
```

Pada Senario, Miri senyap: tiada peraturan **Rust** dilanggar. Tetapi jika anda menulis peraturan **anda**, contohnya `assert!(terjual <= 1)`, jadual yang malang akan membuatnya panic. Kami membuang `Barrier` di tengah daripada Senario, menambah `assert`, dan Miri menemui jadual yang gagal dalam julat 256 benih itu. Ia berhenti di situ, jadi kami tidak tahu berapa banyak lagi yang gagal.

Had Miri: ia perlahan, tidak boleh memanggil kebanyakan kod C, dan hanya melihat laluan yang dijalankan.

---

# BAB 6: ThreadSanitizer, Pemerhati di Lapangan 🔭

ThreadSanitizer (TSan) memasukkan semakan ke dalam program yang dikompil. Ia lebih laju daripada Miri, dan boleh berjalan bersama kod C jika kod itu juga dikompil dengan TSan.

```bash
rustup toolchain install nightly --component rust-src

RUSTFLAGS="-Zsanitizer=thread" \
  cargo +nightly run -Zbuild-std --target x86_64-unknown-linux-gnu
```

Pada `Kotak`:

```text
WARNING: ThreadSanitizer: data race
  Read of size 4 by thread T2:
    #0 <kotak::Kotak>::ambil src/main.rs:23
    #1 kotak::main::{closure#0}::{closure#1} src/main.rs:33
  Previous write of size 4 by thread T1:
    #0 <kotak::Kotak>::isi src/main.rs:15
    #1 kotak::main::{closure#0}::{closure#0} src/main.rs:30
```

Program itu tetap mencetak 42, kemudian tamat dengan kod 66, jadi CI akan gagal.

Empat perkara yang menjerat orang:

| Perangkap | Butiran |
|---|---|
| **Tanpa `-Zbuild-std`** | Compile gagal: ``mixing `-Zsanitizer` will cause an ABI mismatch``. Mesej itu mencadangkan `-Cunsafe-allow-abi-mismatch=sanitizer`. **Jangan.** Kami mencubanya, dan TSan mengadu tentang program yang **betul**, kerana ia tidak nampak penyegerakan di dalam `std`. |
| **Windows** | `thread sanitizer is not supported for this target`. Guna Linux, WSL atau macOS. |
| **`fence`** | TSan tidak memahami `std::sync::atomic::fence`. `Kotak` yang dibaiki dengan `fence` adalah betul (Miri bersetuju), tetapi TSan tetap mengadu. |
| **Race logik** | Senario menjual tiket dua kali dalam **setiap** larian, dan TSan tamat dengan kod 0. |

---

# BAB 7: Loom, Cuba Semua Susunan 🔬

Ujian biasa berharap saat malang itu berlaku. Loom **memaksanya**: ia menjalankan ujian anda berulang kali, setiap kali dengan susunan thread yang berbeza, sehingga habis.

Loom perlu mengawal setiap atomic dan kunci, jadi kod anda mesti menggunakan versi Loom semasa diuji:

```rust,ignore
#[cfg(loom)]
use loom::sync::atomic::{AtomicU32, Ordering::SeqCst};
#[cfg(not(loom))]
use std::sync::atomic::{AtomicU32, Ordering::SeqCst};
```

Ujiannya biasa, dibungkus dalam `loom::model`:

```rust,ignore
#[cfg(all(test, loom))]
#[test]
fn tiket_terakhir() {
    use loom::{sync::Arc, thread};

    loom::model(|| {
        let baki = Arc::new(AtomicU32::new(1));
        let baki2 = Arc::clone(&baki);
        let lain = thread::spawn(move || beli(&baki2));
        let saya = beli(&baki);
        let lain = lain.join().unwrap();
        assert!(saya != lain, "tepat seorang patut berjaya");
    });
}
```

```bash
RUSTFLAGS="--cfg loom" cargo test --release
```

Tidak perlu `Barrier`, dan tidak perlu nasib. [Makmal](#-makmal-kaunter-yang-lulus-semua-ujian) menjalankannya dari awal, termasuk `Cargo.toml`.

## Harga Mencuba Semua

Bilangan susunan meletup. Ini `beli` yang betul (`try_update` dengan `Relaxed`), dan `main` dikira sebagai satu thread:

| Thread | Semua susunan | `LOOM_MAX_PREEMPTIONS=2` |
|---|---|---|
| 2 | 7 | |
| 3 | 1,583 (0.1 s) | 118 |
| 4 | tidak siap dalam 60 s | 2,296 (0.2 s) |

`LOOM_MAX_PREEMPTIONS=2` hanya mencuba susunan dengan paling banyak dua gangguan. Dokumentasi Loom mengatakan had 2 atau 3 sudah menangkap kebanyakan bug. Loom menerima paling banyak 5 thread. Jadi ujilah **bahagian terkecil**: dua thread, satu atau dua operasi setiap satu.

## Bila Hijau Tidak Bermakna

| Apa yang berlaku | Kenapa |
|---|---|
| Kod rosak, Loom **lulus** | Kod itu masih menggunakan `std::sync`. Loom tidak mengawal akses itu, jadi ia tidak pernah mencuba susunan yang mendedahkan bug. |
| `0 tests`, atau ujian Loom tidak disenaraikan | Anda terlupa `RUSTFLAGS="--cfg loom"`. |
| `cannot access Loom execution state from outside a Loom model` | Jenis Loom digunakan di luar `loom::model`, contohnya melalui `cargo run` dengan `RUSTFLAGS` itu masih terpasang. |
| Kod betul, Loom **gagal** | Loom menganggap `SeqCst` sebagai `AcqRel`, jadi algoritma yang benar-benar memerlukan `SeqCst` boleh diadu secara palsu. |
| Bug `Relaxed` yang jarang terlepas | Loom tidak meniru semua susunan semula yang dibenarkan. |

Dan yang paling penting: Loom hanya menguji senario yang anda tulis. Makmal akan menunjukkannya.

---

# BAB 8: Alat Mana, Bila? 🧰

Setiap petak datang daripada larian kami sendiri, dengan program dalam bab ini:

| Bug | Compiler | Ujian biasa | Miri | TSan | Loom |
|---|---|---|---|---|---|
| Data race tanpa `unsafe` | **menolak** | | | | |
| Data race melalui `unsafe` (`Kotak`) | senyap | lulus 20,000 kali | **lapor** | **lapor** | **lapor**, dengan `loom::cell::UnsafeCell` |
| Race logik (tiket) | senyap | jarang gagal | senyap; `assert` + banyak benih boleh | senyap | `assert` **gagal** |
| Deadlock dua kunci | senyap | tergantung | **lapor**, jika berlaku dalam larian itu | tergantung, tiada laporan | **lapor** |

Baca baris demi baris. Tiada satu lajur pun yang penuh.

> Pada Windows, ujian deadlock kami di bawah Loom mati dengan `STATUS_STACK_BUFFER_OVERRUN`. Mesej sebenarnya, `deadlock; threads = …`, hanya kelihatan dengan `cargo test --release -- --nocapture`.

| Projek anda | Cadangan |
|---|---|
| Aplikasi web tanpa `unsafe` | Semakan kod untuk "semak, kemudian buat". Peraturan dalam SQL. Tiada alat khas diperlukan. |
| Ada `unsafe`, `static mut` atau FFI | `cargo +nightly miri test` pada setiap perubahan. TSan jika ada kod C. |
| Anda menulis struktur data serentak sendiri | Loom untuk terasnya, Miri untuk yang lain. Dahulu, tanya: bukankah sudah ada crate? |

---

# 🔬 Di Bawah Tabir

**Siapa dahulu?** Miri dan TSan menjawab soalan yang sama: adakah sesuatu memaksa akses A berlaku sebelum akses B? Hubungan itu dipanggil *happens-before*. `unlock` → `lock`, `spawn` → permulaan thread, akhir thread → `join`, `send` → `recv`, dan `Release` → `Acquire` semuanya mewujudkannya. Setiap thread membawa "jam" yang dikemas kini pada setiap pertemuan itu. Jika dua akses menyentuh tempat yang sama, sekurang-kurangnya satu menulis, sekurang-kurangnya satu bukan atomic, dan jamnya tidak menunjukkan siapa dahulu, itulah data race. Ia dilaporkan walaupun nilainya kebetulan betul.

**Kenapa TSan perlahan.** Setiap baca dan tulis disertai semakan dan rekod. Dokumentasi TSan menganggarkan 5 hingga 15 kali lebih perlahan, dan 5 hingga 10 kali lebih banyak memori.

**Bagaimana Loom mengulang.** Thread Loom bukan thread OS. Ia *coroutine* yang bertukar giliran pada setiap operasi atomic atau kunci. Loom merekod setiap pilihan, kemudian kembali dan memilih yang lain. Sebab itu closure dalam `loom::model` mesti melakukan perkara yang sama setiap kali: tiada masa, tiada nombor rawak.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

`Rc`, `Arc<RefCell>` dan `&self` ke dalam `spawn` ada di [Multithreading](multithreading.md#-dari-salah-ke-betul-5-ralat). Di sini, lima yang lebih halus.

## Ralat 1: Satu Medan Menjangkiti Seluruh Struct

```rust,compile_fail,E0277
use std::rc::Rc;

struct Sesi {
    nama: Rc<str>,
}

fn boleh_dikongsi<T: Send + Sync>() {}

fn main() {
    boleh_dikongsi::<Sesi>();
}
```

```text
error[E0277]: `Rc<str>` cannot be sent between threads safely
  --> src/main.rs:10:22
   |
10 |     boleh_dikongsi::<Sesi>();
   |                      ^^^^ `Rc<str>` cannot be sent between threads safely
   |
   = help: within `Sesi`, the trait `Send` is not implemented for `Rc<str>`
note: required because it appears within the type `Sesi`
  --> src/main.rs:4:5
   |
 3 | struct Sesi {
 4 |     nama: Rc<str>,
   |     ^^^^^^^^^^^^^ required by this field
```

**Baca:** `Sesi` tidak pernah disebut dalam baris pertama. Cari `required because it appears within the type`: di situlah medan yang bersalah. (Ralat kedua, tentang `Sync`, serupa.)

**Betulkan:** `Arc<str>` menggantikan `Rc<str>`.

## Ralat 2: `Box<dyn Fn()>` Lupa Janjinya

```rust,compile_fail,E0277
use std::thread;

fn main() {
    let kerja: Vec<Box<dyn Fn()>> = vec![Box::new(|| println!("hantar emel"))];
    thread::spawn(move || kerja[0]()).join().unwrap();
}
```

```text
error[E0277]: `dyn Fn()` cannot be sent between threads safely
   --> src/main.rs:5:19
    |
  5 |     thread::spawn(move || kerja[0]()).join().unwrap();
    |     ------------- ^^^^^^^^^^^^^^^^^^ `dyn Fn()` cannot be sent between threads safely
    |     |
    |     required by a bound introduced by this call
    |
    = help: the trait `Send` is not implemented for `dyn Fn()`
```

**Baca:** closure itu sebenarnya `Send`. Tetapi `dyn Fn()` memadam jenis asalnya, dan compiler hanya tahu apa yang tertulis.

**Betulkan:** tulis janji itu: `Vec<Box<dyn Fn() + Send>>`.

## Ralat 3: Guard Dihantar ke Thread Lain

```rust,compile_fail,E0277
use std::sync::Mutex;
use std::thread;

fn main() {
    let stok = Mutex::new(5);
    let guard = stok.lock().unwrap();
    thread::scope(|s| {
        s.spawn(move || println!("{guard}"));
    });
}
```

```text
error[E0277]: `std::sync::MutexGuard<'_, i32>` cannot be sent between threads safely
   --> src/main.rs:8:17
    |
  8 |         s.spawn(move || println!("{guard}"));
    |           ----- -------^^^^^^^^^^^^^^^^^^^^
    |           |     |
    |           |     `std::sync::MutexGuard<'_, i32>` cannot be sent between threads safely
    |           |     within this `{closure@src/main.rs:8:17: 8:24}`
    |           required by a bound introduced by this call
    |
    = help: within `{closure@src/main.rs:8:17: 8:24}`, the trait `Send` is not implemented for `std::sync::MutexGuard<'_, i32>`
note: required because `guard` is used within this closure
   --> src/main.rs:8:36
    |
  8 |         s.spawn(move || println!("{guard}"));
    |                                    ^^^^^
```

**Baca:** sesetengah sistem operasi mewajibkan thread yang mengunci juga yang membuka. Jadi `MutexGuard` bukan `Send` di mana-mana.

**Betulkan:** kunci di **dalam** thread itu: `s.spawn(|| println!("{}", stok.lock().unwrap()))`. Atau salin nilainya keluar dahulu.

## Ralat 4: Mengubah Sesuatu yang Sedang Dibaca

```rust,compile_fail,E0506
use std::thread;

fn main() {
    let mut baki = 100;
    thread::scope(|s| {
        s.spawn(|| println!("{baki}"));
        baki -= 30;
    });
}
```

```text
error[E0506]: cannot assign to `baki` because it is borrowed
   --> src/main.rs:7:9
    |
  5 |     thread::scope(|s| {
    |                    - has type `&'1 Scope<'1, '_>`
  6 |         s.spawn(|| println!("{baki}"));
    |         ------------------------------
    |         |       |             |
    |         |       |             borrow occurs due to use in closure
    |         |       `baki` is borrowed here
    |         argument requires that `baki` is borrowed for `'1`
  7 |         baki -= 30;
    |         ^^^^^^^^^^ `baki` is assigned to here but it was already borrowed
```

**Baca:** inilah data race yang sebenar, ditangkap sebelum ia wujud. Satu thread membaca, `main` menulis, dan tiada siapa menentukan yang mana dahulu.

**Betulkan:** ubah selepas `scope` tamat, atau beri thread itu salinan: `let asal = baki;` dan `move || println!("{asal}")`.

## Ralat 5: `unsafe impl Sync`, Tetapi Masih Ditolak

```rust,compile_fail,E0277
use std::cell::UnsafeCell;
use std::thread;

struct Kotak {
    data: UnsafeCell<u32>,
}
unsafe impl Sync for Kotak {}

fn main() {
    let kotak = Kotak { data: UnsafeCell::new(0) };
    thread::scope(|s| {
        s.spawn(|| unsafe { *kotak.data.get() = 42 });
    });
}
```

```text
error[E0277]: `UnsafeCell<u32>` cannot be shared between threads safely
   --> src/main.rs:12:17
    |
 12 |         s.spawn(|| unsafe { *kotak.data.get() = 42 });
    |           ----- ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ `UnsafeCell<u32>` cannot be shared between threads safely
    |           |
    |           required by a bound introduced by this call
    |
    = help: the trait `Sync` is not implemented for `UnsafeCell<u32>`
note: required because `kotak.data` is used within this closure
   --> src/main.rs:12:30
    |
 12 |         s.spawn(|| unsafe { *kotak.data.get() = 42 });
    |                              ^^^^^^^^^^
```

**Baca:** `Kotak` ialah `Sync`, tetapi closure tidak menangkap `kotak`. Sejak edition 2021, ia menangkap **medan** yang digunakan sahaja: `kotak.data`, iaitu `UnsafeCell`.

**Betulkan:** letak akses itu dalam method, seperti `kotak.isi(42)` di Bab 4. Closure kemudian menangkap `&kotak`. `unsafe` pula kini berada di sebelah janji yang menjaganya.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Maka… |
|---|---|
| …saya menukar semua `Relaxed` kepada `SeqCst`? | Race logik tetap ada. Dalam Makmal, ketiga-tiga ujian tetap gagal. |
| …saya menambah `sleep` supaya ujian "stabil"? | Anda menukar kebarangkalian, bukan bug itu. Guna `Barrier` untuk memaksa saat itu, atau Loom. |
| …saya menjalankan ujian dalam release sahaja? | Race mungkin lebih jarang. Dalam ukuran kami, 16 kali turun menjadi 3 kali daripada 20,000. |
| …Miri senyap? | Tiada data race pada jadual yang dijalankan. Peraturan perniagaan anda tidak disemak. |
| …TSan mengadu tentang `std`? | Semak `-Zbuild-std` dahulu, sebelum menyalahkan `std`. |
| …closure dalam `try_update` mencetak sesuatu? | Ia mungkin tercetak beberapa kali. |
| …`cfg(loom)` dipasang untuk seluruh projek? | Dependency yang mengenalnya, seperti `tokio`, turut berubah. Letak teras yang diuji dalam crate kecil sendiri. |

---

# 🏗️ Makmal: Kaunter yang Lulus Semua Ujian

Kaunter tiket ini tiada `unsafe` dan tiada data race. Ujiannya, yang hanya menguji `jual`, lulus: kami menjalankannya 300 kali tanpa satu kegagalan. Pengurus pula melaporkan tiga perkara:

1. Kadangkala dua orang memegang tiket terakhir.
2. Kadangkala tiket yang dibatalkan hilang.
3. Kadangkala laporan menunjukkan lebih banyak tiket daripada kerusi.

Setiap aduan ialah satu bug. Cari dengan Loom, bukan dengan nasib.

## Kod Permulaan

```bash
cargo new kaunter
cd kaunter
```

`Cargo.toml`:

```toml
[package]
name = "kaunter"
version = "0.1.0"
edition = "2024"

[target.'cfg(loom)'.dependencies]
loom = "0.7"

[lints.rust]
unexpected_cfgs = { level = "warn", check-cfg = ['cfg(loom)'] }
```

`[target.'cfg(loom)'.dependencies]` bermaksud Loom hanya dimuat turun untuk ujian Loom. `check-cfg` memberitahu Cargo bahawa `loom` bukan salah eja.

`src/main.rs`:

```rust
//! Kaunter tiket konsert.

#[cfg(loom)]
use loom::sync::atomic::{AtomicU32, Ordering::Relaxed};
#[cfg(not(loom))]
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};

pub struct Kaunter {
    baki: AtomicU32,
    terjual: AtomicU32,
}

impl Kaunter {
    pub fn baharu(tiket: u32) -> Self {
        Kaunter { baki: AtomicU32::new(tiket), terjual: AtomicU32::new(0) }
    }

    /// Jual `n` tiket. `false` jika baki tidak cukup.
    pub fn jual(&self, n: u32) -> bool {
        if self.baki.load(Relaxed) < n {
            return false;
        }
        self.baki.fetch_sub(n, Relaxed);
        self.terjual.fetch_add(n, Relaxed);
        true
    }

    /// Pulangkan `n` tiket yang sudah dijual.
    pub fn batal(&self, n: u32) {
        let baki = self.baki.load(Relaxed);
        self.baki.store(baki + n, Relaxed);
        self.terjual.fetch_sub(n, Relaxed);
    }

    /// (baki, terjual). Jumlahnya mesti sentiasa sama dengan bilangan asal.
    pub fn laporan(&self) -> (u32, u32) {
        (self.baki.load(Relaxed), self.terjual.load(Relaxed))
    }
}

fn main() {
    let k = Kaunter::baharu(5);
    println!("jual 3: {}", k.jual(3));
    println!("jual 4: {}", k.jual(4));
    k.batal(1);
    let (baki, terjual) = k.laporan();
    println!("baki {baki}, terjual {terjual}");
}

#[cfg(all(test, not(loom)))]
mod ujian {
    use super::*;
    use std::thread;

    #[test]
    fn seratus_pembeli() {
        let k = Kaunter::baharu(50);
        thread::scope(|s| {
            for _ in 0..100 {
                s.spawn(|| k.jual(1));
            }
        });
        assert_eq!(k.laporan(), (0, 50));
    }
}

#[cfg(all(test, loom))]
mod ujian_loom {
    use super::*;
    use loom::sync::Arc;
    use loom::thread;

    #[test]
    fn tiket_terakhir() {
        loom::model(|| {
            let k = Arc::new(Kaunter::baharu(1));
            let k2 = Arc::clone(&k);
            let lain = thread::spawn(move || k2.jual(1));
            let saya = k.jual(1);
            let lain = lain.join().unwrap();
            assert!(saya != lain, "saya: {saya}, lain: {lain}");
        });
    }
}
```

## Langkah 1: Tiket Terakhir

Jalankan ujian biasa, kemudian ujian Loom.

Linux, macOS atau Git Bash:

```bash
cargo test
RUSTFLAGS="--cfg loom" cargo test --release
```

PowerShell:

```powershell
cargo test
$env:RUSTFLAGS = "--cfg loom"; cargo test --release; Remove-Item Env:RUSTFLAGS
```

Yang pertama lulus. Yang kedua:

```text
running 1 test
test ujian_loom::tiket_terakhir ... FAILED

---- ujian_loom::tiket_terakhir stdout ----

thread 'ujian_loom::tiket_terakhir' panicked at src/main.rs:81:13:
saya: true, lain: true
```

(Nombor baris bergantung pada fail anda.)

Baiki `jual`. Ujian Loom mesti lulus, dan `cargo run` mesti tetap mencetak:

```text
jual 3: true
jual 4: false
baki 3, terjual 2
```

Lihat baris terakhir itu, dan baca `laporan` sekali lagi: 3 + 2 = 5. Betul. Sekarang Loom hijau. **Dua bug masih ada.** Loom tidak menguji apa yang tidak anda minta.

## Langkah 2: Pembatalan yang Hilang

Tulis ujian Loom kedua, `dua_pembatalan`: kaunter dengan 2 tiket, jual kedua-duanya, kemudian dua thread membatalkan satu tiket setiap satu. Akhirnya `laporan()` mesti `(2, 0)`.

Lihat ia gagal dahulu:

```text
running 2 tests
test ujian_loom::dua_pembatalan ... FAILED
test ujian_loom::tiket_terakhir ... ok

---- ujian_loom::dua_pembatalan stdout ----

thread 'ujian_loom::dua_pembatalan' panicked at src/main.rs:94:13:
assertion `left == right` failed
  left: (1, 0)
 right: (2, 0)
```

Kemudian baiki `batal`.

## Langkah 3: Laporan yang Mustahil

Tulis ujian ketiga, `laporan_semasa_jualan`: 1 tiket, satu thread menjual, dan `main` memanggil `laporan()` pada masa yang sama. `baki + terjual` mesti sentiasa 1.

```text
running 3 tests
test ujian_loom::dua_pembatalan ... ok
test ujian_loom::laporan_semasa_jualan ... FAILED
test ujian_loom::tiket_terakhir ... ok

---- ujian_loom::laporan_semasa_jualan stdout ----

thread 'ujian_loom::laporan_semasa_jualan' panicked at src/main.rs:104:13:
assertion `left == right` failed: baki 1, terjual 1
  left: 2
 right: 1
```

Setiap atomic kini betul. Gabungannya tidak. Tiada `fetch_…` yang boleh membaca dua atomic serentak. Pilih reka bentuk lain, supaya ketiga-tiga ujian lulus:

```text
running 3 tests
test ujian_loom::dua_pembatalan ... ok
test ujian_loom::laporan_semasa_jualan ... ok
test ujian_loom::tiket_terakhir ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

<details>
<summary>💡 Petunjuk 1: jual</summary>

`checked_sub` memberi `None` apabila tidak cukup. `try_update` berhenti dengan `Err` apabila closure memberi `None`. Lihat [Bab 3](#bab-3-baiki-race-logik-).
</details>

<details>
<summary>💡 Petunjuk 2: menulis ujian</summary>

Salin bentuk `tiket_terakhir`: `Arc`, satu `spawn`, kerja anda sendiri, `join`, kemudian `assert`. Untuk Langkah 3, panggil `laporan()` **sebelum** `join`, jika tidak tiada apa-apa yang berlumba.
</details>

<details>
<summary>💡 Petunjuk 3: laporan</summary>

Letak `baki` dan `terjual` dalam satu struct, dan struct itu dalam satu `Mutex`. Import `Mutex` daripada `loom::sync` di bawah `cfg(loom)`. Jika anda terlupa, ujian akan lulus walaupun kodnya salah.
</details>

<details>
<summary>✅ Penyelesaian</summary>

**Langkah 1:**

```rust,ignore
    /// Jual `n` tiket. `false` jika baki tidak cukup.
    pub fn jual(&self, n: u32) -> bool {
        // Semak dan tolak dalam satu operasi.
        if self.baki.try_update(Relaxed, Relaxed, |baki| baki.checked_sub(n)).is_err() {
            return false;
        }
        self.terjual.fetch_add(n, Relaxed);
        true
    }
```

**Langkah 2:**

```rust,ignore
    /// Pulangkan `n` tiket yang sudah dijual.
    pub fn batal(&self, n: u32) {
        self.baki.fetch_add(n, Relaxed);
        self.terjual.fetch_sub(n, Relaxed);
    }
```

dan ujiannya:

```rust,ignore
    #[test]
    fn dua_pembatalan() {
        loom::model(|| {
            let k = Arc::new(Kaunter::baharu(2));
            assert!(k.jual(2));
            let k2 = Arc::clone(&k);
            let lain = thread::spawn(move || k2.batal(1));
            k.batal(1);
            lain.join().unwrap();
            assert_eq!(k.laporan(), (2, 0));
        });
    }
```

**Langkah 3**, ujiannya:

```rust,ignore
    #[test]
    fn laporan_semasa_jualan() {
        loom::model(|| {
            let k = Arc::new(Kaunter::baharu(1));
            let k2 = Arc::clone(&k);
            let lain = thread::spawn(move || k2.jual(1));
            let (baki, terjual) = k.laporan();
            assert_eq!(baki + terjual, 1, "baki {baki}, terjual {terjual}");
            lain.join().unwrap();
        });
    }
```

dan kaunter yang baharu, menggantikan segalanya di atas `fn main`:

```rust,ignore
#[cfg(loom)]
use loom::sync::Mutex;
#[cfg(not(loom))]
use std::sync::Mutex;

struct Rekod {
    baki: u32,
    terjual: u32,
}

pub struct Kaunter {
    rekod: Mutex<Rekod>,
}

impl Kaunter {
    pub fn baharu(tiket: u32) -> Self {
        Kaunter { rekod: Mutex::new(Rekod { baki: tiket, terjual: 0 }) }
    }

    /// Jual `n` tiket. `false` jika baki tidak cukup.
    pub fn jual(&self, n: u32) -> bool {
        let mut r = self.rekod.lock().unwrap();
        if r.baki < n {
            return false;
        }
        r.baki -= n;
        r.terjual += n;
        true
    }

    /// Pulangkan `n` tiket yang sudah dijual.
    pub fn batal(&self, n: u32) {
        let mut r = self.rekod.lock().unwrap();
        r.baki += n;
        r.terjual -= n;
    }

    /// (baki, terjual). Jumlahnya mesti sentiasa sama dengan bilangan asal.
    pub fn laporan(&self) -> (u32, u32) {
        let r = self.rekod.lock().unwrap();
        (r.baki, r.terjual)
    }
}
```

`main` dan semua ujian tidak berubah.
</details>

## Kenapa Ia Gagal: Baca Jadualnya

Loom memberitahu **bahawa** ia gagal. Anda perlu menulis jadualnya sendiri. Kiri dan kanan ialah dua thread:

```text
 Bug 1: jual (baki 1)           Bug 2: batal (baki 0)        Bug 3: laporan (baki 1, terjual 0)

 load 1  │                      load 0  │                    laporan    │ jual
         │ load 1                       │ load 0             load baki 1│
 sub → 0 │                      store 1 │                               │ sub baki → 0
         │ sub → 4294967295             │ store 1                       │ add terjual → 1
                                                             load terj. 1
 dua "true"                     baki 1, bukan 2              1 + 1 = 2
```

Berapa kerap ini berlaku tanpa Loom? Kami menjalankan setiap senario 20,000 kali dengan thread sebenar, dilepaskan serentak oleh `Barrier`:

| Bug | Debug | Release |
|---|---|---|
| 1: jual | 16 | 3 |
| 2: batal | 8 | 0 |
| 3: laporan | 3 | 0 |

Loom menemui setiap satu dalam sesaat. Angka anda akan berbeza, dan itulah masalahnya.

## 🏆 Cabaran

1. `terjual` sentiasa sama dengan jumlah asal tolak `baki`. Buang `Mutex`, dan simpan **satu** atomic sahaja. Adakah ketiga-tiga ujian lulus?
2. Dalam penyelesaian, tulis `jual` yang mengunci dua kali: sekali untuk menyemak, sekali untuk menolak (guna `wrapping_sub`). Ujian mana yang menangkapnya?
3. Tukar import kepada `std::sync::atomic` tanpa `cfg` dalam **kod permulaan**. Jalankan Loom. Kenapa ia lulus?
4. Apa jadi jika seseorang memanggil `batal(10)` apabila hanya 2 terjual? Ubah `batal` supaya memulangkan `bool`.
5. Uji tiga pembeli serentak untuk dua tiket. Berapa lama Loom mengambil masa? Cuba `LOOM_MAX_PREEMPTIONS=2`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Ya, ketiga-tiganya lulus. Simpan `tiket` (tidak pernah berubah) dan `baki`, dan kira `terjual` daripadanya. Ganti struct dan `impl` itu, dengan import daripada kod permulaan:

```rust,ignore
pub struct Kaunter {
    tiket: u32,
    baki: AtomicU32,
}

impl Kaunter {
    pub fn baharu(tiket: u32) -> Self {
        Kaunter { tiket, baki: AtomicU32::new(tiket) }
    }

    pub fn jual(&self, n: u32) -> bool {
        self.baki.try_update(Relaxed, Relaxed, |baki| baki.checked_sub(n)).is_ok()
    }

    pub fn batal(&self, n: u32) {
        self.baki.fetch_add(n, Relaxed);
    }

    pub fn laporan(&self) -> (u32, u32) {
        let baki = self.baki.load(Relaxed); // sekali sahaja
        (baki, self.tiket - baki)
    }
}
```

Bug ketiga hilang kerana tiada lagi dua nilai yang boleh bercanggah. Jika `laporan` memanggil `load` dua kali, bug itu kembali. Pilih cara ini apabila semua yang perlu dilindungi muat dalam satu atomic; jika tidak, kekalkan `Mutex`.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
    pub fn jual(&self, n: u32) -> bool {
        if self.rekod.lock().unwrap().baki < n {
            return false;
        } // kunci dilepaskan di sini
        let mut r = self.rekod.lock().unwrap();
        r.baki = r.baki.wrapping_sub(n);
        r.terjual += n;
        true
    }
```

`tiket_terakhir` menangkapnya, dengan mesej yang sama seperti kod permulaan: `saya: true, lain: true`. Dua ujian yang lain lulus.

`Mutex` melindungi apa yang berlaku **semasa** ia dikunci. Di antara dua kunci, thread lain boleh masuk, dan semakan tadi sudah lapuk. Bentuknya sama dengan `load` diikuti `fetch_sub`.

</details>

<details><summary>Jawapan 3</summary>

Ujian lulus, walaupun bug itu masih ada. Loom hanya boleh menukar giliran thread pada operasi yang **ia** kawal: jenis dalam `loom::sync`. `std::sync::atomic` tidak kelihatan kepadanya, jadi `load` dan `fetch_sub` berjalan tanpa sebarang pertukaran di antaranya. Susunan yang salah tidak pernah dicuba.

Sebab itulah setiap ujian Loom patut dilihat **gagal** dahulu. Ujian yang lulus pada kod yang anda tahu rosak tidak menguji apa-apa.

</details>

<details><summary>Jawapan 4</summary>

Dengan 5 tiket dan 2 terjual, `batal(10)`:

- **Debug:** `r.terjual -= n` panic (`attempt to subtract with overflow`). Ketika itu `baki` sudah ditambah, dan kunci masih dipegang. `Mutex` menjadi *poisoned*, dan setiap `lock().unwrap()` selepasnya turut panic.
- **Release:** tiada panic. `laporan()` memberi `(13, 4294967288)`.

Semak dahulu, kemudian ubah:

```rust,ignore
    /// Pulangkan `n` tiket yang sudah dijual. `false` jika kurang daripada `n` terjual.
    #[must_use]
    pub fn batal(&self, n: u32) -> bool {
        let mut r = self.rekod.lock().unwrap();
        let Some(terjual) = r.terjual.checked_sub(n) else {
            return false;
        };
        r.terjual = terjual;
        r.baki += n;
        true
    }
```

Tiada apa-apa berubah sehingga semakan lulus. `#[must_use]` membuat compiler menegur pemanggil lama yang tidak melihat jawapannya, termasuk `k.batal(1);` dalam `main` dan ujian anda.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
    #[test]
    fn tiga_pembeli_dua_tiket() {
        loom::model(|| {
            let k = Arc::new(Kaunter::baharu(2));
            let lain: Vec<_> = (0..2)
                .map(|_| {
                    let k = Arc::clone(&k);
                    thread::spawn(move || k.jual(1))
                })
                .collect();
            let mut dapat = u32::from(k.jual(1));
            for t in lain {
                dapat += u32::from(t.join().unwrap());
            }
            assert_eq!(dapat, 2);
            assert_eq!(k.laporan(), (0, 2));
        });
    }
```

Tiga pembeli masih sekelip mata. Masalahnya ialah kadar pertumbuhannya. Bilangan susunan yang dicuba Loom, pada penyelesaian `Mutex` di komputer kami:

| Pembeli | Tanpa had | `LOOM_MAX_PREEMPTIONS=2` |
|---|---|---|
| 2 | 4 | 4 |
| 3 | 253 (19 ms) | 40 (3 ms) |
| 4 | 109,284 (10.6 s) | 401 (38 ms) |

`LOOM_MAX_PREEMPTIONS=2` hanya mencuba susunan yang memintas thread paling banyak dua kali. Kebanyakan bug concurrency muncul dengan dua pintasan atau kurang, tetapi ujian yang lulus tidak lagi bermaksud **semua** susunan telah dicuba. Kekalkan ujian Loom kecil: dua atau tiga thread, satu operasi setiap satu.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Yang mana **mustahil** dalam Rust tanpa `unsafe`, jika semua library betul?

- A) Dua thread menjual tiket yang sama  B) Dua thread menulis pada `u32` biasa yang sama serentak  C) Laporan yang tidak seimbang  D) Deadlock

<details><summary>Jawapan</summary>

**B.** Itu data race. A dan C ialah race condition, dan D ialah thread yang saling menunggu. Ketiga-tiganya compile.
</details>

**2. Ramal output.** Berapa nilai yang mungkin dicetak?

```rust,ignore
let n = AtomicU32::new(0);
thread::scope(|s| {
    for _ in 0..2 {
        s.spawn(|| { let x = n.load(SeqCst); n.store(x + 1, SeqCst); });
    }
});
println!("{}", n.load(SeqCst));
```

<details><summary>Jawapan</summary>

`2` biasanya, dan `1` jika kedua-duanya membaca 0. Tidak pernah 0, dan bukan *undefined behavior*. `fetch_add` sentiasa memberi 2.
</details>

**3. Cari bug.** `if !peta.lock().unwrap().contains_key(&id) { peta.lock().unwrap().insert(id, kira(id)); }`

<details><summary>Jawapan</summary>

Kunci dilepaskan antara semakan dengan `insert`. Dua thread boleh mengira dan menulis `id` yang sama. Ambil satu guard, dan guna `entry(id).or_insert_with(…)`. Jika `kira` lambat, pilih: kunci lebih lama, atau terima kerja berganda.
</details>

**4. Betulkan.** `if maks.load(SeqCst) < x { maks.store(x, SeqCst); }`

<details><summary>Jawapan</summary>

`maks.fetch_max(x, SeqCst);`. Dalam versi asal, nilai kecil boleh menimpa nilai besar yang baru ditulis oleh thread lain.
</details>

**5. Terangkan.** Kenapa TSan tidak boleh menemui bug dalam Senario, walaupun ia berlaku di depan matanya?

<details><summary>Jawapan</summary>

TSan mencari akses memori yang tidak disusun. Setiap akses di situ atomic, jadi tiada data race. Bahawa satu tiket tidak boleh dijual dua kali ialah peraturan program anda, dan TSan tidak mengetahuinya.
</details>

**6. Senario.** Rakan anda berkata: "Aplikasi web kita ada race pada stok. Mari tambah `Mutex` dalam `AppState`." Aplikasi itu berjalan pada dua pelayan. Apa respons anda?

<details><summary>Jawapan</summary>

`Mutex` hanya melindungi satu proses. Dua pelayan mempunyai dua `Mutex`. Letak semakan itu di tempat data dikongsi: `UPDATE … SET stok = stok - 1 WHERE id = ? AND stok > 0`, dan semak satu baris berubah.
</details>

---

# 📌 Intipati

- Data race: dua akses memori bertembung, dan itu *undefined behavior*. Race condition: jawapan bergantung pada giliran.
- Rust tanpa `unsafe` menghalang yang pertama. Yang kedua compile dengan senang hati, kerana compiler tidak tahu peraturan anda.
- Semak dan ubah mesti menjadi **satu** operasi, atau berada di bawah **satu** kunci.
- Dua atomic yang betul boleh memberi satu laporan yang salah. `SeqCst` tidak menggabungkannya.
- Miri dan TSan mencari pelanggaran peraturan Rust. Loom dengan `assert!` mencari pelanggaran peraturan anda.
- Jawapan betul 20,000 kali bukan bukti. Senyap juga bukan bukti: tanya dahulu apa yang alat itu boleh nampak.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Atomic & Cache](atomic_cache.md) | **Seterusnya:** `Relaxed`, `Acquire`, `Release`, dan harga setiap satu |
| [Multithreading](multithreading.md) | Kunci, channel, deadlock |
| [Interior Mutability](interior_mutability.md) | `Cell`, `RefCell`, `OnceLock` |
| [Unsafe Rust](unsafe_rust.md) | Menulis janji `unsafe` yang benar |
| [Unit Testing](unit_testing.md) | Tempat ujian Loom tinggal |

---

# 📋 Rujukan Pantas: Mencari Race

| Mahu | Tulis |
|---|---|
| pastikan `T` boleh dikongsi | `const _: () = { const fn f<T: Send + Sync>() {} f::<T>(); };` |
| trait object untuk thread | `Box<dyn Fn() + Send>` |
| tambah | `n.fetch_add(1, …)` |
| nilai terbesar | `n.fetch_max(x, …)` |
| sekali sahaja | `if !siap.swap(true, …) { … }` |
| semak dan ubah | `n.try_update(…, …, \|n\| n.checked_sub(1))` |
| beberapa nilai yang mesti sepadan | `Mutex<Struct>` |
| paksa saat malang dalam ujian | `Barrier::new(2)` |
| larang `unsafe` | `#![forbid(unsafe_code)]` |
| cari UB dan data race | `cargo +nightly miri test` |
| cuba banyak jadual | `MIRIFLAGS="-Zmiri-many-seeds=0..256"` |
| ThreadSanitizer (Linux/macOS) | `RUSTFLAGS="-Zsanitizer=thread" cargo +nightly test -Zbuild-std --target …` |
| cuba semua susunan | `RUSTFLAGS="--cfg loom" cargo test --release` |

---

*Tiket terakhir kini milik seorang sahaja. Dan kali ini kita tahu, bukan berharap.* 🦀
