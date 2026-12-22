# 🧬 Clone dalam Hot Path: Kesan, Ukur & Refactor

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Clone vs Alternatif](clone_vs_alternatives.md)
>
> 🎯 **Anda akan boleh:**
> - bezakan clone dalam kod sejuk dengan clone dalam *hot path*
> - cari baris yang membuat paling banyak alokasi dengan `dhat`, dan tahu apa yang clippy terlepas
> - kira alokasi dengan tepat, dan jadikan ia ujian
> - guna Entry API tanpa membuat kunci yang dibuang
> - pilih antara tapis dahulu, pinjam, guna semula buffer dan pindah
> - baca dan betulkan 5 ralat yang muncul apabila clone dibuang
> - tentukan bila refactor tidak berbaloi, berdasarkan masa
>
> ➡️ **Seterusnya:** [Unit Testing](unit_testing.md) · 🔗 **Berkaitan:** [Clone vs Alternatif](clone_vs_alternatives.md), [Cargo & Projek](cargo.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi clone dalam *hot path*: mencari tempatnya, mengira alokasinya, membaikinya, dan membuktikan hasilnya.
> *Bila* clone wajar, dan *apa* gantinya (`&str`, `&[T]`, `Arc`, `Cow`, move) → [Clone vs Alternatif](clone_vs_alternatives.md). Mengukur **masa** → [Benchmarking](benchmarking.md).
>
> Output daripada rustc 1.100.1, edition 2024, Windows 11 64-bit. Bilangan alokasi sama pada Ubuntu. Masa diukur pada satu PC (build *release*), jadi nombor anda akan berbeza.

---

## 🎬 Senario: 40 Clone Dibuang, 0% Lebih Laju

Laporan jualan kantin lambat. Farah mencari `.clone()` dalam projek itu dan menjumpai 40. Dua hari kemudian semuanya sudah hilang: *lifetime* di sana, `&str` di sini, tiga struct ditulis semula.

Laporan itu masih sama lambat.

Empat puluh clone itu berjalan **sekali**, semasa program bermula. Kod yang sebenarnya lambat langsung tidak mengandungi perkataan `clone`:

```rust
use std::collections::HashMap;

fn kira_item(log: &str) -> HashMap<String, u32> {
    let mut m = HashMap::new();
    for item in log.split_whitespace() {
        *m.entry(item.to_string()).or_insert(0) += 1; // ← di sini
    }
    m
}

fn main() {
    let m = kira_item("nasi teh nasi kopi teh nasi");
    println!("nasi {}, teh {}, kopi {}", m["nasi"], m["teh"], m["kopi"]);
}
```

```text
nasi 3, teh 2, kopi 1
```

Jawapannya betul. Tetapi `item.to_string()` membuat `String` baharu bagi **setiap** perkataan, walaupun item itu sudah ada dalam map. Log sebenar mempunyai sejuta perkataan.

| Kerja | Masa |
|---|---|
| 40 clone semasa bermula | 0.003 ms |
| satu baris di atas, sejuta perkataan | 98 ms |
| baris itu selepas dibaiki | 35 ms |

Dua hari untuk menjimatkan 0.003 ms. Pembaikan yang betul mengambil lima minit, **selepas** tempatnya diketahui.

> 🐘 **Dari PHP:** dalam PHP, `$b = $a` pada string atau array tidak terus menyalin isinya. Ia disalin hanya apabila salah satu diubah (*copy-on-write*). Dalam Rust, `.clone()`, `.to_string()` dan `.to_vec()` menyalin **sekarang**.

## 🤔 Fikir Dulu

1. Log mempunyai 100,000 perkataan, tetapi hanya 4 item berlainan. Berapa `String` dibuat oleh `kira_item`?
2. Mana lebih laju: mencari dalam map **dua kali** (`contains_key`, kemudian `get_mut`), atau **sekali** dengan `entry(item.to_string())`?
3. Mana lebih lambat diklon: satu `Vec<u8>` sebesar 1,000,000 bait, atau `Vec<String>` berisi 1000 huruf `x`?

<details>
<summary>💡 Jawapan</summary>

1. 100,000. Hanya 4 yang diperlukan. [Bab 4](#entry-api-tanpa-alokasi-berlebihan).
2. Dua kali. Carian itu murah; `String` tidak. [Bab 5](#bab-5-bilangan-bukan-masa-).
3. Yang kedua, kira-kira dua kali ganda, walaupun datanya jauh lebih kecil. [Bab 5](#bab-5-bilangan-bukan-masa-).
</details>

## 🗺️ Visual: Di Mana Clone Itu Duduk

```text
  main ─┬─ baca tetapan          1 kali        clone di sini: biarkan
        │
        ├─ buka fail             1 kali        clone di sini: biarkan
        │
        └─ for item in log       1,000,000 ×   ◄── HOT PATH
               │
               └─ to_string()    satu alokasi × 1,000,000

  urutan kerja:

  cari tempat ──► kira alokasi ──► baiki ──► kira semula ──► ukur masa
   (profiler)      (pengira)                  (pengira)     (benchmark)
```

## 🥡 Analogi: Bekas Bungkus

Stor di belakang kedai menyimpan bekas makanan. Meminta satu bekas mengambil sedikit masa, tidak kira apa yang diisi.

| Kedai | Rust |
|---|---|
| Meminta satu bekas dari stor | satu alokasi heap |
| Bekas baharu untuk setiap sudu nasi | `.to_string()` dalam gelung |
| Pelanggan makan di meja | pinjam: `&str`, `&[T]` |
| Membungkus semua pinggan, kemudian membuang yang tidak dipesan | `cloned().filter(…)` |
| Meminta bekas yang cukup besar sejak awal | `with_capacity` |
| Membasuh bekas dan mengisinya semula | `buf.clear()` |
| Menyerahkan bekas itu sendiri | move, `mem::take` |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Clone mana yang patut dihiraukan? |
| 2 | Di mana alokasi itu berlaku? |
| 3 | Berapa banyak, tepat? |
| 4 | Apa bentuk yang biasa, dan apa gantinya? |
| 5 | Adakah kurang alokasi bermaksud lebih laju? |
| 6 | Bila nilai boleh dipindahkan sahaja? |

---

# BAB 1: Panas atau Sejuk 🌡️

Kos sesuatu clone ialah **harga sekali × berapa kali ia berjalan**. Kebanyakan orang hanya melihat yang pertama.

| Di mana | Berapa kali | Baiki? |
|---|---|---|
| membaca tetapan, membina router | sekali | Tidak |
| satu kali bagi setiap permintaan web | mungkin 50 sesaat | Jarang. Pangkalan data jauh lebih mahal. |
| bagi setiap baris fail, setiap elemen, setiap piksel | ribuan hingga jutaan | Ya, selepas dikira |

Pada PC kami, membuat dan membuang satu `String` pendek mengambil kira-kira **60 nanosaat**. Itu cukup untuk anggaran kasar:

```text
40 kali          × 60 ns  =  0.002 ms      lupakan
1,000 kali       × 60 ns  =  0.06  ms      lupakan
1,000,000 kali   × 60 ns  =  60    ms      berbaloi
```

## Clone yang Tidak Bernama Clone

Mencari perkataan `clone` tidak mencukupi. Semua ini juga membuat salinan di heap:

| Kod | Alokasi |
|---|---|
| `s.to_string()`, `s.to_owned()`, `String::from(s)` | 1 |
| `v.to_vec()` | 1, tambah klon setiap elemen |
| `format!(…)` | sekurang-kurangnya 1, jika hasilnya tidak kosong |
| `s.to_uppercase()`, `s.replace(…)` | sekurang-kurangnya 1, jika hasilnya tidak kosong |
| `.collect::<Vec<_>>()` | 1 atau lebih, jika tidak kosong |

Dan sebaliknya, ini bernama clone tetapi tidak meminta memori: `Rc::clone`, `Arc::clone`, dan `.clone()` pada nombor. Harga setiap jenis: [Clone vs Alternatif › Bab 1](clone_vs_alternatives.md#bab-1-kos-clone--apa-yang-sebenarnya-berlaku-).

---

# BAB 2: Mencari Tempatnya 🔍

## Cara Kesan Clone Bottleneck

Mulakan dengan soalan yang paling murah.

| Alat | Menjawab | Tidak menjawab |
|---|---|---|
| **profiler** (samply, flamegraph) | fungsi mana memakan masa | berapa alokasi |
| **clippy** | bentuk clone yang jelas sia-sia | yang mana panas |
| **dhat** | baris mana membuat paling banyak alokasi | berapa masa |
| **pengira alokasi** ([Bab 3](#bab-3-mengira-alokasi-)) | berapa alokasi dalam satu fungsi | baris mana |
| **benchmark** | adakah ia benar-benar lebih laju | kenapa |

Mula dengan profiler: cara memasang dan membaca hasilnya ada dalam [Benchmarking › Bab 6](benchmarking.md#bab-6-profiling--di-mana-masa-dihabiskan-). Jika nama seperti `alloc`, `to_vec` atau `drop_in_place` memakan ruang yang lebar, anda berada di tempat yang betul. Jika pertanyaan SQL memakan 95%, tutup bab ini dan betulkan SQL itu.

## dhat: Baris Mana?

`dhat` ialah crate yang menggantikan allocator dan merekodkan dari mana setiap alokasi datang:

```toml
[dependencies]
dhat = "0.3"
```

```rust,ignore
use std::collections::HashMap;

#[global_allocator]
static ALLOC: dhat::Alloc = dhat::Alloc;

fn kira_item(log: &str) -> HashMap<String, u32> {
    let mut m = HashMap::new();
    for item in log.split_whitespace() {
        *m.entry(item.to_string()).or_insert(0) += 1;
    }
    m
}

fn main() {
    let _profiler = dhat::Profiler::new_heap();
    println!("{} jenis item", kira_item(&"nasi teh ".repeat(5000)).len());
}
```

```text
2 jenis item
dhat: Total:     81,172 bytes in 10,003 blocks
dhat: At t-gmax: 46,179 bytes in 5 blocks
dhat: At t-end:  1,024 bytes in 1 blocks
dhat: The data has been saved to dhat-heap.json, and is viewable with dhat/dh_view.html
```

Sepuluh ribu blok untuk **dua** jenis item. Fail `dhat-heap.json` menyimpan tempatnya. Buka ia dalam `dh_view.html` (dalam repositori dhat, atau versi dalam talian yang dipautkan dari dokumentasinya).

**Jalankan dalam *debug* untuk mendapat baris yang tepat.** Kami mencuba kedua-duanya pada Windows:

| Build | Alokasi | Tempat yang dilaporkan |
|---|---|---|
| *debug* | 10,000 | `kira_item`, `main.rs:9` ← baris `to_string()` |
| *release* dengan `debug = true` | 10,000 | `main`, `main.rs:16` |

Dalam *release*, `kira_item` telah dilebur ke dalam `main`, dan namanya hilang. Bilangannya sama. Untuk **masa**, peraturan yang biasa kekal: hanya *release* yang bermakna.

## clippy: Apa yang Dilihat, Apa yang Terlepas

`cargo clippy` percuma, jadi jalankan dahulu. Tetapi ketahui hadnya. Kami menguji setiap bentuk ini:

| Kod | clippy biasa |
|---|---|
| `nombor.clone()` | ✅ `clone_on_copy` |
| `.map(\|n\| n.clone())` | ✅ `map_clone` |
| `.cloned().filter(…)` | ✅ `iter_overeager_cloned` |
| `m.get(&"a".to_string())` | ✅ `unnecessary_to_owned` |
| `fn f(v: &Vec<T>)` | ✅ `ptr_arg` |
| `m.entry(item.to_string())` | ❌ senyap |
| `for x in self.senarai.clone()` | ❌ senyap |
| getter yang memulangkan `self.nama.clone()` | ❌ senyap |
| `s = s + &format!(…)` | ❌ senyap |

Keempat-empat yang senyap itu muncul semula dalam [Bab 4](#bab-4-enam-bentuk-diukur-), dengan nombornya. Ada lint tambahan seperti `redundant_clone` dan `needless_pass_by_value`, tetapi ia dimatikan secara lalai kerana kerap tersilap atau terlalu cerewet: `cargo clippy -- -W clippy::redundant_clone`.

---

# BAB 3: Mengira Alokasi 🔢

Masa berubah setiap kali anda menjalankan program. Bilangan alokasi tidak. Jadi, apabila anda sudah tahu fungsinya, **kira**.

Allocator ini menghantar setiap permintaan kepada sistem, dan mengiranya dahulu. Bahagian `unsafe` diterangkan dalam [Unsafe Rust](unsafe_rust.md#globalalloc-mengira-peruntukan-memori); anda boleh menyalinnya sahaja.

```rust
use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;

// ── Pengira alokasi. Tidak perlu diubah. ──
thread_local! {
    static KALI: Cell<usize> = const { Cell::new(0) };
}

struct Pengira;

// SAFETY: setiap panggilan diteruskan kepada `System` tanpa diubah.
// Kaunter tidak meminta memori dan tidak panic.
unsafe impl GlobalAlloc for Pengira {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        KALI.set(KALI.get() + 1);
        unsafe { System.alloc(l) }
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        unsafe { System.dealloc(p, l) }
    }
}

#[global_allocator]
static PENGIRA: Pengira = Pengira;

/// Jalankan `f`. Pulangkan hasilnya, dan bilangan alokasi heap.
fn kira<T>(f: impl FnOnce() -> T) -> (T, usize) {
    let mula = KALI.get();
    let hasil = f();
    (hasil, KALI.get() - mula)
}

fn main() {
    let nama = String::from("Aina");
    let kosong = String::new();
    let senarai: Vec<String> = (0..1000).map(|i| format!("staf{i}")).collect();
    let kongsi = std::rc::Rc::new(senarai.clone());

    println!("&nama            {}", kira(|| &nama).1);
    println!("nama.clone()     {}", kira(|| nama.clone()).1);
    println!("kosong.clone()   {}", kira(|| kosong.clone()).1);
    println!("senarai.clone()  {}", kira(|| senarai.clone()).1);
    println!("Rc::clone        {}", kira(|| std::rc::Rc::clone(&kongsi)).1);
    println!("Vec::<u8>::new() {}", kira(Vec::<u8>::new).1);
}
```

```text
&nama            0
nama.clone()     1
kosong.clone()   0
senarai.clone()  1001
Rc::clone        0
Vec::<u8>::new() 0
```

`senarai.clone()` ialah 1001: satu untuk `Vec`, dan satu bagi setiap `String` di dalamnya. `String` dan `Vec` yang kosong tidak meminta apa-apa.

**Semua contoh selepas ini memerlukan kod di atas.** Kami menunjukkan bahagian yang berubah sahaja: tampalkannya menggantikan `main`.

Tiga perkara tentang pengira ini:

- **Pertumbuhan juga dikira.** Apabila `Vec` atau `String` penuh, ia meminta blok yang lebih besar. Pengira kita tidak mentakrifkan `realloc`, jadi setiap pembesaran menjadi satu alokasi baharu.
- **Ia mengira thread ini sahaja.** Kerja yang dihantar ke thread lain tidak kelihatan.
- **Hanya satu `#[global_allocator]` bagi setiap program.** Pengira ini dan `dhat` tidak boleh dipasang serentak.

## Jadikan Ia Ujian

Pembaikan prestasi mudah hilang: seseorang "memudahkan" kod itu enam bulan kemudian, dan semua ujian masih hijau. Ujian ini akan menjadi merah:

```rust,ignore
#[test]
fn hanya_item_baharu_membuat_string() {
    let log = "nasi teh ".repeat(500);
    let (m, kali) = kira(|| kira_item(&log));
    assert_eq!(m["teh"], 500);
    assert!(kali <= 10, "{kali} alokasi untuk {} jenis item", m.len());
}
```

Dengan `kira_item` daripada Senario:

```text
thread 'hanya_item_baharu_membuat_string' (68144) panicked at src\main.rs:48:5:
1001 alokasi untuk 2 jenis item
```

Selepas dibaiki ia lulus. Had itu sengaja longgar (10, bukan 3): bilangan pembesaran `HashMap` boleh berubah antara versi Rust.

> ⚠️ **Jangan guna `static AtomicUsize` untuk ini.** Itulah bentuk yang biasa anda jumpa dalam blog. `cargo test` menjalankan ujian dalam beberapa thread serentak, jadi alokasi ujian **lain** turut dikira. Ujian kami yang menjangka 1 mendapat 32, kemudian 4, kemudian 4. Dengan `thread_local!`, ia mendapat 1 setiap kali.

## 🧠 Brain Teaser #1

Berapa alokasi?

```rust,ignore
let nama = vec!["Ali".to_string(), "Siti".to_string(), "Amin".to_string()];
let (_, kali) = kira(|| -> Vec<String> {
    nama.iter().cloned().filter(|n| n.len() > 3).map(|n| n.to_uppercase()).collect()
});
```

<details>
<summary>👀 Jawapan</summary>

**6.** Tiga `cloned()`, termasuk "Ali" yang terus dibuang. Dua `to_uppercase()`. Satu untuk `Vec`. Buang `cloned()` dan ia menjadi 3, dengan jawapan yang sama.
</details>

---

# BAB 4: Enam Bentuk, Diukur 📏

## Getter yang Memulangkan Salinan

```rust,ignore
struct Laporan {
    jualan: Vec<u64>,
}

impl Laporan {
    fn salinan(&self) -> Vec<u64> {
        self.jualan.clone()
    }
    fn jualan(&self) -> &[u64] {
        &self.jualan
    }
}

fn main() {
    let l = Laporan { jualan: (0..1000).collect() };

    let (a, klon) = kira(|| {
        let mut n = 0;
        for i in 0..l.salinan().len() {
            n += l.salinan()[i];
        }
        n
    });
    let (b, pinjam) = kira(|| {
        let mut n = 0;
        for i in 0..l.jualan().len() {
            n += l.jualan()[i];
        }
        n
    });

    assert_eq!(a, b);
    println!("salinan() {klon}, jualan() {pinjam}");
}
```

```text
salinan() 1001, jualan() 0
```

`salinan()` kelihatan seperti membaca satu medan. Sebenarnya ia menyalin 8000 bait setiap kali, dan gelung itu memanggilnya 1001 kali: 8 MB disalin untuk menjumlahkan 8 KB. Pemanggil tidak dapat melihatnya. Sebab itu getter patut memulangkan `&[T]` atau `&str`, dan **pemanggil** memutuskan sama ada mahu menyalin.

## Salin Dahulu, Tapis Kemudian

```rust,ignore
fn main() {
    let nama: Vec<String> = (0..1000).map(|i| format!("staf{i}")).collect();

    let (a, lewat) = kira(|| -> Vec<String> { nama.iter().cloned().filter(|n| n.ends_with('7')).collect() });
    let (b, awal) = kira(|| -> Vec<String> { nama.iter().filter(|n| n.ends_with('7')).cloned().collect() });

    assert_eq!(a, b);
    println!("{} nama: salin dahulu {lewat}, tapis dahulu {awal}", a.len());
}
```

```text
100 nama: salin dahulu 1006, tapis dahulu 106
```

Tapis dahulu. Hanya 100 nama yang diperlukan (selebihnya ialah `Vec` hasil yang membesar). Antara enam bentuk dalam bab ini, hanya yang ini disebut oleh clippy.

## Entry API Tanpa Alokasi Berlebihan

`entry` [mengambil pemilikan kunci](hashmap.md#bab-5-entry-api--pattern-paling-power-). Hujah fungsi dikira **sebelum** fungsi itu dipanggil, jadi `String` itu sudah wujud sebelum `entry` sempat melihat sama ada kuncinya ada.

```rust,ignore
use std::collections::HashMap;

fn main() {
    let log: String = (0..100_000).map(|i| ["nasi ", "teh ", "kopi ", "roti "][i % 4]).collect();

    let (a, entry) = kira(|| {
        let mut m: HashMap<String, u32> = HashMap::new();
        for item in log.split_whitespace() {
            *m.entry(item.to_string()).or_insert(0) += 1;
        }
        m
    });
    let (b, get_mut) = kira(|| {
        let mut m: HashMap<String, u32> = HashMap::new();
        for item in log.split_whitespace() {
            if let Some(n) = m.get_mut(item) {
                *n += 1;
            } else {
                m.insert(item.to_string(), 1); // kunci baharu sahaja
            }
        }
        m
    });
    let (c, pinjam) = kira(|| {
        let mut m: HashMap<&str, u32> = HashMap::new();
        for item in log.split_whitespace() {
            *m.entry(item).or_insert(0) += 1;
        }
        m
    });

    assert_eq!(a, b);
    assert_eq!(a["teh"], c["teh"]);
    println!("entry(to_string) {entry}, get_mut {get_mut}, kunci &str {pinjam}");
}
```

```text
entry(to_string) 100002, get_mut 6, kunci &str 2
```

| Bentuk | Bila |
|---|---|
| `entry(k.to_string())` | kunci kebanyakannya baharu, atau gelungnya kecil. Paling mudah dibaca. |
| `get_mut`, kemudian `insert` | kunci kerap berulang, dan map mesti memiliki kuncinya |
| `HashMap<&str, _>` | teks asal hidup lebih lama daripada map |

`get_mut(item)` menerima `&str` walaupun kuncinya `String`, jadi carian itu percuma dari segi alokasi.

## Membina Teks Sedikit demi Sedikit

```rust,ignore
use std::fmt::Write;

fn main() {
    let nama: Vec<String> = (0..1000).map(|i| format!("staf{i}")).collect();

    let (a, tambah) = kira(|| {
        let mut s = String::new();
        for n in &nama {
            s = s + &format!("{n},");
        }
        s
    });
    let (b, tulis) = kira(|| {
        let mut s = String::new();
        for n in &nama {
            write!(s, "{n},").unwrap();
        }
        s
    });
    let (c, kapasiti) = kira(|| {
        let mut s = String::with_capacity(nama.len() * 8);
        for n in &nama {
            write!(s, "{n},").unwrap();
        }
        s
    });

    assert!(a == b && b == c);
    println!("s + &format! {tambah}, write! {tulis}, with_capacity {kapasiti}");
}
```

```text
s + &format! 1011, write! 11, with_capacity 1
```

`s + &format!(…)` membuat satu `String` sementara bagi setiap pusingan, dan membuangnya. `write!` menulis terus ke dalam `s`. `with_capacity` membuang pembesaran juga, jika anda boleh menganggar saiznya. Anggaran tidak perlu tepat.

## Buffer Baharu Setiap Pusingan

```rust,ignore
use std::fmt::Write;

fn main() {
    let ((), baharu) = kira(|| {
        for i in 0..1000 {
            let mut baris = String::new();
            write!(baris, "rekod nombor {i}").unwrap();
            assert!(baris.len() < 20);
        }
    });
    let ((), sama) = kira(|| {
        let mut baris = String::new();
        for i in 0..1000 {
            baris.clear();
            write!(baris, "rekod nombor {i}").unwrap();
            assert!(baris.len() < 20);
        }
    });

    println!("String baharu {baharu}, clear() {sama}");
}
```

```text
String baharu 2000, clear() 2
```

2000, bukan 1000: setiap `String` kosong membesar **dua kali** untuk memuatkan barisnya. `clear()` membuang isinya tetapi menyimpan memorinya. Dua alokasi yang tinggal ialah pusingan pertama.

Saudaranya ialah `a.clone_from(&b)`: seperti `a = b.clone()`, tetapi menggunakan semula memori `a`. Untuk `String` dan `Vec`, ia tidak membuat alokasi **jika `a` sudah cukup besar**.

## Clone untuk Mendiamkan Borrow Checker

```rust,ignore
for m in self.menu.clone() { // satu alokasi bagi Vec, dan satu bagi setiap String
    self.catat(&m);
}
```

Ini lazimnya lahir daripada E0502. Clone itu menghilangkan ralatnya, dan menyembunyikan soalan yang lebih baik: `catat` meminjam **seluruh** `self`, sedangkan ia hanya memerlukan satu medan. [Ralat 1](#ralat-1-e0502--gelung-yang-memanggil-mut-self) menunjukkan jalan keluarnya, tanpa satu alokasi pun.

---

# BAB 5: Bilangan Bukan Masa ⏱️

Pengira memberi nombor yang stabil. Ia tidak memberi jawapan akhir. Sejuta perkataan, 5 jenis item, *release*:

| Bentuk | Carian setiap perkataan | `String` dibuat | Masa |
|---|---|---|---|
| `entry(item.to_string())` | 1 | 1,000,000 | 98 ms |
| `contains_key`, kemudian `get_mut` | 2 | 5 | 58 ms |
| `get_mut`, kemudian `insert` | 1 | 5 | 35 ms |
| `HashMap<&str, _>` dengan `entry` | 1 | 0 | 35 ms |
| membelah teks sahaja, tanpa map | 0 | 0 | 11 ms |

Tiga perkara di sini:

1. **"Satu carian" bukan yang paling laju.** `entry(to_string())` kelihatan pintar, tetapi ia kalah kepada dua carian. Harganya terletak pada `String`, bukan pada carian. Ini benar kerana kuncinya **banyak berulang**. Dengan sejuta perkataan yang semuanya berbeza, setiap bentuk terpaksa membuat sejuta `String`, dan ketiga-tiganya sama perlahan (kira-kira 410–430 ms).
2. **Dari 5 ke 0 `String`, tiada beza.** Jangan tukar jenis map anda, dengan segala *lifetime* yang datang bersamanya, untuk lima alokasi.
3. **11 ms ialah lantainya.** Refactor pada map tidak akan menyentuhnya.

Dan saiz pula bukan segala-galanya:

| Clone | Alokasi | Bait teks | Masa |
|---|---|---|---|
| `Vec<u8>` sejuta elemen | 1 | 1,000,000 | 0.04 ms |
| `Vec<String>` 1000 × `"x"` | 1001 | 1,000 | 0.07 ms |

Menyalin satu blok besar sangat laju. Meminta seribu blok kecil tidak.

**Jadi:** kira alokasi untuk mencari dan menjaga pembaikan. Ukur masa untuk memutuskan sama ada ia berbaloi. Jika kod menjadi lebih sukar dibaca dan masanya tidak berubah, pulangkan kod yang lama. Cara mengukur dengan betul: [Benchmarking](benchmarking.md).

---

# BAB 6: Pindah, Bukan Salin 📦

Kadang-kala anda tidak perlu meminjam **atau** menyalin. Anda sudah selesai dengan data itu, jadi serahkan sahaja.

```rust,ignore
use std::collections::HashMap;

#[derive(Clone)]
struct Rekod {
    nama: String,
    kategori: String,
}

fn klon(rekod: &[Rekod]) -> HashMap<String, Vec<String>> {
    let mut m: HashMap<String, Vec<String>> = HashMap::new();
    for r in rekod {
        m.entry(r.kategori.clone()).or_default().push(r.nama.clone());
    }
    m
}

fn pinjam(rekod: &[Rekod]) -> HashMap<&str, Vec<&str>> {
    let mut m: HashMap<&str, Vec<&str>> = HashMap::new();
    for r in rekod {
        m.entry(&r.kategori).or_default().push(&r.nama);
    }
    m
}

fn pindah(rekod: Vec<Rekod>) -> HashMap<String, Vec<String>> {
    let mut m: HashMap<String, Vec<String>> = HashMap::new();
    for r in rekod {
        m.entry(r.kategori).or_default().push(r.nama); // tiada klon
    }
    m
}

fn main() {
    let rekod: Vec<Rekod> = (0..1000)
        .map(|i| Rekod { nama: format!("item{i}"), kategori: format!("rak{}", i % 4) })
        .collect();

    let (a, n1) = kira(|| klon(&rekod));
    let (b, n2) = kira(|| pinjam(&rekod));
    assert_eq!(a["rak1"], b["rak1"]);
    let (c, n3) = kira(|| pindah(rekod));
    assert_eq!(a, c);
    println!("klon {n1}, pinjam {n2}, pindah {n3}");
}
```

```text
klon 2030, pinjam 30, pindah 30
```

2000 klon itu ialah dua `String` bagi setiap rekod. Baki 30 ialah map dan empat `Vec` yang membesar.

`for r in rekod` (tanpa `&`) memiliki setiap `Rekod`, jadi medannya boleh dipindahkan keluar. Ini sesuai apabila pemanggil tidak memerlukan `rekod` lagi. Jika ia masih perlu, versi pinjam lebih baik, dengan syarat hasilnya tidak hidup lebih lama daripada `rekod`.

## `take` atau `drain`?

Untuk mengambil isi satu medan melalui `&mut self`, `std::mem::take` [memindahkan keluar](move_vs_copy.md) `Vec` itu dan meninggalkan yang kosong. Sifar alokasi. Tetapi yang kosong itu juga **kehilangan kapasitinya**. Berikut 30 hari jualan, 1000 rekod sehari:

```rust,ignore
use std::mem;

fn sebulan(ambil: impl Fn(&mut Vec<u64>) -> Vec<u64>) -> usize {
    let mut v: Vec<u64> = (0..1000).collect(); // hari pertama
    kira(|| {
        for _ in 0..30 {
            assert_eq!(ambil(&mut v).len(), 1000);
            for i in 0..1000 {
                v.push(i); // hari berikutnya
            }
        }
    })
    .1
}

fn main() {
    println!("take            {}", sebulan(|v| mem::take(v)));
    println!("drain, collect  {}", sebulan(|v| v.drain(..).collect()));
    println!("replace         {}", sebulan(|v| mem::replace(v, Vec::with_capacity(1000))));
}
```

```text
take            270
drain, collect  30
replace         30
```

`take` murah hari ini, dan membayar esok: `Vec` baharu membesar semula dari kosong, 9 kali sehari. `drain(..).collect()` membuat satu `Vec` untuk hasilnya dan menyimpan memori yang lama. `replace` memberi kesan yang sama dari arah sebaliknya.

Masanya setuju: mengambil 1000 elemen dan mengisinya semula mengambil 2.6 µs dengan `take`, 1.7 µs dengan `drain`, dan 1.6 µs dengan `replace`.

clippy tidak tahu tentang hari esok. Untuk baris `drain(..).collect()` ia mencadangkan `mem::take` (`drain_collect`). Itu betul jika baris itu berjalan sekali. Di sini ia lebih perlahan.

| Guna | Bila |
|---|---|
| `mem::take(&mut v)` | sekali sahaja, atau `v` tidak akan diisi semula sebesar itu |
| `mem::replace(&mut v, Vec::with_capacity(n))` | berulang, dan anda tahu `n` |
| `v.drain(..)` tanpa `collect` | hasilnya digunakan terus, satu demi satu |

## Senarai Semak Refactor

```text
□ Profiler menunjuk ke fungsi ini?                   tidak → berhenti
□ Berapa alokasi sekarang? Tulis nombornya.
□ Salinan dibuang terus?                             → tapis dahulu, atau pinjam
□ Getter memulangkan String atau Vec?                → &str, &[T]
□ entry(k.to_string()) dengan kunci yang berulang?   → get_mut, kemudian insert
□ Nilai asal tidak diperlukan lagi?                  → pindahkan
□ Teks atau Vec dibina dalam gelung?                 → satu buffer, with_capacity
□ Clone kerana borrow checker?                       → pinjam medan, bukan self
□ Ujian lama masih hijau? Alokasi turun?
□ Masa turun? Tidak → pulangkan kod lama.
□ Clone yang tinggal: ada komen kenapa ia perlu?
```

Tidak pasti alternatif mana? [Carta keputusan](clone_vs_alternatives.md#bab-9-decision-flowchart-).

---

# 🔬 Di Bawah Tabir: Kenapa Satu Alokasi Mahal

Menyalin 5 bait hanyalah satu atau dua arahan CPU. Yang mahal ialah selebihnya:

```text
item.to_string()
  │
  ├─ minta blok      allocator mencari blok kosong yang cukup besar
  ├─ salin 5 bait    ← satu-satunya bahagian yang bergantung pada saiz
  │      … entry() melihat kunci sudah ada …
  └─ pulangkan blok  allocator merekodkannya sebagai kosong semula
```

**Kenapa pembesaran tidak menjadi masalah besar.** Apabila `Vec` penuh, ia menggandakan kapasitinya. Mengisi 1000 elemen `u64` satu demi satu memerlukan 9 alokasi (4, 8, 16, … 1024), bukan 1000. Sebab itu `with_capacity` ialah pembaikan yang kecil, dan `to_string()` dalam gelung ialah yang besar.

**Bolehkah pengkompil membuangnya?** Kadang-kala, untuk alokasi yang langsung tidak digunakan. Jangan bergantung padanya: kami menjalankan bentuk-bentuk dalam Bab 4 dalam *debug* dan *release*, dan bilangannya **sama**.

---

# 🧪 Dari Salah ke Betul: 5 Ralat Refactor

Ralat-ralat ini muncul apabila anda membuang clone. Godaannya ialah meletakkannya semula.

## Ralat 1: E0502 — gelung yang memanggil `&mut self`

```rust,compile_fail,E0502
struct Kantin {
    menu: Vec<String>,
    log: Vec<String>,
}

impl Kantin {
    fn catat(&mut self, item: &str) {
        self.log.push(item.to_uppercase());
    }

    fn semua(&mut self) {
        for m in &self.menu {
            self.catat(m);
        }
    }
}

fn main() {
    let mut k = Kantin { menu: vec!["teh".into()], log: vec![] };
    k.semua();
    println!("{:?}", k.log);
}
```

```text
error[E0502]: cannot borrow `*self` as mutable because it is also borrowed as immutable
  --> src\main.rs:13:13
   |
12 |           for m in &self.menu {
   |           -        ----------
   |           |        |
   |           |        immutable borrow occurs here
   |  _________|        immutable borrow later used here
   | |
13 | |             self.catat(m);
   | |             ^^^^^^^^^^^^^ mutable borrow occurs here
14 | |         }
   | |_________- this for loop borrows `*self` immutably, preventing mutation within its body
   |
   = help: consider using an index-based loop instead, or collecting modifications into a separate collection
```

`catat(&mut self)` meminjam **semua** medan, termasuk `menu` yang sedang dilalui. Tetapi ia hanya menyentuh `log`. Beri ia `log` sahaja:

```rust
struct Kantin {
    menu: Vec<String>,
    log: Vec<String>,
}

fn catat(log: &mut Vec<String>, item: &str) {
    log.push(item.to_uppercase());
}

impl Kantin {
    fn semua(&mut self) {
        for m in &self.menu {
            catat(&mut self.log, m); // dua medan berlainan: dibenarkan
        }
    }
}

fn main() {
    let mut k = Kantin { menu: vec!["teh".into()], log: vec![] };
    k.semua();
    println!("{:?}", k.log);
}
```

```text
["TEH"]
```

Cadangan "index-based loop" sahaja tidak cukup di sini: `self.catat(&self.menu[i])` masih E0502, atas sebab yang sama. Pengkompil membenarkan `&self.menu` dan `&mut self.log` serentak apabila ia dapat melihat kedua-dua medan. Ia tidak melihat ke dalam method lain.

## Ralat 2: E0515 — getter yang meminjam nilai sementara

```rust,compile_fail,E0515
struct Rekod {
    nama: String,
}

impl Rekod {
    fn besar(&self) -> &str {
        &self.nama.to_uppercase()
    }
}

fn main() {
    println!("{}", Rekod { nama: "aina".into() }.besar());
}
```

```text
error[E0515]: cannot return reference to temporary value
 --> src\main.rs:7:9
  |
7 |         &self.nama.to_uppercase()
  |         ^------------------------
  |         ||
  |         |temporary value created here
  |         returns a reference to data owned by the current function
```

"Getter patut memulangkan `&str`" hanya benar apabila teks itu **sudah wujud** dalam struct. `to_uppercase()` membuat teks baharu, dan ia dibuang di hujung fungsi. Pulangkan `String` dengan jujur, atau simpan hasilnya semasa struct dibina jika ia kerap dibaca:

```rust
struct Rekod {
    nama: String,
}

impl Rekod {
    fn besar(&self) -> String {
        self.nama.to_uppercase()
    }
}

fn main() {
    println!("{}", Rekod { nama: "aina".into() }.besar());
}
```

```text
AINA
```

## Ralat 3: E0106 — hasil meminjam daripada yang mana?

```rust,compile_fail,E0106
use std::collections::HashMap;

fn kira_item(log: &str, abai: &str) -> HashMap<&str, u32> {
    let mut m = HashMap::new();
    for item in log.split_whitespace().filter(|i| *i != abai) {
        *m.entry(item).or_insert(0) += 1;
    }
    m
}

fn main() {
    println!("{:?}", kira_item("nasi teh nasi", "teh"));
}
```

```text
error[E0106]: missing lifetime specifier
 --> src\main.rs:3:48
  |
3 | fn kira_item(log: &str, abai: &str) -> HashMap<&str, u32> {
  |                   ----        ----             ^ expected named lifetime parameter
  |
  = help: this function's return type contains a borrowed value, but the signature does not say whether it is borrowed from `log` or `abai`
help: consider introducing a named lifetime parameter
  |
3 | fn kira_item<'a>(log: &'a str, abai: &'a str) -> HashMap<&'a str, u32> {
  |             ++++       ++             ++                  ++
```

Kunci map datang daripada `log`, bukan `abai`. Pengkompil tidak boleh meneka, dan **cadangannya terlalu ketat**: `'a` pada kedua-duanya memaksa `abai` hidup selama map itu juga. Tulis hanya hubungan yang benar:

```rust
use std::collections::HashMap;

fn kira_item<'a>(log: &'a str, abai: &str) -> HashMap<&'a str, u32> {
    let mut m = HashMap::new();
    for item in log.split_whitespace().filter(|i| *i != abai) {
        *m.entry(item).or_insert(0) += 1;
    }
    m
}

fn main() {
    let log = String::from("nasi teh nasi");
    let m = {
        let abai = String::from("teh"); // hidup lebih pendek daripada `m`
        kira_item(&log, &abai)
    };
    println!("{m:?}");
}
```

```text
{"nasi": 2}
```

## Ralat 4: E0597 — kunci `&str` daripada baris yang sudah hilang

```rust,compile_fail,E0597
use std::collections::HashMap;
use std::io::{BufRead, Cursor};

fn main() {
    let fail = Cursor::new("nasi\nteh\nnasi\n");
    let mut kiraan: HashMap<&str, u32> = HashMap::new();
    for baris in fail.lines() {
        let baris = baris.unwrap();
        *kiraan.entry(&baris).or_insert(0) += 1;
    }
    println!("{}", kiraan.len());
}
```

```text
error[E0597]: `baris` does not live long enough
  --> src\main.rs:9:23
   |
 8 |         let baris = baris.unwrap();
   |             ----- binding `baris` declared here
 9 |         *kiraan.entry(&baris).or_insert(0) += 1;
   |          ------       ^^^^^^ borrowed value does not live long enough
   |          |
   |          borrow later used here
10 |     }
   |     - `baris` dropped here while still borrowed
```

`baris` dibuang di hujung setiap pusingan, jadi map tidak boleh meminjam daripadanya. Di sini map **mesti** memiliki kuncinya. `get_mut` dahulu, dan pindahkan `baris` masuk hanya apabila ia baharu:

```rust
use std::collections::HashMap;
use std::io::{BufRead, Cursor};

fn main() {
    let fail = Cursor::new("nasi\nteh\nnasi\n");
    let mut kiraan: HashMap<String, u32> = HashMap::new();
    for baris in fail.lines() {
        let baris = baris.unwrap();
        if let Some(n) = kiraan.get_mut(&baris) {
            *n += 1;
        } else {
            kiraan.insert(baris, 1); // dipindahkan, bukan diklon
        }
    }
    println!("nasi {}, teh {}", kiraan["nasi"], kiraan["teh"]);
}
```

```text
nasi 2, teh 1
```

`lines()` masih membuat satu `String` bagi setiap baris. Jika itu pula yang panas, `read_line` dengan satu buffer: [Operasi Fail](file_operations.md).

## Ralat 5: E0308 — kunci tuple tidak boleh dipinjam separuh

```rust,compile_fail,E0308
use std::collections::HashMap;

fn harga(m: &HashMap<(String, String), u32>, kedai: &str, item: &str) -> Option<u32> {
    m.get(&(kedai, item)).copied()
}

fn main() {
    let m = HashMap::from([(("Kantin A".to_string(), "nasi".to_string()), 650)]);
    println!("{:?}", harga(&m, "Kantin A", "nasi"));
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:4:13
  |
4 |     m.get(&(kedai, item)).copied()
  |             ^^^^^ expected `String`, found `&str`
  |
help: try using a conversion method
  |
4 |     m.get(&(kedai.to_string(), item)).copied()
  |                  ++++++++++++
error[E0308]: mismatched types
 --> src\main.rs:4:20
  |
4 |     m.get(&(kedai, item)).copied()
  |                    ^^^^ expected `String`, found `&str`
  |
help: try using a conversion method
  |
4 |     m.get(&(kedai, item.to_string())).copied()
  |                        ++++++++++++
```

`String` boleh dicari dengan `&str`. `(String, String)` tidak boleh dicari dengan `(&str, &str)`. Jika anda mengikut kedua-dua cadangan, hasilnya ialah `&(kedai.to_string(), item.to_string())`: ia compile, dan membuat **2 alokasi bagi setiap carian**. Map bersarang membuat 0:

```rust,ignore
use std::collections::HashMap;

type Harga = HashMap<String, HashMap<String, u32>>;

fn harga(m: &Harga, kedai: &str, item: &str) -> Option<u32> {
    m.get(kedai)?.get(item).copied()
}

fn main() {
    let mut m = Harga::new();
    m.entry("Kantin A".to_string()).or_default().insert("nasi".to_string(), 650);

    let (h, kali) = kira(|| harga(&m, "Kantin A", "nasi"));
    println!("{h:?}, {kali} alokasi");
}
```

```text
Some(650), 0 alokasi
```

Pilihan lain untuk dua kunci: [HashMap › Bab 6](hashmap.md#bab-6-dua-kunci--bersarang-atau-tuple-).

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …membuang semua clone tanpa mengukur | dua hari hilang, 0.003 ms dijimat | profiler dahulu |
| …mengukur masa dalam *debug* | nombor yang tidak bermakna | `--release` |
| …memasang dua `#[global_allocator]` | tidak compile | satu pada satu masa |
| …mengira dengan `static` dalam `cargo test` | ujian gagal secara rawak | `thread_local!` |
| …menulis `kali == 7` dalam ujian | mungkin merah selepas menaik taraf Rust | `kali <= had` |
| …`with_capacity(1_000_000)` "untuk selamat" | satu blok besar diminta setiap kali, walaupun untuk 3 elemen | anggaran sebenar |
| …menukar semua struct kepada `&'a str` | *lifetime* merebak ke seluruh kod | hanya di hot path |

---

# 🏗️ Makmal: Ukur Sebelum Refactor

Enam fungsi kantin. Semuanya memberi jawapan yang betul, dan semuanya membazir. Pemeriksa meminta dua perkara serentak: **jawapan yang sama**, dan alokasi dalam had.

## Kod Permulaan

`cargo new kantin`, kemudian `src/main.rs`:

```rust,noplayground
use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;
use std::collections::HashMap;

// ── Pengira alokasi. Tidak perlu diubah. ──
thread_local! {
    static KALI: Cell<usize> = const { Cell::new(0) };
}

struct Pengira;

// SAFETY: setiap panggilan diteruskan kepada `System` tanpa diubah.
// Kaunter tidak meminta memori dan tidak panic.
unsafe impl GlobalAlloc for Pengira {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        KALI.set(KALI.get() + 1);
        unsafe { System.alloc(l) }
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        unsafe { System.dealloc(p, l) }
    }
}

#[global_allocator]
static PENGIRA: Pengira = Pengira;

/// Jalankan `f`. Pulangkan hasilnya, dan bilangan alokasi heap.
fn kira<T>(f: impl FnOnce() -> T) -> (T, usize) {
    let mula = KALI.get();
    let hasil = f();
    (hasil, KALI.get() - mula)
}

#[derive(Debug, Clone, PartialEq)]
struct Jualan {
    item: String,
    sen: u32,
}

struct Kedai {
    jualan: Vec<Jualan>,
    promosi: Vec<String>,
}

/// Nama yang lebih panjang daripada 3 bait, dalam huruf besar.
fn nama_panjang(nama: &[String]) -> Vec<String> {
    nama.iter().cloned().filter(|n| n.len() > 3).map(|n| n.to_uppercase()).collect()
}

/// Jumlah sen bagi setiap item.
fn jumlah(jualan: &[Jualan]) -> HashMap<String, u32> {
    let mut m = HashMap::new();
    for j in jualan {
        *m.entry(j.item.clone()).or_insert(0) += j.sen;
    }
    m
}

/// Jualan paling mahal. Jika seri, yang PERTAMA.
fn terbesar(jualan: &[Jualan]) -> Option<Jualan> {
    let mut salinan = jualan.to_vec();
    salinan.sort_by_key(|j| std::cmp::Reverse(j.sen));
    salinan.first().cloned()
}

/// Satu baris `item,sen` bagi setiap jualan.
fn resit(jualan: &[Jualan]) -> String {
    let mut s = String::new();
    for j in jualan {
        s = s + &format!("{},{}\n", j.item, j.sen);
    }
    s
}

impl Kedai {
    /// Serahkan semua jualan hari ini, dan mula semula dengan senarai kosong.
    fn tutup(&mut self) -> Vec<Jualan> {
        let hari_ini = self.jualan.clone();
        self.jualan.clear();
        hari_ini
    }

    /// Kurangkan 10 sen bagi setiap jualan yang itemnya dalam promosi.
    fn diskaun(&mut self) {
        for item in self.promosi.clone() {
            self.potong(&item);
        }
    }

    fn potong(&mut self, item: &str) {
        for j in self.jualan.iter_mut().filter(|j| j.item == item) {
            j.sen -= 10;
        }
    }
}

fn main() {
    let nama: Vec<String> = ["Ali", "Siti", "Amin", "Bob", "Zainab"].map(String::from).into();
    let hari = [("nasi", 650), ("teh", 180), ("nasi", 700), ("kopi", 700), ("teh", 180), ("nasi", 650), ("teh", 200), ("nasi", 650)];
    let jualan: Vec<Jualan> = hari.iter().map(|&(item, sen)| Jualan { item: item.into(), sen }).collect();
    let mut kedai = Kedai { jualan: jualan.clone(), promosi: vec!["teh".into(), "kopi".into()] };
    let semua_sen = |k: &Kedai| k.jualan.iter().map(|j| j.sen).sum::<u32>();

    let (a, a_kali) = kira(|| nama_panjang(&nama));
    let (b, b_kali) = kira(|| jumlah(&jualan));
    let (c, c_kali) = kira(|| terbesar(&jualan));
    let (d, d_kali) = kira(|| resit(&jualan));
    let asal = semua_sen(&kedai);
    let ((), e_kali) = kira(|| kedai.diskaun());
    kedai.diskaun();
    let e_ok = asal - semua_sen(&kedai) == 80;
    let (f, f_kali) = kira(|| kedai.tutup());

    let semakan = [
        ("nama_panjang", a == ["SITI", "AMIN", "ZAINAB"], a_kali, 4),
        ("jumlah", b == HashMap::from([("nasi", 2650), ("teh", 560), ("kopi", 700)].map(|(k, v)| (k.into(), v))), b_kali, 4),
        ("terbesar", c == Some(Jualan { item: "nasi".into(), sen: 700 }), c_kali, 1),
        ("resit", d == "nasi,650\nteh,180\nnasi,700\nkopi,700\nteh,180\nnasi,650\nteh,200\nnasi,650\n", d_kali, 1),
        ("diskaun", e_ok, e_kali, 0),
        ("tutup", f.len() == 8 && f[0].item == "nasi" && kedai.jualan.is_empty(), f_kali, 0),
    ];
    let mut lulus = 0;
    for (nama, betul, kali, had) in semakan {
        let ok = betul && kali <= had;
        lulus += ok as u32;
        let nota = if betul { "" } else { "  JAWAPAN SALAH" };
        println!("[{}] {nama:<12} {kali:>2} alokasi, had {had}{nota}", if ok { 'x' } else { ' ' });
    }
    println!("{lulus}/6 lulus");
}
```

```text
[ ] nama_panjang  9 alokasi, had 4
[ ] jumlah        9 alokasi, had 4
[ ] terbesar     10 alokasi, had 1
[ ] resit        17 alokasi, had 1
[ ] diskaun       3 alokasi, had 0
[ ] tutup         9 alokasi, had 0
0/6 lulus
```

Sebelum mula, jalankan `cargo clippy`. Ia menyebut **satu** daripada enam.

## Tugasan

Jangan ubah `main` atau `Pengira`. Untuk setiap fungsi, **teka** dahulu dari mana setiap alokasi datang.

1. `nama_panjang`: had 4. Tiga nama lulus, dan `Vec` hasilnya sendiri memerlukan satu.
2. `jumlah`: had 4. Lapan jualan, tiga item.
3. `terbesar`: had 1. Hati-hati: dua jualan seri pada 700 sen, dan jawapannya ialah yang **pertama**.
4. `resit`: had 1.
5. `diskaun`: had 0. `promosi` mesti masih ada selepas itu.
6. `tutup`: had 0.

<details>
<summary>💡 Petunjuk 1: <code>terbesar</code></summary>

Anda tidak perlu menyusun untuk mencari yang terbesar. `max_by_key` memulangkan yang **terakhir** apabila seri. `iter()` boleh berjalan dari belakang.
</details>

<details>
<summary>💡 Petunjuk 2: <code>resit</code></summary>

`write!` ke dalam `String` memerlukan `use std::fmt::Write;`. Setiap baris di sini lebih pendek daripada 16 bait.
</details>

<details>
<summary>💡 Petunjuk 3: <code>diskaun</code></summary>

`potong` meminjam seluruh `self`. Ia hanya memerlukan `jualan`. Lihat [Ralat 1](#ralat-1-e0502--gelung-yang-memanggil-mut-self).
</details>

<details>
<summary>✅ Penyelesaian</summary>

Tambah `use std::fmt::Write;` di atas, dan gantikan semuanya di antara `struct Kedai` dan `fn main`:

```rust,ignore
/// Nama yang lebih panjang daripada 3 bait, dalam huruf besar.
fn nama_panjang(nama: &[String]) -> Vec<String> {
    nama.iter().filter(|n| n.len() > 3).map(|n| n.to_uppercase()).collect()
}

/// Jumlah sen bagi setiap item.
fn jumlah(jualan: &[Jualan]) -> HashMap<String, u32> {
    let mut m: HashMap<String, u32> = HashMap::new();
    for j in jualan {
        if let Some(n) = m.get_mut(&j.item) {
            *n += j.sen;
        } else {
            m.insert(j.item.clone(), j.sen); // kunci baharu sahaja
        }
    }
    m
}

/// Jualan paling mahal. Jika seri, yang PERTAMA.
fn terbesar(jualan: &[Jualan]) -> Option<Jualan> {
    // max_by_key memulangkan yang TERAKHIR apabila seri, jadi berjalan dari belakang
    jualan.iter().rev().max_by_key(|j| j.sen).cloned()
}

/// Satu baris `item,sen` bagi setiap jualan.
fn resit(jualan: &[Jualan]) -> String {
    let mut s = String::with_capacity(jualan.len() * 16);
    for j in jualan {
        writeln!(s, "{},{}", j.item, j.sen).expect("menulis ke String tidak gagal");
    }
    s
}

impl Kedai {
    /// Serahkan semua jualan hari ini, dan mula semula dengan senarai kosong.
    fn tutup(&mut self) -> Vec<Jualan> {
        std::mem::take(&mut self.jualan)
    }

    /// Kurangkan 10 sen bagi setiap jualan yang itemnya dalam promosi.
    fn diskaun(&mut self) {
        // Dua medan yang berlainan boleh dipinjam serentak
        for item in &self.promosi {
            potong(&mut self.jualan, item);
        }
    }
}

fn potong(jualan: &mut [Jualan], item: &str) {
    for j in jualan.iter_mut().filter(|j| j.item == item) {
        j.sen -= 10;
    }
}
```

```text
[x] nama_panjang  4 alokasi, had 4
[x] jumlah        4 alokasi, had 4
[x] terbesar      1 alokasi, had 1
[x] resit         1 alokasi, had 1
[x] diskaun       0 alokasi, had 0
[x] tutup         0 alokasi, had 0
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Kod permulaan tiada bug.** Tiada ujian biasa yang akan menunjuk kepadanya. Hanya pengira yang nampak.
- **Mengurangkan alokasi boleh mengubah jawapan.** `iter().max_by_key(…)` tanpa `rev()` lulus had, dan memulangkan `kopi`, bukan `nasi`. `mem::take(&mut self.promosi)` juga lulus had, dan promosi hilang pada hari kedua. Pemeriksa menangkap kedua-duanya kerana ia memeriksa jawapan, bukan nombor sahaja.
- **Baki satu dalam `terbesar` memang perlu.** Fungsi itu menjanjikan `Option<Jualan>` yang dimiliki. Untuk mencapai sifar, tukar janjinya kepada `Option<&Jualan>`.
- **`mem::take` menang di sini kerana pemeriksa menutup kedai sekali.** Jika kedai ditutup setiap hari, `Vec` itu membesar semula setiap hari: [Bab 6](#take-atau-drain). Nombor yang baik menjawab soalan yang betul.

## 🏆 Cabaran

1. Tukar `terbesar` supaya memulangkan `Option<&Jualan>`. Apa yang mesti berubah dalam `main`?
2. Tulis `ikut_item(jualan: Vec<Jualan>) -> HashMap<String, Vec<u32>>` tanpa satu klon pun. Kenapa ia mengambil `Vec`, bukan `&[Jualan]`?
3. Tambah `BAIT` pada pengira, supaya `kira` juga memulangkan jumlah bait. Fungsi mana dalam makmal ini paling banyak menyalin?
4. Jadikan enam semakan itu enam `#[test]`. Tukar pengira kepada `static AtomicUsize`, dan jalankan `cargo test` beberapa kali.
5. Pasang `dhat` pada projek anda sendiri. Apakah tiga baris teratas? Adakah anda menjangkanya?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
/// Jualan paling mahal. Jika seri, yang PERTAMA.
fn terbesar(jualan: &[Jualan]) -> Option<&Jualan> {
    jualan.iter().rev().max_by_key(|j| j.sen)
}
```

Dalam `main`, satu baris: jawapan yang dibandingkan kini satu pinjaman, dan had boleh turun kepada 0.

```rust,ignore
        ("terbesar", c == Some(&Jualan { item: "nasi".into(), sen: 700 }), c_kali, 0),
```

`c` kini meminjam `jualan`, jadi `jualan` tidak boleh diubah atau dipindahkan selagi `c` masih digunakan. Dalam `main` ini tiada masalah, kerana `kedai` memegang salinannya sendiri. Jika pemanggil perlu menyimpan jualan itu lama, dia yang memanggil `.cloned()`, dan dia yang membayar.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
/// Harga setiap jualan, dikumpulkan mengikut item.
fn ikut_item(jualan: Vec<Jualan>) -> HashMap<String, Vec<u32>> {
    let mut m: HashMap<String, Vec<u32>> = HashMap::new();
    for j in jualan {
        m.entry(j.item).or_default().push(j.sen); // `item` berpindah menjadi kunci
    }
    m
}
```

Kunci `HashMap` ialah `String` yang dimiliki. Daripada `&[Jualan]`, `String` itu hanya boleh diperoleh dengan menyalinnya. Dengan `Vec<Jualan>`, `String` yang sudah wujud berpindah terus ke dalam peta. Lapan jualan makmal ini memerlukan 4 alokasi: satu untuk peta, dan satu `Vec<u32>` bagi setiap item.

`entry(j.item)` menghabiskan `String` itu walaupun kuncinya sudah ada. Di sini ia tidak merugikan: `String` lebihan hanya dibuang, tiada yang baharu dibuat. Pemanggil yang masih memerlukan jualannya pula perlu `clone` dahulu, jadi ambil `Vec` hanya jika pemanggil biasanya sudah selesai dengannya.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
thread_local! {
    static KALI: Cell<usize> = const { Cell::new(0) };
    static BAIT: Cell<usize> = const { Cell::new(0) };
}
```

Dalam `alloc`, tambah `BAIT.set(BAIT.get() + l.size());`. Kemudian:

```rust,ignore
/// Pulangkan hasil `f`, bilangan alokasi, dan jumlah bait yang diminta.
fn kira<T>(f: impl FnOnce() -> T) -> (T, usize, usize) {
    let (kali, bait) = (KALI.get(), BAIT.get());
    let hasil = f();
    (hasil, KALI.get() - kali, BAIT.get() - bait)
}
```

Setiap `let (a, a_kali)` dalam `main` menjadi `let (a, a_kali, a_bait)`. Kod permulaan, kemudian penyelesaian:

| Fungsi | Alokasi | Bait | Bait selepas refactor |
|---|---|---|---|
| `nama_panjang` | 9 | 130 | 110 |
| `jumlah` | 9 | 177 | 159 |
| `terbesar` | 10 | **289** | 4 |
| `resit` | **17** | 279 | 128 |
| `diskaun` | 3 | 55 | 0 |
| `tutup` | 9 | 285 | 0 |

`terbesar`, dengan `tutup` hampir sama. Kedua-duanya menyalin seluruh senarai, 32 bait bagi setiap `Jualan` ditambah teksnya. `resit` membuat alokasi paling banyak, tetapi setiap satunya kecil. Bilangan menunjukkan kerja allocator; bait menunjukkan kerja menyalin. Kedua-duanya membesar dengan senarai.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
#[cfg(test)]
mod tests {
    use super::*;

    fn jualan() -> Vec<Jualan> {
        let hari = [("nasi", 650), ("teh", 180), ("nasi", 700), ("kopi", 700)];
        hari.map(|(item, sen)| Jualan { item: item.into(), sen }).into()
    }

    #[test]
    fn terbesar_satu_alokasi() {
        let j = jualan();
        let (hasil, kali) = kira(|| terbesar(&j));
        assert_eq!(hasil, Some(Jualan { item: "nasi".into(), sen: 700 }));
        assert!(kali <= 1, "{kali} alokasi");
    }

    #[test]
    fn tutup_tanpa_alokasi() {
        let mut k = Kedai { jualan: jualan(), promosi: vec![] };
        let (hasil, kali) = kira(|| k.tutup());
        assert_eq!((hasil.len(), k.jualan.len()), (4, 0));
        assert_eq!(kali, 0);
    }
}
```

Empat yang lain mengikut bentuk yang sama. Dengan `thread_local!`, keenam-enamnya lulus dalam setiap larian. Kemudian tukar pengira itu:

```rust,ignore
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};

static KALI: AtomicUsize = AtomicUsize::new(0);
// alloc: KALI.fetch_add(1, Relaxed);
// kira:  KALI.load(Relaxed)
```

Di komputer kami, 168 daripada 300 larian gagal, dan ujian yang gagal bertukar-tukar. `jumlah`, yang hanya membuat 4 alokasi, pernah mendapat 13.

`cargo test` menjalankan ujian dalam beberapa thread, dan satu `static` mengira alokasi **semua** thread. Setiap ujian menerima alokasi ujian di sebelahnya. `cargo test -- --test-threads=1` lulus 300 kali daripada 300, tetapi hanya selagi semua orang ingat menulisnya. Kembalikan `thread_local!`, seperti dalam [Jadikan Ia Ujian](#jadikan-ia-ujian): ujian yang kadang-kadang merah akhirnya diabaikan.

</details>

<details><summary>Jawapan 5</summary>

Pasang ia seperti dalam [dhat: Baris Mana?](#dhat-baris-mana), jalankan build *debug* dengan data yang menyerupai data sebenar, dan buka `dhat-heap.json`. **Tulis tekaan anda dahulu.** Kemudian susun ikut `Total (blocks)`, dan sekali lagi ikut `Total (bytes)`. Untuk program contoh dalam bahagian itu:

| Baris | Blok | Bait |
|---|---|---|
| `main.rs:9`, `item.to_string()` | 10,000 | 35,000 |
| `main.rs:16`, `"nasi teh ".repeat(5000)` | 1 | 45,000 |
| `main.rs:16`, buffer `println!` | 1 | 1,024 |

Ikut bait, `repeat` di tempat pertama, dan ia bukan masalah: itu datanya sendiri, dibuat sekali. Ikut blok, `to_string()` menang dengan jauh. Itulah yang patut dibaiki.

Untuk setiap baris teratas dalam projek anda, tanya:

1. Adakah bilangannya membesar dengan data, atau tetap? Yang tetap biasanya boleh dibiarkan.
2. Adakah nilai itu disimpan, atau dibuang serta-merta? Yang dibuang ialah calon pinjaman.
3. Adakah baris itu dalam laluan yang panas? `dhat` tidak mengukur masa, jadi sahkan dengan profiler.

Jika baris teratas berada dalam library, naik ke atas dalam susunan panggilan sehingga anda menjumpai kod anda sendiri. Jika fail itu tidak muncul, `_profiler` tidak di-drop: `process::exit` dan `Ctrl+C` melangkaunya.

</details>

---

# ✅ Semak Kefahaman

**1. Berapa alokasi?** `let s = String::from("teh"); let v = vec![s.clone(), s.clone()]; let r = &v;`

<details><summary>Jawapan</summary>

**4.** `from`, dua `clone`, dan `vec!`. `&v` tidak meminta apa-apa.
</details>

**2. Terangkan.** Kenapa `m.entry(item.to_string())` membuat `String` walaupun kunci sudah ada?

<details><summary>Jawapan</summary>

Hujah dikira sebelum fungsi dipanggil. `entry` belum berjalan semasa `String` itu dibuat, jadi ia belum tahu sama ada kuncinya ada.
</details>

**3. Pilihan berganda.** Yang mana patut dibaiki dahulu?

- A) 200 clone semasa membaca tetapan  B) satu `to_vec()` bagi setiap baris fail 2 juta baris  C) `Arc::clone` bagi setiap permintaan  D) `x.clone()` pada `u64` dalam gelung

<details><summary>Jawapan</summary>

**B.** A berjalan sekali. C menaikkan satu kiraan. D hanya menyalin 8 bait (buang ia supaya kod lebih kemas, bukan lebih laju).
</details>

**4. Cari bug.** Ujian ini lulus apabila dijalankan sendirian, dan kadang-kala gagal bersama-sama yang lain. Kaunternya ialah `static KALI: AtomicUsize`.

<details><summary>Jawapan</summary>

`cargo test` menjalankan ujian serentak, dan kaunter itu dikongsi oleh semua thread. Guna `thread_local!` dengan `Cell<usize>`.
</details>

**5. Betulkan.** `fn tajuk(&self) -> String { self.tajuk.clone() }`

<details><summary>Jawapan</summary>

`fn tajuk(&self) -> &str { &self.tajuk }`. Pemanggil yang memerlukan salinan boleh menulis `.to_string()` sendiri, dan kosnya kelihatan di situ.
</details>

**6. Senario.** Selepas refactor, alokasi turun daripada 100,000 kepada 6. Masa turun daripada 210 ms kepada 205 ms. Kod kini mempunyai tiga *lifetime*. Apa anda buat?

<details><summary>Jawapan</summary>

Alokasi itu bukan bottleneck. Pulangkan kod lama, atau simpan hanya bahagian yang tidak merumitkan apa-apa. Kembali ke profiler dan tanya ke mana 205 ms itu pergi.
</details>

---

# 📌 Intipati

- Clone dalam kod sejuk tidak penting. Cari hot path dahulu.
- `to_string()`, `to_vec()` dan `format!` juga salinan. Mencari perkataan `clone` tidak mencukupi.
- Bilangan alokasi stabil, jadi ia boleh dijadikan ujian. Guna `thread_local!`, dan had yang longgar.
- Kunci yang berulang: `get_mut` dahulu, `insert` hanya jika tiada.
- Tapis sebelum menyalin. Pindahkan apa yang sudah tidak diperlukan.
- `mem::take` percuma hari ini, tetapi kapasitinya hilang.
- Kurang alokasi bukan bukti lebih laju. Ukur masanya, dan bersedia untuk memulangkan kod lama.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Unit Testing](unit_testing.md) | **Seterusnya:** menjaga jawapan semasa anda mengubah kod |
| [Clone vs Alternatif](clone_vs_alternatives.md) | memilih pengganti bagi setiap clone |
| [Benchmarking & Profiling](benchmarking.md) | mengukur masa dengan betul |
| [HashMap](hashmap.md) | Entry API, dan dua kunci |
| [Closures & Iterators](closures_iterators.md) | rantai tanpa salinan |
| [Move vs Copy](move_vs_copy.md) | `mem::take`, `mem::replace`, *partial move* |
| [Unsafe Rust](unsafe_rust.md) | cara `GlobalAlloc` berfungsi |

---

# 📋 Rujukan Pantas: Membuang Alokasi

| Jumpa | Ganti dengan |
|---|---|
| `fn f(s: String)` yang hanya membaca | `fn f(s: &str)` |
| `fn x(&self) -> Vec<T> { self.x.clone() }` | `fn x(&self) -> &[T]` |
| `.cloned().filter(…)` | `.filter(…).cloned()` |
| `m.entry(k.to_string())` dalam gelung panas | `get_mut(k)`, kemudian `insert` |
| `m.get(&k.to_string())` | `m.get(k)` |
| `s = s + &format!(…)` | `write!(s, …)` |
| `Vec::new()` dengan saiz yang diketahui | `Vec::with_capacity(n)` |
| `let mut b = String::new()` dalam gelung | satu `b` di luar, `b.clear()` |
| `a = b.clone()` berulang kali | `a.clone_from(&b)` |
| `let x = self.v.clone(); self.v.clear();` | `mem::take(&mut self.v)` |
| `for x in self.v.clone() { self.f(&x) }` | `for x in &self.v { f(&mut self.lain, x) }` |
| menyusun salinan untuk mencari terbesar | `iter().max_by_key(…)` |

| Soalan | Alat |
|---|---|
| Fungsi mana lambat? | samply, flamegraph |
| Baris mana banyak alokasi? | `dhat`, build *debug* |
| Berapa alokasi, tepat? | `kira(\|\| …)` |
| Adakah ia lebih laju? | criterion, divan, build *release* |

---

*Clone yang mahal jarang bernama clone. Kira dahulu, kemudian baru padam.* 🦀
