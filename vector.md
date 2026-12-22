# 📦 Vec: Kedudukan Bukan Identiti

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Collections: Peta Besar](collection.md)
>
> 🎯 **Anda akan boleh:**
> - buang dan pindahkan item tanpa melangkau jirannya (`retain`, `drain`, `swap_remove`)
> - bezakan kedudukan daripada identiti, dan tahu bila perlu simpan `id`
> - akses item dengan selamat apabila nombor datang daripada pengguna
> - guna slice, `chunks`, `windows`, `sort` dan `binary_search`, serta faham `len` vs `capacity`
> - baca dan betulkan 5 ralat `Vec` yang paling biasa
>
> ➡️ **Seterusnya:** [Array](array.md) · 🔗 **Berkaitan:** [Array](array.md), [Closures & Iterators](closures_iterators.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `Vec<T>`: akses dan panic, tambah dan buang, `len` lawan `capacity`, susun, cari, `chunks` dan `windows`.
> Memilih antara `Vec` dan collection lain → [Collections](collection.md). `map`, `filter`, `collect` → [Closures & Iterators](closures_iterators.md). Slice sebagai pinjaman →
> [References & Lifetimes](references_lifetimes.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. Laluan fail dalam mesej ralat dipendekkan, dan beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Pesanan Batal yang Terlepas

Empat pesanan. B dan C dibatalkan. Buang yang batal:

```rust
fn main() {
    let mut pesanan = vec!["A", "B batal", "C batal", "D"];
    let mut i = 0;
    while i < pesanan.len() {
        if pesanan[i].ends_with("batal") {
            pesanan.remove(i);
        }
        i += 1;
    }
    println!("{pesanan:?}");
}
```

```text
["A", "C batal", "D"]
```

C terlepas. Tiada ralat, tiada amaran, tiada panic. Ikuti `i`:

```text
i = 1   [ A ][ B ✗ ][ C ✗ ][ D ]     B dibuang ...
        [ A ][ C ✗ ][ D ]            ... dan C berganjak ke kedudukan 1
i = 2   [ A ][ C ✗ ][ D ]            kita sudah melihat D. C tidak pernah disemak.
                      ▲
```

Ujian dengan **satu** pesanan batal akan lulus. Bug ini menunggu dua yang bersebelahan. (Ia bukan masalah Rust: `array_splice` dalam gelung `for` PHP memberi jawapan yang sama.)

Betulkan dengan menyatakan apa yang **kekal**, dan biarkan `Vec` menguruskan kedudukan:

```rust
fn main() {
    let mut pesanan = vec!["A", "B batal", "C batal", "D"];
    pesanan.retain(|p| !p.ends_with("batal"));
    println!("{pesanan:?}");
}
```

```text
["A", "D"]
```

(`|p| …` ialah *closure*: fungsi kecil tanpa nama. `retain` memanggilnya bagi setiap item, dan mengekalkan yang menjawab `true`.)

Compiler menolak `for p in &pesanan { pesanan.remove(…); }`, kerana ia nampak pinjaman. Ia **tidak** boleh menolak versi `while`, kerana `i` hanyalah nombor.

**Index ialah kedudukan, bukan identiti.** Seluruh bab ini berpusing pada ayat itu.

## 🤔 Fikir Dulu

1. `v[3]` pada `Vec` dengan 3 item: apa yang berlaku? Bagaimana pula `v.get(3)`?
2. Anda membuang item pertama daripada sejuta item. Berapa banyak yang bergerak?
3. `binary_search` pada senarai yang **tidak** tersusun: ralat, panic, atau jawapan yang salah?

<details>
<summary>💡 Petunjuk</summary>

1. Yang pertama panic; yang kedua `None`. [Bab 3](#bab-3-akses-kedudukan-yang-mungkin-tiada-).
2. Semua yang lain. [Bab 2](#bab-2-tambah-dan-buang-).
3. Jawapan yang salah, secara senyap. [Bab 7](#bab-7-susun-dan-cari-).
</details>

## 🗺️ Visual: Pemegang dan Blok

```text
   v  (stack, 24 bait pada 64-bit)         heap: satu blok bersambung
 ┌──────────────┐                          ┌────┬────┬────┬────┐
 │ ptr      ────┼─────────────────────────►│ 10 │ 20 │ 30 │    │
 │ len      = 3 │  berapa yang ada         └────┴────┴────┴────┘
 │ capacity = 4 │  berapa yang muat          0    1    2    (kosong)
 └──────────────┘
```

Item duduk sebelah-menyebelah, tanpa ruang di antaranya. Itulah kekuatannya (akses terus, mesra cache) dan harganya (membuang di tengah bermaksud menutup lubang).

## 🧾 Analogi: Barisan Kerusi

Kerusi dalam satu baris, tanpa kerusi kosong di tengah. Orang di hujung keluar: tiada siapa terganggu. Orang di tengah keluar: semua di sebelah kanannya berganjak satu.
"Orang di kerusi ke-5" kini orang lain. Jika anda mahu mencari **orang itu**, catat namanya, bukan nombor kerusinya.

---

## Peta Pembelajaran

```text
Bab 1  → Buat Vec
Bab 2  → Tambah dan buang
Bab 3  → Akses: kedudukan yang mungkin tiada
Bab 4  → Lalu setiap item
Bab 5  → Slice: pandang dalam Vec
Bab 6  → len vs capacity
Bab 7  → Susun dan cari
Bab 8  → Vec yang berisi struct
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Senarai Main
```

---

# BAB 1: Buat Vec 🏗️

```rust
fn main() {
    let mut a: Vec<i32> = Vec::new(); // kosong; jenis perlu diketahui
    a.push(10); //                       ... atau diteka daripada push pertama
    let b = vec![1, 2, 3]; //            terus dengan isi
    let c = vec![0; 5]; //               lima sifar: [nilai; bilangan]
    let d: Vec<i32> = (1..=4).collect(); // daripada julat
    println!("{a:?} {b:?} {c:?} {d:?}");
}
```

```text
[10] [1, 2, 3] [0, 0, 0, 0, 0] [1, 2, 3, 4]
```

Perhatikan `,` dan `;`. `vec![3, 5]` ialah dua item. `vec![3; 5]` ialah lima.

Setiap `Vec` memegang **satu** jenis. Untuk campuran, guna `enum`: [Struct & Enum](struct_enum.md).

---

# BAB 2: Tambah dan Buang ➕➖

```rust
fn main() {
    let mut v = vec!['a', 'b', 'c'];
    v.push('d'); // hujung
    v.insert(1, 'X'); // di kedudukan 1; yang lain berganjak ke kanan
    v.extend(['e', 'f']); // beberapa sekali gus
    println!("{v:?}");

    println!("{:?}", v.pop()); // hujung: Option, kerana mungkin kosong
    println!("{}", v.remove(1)); // kedudukan 1; yang lain berganjak ke kiri
    println!("{v:?}");

    let tengah: Vec<char> = v.drain(1..3).collect(); // keluarkan satu julat
    println!("{tengah:?} {v:?}");
}
```

```text
['a', 'X', 'b', 'c', 'd', 'e', 'f']
Some('f')
X
['a', 'b', 'c', 'd', 'e']
['b', 'c'] ['a', 'd', 'e']
```

`remove` dan `insert` **panic** jika kedudukan tiada (`insert` di `len`, iaitu hujung, dibenarkan). `pop` tidak pernah panic.

## remove lawan swap_remove

```text
remove(1)        [A][B][C][D][E]  →  [A][C][D][E]     susunan kekal, C D E bergerak
swap_remove(1)   [A][B][C][D][E]  →  [A][E][C][D]     hanya E bergerak, susunan rosak
```

Jika susunan tidak penting, `swap_remove` murah walaupun pada senarai yang besar.

## Yang Mana Satu?

| Mahu | Guna | Kos |
|---|---|---|
| hujung | `push`, `pop` | O(1) (`push`: *amortized*) |
| kedudukan tertentu, kekalkan susunan | `insert`, `remove` | O(n) |
| kedudukan tertentu, susunan tidak penting | `swap_remove` | O(1) |
| semua yang memenuhi syarat | `retain` | O(n), **sekali** sahaja |
| ... dan anda mahu yang dibuang | `extract_if(.., \|x\| …)` (Rust 1.87+) | O(n) |
| satu julat | `drain(a..b)` | O(n) |
| kekalkan n yang pertama | `truncate(n)` | mengikut bilangan yang dibuang |
| pindahkan semua daripada `Vec` lain | `a.append(&mut b)` | mengikut saiz `b` |

Kerap mengambil dari **depan**? Itu giliran: `VecDeque`. Ukurannya ada dalam [Collections](collection.md#bab-7-kos-teori-dan-ukuran-).

---

# BAB 3: Akses: Kedudukan yang Mungkin Tiada 🔍

```rust
fn main() {
    let mut v = vec![10, 20, 30];
    println!("{} {:?} {:?}", v[0], v.get(1), v.get(3));
    println!("{:?} {:?}", v.first(), v.last());

    if let Some(x) = v.get_mut(2) {
        *x += 5;
    }
    v[0] = 11;
    println!("{v:?}");
}
```

```text
10 Some(20) None
Some(10) Some(30)
[11, 20, 35]
```

`v[3]` di sini **panic**:

```text
index out of bounds: the len is 3 but the index is 3
```

- Kedudukan datang daripada **pengguna**, fail atau pengiraan? `get`.
- Kedudukan baru sahaja anda semak, atau dijamin oleh kod di sekelilingnya? `v[i]`. Panic di situ bermaksud bug anda, dan lebih baik diketahui.

## Dari Nombor Pengguna ke Index

Pengguna mengira dari 1. Index dari 0. Menolak satu daripada `usize` ada perangkapnya: apabila `nombor` ialah 0, `nombor - 1` **panic** dalam debug, dan menjadi `18446744073709551615` dalam release. Guna `checked_sub`:

```rust
fn ambil(v: &[&str], nombor: usize) -> Option<String> {
    let i = nombor.checked_sub(1)?; // 0 → None
    let isi = v.get(i)?; // melebihi hujung → None
    Some(isi.to_string())
}

fn main() {
    let v = vec!["A", "B", "C"];
    println!("{:?} {:?} {:?}", ambil(&v, 1), ambil(&v, 0), ambil(&v, 4));
}
```

```text
Some("A") None None
```

## 🧠 Brain Teaser

`let v: Vec<i32> = Vec::with_capacity(10);` Apa hasil `v[0]`?

<details>
<summary>👀 Jawapan</summary>

Panic: `the len is 0 but the index is 0`. *Capacity* ialah ruang yang ditempah, bukan item. Untuk sepuluh sifar, tulis `vec![0; 10]`.
</details>

---

# BAB 4: Lalu Setiap Item 🔄

```rust
fn main() {
    let mut harga = vec![100, 250, 90];

    for h in &harga {
        print!("{h} "); // pinjam: baca
    }
    for h in &mut harga {
        *h += 10; // pinjam: ubah di tempatnya
    }
    for (i, h) in harga.iter().enumerate() {
        print!("{}={h} ", i + 1); // kedudukan bersama nilai
    }
    println!();
    for h in harga {
        print!("{h} "); // AMBIL: harga tidak boleh digunakan lagi
    }
    println!();
}
```

```text
100 250 90 1=110 2=260 3=100 
110 260 100 
```

Tulis `&` melainkan anda memang mahu menghabiskan `Vec` itu. Dan `for i in 0..v.len()` jarang diperlukan: `enumerate` memberi kedudukan tanpa peluang tersilap had.

**Mengubah bilangan item semasa melaluinya** ialah bug dalam senario tadi. Dengan `for i in 0..v.len()`, had dikira **sekali**, jadi ia panic selepas senarai mengecil, kecuali jika hanya item **terakhir** yang dibuang.
Ujian dengan kes itu lulus. Dengan `while`, ia melangkau. Guna `retain`.

---

# BAB 5: Slice — Pandang Dalam Vec 🔭

`&v[1..4]` meminjam sebahagian `Vec` tanpa menyalin. Jenisnya `&[T]`, dan fungsi yang menerimanya boleh menerima `Vec`, array, atau sebahagian daripadanya:

```rust
fn purata(data: &[i32]) -> Option<i32> {
    if data.is_empty() {
        return None;
    }
    Some(data.iter().sum::<i32>() / data.len() as i32)
}

fn main() {
    let jualan = vec![10, 20, 30, 40, 50];
    println!("{:?} {:?} {:?}", purata(&jualan), purata(&jualan[..2]), purata(&[]));

    for minggu in jualan.chunks(2) {
        print!("{minggu:?} "); // kumpulan; yang terakhir mungkin tidak penuh
    }
    println!();
    for w in jualan.windows(2) {
        print!("{:+} ", w[1] - w[0]); // jiran yang bertindih
    }
    println!();

    let (awal, akhir) = jualan.split_at(3);
    println!("{awal:?} {akhir:?}");
}
```

```text
Some(30) Some(15) None
[10, 20] [30, 40] [50] 
+10 +10 +10 +10 
[10, 20, 30] [40, 50]
```

- Julat yang melebihi hujung **panic**, sama seperti index: `&v[1..9]`. `v.get(1..9)` memberi `None`.
- `chunks(0)` dan `windows(0)` juga panic.
- **Parameter baca sahaja: tulis `&[T]`, bukan `&Vec<T>`.**

Lagi tentang slice sebagai pinjaman: [References & Lifetimes](references_lifetimes.md).

---

# BAB 6: len vs capacity 📏

`len` ialah berapa yang **ada**. `capacity` ialah berapa yang **muat** sebelum `Vec` perlu berpindah ke blok yang lebih besar:

```rust
fn main() {
    let mut v: Vec<i32> = Vec::new();
    let mut lama = usize::MAX;
    for i in 0..100 {
        if v.capacity() != lama {
            lama = v.capacity();
            print!("{}→{lama} ", v.len());
        }
        v.push(i);
    }
    println!();
}
```

Contoh output (versi Rust ini; kadar pembesaran **tidak dijanjikan**):

```text
0→0 1→4 5→8 9→16 17→32 33→64 65→128
```

Seratus `push`, tetapi hanya enam kali meminta blok baru. Itulah maksud *amortized* O(1): kebanyakan `push` murah, sesekali satu mahal.

- **Tahu saiznya?** `Vec::with_capacity(n)` meminta sekali sahaja. Ia hanya menjimatkan masa; tanpanya, program tetap betul.
- `clear()` membuang item tetapi **mengekalkan** ruang. Bagus untuk `Vec` yang diisi semula dalam gelung.
- `shrink_to_fit()` memulangkan ruang yang berlebihan.

**Kaitan dengan ownership:** apabila `push` memindahkan blok, setiap rujukan lama ke dalamnya akan menunjuk ke tempat yang kosong. Itulah sebabnya compiler menolak `push` semasa `&v[0]` masih digunakan
(`E0502`): [Ownership](ownership.md).

---

# BAB 7: Susun dan Cari 🔢

```rust
use std::cmp::Reverse;

fn main() {
    let mut n = vec![5, 2, 8, 2];
    n.sort();
    println!("{n:?}");
    n.dedup(); // buang pendua yang BERSEBELAHAN; susun dahulu
    println!("{n:?}");

    let mut staf = vec![("Zul", 2), ("Siti", 1), ("Ali", 2), ("Mei", 1)];
    staf.sort_by_key(|s| s.1);
    println!("{staf:?}");
    staf.sort_by_key(|s| (Reverse(s.1), s.0)); // tahap menurun, kemudian nama
    println!("{staf:?}");
}
```

```text
[2, 2, 5, 8]
[2, 5, 8]
[("Siti", 1), ("Mei", 1), ("Zul", 2), ("Ali", 2)]
[("Ali", 2), ("Zul", 2), ("Mei", 1), ("Siti", 1)]
```

- `sort` mengubah `Vec` di tempatnya. Ia tidak memulangkan apa-apa ([Ralat 3](#ralat-3-menyimpan-hasil-sort)).
- `sort` **stabil**: Siti kekal sebelum Mei pada baris ketiga, kerana itulah susunan asalnya. `sort_unstable` selalunya lebih laju, tanpa janji itu.
- Kunci tuple menyusun mengikut yang pertama, kemudian yang kedua.
- **`f64`** tiada `Ord`, jadi `sort()` ditolak. Tulis `v.sort_by(f64::total_cmp)`. Elakkan `partial_cmp(…).unwrap()`: ia panic apabila ada `NaN`. Untuk wang, simpan sen.

## binary_search: Laju, dengan Syarat

Pada senarai yang **tersusun**, `binary_search` membuang separuh calon setiap langkah:

```rust
fn main() {
    let mut had = vec![10, 20, 30];
    println!("{:?} {:?}", had.binary_search(&20), had.binary_search(&25));

    if let Err(tempat) = had.binary_search(&25) {
        had.insert(tempat, 25); // masuk tanpa merosakkan susunan
    }
    println!("{had:?}");

    let tidak_tersusun = vec![30, 10, 20];
    println!("{:?} {}", tidak_tersusun.binary_search(&30), tidak_tersusun.contains(&30));
}
```

```text
Ok(1) Err(2)
[10, 20, 25, 30]
Err(3) true
```

`Err(2)` bukan kegagalan: ia berkata "tiada, tetapi tempatnya di 2".

⚠️ Baris terakhir ialah perangkapnya. 30 **ada**, tetapi `binary_search` kata tiada, tanpa sebarang amaran. Jika anda tidak pasti senarai itu tersusun, guna `contains`. Dan jika ada pendua, ia boleh
memulangkan mana-mana satu daripadanya.

---

# BAB 8: Vec yang Berisi struct 🧍

```rust
#[derive(Debug)]
struct Pekerja {
    id: u32,
    nama: String,
    gaji_sen: i64,
}

fn main() {
    let mut staf = vec![
        Pekerja { id: 7, nama: "Siti".to_string(), gaji_sen: 380_000 },
        Pekerja { id: 9, nama: "Ali".to_string(), gaji_sen: 450_000 },
    ];
    let kedudukan = 0; // "Siti", buat masa ini
    let id = 7; //        Siti, sentiasa

    staf.sort_by(|a, b| a.nama.cmp(&b.nama));
    println!("ikut kedudukan: {}", staf[kedudukan].nama);

    if let Some(p) = staf.iter_mut().find(|p| p.id == id) {
        p.gaji_sen += 10_000;
        println!("ikut id: {p:?}");
    }
}
```

```text
ikut kedudukan: Ali
ikut id: Pekerja { id: 7, nama: "Siti", gaji_sen: 390000 }
```

`sort`, `insert`, `remove` dan `retain` semuanya boleh menjadikan index yang disimpan **salah**, tanpa satu ralat pun. Peraturannya:

- Index yang digunakan **serta-merta**: selamat.
- Index yang **disimpan** (dalam medan, dalam sesi, dalam URL): simpan `id`.

Mencari ikut `id` melihat setiap item. Untuk senarai yang besar dan carian yang kerap, guna [HashMap](hashmap.md).

**Mengeluarkan satu item?** `let p = staf[0];` ditolak (`E0507`): anda tidak boleh meninggalkan lubang. Guna `remove`, `swap_remove`, atau pinjam `&staf[0]`. Lihat [Move vs Copy](move_vs_copy.md).

---
# 🔬 Di Bawah Tabir

1. **`v[i]` ialah satu pengiraan:** alamat mula + `i` × saiz item. Itu sebabnya ia O(1), dan sebabnya semua item mesti jenis yang sama.
2. **Setiap `v[i]` disemak semasa berjalan.** Compiler selalunya boleh membuang semakan itu apabila ia dapat membuktikan had. `for x in &v` tidak memerlukannya sejak awal.
3. **`Vec::new()` tidak meminta ingatan.** Blok pertama hanya diminta pada `push` pertama.
4. **`&Vec<T>` menjadi `&[T]` secara automatik** (*deref coercion*). Kebanyakan kaedah dalam bab ini, seperti `sort`, `chunks` dan `binary_search`, sebenarnya milik slice, jadi array memilikinya juga.
5. **`Vec` membersihkan isinya.** Apabila ia keluar dari skop, setiap item dibersihkan, kemudian bloknya. Lihat [Drop](drop_lifecycle.md).

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: index yang bukan `usize`

```rust,compile_fail,E0277
fn main() {
    let baris = vec!["A", "B", "C"];
    let pilihan: i32 = 1;
    println!("{}", baris[pilihan]);
}
```

```text
error[E0277]: the type `[&str]` cannot be indexed by `i32`
  4 |     println!("{}", baris[pilihan]);
    |                          ^^^^^^^ slice indices are of type `usize` or ranges of `usize`
```

**Kenapa:** kedudukan tidak boleh negatif. **Betulkan:** jadikan `pilihan` satu `usize` dari awal. Jika ia mesti `i32`, guna `usize::try_from(pilihan)` dan kendalikan `Err`. Jangan `pilihan as usize`: `-1`
menjadi `18446744073709551615` secara senyap.

## Ralat 2: `contains` tanpa `&`

```rust,compile_fail,E0308
fn main() {
    let nombor = vec![10, 20, 30];
    println!("{}", nombor.contains(20));
}
```

```text
error[E0308]: mismatched types
help: consider borrowing here
     |
   3 |     println!("{}", nombor.contains(&20));
     |                                    +
```

**Kenapa:** `contains` dan `binary_search` hanya mahu **melihat** nilai itu. Cadangan compiler tepat.

## Ralat 3: menyimpan hasil `sort`

```rust,compile_fail,E0277
fn main() {
    let mut markah = vec![3, 1, 2];
    let tersusun = markah.sort();
    for m in tersusun {
        println!("{m}");
    }
}
```

```text
error[E0277]: `()` is not an iterator
  |
4 |     for m in tersusun {
  |              ^^^^^^^^ `()` is not an iterator
```

**Kenapa:** `sort` mengubah `markah` sendiri dan memulangkan `()`, iaitu "tiada apa-apa". Mesej itu menunjuk ke baris 4, tetapi silapnya di baris 3. **Betulkan:** `markah.sort();`, kemudian guna `markah`.
Mahu mengekalkan yang asal? `let mut tersusun = markah.clone(); tersusun.sort();`.

## Ralat 4: dua `&mut` ke dalam `Vec` yang sama

```rust,compile_fail,E0499
fn main() {
    let mut baki = vec![100, 50];
    let dari = &mut baki[0];
    let ke = &mut baki[1];
    *dari -= 30;
    *ke += 30;
    println!("{baki:?}");
}
```

```text
error[E0499]: cannot borrow `baki` as mutable more than once at a time
  = help: use `.split_at_mut(position)` to obtain two mutable non-overlapping sub-slices
```

**Kenapa:** compiler tidak membandingkan `0` dengan `1`; ia nampak dua pinjaman ke atas `baki`. **Betulkan:** cadangan itu betul, tetapi di sini ada yang lebih mudah. Jangan simpan pinjamannya:

```rust
fn main() {
    let mut baki = vec![100, 50];
    baki[0] -= 30;
    baki[1] += 30;
    println!("{baki:?}");
}
```

```text
[70, 80]
```

Untuk menukar dua item, guna `v.swap(i, j)`. Jika kedua-dua pinjaman memang diperlukan serentak: `v.get_disjoint_mut([i, j])` (Rust 1.86+).

## Ralat 5: `sort_by_key` dengan `String`

```rust,compile_fail
struct Pekerja {
    nama: String,
}

fn main() {
    let mut staf = vec![Pekerja { nama: String::from("Siti") }, Pekerja { nama: String::from("Ali") }];
    staf.sort_by_key(|p| &p.nama);
    println!("{}", staf[0].nama);
}
```

```text
error: lifetime may not live long enough
7 |     staf.sort_by_key(|p| &p.nama);
  |                       -- ^^^^^^^ returning this value requires that `'1` must outlive `'2`
```

**Kenapa:** kunci yang dipulangkan tidak boleh meminjam daripada item yang sedang dialihkan. Mesejnya mengelirukan; anda tidak perlu memahami lifetime untuk membetulkannya. **Betulkan:**
`staf.sort_by(|a, b| a.nama.cmp(&b.nama));`. (`sort_by_key(|p| p.nama.clone())` juga compile, tetapi menyalin teks berulang kali.)

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …saya datang daripada PHP: di mana `unset($a[1])`? | `unset` meninggalkan lubang (kunci 0 dan 2). `remove(1)` menutupnya. Yang terdekat dengan lubang ialah `Vec<Option<T>>`. |
| …saya mahu index negatif, seperti `v[-1]`? | `v.last()`. Yang kedua dari hujung: `v.iter().nth_back(1)`. Kedua-duanya `Option`. |
| …saya mahu buang pendua tanpa menyusun? | `HashSet` bersama `retain`: [Collections](collection.md#bab-9-bertukar-collection-). |
| …saya perlukan grid (baris dan lajur)? | `Vec<Vec<T>>`, atau satu `Vec` dengan `baris * lebar + lajur`. Lihat [Array](array.md). |
| …`Vec` saya kekal besar selepas `clear()`? | Ruangnya disimpan untuk digunakan semula. `shrink_to_fit()`, atau ganti dengan `Vec::new()`. |
| …program saya kata "index out of bounds" di production? | Kedudukan itu datang dari mana? Selalunya index yang disimpan sebelum senarai berubah. |

---

# 🏗️ Makmal: Senarai Main

Pemain muzik dengan satu senarai lagu, dan satu lagu yang sedang dimainkan. Pengguna boleh membuang dan memindahkan lagu **semasa** satu lagu dimainkan. Di situlah masalahnya bermula.

## Kod Permulaan

`cargo new pemain`, kemudian ganti `src/main.rs`. Ia compile tanpa amaran:

```rust
#[derive(Debug, PartialEq)]
struct Lagu {
    id: u32,
    tajuk: String,
    artis: String,
}

#[derive(Default)]
struct SenaraiMain {
    lagu: Vec<Lagu>,
    semasa: usize, // kedudukan lagu yang sedang dimainkan
    id_akhir: u32,
}

impl SenaraiMain {
    fn tambah(&mut self, tajuk: &str, artis: &str) {
        self.id_akhir += 1;
        self.lagu.push(Lagu { id: self.id_akhir, tajuk: tajuk.to_string(), artis: artis.to_string() });
    }

    /// Nombor yang dilihat pengguna (dari 1) menjadi index (dari 0).
    fn index(&self, nombor: usize) -> Result<usize, String> {
        Ok(nombor - 1)
    }

    fn pilih(&mut self, nombor: usize) -> Result<(), String> {
        self.semasa = self.index(nombor)?;
        Ok(())
    }

    fn sedang_main(&self) -> Option<&str> {
        let lagu = self.lagu.get(self.semasa)?;
        Some(&lagu.tajuk)
    }

    /// Buang satu lagu, dan pulangkan tajuknya.
    fn buang(&mut self, nombor: usize) -> Result<String, String> {
        let i = self.index(nombor)?;
        Ok(self.lagu.remove(i).tajuk)
    }

    /// Buang semua lagu seorang artis, dan pulangkan bilangannya.
    fn buang_artis(&mut self, artis: &str) -> usize {
        let mut bilangan = 0;
        let mut i = 0;
        while i < self.lagu.len() {
            if self.lagu[i].artis == artis {
                self.lagu.remove(i);
                bilangan += 1;
            }
            i += 1;
        }
        bilangan
    }

    /// Pindahkan satu lagu. Lagu lain mengekalkan susunan sesama mereka.
    fn pindah(&mut self, dari: usize, ke: usize) -> Result<(), String> {
        let (d, k) = (self.index(dari)?, self.index(ke)?);
        self.lagu.swap(d, k);
        Ok(())
    }

    /// Satu halaman senarai. Halaman yang tiada: kosong.
    fn halaman(&self, nombor: usize, saiz: usize) -> &[Lagu] {
        let mula = (nombor - 1) * saiz;
        &self.lagu[mula..mula + saiz]
    }
}

fn tajuk(lagu: &[Lagu]) -> Vec<&str> {
    lagu.iter().map(|l| l.tajuk.as_str()).collect()
}

fn main() -> Result<(), String> {
    let mut s = SenaraiMain::default();
    for (t, a) in [("Rindu", "Sani"), ("Hujan", "Mira"), ("Pulang", "Mira"), ("Senja", "Sani"), ("Fajar", "Lela")] {
        s.tambah(t, a);
    }
    s.pilih(4)?;
    println!("main: {:?}", s.sedang_main());

    println!("buang: {}", s.buang(1)?);
    println!("main: {:?}", s.sedang_main());

    s.pindah(4, 1)?;
    println!("senarai: {:?}", tajuk(&s.lagu));
    println!("main: {:?}", s.sedang_main());

    println!("buang Mira: {}", s.buang_artis("Mira"));
    println!("senarai: {:?}", tajuk(&s.lagu));
    println!("halaman 2: {:?}", tajuk(s.halaman(2, 1)));
    println!("halaman 3: {:?}", tajuk(s.halaman(3, 1)));

    if let Err(sebab) = s.buang(9) {
        println!("ditolak: {sebab}");
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Lagu A, B, C ... ; huruf kecil dalam `artis` ialah artisnya.
    fn senarai(artis: &str) -> SenaraiMain {
        let mut s = SenaraiMain::default();
        for (i, a) in artis.chars().enumerate() {
            s.tambah(["A", "B", "C", "D", "E"][i], &a.to_string());
        }
        s
    }

    #[test]
    fn pilih_dan_main() {
        let mut s = senarai("xxx");
        s.pilih(2).unwrap();
        assert_eq!(s.sedang_main(), Some("B"));
    }

    #[test]
    fn buang_lagu_selepas_yang_dimainkan() {
        let mut s = senarai("xxx");
        s.pilih(1).unwrap();
        assert_eq!(s.buang(3), Ok("C".to_string()));
        assert_eq!(s.sedang_main(), Some("A"));
    }

    #[test]
    fn halaman_penuh() {
        assert_eq!(tajuk(senarai("xxxxx").halaman(2, 2)), ["C", "D"]);
    }

    #[test]
    fn buang_lagu_sebelum_yang_dimainkan() {
        let mut s = senarai("xxx");
        s.pilih(2).unwrap();
        s.buang(1).unwrap();
        assert_eq!(s.sedang_main(), Some("B"));
    }

    #[test]
    fn nombor_yang_tiada_ditolak() {
        let mut s = senarai("xxx");
        assert_eq!(s.buang(0), Err("tiada lagu nombor 0".to_string()));
        assert_eq!(s.buang(4), Err("tiada lagu nombor 4".to_string()));
        assert_eq!(s.lagu.len(), 3);
    }

    #[test]
    fn buang_artis_yang_bersebelahan() {
        let mut s = senarai("xyyx");
        assert_eq!(s.buang_artis("y"), 2);
        assert_eq!(tajuk(&s.lagu), ["A", "D"]);
    }

    #[test]
    fn pindah_mengekalkan_susunan() {
        let mut s = senarai("xxxx");
        s.pilih(2).unwrap();
        s.pindah(4, 1).unwrap();
        assert_eq!(tajuk(&s.lagu), ["D", "A", "B", "C"]);
        assert_eq!(s.sedang_main(), Some("B"));
    }

    #[test]
    fn halaman_akhir_dan_yang_tiada() {
        let s = senarai("xxxxx");
        assert_eq!(tajuk(s.halaman(3, 2)), ["E"]);
        assert!(s.halaman(4, 2).is_empty());
        assert!(s.halaman(0, 2).is_empty());
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal. `cargo run` menukar lagu yang sedang dimainkan apabila lagu **lain** dibuang, dan berakhir dengan panic.

## Tugasan

1. **`index`**: tolak 0 dan nombor yang melebihi senarai, dengan `Err("tiada lagu nombor …")`.
2. **`semasa`** menyimpan kedudukan. Tukar supaya ia menyimpan **lagu yang mana**: `Option<u32>`, iaitu `id`. Kemas kini `pilih` dan `sedang_main`. `buang` tidak perlu disentuh. Kenapa?
3. **`buang_artis`**: bug daripada senario.
4. **`pindah`**: `swap` menukar dua lagu, bukan memindahkan satu.
5. **`halaman`**: halaman terakhir mungkin tidak penuh.

**Output yang dijangka:**

```text
main: Some("Senja")
buang: Rindu
main: Some("Senja")
senarai: ["Fajar", "Hujan", "Pulang", "Senja"]
main: Some("Senja")
buang Mira: 2
senarai: ["Fajar", "Senja"]
halaman 2: ["Senja"]
halaman 3: []
ditolak: tiada lagu nombor 9
```

<details>
<summary>💡 Petunjuk 1 — index</summary>

`match nombor.checked_sub(1)`. Cabang `Some(i) if i < self.lagu.len() => Ok(i)`; selebihnya `Err`.
</details>

<details>
<summary>💡 Petunjuk 2 — semasa</summary>

Dalam `pilih`: `self.semasa = Some(self.lagu[i].id);`. Dalam `sedang_main`: `self.lagu.iter().find(|l| l.id == id)?`, dengan `id` daripada `self.semasa?`.
</details>

<details>
<summary>💡 Petunjuk 3 — buang_artis</summary>

Simpan `self.lagu.len()` sebelum `retain`. Bezanya selepas itu ialah bilangan yang dibuang.
</details>

<details>
<summary>💡 Petunjuk 4 — pindah</summary>

`remove(d)` memulangkan lagu itu. `insert(k, …)` meletakkannya semula. Semak **kedua-dua** nombor sebelum mengeluarkan apa-apa; `index` sudah melakukannya.
</details>

<details>
<summary>💡 Petunjuk 5 — halaman</summary>

`chunks(saiz)` memberi setiap halaman, termasuk yang tidak penuh. `.nth(i)` mengambil yang ke-`i` sebagai `Option`, dan `.unwrap_or(&[])` memberi slice kosong.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Medan: `semasa: Option<u32>, // id lagu yang sedang dimainkan`. `tambah` dan `buang` tidak berubah. Yang lain:

```rust,ignore
    /// Nombor yang dilihat pengguna (dari 1) menjadi index (dari 0).
    fn index(&self, nombor: usize) -> Result<usize, String> {
        match nombor.checked_sub(1) {
            Some(i) if i < self.lagu.len() => Ok(i),
            _ => Err(format!("tiada lagu nombor {nombor}")),
        }
    }

    fn pilih(&mut self, nombor: usize) -> Result<(), String> {
        let i = self.index(nombor)?;
        self.semasa = Some(self.lagu[i].id);
        Ok(())
    }

    fn sedang_main(&self) -> Option<&str> {
        let id = self.semasa?;
        let lagu = self.lagu.iter().find(|l| l.id == id)?;
        Some(&lagu.tajuk)
    }

    /// Buang semua lagu seorang artis, dan pulangkan bilangannya.
    fn buang_artis(&mut self, artis: &str) -> usize {
        let asal = self.lagu.len();
        self.lagu.retain(|l| l.artis != artis);
        asal - self.lagu.len()
    }

    /// Pindahkan satu lagu. Lagu lain mengekalkan susunan sesama mereka.
    fn pindah(&mut self, dari: usize, ke: usize) -> Result<(), String> {
        let (d, k) = (self.index(dari)?, self.index(ke)?);
        let lagu = self.lagu.remove(d);
        self.lagu.insert(k, lagu);
        Ok(())
    }

    /// Satu halaman senarai. Halaman yang tiada: kosong.
    fn halaman(&self, nombor: usize, saiz: usize) -> &[Lagu] {
        match nombor.checked_sub(1) {
            Some(i) => self.lagu.chunks(saiz).nth(i).unwrap_or(&[]),
            None => &[],
        }
    }
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- Satu perubahan jenis (`usize` → `Option<u32>`) menjadikan lagu semasa betul selepas `buang`, `pindah` **dan** `buang_artis`, serentak. Alternatifnya ialah melaraskan `semasa` dalam setiap kaedah, dan mengingatinya selama-lamanya.
- `self.lagu[i]` dalam `pilih` selamat: `index` baru sahaja menyemaknya, dan tiada apa yang berubah di antaranya.
- `halaman` masih panic jika `saiz` ialah 0. Itu kesilapan pengaturcara, bukan pengguna. Setuju? Lihat Cabaran 2.
</details>

## 🏆 Cabaran

1. Pengguna membuang lagu yang **sedang** dimainkan. Sekarang `sedang_main` memberi `None`. Patutkah lagu seterusnya dimainkan? Putuskan, dan tulis ujiannya.
2. Jika `saiz` datang daripada URL (`?saiz=0`), panic tidak boleh diterima. Tukar tandatangan `halaman` supaya ia mustahil. (Petunjuk: `NonZeroUsize`, atau `Result`.)
3. Tambah `susun_ikut_tajuk`. Adakah lagu semasa bertahan? Kenapa?
4. Tulis `gabung_bersebelahan`: `[1, 1, 2, 3, 3, 3]` → `[(1, 2), (2, 1), (3, 3)]`. `last_mut()` membantu.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Satu keputusan yang munasabah: ya, lagu seterusnya dimainkan, seperti kebanyakan pemain muzik. Jika lagu yang dibuang ialah yang terakhir, tiada apa-apa dimainkan. `buang_artis` juga boleh membuang lagu semasa, jadi letakkan peraturan itu di satu tempat:

```rust,ignore
    /// Lagu semasa jika ia kekal; jika tidak, lagu pertama selepasnya yang kekal.
    fn semasa_selepas_buang(&self, dibuang: impl Fn(&Lagu) -> bool) -> Option<u32> {
        self.lagu.iter().skip_while(|l| Some(l.id) != self.semasa).find(|l| !dibuang(l)).map(|l| l.id)
    }

    fn buang(&mut self, nombor: usize) -> Result<String, String> {
        let i = self.index(nombor)?;
        let id = self.lagu[i].id;
        self.semasa = self.semasa_selepas_buang(|l| l.id == id);
        Ok(self.lagu.remove(i).tajuk)
    }

    fn buang_artis(&mut self, artis: &str) -> usize {
        self.semasa = self.semasa_selepas_buang(|l| l.artis == artis);
        let asal = self.lagu.len();
        self.lagu.retain(|l| l.artis != artis);
        asal - self.lagu.len()
    }
```

```rust,ignore
    #[test]
    fn buang_lagu_semasa_main_yang_seterusnya() {
        let mut s = senarai("xyyx");
        s.pilih(2).unwrap();
        s.buang(2).unwrap();
        assert_eq!(s.sedang_main(), Some("C"));
        s.buang_artis("y");
        assert_eq!(s.sedang_main(), Some("D"));
        s.buang(2).unwrap(); // lagu terakhir
        assert_eq!(s.sedang_main(), None);
    }
```

Lagu seterusnya mesti dicari **sebelum** lagu itu dibuang. Selepas dibuang, kedudukannya sudah hilang.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
use std::num::NonZeroUsize;
```

```rust,ignore
    fn halaman(&self, nombor: usize, saiz: NonZeroUsize) -> &[Lagu] {
        match nombor.checked_sub(1) {
            Some(i) => self.lagu.chunks(saiz.get()).nth(i).unwrap_or(&[]),
            None => &[],
        }
    }
```

Sekarang `halaman(1, 0)` tidak compile. Teks daripada URL menjadi `NonZeroUsize` di satu tempat sahaja, dan di situlah pengguna menerima mesejnya:

```rust,ignore
let saiz: NonZeroUsize = teks.parse().map_err(|_| format!("saiz tidak sah: {teks}"))?;
```

`"0".parse::<NonZeroUsize>()` memberi `Err`, sama seperti `"abc"`. Dengan `Result` sebagai jenis pulangan `halaman`, setiap pemanggil pula mesti mengendalikan ralat itu, termasuk yang menulis `saiz` dalam kodnya sendiri.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
    fn susun_ikut_tajuk(&mut self) {
        self.lagu.sort_by(|a, b| a.tajuk.cmp(&b.tajuk));
    }
```

Ya, ia bertahan, tanpa satu baris tambahan. `semasa` menyimpan `id`, dan susunan tidak mengubah `id`. Dengan `semasa: usize` dalam kod permulaan, lagu yang dimainkan akan bertukar sebaik sahaja senarai disusun.

`sort_by_key(|l| &l.tajuk)` nampak lebih pendek, tetapi tidak compile: kunci itu meminjam daripada item yang sedang disusun.

</details>

<details><summary>Jawapan 4</summary>

```rust
fn gabung_bersebelahan<T: PartialEq + Copy>(v: &[T]) -> Vec<(T, usize)> {
    let mut hasil: Vec<(T, usize)> = Vec::new();
    for &x in v {
        match hasil.last_mut() {
            Some((nilai, bilangan)) if *nilai == x => *bilangan += 1,
            _ => hasil.push((x, 1)),
        }
    }
    hasil
}

fn main() {
    assert_eq!(gabung_bersebelahan(&[1, 1, 2, 3, 3, 3]), [(1, 2), (2, 1), (3, 3)]);
    assert_eq!(gabung_bersebelahan(&[1, 2, 1]), [(1, 1), (2, 1), (1, 1)]); // tidak bersebelahan
    assert_eq!(gabung_bersebelahan::<i32>(&[]), []);
}
```

Hanya item **terakhir** dalam `hasil` yang mungkin sama dengan `x`, jadi `last_mut` mencukupi. Senarai kosong tidak perlu kes khas: `last_mut` memberi `None`, dan cabang `_` menolak item pertama.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Kedudukan item datang daripada URL. Yang mana patut digunakan?

- A) `v[i]`  B) `v.get(i)`  C) `v.remove(i)`  D) `v.first()`

<details><summary>Jawapan</summary>

**B.** Input luar mungkin melebihi hujung. `get` memberi `None`; `v[i]` dan `remove(i)` panic.
</details>

**2. Ramal output.**

```rust
fn main() {
    let mut v = vec![1, 1, 2, 1];
    v.dedup();
    v.push(9);
    v.swap_remove(0);
    println!("{v:?} {}", v.len());
}
```

<details><summary>Jawapan</summary>

`[9, 2, 1] 3`. `dedup` hanya membuang pendua yang bersebelahan: `[1, 2, 1]`. Selepas `push`: `[1, 2, 1, 9]`. `swap_remove(0)` meletakkan 9 di tempat yang pertama.
</details>

**3. Cari bug.** Carian ini kadang-kadang kata "tiada" untuk pengguna yang wujud: `if nama.binary_search(&"Ali").is_ok() { … }`

<details><summary>Jawapan</summary>

`nama` mungkin tidak tersusun, contohnya selepas `push`. `binary_search` tidak menyemaknya. Susun dahulu, sisip di tempat yang diberi `Err(i)`, atau guna `contains`.
</details>

**4. Betulkan.** `for i in 0..v.len() { if v[i] == 0 { v.remove(i); } }` panic pada `[1, 0, 2]`, tetapi tidak pada `[1, 0]`. Kenapa?

<details><summary>Jawapan</summary>

`v.retain(|x| *x != 0);`. Had `0..v.len()` dikira sekali sahaja, sebelum `Vec` mengecil, jadi pusingan terakhir melihat kedudukan yang sudah tiada. Pada `[1, 0]`, item yang dibuang ialah pusingan terakhir itu sendiri. Ia juga melangkau sifar yang bersebelahan.
</details>

**5. Terangkan.** Kenapa `push` O(1) *amortized*, bukan O(1) sahaja?

<details><summary>Jawapan</summary>

Kebanyakan `push` menulis satu item. Apabila ruang penuh, ia meminta blok yang lebih besar dan memindahkan semuanya. Kerana blok itu membesar berganda-ganda, kos yang mahal itu semakin jarang, dan
puratanya kekal.
</details>

**6. Senario.** Laman web menghantar `buang?kedudukan=3`. Dua orang membuka halaman yang sama dan menekan "buang" serentak. Apa yang berlaku?

<details><summary>Jawapan</summary>

Permintaan pertama membuang item ke-3. Yang kedua membuang item **lain**, yang kini berada di kedudukan 3. Hantar `id`, bukan kedudukan. Permintaan kedua kemudian boleh dijawab "sudah tiada".
</details>

---

# 📌 Intipati

- **Index ialah kedudukan, bukan identiti.** Jangan menyimpannya; simpan `id`.
- Buang mengikut syarat dengan `retain`, bukan `remove` dalam gelung.
- Input luar: `get`. Nombor pengguna dari 1: `checked_sub(1)`.
- `remove` mengekalkan susunan dan mengalihkan yang lain. `swap_remove` sebaliknya.
- `sort` mengubah di tempatnya dan memulangkan `()`.
- `binary_search` pada senarai yang tidak tersusun memberi jawapan yang salah, senyap.
- `capacity` ialah ruang, bukan item.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Array](array.md) | **Seterusnya:** saiz tetap, dan grid |
| [Collections](collection.md) | `Vec`, atau sesuatu yang lain? |
| [Closures & Iterators](closures_iterators.md) | `map`, `filter`, `collect`, `sum` |
| [HashMap](hashmap.md) | Cari ikut `id` tanpa melihat setiap item |
| [Teknik Array PHP → Rust](array_techniques.md) | `array_map`, `usort` dan rakan-rakannya |
| [Move vs Copy](move_vs_copy.md) | Mengeluarkan item daripada `Vec` |

---

# 📋 Rujukan Pantas: Vec

| Mahu | Tulis | Jika tiada |
|---|---|---|
| item ke-i | `v.get(i)`, `v[i]` | `None`, **panic** |
| pertama, terakhir | `v.first()`, `v.last()` | `None` |
| ambil yang terakhir | `v.pop()` | `None` |
| ambil yang ke-i | `v.remove(i)`, `v.swap_remove(i)` | **panic** |
| ada atau tidak | `v.contains(&x)` (melihat setiap item; carian berulang dalam senarai besar: [HashSet](hashsets.md)) | `false` |
| di mana | `v.iter().position(\|a\| *a == x)` | `None` |
| sebahagian | `v.get(a..b)`, `&v[a..b]` | `None`, **panic** |
| setiap n item | `v.chunks(n)` | yang terakhir pendek |
| jiran bertindih | `v.windows(n)` | tiada satu pun |
| susun menurun | `v.sort_by_key(\|x\| Reverse(*x))` | |
| terbalikkan, putar | `v.reverse()`, `v.rotate_left(n)` | `n` melebihi `len`: **panic** |
| bahagi kepada dua `Vec` | `v.into_iter().partition(\|x\| …)` | dua-dua kosong |
| gabung teks | `v.join(", ")` | teks kosong |

---

*Kerusi nombor tiga sentiasa ada. Orangnya yang bertukar.* 🦀
