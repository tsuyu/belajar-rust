# 🏔️ BinaryHeap: Siapa Seterusnya?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [HashMap](hashmap.md), [Derive](derive_guide.md)
>
> 🎯 **Anda akan boleh:**
> - guna `BinaryHeap` untuk soalan "siapa seterusnya?", dan `Reverse` untuk yang terkecil dahulu
> - beri keutamaan sendiri dengan tuple, supaya yang seri ikut giliran
> - tulis `Ord` dan `PartialOrd` yang sepakat, dan elak nasihat compiler yang membuat heap mengabaikan `Ord` anda
> - tukar atau batalkan keutamaan dengan melangkau entri basi
> - cari sepuluh teratas daripada sejuta, dan laluan terpendek
> - baca dan betulkan 5 ralat `BinaryHeap` yang biasa
>
> ➡️ **Seterusnya:** [Linked List](linkedlists.md) · 🔗 **Berkaitan:** [Queue](queue_operations.md), [Collections: Peta Besar](collection.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `BinaryHeap<T>`: giliran keutamaan, `Reverse`, Top-K, dan laluan terpendek (Dijkstra).
> Memilih collection → [Collections](collection.md). Giliran biasa, siapa dahulu dia dapat → [Queue](queue_operations.md). `Ord` secara umum → [Derive](derive_guide.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. Laluan fail dalam mesej ralat dibuang, dan beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Zara Memotong Barisan

Kaunter bantuan. Setiap orang mendapat tahap 1 hingga 5, dan 5 paling utama. Ali sampai dahulu, kemudian Mei, kemudian Zara:

```rust
use std::collections::BinaryHeap;

fn main() {
    let mut giliran = BinaryHeap::new();
    giliran.push((5, "Ali"));
    giliran.push((2, "Mei"));
    giliran.push((5, "Zara"));

    while let Some((tahap, nama)) = giliran.pop() {
        println!("{tahap} {nama}");
    }
}
```

```text
5 Zara
5 Ali
2 Mei
```

Mei terakhir, betul. Tetapi Zara dipanggil sebelum Ali, dan ia akan berlaku **setiap kali**. Bukan kerana Zara sampai dahulu, tetapi kerana huruf Z lebih besar daripada A.

`BinaryHeap` mengeluarkan yang **terbesar**. Apabila tahapnya sama, ia terus membandingkan bahagian tuple yang seterusnya: nama. Ia tidak tahu, dan tidak peduli, siapa yang sampai dahulu. Jika itu penting, **anda** mesti memberitahunya:

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn main() {
    let mut giliran = BinaryHeap::new();
    for (nombor, (tahap, nama)) in [(5, "Ali"), (2, "Mei"), (5, "Zara")].into_iter().enumerate() {
        giliran.push((tahap, Reverse(nombor), nama)); // tahap sama? nombor KECIL dahulu
    }

    while let Some((tahap, _, nama)) = giliran.pop() {
        println!("{tahap} {nama}");
    }
}
```

```text
5 Ali
5 Zara
2 Mei
```

Heap hanya menjawab satu soalan: **siapa seterusnya?** Seluruh bab ini tentang memberi maksud yang betul kepada "seterusnya".

## 🤔 Fikir Dulu

1. Anda mencetak heap dengan `{:?}`. Adakah isinya tersusun?
2. `enum Tahap { Kritikal, Biasa, Rendah }` dengan `derive(Ord)`. Yang mana paling besar?
3. Tiket di tengah heap dibatalkan. Bagaimana anda membuangnya?

<details>
<summary>💡 Petunjuk</summary>

1. Tidak. [Bab 1](#bab-1-yang-di-atas-sahaja-).
2. `Rendah`. [Bab 3](#enum-yang-terakhir-paling-besar).
3. Anda tidak membuangnya. [Bab 4](#bab-4-apabila-keutamaan-berubah-).
</details>

## 🗺️ Visual: Pokok di Dalam Vec

```text
              9                 peraturannya hanya satu:
            /   \               ibu ≥ anak
           5     8
          / \   /               5 dan 8? Tiada siapa menjanjikan apa-apa.
         3   1 2

Vec:  [ 9, 5, 8, 3, 1, 2 ]      anak kepada i:  2i + 1  dan  2i + 2
```

Yang terbesar mesti di atas. Selebihnya **separa** tersusun, dan itulah sebabnya ia murah: heap tidak membuat kerja yang anda tidak minta.

## 🧾 Analogi: Bilik Kecemasan

Jururawat tidak menyusun semua pesakit daripada yang paling teruk kepada yang paling ringan. Dia hanya perlu tahu siapa yang masuk **sekarang**. Apabila pesakit baru tiba, dia membandingkannya dengan beberapa orang sahaja.

---

## Peta Pembelajaran

```text
Bab 1  → Yang di atas sahaja
Bab 2  → Yang terkecil dahulu: Reverse
Bab 3  → Keutamaan anda sendiri
Bab 4  → Apabila keutamaan berubah
Bab 5  → Sepuluh terbaik daripada sejuta
Bab 6  → Laluan terpendek (Dijkstra)
Bab 7  → Bila heap berbaloi
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Meja Bantuan
```

---

# BAB 1: Yang di Atas Sahaja ⛰️

```rust
use std::collections::BinaryHeap;

fn main() {
    let mut h = BinaryHeap::from([5, 1, 8, 3]);
    h.push(9);

    println!("{:?} {}", h.peek(), h.len()); // lihat, tanpa mengambil
    println!("{:?} {}", h.pop(), h.len()); // ambil

    if let Some(mut atas) = h.peek_mut() {
        *atas = 2; // ubah yang teratas; ia turun ke tempatnya sendiri
    }
    println!("{:?}", h.peek());

    println!("{:?}", h.into_sorted_vec()); // menaik
}
```

```text
Some(9) 5
Some(9) 4
Some(5)
[1, 2, 3, 5]
```

| | Tersusun? |
|---|---|
| `pop()` berulang kali | ya, terbesar dahulu |
| `into_sorted_vec()` | ya, **menaik**; memakan heap itu |
| `for x in &h`, `{:?}`, `into_vec()` | **tidak** |

⚠️ Baris terakhir ialah perangkapnya. Dengan data ujian yang kecil, `{:?}` sering **kelihatan** tersusun, dan yang pertama memang betul. Jangan percaya yang kedua dan seterusnya.

---

# BAB 2: Yang Terkecil Dahulu 🔽

Tarikh akhir yang paling hampir, harga yang paling murah, jarak yang paling dekat: semuanya mahukan yang **terkecil**. `Reverse` membalikkan perbandingan:

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn main() {
    // (hari lagi, kerja)
    let mut akhir = BinaryHeap::new();
    akhir.push(Reverse((14, "Laporan tahunan")));
    akhir.push(Reverse((2, "Bayar bil")));
    akhir.push(Reverse((7, "Mesyuarat")));

    while let Some(Reverse((hari, kerja))) = akhir.pop() {
        println!("{hari} hari lagi: {kerja}");
    }
}
```

```text
2 hari lagi: Bayar bil
7 hari lagi: Mesyuarat
14 hari lagi: Laporan tahunan
```

`Reverse` ialah struct dengan satu medan. Buka dengan corak `Reverse(x)`, atau dengan `.0`.

Anda mungkin jumpa helah lama: simpan `-x`. Ia hanya untuk nombor, `-i32::MIN` tidak muat dalam `i32`, dan orang yang membaca kod itu perlu ingat untuk membalikkannya semula. `Reverse` menyatakan niatnya.

⚠️ `into_sorted_vec()` pada `Reverse` menaik mengikut `Reverse`, iaitu nombornya **menurun**.

---

# BAB 3: Keutamaan Anda Sendiri 🎚️

**Mula dengan tuple.** Ia dibandingkan dari kiri ke kanan, dan `Reverse` boleh diletakkan pada mana-mana bahagian:

```text
(tahap, Reverse(nombor), nama)
   │         │             └─ jarang sampai ke sini: nombor tidak pernah sama
   │         └─ tahap sama: yang sampai dahulu
   └─ yang tertinggi dahulu
```

Selagi tiada pemecah seri, heap **tidak** menjanjikan apa-apa tentang susunan item yang sama. Lima kerja dengan tahap yang sama, dimasukkan sebagai 1, 2, 3, 4, 5 dan dibandingkan mengikut tahap sahaja, keluar pada PC ini sebagai 1, 3, 5, 2, 4. Itu bukan "siapa dahulu dia dapat". Tambah nombor giliran.

## Enum: Yang Terakhir Paling Besar

```rust
use std::collections::BinaryHeap;

#[derive(Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Tahap {
    Rendah,
    Biasa,
    Kritikal, // paling bawah = paling besar
}

fn main() {
    let mut h = BinaryHeap::from([Tahap::Biasa, Tahap::Kritikal, Tahap::Rendah]);
    println!("{:?}", h.pop());
}
```

```text
Some(Kritikal)
```

Manusia biasanya menulis yang paling penting **dahulu**. Dengan `derive(Ord)`, itu menjadikannya yang paling **kecil**, dan server yang mati menunggu di belakang pencetak yang bising. Begitu juga dengan struct: medan dibandingkan mengikut susunan ia
ditulis.

## Menulis Ord Sendiri

Apabila tuple sudah sukar dibaca, tulis `Ord`. Di sinilah compiler memberi nasihat yang berbahaya:

```rust,compile_fail,E0277
use std::cmp::Ordering;
use std::collections::BinaryHeap;

#[derive(PartialEq, Eq)]
struct Tiket {
    tahap: u8,
    nombor: u32,
}

impl Ord for Tiket {
    fn cmp(&self, lain: &Self) -> Ordering {
        self.tahap.cmp(&lain.tahap).then(lain.nombor.cmp(&self.nombor))
    }
}

fn main() {
    let h = BinaryHeap::from([Tiket { tahap: 5, nombor: 1 }]);
    println!("{}", h.len());
}
```

```text
error[E0277]: can't compare `Tiket` with `Tiket`
  10 | impl Ord for Tiket {
     |              ^^^^^ no implementation for `Tiket < Tiket` and `Tiket > Tiket`
     = help: the trait `PartialOrd` is not implemented for `Tiket`
help: consider annotating `Tiket` with `#[derive(PartialOrd)]`
```

Ikut nasihat itu. Ia compile tanpa amaran:

```rust
use std::cmp::Ordering;
use std::collections::BinaryHeap;

#[derive(PartialEq, Eq, PartialOrd)] // ❌ nasihat compiler
struct Tiket {
    tahap: u8,
    nombor: u32,
}

impl Ord for Tiket {
    fn cmp(&self, lain: &Self) -> Ordering {
        self.tahap.cmp(&lain.tahap).then(lain.nombor.cmp(&self.nombor)) // nombor kecil dahulu
    }
}

fn main() {
    let mut h = BinaryHeap::from([1, 2, 3].map(|nombor| Tiket { tahap: 5, nombor }));
    while let Some(t) = h.pop() {
        print!("{} ", t.nombor);
    }
    println!();
}
```

```text
3 2 1 
```

`cmp` anda berkata 1, 2, 3. Heap memberi 3, 2, 1. Ia membandingkan dengan `<=`, dan `<=` datang daripada **`PartialOrd`**, iaitu versi `derive` yang tidak tahu tentang `cmp` anda. `Ord` anda langsung tidak dibaca.

Yang betul: `PartialOrd` sentiasa **memanggil** `cmp`.

```rust
use std::cmp::Ordering;
use std::collections::BinaryHeap;

#[derive(PartialEq, Eq)]
struct Tiket {
    tahap: u8,
    nombor: u32,
}

impl Ord for Tiket {
    fn cmp(&self, lain: &Self) -> Ordering {
        self.tahap.cmp(&lain.tahap).then(lain.nombor.cmp(&self.nombor))
    }
}

impl PartialOrd for Tiket {
    fn partial_cmp(&self, lain: &Self) -> Option<Ordering> {
        Some(self.cmp(lain)) // ✅ satu kebenaran
    }
}

fn main() {
    let mut h = BinaryHeap::from([1, 2, 3].map(|nombor| Tiket { tahap: 5, nombor }));
    while let Some(t) = h.pop() {
        print!("{} ", t.nombor);
    }
    println!();
}
```

```text
1 2 3 
```

`cargo clippy` menolak versi yang salah (`derive_ord_xor_partial_ord`). `cargo build` tidak berkata apa-apa.

**Dua peraturan lagi:**

- `a.cmp(&b)` memberi `Equal` hanya jika `a == b`. Jika `cmp` anda mengabaikan `nama` tetapi `derive(PartialEq)` membandingkannya, kedua-duanya bercanggah. Tambah medan itu sebagai pemecah seri yang terakhir.
- `self` di kiri: besar dahulu. `lain` di kiri: kecil dahulu. Komen "yang kecil dahulu" di sebelah `self.id.cmp(&lain.id)` tidak menjadikannya benar. Uji dengan dua item yang **seri**.

---

# BAB 4: Apabila Keutamaan Berubah 🔁

Heap tidak boleh mencari, dan tidak tahu apabila sesuatu di luar berubah. Dua perangkap:

**Jangan simpan nilai yang bergerak.** `minit_menunggu: 30` betul semasa ia dimasukkan, dan basi seminit kemudian. Simpan **bila ia sampai**: masa ketibaan tidak pernah berubah, dan yang paling awal sentiasa yang paling lama menunggu.

**Membatalkan item di tengah.** Jangan buang daripada heap. Rekodkan di tempat lain, dan **langkau** apabila ia sampai ke atas:

```rust
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashSet};

fn main() {
    let mut giliran = BinaryHeap::from([Reverse(101), Reverse(102), Reverse(103)]);
    let batal = HashSet::from([101, 102]);

    while let Some(Reverse(nombor)) = giliran.pop() {
        if batal.contains(&nombor) {
            continue; // entri basi
        }
        println!("nombor {nombor}, sila ke kaunter");
    }
}
```

```text
nombor 103, sila ke kaunter
```

Ini dipanggil **pemadaman malas** (*lazy deletion*). Bahagian yang mudah terlupa ialah gelungnya: jika anda `pop` **sekali** dan entri itu basi, bukan bermakna giliran sudah habis. Anda akan membina versi penuhnya dalam makmal, termasuk menaikkan tahap.

`retain` (membuang daripada seluruh heap) juga ada, tetapi ia melihat setiap item. Jika anda sering perlu membuang item tertentu, `BTreeSet<(tahap, Reverse(nombor))>` dengan `pop_last()` lebih sesuai: [Collections](collection.md).

---

# BAB 5: Sepuluh Terbaik daripada Sejuta 🏅

Anda tidak perlu menyusun sejuta markah untuk mencari sepuluh. Simpan sepuluh sahaja. Soalan bagi setiap markah baru: adakah ia mengalahkan yang **terkecil** antara sepuluh itu? Jadi, yang terkecil mesti di atas, dan itu `Reverse`:

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn teratas(data: &[u32], k: usize) -> Vec<u32> {
    let mut simpan = BinaryHeap::with_capacity(k);
    for &x in data {
        if simpan.len() < k {
            simpan.push(Reverse(x));
        } else if let Some(mut terkecil) = simpan.peek_mut()
            && x > terkecil.0
        {
            *terkecil = Reverse(x); // ganti yang paling lemah
        }
    }
    simpan.into_sorted_vec().into_iter().map(|r| r.0).collect()
}

fn main() {
    println!("{:?}", teratas(&[62, 88, 45, 97, 71, 88, 30], 3));
    println!("{:?}", teratas(&[62], 3));
}
```

```text
[97, 88, 88]
[62]
```

Memori yang digunakan hanya untuk `k` item, jadi data itu boleh datang satu demi satu daripada fail yang tidak muat dalam ingatan.

Sepuluh terbesar daripada 1,000,000 `u64`, `--release`, satu PC, masa terbaik:

| Cara | Data rawak | Data menaik |
|---|---|---|
| heap saiz 10 (cara di atas) | 0.8 ms | 12 ms |
| `sort_unstable` semua | 31 ms | tidak diukur |
| `select_nth_unstable_by`, kemudian susun 10 itu | 6 ms | tidak diukur |

Dua baris terakhir termasuk menyalin `Vec` itu. Untuk data rawak, hampir setiap item gagal pada satu perbandingan. Untuk data menaik, **setiap** item menggantikan yang teratas. Bentuk data anda menentukan jawapannya.

---

# BAB 6: Laluan Terpendek 🗺️

Algoritma Dijkstra ialah heap dengan satu idea: sentiasa teruskan daripada tempat yang **paling dekat** setakat ini.

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

/// jalan[a] = senarai (b, minit). None: tidak boleh sampai.
fn terpendek(jalan: &[Vec<(usize, u32)>], mula: usize) -> Vec<Option<u32>> {
    let mut jarak = vec![None; jalan.len()];
    let mut heap = BinaryHeap::from([Reverse((0, mula))]);

    while let Some(Reverse((minit, di_sini))) = heap.pop() {
        if jarak[di_sini].is_some() {
            continue; // entri basi: sudah sampai melalui jalan yang lebih dekat
        }
        jarak[di_sini] = Some(minit);
        for &(ke, tambah) in &jalan[di_sini] {
            if jarak[ke].is_none() {
                heap.push(Reverse((minit + tambah, ke)));
            }
        }
    }
    jarak
}

fn main() {
    // 0 = Rumah, 1 = Pasar, 2 = Sekolah, 3 = Pejabat, 4 = Pulau
    let jalan = vec![
        vec![(1, 4), (2, 1)],
        vec![(3, 1)],
        vec![(1, 2), (3, 5)],
        vec![],
        vec![(0, 9)],
    ];
    println!("{:?}", terpendek(&jalan, 0));
}
```

```text
[Some(0), Some(3), Some(1), Some(4), None]
```

Rumah ke Pasar secara terus ialah 4 minit, tetapi melalui Sekolah hanya 1 + 2 = 3. Pasar masuk ke dalam heap **dua kali**. Yang lebih dekat keluar dahulu, dan yang satu lagi menjadi entri basi, dilangkau seperti dalam Bab 4.

Ia hanya betul jika tiada jarak **negatif**, dan `u32` menjamin itu.

---

# BAB 7: Bila Heap Berbaloi ⚖️

Giliran yang hidup: ambil yang terbesar, masukkan satu yang baru, 10,000 kali. `--release`, satu PC, masa terbaik:

| Menunggu | `BinaryHeap` | `BTreeSet` | `Vec`, cari yang terbesar setiap kali |
|---|---|---|---|
| 100 | 0.27 ms | 0.5 ms | 1.4 ms |
| 10,000 | 0.86 ms | 2.3 ms | 165 ms |

Tetapi jika semua data sudah ada dan anda mahu **semuanya** tersusun, heap ialah pilihan yang salah. Untuk 1,000,000 `u64`: `sort_unstable` 31 ms; membina heap dan `pop` sehingga habis kira-kira 150 ms (kedua-duanya termasuk menyalin `Vec`).

| Keadaan | Guna |
|---|---|
| item datang dan pergi, anda mahu yang teratas | `BinaryHeap` |
| semua sudah ada, mahu semuanya tersusun | `sort` |
| teratas **dan** terbawah, atau buang item tertentu | `BTreeSet` (item yang sama disimpan sekali sahaja) |
| siapa dahulu dia dapat | `VecDeque`: [Queue](queue_operations.md) |

---

# 🔬 Di Bawah Tabir

1. **Ia sebuah `Vec`.** 24 bait, dan kosong tidak meminta ingatan. Ibu dan anak dicari dengan kiraan index, tanpa penunjuk.
2. **`push` meletakkan item di hujung dan menaikkannya** selagi ia lebih besar daripada ibunya. Purata O(1), paling teruk O(log n). **`pop`** mengambil yang teratas, memindahkan yang terakhir ke tempatnya, dan menurunkannya: O(log n).
3. **`BinaryHeap::from(vec)` lebih murah daripada `push` satu demi satu:** 10 ms berbanding 24 ms untuk 1,000,000 `u64` rawak pada PC ini.
4. **`peek_mut` menunggu.** Heap membetulkan dirinya apabila rujukan itu dilepaskan, dan hanya jika anda menulis kepadanya.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

`impl Ord` tanpa `PartialOrd` (E0277), dan pembetulan yang salah, ada dalam [Bab 3](#menulis-ord-sendiri).

## Ralat 1: nombor perpuluhan

```rust,compile_fail,E0277
use std::collections::BinaryHeap;

fn main() {
    let mut suhu = BinaryHeap::new();
    suhu.push(36.5);
    println!("{}", suhu.len());
}
```

```text
error[E0277]: the trait bound `{float}: Ord` is not satisfied
  5 |     suhu.push(36.5);
    |          ^^^^ ---- `{float}` doesn't satisfy the trait bound
    |          |
    |          the trait `Ord` is not implemented for `{float}`
```

**Kenapa:** `NaN` tidak lebih besar, tidak lebih kecil dan tidak sama dengan apa-apa, jadi `f64` tiada susunan yang lengkap. **Betulkan:** simpan integer (365 persepuluh darjah, sen, milisaat). Jika mesti `f64`, bungkus dalam struct dan tulis
`Ord` dengan `self.0.total_cmp(&lain.0)`. Tulis `PartialEq` sendiri juga, sebagai `self.cmp(lain) == Ordering::Equal`: `derive` akan bercanggah dengannya untuk `NaN` dan `-0.0`.

## Ralat 2: jenis tanpa `Ord`

```rust,compile_fail,E0277
use std::collections::BinaryHeap;

struct Tiket {
    tahap: u8,
}

fn main() {
    let mut h = BinaryHeap::new();
    h.push(Tiket { tahap: 1 });
    println!("{}", h.len());
}
```

```text
error[E0277]: the trait bound `Tiket: Ord` is not satisfied
  9 |     h.push(Tiket { tahap: 1 });
    |       ^^^^ ------------------ `Tiket` doesn't satisfy the trait bound
```

**Kenapa:** heap perlu tahu yang mana lebih besar. **Betulkan:** `#[derive(PartialEq, Eq, PartialOrd, Ord)]`, keempat-empatnya, jika susunan medan ialah susunan yang anda mahu. Jika tidak, simpan tuple, atau tulis sendiri.

## Ralat 3: membuka `Reverse` tanpa membuka `Option`

```rust,compile_fail,E0308
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn main() {
    let mut h = BinaryHeap::from([Reverse(5), Reverse(2)]);
    let Reverse(x) = h.pop();
    println!("{x}");
}
```

```text
error[E0308]: mismatched types
6 |     let Reverse(x) = h.pop();
  |         ^^^^^^^^^^   ------- this expression has type `Option<Reverse<{integer}>>`
  |         |
  |         expected `Option<Reverse<{integer}>>`, found `Reverse<_>`
```

**Kenapa:** heap mungkin kosong. **Betulkan:** `if let Some(Reverse(x)) = h.pop()`, atau `while let` untuk menghabiskannya.

## Ralat 4: `peek`, kemudian `pop`, kemudian guna

```rust,compile_fail,E0502
use std::collections::BinaryHeap;

fn main() {
    let mut h = BinaryHeap::from([3, 9, 4]);
    if let Some(teratas) = h.peek() {
        h.pop();
        println!("selesai: {teratas}");
    }
}
```

```text
error[E0502]: cannot borrow `h` as mutable because it is also borrowed as immutable
5 |     if let Some(teratas) = h.peek() {
  |                            - immutable borrow occurs here
6 |         h.pop();
  |         ^^^^^^^ mutable borrow occurs here
7 |         println!("selesai: {teratas}");
  |                             ------- immutable borrow later used here
```

**Kenapa:** `teratas` menunjuk ke dalam heap, dan `pop` membuang item itu. **Betulkan:** `pop` sudah memberi anda item itu: `if let Some(teratas) = h.pop()`.

## Ralat 5: `into_sorted_vec` pada pinjaman

```rust,compile_fail,E0507
use std::collections::BinaryHeap;

fn cetak(h: &BinaryHeap<u32>) {
    println!("{:?}", h.into_sorted_vec());
}

fn main() {
    cetak(&BinaryHeap::from([3, 9, 4]));
}
```

```text
error[E0507]: cannot move out of `*h` which is behind a shared reference
  4 |     println!("{:?}", h.into_sorted_vec());
    |                      ^ ----------------- `*h` moved due to this method call
```

**Kenapa:** `into_…` memakan heap itu, dan anda hanya meminjamnya. **Betulkan:** untuk sekadar melihat, `h.clone().into_sorted_vec()`.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`h[0]`? | `E0608`. Guna `peek()`. |
| …`h.contains(&x)`? | `E0599`. Ia tiada. `h.iter().any(…)` melihat setiap item; jika kerap, simpan `HashSet` di sebelahnya. |
| …`h.iter_mut()`? | `E0599`. Mengubah item di tengah akan merosakkan susunan. |
| …saya ubah item melalui `peek()`? | `E0594`. Guna `peek_mut()`, untuk yang teratas sahaja. |
| …saya mahu tahu berapa yang benar-benar menunggu? | Jika anda melangkau entri basi, `h.len()` mengira yang basi juga. |
| …beberapa thread mengambil kerja daripadanya? | `Mutex<BinaryHeap<…>>`: [Multithreading](multithreading.md). |

---

# 🏗️ Makmal: Meja Bantuan

Meja bantuan IT. Tiket dibuka, dibatalkan, dan dinaikkan tahapnya. Kod ini compile tanpa amaran, dan `cargo clippy` pun senyap. Tetapi server sudah mati, dan tiada siapa dipanggil untuk membaikinya.

## Kod Permulaan

`cargo new meja`, kemudian ganti `src/main.rs`:

```rust
use std::cmp::Ordering;
use std::collections::{BinaryHeap, HashMap};

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Tahap {
    Kritikal,
    Biasa,
    Rendah,
}

/// Satu entri dalam giliran. Yang terbesar keluar dahulu.
#[derive(Debug, PartialEq, Eq)]
struct Entri {
    tahap: Tahap,
    nombor: u32,
}

impl Ord for Entri {
    fn cmp(&self, lain: &Self) -> Ordering {
        // tahap sama: nombor yang lebih awal dahulu
        self.tahap.cmp(&lain.tahap).then(self.nombor.cmp(&lain.nombor))
    }
}

impl PartialOrd for Entri {
    fn partial_cmp(&self, lain: &Self) -> Option<Ordering> {
        Some(self.cmp(lain))
    }
}

struct Tiket {
    tajuk: String,
    tahap: Tahap,
}

#[derive(Default)]
struct Meja {
    tiket: HashMap<u32, Tiket>, // kebenaran: tiket yang masih terbuka
    giliran: BinaryHeap<Entri>, // susunan: boleh mengandungi entri yang sudah basi
    terakhir: u32,
}

impl Meja {
    /// Buka tiket baru, dan pulangkan nombornya: 1, 2, 3 ...
    fn buka(&mut self, tajuk: &str, tahap: Tahap) -> u32 {
        self.terakhir += 1;
        let nombor = self.terakhir;
        self.tiket.insert(nombor, Tiket { tajuk: tajuk.to_string(), tahap });
        self.giliran.push(Entri { tahap, nombor });
        nombor
    }

    /// Pelanggan membatalkan tiketnya. false: tiada tiket itu.
    fn tutup(&mut self, nombor: u32) -> bool {
        self.tiket.remove(&nombor).is_some()
    }

    /// Ubah tahap tiket yang masih terbuka. false: tiada tiket itu.
    fn tukar(&mut self, nombor: u32, tahap: Tahap) -> bool {
        match self.tiket.get_mut(&nombor) {
            Some(t) => {
                t.tahap = tahap;
                true
            }
            None => false,
        }
    }

    /// Ambil tiket yang paling utama. None: tiada lagi tiket terbuka.
    fn ambil(&mut self) -> Option<(u32, String)> {
        let e = self.giliran.pop()?;
        let t = self.tiket.remove(&e.nombor)?;
        Some((e.nombor, t.tajuk))
    }

    /// `n` nombor yang akan dipanggil, mengikut susunan. Tidak mengubah apa-apa.
    fn seterusnya(&self, n: usize) -> Vec<u32> {
        self.giliran.iter().take(n).map(|e| e.nombor).collect()
    }
}

fn main() {
    let mut m = Meja::default();
    m.buka("Tukar kata laluan", Tahap::Biasa);
    m.buka("Pencetak bising", Tahap::Rendah);
    m.buka("Server mati", Tahap::Kritikal);
    m.buka("Emel tidak masuk", Tahap::Biasa);
    m.buka("Tetikus rosak", Tahap::Biasa);

    println!("seterusnya: {:?}", m.seterusnya(3));
    println!("tutup 1: {}", m.tutup(1));
    println!("tukar 5: {}", m.tukar(5, Tahap::Kritikal));
    println!("tukar 9: {}", m.tukar(9, Tahap::Kritikal));
    while let Some((nombor, tajuk)) = m.ambil() {
        println!("#{nombor} {tajuk}");
    }
    println!("masih terbuka: {}", m.tiket.len());
}

#[cfg(test)]
mod tests {
    use super::Tahap::*;
    use super::*;

    /// Buka satu tiket bagi setiap tahap: nombor 1, 2, 3 ...
    fn meja(tahap: &[Tahap]) -> Meja {
        let mut m = Meja::default();
        for t in tahap {
            m.buka("x", *t);
        }
        m
    }

    /// Ambil semuanya, dan pulangkan nombornya.
    fn semua(m: &mut Meja) -> Vec<u32> {
        let mut v = Vec::new();
        while let Some((nombor, _)) = m.ambil() {
            v.push(nombor);
        }
        v
    }

    #[test]
    fn meja_kosong() {
        let mut m = Meja::default();
        assert_eq!(m.ambil(), None);
        assert_eq!(m.seterusnya(3), Vec::<u32>::new());
    }

    #[test]
    fn satu_tiket() {
        let mut m = Meja::default();
        assert_eq!(m.buka("Server mati", Kritikal), 1);
        assert_eq!(m.ambil(), Some((1, "Server mati".to_string())));
        assert_eq!(m.ambil(), None);
    }

    #[test]
    fn nombor_yang_tiada() {
        let mut m = meja(&[Biasa]);
        assert!(!m.tutup(9));
        assert!(!m.tukar(9, Kritikal));
        assert!(m.tutup(1));
        assert!(!m.tukar(1, Kritikal)); // sudah ditutup
        assert_eq!(m.ambil(), None);
    }

    #[test]
    fn kritikal_dahulu() {
        assert_eq!(semua(&mut meja(&[Rendah, Kritikal, Biasa])), [2, 3, 1]);
    }

    #[test]
    fn tahap_sama_ikut_nombor() {
        assert_eq!(semua(&mut meja(&[Biasa, Biasa, Biasa])), [1, 2, 3]);
    }

    #[test]
    fn tiket_ditutup_dilangkau() {
        let mut m = meja(&[Biasa, Biasa, Biasa]);
        m.tutup(1);
        m.tutup(3);
        assert_eq!(semua(&mut m), [2]);
    }

    #[test]
    fn tahap_boleh_berubah() {
        let mut m = meja(&[Biasa, Biasa, Biasa, Kritikal]);
        m.tukar(2, Kritikal); // naik
        m.tukar(4, Rendah); // turun
        m.tukar(3, Rendah); // turun, dan kembali
        m.tukar(3, Biasa);
        assert_eq!(semua(&mut m), [2, 1, 3, 4]);
    }

    #[test]
    fn senarai_seterusnya() {
        let mut m = meja(&[Biasa, Rendah, Biasa, Kritikal, Biasa]);
        m.tutup(1);
        m.tukar(5, Kritikal);
        m.tukar(3, Rendah);
        m.tukar(3, Biasa);
        assert_eq!(m.seterusnya(3), [4, 5, 3]);
        assert_eq!(m.seterusnya(99), [4, 5, 3, 2]);
        assert_eq!(semua(&mut m), [4, 5, 3, 2]); // tidak mengubah apa-apa
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal.

Jalankan `cargo run` juga. Pencetak yang bising dipanggil dahulu, kemudian giliran berhenti dengan `masih terbuka: 1`. Satu tiket yang tinggal itu ialah "Server mati".

## Tugasan

1. **`Tahap`**: `Kritikal` mesti keluar dahulu.
2. **`Entri::cmp`**: tahap yang sama ikut nombor, yang kecil dahulu. Komennya sudah betul; kodnya tidak.
3. **`ambil`**: tiket yang sudah ditutup dilangkau, bukan menghentikan giliran.
4. **`tukar`**: tahap yang baru mesti mengubah **susunan**, naik atau turun. Tempatnya dalam tahap baru tetap mengikut nombor tiket, dan tiket yang turun kemudian kembali tidak hilang tempat. Setiap tiket dipanggil sekali sahaja.
5. **`seterusnya`**: tiket terbuka sahaja, setiap satu sekali, mengikut susunan panggilan. Tidak mengubah apa-apa.

**Output yang dijangka:**

```text
seterusnya: [3, 1, 4]
tutup 1: true
tukar 5: true
tukar 9: false
#3 Server mati
#5 Tetikus rosak
#4 Emel tidak masuk
#2 Pencetak bising
masih terbuka: 0
```

<details>
<summary>💡 Petunjuk 1 — Tahap</summary>

Dalam `derive(Ord)`, variant yang ditulis **terakhir** ialah yang terbesar.
</details>

<details>
<summary>💡 Petunjuk 2 — cmp</summary>

`lain.x.cmp(&self.x)` membalikkan perbandingan untuk satu medan sahaja.
</details>

<details>
<summary>💡 Petunjuk 3 — ambil</summary>

`?` selepas `remove` bermaksud "entri ini basi, jadi tiada tiket langsung". Anda perlukan `while let`.
</details>

<details>
<summary>💡 Petunjuk 4 — tukar</summary>

Entri lama tidak boleh diubah di dalam heap. Masukkan entri yang **baru**. Kini ada dua entri untuk satu tiket. Bagaimana `ambil` tahu yang mana masih sah? Bandingkan dengan `HashMap`.
</details>

<details>
<summary>💡 Petunjuk 5 — seterusnya</summary>

`iter()` pada heap tidak tersusun, dan ada entri basi. Sumber yang sebenar ialah `tiket`. Bina `Vec<Entri>` daripadanya, dan susun.
</details>

<details>
<summary>✅ Penyelesaian</summary>

`buka`, `tutup` dan `main` tidak berubah.

```rust,ignore
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Tahap {
    Rendah,
    Biasa,
    Kritikal, // paling bawah = paling besar
}

// dalam impl Ord for Entri:
    fn cmp(&self, lain: &Self) -> Ordering {
        // tahap sama: nombor yang lebih awal dahulu
        self.tahap.cmp(&lain.tahap).then(lain.nombor.cmp(&self.nombor))
    }

// dalam impl Meja:
    /// Ubah tahap tiket yang masih terbuka. false: tiada tiket itu.
    fn tukar(&mut self, nombor: u32, tahap: Tahap) -> bool {
        match self.tiket.get_mut(&nombor) {
            Some(t) => {
                t.tahap = tahap;
                self.giliran.push(Entri { tahap, nombor }); // entri lama kini basi
                true
            }
            None => false,
        }
    }

    /// Ambil tiket yang paling utama. None: tiada lagi tiket terbuka.
    fn ambil(&mut self) -> Option<(u32, String)> {
        while let Some(e) = self.giliran.pop() {
            // Sah hanya jika tiketnya masih terbuka, pada tahap yang sama
            if self.tiket.get(&e.nombor).is_some_and(|t| t.tahap == e.tahap) {
                return self.tiket.remove(&e.nombor).map(|t| (e.nombor, t.tajuk));
            }
        }
        None
    }

    /// `n` nombor yang akan dipanggil, mengikut susunan. Tidak mengubah apa-apa.
    fn seterusnya(&self, n: usize) -> Vec<u32> {
        let mut v: Vec<Entri> = Vec::new();
        for (nombor, t) in &self.tiket {
            v.push(Entri { tahap: t.tahap, nombor: *nombor });
        }
        v.sort_by(|a, b| b.cmp(a)); // terbesar dahulu, sama seperti giliran
        v.iter().take(n).map(|e| e.nombor).collect()
    }
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **`HashMap` ialah kebenaran, heap ialah cadangan.** Entri heap hanya sah jika ia masih sepadan dengan tiketnya. Itulah jawapan kepada soalan dalam [Collections](collection.md): heap tidak boleh membuang entri lama dengan murah, jadi kita tidak membuangnya.
- **Semak tahapnya, bukan kewujudannya sahaja.** Tiket yang diturunkan daripada `Kritikal` masih terbuka, dan entri lamanya masih di atas. Tanpa `t.tahap == e.tahap`, ia akan dipanggil dahulu.
- **Tiket yang turun dan kembali ada dua entri yang sah.** `ambil` selamat: panggilan pertama membuang tiket itu daripada `HashMap`, dan entri kedua menjadi basi. Tetapi `seterusnya` yang menapis heap akan menyenaraikannya dua kali. Sebab itu ia bermula daripada `tiket`.
- **`giliran.len()` bukan bilangan tiket terbuka**, dan `peek()` mungkin menunjukkan entri basi. Tanya `tiket.len()`.
- **Nombor tidak pernah digunakan semula.** Jika ya, entri lama yang basi boleh kelihatan sah untuk tiket orang lain.
</details>

## 🏆 Cabaran

1. Setiap `tukar` menambah satu entri. Pengguna yang menukar tahap berulang kali membesarkan heap tanpa had. Bina semula `giliran` daripada `tiket` apabila ia melebihi dua kali ganda bilangan tiket.
2. Tiket `Rendah` mungkin tidak pernah dipanggil jika tiket baru sentiasa datang (*starvation*). Naikkan tahapnya selepas 10 tiket lain dipanggil. Uji.
3. Gabungkan beberapa senarai yang sudah tersusun menjadi satu, dengan heap yang hanya menyimpan satu item daripada setiap senarai: `Reverse((nilai, senarai, kedudukan))`.
4. Median yang bergerak: dua heap, separuh yang kecil dan separuh yang besar (`Reverse`), dengan beza saiz tidak lebih daripada satu. Bandingkan dengan `sort` untuk 300 senarai rawak.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
    /// Bina semula giliran apabila lebih separuh entrinya sudah basi.
    fn kemas(&mut self) {
        if self.giliran.len() > 2 * self.tiket.len() {
            self.giliran =
                self.tiket.iter().map(|(nombor, t)| Entri { tahap: t.tahap, nombor: *nombor }).collect();
        }
    }

    /// Pelanggan membatalkan tiketnya. false: tiada tiket itu.
    fn tutup(&mut self, nombor: u32) -> bool {
        let ada = self.tiket.remove(&nombor).is_some();
        self.kemas();
        ada
    }

    /// Ubah tahap tiket yang masih terbuka. false: tiada tiket itu.
    fn tukar(&mut self, nombor: u32, tahap: Tahap) -> bool {
        let Some(t) = self.tiket.get_mut(&nombor) else { return false };
        t.tahap = tahap;
        self.giliran.push(Entri { tahap, nombor }); // entri lama kini basi
        self.kemas();
        true
    }
```

```rust,ignore
    #[test]
    fn heap_tidak_membesar_tanpa_had() {
        let mut m = meja(&[Biasa, Rendah, Biasa]);
        for _ in 0..1000 {
            m.tukar(2, Kritikal);
            m.tukar(2, Rendah);
            assert!(m.giliran.len() <= 6);
        }
        assert_eq!(semua(&mut m), [1, 3, 2]);
        for _ in 0..1000 {
            let n = m.buka("x", Biasa);
            m.tutup(n);
        }
        assert!(m.giliran.is_empty());
    }
```

`tutup` juga memerlukannya. Tiket yang dibuka kemudian dibatalkan meninggalkan satu entri setiap kali, walaupun tiada siapa memanggil `tukar`. `ambil` boleh melepasi had dua kali ganda itu untuk seketika, kerana bilangan tiket turut berkurang. Tetapi ia tidak pernah **membesarkan** heap, dan `tukar` atau `tutup` yang seterusnya akan mengemasnya.

Membina semula itu O(n), tetapi ia tidak berlaku setiap kali. Heap dengan `n` tiket mesti mengumpul lebih `n` entri tambahan dahulu, jadi kosnya bagi setiap `tukar` kekal kecil. Dengan had tetap seperti "lebih 100 entri", meja yang ada 200 tiket akan membina semula pada setiap `tukar`.

</details>

<details><summary>Jawapan 2</summary>

Kira berapa tiket sudah dipanggil, dan simpan kiraan itu dalam setiap tiket. Tambah `dipanggil: u32` pada `Meja`, dan `sejak: u32` pada `Tiket`. `buka` dan `tukar` menetapkan `sejak` kepada `self.dipanggil`.

```rust,ignore
    /// Tiket `Rendah` yang sudah menunggu 10 panggilan menjadi `Biasa`.
    fn naikkan_yang_lama(&mut self) {
        let mut lama = Vec::new();
        for (nombor, t) in &self.tiket {
            if t.tahap == Tahap::Rendah && self.dipanggil - t.sejak >= 10 {
                lama.push(*nombor);
            }
        }
        for nombor in lama {
            self.tukar(nombor, Tahap::Biasa);
        }
    }
```

Dalam `ambil`, baris `return` menjadi:

```rust,ignore
                let tajuk = self.tiket.remove(&e.nombor)?.tajuk;
                self.dipanggil += 1;
                self.naikkan_yang_lama();
                return Some((e.nombor, tajuk));
```

```rust,ignore
    #[test]
    fn rendah_akhirnya_dipanggil() {
        let mut m = meja(&[Rendah]);
        let mut dipanggil = Vec::new();
        for _ in 0..12 {
            m.buka("x", Biasa); // tiket baru sentiasa datang
            dipanggil.push(m.ambil().unwrap().0);
        }
        assert_eq!(dipanggil, [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 1, 12]);
    }
```

Tanpa `naikkan_yang_lama`, tiket 1 tidak pernah muncul. Selepas dinaikkan, ia terus ke depan semua tiket `Biasa`, kerana nombornya paling kecil.

- Naikkan pada **hujung** `ambil`, bukan pada permulaannya. Dengan itu, item pertama `seterusnya` sentiasa sama dengan panggilan berikutnya. Item kedua dan seterusnya hanya ramalan.
- Ia berhenti pada `Biasa`. Jika tiket `Kritikal` datang tanpa henti, `Rendah` masih menunggu, dan itu memang disengajakan: pencetak bising tidak patut mendahului server yang mati.

</details>

<details><summary>Jawapan 3</summary>

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn gabung(senarai: &[Vec<i32>]) -> Vec<i32> {
    let mut heap = BinaryHeap::new();
    for (s, v) in senarai.iter().enumerate() {
        if let Some(x) = v.first() {
            heap.push(Reverse((*x, s, 0)));
        }
    }
    let mut hasil = Vec::new();
    while let Some(Reverse((nilai, s, i))) = heap.pop() {
        hasil.push(nilai);
        if let Some(x) = senarai[s].get(i + 1) {
            heap.push(Reverse((*x, s, i + 1))); // pengganti, daripada senarai yang sama
        }
    }
    hasil
}

fn main() {
    assert_eq!(gabung(&[vec![1, 4, 9], vec![], vec![2, 4], vec![3]]), [1, 2, 3, 4, 4, 9]);
    assert_eq!(gabung(&[]), []);
}
```

Item terkecil yang belum diambil mesti berada di **depan** salah satu senarai, jadi heap hanya perlu melihat bahagian depan. Untuk `n` item dalam `k` senarai, kosnya O(n log k), dan heap tidak pernah melebihi `k` item. Sebab itu cara ini sesuai untuk menggabungkan fail log yang tidak muat dalam ingatan.

</details>

<details><summary>Jawapan 4</summary>

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

#[derive(Default)]
struct Median {
    kecil: BinaryHeap<i32>,          // separuh yang kecil; yang terbesar di atas
    besar: BinaryHeap<Reverse<i32>>, // separuh yang besar; yang terkecil di atas
}

impl Median {
    fn tambah(&mut self, x: i32) {
        self.kecil.push(x);
        if let Some(x) = self.kecil.pop() {
            self.besar.push(Reverse(x)); // yang terbesar daripada `kecil` berpindah
        }
        if self.besar.len() > self.kecil.len()
            && let Some(Reverse(x)) = self.besar.pop()
        {
            self.kecil.push(x);
        }
    }

    fn median(&self) -> Option<f64> {
        let a = f64::from(*self.kecil.peek()?);
        match self.besar.peek() {
            Some(Reverse(b)) if self.besar.len() == self.kecil.len() => Some((a + f64::from(*b)) / 2.0),
            _ => Some(a), // bilangan ganjil: yang di tengah ada dalam `kecil`
        }
    }
}

/// Cara yang lambat tetapi jelas betul.
fn dengan_sort(v: &[i32]) -> f64 {
    let mut v = v.to_vec();
    v.sort();
    (f64::from(v[(v.len() - 1) / 2]) + f64::from(v[v.len() / 2])) / 2.0
}

fn main() {
    let mut benih: u32 = 1;
    let mut rawak = |had: u32| {
        benih = benih.wrapping_mul(1_103_515_245).wrapping_add(12_345);
        (benih >> 16) % had
    };
    for _ in 0..300 {
        let (mut m, mut semua) = (Median::default(), Vec::new());
        assert_eq!(m.median(), None);
        for _ in 0..rawak(40) {
            let x = rawak(50) as i32 - 25; // julat kecil, supaya ada nilai yang sama
            m.tambah(x);
            semua.push(x);
            assert_eq!(m.median(), Some(dengan_sort(&semua)), "{semua:?}");
            assert!(m.kecil.len() - m.besar.len() <= 1);
        }
    }
}
```

Setiap nombor baru melalui `kecil` dahulu, dan yang terbesar di situ berpindah ke `besar`. Langkah itu menjamin tiada nombor dalam `kecil` yang lebih besar daripada nombor dalam `besar`, tanpa membandingkan `x` dengan median semasa.

Bandingkan selepas **setiap** `tambah`, bukan di hujung sahaja. Kesilapan mengimbangkan saiz sering muncul pada panjang ganjil dan hilang pada panjang genap. Setiap `tambah` ialah O(log n), sedangkan `sort` menyusun semuanya semula setiap kali.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Anda mahu 5 produk **termurah** daripada fail yang sangat besar, dibaca baris demi baris. Heap yang mana?

- A) `BinaryHeap<Reverse<u32>>`, simpan semua, `pop` 5 kali  B) `BinaryHeap<u32>`, had 5 item  C) `BinaryHeap<Reverse<u32>>`, had 5 item  D) `Vec`, `sort`, ambil 5

<details><summary>Jawapan</summary>

**B.** Yang perlu dibuang ialah yang **termahal** antara lima itu, jadi yang terbesar mesti di atas. A dan D betul, tetapi menyimpan seluruh fail. C membuang yang termurah.
</details>

**2. Ramal output.**

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn main() {
    let mut h = BinaryHeap::from([(1, Reverse(9)), (2, Reverse(7)), (2, Reverse(4))]);
    let a = h.pop();
    h.push((2, Reverse(8)));
    let b = h.pop();
    println!("{a:?} {b:?} {}", h.len());
}
```

<details><summary>Jawapan</summary>

`Some((2, Reverse(4))) Some((2, Reverse(7))) 2`. 2 mengalahkan 1. Antara yang seri, `Reverse` memilih nombor yang kecil: 4, kemudian 7 sebelum 8.
</details>

**3. Cari bug.** `fn tiga_teratas(h: &BinaryHeap<u32>) -> Vec<u32> { h.iter().take(3).copied().collect() }`. Ujian dengan `[1, 2, 3]` lulus selepas hasilnya disusun.

<details><summary>Jawapan</summary>

`iter()` hanya menjamin yang pertama. Dengan tiga item, "tiga yang pertama" ialah **semuanya**, jadi ujian itu tidak boleh gagal. `h.clone().into_sorted_vec()`, kemudian ambil tiga dari belakang; atau fungsi `teratas` dalam Bab 5. Uji dengan
item yang lebih banyak daripada yang diambil.
</details>

**4. Betulkan.** `#[derive(PartialEq, Eq, PartialOrd)] struct Kerja { … }` dengan `impl Ord for Kerja` yang ditulis sendiri. Susunannya salah, tetapi ujian `a.cmp(&b)` semuanya lulus.

<details><summary>Jawapan</summary>

Heap menggunakan `<=`, iaitu `PartialOrd` daripada `derive`. Buang `PartialOrd` daripada `derive`, dan tulis `partial_cmp` yang memulangkan `Some(self.cmp(lain))`. `cargo clippy` menangkapnya.
</details>

**5. Terangkan.** Kenapa heap lebih murah daripada mengekalkan `Vec` yang sentiasa tersusun?

<details><summary>Jawapan</summary>

Ia menjanjikan lebih sedikit. `Vec` yang tersusun mesti menggerakkan semua item selepas tempat yang baru. Heap hanya memastikan ibu ≥ anak, jadi satu `push` atau `pop` hanya menyentuh satu laluan dari atas ke bawah: kira-kira 20 langkah untuk sejuta item.
</details>

**6. Senario.** Sistem menghantar e-mel mengikut `(tahap, Reverse(masa_dimasukkan))`. E-mel tahap rendah dari minggu lepas masih belum dihantar. Tiada bug dalam `Ord`. Apa yang berlaku?

<details><summary>Jawapan</summary>

*Starvation*. Selagi e-mel tahap tinggi terus masuk, yang rendah tidak pernah sampai ke atas. Heap melakukan tepat seperti yang diminta. Naikkan tahap mengikut usia (dengan entri baru), atau peruntukkan sebahagian daripada penghantaran kepada tahap rendah.
</details>

---

# 📌 Intipati

- Heap menjawab "siapa seterusnya?", dan tiada yang lain. `iter()` dan `{:?}` tidak tersusun.
- Terbesar dahulu. Untuk terkecil: `Reverse`.
- Seri? Tambah nombor giliran: `(tahap, Reverse(nombor), …)`.
- Tulis `Ord` sendiri? `partial_cmp` mesti `Some(self.cmp(lain))`, bukan `derive`.
- Keutamaan berubah? Masukkan entri baru, dan langkau yang basi, dalam **gelung**.
- Mahu semuanya tersusun? Itu `sort`, bukan heap.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Linked List](linkedlists.md) | **Seterusnya:** struktur yang jarang diperlukan, dan kenapa |
| [Queue](queue_operations.md) | Siapa dahulu dia dapat, dan antara thread |
| [Collections](collection.md) | `BTreeSet`, dan memilih collection |
| [Derive](derive_guide.md) | `Ord` dan `PartialOrd` untuk jenis sendiri |
| [HashMap](hashmap.md) | Kebenaran di sebelah giliran |

---

# 📋 Rujukan Pantas: BinaryHeap

| Mahu | Tulis | Hasil |
|---|---|---|
| masukkan | `h.push(x)` | |
| ambil yang terbesar | `h.pop()` | `Option<T>` |
| lihat | `h.peek()` | `Option<&T>` |
| ubah yang teratas | `if let Some(mut t) = h.peek_mut() { *t = … }` | |
| terkecil dahulu | `h.push(Reverse(x))` | |
| daripada `Vec` | `BinaryHeap::from(v)` | |
| semua, menaik | `h.into_sorted_vec()` | `Vec<T>`; `Reverse` menjadikannya menurun |
| semua, tanpa susunan | `h.into_vec()` | `Vec<T>` |
| gabung | `a.append(&mut b)` | `b` menjadi kosong |
| tapis | `h.retain(\|x\| …)` | melihat setiap item |

---

*Zara dipanggil dahulu, kerana namanya bermula dengan Z. Ali masih menunggu.* 🦀
