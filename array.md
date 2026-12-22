# 📐 Array: Nilai dengan Panjang Tetap

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Vector](vector.md)
>
> 🎯 **Anda akan boleh:**
> - pilih antara array `[T; N]` dan `Vec<T>`, dan guna panjang tetap supaya compiler mengira untuk anda
> - kenal pasti salinan array yang senyap, dan ubah yang asal dengan `&mut`
> - bina grid `[baris][lajur]` tanpa terbalik atau melepasi tepi
> - tulis fungsi dan struct untuk semua panjang dengan const generic
> - baca dan betulkan 5 ralat array yang paling biasa
>
> ➡️ **Seterusnya:** [Teknik Array PHP → Rust](array_techniques.md) · 🔗 **Berkaitan:** [Vector](vector.md), [Teknik Array PHP → Rust](array_techniques.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `[T; N]`: panjang dalam jenis, salinan, grid, const generic, dan jadual `const`/`static`.
> Susun, cari, `chunks` dan `windows` berfungsi sama pada array, dan rumahnya ialah [Vector](vector.md). `map`, `filter` dan `collect` → [Closures & Iterators](closures_iterators.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. Laluan fail dalam mesej ralat dipendekkan, dan beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Stok yang Terjual Dua Kali

Gudang dengan dua rak, tiga slot setiap rak. Empat unit terjual dari rak 1, slot 2:

```rust
fn main() {
    let gudang = [[12, 8, 20], [5, 9, 7]]; // [rak][slot]

    let mut rak = gudang[1];
    rak[2] -= 4; // empat unit terjual
    println!("rak 1 selepas jualan: {rak:?}");

    println!("gudang: {gudang:?}");
}
```

```text
rak 1 selepas jualan: [5, 9, 3]
gudang: [[12, 8, 20], [5, 9, 7]]
```

Baris pertama nampak betul. Gudang tidak berubah: tujuh unit masih "ada", dan empat daripadanya akan dijual sekali lagi.

`let mut rak = gudang[1];` **menyalin** rak itu. Kita menolak stok pada salinan.

```text
gudang   [ 12  8 20 ][ 5  9  7 ]     ← tidak disentuh
                         │ salin
                         ▼
rak                  [ 5  9  7 ]  →  [ 5  9  3 ]
```

Compiler diam, kerana salinan itu dibaca selepas diubah. (Buang `println!` pertama, dan anda mendapat amaran `value assigned to rak is never read`. Ia satu petunjuk, bukan jaminan.)

Betulkan dengan meminjam:

```rust
fn main() {
    let mut gudang = [[12, 8, 20], [5, 9, 7]];

    let rak = &mut gudang[1];
    rak[2] -= 4;
    println!("rak 1 selepas jualan: {rak:?}");

    println!("gudang: {gudang:?}");
}
```

```text
rak 1 selepas jualan: [5, 9, 3]
gudang: [[12, 8, 20], [5, 9, 3]]
```

Satu lagi petunjuk yang terlepas: versi pertama tidak memerlukan `mut` pada `gudang`. Jika anda "mengubah" sesuatu yang tidak `mut`, anda mengubah benda lain.

Dengan `Vec<Vec<i32>>`, baris yang sama **ditolak** (`E0507`), kerana `Vec` tidak disalin secara automatik. Array berkelakuan seperti array PHP: `$rak = $gudang[1];` juga membuat salinan.

**Array ialah nilai, seperti nombor. Dan panjangnya sebahagian daripada jenisnya.** Dua ayat itu menerangkan hampir semua yang ada dalam bab ini.

## 🤔 Fikir Dulu

1. `[i32; 3]` dan `[i32; 4]`: jenis yang sama, atau berbeza?
2. Bolehkah anda menulis `let n = 5; let a = [0; n];`?
3. Array 4 MB dalam `main`. Ia compile. Apa yang berlaku apabila dijalankan?

<details>
<summary>💡 Petunjuk</summary>

1. Berbeza. [Bab 2](#bab-2-panjang-ialah-sebahagian-daripada-jenis-).
2. Tidak: [Ralat 2](#ralat-2-panjang-daripada-pembolehubah).
3. Bergantung pada di mana ia duduk. [Bab 3](#bab-3-array-ialah-nilai-).
</details>

## 🗺️ Visual: Tiada Pemegang

```text
let a = [10, 20, 30];              let v = vec![10, 20, 30];

   a                                  v                      heap
 ┌────┬────┬────┐                   ┌─────┬─────┬─────┐    ┌────┬────┬────┐
 │ 10 │ 20 │ 30 │                   │ ptr │ len │ cap │───►│ 10 │ 20 │ 30 │
 └────┴────┴────┘                   └─────┴─────┴─────┘    └────┴────┴────┘
  12 bait, itu sahaja                24 bait + 12 bait
  panjang 3: dalam JENIS             panjang 3: dalam `len`, semasa berjalan
```

Array tidak menyimpan panjangnya di mana-mana. Compiler sudah mengetahuinya.

## 🧾 Analogi: Kotak Telur

Kotak telur 12 lubang **sentiasa** 12 lubang. Anda boleh menukar telurnya, tetapi tidak boleh menambah lubang ke-13. Kilang yang menerima kotak 12 tidak perlu mengira: bentuk kotak itu sendiri sudah
memberitahunya. Beg plastik (`Vec`) boleh mengisi berapa sahaja, tetapi seseorang perlu mengira setiap kali.

---

## Peta Pembelajaran

```text
Bab 1  → Buat array
Bab 2  → Panjang ialah sebahagian daripada jenis
Bab 3  → Array ialah nilai: salinan, dan di mana ia duduk
Bab 4  → Slice: jambatan array & Vec
Bab 5  → Grid: baris dan lajur
Bab 6  → Const generic: fungsi untuk semua panjang
Bab 7  → Jadual const dan static
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Tempahan Dewan
```

---

## Array vs Vec — Bila Guna Yang Mana?

| | `[T; N]` | `Vec<T>` |
|---|---|---|
| Panjang | tetap, diketahui semasa **compile** | berubah semasa berjalan |
| `push`, `remove`, `retain` | tiada | ada |
| Di mana isinya | **di tempat pemiliknya**: stack, dalam struct, dalam `Box` | sentiasa heap |
| Minta ingatan | tidak | ya, apabila pertama kali diisi |
| `let b = a;` | **salin** jika `T: Copy`; jika tidak, pindah | sentiasa pindah |
| Silap bilangan item | ditolak compiler | anda perlu menyemak |
| Baca, `sort`, `chunks`, `windows` | sama | sama |

**Bilangan itu fakta tentang dunia?** Tujuh hari, dua belas bulan, tiga warna RGB, 32 bait hash: array. **Bilangan itu datang daripada data?** `Vec`. Jika ragu, `Vec`.

---

# BAB 1: Buat Array 🏗️

```rust
fn main() {
    let a = [28, 30, 27]; // senarai; jenisnya [i32; 3]
    let b = [0; 5]; //       lima sifar: [nilai; bilangan]
    let c: [u8; 0] = []; //  kosong pun ada jenis
    println!("{a:?} {b:?} {c:?} {}", a.len());

    // Satu fungsi mengira setiap item. |i| ialah kedudukannya, dari 0.
    let label: [String; 3] = std::array::from_fn(|i| format!("K{}", i + 1));
    println!("{label:?}");

    // map: array baru dengan panjang yang sama. Tiada Vec, tiada collect.
    let fahrenheit = a.map(|c| c * 9 / 5 + 32);
    println!("{fahrenheit:?}");
}
```

```text
[28, 30, 27] [0, 0, 0, 0, 0] [] 3
["K1", "K2", "K3"]
[82, 86, 80]
```

- `[nilai; N]` menyalin `nilai`, jadi ia memerlukan `Copy` ([Ralat 3](#ralat-3-string-kosong-tiga-kali)). Untuk yang lain, `from_fn`.
- `from_fn` perlu tahu berapa. Di sini `[String; 3]` memberitahunya.

Akses sama seperti `Vec`: `a[i]` **panic** jika tiada, `a.get(i)` memberi `Option`. Satu perbezaan: jika index itu pemalar yang jelas melebihi panjang, `cargo build`
menolaknya ([Asas Bahasa](asas_bahasa.md)).

---

# BAB 2: Panjang ialah Sebahagian daripada Jenis 📐

`[i32; 3]` dan `[i32; 4]` berbeza seperti `i32` dan `String`. Itu kedengaran seperti halangan. Gunakannya sebagai **pemeriksa**:

```rust,compile_fail,E0308
const HARI: [&str; 7] = ["Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Ahad"];

fn main() {
    println!("{HARI:?}");
}
```

```text
error[E0308]: mismatched types
  |             ---------   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected an array with a size of 7, found one with a size of 6
```

Sabtu tertinggal, dan program tidak dapat dibina. Dengan `Vec`, hari Sabtu dicetak sebagai "Ahad", dan hari Ahad panic.

⚠️ Compiler juga mencadangkan `[&str; 6]`. Cadangan itu membuatkan ralat hilang, dan bug kekal. Compiler tahu dua nombor tidak sepadan. Hanya anda tahu yang mana benar.

**Beri nama kepada nombor itu** jika ia muncul lebih daripada sekali:

```rust
const SLOT: usize = 4;

fn jumlah(rak: [u32; SLOT]) -> u32 {
    rak.iter().sum()
}

fn main() {
    let rak: [u32; SLOT] = [5, 9, 7, 2];
    println!("{} unit dalam {SLOT} slot", jumlah(rak));
}
```

```text
23 unit dalam 4 slot
```

Dan pecahkan array tanpa risau, kerana bilangannya pasti: `let [r, g, b] = warna;`. Lagi: [Destructuring](destructuring.md).

---

# BAB 3: Array ialah Nilai 📋

Jika `T: Copy`, maka `[T; N]` juga `Copy`. Tiga tempat salinan berlaku tanpa anda menulis `clone`:

```rust
fn kosongkan(mut data: [i32; 3]) -> i32 {
    data[0] = 0; // salinan milik fungsi ini
    data.iter().sum()
}

fn main() {
    let a = [10, 20, 30];

    let mut b = a; //                        1. let
    b[0] = 99;
    println!("{a:?} {b:?}");

    println!("{} {a:?}", kosongkan(a)); //   2. argumen

    let mut jumlah = 0;
    for mut x in a { //                      3. for tanpa &
        x += 1;
        jumlah += x;
    }
    println!("{jumlah} {a:?}");
}
```

```text
[10, 20, 30] [99, 20, 30]
50 [10, 20, 30]
63 [10, 20, 30]
```

Kadang-kadang itulah yang anda mahu: simpan keadaan lama dengan `let sebelum = papan;`, dan bandingkan kemudian. Bandingkan terus dengan `==`; ia melihat isi.

Apabila anda mahu mengubah yang **asal**: `&mut a`, `for x in &mut a`, `a[i] = …`.

## Di Mana Ia Duduk?

"Array berada di stack" hanya separuh benar. Array berada **di dalam pemiliknya**. Pembolehubah tempatan: stack. Item dalam `Vec<[i32; 3]>`: heap, bersama `Vec` itu. `static`: dalam fail program.

Stack kecil. Pada Windows, *thread* utama biasanya mendapat 1 MB:

```rust,no_run
fn main() {
    let imej = [1u8; 4_000_000];
    println!("{}", imej.len());
}
```

```text
thread 'main' has overflowed its stack
```

(Windows, binaan debug. Linux biasanya memberi 8 MB, jadi program yang sama mungkin berjalan di sana.) Pada PC ini, binaan `--release` berjalan, mungkin kerana pengoptimum membuang array itu.
Jangan bergantung padanya.

`Box::new([1u8; 4_000_000])` **juga** jatuh dalam debug: array dibina di stack dahulu, kemudian dipindahkan. Guna `vec![1u8; 4_000_000]`, yang terus ke heap.

## 🧠 Brain Teaser

`struct Pesanan { kod: [u8; 1000] }` dengan `#[derive(Clone, Copy)]`. Anda menghantarnya ke lima fungsi, mengikut nilai. Apa kosnya?

<details>
<summary>👀 Jawapan</summary>

Sehingga 5000 bait disalin, dan tiada apa dalam kod yang menunjukkannya. (Pengoptimum mungkin membuang sebahagiannya.) Hantar `&Pesanan`.

Membuang `Copy` sahaja tidak menghapuskan kos: **memindahkan** array juga menyalin semua baitnya. Memindahkan `Vec` hanya menyalin 24 bait pemegangnya. Lihat [Move vs Copy](move_vs_copy.md).
</details>

---

# BAB 4: Slice — Jambatan Array & Vec 🌉

Fungsi yang hanya membaca patut menerima `&[T]`. Ia kemudian menerima array apa-apa panjang, `Vec`, atau sebahagian daripadanya:

```rust
fn tertinggi(data: &[i32]) -> Option<&i32> {
    data.iter().max()
}

fn main() {
    let array = [28, 30, 27];
    let vec = vec![5, 9];
    println!("{:?} {:?} {:?}", tertinggi(&array), tertinggi(&vec), tertinggi(&array[..1]));

    // Arah sebaliknya: panjang tidak diketahui → semak, dan dapat Result
    let bait = vec![0x7F, 0x45, 0x4C, 0x46, 0x02];
    let tepat: Result<[i32; 4], _> = bait[..4].try_into();
    println!("{tepat:?}");
    let salah: Result<[i32; 4], _> = bait[..2].try_into();
    println!("{}", salah.unwrap_err());
    println!("{:?}", bait.first_chunk::<2>());
}
```

```text
Some(30) Some(9) Some(28)
Ok([127, 69, 76, 70])
could not convert slice to array
Some([127, 69])
```

- Array → slice: percuma. Panjangnya bergerak daripada jenis kepada nilai.
- Slice → array: `try_into`, kerana panjangnya mungkin tidak sepadan.
- ⚠️ `bait[..4]` sendiri **panic** jika `bait` ada kurang daripada 4, sebelum `try_into` sempat memberi `Err`. Untuk data dari luar, guna `first_chunk::<4>()`, yang memberi `None`.
- `Vec<T>` → `[T; N]` juga `try_into`. Jika gagal, `Err` memulangkan `Vec` anda.

Potongan, `chunks`, `windows` → [Vector](vector.md). Slice sebagai pinjaman → [References & Lifetimes](references_lifetimes.md).

---

# BAB 5: Grid — Baris dan Lajur 🔢

Array dalam array. Dalam jenisnya, bilangan baris ditulis **terakhir**: `[[i32; 4]; 3]` ialah 3 baris, setiap satu 4 lajur. Dalam akses, baris datang **dahulu**: `g[baris][lajur]`.

```rust
fn main() {
    let g = [
        [1, 2, 3, 4],
        [5, 6, 7, 8],
        [9, 10, 11, 12],
    ];
    println!("{} baris, {} lajur, g[1][3] = {}", g.len(), g[0].len(), g[1][3]);

    for (b, baris) in g.iter().enumerate() {
        println!("baris {b}: jumlah {}", baris.iter().sum::<i32>());
    }

    let mut lajur_0 = 0;
    for baris in &g {
        lajur_0 += baris[0];
    }
    println!("lajur 0: jumlah {lajur_0}");
}
```

```text
3 baris, 4 lajur, g[1][3] = 8
baris 0: jumlah 10
baris 1: jumlah 26
baris 2: jumlah 42
lajur 0: jumlah 15
```

⚠️ **Baris dan lajur kedua-duanya `usize`.** Compiler tidak dapat membezakannya. Pada grid 3×3, `g[lajur][baris]` tidak panic: ia hanya memberi jawapan yang salah. Dua pertahanan:

1. Lalui baris terus (`for baris in &g`), dan hanya satu nombor yang tinggal.
2. Uji dengan grid yang **bukan** segi empat sama, pada lajur terakhir. Kedudukan yang terbalik melepasi hujung, dan panic. (Pada grid segi empat sama, letak item di luar pepenjuru.)

## Tepi dan Jiran

Jiran di atas baris 0 tidak wujud, dan `0 - 1` pada `usize` panic. Tulis arah sebagai jadual, dan biarkan `checked_add_signed` dan `get` menolak yang di luar:

```rust
const ARAH: [(isize, isize); 4] = [(-1, 0), (1, 0), (0, -1), (0, 1)];

fn jiran(g: &[[i32; 4]; 3], b: usize, l: usize) -> Vec<i32> {
    let mut hasil = Vec::new();
    for (db, dl) in ARAH {
        let (Some(b2), Some(l2)) = (b.checked_add_signed(db), l.checked_add_signed(dl)) else {
            continue; // melepasi atas atau kiri
        };
        if let Some(nilai) = g.get(b2).and_then(|baris| baris.get(l2)) {
            hasil.push(*nilai); // tidak melepasi bawah atau kanan
        }
    }
    hasil
}

fn main() {
    let g = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]];
    println!("tengah: {:?}", jiran(&g, 1, 1));
    println!("penjuru: {:?}", jiran(&g, 0, 0));
    println!("penjuru: {:?}", jiran(&g, 2, 3));
}
```

```text
tengah: [2, 10, 5, 7]
penjuru: [5, 2]
penjuru: [8, 11]
```

## Transpose: Jenis Menjaga Anda

Menukar baris menjadi lajur menukar **jenis**. Jika anda tersilap saiz, ia tidak compile:

```rust
fn transpose(g: &[[i32; 3]; 2]) -> [[i32; 2]; 3] {
    std::array::from_fn(|l| std::array::from_fn(|b| g[b][l]))
}

fn main() {
    for baris in transpose(&[[1, 2, 3], [4, 5, 6]]) {
        println!("{baris:?}");
    }
}
```

```text
[1, 4]
[2, 5]
[3, 6]
```

## Saiz Hanya Diketahui Semasa Berjalan?

| | Bila |
|---|---|
| `[[T; L]; B]` | saiz ialah pemalar: papan catur, dewan yang tetap |
| `Vec<Vec<T>>` | saiz daripada fail atau pengguna. ⚠️ Setiap baris boleh berlainan panjang; semak semasa memuatkannya |
| `Vec<T>` + `lebar` | grid besar. Akses: `v[b * lebar + l]`; baris: `v.chunks(lebar)` |

---

# BAB 6: Const Generic — Fungsi untuk Semua Panjang 🧬

`fn jumlah(rak: [u32; 4])` hanya menerima empat. Selalunya jawapannya `&[u32]`. Tetapi kadang-kadang panjang itu **penting**: dua input mesti sama panjang, atau hasilnya sama panjang dengan input. Jadikan
panjang satu parameter:

```rust
fn beza<const N: usize>(sebelum: [i32; N], selepas: [i32; N]) -> [i32; N] {
    std::array::from_fn(|i| selepas[i] - sebelum[i])
}

fn main() {
    println!("{:?}", beza([5, 9, 7], [5, 9, 3]));
    println!("{:?}", beza([1, 1], [4, 0]));
}
```

```text
[0, 0, -4]
[3, -1]
```

`beza([1, 2], [1, 2, 3])` tidak compile. Dengan slice, anda perlu menyemaknya semasa berjalan, dan memutuskan apa yang berlaku apabila ia gagal.

Struct juga boleh. (`T` bermaksud "apa-apa jenis": [Generics](generics.md).)

```rust
struct Tetap<T, const N: usize> {
    data: [T; N],
}

impl<T, const N: usize> Tetap<T, N> {
    fn baru(data: [T; N]) -> Self {
        Tetap { data }
    }

    fn panjang(&self) -> usize {
        N // tiada medan "panjang"
    }
}

fn main() {
    let hari = Tetap::baru(["Isnin", "Selasa", "Rabu"]);
    println!("{} {}", hari.panjang(), hari.data[0]);
    println!("{} bait", size_of::<Tetap<u8, 10>>());
}
```

```text
3 Isnin
10 bait
```

**Kenapa `N` boleh digunakan tanpa disimpan?** Kerana ia bukan data. `Tetap<_, 3>` dan `Tetap<_, 10>` ialah dua jenis berlainan, dan compiler menjana kod untuk setiap satu, dengan `3` dan `10` sudah
ditulis di dalamnya. Sebab itulah `Tetap<u8, 10>` hanya 10 bait.

Sebab itu juga `N` mesti diketahui semasa compile. Ia tidak boleh datang daripada pengguna.

| Fungsi anda… | Parameter |
|---|---|
| hanya membaca | `&[T]` |
| memerlukan dua input sama panjang, atau memulangkan array | `[T; N]` atau `&[T; N]`, dengan `const N: usize` |
| hanya masuk akal untuk satu panjang (RGB, 7 hari) | `[T; 3]` |

---

# BAB 7: Jadual const dan static 🗂️

Data yang tidak pernah berubah boleh ditulis terus ke dalam program:

```rust
const KADAR: [(char, u32); 3] = [('A', 500), ('B', 350), ('C', 200)]; // sen

fn kadar(zon: char) -> Option<u32> {
    for (kod, sen) in KADAR {
        if kod == zon {
            return Some(sen);
        }
    }
    None
}

// Dikira oleh compiler, bukan semasa program berjalan
const KUASA_DUA: [u32; 6] = {
    let mut t = [0; 6];
    let mut i = 0;
    while i < t.len() {
        t[i] = (i * i) as u32;
        i += 1;
    }
    t
};

fn main() {
    println!("{:?} {:?}", kadar('B'), kadar('Z'));
    println!("{KUASA_DUA:?}");
}
```

```text
Some(350) None
[0, 1, 4, 9, 16, 25]
```

(`while`, kerana `for` belum dibenarkan dalam `const`: `E0015`.)

| | `const` | `static` |
|---|---|---|
| Apa ia | nilai; setiap penggunaan mendapat salinannya | satu tempat dalam ingatan |
| Sesuai untuk | jadual kecil, had, nama | jadual besar, atau yang perlu satu alamat |
| Perlu jenis ditulis | ya | ya |

⚠️ `KADAR[0] = …` pada `const` **compile**, dengan amaran `attempting to modify a const item`. Ia mengubah salinan sementara. Senario yang sama sekali lagi.

## Enum sebagai Index

`g[2]` tidak memberitahu apa-apa. Beri nama:

```rust
#[derive(Clone, Copy)]
enum Hari {
    Isnin,
    Selasa,
    Rabu,
}

const BUKA: [&str; 3] = ["8:00", "8:00", "9:30"];

fn main() {
    for h in [Hari::Isnin, Hari::Selasa, Hari::Rabu] {
        print!("{} ", BUKA[h as usize]);
    }
    println!();
}
```

```text
8:00 8:00 9:30 
```

Tambah `Khamis` tetapi lupa jadualnya? `BUKA[3]` panic semasa berjalan. `match h { … }` akan menolaknya semasa compile. Pilih `match` melainkan jadual itu memang panjang.

---
# 🔬 Di Bawah Tabir

1. **`a.len()` ialah pemalar.** Tiada bacaan ingatan: compiler sudah tahu `N`.
2. **`size_of::<[T; N]>()` ialah `N × size_of::<T>()`.** `[[bool; 6]; 4]` ialah 24 bait bersambung, baris demi baris. Tiada penunjuk antara baris, tidak seperti `Vec<Vec<bool>>`.
3. **`sort`, `chunks`, `get`, `iter` ialah kaedah slice.** Array menjadi slice secara automatik apabila anda memanggilnya. `map` ialah milik array sendiri, sebab itu ia mengekalkan panjang.
4. **Setiap `N` ialah satu salinan fungsi.** `beza` dengan `N = 2` dan `N = 3` menjadi dua fungsi dalam program. Banyak panjang yang berbeza bermaksud program yang lebih besar.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: panjang yang tidak sepadan

```rust,compile_fail,E0308
fn jumlah(data: [i32; 3]) -> i32 {
    data.iter().sum()
}

fn main() {
    println!("{}", jumlah([1, 2, 3, 4]));
}
```

```text
error[E0308]: mismatched types
  |                    ------ ^^^^^^^^^^^^ expected an array with a size of 3, found one with a size of 4
  |                    arguments to this function are incorrect
```

**Kenapa:** `[i32; 4]` ialah jenis lain. **Betulkan:** `fn jumlah(data: &[i32])` dan `jumlah(&[1, 2, 3, 4])`. Kekalkan `[i32; 3]` hanya jika tiga itu bermakna.

## Ralat 2: panjang daripada pembolehubah

```rust,compile_fail,E0435
fn main() {
    let n = 5;
    let markah = [0; n];
    println!("{markah:?}");
}
```

```text
error[E0435]: attempt to use a non-constant value in a constant
  |                      ^ non-constant value
help: consider using `const` instead of `let`
2 +     const n: usize = 5;
```

**Kenapa:** `let` ialah nilai semasa berjalan, walaupun anda nampak `5`. **Betulkan:** jika ia memang tetap, `const N: usize = 5;` (huruf besar; cadangan compiler mengekalkan nama kecil). Jika ia datang
daripada data, `vec![0; n]`.

## Ralat 3: String kosong tiga kali

```rust,compile_fail,E0277
fn main() {
    let nama = [String::new(); 3];
    println!("{nama:?}");
}
```

```text
error[E0277]: the trait bound `String: Copy` is not satisfied
  |                 ^^^^^^^^^^^^^ the trait `Copy` is not implemented for `String`
  = note: the `Copy` trait is required because this value will be copied for each element of the array
```

**Kenapa:** `[x; 3]` menyalin `x`. **Betulkan:** `let nama: [String; 3] = std::array::from_fn(|_| String::new());`, atau `[const { String::new() }; 3]` seperti yang dicadangkan compiler. (`vec![String::new(); 3]`
compile: ia memerlukan `Clone` sahaja.)

## Ralat 4: `collect` ke dalam array

```rust,compile_fail,E0277
fn main() {
    let gandaan: [i32; 3] = [1, 2, 3].iter().map(|n| n * 2).collect();
    println!("{gandaan:?}");
}
```

```text
error[E0277]: an array of type `[i32; 3]` cannot be built directly from an iterator
   2 |     let gandaan: [i32; 3] = [1, 2, 3].iter().map(|n| n * 2).collect();
     |                                                             ^^^^^^^ try collecting into a `Vec<{integer}>`, then using `.try_into()`
```

**Kenapa:** iterator tidak menjanjikan berapa item yang akan keluar. **Betulkan:** daripada array ke array, tidak perlu iterator: `[1, 2, 3].map(|n| n * 2)`. Untuk iterator yang lain, `collect` ke `Vec`,
kemudian `try_into()`, dan kendalikan `Err`.

## Ralat 5: mengambil satu `String` keluar

```rust,compile_fail,E0508
fn main() {
    let nama = [String::from("Siti"), String::from("Ali")];
    let pertama = nama[0];
    println!("{pertama}");
}
```

```text
error[E0508]: cannot move out of type `[String; 2]`, a non-copy array
  |                   move occurs because `nama[_]` has type `String`, which does not implement the `Copy` trait
```

**Kenapa:** mengambilnya akan meninggalkan lubang dalam array. **Betulkan:** pinjam, `&nama[0]`. Jika anda mahu memiliki semuanya, pecahkan: `let [pertama, kedua] = nama;`.

Perhatikan: dengan `[i32; 2]`, baris yang sama **compile**, dan menyalin. Ralat ini ialah versi senario yang bernasib baik.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`let a = std::array::from_fn(\|i\| i * i);` tanpa jenis? | `E0284`: berapa panjang? Tulis `let a: [usize; 6] = …`. |
| …saya mahu `push` ke dalam array? | Tiada. Guna `Vec`, atau `Vec::with_capacity(n)` jika hadnya diketahui. |
| …saya mahu yang terkini sahaja, contohnya 10 bacaan? | `VecDeque` dengan `pop_front`: [Queue › Tetingkap Bergerak](queue_operations.md#bab-4-tetingkap-bergerak-). |
| …saya bandingkan `[1, 2]` dengan `[1, 2, 3]` guna `==`? | Tidak compile: jenis berbeza. Bandingkan sebagai slice: `a[..] == b[..]`. |
| …indexnya datang daripada pengguna? | `a.get(i)`; untuk grid, `g.get(b)?.get(l)`. |
| …jadual saya beratus baris dan dicari mengikut kunci? | [HashMap](hashmap.md), atau array yang tersusun dengan `binary_search`. |

---

# 🏗️ Makmal: Tempahan Dewan

Dewan dengan 4 baris (A–D), 6 kerusi setiap baris. Pengguna menempah dengan label seperti `B3`. Kodnya compile tanpa amaran, dan setiap bug di dalamnya sudah anda temui dalam bab ini.

## Kod Permulaan

`cargo new dewan`, kemudian ganti `src/main.rs`:

```rust
#[derive(Debug)]
struct Dewan<const B: usize, const L: usize> {
    kerusi: [[bool; L]; B], // true = sudah ditempah
}

/// Bilangan kerusi kosong dalam satu baris.
fn kosong(baris: &[bool]) -> usize {
    baris.iter().filter(|k| !**k).count()
}

impl<const B: usize, const L: usize> Dewan<B, L> {
    fn baru() -> Self {
        Dewan { kerusi: [[false; L]; B] }
    }

    /// "B3" menjadi (1, 2): huruf ialah baris, nombor ialah kerusi dari 1.
    fn cari(&self, label: &str) -> Result<(usize, usize), String> {
        let tiada = format!("tiada kerusi {label:?}");
        let Some(huruf) = label.chars().next() else { return Err(tiada) };
        let Ok(nombor) = label[huruf.len_utf8()..].parse::<usize>() else { return Err(tiada) };
        Ok((huruf as usize - 'A' as usize, nombor - 1))
    }

    /// Tempah satu kerusi, dan pulangkan baki kerusi kosong dalam baris itu.
    fn tempah(&mut self, label: &str) -> Result<usize, String> {
        let (b, l) = self.cari(label)?;
        let mut baris = self.kerusi[b];
        if baris[l] {
            return Err(format!("{label} sudah ditempah"));
        }
        baris[l] = true;
        Ok(kosong(&baris))
    }

    /// Bilangan kerusi kosong dalam satu lajur, dari depan ke belakang.
    fn lajur_kosong(&self, l: usize) -> usize {
        let mut bilangan = 0;
        for b in 0..B {
            if !self.kerusi[l][b] {
                bilangan += 1;
            }
        }
        bilangan
    }

    /// Adakah kerusi di kiri dan kanan kosong? Hujung baris dikira kosong.
    fn jiran_kosong(&self, label: &str) -> Result<bool, String> {
        let (b, l) = self.cari(label)?;
        let baris = &self.kerusi[b];
        Ok(!baris[l - 1] && !baris[l + 1])
    }

    /// Satu baris teks bagi setiap baris kerusi: "A ..X..."
    fn pelan(&self) -> Vec<String> {
        let mut hasil = Vec::new();
        for b in 0..B {
            let mut teks = format!("{} ", (b'A' + b as u8) as char);
            for l in 0..6 {
                teks.push(if self.kerusi[b][l] { 'X' } else { '.' });
            }
            hasil.push(teks);
        }
        hasil
    }
}

fn main() {
    let mut d: Dewan<4, 6> = Dewan::baru();
    for label in ["B3", "B3", "A6", "E1", "B0"] {
        match d.tempah(label) {
            Ok(baki) => println!("{label}: ditempah, baki baris {baki}"),
            Err(sebab) => println!("{label}: ditolak, {sebab}"),
        }
    }
    println!("{}", d.pelan().join("\n"));
    println!("lajur 2: {} kosong", d.lajur_kosong(2));
    println!("lajur 5: {} kosong", d.lajur_kosong(5));
    println!("jiran A6 kosong? {:?}", d.jiran_kosong("A6"));
    println!("jiran B2 kosong? {:?}", d.jiran_kosong("B2"));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tempah_pulangkan_baki() {
        let mut d: Dewan<4, 6> = Dewan::baru();
        assert_eq!(d.tempah("B3"), Ok(5));
    }

    #[test]
    fn kerusi_berisi_ditolak() {
        let mut d: Dewan<4, 6> = Dewan::baru();
        d.kerusi[1][2] = true;
        assert_eq!(d.tempah("B3"), Err("B3 sudah ditempah".to_string()));
    }

    #[test]
    fn pelan_dewan_biasa() {
        let mut d: Dewan<4, 6> = Dewan::baru();
        d.kerusi[0][2] = true;
        assert_eq!(d.pelan(), ["A ..X...", "B ......", "C ......", "D ......"]);
    }

    #[test]
    fn tempahan_disimpan() {
        let mut d: Dewan<4, 6> = Dewan::baru();
        d.tempah("B3").unwrap();
        assert!(d.kerusi[1][2]);
    }

    #[test]
    fn lajur_bukan_baris() {
        let mut d: Dewan<4, 6> = Dewan::baru();
        d.kerusi[0][5] = true;
        assert_eq!(d.lajur_kosong(5), 3);
        assert_eq!(d.lajur_kosong(0), 4);
    }

    #[test]
    fn jiran_di_hujung_baris() {
        let mut d: Dewan<4, 6> = Dewan::baru();
        d.kerusi[1][1] = true;
        assert_eq!(d.jiran_kosong("A1"), Ok(true));
        assert_eq!(d.jiran_kosong("A6"), Ok(true));
        assert_eq!(d.jiran_kosong("B1"), Ok(false));
    }

    #[test]
    fn dewan_saiz_lain() {
        let d: Dewan<2, 3> = Dewan::baru();
        assert_eq!(d.pelan(), ["A ...", "B ..."]);
        assert!(d.cari("C1").is_err());
        assert_eq!(d.jiran_kosong("A3"), Ok(true));
    }

    #[test]
    fn label_yang_tiada() {
        let d: Dewan<4, 6> = Dewan::baru();
        for label in ["", "B", "B0", "B7", "E1", "b3", "3B"] {
            assert_eq!(d.cari(label), Err(format!("tiada kerusi {label:?}")));
        }
        assert_eq!(d.cari("D6"), Ok((3, 5)));
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal. `cargo run` menempah B3 **dua kali**, kemudian panic.

## Tugasan

1. **`tempah`** melaporkan baki yang betul, tetapi tempahannya hilang. Satu baris yang salah.
2. **`cari`**: tolak label di luar dewan, tanpa panic. Guna `B` dan `L`, bukan 4 dan 6.
3. **`lajur_kosong`**: baris dan lajur terbalik. Betulkan supaya ia **tidak boleh** terbalik lagi.
4. **`jiran_kosong`**: kerusi pertama dan terakhir dalam baris.
5. **`pelan`**: ia hanya berfungsi untuk satu saiz dewan.

**Output yang dijangka:**

```text
B3: ditempah, baki baris 5
B3: ditolak, B3 sudah ditempah
A6: ditempah, baki baris 5
E1: ditolak, tiada kerusi "E1"
B0: ditolak, tiada kerusi "B0"
A .....X
B ..X...
C ......
D ......
lajur 2: 3 kosong
lajur 5: 3 kosong
jiran A6 kosong? Ok(true)
jiran B2 kosong? Ok(false)
```

<details>
<summary>💡 Petunjuk 1 — tempah</summary>

Senario. Selepas anda meminjam, `kosong(&baris)` boleh menjadi `kosong(baris)`.
</details>

<details>
<summary>💡 Petunjuk 2 — cari</summary>

`checked_sub` dua kali, dan satu `match` pada pasangan itu. Cabang yang baik: `(Some(b), Some(l)) if b < B && l < L`.
</details>

<details>
<summary>💡 Petunjuk 3 — lajur_kosong</summary>

`for baris in &self.kerusi`. Hanya tinggal satu nombor untuk digunakan.
</details>

<details>
<summary>💡 Petunjuk 4 — jiran_kosong</summary>

`l > 0 && baris[l - 1]` tidak pernah mengira `l - 1` apabila `l` ialah 0: `&&` berhenti awal. Buat yang sama di hujung kanan, dengan `L`.
</details>

<details>
<summary>💡 Petunjuk 5 — pelan</summary>

`6` ialah `L`. Lebih baik: lalui `self.kerusi` dengan `enumerate`, dan tiada had yang perlu ditulis. (`cargo clippy` menunjuk ke gelung yang sama.)
</details>

<details>
<summary>✅ Penyelesaian</summary>

`kosong`, `baru` dan `main` tidak berubah.

```rust,ignore
    /// "B3" menjadi (1, 2): huruf ialah baris, nombor ialah kerusi dari 1.
    fn cari(&self, label: &str) -> Result<(usize, usize), String> {
        let tiada = format!("tiada kerusi {label:?}");
        let Some(huruf) = label.chars().next() else { return Err(tiada) };
        let Ok(nombor) = label[huruf.len_utf8()..].parse::<usize>() else { return Err(tiada) };
        match ((huruf as usize).checked_sub('A' as usize), nombor.checked_sub(1)) {
            (Some(b), Some(l)) if b < B && l < L => Ok((b, l)),
            _ => Err(tiada),
        }
    }

    /// Tempah satu kerusi, dan pulangkan baki kerusi kosong dalam baris itu.
    fn tempah(&mut self, label: &str) -> Result<usize, String> {
        let (b, l) = self.cari(label)?;
        let baris = &mut self.kerusi[b];
        if baris[l] {
            return Err(format!("{label} sudah ditempah"));
        }
        baris[l] = true;
        Ok(kosong(baris))
    }

    /// Bilangan kerusi kosong dalam satu lajur, dari depan ke belakang.
    fn lajur_kosong(&self, l: usize) -> usize {
        let mut bilangan = 0;
        for baris in &self.kerusi {
            if !baris[l] {
                bilangan += 1;
            }
        }
        bilangan
    }

    /// Adakah kerusi di kiri dan kanan kosong? Hujung baris dikira kosong.
    fn jiran_kosong(&self, label: &str) -> Result<bool, String> {
        let (b, l) = self.cari(label)?;
        let baris = &self.kerusi[b];
        let kiri_berisi = l > 0 && baris[l - 1];
        let kanan_berisi = l + 1 < L && baris[l + 1];
        Ok(!kiri_berisi && !kanan_berisi)
    }

    /// Satu baris teks bagi setiap baris kerusi: "A ..X..."
    fn pelan(&self) -> Vec<String> {
        let mut hasil = Vec::new();
        for (b, baris) in self.kerusi.iter().enumerate() {
            let mut teks = format!("{} ", (b'A' + b as u8) as char);
            for berisi in baris {
                teks.push(if *berisi { 'X' } else { '.' });
            }
            hasil.push(teks);
        }
        hasil
    }
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- Ujian `lajur_bukan_baris` menempah A6, iaitu di luar pepenjuru, pada dewan 4×6. Yang terbalik terus panic. Pada dewan 6×6 tiada panic, dan hanya kiraan yang salah menunjukkannya; jika kerusi itu di pepenjuru, tiada apa-apa langsung.
- `dewan_saiz_lain` menggunakan `Dewan<2, 3>`. Const generic membuatkan "saiz lain" murah untuk diuji, dan 4 atau 6 yang ditulis terus dalam `pelan`, `cari` atau `jiran_kosong` akan gagal di situ.
- `baris[l + 1]` dalam `jiran_kosong` selamat kerana `l + 1 < L` disemak dahulu, dan `cari` menjamin `l < L`.
</details>

## 🏆 Cabaran

1. Tambah `batal(&mut self, label)`. Apa yang patut berlaku jika kerusi itu memang kosong?
2. Tukar `bool` kepada `enum Kerusi { Kosong, Ditempah, Rosak }`. Berapa tempat yang compiler tunjukkan?
3. Tulis `cari_bersebelahan(&self, n: usize) -> Option<(usize, usize)>`: kerusi pertama daripada `n` yang kosong sebelah-menyebelah. (`windows` membantu. Bagaimana dengan `n = 0`?)
4. Simpan pelan sebelum setiap tempahan, dan tulis `undur`. Kenapa ia lebih mudah dengan array berbanding `Vec<Vec<bool>>`?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
    /// Kosongkan satu kerusi, dan pulangkan baki kerusi kosong dalam baris itu.
    fn batal(&mut self, label: &str) -> Result<usize, String> {
        let (b, l) = self.cari(label)?;
        let baris = &mut self.kerusi[b];
        if !baris[l] {
            return Err(format!("{label} memang kosong"));
        }
        baris[l] = false;
        Ok(kosong(baris))
    }
```

Pulangkan `Err`. Membatalkan kerusi kosong hampir selalu bermaksud pengguna tersalah taip label, dan tempahannya yang sebenar masih ada. `Ok` menyembunyikan kesilapan itu. Uji dengan membatalkan kerusi yang sama dua kali:

```rust,ignore
    #[test]
    fn batal_dua_kali() {
        let mut d: Dewan<4, 6> = Dewan::baru();
        d.tempah("B3").unwrap();
        assert_eq!(d.batal("B3"), Ok(6));
        assert_eq!(d.batal("B3"), Err("B3 memang kosong".to_string()));
        assert_eq!(d.tempah("B3"), Ok(5)); // boleh ditempah semula
    }
```

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
#[derive(Debug, Clone, Copy, PartialEq)]
enum Kerusi {
    Kosong,
    Ditempah,
    Rosak,
}
```

Tukar jenis medan `kerusi` sahaja, dan compiler menunjukkan **8** tempat dengan `cargo build`, dan 5 lagi dalam ujian dengan `cargo test`. Tempat kesembilan muncul hanya selepas parameter `kosong` bertukar kepada `&[Kerusi]`.

| Tempat | Menjadi |
|---|---|
| `baru` | `[[Kerusi::Kosong; L]; B]` (sebab itu `Copy` diperlukan) |
| `kosong` | `**k == Kerusi::Kosong` |
| `lajur_kosong` | `if baris[l] == Kerusi::Kosong` |
| `jiran_kosong`, dua kali | `baris[l - 1] == Kerusi::Ditempah` |

Selebihnya menggunakan `match`. Dalam `tempah`, ia menggantikan `if` dan `baris[l] = true;`:

```rust,ignore
        match baris[l] {
            Kerusi::Kosong => baris[l] = Kerusi::Ditempah,
            Kerusi::Ditempah => return Err(format!("{label} sudah ditempah")),
            Kerusi::Rosak => return Err(format!("{label} rosak")),
        }
```

Dalam `pelan`:

```rust,ignore
                teks.push(match berisi {
                    Kerusi::Kosong => '.',
                    Kerusi::Ditempah => 'X',
                    Kerusi::Rosak => 'R',
                });
```

Compiler menunjukkan tempatnya, tetapi anda yang menentukan maksudnya. Kerusi rosak **tidak** dikira dalam baki kosong, kerana ia tidak boleh dijual. Tetapi tiada orang duduk di situ, jadi `jiran_kosong` menganggapnya kosong. Dengan `match`, keadaan keempat nanti ditunjukkan oleh compiler juga. Dengan `==`, tidak.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
    /// (baris, lajur) kerusi pertama daripada `n` kerusi kosong yang bersebelahan.
    fn cari_bersebelahan(&self, n: usize) -> Option<(usize, usize)> {
        if n == 0 {
            return None;
        }
        for (b, baris) in self.kerusi.iter().enumerate() {
            if let Some(l) = baris.windows(n).position(|w| !w.contains(&true)) {
                return Some((b, l));
            }
        }
        None
    }
```

```rust,ignore
    #[test]
    fn tiga_bersebelahan() {
        let mut d: Dewan<2, 6> = Dewan::baru();
        d.kerusi[0] = [false, false, true, false, false, true];
        d.kerusi[1][0] = true;
        assert_eq!(d.cari_bersebelahan(2), Some((0, 0)));
        assert_eq!(d.cari_bersebelahan(3), Some((1, 1)));
        assert_eq!(d.cari_bersebelahan(6), None);
        assert_eq!(d.cari_bersebelahan(7), None); // lebih panjang daripada baris
        assert_eq!(d.cari_bersebelahan(0), None);
    }
```

`windows(0)` panic: `window size must be non-zero`. Jadi `n = 0` mesti dijawab sebelum itu, dan "tiada kerusi untuk sifar orang" ialah jawapan yang jujur. `n` yang terlalu besar tidak perlu kes khas: `windows` tidak memberi apa-apa. Tetingkap itu juga tidak pernah merentas dua baris, kerana setiap baris ialah array sendiri.

</details>

<details><summary>Jawapan 4</summary>

Tambah satu medan, dan `sejarah: Vec::new()` dalam `baru`:

```rust,ignore
#[derive(Debug)]
struct Dewan<const B: usize, const L: usize> {
    kerusi: [[bool; L]; B], // true = sudah ditempah
    sejarah: Vec<[[bool; L]; B]>,
}
```

```rust,ignore
    /// Tempah satu kerusi, dan pulangkan baki kerusi kosong dalam baris itu.
    fn tempah(&mut self, label: &str) -> Result<usize, String> {
        let (b, l) = self.cari(label)?;
        if self.kerusi[b][l] {
            return Err(format!("{label} sudah ditempah"));
        }
        self.sejarah.push(self.kerusi); // salinan penuh
        self.kerusi[b][l] = true;
        Ok(kosong(&self.kerusi[b]))
    }

    /// Batalkan tempahan terakhir. `false` jika tiada lagi.
    fn undur(&mut self) -> bool {
        match self.sejarah.pop() {
            Some(lama) => {
                self.kerusi = lama;
                true
            }
            None => false,
        }
    }
```

```rust,ignore
    #[test]
    fn undur_satu_demi_satu() {
        let mut d: Dewan<4, 6> = Dewan::baru();
        d.tempah("A1").unwrap();
        d.tempah("B3").unwrap();
        assert!(d.tempah("B3").is_err()); // yang ditolak tidak disimpan
        assert!(d.undur());
        assert_eq!(d.pelan()[..2], ["A X.....", "B ......"]);
        assert!(d.undur());
        assert!(!d.undur());
    }
```

Array `bool` ialah `Copy`, jadi `push(self.kerusi)` menyalin seluruh pelan: 24 bait untuk 4×6. Dengan `Vec<Vec<bool>>`, baris yang sama memberi `E0507` (`cannot move out of self.kerusi`). Anda perlu `clone()`, yang membuat satu peruntukan heap bagi setiap baris. Bug dalam Tugasan 1 datang daripada sifat yang sama: salinan yang senyap berguna di sini kerana itulah yang anda mahu.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Yang mana patut menjadi array?

- A) Baris daripada fail CSV  B) Purata hujan bagi setiap bulan dalam setahun  C) Pesanan hari ini  D) Mesej dalam giliran

<details><summary>Jawapan</summary>

**B.** Dua belas ialah fakta. Yang lain bergantung pada data: `Vec` (atau `VecDeque` untuk D).
</details>

**2. Ramal output.**

```rust
fn main() {
    let mut a = [[0; 2]; 2];
    let b = a;
    a[0][1] = 7;
    for mut baris in a {
        baris[0] = 9;
        print!("{baris:?} ");
    }
    println!("{a:?} {b:?}");
}
```

<details><summary>Jawapan</summary>

`[9, 7] [9, 0] [[0, 7], [0, 0]] [[0, 0], [0, 0]]`. `b` ialah salinan sebelum 7 ditulis. `for mut baris in a` memberi salinan setiap baris, jadi 9 tidak pernah sampai ke `a`.
</details>

**3. Cari bug.** Pada grid 8×8, `papan[lajur][baris]` tidak pernah panic, tetapi buah catur muncul di tempat yang pelik. Bagaimana ujian anda boleh menangkapnya?

<details><summary>Jawapan</summary>

Letak satu buah di petak yang **tidak** di pepenjuru, contohnya baris 0 lajur 3, dan semak kedua-dua `[0][3]` dan `[3][0]`. Petak seperti (2, 2) lulus walaupun terbalik.
</details>

**4. Betulkan.** `fn purata(data: [f64; 5]) -> f64` ditolak apabila dipanggil dengan 4 bacaan.

<details><summary>Jawapan</summary>

`fn purata(data: &[f64]) -> Option<f64>`. Slice menerima semua panjang, termasuk 0, jadi `Option` diperlukan: 0 item bermaksud bahagi dengan 0 (`NaN`).
</details>

**5. Terangkan.** Kenapa `[T; N]` tidak perlu menyimpan panjangnya, sedangkan `Vec<T>` perlu?

<details><summary>Jawapan</summary>

`N` ada dalam jenis, jadi setiap kod yang menyentuh array itu sudah mengetahuinya semasa compile. Panjang `Vec` berubah semasa berjalan, jadi ia mesti disimpan bersama data.
</details>

**6. Senario.** Rakan anda menulis `const DISKAUN: [u32; 12]` untuk setiap bulan, dan mendapat ralat "found one with a size of 11". Compiler mencadangkan `[u32; 11]`. Apa nasihat anda?

<details><summary>Jawapan</summary>

Jangan terima cadangan itu. Satu bulan tertinggal; cari yang mana. Jika diterima, setiap bulan selepas yang hilang mendapat diskaun yang salah, dan Disember panic.
</details>

---

# 📌 Intipati

- `[T; N]`: panjang ada dalam jenis. Compiler mengira untuk anda.
- Array yang berisi `Copy` disalin oleh `let`, argumen, dan `for` tanpa `&`. Untuk mengubah yang asal, `&mut`.
- Array duduk di dalam pemiliknya. Yang besar: `vec!`, bukan array tempatan atau `Box::new([…])`.
- Parameter baca sahaja: `&[T]`. Panjang yang penting: `const N: usize`.
- Grid ialah `[baris][lajur]`. Lalui baris terus, dan uji dengan grid yang bukan segi empat sama.
- Slice → array: `try_into`.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Teknik Array PHP → Rust](array_techniques.md) | **Seterusnya:** `array_map`, `usort`, array bersarang |
| [Vector](vector.md) | Susun, cari, `chunks`, dan panjang yang berubah |
| [Move vs Copy](move_vs_copy.md) | Bila nilai disalin, dan bila ia berpindah |
| [Destructuring](destructuring.md) | `let [a, b, c] = …` |
| [Generics](generics.md) | `T`, trait bound, dan lagi tentang `const N` |

---

# 📋 Rujukan Pantas: Array

| Mahu | Tulis |
|---|---|
| N salinan nilai `Copy` | `[0; 5]` |
| N item yang dikira | `std::array::from_fn(\|i\| …)` |
| ubah setiap item, panjang sama | `a.map(\|x\| …)` |
| isi semula semua | `a.fill(0)` |
| tukar dua item | `a.swap(i, j)` |
| ubah di tempatnya | `for x in &mut a { *x += 1; }` |
| pinjam sebagai slice | `&a`, `&a[1..3]` |
| `Vec` atau slice, seluruhnya → array | `v.try_into()`, `s.try_into()` |
| N yang pertama sebagai array | `s.first_chunk::<4>()` (`None` jika kurang) |
| array → `Vec` | `a.to_vec()`, `Vec::from(a)` |
| grid B×L | `[[0; L]; B]`, akses `g[b][l]` |
| rata-ratakan grid | `g.iter().flatten()`, `g.concat()` |
| pecahkan | `let [x, y] = a;` |

---

*Kotak telur tidak pernah bertanya berapa lubangnya.* 🦀
