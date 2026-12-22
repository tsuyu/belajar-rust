# ⚛️ Atomic & Cache: Tanpa Kunci, Bukan Tanpa Harga

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Multithreading](multithreading.md)
>
> 🎯 **Anda akan boleh:**
> - guna `fetch_add`, `swap`, `update` dan `compare_exchange`
> - pilih `Relaxed`, `Release`/`Acquire` atau `SeqCst` dengan sebab
> - terangkan kenapa ujian pada x86 menyembunyikan ordering yang salah
> - kenal *false sharing*, dan baikinya dengan `align`
> - kurangkan perkongsian dengan kiraan tempatan dan kelompok
> - susun data mengikut cara ia dibaca
> - baca dan betulkan 5 ralat atomic dan `packed`
> - tentukan bila `Mutex` ialah jawapan yang lebih baik
>
> ➡️ **Seterusnya:** [Async/Await Asas](async.md) · 🔗 **Berkaitan:** [Data Race Detection](data_race_detection.md), [Multithreading](multithreading.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi jenis atomic, *memory ordering*, `compare_exchange`, *false sharing*, dan susunan data yang mesra cache CPU.
> Race logik dan `try_update` asas → [Data Race](data_race_detection.md#bab-3-baiki-race-logik-). `Mutex`, `RwLock`, channel → [Multithreading](multithreading.md). Padding dan `repr(C)` → [Struct & Enum](struct_enum.md#-di-bawah-tabir-susun-atur-struct-enum-dan-niche). Cara mengukur → [Benchmarking](benchmarking.md). Cache Redis ialah perkara lain: [Redis](redis_integration.md).
>
> Output daripada rustc 1.100.1, edition 2024. Miri dan kod mesin daripada nightly 1.103.0 (2026-12-21). Semua masa diukur dengan `-O` pada satu PC: Intel i7-14700, Windows. **Nombor anda akan berbeza; bentuknya sepatutnya serupa.** Kami tiada mesin ARM, jadi tiada masa ARM di sini. Ralat ialah petikan.

---

## 🎬 Senario: Dua Orang, Dua Kaunter, Empat Kali Lebih Lambat

Ali dan Siti masing-masing mempunyai kaunter sendiri. Tiada kunci. Tiada data yang dikongsi. Setiap seorang menambah 20 juta kali:

```rust
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::thread;
use std::time::Instant;

const N: u64 = 20_000_000;

#[repr(align(64))]
struct Kaunter {
    ali: AtomicU64,
    siti: AtomicU64,
}

fn tambah(kaunter: &AtomicU64) {
    for _ in 0..N {
        kaunter.fetch_add(1, Relaxed);
    }
}

fn main() {
    let k = Kaunter { ali: AtomicU64::new(0), siti: AtomicU64::new(0) };

    let mula = Instant::now();
    tambah(&k.ali);
    println!("seorang: {} ms", mula.elapsed().as_millis());

    let mula = Instant::now();
    thread::scope(|s| {
        s.spawn(|| tambah(&k.ali));
        s.spawn(|| tambah(&k.siti));
    });
    println!("berdua:  {} ms", mula.elapsed().as_millis());
}
```

Dua thread, dua teras, dua kaunter. Masanya sepatutnya sama. Satu larian kami, dengan `--release`:

```text
seorang: 172 ms
berdua:  711 ms
```

Jawapannya betul. Tiada race. Tiada kunci. Cuma empat kali lebih lambat.

Puncanya tidak kelihatan dalam kod: `ali` dan `siti` duduk **bersebelahan** dalam memori. Bagi Rust, ia dua pemboleh ubah. Bagi CPU, ia satu benda.

Bab ini tentang dua soalan yang `Mutex` jawab untuk anda secara senyap, dan yang anda mesti jawab sendiri sebaik sahaja anda membuangnya:

1. Apabila saya menulis, **bila** thread lain nampak? (Bahagian A)
2. Apabila dua teras menyentuh memori yang berdekatan, **berapa harganya**? (Bahagian B)

## 🤔 Fikir Dulu

1. Adakah atomic sentiasa lebih laju daripada kerja biasa tanpa atomic?
2. Thread A menulis `data = 42`, kemudian `sedia = true`. Thread B nampak `sedia = true`. Mestikah ia nampak 42?
3. Lapan pekerja mengira sesuatu. Apa cara terpantas untuk mendapat jumlahnya?

<details>
<summary>💡 Jawapan</summary>

1. Tidak. Dalam ukuran kami, tambah atomic kira-kira 17 kali lebih mahal daripada tambah biasa, walaupun hanya satu thread. [B2](#b2-cache-line--false-sharing-).
2. Tidak, jika kedua-duanya `Relaxed`. [A3](#a3-memory-ordering--yang-paling-mengelirukan-).
3. Kira sendiri-sendiri, dan gabungkan sekali-sekala. [Makmal](#-makmal-kaunter-yang-makin-perlahan).
</details>

## 🗺️ Visual: Apa yang CPU Nampak

```text
 Anda menulis:         ali            siti

 Dalam memori:    ┌────────┬────────┬──────────────────────────────┐
                  │  ali   │  siti  │   48 bait lain               │
                  └────────┴────────┴──────────────────────────────┘
                  └────────────── satu cache line (64 bait) ───────┘

 Teras 1 mahu menulis ali   → "beri saya seluruh baris itu"
 Teras 2 mahu menulis siti  → "beri saya seluruh baris itu"
 Teras 1 mahu menulis ali   → "beri saya semula…"        × 40 juta
```

## 📒 Analogi: Satu Buku di Dua Kaunter

| Pejabat | CPU |
|---|---|
| Ali dan Siti menulis pada halaman berbeza dalam **buku yang sama** | *false sharing* |
| Buku itu berlari antara dua kaunter | cache line berpindah antara teras |
| Beri setiap orang buku sendiri | `#[repr(align(64))]` |
| Kira pada kertas sendiri, tulis jumlah pada akhir jam | kaunter tempatan |
| "Borang sudah siap" sebelum borang itu diletakkan di atas meja | `Relaxed` yang salah tempat |

---

## Peta Pembelajaran

| Bahagian | Soalan |
|---|---|
| A1–A2 | Apa itu atomic, dan apa yang boleh dibuat dengannya? |
| A3 | Bila thread lain nampak tulisan saya? |
| A4–A5 | Bagaimana membina sesuatu daripadanya, dan bila berhenti? |
| B1–B2 | Kenapa memori yang dekat menjadi mahal? |
| B3–B4 | Bagaimana menyusun data supaya laju? |
| B5 | Jadi, apa yang patut saya pilih? |

---

# BAHAGIAN A: Atomic ⚛️

## A1: Satu Langkah yang Tidak Boleh Dibelah

`n += 1` ialah tiga langkah: baca, tambah, tulis. Thread lain boleh masuk di tengah. Operasi atomic ialah **satu** langkah bagi semua thread:

```rust
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::thread;

fn main() {
    let jumlah = AtomicU64::new(0);
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for _ in 0..100_000 {
                    jumlah.fetch_add(1, Relaxed); // &self, bukan &mut self
                }
            });
        }
    });
    println!("{}", jumlah.load(Relaxed));
}
```

```text
400000
```

Tiada `mut`, tiada `lock()`, tiada guard. Kaedahnya menerima `&self`, jadi ia satu bentuk [interior mutability](interior_mutability.md) yang juga `Sync`.

Atomic melindungi **satu nilai kecil**. Sebaik sahaja dua nilai mesti sepadan, anda memerlukan `Mutex` ([kenapa](data_race_detection.md#bab-2-data-race-lawan-race-condition-)).

---

## A2: Jenis dan Operasi

| Jenis | Menyimpan |
|---|---|
| `AtomicBool` | `bool` |
| `AtomicU8` … `AtomicU64`, `AtomicUsize` | integer tanpa tanda |
| `AtomicI8` … `AtomicI64`, `AtomicIsize` | integer bertanda |
| `AtomicPtr<T>` | `*mut T`; menggunakan penunjuk itu memerlukan `unsafe` |

Tiada `AtomicF64` dan tiada `AtomicString`. Dalam mesej ralat, `AtomicU32` muncul sebagai `Atomic<u32>`; ia jenis yang sama.

Setiap operasi yang mengubah memulangkan nilai **lama**, kecuali `store`, yang tidak memulangkan apa-apa. Itu yang paling kerap mengejutkan orang:

```rust
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};

fn main() {
    let n = AtomicU32::new(10);

    println!("fetch_add(5) → {}, kini {n:?}", n.fetch_add(5, Relaxed));
    println!("fetch_sub(3) → {}, kini {n:?}", n.fetch_sub(3, Relaxed));
    println!("fetch_max(50) → {}, kini {n:?}", n.fetch_max(50, Relaxed));
    println!("fetch_min(20) → {}, kini {n:?}", n.fetch_min(20, Relaxed));
    println!("swap(7) → {}, kini {n:?}", n.swap(7, Relaxed));
    println!("update(x2) → {}, kini {n:?}", n.update(Relaxed, Relaxed, |x| x * 2));
}
```

```text
fetch_add(5) → 10, kini 15
fetch_sub(3) → 15, kini 12
fetch_max(50) → 12, kini 50
fetch_min(20) → 50, kini 20
swap(7) → 20, kini 7
update(x2) → 7, kini 14
```

Ada juga `fetch_and`, `fetch_or` dan `fetch_xor` untuk bendera bit. `update` dan `try_update` stabil sejak Rust 1.95.

> ⚠️ `fetch_add` **berpusing** apabila melimpah, walaupun dalam build debug. `u32::MAX` tambah 1 menjadi 0, tanpa panic. Jika had itu penting, guna `try_update` dengan `checked_add`.

---

## A3: Memory Ordering — Yang Paling Mengelirukan 🧠

Setiap operasi atomic meminta satu `Ordering`. Ia bukan tentang nilai itu sendiri. Nilai itu sentiasa selamat. Ia tentang **memori lain di sekelilingnya**.

```rust
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::Relaxed};
use std::thread;

fn main() {
    let data = AtomicU32::new(0);
    let sedia = AtomicBool::new(false);

    thread::scope(|s| {
        s.spawn(|| {
            data.store(42, Relaxed);
            sedia.store(true, Relaxed);
        });
        s.spawn(|| {
            while !sedia.load(Relaxed) {
                thread::yield_now();
            }
            println!("{}", data.load(Relaxed));
        });
    });
}
```

```text
42
```

Pada PC kami, 50,000 larian memberi 42 setiap kali. Kemudian kami menjalankannya di bawah [Miri](data_race_detection.md#banyak-jadual) dengan 128 jadual:

| Tulis `sedia` | Baca `sedia` | Jadual yang mencetak `0` |
|---|---|---|
| `Relaxed` | `Relaxed` | 73 daripada 128 |
| `Release` | `Relaxed` | 73 daripada 128 |
| `Relaxed` | `Acquire` | 73 daripada 128 |
| `Release` | `Acquire` | **0** daripada 128 |

`0` bermaksud: bendera sudah naik, tetapi datanya belum kelihatan. Tiada data race di sini, kerana semuanya atomic. Program itu hanya **salah**.

### Kenapa Boleh Begitu?

Compiler dan CPU kedua-duanya menukar susunan operasi memori supaya laju. Dalam **satu** thread, anda tidak akan perasan. Thread **lain** boleh melihatnya. (Ini bukan kerana cache teras itu "lapuk": cache CPU moden disegerakkan oleh perkakasan.)

`Release` dan `Acquire` ialah satu **pasangan**:

```text
   PENULIS                                    PEMBACA

   data.store(42, Relaxed)                    while !sedia.load(Acquire) {}
   ───────── tiada yang turun ─────────       ───────── tiada yang naik ──────────
   sedia.store(true, Release) ──────────────▶ data.load(Relaxed)   → 42
                               nampak true
```

Semua yang ditulis **sebelum** `Release` kelihatan **selepas** `Acquire` yang membaca nilai itu. Separuh pasangan tidak berguna, seperti jadual di atas.

| Ordering | Janji | Digunakan pada |
|---|---|---|
| `Relaxed` | operasi ini satu langkah. Itu sahaja. | semua |
| `Release` | tulisan saya sebelum ini sudah siap | `store`, atau `fetch_…`/`swap` |
| `Acquire` | saya nampak semua yang siap sebelum `Release` itu | `load`, atau `fetch_…`/`swap` |
| `AcqRel` | kedua-duanya | `fetch_…`, `swap`, `compare_exchange` |
| `SeqCst` | seperti di atas, **dan** semua operasi `SeqCst` mempunyai satu urutan yang dipersetujui semua thread | semua |

`lock()` ialah `Acquire`, dan melepaskan guard ialah `Release`. Sebab itu `Mutex` tidak pernah bertanya soalan ini kepada anda.

### Bila `SeqCst` Diperlukan?

Apabila dua thread masing-masing **menulis satu tempat, kemudian membaca tempat yang lain**. Ini bukan teori ARM. Ia berlaku pada PC Intel anda:

```rust
use std::sync::atomic::{AtomicU32, Ordering, Ordering::{Acquire, Relaxed, Release, SeqCst}};
use std::thread;

#[derive(Default)]
struct Pusingan {
    bendera: [AtomicU32; 2],
    nampak: [AtomicU32; 2],
}

/// Setiap thread menaikkan bendera sendiri, kemudian melihat bendera yang lain.
/// Mungkinkah kedua-duanya tidak nampak apa-apa?
fn kedua_dua_nampak_sifar(tulis: Ordering, baca: Ordering) -> bool {
    let semua: Vec<Pusingan> = (0..200_000).map(|_| Pusingan::default()).collect();
    thread::scope(|s| {
        for saya in 0..2 {
            let semua = &semua;
            s.spawn(move || {
                for p in semua {
                    p.bendera[saya].store(1, tulis);
                    let dia = p.bendera[1 - saya].load(baca);
                    p.nampak[saya].store(dia, Relaxed);
                }
            });
        }
    });
    semua.iter().any(|p| p.nampak.iter().all(|n| n.load(Relaxed) == 0))
}

fn main() {
    println!("Release/Acquire: {}", kedua_dua_nampak_sifar(Release, Acquire));
    println!("SeqCst:          {}", kedua_dua_nampak_sifar(SeqCst, SeqCst));
}
```

Dengan `--release`, 50 larian daripada 50 memberi:

```text
Release/Acquire: true
SeqCst:          false
```

`true` kelihatan mustahil: kedua-dua thread menulis **sebelum** membaca, tetapi kedua-duanya membaca 0. Setiap teras menyimpan tulisannya dalam satu penimbal kecil (*store buffer*) dan terus membaca, sebelum tulisan itu sampai kepada yang lain. Jika anda membina kunci daripada dua bendera ini, kedua-dua thread akan masuk.

### Berapa Harganya?

Satu thread, satu atomic, nanosaat bagi setiap operasi:

| Operasi (x86-64) | `Relaxed` | `Acquire`/`Release` | `SeqCst` |
|---|---|---|---|
| `load` | 0.65 | 0.65 | 0.65 |
| `store` | 0.24 | 0.24 | **8.2** |
| `fetch_add` | 8.6 | | 8.7 |

"Lebih kuat bermakna lebih perlahan" tidak tepat pada x86: hanya `store` `SeqCst` yang membayar. [Di Bawah Tabir](#-di-bawah-tabir) menunjukkan sebabnya, dan kenapa ARM berbeza.

### Pilih

| Keadaan | Guna |
|---|---|
| Kaunter atau statistik; tiada memori lain bergantung padanya | `Relaxed` |
| "Data itu sudah sedia" | `Release` untuk menulis, `Acquire` untuk membaca |
| Kurangkan kaunter, dan yang terakhir membersihkan | `AcqRel` |
| Dua thread menulis, kemudian saling membaca | `SeqCst` |
| Anda tidak pasti | `Mutex`. Bukan `SeqCst`. |

Baris terakhir itu penting. `SeqCst` menghapuskan kekeliruan tentang susunan. Ia tidak membaiki [race logik](data_race_detection.md#tiga-bentuk-yang-biasa).

---

## A4: Compare-And-Swap (CAS) — Asas Lock-free

`compare_exchange(jangkaan, baharu, …)` berkata: *"tukar, tetapi hanya jika nilainya masih seperti yang saya sangka."* Ia sesuai untuk keadaan yang berubah mengikut langkah:

```rust
use std::sync::atomic::{AtomicU8, Ordering::{Acquire, Relaxed}};
use std::thread;

const MENUNGGU: u8 = 0;
const DIPROSES: u8 = 1;

fn main() {
    let kerja = AtomicU8::new(MENUNGGU);

    // Lapan pekerja berebut satu kerja
    let berjaya = thread::scope(|s| {
        let pekerja: Vec<_> = (0..8)
            .map(|_| s.spawn(|| kerja.compare_exchange(MENUNGGU, DIPROSES, Acquire, Relaxed)))
            .collect();
        pekerja.into_iter().filter_map(|p| p.join().unwrap().ok()).count()
    });
    println!("{berjaya} pekerja mendapat kerja itu");
    println!("{:?}", kerja.compare_exchange(MENUNGGU, DIPROSES, Acquire, Relaxed));
}
```

```text
1 pekerja mendapat kerja itu
Err(1)
```

`Ok` membawa nilai lama. `Err` membawa nilai **sebenar**, supaya anda boleh mencuba lagi. Dua ordering itu untuk kejayaan dan untuk kegagalan.

Gelung "baca, kira, CAS, ulang jika gagal" sudah ditulis untuk anda: itulah `update` dan `try_update`. Jangan tulis sendiri kecuali anda perlu berbuat sesuatu di antara cubaan.

`compare_exchange_weak` boleh gagal walaupun nilainya sepadan. Ia hanya untuk **dalam gelung**. Pada x86, kedua-duanya sama; pada sesetengah CPU ARM, versi `weak` lebih murah.

> **ABA.** CAS membandingkan **nilai**, bukan sejarah. Jika nilai itu berubah daripada 1 ke 2 dan kembali ke 1, `compare_exchange(1, …)` tetap berjaya. Untuk kaunter, itu tidak mengapa. Untuk penunjuk, objek di alamat itu mungkin sudah menjadi objek lain. Inilah salah satu sebab struktur data *lock-free* sukar ditulis, dan sebab untuk menggunakan crate seperti `crossbeam`.

---

## A5: Corak yang Berguna, dan yang Tidak

```rust
use std::collections::HashSet;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed};
use std::thread;

static ID_SETERUSNYA: AtomicU64 = AtomicU64::new(1);

fn id_baharu() -> u64 {
    ID_SETERUSNYA.fetch_add(1, Relaxed) // nilai lama, jadi tiada dua yang sama
}

fn main() {
    let berhenti = AtomicBool::new(false);

    let unik: HashSet<u64> = thread::scope(|s| {
        s.spawn(|| {
            while !berhenti.load(Relaxed) {
                thread::yield_now(); // kerja latar belakang
            }
            println!("kerja latar berhenti");
        });

        let pekerja: Vec<_> =
            (0..4).map(|_| s.spawn(|| (0..1000).map(|_| id_baharu()).collect::<Vec<_>>())).collect();
        let unik = pekerja.into_iter().flat_map(|p| p.join().unwrap()).collect();

        berhenti.store(true, Relaxed);
        unik
    });
    println!("{} ID unik", unik.len());
}
```

```text
kerja latar berhenti
4000 ID unik
```

`Relaxed` cukup untuk kedua-duanya: tiada memori lain bergantung pada ID itu atau pada bendera itu.

| Corak | Tulis | Awas |
|---|---|---|
| ID unik | `fetch_add(1, Relaxed)` | bermula semula apabila program dimulakan semula |
| Bendera berhenti | `AtomicBool` | pekerja hanya melihatnya **antara** kerja |
| Yang pertama menang | `!siap.swap(true, …)` | yang kalah terus berjalan **sebelum** yang menang selesai |
| Sediakan sesuatu sekali | [`OnceLock`, `LazyLock`](interior_mutability.md#bab-7-oncecell--oncelock-) | yang kalah **menunggu**. Biasanya inilah yang anda mahu. |
| Konfigurasi yang bertukar semasa berjalan | `RwLock<Arc<Config>>` | klon `Arc`, lepaskan kunci, baru guna |

**SpinLock** ialah gelung `while !cuba_kunci() {}`. Ia kelihatan mudah dan laju. Tetapi jika sistem operasi menghentikan thread yang memegang kunci itu, semua yang lain membakar CPU sambil menunggu. `std::sync::Mutex` berpusing sebentar, kemudian **tidur**. Guna `Mutex`.

---

# BAHAGIAN B: Cache CPU 🏎️

## B1: Memori Tidak Sama Rata

CPU jauh lebih laju daripada RAM. Jadi ia menyimpan salinan data yang baru digunakan dalam beberapa lapisan cache: L1 yang kecil dan laju, kemudian L2 dan L3. Kami mengukur dua cara membaca `Vec<usize>` yang sama:

| Saiz data | Melompat rawak | Berturutan |
|---|---|---|
| 16 KB | 2.4 ns | 0.15 ns |
| 256 KB | 6.9 ns | 0.16 ns |
| 1 MB | 10 ns | 0.17 ns |
| 8 MB | 35 ns | 0.30 ns |
| 24 MB | 62 ns | 0.41 ns |
| 256 MB | 143 ns | 0.59 ns |

(Bagi setiap elemen. "Melompat" bermaksud setiap elemen memberitahu di mana yang seterusnya, seperti senarai berpaut.)

Dua pelajaran:

- **Berapa banyak** data yang anda sentuh menentukan kos setiap sentuhan.
- **Susunan** lebih penting lagi. Pada 256 MB, bezanya lebih 200 kali.

Berturutan menang kerana tiga sebab: memori diambil dalam blok, CPU meneka blok seterusnya dan mengambilnya awal, dan CPU boleh menjumlahkan beberapa elemen serentak (SIMD). Melompat rawak menewaskan ketiga-tiganya. Sebab itu [`LinkedList` kalah](linkedlists.md#bab-6-bila-ia-berbaloi-).

---

## B2: Cache Line & False Sharing 😱

Blok itu dipanggil **cache line**: 64 bait pada x86-64. Ia unit terkecil yang bergerak antara cache.

Peraturan perkakasan: untuk **menulis**, satu teras mesti memiliki seluruh baris itu seorang diri. Banyak teras boleh **membaca** baris yang sama serentak. Itu bunyinya biasa, bukan? Banyak `&`, atau satu `&mut`. CPU mempunyai borrow checker sendiri, tetapi pinjamannya sebesar 64 bait.

*False sharing* berlaku apabila dua thread menulis pemboleh ubah **berbeza** dalam baris yang **sama**. Berikan baris sendiri kepada setiap satu:

```rust
use std::sync::atomic::AtomicU64;

#[repr(align(64))]
struct SebarisSendiri(AtomicU64);

struct Kaunter {
    ali: SebarisSendiri,
    siti: SebarisSendiri,
}

fn main() {
    let k = Kaunter { ali: SebarisSendiri(AtomicU64::new(0)), siti: SebarisSendiri(AtomicU64::new(0)) };
    println!("{} bait, bukan {}", size_of::<Kaunter>(), 2 * size_of::<AtomicU64>());
    println!("{:?} {:?}", k.ali.0, k.siti.0);
}
```

```text
128 bait, bukan 16
0 0
```

Senario dengan `Kaunter` ini: berdua mengambil masa yang hampir sama dengan seorang.

Sekarang gambaran penuh. Nanosaat untuk satu tambah, bagi setiap thread:

| Cara | 1 thread | 2 | 4 | 8 |
|---|---|---|---|---|
| Satu `Mutex` dikongsi | 21 | 154 | 496 | 1410 |
| Satu atomic dikongsi | 8.7 | 36 | 74 | 144 |
| Atomic sendiri, **bersebelahan** | 8.7 | 36 | 40 | 127 |
| Atomic sendiri, baris sendiri | 8.7 | 8.8 | 8.8 | 9.0 |
| `u64` biasa, tempatan | 0.5 | 0.5 | 0.5 | 0.6 |
| Hanya **membaca** satu atomic | 0.5 | 0.5 | 0.5 | 0.6 |

(`Mutex` paling tidak stabil: larian kami memberi kira-kira 150 hingga 240 ns pada 2 thread, dan 1300 hingga 1800 ns pada 8.)

Baca perlahan-lahan:

- **Baris 2:** dengan 8 thread, setiap tambah mengambil 144 ns. Lapan thread bersama-sama menyiapkan satu tambah setiap 18 ns. Seorang diri: setiap 8.7 ns. **Lapan pekerja lebih perlahan daripada seorang.**
- **Baris 3:** kaunter sendiri tidak membantu langsung pada 2 thread.
- **Baris 5:** jawapan terbaik ialah tidak berkongsi.
- **Baris 6:** berkongsi untuk **dibaca** adalah percuma. Yang mahal ialah menulis.

### 64 atau 128?

Crate `crossbeam-utils` mempunyai `CachePadded<T>`, dan ia memilih 128 untuk x86-64 dan ARM 64-bit. Sebabnya, menurut kod sumbernya: sesetengah CPU Intel mengambil baris secara berpasangan, dan sesetengah teras ARM mempunyai baris 128 bait. Dalam ujian kami, 64 dan 128 memberi masa yang sama. 128 lebih selamat jika program anda berjalan pada banyak jenis CPU; harganya memori.

---

## B3: Susun Data Mengikut Cara Ia Dibaca 📐

Jadual 5000 × 5000 dalam satu `Vec`. Jumlah yang sama, dua turutan:

```rust
use std::hint::black_box;
use std::time::Instant;

const N: usize = 5000;

fn main() {
    let jadual = black_box(vec![1u32; N * N]);

    let mula = Instant::now();
    let mut jumlah = 0u32;
    for baris in 0..N {
        for lajur in 0..N {
            jumlah += jadual[baris * N + lajur];
        }
    }
    println!("baris demi baris: {jumlah}, {} ms", mula.elapsed().as_millis());

    let mula = Instant::now();
    let mut jumlah = 0u32;
    for lajur in 0..N {
        for baris in 0..N {
            jumlah += jadual[baris * N + lajur];
        }
    }
    println!("lajur demi lajur: {jumlah}, {} ms", mula.elapsed().as_millis());
}
```

Satu larian kami, `--release`:

```text
baris demi baris: 25000000, 7 ms
lajur demi lajur: 25000000, 243 ms
```

Dua `for` bertukar tempat. Itu sahaja. Setiap cache line membawa 16 nombor `u32`. Gelung pertama menggunakan semuanya. Gelung kedua menggunakan satu, dan melompat 20,000 bait. (Sebahagian daripada bezanya datang daripada SIMD: tanpa SIMD, gelung pertama mengambil 88 ms.)

### Satu Struct, atau Satu Lajur?

4 juta pekerja, setiap satu 64 bait. Anda hanya mahu jumlah gaji mereka yang aktif:

```text
 Vec<Pekerja>   │gaji aktif nama............ id│gaji aktif nama............ id│ …
                 ^^^^^^^^^^ 5 bait berguna daripada 64

 gaji:  Vec<u32>   │gaji gaji gaji gaji gaji gaji …│
 aktif: Vec<bool>  │a a a a a a a a a a a a a a a …│
```

| Susunan | Masa |
|---|---|
| `Vec<Pekerja>` (*array of structs*) | 15 ms |
| `Vec` berasingan bagi setiap medan (*struct of arrays*) | 2 ms |

Harganya: dua `Vec` mesti sentiasa sama panjang, dan mengambil **satu** pekerja lengkap kini memerlukan beberapa bacaan. Mulakan dengan `Vec<Pekerja>`. Tukar hanya apabila [pengukuran](benchmarking.md) menunjukkan gelung itu.

---

## B4: Alignment & Padding

Setiap jenis mempunyai *alignment*: `u64` mesti bermula di alamat yang boleh dibahagi 8. Compiler mengisi celah dengan *padding*, dan ia **menyusun semula medan** untuk mengurangkannya:

```rust
struct Biasa {
    a: u8,
    b: u32,
    c: u8,
    d: u64,
}

#[repr(C)] // kekalkan susunan, seperti C
struct GayaC {
    a: u8,
    b: u32,
    c: u8,
    d: u64,
}

fn main() {
    let x = Biasa { a: 1, b: 2, c: 3, d: 4 };
    let y = GayaC { a: 1, b: 2, c: 3, d: 4 };
    println!("{} {}", size_of::<Biasa>(), size_of::<GayaC>());
    println!("{}", x.a as u64 + x.b as u64 + x.c as u64 + x.d + y.a as u64 + y.b as u64 + y.c as u64 + y.d);
}
```

```text
16 24
20
```

Jadi anda tidak perlu menyusun medan "daripada besar ke kecil" dengan tangan, kecuali dengan `repr(C)`. Butirannya ada di [Struct & Enum](struct_enum.md#-di-bawah-tabir-susun-atur-struct-enum-dan-niche).

| Atribut | Kesan |
|---|---|
| tiada | compiler menyusun; paling padat yang ia boleh |
| `#[repr(C)]` | susunan anda; untuk FFI |
| `#[repr(align(64))]` | bermula di sempadan 64, dan saiznya gandaan 64 |
| `#[repr(packed)]` | tiada padding; `&medan` mungkin ditolak ([Ralat 5](#ralat-5-rujukan-ke-dalam-struct-packed)) |

---

## B5: Pilih yang Mana? 🧭

| Keperluan | Pilih |
|---|---|
| Jumlah akhir sahaja | kira tempatan, gabungkan melalui `join` ([scope](multithreading.md#pinjam-sahaja-threadscope)) |
| Jumlah semasa, dikemas kini jarang | satu atomic `Relaxed` |
| Jumlah semasa, dikemas kini berjuta kali | tempatan, hantar sekelompok kepada satu atomic |
| Seperti di atas, tetapi jumlah semasa tidak boleh ketinggalan | satu slot bagi setiap thread, setiap satu dengan baris sendiri |
| Dua nilai yang mesti sepadan | `Mutex` |
| Banyak dibaca, jarang ditulis | atomic biasa sudah laju; untuk data besar, `RwLock<Arc<T>>` (lihat di bawah) |

`RwLock<Arc<T>>` tidak percuma seperti baris 6 dalam jadual B2. `read()` dan `Arc::clone` masing-masing **menulis** satu kiraan yang dikongsi, jadi pembaca pun berebut cache line. Sekali bagi setiap permintaan web, itu tidak terasa. Dalam gelung yang panas, klon `Arc` sekali di luar gelung.

Satu `fetch_add` mengambil kira-kira 9 hingga 170 ns. Satu query pangkalan data biasanya mengambil ratusan ribu hingga berjuta ns. Jika kaunter itu dipanggil sekali bagi setiap permintaan web, semua dalam jadual ini cukup laju. Bahagian B hanya untuk gelung yang panas.

---

# 🔬 Di Bawah Tabir

Kod mesin yang dihasilkan oleh compiler untuk `AtomicU64`:

| Operasi | x86-64 | ARM 64-bit |
|---|---|---|
| `load(Relaxed)` | `mov` | `ldr` |
| `load(Acquire)` | `mov` | `ldar` |
| `load(SeqCst)` | `mov` | `ldar` |
| `store(Relaxed)` | `mov` | `str` |
| `store(Release)` | `mov` | `stlr` |
| `store(SeqCst)` | **`xchg`** | `stlr` |
| `fetch_add(1)`, semua | `lock inc`, atau `lock xadd` jika nilai lama digunakan | panggilan berbeza mengikut ordering |

**x86 sudah ketat.** `Relaxed` dan `Acquire` menghasilkan arahan yang **sama**. Sebab itu ujian pada PC anda jarang menangkap `Relaxed` yang salah, dan sebab itu kod yang sama mungkin rosak apabila anda memindahkannya ke pelayan ARM. x86 pun bukan jaminan: compiler bebas menukar susunan operasi `Relaxed` pada mana-mana CPU.

**`xchg` dan `lock`** menunggu *store buffer* dikosongkan. Itulah 8 ns dalam jadual A3, dan itulah yang menghalang keputusan `true` yang mustahil tadi.

**Kenapa satu `fetch_add` 17 kali lebih mahal daripada tambah biasa**, walaupun seorang diri? Atas sebab yang sama. Apabila ada teras lain, tambah pula masa untuk mengambil baris itu daripada mereka.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Mencetak Atomic dengan `{}`

```rust,compile_fail,E0277
use std::sync::atomic::AtomicU32;

fn main() {
    let jumlah = AtomicU32::new(5);
    println!("{jumlah}");
}
```

```text
error[E0277]: `Atomic<u32>` doesn't implement `std::fmt::Display`
 --> src/main.rs:5:15
  |
5 |     println!("{jumlah}");
  |               ^^^^^^^^ `Atomic<u32>` cannot be formatted with the default formatter
  |
  = help: the trait `std::fmt::Display` is not implemented for `Atomic<u32>`
  = note: in format strings you may be able to use `{:?}` (or `{:#?}` for pretty-print) instead
```

**Baca:** untuk mencetak, ia perlu membaca. Untuk membaca, ia perlu tahu ordering yang mana. `Display` tidak mahu meneka.

**Betulkan:** `jumlah.load(Relaxed)`. (`{jumlah:?}` berfungsi, dan membaca dengan `Relaxed`.)

## Ralat 2: `+=` pada Atomic

```rust,compile_fail,E0368
use std::sync::atomic::AtomicU32;

fn main() {
    let jumlah = AtomicU32::new(5);
    jumlah += 1;
}
```

```text
error[E0368]: binary assignment operation `+=` cannot be applied to type `Atomic<u32>`
   --> src/main.rs:5:5
    |
  5 |     jumlah += 1;
    |     ------^^^^^
    |     |
    |     cannot use `+=` on type `Atomic<u32>`
```

**Betulkan:** `jumlah.fetch_add(1, Relaxed);`. Jangan "betulkan" dengan `store(load() + 1)`: ia compile, dan kehilangan tambahan orang lain.

## Ralat 3: `Release` pada `load`

```rust,compile_fail
use std::sync::atomic::{AtomicBool, Ordering};

fn main() {
    let sedia = AtomicBool::new(true);
    println!("{}", sedia.load(Ordering::Release));
}
```

```text
error: atomic loads cannot have `Release` or `AcqRel` ordering
 --> src/main.rs:5:31
  |
5 |     println!("{}", sedia.load(Ordering::Release));
  |                               ^^^^^^^^^^^^^^^^^
  |
  = help: consider using ordering modes `Acquire`, `SeqCst` or `Relaxed`
  = note: `#[deny(invalid_atomic_ordering)]` on by default
```

**Baca:** ini lint, tetapi ia menghentikan compile secara lalai. `load` tidak menulis apa-apa, jadi tiada apa yang boleh "dilepaskan".

**Betulkan:** `Acquire` untuk membaca, `Release` untuk menulis. Jika ordering itu datang daripada pemboleh ubah, lint tidak nampak, dan program panic semasa berjalan.

## Ralat 4: `derive(Clone)` pada Struct yang Ada Atomic

```rust,compile_fail,E0277
use std::sync::atomic::AtomicU64;

#[derive(Clone)]
struct Metrik {
    jumlah: AtomicU64,
}

fn main() {
    let a = Metrik { jumlah: AtomicU64::new(1) };
    let b = a.clone();
    println!("{:?} {:?}", a.jumlah, b.jumlah);
}
```

```text
error[E0277]: the trait bound `Atomic<u64>: Clone` is not satisfied
 --> src/main.rs:5:5
  |
3 | #[derive(Clone)]
  |          ----- in this derive macro expansion
4 | struct Metrik {
5 |     jumlah: AtomicU64,
  |     ^^^^^^^^^^^^^^^^^ the trait `Clone` is not implemented for `Atomic<u64>`
```

**Baca:** apa maksud "salin kaunter"? Satu kaunter dengan dua nama, atau dua kaunter? Rust tidak tahu.

**Betulkan:** satu kaunter, banyak pemegang: `Arc<Metrik>`, dan `Arc::clone`. Dua kaunter: tulis `impl Clone` sendiri, dengan `load`.

## Ralat 5: Rujukan ke Dalam Struct `packed`

```rust,compile_fail,E0793
#[repr(C, packed)]
struct Pengepala {
    jenis: u8,
    panjang: u32,
}

fn main() {
    let p = Pengepala { jenis: 1, panjang: 500 };
    println!("{} {}", p.jenis, p.panjang);
}
```

```text
error[E0793]: reference to field of packed struct is unaligned
 --> src/main.rs:9:32
  |
9 |     println!("{} {}", p.jenis, p.panjang);
  |                                ^^^^^^^^^
  |
  = note: this struct is 1-byte aligned, but the type of this field may require higher alignment
  = note: creating a misaligned reference is undefined behavior (even if that reference is never dereferenced)
```

**Baca:** `println!` mengambil `&p.panjang`. Tanpa padding, `panjang` bermula 1 bait selepas permulaan struct, jadi tiada jaminan alamatnya boleh dibahagi 4. `&u32` yang tidak sejajar ialah *undefined behavior*.

**Betulkan:** salin dahulu: `{ p.panjang }`. Lebih baik lagi, baca bait dengan `u32::from_le_bytes` dan simpan dalam struct biasa.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Maka… |
|---|---|
| …saya menulis `const ID: AtomicU32` dan bukan `static`? | Setiap kegunaan mendapat **salinan baharu**. `ID.fetch_add(1, …)` dua kali memberi `1` dan `1`. Compiler hanya memberi amaran. |
| …kaunter melimpah? | Ia berpusing ke 0 tanpa panic, walaupun dalam debug. |
| …saya guna `Relaxed` untuk "data sudah sedia"? | Berfungsi pada PC anda, dan mungkin rosak selepas naik taraf compiler atau pindah ke ARM. |
| …saya tambah `align(64)` pada semua struct? | Membazir memori, jadi lebih sedikit data muat dalam cache. Hanya untuk medan yang **ditulis** oleh thread berbeza. |
| …dua thread hanya **membaca** cache line yang sama? | Tiada masalah. |
| …saya mengukur dalam build debug? | Kos tambahan debug menyembunyikan bezanya. Guna `--release`. |

---

# 🏗️ Makmal: Kaunter yang Makin Perlahan

Lapan pekerja melayan permintaan dan mencatat setiap satu. Satu papan pemuka menunggu mereka siap, kemudian melaporkan jumlahnya. Ada **dua** bug yang tidak berkaitan:

1. Mencatat mengambil lebih banyak masa daripada kerja itu sendiri.
2. Papan pemuka boleh melaporkan angka yang salah. Pada PC anda, ia mungkin tidak pernah berlaku.

## Kod Permulaan

`cargo new kaunter`, kemudian `src/main.rs`:

```rust
//! Berapa permintaan sudah dilayan? Lapan pekerja mencatat, satu papan pemuka melapor.

use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering::Relaxed};
use std::thread;
use std::time::Instant;

const PEKERJA: usize = 8;
const SETIAP: u64 = if cfg!(miri) { 3 } else { 1_000_000 }; // Miri perlahan

struct Metrik {
    jumlah: AtomicU64,
    siap: AtomicUsize, // berapa pekerja sudah habis
}

impl Metrik {
    fn baharu() -> Self {
        Metrik { jumlah: AtomicU64::new(0), siap: AtomicUsize::new(0) }
    }

    fn catat(&self, _pekerja: usize, n: u64) {
        self.jumlah.fetch_add(n, Relaxed);
    }

    fn jumlah(&self) -> u64 {
        self.jumlah.load(Relaxed)
    }
}

fn main() {
    let metrik = &Metrik::baharu();
    let mula = Instant::now();

    thread::scope(|s| {
        for pekerja in 0..PEKERJA {
            s.spawn(move || {
                for _ in 0..SETIAP {
                    std::hint::black_box(pekerja); // kerja sebenar di sini
                    metrik.catat(pekerja, 1);
                }
                metrik.siap.fetch_add(1, Relaxed);
            });
        }

        // Papan pemuka: tunggu semua siap, kemudian lapor. Ia tidak memanggil join.
        s.spawn(move || {
            while metrik.siap.load(Relaxed) < PEKERJA {
                thread::yield_now();
            }
            println!("{} permintaan", metrik.jumlah());
        });
    });
    eprintln!("{:.1} ms", mula.elapsed().as_secs_f64() * 1000.0);
}
```

Jalankan **dengan `--release`**:

```bash
cargo run --release
```

```text
8000000 permintaan
```

Masa dicetak ke stderr. Pada PC kami: kira-kira 180 ms.

## Langkah 1: Satu Slot Bagi Setiap Pekerja

Tukar `jumlah` kepada `slot: [AtomicU64; PEKERJA]`. `catat` menambah pada slot pekerja itu, dan `jumlah()` menjumlahkan semuanya. Tiada lagi dua pekerja yang menulis kaunter yang sama.

Ramalkan masanya dahulu. Kemudian ukur beberapa kali.

## Langkah 2: Jarakkan

Berikan setiap slot cache line sendiri. Ukur semula.

## Langkah 3: Berhenti Berkongsi

Dalam pekerja, kira dalam satu `u64` tempatan, dan panggil `catat` sekali bagi setiap 1024 permintaan. Jangan lupa baki yang terakhir.

Sekarang buang semua slot, dan kembali kepada **satu** `AtomicU64`. Ukur sekali lagi.

## Langkah 4: Papan Pemuka

Lihat `siap`. Pekerja menulisnya, dan papan pemuka membacanya untuk memutuskan bahawa `jumlah` sudah lengkap. Itu bendera "data sudah sedia".

Jika anda ada nightly, jalankan kod permulaan dengan Miri:

```bash
MIRIFLAGS="-Zmiri-many-seeds=0..32" cargo +nightly miri run
```

(PowerShell: `$env:MIRIFLAGS="-Zmiri-many-seeds=0..32"` dahulu, kemudian `cargo +nightly miri run`.)

`SETIAP` menjadi 3 di bawah Miri, jadi jawapan yang betul ialah 24. Kami mendapat 0, 5, 7, 8… dan hanya dua kali 24. Baiki dengan menukar dua perkataan (dan baris `use`).

<details>
<summary>💡 Petunjuk 1: slot</summary>

`Default::default()` membina `[AtomicU64; 8]`. Untuk Langkah 2, bungkus dalam struct dengan `#[repr(align(128))]` dan `#[derive(Default)]`.
</details>

<details>
<summary>💡 Petunjuk 2: kelompok</summary>

`catat(pekerja, n)` sudah menerima `n`. Selepas gelung, masih ada kiraan yang belum dihantar, jika jumlahnya bukan gandaan 1024.
</details>

<details>
<summary>💡 Petunjuk 3: papan pemuka</summary>

Yang **menulis** bendera memerlukan `Release`. Yang **membaca** bendera memerlukan `Acquire`. `jumlah` sendiri boleh kekal `Relaxed`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

**Langkah 1:**

```rust,ignore
struct Metrik {
    slot: [AtomicU64; PEKERJA],
    siap: AtomicUsize, // berapa pekerja sudah habis
}

impl Metrik {
    fn baharu() -> Self {
        Metrik { slot: Default::default(), siap: AtomicUsize::new(0) }
    }

    fn catat(&self, pekerja: usize, n: u64) {
        self.slot[pekerja].fetch_add(n, Relaxed);
    }

    fn jumlah(&self) -> u64 {
        self.slot.iter().map(|s| s.load(Relaxed)).sum()
    }
}
```

**Langkah 2:**

```rust,ignore
#[derive(Default)]
#[repr(align(128))] // satu slot, satu blok sendiri
struct Slot(AtomicU64);

struct Metrik {
    slot: [Slot; PEKERJA],
    siap: AtomicUsize, // berapa pekerja sudah habis
}

impl Metrik {
    fn baharu() -> Self {
        Metrik { slot: Default::default(), siap: AtomicUsize::new(0) }
    }

    fn catat(&self, pekerja: usize, n: u64) {
        self.slot[pekerja].0.fetch_add(n, Relaxed);
    }

    fn jumlah(&self) -> u64 {
        self.slot.iter().map(|s| s.0.load(Relaxed)).sum()
    }
}
```

**Langkah 3 dan 4**, program penuh:

```rust
//! Berapa permintaan sudah dilayan? Lapan pekerja mencatat, satu papan pemuka melapor.

use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering::{Acquire, Relaxed, Release}};
use std::thread;
use std::time::Instant;

const PEKERJA: usize = 8;
const SETIAP: u64 = if cfg!(miri) { 3 } else { 1_000_000 }; // Miri perlahan
const KELOMPOK: u64 = if cfg!(miri) { 2 } else { 1024 };

struct Metrik {
    jumlah: AtomicU64,
    siap: AtomicUsize, // berapa pekerja sudah habis
}

impl Metrik {
    fn baharu() -> Self {
        Metrik { jumlah: AtomicU64::new(0), siap: AtomicUsize::new(0) }
    }

    fn catat(&self, _pekerja: usize, n: u64) {
        self.jumlah.fetch_add(n, Relaxed);
    }

    fn jumlah(&self) -> u64 {
        self.jumlah.load(Relaxed)
    }
}

fn main() {
    let metrik = &Metrik::baharu();
    let mula = Instant::now();

    thread::scope(|s| {
        for pekerja in 0..PEKERJA {
            s.spawn(move || {
                let mut belum_dicatat = 0;
                for _ in 0..SETIAP {
                    std::hint::black_box(pekerja); // kerja sebenar di sini
                    belum_dicatat += 1;
                    if belum_dicatat == KELOMPOK {
                        metrik.catat(pekerja, belum_dicatat);
                        belum_dicatat = 0;
                    }
                }
                metrik.catat(pekerja, belum_dicatat); // baki terakhir
                metrik.siap.fetch_add(1, Release);
            });
        }

        // Papan pemuka: tunggu semua siap, kemudian lapor. Ia tidak memanggil join.
        s.spawn(move || {
            while metrik.siap.load(Acquire) < PEKERJA {
                thread::yield_now();
            }
            println!("{} permintaan", metrik.jumlah());
        });
    });
    eprintln!("{:.1} ms", mula.elapsed().as_secs_f64() * 1000.0);
}
```
</details>

## Apa yang Anda Patut Lihat

Median 9 larian, `-O`:

| Langkah | Masa | Kenapa |
|---|---|---|
| Permulaan: satu atomic | 184 ms | lapan teras berebut satu baris |
| 1: satu slot setiap pekerja | 129 ms (96 hingga 175) | masih berebut satu atau dua baris |
| 2: slot dijarakkan | 13 ms | setiap teras memegang barisnya sendiri |
| 3: kelompok 1024, **satu** atomic | 1.6 ms | baris itu disentuh 1024 kali lebih jarang |

Langkah 2 ialah helah yang terkenal. Langkah 3 mengalahkannya dengan **satu** atomic: tiada slot, tiada padding. **Kurangkan perkongsian dahulu, baru fikirkan cache line.** Inilah juga sebabnya [mengunci sekali di hujung](multithreading.md#bab-5-mutex--thread-safe-mutability-) menang.

Harganya:

- Jumlah semasa boleh ketinggalan sehingga 1023 bagi setiap pekerja.
- Jika pekerja panic, kiraan yang belum dihantar hilang.

**Kenapa satu `Acquire` cukup untuk lapan pekerja?** Setiap `fetch_add` menyambung rantai yang sebelumnya. Apabila papan pemuka membaca 8, ia membaca hujung rantai yang mengandungi lapan `Release`. Jika setiap pekerja menggunakan `store` biasa, rantai itu putus.

## 🏆 Cabaran

1. Cuba `KELOMPOK` 1, 16, 256 dan 65536. Di mana faedahnya berhenti? Berapa ketinggalan jumlah semasa pada setiap satu?
2. Buat satu pekerja panic di tengah gelung. Apa jadi kepada papan pemuka? Baiki dengan satu struct yang menaikkan `siap` dalam `Drop`.
3. Tukar `siap` kepada `[AtomicBool; PEKERJA]`, satu bagi setiap pekerja. Ordering apa yang diperlukan sekarang?
4. Buang `siap` sepenuhnya: pekerja memulangkan kiraannya, dan `main` memanggil `join`. Berapa banyak atomic yang tinggal?
5. Buat papan pemuka mencetak jumlah semasa setiap 10 ms.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Di komputer kami, median 25 larian dengan `--release`:

| `KELOMPOK` | Masa | Paling banyak ketinggalan |
|---|---|---|
| 1 | 186 ms | 0 |
| 16 | 16 ms | 120 |
| 256 | 3.5 ms | 2,040 |
| 1024 | 1.7 ms | 8,184 |
| 65536 | 1.6 ms | 524,280 |

Ketinggalan ialah `8 × (KELOMPOK - 1)`: setiap pekerja boleh memegang satu kelompok yang hampir penuh.

Faedahnya berhenti di sekitar 1024. Selepas itu atomic sudah terlalu jarang disentuh untuk memberi kesan, dan masa yang tinggal ialah gelung itu sendiri dan kos memulakan thread. 65536 tidak memberi apa-apa, tetapi angkanya 64 kali lebih basi. Pilih nilai **paling kecil** yang sudah cukup laju. Jika anda mahu papan pemuka yang lebih segar, 256 pun sudah 50 kali lebih laju daripada asal.

</details>

<details><summary>Jawapan 2</summary>

Tambah ini di dalam gelung (`for i in 0..SETIAP`):

```rust,ignore
                    if pekerja == 3 && i == 500_000 {
                        panic!("pekerja 3 rosak");
                    }
```

Program itu **tidak pernah tamat**. Pekerja 3 mati sebelum sampai ke `siap.fetch_add`, jadi `siap` berhenti pada 7, dan papan pemuka berpusing menunggu yang kelapan. `thread::scope` pula menunggu papan pemuka.

`Drop` berjalan walaupun semasa panic:

```rust,ignore
/// Menaikkan `siap` apabila pekerja keluar, dengan apa cara sekalipun.
struct Siap<'a>(&'a AtomicUsize);

impl Drop for Siap<'_> {
    fn drop(&mut self) {
        self.0.fetch_add(1, Release);
    }
}
```

Dalam pekerja, letakkan ini sebagai baris **pertama**, dan buang `metrik.siap.fetch_add(1, Release)` di hujung:

```rust,ignore
                let _siap = Siap(&metrik.siap);
```

```text
7499712 permintaan
```

Kemudian `thread::scope` sendiri panic (`a scoped thread panicked`), jadi program tetap berakhir dengan kod ralat.

- `let _ = Siap(…)` tidak berfungsi: nilai itu dibuang serta-merta, dan `siap` naik sebelum kerja bermula.
- 499,712 ialah 488 kelompok penuh. Baki 288 kiraan pekerja 3 hilang bersamanya.
- `siap` kini bermaksud "sudah keluar", bukan "berjaya". Jika papan pemuka perlu tahu bezanya, naikkan satu lagi kaunter apabila `thread::panicking()` benar di dalam `drop`.

</details>

<details><summary>Jawapan 3</summary>

`Release` pada `store`, dan `Acquire` pada setiap `load`:

```rust,ignore
                metrik.siap[pekerja].store(true, Release);
```

```rust,ignore
            while !metrik.siap.iter().all(|s| s.load(Acquire)) {
                thread::yield_now();
            }
```

Pasangannya sama seperti tadi, tetapi kini ada **lapan** pasangan. Papan pemuka membaca `true` daripada pekerja 5 dengan `Acquire`, jadi ia nampak semua yang ditulis pekerja 5 sebelum `store` itu. Setiap bendera hanya menjamin pekerjanya sendiri, dan `all` tidak tamat sehingga kelapan-lapannya dibaca `true`.

`store` biasa mencukupi di sini, sedangkan pada satu kaunter ia tidak. Setiap bendera ada **seorang** penulis, jadi tiada rantai yang boleh putus.

Bendera ini tidak perlu dijarakkan. Setiap satu ditulis sekali sahaja, jadi tiada perebutan cache line yang berpanjangan.

Kami tidak menjalankan Miri untuk jawapan ini. Pada x86, ordering yang salah pun biasanya memberi angka yang betul, jadi semak versi anda dengan arahan Miri dalam Langkah 4: setiap seed mesti mencetak 24.

</details>

<details><summary>Jawapan 4</summary>

**Sifar.**

```rust
use std::hint::black_box;
use std::thread;

const PEKERJA: usize = 8;
const SETIAP: u64 = if cfg!(miri) { 3 } else { 1_000_000 };

fn main() {
    let jumlah: u64 = thread::scope(|s| {
        let kumpulan: Vec<_> = (0..PEKERJA)
            .map(|pekerja| {
                s.spawn(move || {
                    let mut n = 0;
                    for _ in 0..SETIAP {
                        black_box(pekerja); // kerja sebenar di sini
                        n += 1;
                    }
                    n
                })
            })
            .collect();
        kumpulan.into_iter().map(|p| p.join().unwrap()).sum()
    });
    assert_eq!(jumlah, PEKERJA as u64 * SETIAP);
}
```

`join` sudah melakukan kerja `Release` dan `Acquire`: semua yang ditulis oleh thread itu kelihatan selepas `join` pulang. Pekerja yang panic juga tidak lagi menggantung program, kerana `join` memberi `Err`.

Inilah bentuk yang patut dicuba **dahulu**. Atomic diperlukan hanya apabila seseorang mahu melihat jumlah itu **sebelum** kerja tamat, seperti dalam cabaran 5.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
        s.spawn(move || {
            while metrik.siap.load(Acquire) < PEKERJA {
                println!("setakat ini: {}", metrik.jumlah());
                thread::sleep(Duration::from_millis(10));
            }
            println!("{} permintaan", metrik.jumlah());
        });
```

Lapan juta permintaan siap dalam kira-kira 2 ms, sebelum cetakan kedua. Naikkan `SETIAP` kepada `100_000_000` untuk melihatnya. Satu larian di komputer kami:

```text
setakat ini: 4015104
setakat ini: 119052288
setakat ini: 244696064
…
setakat ini: 793273856
800000000 permintaan
```

- `Relaxed` mencukupi untuk angka sementara. Ia mungkin ketinggalan, tetapi tidak pernah berundur, kerana semua orang bersetuju tentang susunan perubahan pada **satu** atomic.
- Jangan guna angka itu untuk membuat keputusan "sudah habis". Hanya `siap` dengan `Acquire` boleh menjawabnya.
- `sleep` menggantikan `yield_now`, jadi satu teras CPU tidak lagi dibakar untuk menunggu. Harganya: laporan akhir boleh lewat sehingga 10 ms.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Kaunter permintaan untuk halaman statistik. Ordering mana?

- A) `SeqCst`, supaya selamat  B) `Relaxed`  C) `AcqRel`, kerana ia read-modify-write  D) Tiada; guna `Mutex`

<details><summary>Jawapan</summary>

**B.** Tiada memori lain bergantung pada kaunter itu. `fetch_add` tidak pernah kehilangan tambahan, walau apa pun orderingnya.
</details>

**2. Ramal output.**

```rust,ignore
let n = AtomicU32::new(5);
let a = n.fetch_add(1, Relaxed);
let b = n.swap(9, Relaxed);
println!("{a} {b} {}", n.load(Relaxed));
```

<details><summary>Jawapan</summary>

`5 6 9`. Kedua-duanya memulangkan nilai **lama**.
</details>

**3. Cari bug.** Penulis: `DATA.store(x, Relaxed); SEDIA.store(true, Release);`. Pembaca: `if SEDIA.load(Relaxed) { guna(DATA.load(Relaxed)) }`.

<details><summary>Jawapan</summary>

Separuh pasangan. Pembaca memerlukan `SEDIA.load(Acquire)`. Dengan `Relaxed`, `Release` penulis tidak berpasangan dengan apa-apa.
</details>

**4. Betulkan.** `struct Pelayan { diterima: AtomicU64, dihantar: AtomicU64 }`. Satu thread menerima, satu thread menghantar, berjuta kali sesaat. Profil menunjukkan kedua-dua `fetch_add` sangat mahal.

<details><summary>Jawapan</summary>

False sharing: dua medan, satu cache line, dua penulis. Bungkus setiap satu dalam struct `#[repr(align(128))]`, atau lebih baik, kira tempatan dan hantar sekelompok.
</details>

**5. Terangkan.** Kenapa ujian pada laptop Intel tidak dapat membuktikan ordering anda betul?

<details><summary>Jawapan</summary>

Pada x86, `load(Relaxed)` dan `load(Acquire)` menjadi arahan yang sama. CPU itu memberi lebih daripada yang anda minta. Miri dan [Loom](data_race_detection.md#bab-7-loom-cuba-semua-susunan-) menguji janji Rust, bukan janji CPU anda.
</details>

**6. Senario.** Rakan anda mahu menggantikan `Mutex<HashMap>` dalam API dengan peta *lock-free* tulisan sendiri, "kerana Mutex perlahan". API itu melayan 200 permintaan sesaat. Apa respons anda?

<details><summary>Jawapan</summary>

Tanya ukurannya dahulu. 200 kali sesaat, walaupun setiap kunci mengambil 1 µs, ialah 0.2 ms bagi setiap saat. Masanya hampir pasti di pangkalan data. Jika ukuran kemudian menunjukkan `Mutex` itu, cuba memendekkan masa ia dipegang, kemudian `RwLock`, kemudian crate yang sudah diuji. Menulis sendiri ialah pilihan terakhir.
</details>

---

# 📌 Intipati

- Atomic menjadikan **satu** operasi tidak boleh dibelah. Operasi yang mengubah memulangkan nilai lama (kecuali `store`).
- Ordering ialah tentang memori **lain**. Kaunter: `Relaxed`. "Data sudah sedia": `Release` dan `Acquire`, sentiasa berpasangan.
- Jika anda tidak pasti ordering yang mana, jawapannya `Mutex`.
- x86 menyembunyikan ordering yang salah. "Berfungsi pada PC saya" bukan bukti.
- Yang mahal bukan atomic, tetapi **menulis baris yang sama** dari beberapa teras. Membaca bersama adalah percuma.
- Kurangkan perkongsian dahulu: kira tempatan, gabungkan sekelompok. Padding ialah langkah kedua.
- Baca data mengikut susunannya dalam memori.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Async](async.md) | **Seterusnya:** beribu tugas yang menunggu, bukan mengira |
| [Data Race](data_race_detection.md) | Race logik, Miri, Loom |
| [Multithreading](multithreading.md) | `Mutex`, channel, berapa thread |
| [Benchmarking](benchmarking.md) | Mengukur sebelum mengubah |
| [Struct & Enum](struct_enum.md) | Susun atur, niche, padding |

---

# 📋 Rujukan Pantas: Atomic & Cache

| Mahu | Tulis |
|---|---|
| kaunter global | `static N: AtomicU64 = AtomicU64::new(0);` |
| tambah | `n.fetch_add(1, Relaxed)` |
| baca | `n.load(Relaxed)` |
| ubah dengan formula | `n.update(Relaxed, Relaxed, \|x\| x * 2)` |
| ubah jika dibenarkan | `n.try_update(Relaxed, Relaxed, \|x\| x.checked_sub(1))` |
| tuntut satu keadaan | `k.compare_exchange(LAMA, BAHARU, Acquire, Relaxed).is_ok()` |
| umumkan data | `sedia.store(true, Release)` |
| tunggu data | `sedia.load(Acquire)` |
| ambil nilai dengan `&mut` atau pemilikan | `*n.get_mut()`, `n.into_inner()` (tiada ordering diperlukan) |
| baris sendiri | `#[repr(align(64))] struct Slot(AtomicU64);` |
| saiz dan alignment | `size_of::<T>()`, `align_of::<T>()` |

---

*Ali dan Siti kini menulis pada kertas masing-masing. Buku itu akhirnya berehat.* 🦀
