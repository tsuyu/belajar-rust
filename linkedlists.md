# 🔗 Linked List: Bina untuk Belajar, Jarang untuk Guna

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Vector](vector.md), [HashMap](hashmap.md)
>
> 🎯 **Anda akan boleh:**
> - bina senarai dengan `Option<Box<Nod>>`, dan pindahkan nod dengan `take()`
> - berjalan untuk membaca, mengubah, membalikkan dan membuang nod
> - elak stack habis apabila rantai yang panjang dibuang
> - kenal pasti kebocoran `Rc` dua hala, dan ganti dengan nod dalam `Vec`
> - bina cache LRU, dan tangkap index yang basi
> - tahu bila `LinkedList` berbaloi, dan bila `Vec` atau `VecDeque` menang
> - baca dan betulkan 5 ralat linked list yang biasa
>
> ➡️ **Seterusnya:** [Queue](queue_operations.md) · 🔗 **Berkaitan:** [Smart Pointers](smart_pointers.md), [Collections: Peta Besar](collection.md), [Design Patterns](design_patterns.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi linked list: nod dengan `Box`, `take()`, `Drop` yang ditulis sebagai gelung, pautan index, cache LRU, dan `std::collections::LinkedList`.
> Memilih collection → [Collections](collection.md). `VecDeque` dan giliran → [Queue](queue_operations.md). `Rc`, `Weak` dan `Box` secara mendalam → [Smart Pointers](smart_pointers.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. Laluan fail dalam mesej ralat dibuang, dan beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Program yang Mati Selepas Siap

Setiap malam, sebuah program membaca sejuta rekod ke dalam senarai yang anda bina sendiri. Ujian anda, dengan sepuluh rekod, semuanya lulus.

```rust
struct Nod {
    nilai: u32,
    seterusnya: Option<Box<Nod>>,
}

#[derive(Default)]
struct Senarai {
    kepala: Option<Box<Nod>>,
}

impl Senarai {
    fn tolak(&mut self, nilai: u32) {
        let lama = self.kepala.take();
        self.kepala = Some(Box::new(Nod { nilai, seterusnya: lama }));
    }

    fn ambil(&mut self) -> Option<u32> {
        let nod = self.kepala.take()?;
        self.kepala = nod.seterusnya;
        Some(nod.nilai)
    }
}

fn main() {
    let mut s = Senarai::default();
    for rekod in 1..=1_000_000 {
        s.tolak(rekod);
    }
    println!("siap, rekod terakhir: {:?}", s.ambil());
}
```

```text
siap, rekod terakhir: Some(1000000)

thread 'main' has overflowed its stack
```

Ia mencetak `siap`. Kemudian ia mati, dan penjadual melaporkan kegagalan. Tiada baris kod selepas `println!`.

Tetapi ada **kerja** selepas `println!`: `s` tamat, dan Rust membuangnya. Untuk membuang nod pertama, ia mesti membuang nod kedua di dalamnya. Untuk itu, nod ketiga. Sejuta panggilan, satu di dalam yang lain, dan stack habis.

Tiada `unsafe`. Tiada amaran. Pada PC ini, 5,000 nod selamat dan 10,000 tidak, dalam binaan debug; dalam release, 10,000 selamat dan 20,000 tidak. Had anda akan berlainan. Itulah sebabnya ujian dengan sepuluh rekod tidak pernah menangkapnya.

Bab ini membaikinya, dan kemudian bertanya soalan yang lebih penting: patutkah senarai itu wujud?

## 🤔 Fikir Dulu

1. `struct Nod { seterusnya: Option<Nod> }`. Berapa bait saiznya?
2. Nod B menunjuk ke A, dan A menunjuk ke B. Siapa pemiliknya?
3. Buku teks berkata sisip di tengah linked list ialah O(1). Kenapa `Vec` masih menang?

<details>
<summary>💡 Petunjuk</summary>

1. Tiada jawapan, dan itulah ralatnya. [Ralat 1](#ralat-1-nod-di-dalam-nod).
2. Rust mahu seorang sahaja. [Bab 4](#bab-4-dua-hala-).
3. "Di tengah" mesti dicari dahulu. [Bab 6](#bab-6-bila-ia-berbaloi-).
</details>

## 🗺️ Visual: Rantai, Bukan Rak

```text
Vec:      [ 10 | 20 | 30 | 40 ]          satu blok; item ke-3 terus dikira

Senarai:  kepala
            │
            ▼
          [10|•]──▶[20|•]──▶[30|•]──▶[40|None]

          setiap nod di tempat berasingan; item ke-3 mesti dicari
```

## 🧾 Analogi: Cari Harta Karun

Setiap petunjuk hanya memberitahu di mana petunjuk **seterusnya**. Menambah satu petunjuk di permulaan sangat mudah. Tetapi untuk sampai ke petunjuk kelima, anda mesti pergi ke empat tempat dahulu. Dan jika satu petunjuk hilang, semua yang selepasnya hilang bersama.

---

## Peta Pembelajaran

```text
Bab 1  → Satu nod, satu pemilik: Box dan take()
Bab 2  → Berjalan: baca, ubah, balikkan, buang
Bab 3  → Buang dengan gelung (jawapan Senario)
Bab 4  → Dua hala, dan pautan index
Bab 5  → LinkedList dalam std
Bab 6  → Bila ia berbaloi
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Cache LRU
```

---

# BAB 1: Satu Nod, Satu Pemilik 🔗

`Box<T>` ialah satu nilai yang disimpan di heap, dengan **seorang** pemilik. Di tempat asalnya hanya tinggal penunjuk: 8 bait pada komputer 64-bit untuk mana-mana struct biasa seperti `Nod`, walau sebesar mana pun isinya. Jadi nod boleh "mengandungi" nod seterusnya tanpa menjadi besar tanpa had.

`Option<Box<Nod>>` dibaca: mungkin ada nod seterusnya, dan jika ada, **saya** pemiliknya.

Masalahnya bermula apabila anda mahu memindahkan pemilikan itu. `self.kepala` berada di belakang `&mut self`. Anda tidak boleh mengambilnya dan meninggalkan lubang. `take()` mengambil isinya dan meninggalkan `None`:

```rust
fn main() {
    let mut kepala = Some(Box::new(10));

    let lama = kepala.take();
    println!("{kepala:?} {lama:?}");

    kepala = Some(Box::new(20));
    println!("{kepala:?} {lama:?}");
}
```

```text
None Some(10)
Some(20) Some(10)
```

Baca semula `tolak` dalam Senario dengan itu:

```text
sebelum              kepala ──▶ [20|•]──▶[10|None]

lama = take()        kepala = None        lama ──▶ [20|•]──▶[10|None]

kepala = Some(baru)  kepala ──▶ [30|•]──▶[20|•]──▶[10|None]
                                  └─ seterusnya: lama
```

Tiada nod disalin. Hanya satu nod baru dibuat, dan satu penunjuk berpindah. `ambil` ialah perkara yang sama secara terbalik.

`tolak` dan `ambil` di hujung yang sama bermaksud yang terakhir masuk, pertama keluar: ini sebuah **stack**. `Vec` dengan `push` dan `pop` sudah melakukannya, dengan kurang kod.

---

# BAB 2: Berjalan 🚶

Untuk **membaca**, pinjam. `as_deref()` menukar `Option<Box<Nod>>` yang dipinjam kepada `Option<&Nod>`, dan `kini` hanyalah penunjuk yang bergerak:

```rust
struct Nod {
    nilai: i32,
    seterusnya: Option<Box<Nod>>,
}

#[derive(Default)]
struct Senarai {
    kepala: Option<Box<Nod>>,
}

impl Senarai {
    fn tolak(&mut self, nilai: i32) {
        let lama = self.kepala.take();
        self.kepala = Some(Box::new(Nod { nilai, seterusnya: lama }));
    }

    fn semua(&self) -> Vec<i32> {
        let mut v = Vec::new();
        let mut kini = self.kepala.as_deref();
        while let Some(nod) = kini {
            v.push(nod.nilai);
            kini = nod.seterusnya.as_deref();
        }
        v
    }

    fn gandakan(&mut self) {
        let mut kini = self.kepala.as_deref_mut();
        while let Some(nod) = kini {
            nod.nilai *= 2;
            kini = nod.seterusnya.as_deref_mut();
        }
    }

    /// Balikkan di tempat: setiap nod dipindahkan, tiada yang disalin.
    fn balikkan(&mut self) {
        let mut baki = self.kepala.take();
        while let Some(mut nod) = baki {
            baki = nod.seterusnya.take();
            nod.seterusnya = self.kepala.take();
            self.kepala = Some(nod);
        }
    }

    fn buang(&mut self, nilai: i32) {
        let mut kini = &mut self.kepala;
        loop {
            match kini {
                None => break,
                Some(nod) if nod.nilai == nilai => *kini = nod.seterusnya.take(),
                Some(nod) => kini = &mut nod.seterusnya,
            }
        }
    }
}

fn main() {
    let mut s = Senarai::default();
    for n in [3, 1, 3, 3, 2, 3] {
        s.tolak(n);
    }
    println!("{:?}", s.semua());
    s.buang(3);
    println!("{:?}", s.semua());
    s.balikkan();
    s.gandakan();
    println!("{:?}", s.semua());
}
```

```text
[3, 2, 3, 3, 1, 3]
[2, 1]
[2, 4]
```

Tiga cara memegang tempat semasa, dan setiap satu untuk kerja yang berlainan:

| `kini` ialah | Daripada | Untuk |
|---|---|---|
| `Option<&Nod>` | `as_deref()` | membaca |
| `Option<&mut Nod>` | `as_deref_mut()` | mengubah isi nod |
| `&mut Option<Box<Nod>>` | `&mut self.kepala` | mengubah **rantai** itu sendiri |

Yang ketiga ialah kunci kepada `buang`. `kini` tidak menunjuk ke nod, tetapi ke **pautan yang menuju** ke nod itu. Jadi membuang nod pertama, nod tengah dan nod terakhir ialah kod yang sama. Dalam banyak bahasa, "nod pertama" memerlukan kes khas.

⚠️ Selepas membuang, `kini` **tidak** bergerak. Pautan yang sama kini menunjuk ke nod yang baru, dan nod itu mungkin perlu dibuang juga. Itu sebabnya dua 3 yang bersebelahan hilang.

---

# BAB 3: Buang dengan Gelung 🧹

Sekarang Senario. Rust membuang nod secara rekursif kerana itulah yang tertulis dalam struct: nod memiliki nod. Untuk rantai yang panjang, anda tulis `Drop` sendiri, sebagai gelung:

```rust
struct Nod {
    nilai: u32,
    seterusnya: Option<Box<Nod>>,
}

#[derive(Default)]
struct Senarai {
    kepala: Option<Box<Nod>>,
}

impl Senarai {
    fn tolak(&mut self, nilai: u32) {
        let lama = self.kepala.take();
        self.kepala = Some(Box::new(Nod { nilai, seterusnya: lama }));
    }
}

impl Drop for Senarai {
    fn drop(&mut self) {
        let mut kini = self.kepala.take();
        while let Some(mut nod) = kini {
            kini = nod.seterusnya.take();
        } // nod dibuang di sini, dan ia sudah tidak memiliki sesiapa
    }
}

fn main() {
    let mut s = Senarai::default();
    for rekod in 1..=1_000_000 {
        s.tolak(rekod);
    }
    println!("siap, rekod terakhir: {:?}", s.kepala.as_ref().map(|n| n.nilai));
    drop(s);
    println!("dan benar-benar siap");
}
```

```text
siap, rekod terakhir: Some(1000000)
dan benar-benar siap
```

`take()` memutuskan setiap nod daripada yang seterusnya **sebelum** ia dibuang. Stack tidak pernah lebih dalam daripada satu nod.

**Bukan `Drop` sahaja.** `#[derive(Clone)]` pada `Nod` juga rekursif, dan senarai sejuta nod yang di-`clone` mati dengan cara yang sama. Apa-apa yang mengikut `Box` ke dalam `Box` membawa risiko ini.

**Pokok pula?** Kedalamannya yang penting, bukan bilangannya. Pokok yang seimbang dengan sejuta nod hanya kira-kira 20 tingkat. Pokok yang condong ke satu arah ialah linked list yang menyamar.

💡 `LinkedList` dalam std sudah melakukannya dengan betul: sejuta item dibuang tanpa masalah.

---

# BAB 4: Dua Hala 🔁

Untuk berjalan ke depan dan ke belakang, setiap nod perlukan `sebelum` dan `selepas`. Sekarang setiap nod ditunjuk oleh **dua** jiran, sedangkan `Box` hanya ada seorang pemilik.

## Rc ke Dua-dua Arah: Bocor

`Rc` membenarkan beberapa pemilik, jadi inilah percubaan pertama kebanyakan orang:

```rust
use std::cell::RefCell;
use std::rc::Rc;

struct Stesen {
    nama: &'static str,
    selepas: RefCell<Option<Rc<Stesen>>>,
    sebelum: RefCell<Option<Rc<Stesen>>>,
}

impl Drop for Stesen {
    fn drop(&mut self) {
        println!("{} dibuang", self.nama);
    }
}

fn stesen(nama: &'static str) -> Rc<Stesen> {
    Rc::new(Stesen { nama, selepas: RefCell::new(None), sebelum: RefCell::new(None) })
}

fn main() {
    {
        let a = stesen("Kajang");
        let b = stesen("Bangi");
        *a.selepas.borrow_mut() = Some(Rc::clone(&b));
        *b.sebelum.borrow_mut() = Some(Rc::clone(&a));
        println!("{} ada {} pemilik", a.nama, Rc::strong_count(&a));
    }
    println!("tamat");
}
```

```text
Kajang ada 2 pemilik
tamat
```

Di mana "dibuang"? Tiada. A dimiliki oleh B, dan B dimiliki oleh A. Kiraannya tidak pernah sampai sifar, dan kedua-duanya kekal dalam ingatan sehingga program tamat. PHP ada pengutip yang mencari bulatan seperti ini. `Rc` tidak ada.

`Weak` untuk arah ke belakang memutuskan bulatan itu: [Smart Pointers](smart_pointers.md). Tetapi rantai `Rc` ke depan masih dibuang secara rekursif, jadi senarai yang panjang membawa anda kembali ke Senario.

## Vec dan Index

Cara yang praktikal: semua nod tinggal dalam satu `Vec`, dan pautannya ialah **nombor**.

```rust
struct Lagu {
    tajuk: &'static str,
    sebelum: Option<usize>,
    selepas: Option<usize>,
}

fn main() {
    let mut lagu = vec![
        Lagu { tajuk: "Hujan", sebelum: None, selepas: Some(1) },
        Lagu { tajuk: "Senja", sebelum: Some(0), selepas: Some(2) },
        Lagu { tajuk: "Pagi", sebelum: Some(1), selepas: None },
    ];

    // Keluarkan "Senja" daripada rantai: kenalkan jiran-jirannya
    let (a, b) = (lagu[1].sebelum, lagu[1].selepas);
    if let Some(a) = a {
        lagu[a].selepas = b;
    }
    if let Some(b) = b {
        lagu[b].sebelum = a;
    }

    let mut kini = Some(2); // dari belakang
    while let Some(i) = kini {
        println!("{}", lagu[i].tajuk);
        kini = lagu[i].sebelum;
    }
    println!("masih dalam Vec: {}", lagu.len());
}
```

```text
Pagi
Hujan
masih dalam Vec: 3
```

`Vec` ialah pemilik tunggal. Nombor tidak memiliki apa-apa, jadi tiada bulatan, tiada `RefCell`, dan membuangnya tidak rekursif.

⚠️ **Harganya:** borrow checker menjaga rujukan, bukan nombor. "Senja" masih berada di slot 1. Jika anda memberikan slot itu kepada lagu lain, sesiapa yang masih menyimpan nombor 1 akan membaca lagu yang **salah**, tanpa panic dan tanpa ralat. Itulah bug dalam makmal nanti.

---

# BAB 5: LinkedList dalam std 📚

`std::collections::LinkedList` ialah senarai dua hala yang sudah siap, dan selamat dibuang:

```rust
use std::collections::LinkedList;

fn main() {
    let mut pagi = LinkedList::from(["Ali", "Mei"]);
    let mut petang = LinkedList::from(["Siti", "Raj"]);

    pagi.append(&mut petang); // sambung; petang menjadi kosong
    println!("{pagi:?} {}", petang.len());

    let selebihnya = pagi.split_off(1);
    println!("{pagi:?} {selebihnya:?}");

    pagi.push_front("Zara");
    println!("{:?} {:?}", pagi.front(), pagi.back());
}
```

```text
["Ali", "Mei", "Siti", "Raj"] 0
["Ali"] ["Mei", "Siti", "Raj"]
Some("Zara") Some("Ali")
```

| Mahu | Dalam Rust 1.100 stabil |
|---|---|
| dua hujung: `push_*`, `pop_*`, `front`, `back` | ✅ O(1) |
| `append` seluruh senarai | ✅ O(1) |
| `split_off(i)` | ✅ tetapi berjalan ke `i` dahulu |
| buang mengikut syarat | ✅ `extract_if`; `retain` belum stabil |
| `l[i]`, `insert(i, x)` | ❌ tiada |
| `remove(i)` | ❌ belum stabil |
| berhenti di tengah dan menyisip di situ (*cursor*) | ❌ belum stabil |

Baris terakhir itu penting. Cursor ialah **sebab** orang memilih linked list, dan ia yang tiada.

---

# BAB 6: Bila Ia Berbaloi ⚖️

1,000,000 `u64`, `--release`, satu PC, masa terbaik:

| Kerja | `LinkedList` | Saingan |
|---|---|---|
| sambung dua senarai, sejuta setiap satu | **bawah 1 µs** | `Vec`: kira-kira 5 ms (termasuk membesarkan ruang) |
| jumlahkan semua | 7 ms | `Vec`: **0.3 ms** |
| giliran: 100 menunggu, sejuta masuk dan keluar | 55 ms | `VecDeque`: **2.3 ms** |

Satu kemenangan yang sangat besar, untuk satu kerja yang jarang dibuat. Selebihnya, ia kalah pada **setiap** langkah: setiap nod ialah satu peruntukan ingatan, dan setiap langkah ialah satu lompatan ke tempat lain.

"O(1) sisip di tengah" hanya mengira **penyisipan**. Mencari tengah itu O(n), dan `Vec` menang di situ juga: [Collections](collection.md#bab-7-kos-teori-dan-ukuran-) ada ukurannya.

| Anda mahu | Guna |
|---|---|
| stack | `Vec` |
| giliran, dua hujung | `VecDeque`: [Queue](queue_operations.md) |
| buang di tengah tanpa kisah susunan | `Vec::swap_remove` |
| susunan yang kerap berubah, dan carian mengikut kunci | nod dalam `Vec` + `HashMap` (makmal) |
| undur dan maju | dua `Vec` (di bawah) |
| menyambung senarai yang besar, berulang kali | `LinkedList` |

## Undur dan Maju: Dua Vec

Sejarah pelayar web sering diajar sebagai linked list dua hala. Dua stack lebih mudah:

```rust
use std::mem;

struct Sejarah {
    undur: Vec<String>,
    kini: String,
    maju: Vec<String>,
}

impl Sejarah {
    fn lawat(&mut self, laman: &str) {
        let lama = mem::replace(&mut self.kini, laman.to_string());
        self.undur.push(lama);
        self.maju.clear(); // cabang baru: "maju" yang lama tidak bermakna lagi
    }

    fn undur(&mut self) {
        if let Some(laman) = self.undur.pop() {
            self.maju.push(mem::replace(&mut self.kini, laman));
        }
    }

    fn maju(&mut self) {
        if let Some(laman) = self.maju.pop() {
            self.undur.push(mem::replace(&mut self.kini, laman));
        }
    }
}

fn main() {
    let mut s = Sejarah { undur: vec![], kini: "utama".to_string(), maju: vec![] };
    s.lawat("berita");
    s.lawat("sukan");
    s.undur();
    s.undur();
    s.undur(); // sudah di permulaan: tiada apa berlaku
    println!("{}", s.kini);
    s.maju();
    println!("{}", s.kini);
    s.lawat("cuaca");
    s.maju(); // sudah dikosongkan
    println!("{} {:?}", s.kini, s.undur);
}
```

```text
utama
berita
cuaca ["utama", "berita"]
```

Corak yang sama untuk undo/redo: [Design Patterns](design_patterns.md).

---

# 🔬 Di Bawah Tabir

- **`Option<Box<Nod>>` juga 8 bait.** `Box` tidak pernah null, jadi Rust menggunakan nilai null untuk mewakili `None`. Tiada ruang tambahan.
- **Kos setiap item.** `Vec<i32>`: 4 bait. Nod sehala di atas dengan `i32`: 16 bait (4 untuk nilai, 8 untuk penunjuk, 4 untuk penjajaran), campur rekod pengurus ingatan untuk setiap satu.
- **Kenapa berjalan itu perlahan.** CPU membaca ingatan dalam blok dan meneka blok yang seterusnya. Dalam `Vec`, item seterusnya biasanya sudah tiba. Dalam rantai, alamatnya hanya diketahui selepas nod semasa dibaca.
- **Stack bukan heap.** Senarai anda tinggal di heap yang besar. Yang habis ialah stack, tempat panggilan fungsi bertindih. Saiznya biasanya 1 MB untuk thread utama di Windows, 8 MB di Linux, dan 2 MB untuk thread yang dibuat dengan `std::thread`.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: nod di dalam nod

```rust,compile_fail,E0072
struct Nod {
    nilai: i32,
    seterusnya: Option<Nod>,
}

fn main() {
    let n = Nod { nilai: 1, seterusnya: None };
    println!("{}", n.nilai);
}
```

```text
error[E0072]: recursive type `Nod` has infinite size
```

**Kenapa:** nod mengandungi nod, yang mengandungi nod, tanpa henti. **Betulkan:** `Option<Box<Nod>>`. Ralat ini dihuraikan dalam [Smart Pointers](smart_pointers.md#ralat-1-e0072--jenis-rekursif-tanpa-indirection).

## Ralat 2: mengambil kepala tanpa `take()`

```rust,compile_fail,E0507
struct Nod {
    nilai: i32,
    seterusnya: Option<Box<Nod>>,
}

struct Senarai {
    kepala: Option<Box<Nod>>,
}

impl Senarai {
    fn tolak(&mut self, nilai: i32) {
        let baru = Nod { nilai, seterusnya: self.kepala };
        self.kepala = Some(Box::new(baru));
    }
}

fn main() {
    let mut s = Senarai { kepala: None };
    s.tolak(1);
    println!("{}", s.kepala.is_some());
}
```

```text
error[E0507]: cannot move out of `self.kepala` which is behind a mutable reference
   |
12 |         let baru = Nod { nilai, seterusnya: self.kepala };
   |                                             ^^^^^^^^^^^ move occurs because `self.kepala` has type `Option<Box<Nod>>`, which does not implement the `Copy` trait
   |
note: if `Nod` implemented `Clone`, you could clone the value
```

**Kenapa:** walaupun anda mengisinya semula pada baris berikutnya, `self` tidak boleh ada lubang walau seketika. **Betulkan:** `self.kepala.take()`.

⚠️ **Jangan ikut nota itu.** Dengan `Clone`, `self.kepala.clone()` compile dan jawapannya betul, tetapi setiap `tolak` menyalin **seluruh** senarai. 2,000 `tolak` pada PC ini, binaan debug: 0.2 ms dengan `take()`, 510 ms dengan `clone()`.

## Ralat 3: berjalan dengan memindahkan

```rust,compile_fail,E0507
struct Nod {
    seterusnya: Option<Box<Nod>>,
}

struct Senarai {
    kepala: Option<Box<Nod>>,
}

fn panjang(s: &Senarai) -> usize {
    let mut n = 0;
    let mut kini = s.kepala;
    while let Some(nod) = kini {
        n += 1;
        kini = nod.seterusnya;
    }
    n
}

fn main() {
    println!("{}", panjang(&Senarai { kepala: None }));
}
```

```text
error[E0507]: cannot move out of `s.kepala` which is behind a shared reference
   |
11 |     let mut kini = s.kepala;
   |                    ^^^^^^^^ move occurs because `s.kepala` has type `Option<Box<Nod>>`, which does not implement the `Copy` trait
   |
help: consider borrowing here
   |
11 |     let mut kini = &s.kepala;
   |                    +
```

**Kenapa:** `kini` mahu memiliki nod yang hanya dipinjam. **Betulkan:** `s.kepala.as_deref()` dan `nod.seterusnya.as_deref()`. Cadangan compiler (`&`) juga betul, asalkan anda menulis `&nod.seterusnya` di dalam gelung.

## Ralat 4: membuang nod sambil berjalan

```rust,compile_fail,E0506
struct Nod {
    nilai: i32,
    seterusnya: Option<Box<Nod>>,
}

struct Senarai {
    kepala: Option<Box<Nod>>,
}

impl Senarai {
    fn buang(&mut self, x: i32) {
        let mut kini = &mut self.kepala;
        while let Some(nod) = kini {
            if nod.nilai == x {
                *kini = nod.seterusnya.take();
            } else {
                kini = &mut nod.seterusnya;
            }
        }
    }
}

fn main() {
    let mut s = Senarai { kepala: None };
    s.buang(1);
    println!("{}", s.kepala.is_some());
}
```

```text
error[E0506]: cannot assign to `*kini` because it is borrowed
   |
13 |         while let Some(nod) = kini {
   |                        --- `*kini` is borrowed here
14 |             if nod.nilai == x {
15 |                 *kini = nod.seterusnya.take();
   |                 ^^^^^
```

**Kenapa:** kedua-dua cabang berkongsi `nod` yang sama. Cabang `else` menyimpannya ke dalam `kini` untuk pusingan seterusnya, jadi pinjaman itu mesti hidup lama, dan compiler mengenakannya pada cabang `if` juga. **Betulkan:** `loop` dan `match` dengan guard, seperti `buang` dalam [Bab 2](#bab-2-berjalan-). Setiap lengan membuat pinjamannya sendiri.

## Ralat 5: `remove` pada `LinkedList`

```rust,compile_fail,E0658
use std::collections::LinkedList;

fn main() {
    let mut l = LinkedList::from([1, 2, 4]);
    l.remove(1);
}
```

```text
error[E0658]: use of unstable library feature `linked_list_remove`
  |
5 |     l.remove(1);
  |       ^^^^^^
  |
  = note: see issue #69210 <https://github.com/rust-lang/rust/issues/69210> for more information
```

**Kenapa:** ia wujud dalam dokumentasi, tetapi hanya untuk nightly. **Betulkan:** mengikut nilai, `l.extract_if(|x| *x == 2).for_each(drop)`. Mengikut kedudukan, soalan yang lebih baik ialah kenapa ini bukan `Vec`.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`l[0]` pada `LinkedList`? | `E0608`. `l.iter().nth(i)` ada, dan ia berjalan dari permulaan. |
| …`l.insert(1, x)`? | `E0599`. Tiada langsung. |
| …saya tulis `impl Drop for Nod`, kemudian alihkan `nod.seterusnya` keluar? | `E0509`. Guna `nod.seterusnya.take()`, atau letak `Drop` pada `Senarai` sahaja. Selepas itu, `s.kepala` pula yang tidak boleh dialihkan keluar: guna `s.kepala.take()`. |
| …saya tulis `extract_if(…)` tanpa menghabiskannya? | Ia malas, dan item kekal. `.for_each(drop)` menghabiskannya. |
| …saya perlukan `tolak` di **belakang** senarai sehala? | Berjalan ke hujung setiap kali, O(n). Ini tempat `VecDeque`. |
| …saya mahu menulisnya dengan penunjuk mentah (`*mut`)? | std melakukannya, dengan `unsafe`. Baca [Unsafe](unsafe_rust.md) dahulu, dan fikir semula. |

---

# 🏗️ Makmal: Cache LRU

Kedai menyimpan harga dalam cache dengan ruang untuk **tiga** barang. Apabila penuh, yang paling lama tidak digunakan dibuang (*least recently used*). Pelanggan bertanya harga roti, 180 sen, dan sistem menjawab **700**.

700 ialah harga nasi.

Setiap nod tinggal dalam `Vec`, dan pautannya ialah index, seperti [Bab 4](#vec-dan-index). `HashMap` memberitahu di slot mana setiap kunci berada.

## Kod Permulaan

`cargo new cache`, kemudian ganti `src/main.rs`:

```rust
use std::collections::HashMap;

struct Nod {
    kunci: String,
    nilai: u32,
    sebelum: Option<usize>, // jiran ke arah depan
    selepas: Option<usize>, // jiran ke arah belakang
}

/// Cache dengan had. Depan = paling baru digunakan, belakang = paling lama.
#[derive(Default)]
struct Cache {
    had: usize,
    nod: Vec<Nod>,                  // semua nod; pautannya ialah index ke sini
    lokasi: HashMap<String, usize>, // kunci → index dalam nod
    depan: Option<usize>,
    belakang: Option<usize>,
}

impl Cache {
    fn baru(had: usize) -> Cache {
        Cache { had, ..Default::default() }
    }

    /// Keluarkan nod i daripada rantai: sambungkan jiran-jirannya.
    fn tanggal(&mut self, i: usize) {
        let (a, b) = (self.nod[i].sebelum, self.nod[i].selepas);
        match a {
            Some(a) => self.nod[a].selepas = b,
            None => self.depan = b,
        }
        if let Some(b) = b {
            self.nod[b].sebelum = a;
        }
    }

    /// Letakkan nod i, yang tidak berada dalam rantai, di depan.
    fn letak_depan(&mut self, i: usize) {
        self.nod[i].sebelum = None;
        self.nod[i].selepas = self.depan;
        match self.depan {
            Some(d) => self.nod[d].sebelum = Some(i),
            None => self.belakang = Some(i),
        }
        self.depan = Some(i);
    }

    /// Cari, dan tandakan sebagai paling baru digunakan.
    fn ambil(&mut self, kunci: &str) -> Option<u32> {
        let i = *self.lokasi.get(kunci)?;
        Some(self.nod[i].nilai)
    }

    /// Simpan atau ganti. Jika penuh, buang yang paling lama dan pulangkan kuncinya.
    fn simpan(&mut self, kunci: &str, nilai: u32) -> Option<String> {
        if let Some(&i) = self.lokasi.get(kunci) {
            self.nod[i].nilai = nilai;
            return None;
        }
        if self.nod.len() < self.had {
            let i = self.nod.len();
            self.nod.push(Nod { kunci: kunci.to_string(), nilai, sebelum: None, selepas: None });
            self.lokasi.insert(kunci.to_string(), i);
            self.letak_depan(i);
            return None;
        }
        // Penuh: guna semula nod yang dibuang
        let i = self.depan?;
        self.tanggal(i);
        let lama = std::mem::replace(&mut self.nod[i].kunci, kunci.to_string());
        self.nod[i].nilai = nilai;
        self.lokasi.insert(kunci.to_string(), i);
        self.letak_depan(i);
        Some(lama)
    }

    /// Semua kunci, dari depan ke belakang.
    fn susunan(&self) -> Vec<&str> {
        let mut v = Vec::new();
        let mut kini = self.depan;
        while let Some(i) = kini {
            assert!(v.len() < self.nod.len(), "rantai berpusing");
            v.push(self.nod[i].kunci.as_str());
            kini = self.nod[i].selepas;
        }
        v
    }

    /// Semua kunci, dari belakang ke depan.
    fn terbalik(&self) -> Vec<&str> {
        let mut v = Vec::new();
        let mut kini = self.belakang;
        while let Some(i) = kini {
            assert!(v.len() < self.nod.len(), "rantai berpusing");
            v.push(self.nod[i].kunci.as_str());
            kini = self.nod[i].sebelum;
        }
        v
    }
}

fn main() {
    let mut c = Cache::baru(3);
    for (barang, sen) in [("teh", 250), ("kopi", 320), ("roti", 180)] {
        c.simpan(barang, sen);
    }
    println!("{:?}", c.susunan());
    println!("teh: {:?}", c.ambil("teh"));
    println!("{:?}", c.susunan());
    println!("dibuang: {:?}", c.simpan("nasi", 700));
    println!("kopi: {:?}", c.ambil("kopi"));
    println!("roti: {:?}", c.ambil("roti"));
    println!("{:?}", c.susunan());
    println!("{:?}", c.terbalik());
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Had 3, diisi dengan a, b, c. Susunan: c, b, a.
    fn penuh() -> Cache {
        let mut c = Cache::baru(3);
        for (kunci, nilai) in [("a", 1), ("b", 2), ("c", 3)] {
            c.simpan(kunci, nilai);
        }
        c
    }

    #[test]
    fn kosong_dan_had_sifar() {
        let mut c = Cache::baru(0);
        assert_eq!(c.simpan("a", 1), None);
        assert_eq!(c.ambil("a"), None);
        assert_eq!(c.susunan(), Vec::<&str>::new());
    }

    #[test]
    fn simpan_dan_ambil() {
        let mut c = Cache::baru(3);
        assert_eq!(c.simpan("a", 1), None);
        assert_eq!(c.ambil("a"), Some(1));
        assert_eq!(c.ambil("z"), None);
    }

    #[test]
    fn yang_baru_di_depan() {
        assert_eq!(penuh().susunan(), ["c", "b", "a"]);
        assert_eq!(penuh().terbalik(), ["a", "b", "c"]);
    }

    #[test]
    fn ambil_menjadikan_terbaru() {
        let mut c = penuh();
        c.ambil("b");
        assert_eq!(c.susunan(), ["b", "c", "a"]);
    }

    #[test]
    fn simpan_semula_menjadikan_terbaru() {
        let mut c = penuh();
        assert_eq!(c.simpan("b", 20), None);
        assert_eq!(c.susunan(), ["b", "c", "a"]);
        assert_eq!(c.ambil("b"), Some(20));
    }

    #[test]
    fn penuh_membuang_yang_paling_lama() {
        assert_eq!(penuh().simpan("d", 4), Some("a".to_string()));
    }

    #[test]
    fn yang_dibuang_sudah_tiada() {
        let mut c = penuh();
        let lama = c.simpan("d", 4).unwrap();
        assert_eq!(c.ambil(&lama), None);
        assert_eq!(c.lokasi.len(), 3);
    }

    #[test]
    fn dua_arah_sentiasa_sepadan() {
        let mut c = penuh();
        for i in [2, 1, 0] {
            // keluarkan yang di depan, di tengah, dan di belakang
            c.tanggal(i);
            c.letak_depan(i);
            let mut v = c.terbalik();
            v.reverse();
            assert_eq!(v, c.susunan());
        }
        assert_eq!(c.susunan(), ["a", "b", "c"]);
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal.

Jalankan `cargo run` juga. Cari baris `roti: Some(700)`.

## Tugasan

1. **`tanggal`**: apabila nod **terakhir** dikeluarkan, `belakang` mesti menunjuk ke jirannya.
2. **`ambil`**: yang dibaca menjadi yang paling baru.
3. **`simpan`**, kunci yang sudah ada: nilainya diganti, ia menjadi yang paling baru, dan tiada yang dibuang (`None`).
4. **`simpan`**, cache penuh: buang yang paling **lama**, bukan yang paling baru.
5. **`simpan`**, cache penuh: kunci yang dibuang tidak boleh dijumpai lagi.

Had 0 sudah betul, dan mesti kekal begitu: tiada yang disimpan, dan `simpan` memulangkan `None`.

**Output yang dijangka:**

```text
["roti", "kopi", "teh"]
teh: Some(250)
["teh", "roti", "kopi"]
dibuang: Some("kopi")
kopi: None
roti: Some(180)
["roti", "nasi", "teh"]
["teh", "nasi", "roti"]
```

<details>
<summary>💡 Petunjuk 1 — tanggal</summary>

`match a` di atasnya sudah menunjukkan bentuknya: tiada jiran di sebelah depan bermaksud `depan` berubah. Apa yang berubah apabila tiada jiran di sebelah belakang?
</details>

<details>
<summary>💡 Petunjuk 2 — ambil</summary>

Dua langkah, dan susunannya penting: keluarkan daripada rantai, **kemudian** letak di depan. Jika ujian berkata `rantai berpusing`, anda terlupa langkah pertama.
</details>

<details>
<summary>💡 Petunjuk 3 — kunci yang sudah ada</summary>

Dua langkah yang sama seperti `ambil`.
</details>

<details>
<summary>💡 Petunjuk 4 — yang paling lama</summary>

Komen pada `struct Cache` memberitahu hujung yang mana.
</details>

<details>
<summary>💡 Petunjuk 5 — 700</summary>

Slot itu digunakan semula untuk nasi. Siapa yang masih menyimpan nombor slot itu?
</details>

<details>
<summary>✅ Penyelesaian</summary>

Fungsi lain dan `main` tidak berubah.

```rust,ignore
// dalam impl Cache:
    /// Keluarkan nod i daripada rantai: sambungkan jiran-jirannya.
    fn tanggal(&mut self, i: usize) {
        let (a, b) = (self.nod[i].sebelum, self.nod[i].selepas);
        match a {
            Some(a) => self.nod[a].selepas = b,
            None => self.depan = b,
        }
        match b {
            Some(b) => self.nod[b].sebelum = a,
            None => self.belakang = a,
        }
    }

    /// Cari, dan tandakan sebagai paling baru digunakan.
    fn ambil(&mut self, kunci: &str) -> Option<u32> {
        let i = *self.lokasi.get(kunci)?;
        self.tanggal(i);
        self.letak_depan(i);
        Some(self.nod[i].nilai)
    }

    /// Simpan atau ganti. Jika penuh, buang yang paling lama dan pulangkan kuncinya.
    fn simpan(&mut self, kunci: &str, nilai: u32) -> Option<String> {
        if let Some(&i) = self.lokasi.get(kunci) {
            self.nod[i].nilai = nilai;
            self.tanggal(i);
            self.letak_depan(i);
            return None;
        }
        if self.nod.len() < self.had {
            let i = self.nod.len();
            self.nod.push(Nod { kunci: kunci.to_string(), nilai, sebelum: None, selepas: None });
            self.lokasi.insert(kunci.to_string(), i);
            self.letak_depan(i);
            return None;
        }
        // Penuh: guna semula nod yang dibuang
        let i = self.belakang?;
        self.tanggal(i);
        let lama = std::mem::replace(&mut self.nod[i].kunci, kunci.to_string());
        self.nod[i].nilai = nilai;
        self.lokasi.remove(&lama);
        self.lokasi.insert(kunci.to_string(), i);
        self.letak_depan(i);
        Some(lama)
    }
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **Index basi ialah penunjuk tergantung yang sopan.** `lokasi["roti"]` masih menunjuk ke slot yang kini milik nasi. Dalam C, itu mungkin crash. Di sini ia jawapan yang salah, dengan yakin. Rust menghalang **rujukan** basi, bukan **nombor** basi, jadi ujian mesti melakukannya.
- **Tiga tempat, satu perubahan.** Membuang satu barang bermaksud rantai, slot dan `lokasi`. Sebab itu semuanya dibuat dalam satu fungsi, dan tiada index yang keluar daripada `Cache`.
- **`tanggal` dahulu, `letak_depan` kemudian.** Tanpa `tanggal`, jirannya masih menunjuk kepadanya, dan rantai menjadi bulatan. `assert!` dalam `susunan` wujud supaya anda mendapat mesej, bukan program yang berpusing sehingga ingatan habis.
- **`self.belakang?` menjaga had 0.** Cache itu sentiasa "penuh" tetapi tiada yang boleh dibuang, jadi `?` memulangkan `None` sebelum apa-apa disimpan.
- **Slot digunakan semula**, jadi `Vec` tidak pernah melebihi had.
- **Setiap operasi menyentuh beberapa nod sahaja.** Dengan 20,000 barang, 200 `ambil` mengambil 0.04 ms (release). Versi yang mencari kunci dalam `LinkedList` dan membinanya semula setiap kali: 710 ms.

Untuk kerja sebenar, guna crate `lru`. Anda kini tahu apa yang dibuat di dalamnya, dan kenapa anda tidak mahu menulisnya dua kali.
</details>

## 🏆 Cabaran

1. Tulis `buang(&mut self, kunci: &str) -> Option<u32>`. Slotnya menjadi kosong di tengah `Vec`: simpan senarai slot kosong, dan guna semula sebelum menambah yang baru. Syarat "penuh" juga mesti berubah.
2. Cari nod **tengah** `Senarai` dalam satu perjalanan: satu penunjuk bergerak satu langkah, satu lagi dua langkah. Uji dengan 0, 1, 2 dan 5 nod.
3. Idea yang sama mengesan bulatan (algoritma Floyd). Untuk `fn berpusing(selepas: &[Option<usize>], mula: usize) -> bool`, tulis tanpa `HashSet`. Bandingkan dengan cara dalam [HashSet](hashsets.md).
4. Gabungkan dua `Senarai` yang sudah tersusun menjadi satu, dengan memindahkan nod. Tiada `Box::new`.
5. Semak kurungan yang seimbang, `"{[()]}"`, dengan sebuah stack. Tulis dengan `Vec<char>`, bukan `Senarai`, dan perhatikan betapa pendeknya.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Dengan medan baru `kosong: Vec<usize>` dalam `Cache`:

```rust,ignore
    /// Buang satu kunci, dan pulangkan nilainya.
    fn buang(&mut self, kunci: &str) -> Option<u32> {
        let i = self.lokasi.remove(kunci)?;
        self.tanggal(i);
        self.kosong.push(i);
        Some(self.nod[i].nilai)
    }
```

Dalam `simpan`, sebelum `if self.nod.len() < self.had`:

```rust,ignore
        if let Some(i) = self.kosong.pop() {
            self.nod[i].kunci = kunci.to_string();
            self.nod[i].nilai = nilai;
            self.lokasi.insert(kunci.to_string(), i);
            self.letak_depan(i);
            return None;
        }
```

```rust,ignore
    #[test]
    fn slot_kosong_digunakan_dahulu() {
        let mut c = penuh();
        assert_eq!(c.buang("b"), Some(2)); // di tengah
        assert_eq!(c.buang("b"), None);
        assert_eq!((c.susunan(), c.terbalik()), (vec!["c", "a"], vec!["a", "c"]));
        assert_eq!(c.simpan("d", 4), None); // ada ruang: tiada yang dibuang
        assert_eq!(c.nod.len(), 3); // Vec tidak membesar
        assert_eq!(c.simpan("e", 5), Some("a".to_string())); // penuh semula
    }
```

"Penuh" kini bermaksud **tiada slot kosong dan** `nod.len()` sudah mencapai had. Susunan semakan itu sendiri yang menyatakannya. Tanpa blok baru, `nod.len()` kekal 3 selepas `buang`, dan `simpan("d", 4)` membuang `a` walaupun cache ada ruang.

Jangan panggil `self.nod.remove(i)`. Ia menggerakkan semua nod selepasnya, dan setiap index dalam `sebelum`, `selepas` dan `lokasi` menjadi basi.

</details>

<details><summary>Jawapan 2</summary>

Dengan `Senarai` daripada [Bab 2](#bab-2-berjalan-):

```rust
# struct Nod {
#     nilai: i32,
#     seterusnya: Option<Box<Nod>>,
# }
#
# #[derive(Default)]
# struct Senarai {
#     kepala: Option<Box<Nod>>,
# }
#
# impl Senarai {
#     fn tolak(&mut self, nilai: i32) {
#         let lama = self.kepala.take();
#         self.kepala = Some(Box::new(Nod { nilai, seterusnya: lama }));
#     }
# }
#
impl Senarai {
    /// Nod tengah. Jika bilangannya genap, yang kedua daripada dua di tengah.
    fn tengah(&self) -> Option<i32> {
        let mut perlahan = self.kepala.as_deref();
        let mut laju = self.kepala.as_deref();
        while let Some(satu) = laju
            && let Some(dua) = satu.seterusnya.as_deref()
        {
            laju = dua.seterusnya.as_deref();
            perlahan = perlahan.and_then(|nod| nod.seterusnya.as_deref());
        }
        perlahan.map(|nod| nod.nilai)
    }
}

fn main() {
    for (bilangan, jangka) in [(0, None), (1, Some(1)), (2, Some(2)), (5, Some(3))] {
        let mut s = Senarai::default();
        for n in (1..=bilangan).rev() {
            s.tolak(n); // 1, 2, 3 ... dari depan
        }
        assert_eq!(s.tengah(), jangka, "{bilangan} nod");
    }
}
```

Apabila `laju` sampai ke hujung, `perlahan` sudah berjalan separuh. Dua penunjuk boleh memegang senarai yang sama kerana kedua-duanya hanya **membaca**. Dengan `as_deref_mut()`, compiler menolaknya. Dalam `Vec`, semua ini ialah `v.get(v.len() / 2)`.

</details>

<details><summary>Jawapan 3</summary>

```rust
fn berpusing(selepas: &[Option<usize>], mula: usize) -> bool {
    let (mut perlahan, mut laju) = (mula, mula);
    while let Some(satu) = selepas[laju]
        && let Some(dua) = selepas[satu]
        && let Some(p) = selepas[perlahan]
    {
        laju = dua;
        perlahan = p;
        if laju == perlahan {
            return true;
        }
    }
    false // laju sampai ke hujung
}

fn main() {
    let lurus = [Some(1), Some(2), None];
    let ekor = [Some(1), Some(2), Some(3), Some(1)]; // 0 → 1 → 2 → 3 → 1 ...
    assert!(!berpusing(&lurus, 0));
    assert!(berpusing(&ekor, 0));
    assert!(berpusing(&[Some(0)], 0)); // menunjuk kepada diri sendiri
}
```

Di dalam bulatan, jarak antara `laju` dan `perlahan` berkurang satu pada setiap pusingan, jadi `laju` tidak boleh melompatinya. Bandingkan **selepas** bergerak: pada permulaan kedua-duanya memang di tempat yang sama.

| | `HashSet` ([HashSet](hashsets.md#bab-4-sudah-pernah-nampak-)) | Floyd |
|---|---|---|
| ingatan | satu entri bagi setiap nod yang dilawati | dua nombor |
| jawapan | ya atau tidak, **dan** di mana | ya atau tidak |

Untuk pautan halaman atau kategori, `HashSet` lebih berguna, kerana seseorang perlu tahu di mana hendak membaikinya. Floyd berbaloi apabila rantai itu terlalu panjang untuk direkodkan.

</details>

<details><summary>Jawapan 4</summary>

```rust
# struct Nod {
#     nilai: i32,
#     seterusnya: Option<Box<Nod>>,
# }
#
# #[derive(Default)]
# struct Senarai {
#     kepala: Option<Box<Nod>>,
# }
#
# impl Senarai {
#     fn tolak(&mut self, nilai: i32) {
#         let lama = self.kepala.take();
#         self.kepala = Some(Box::new(Nod { nilai, seterusnya: lama }));
#     }
#
#     fn semua(&self) -> Vec<i32> {
#         let mut v = Vec::new();
#         let mut kini = self.kepala.as_deref();
#         while let Some(nod) = kini {
#             v.push(nod.nilai);
#             kini = nod.seterusnya.as_deref();
#         }
#         v
#     }
# }
#
fn gabung(mut x: Senarai, mut y: Senarai) -> Senarai {
    let (mut a, mut b) = (x.kepala.take(), y.kepala.take());
    let mut hasil = Senarai::default();
    let mut hujung = &mut hasil.kepala; // pautan kosong di hujung `hasil`
    while let (Some(p), Some(q)) = (&a, &b) {
        let sumber = if p.nilai <= q.nilai { &mut a } else { &mut b };
        if let Some(mut nod) = sumber.take() {
            *sumber = nod.seterusnya.take();
            hujung = &mut hujung.insert(nod).seterusnya;
        }
    }
    *hujung = a.or(b); // baki satu senarai, disambung sekali gus
    hasil
}

fn senarai(tersusun: &[i32]) -> Senarai {
    let mut s = Senarai::default();
    for n in tersusun.iter().rev() {
        s.tolak(*n);
    }
    s
}

fn main() {
    let s = gabung(senarai(&[1, 4, 4, 9]), senarai(&[2, 4]));
    assert_eq!(s.semua(), [1, 2, 4, 4, 4, 9]);
    assert_eq!(gabung(senarai(&[]), senarai(&[7])).semua(), [7]);
    assert_eq!(gabung(senarai(&[]), senarai(&[])).semua(), []);
}
```

`hujung` ialah cara ketiga dalam jadual [Bab 2](#bab-2-berjalan-): ia memegang **pautan**, bukan nod, jadi nod pertama tidak perlu kes khas. Setiap `take()` memindahkan pemilikan `Box`, dan nod itu kekal di alamat heap yang sama.

`<=` dan bukan `<`: jika nilainya sama, nod daripada senarai pertama didahulukan, seperti `sort` yang stabil. `x.kepala.take()`, bukan `x.kepala`, supaya ia masih compile dengan `Drop` daripada [Bab 3](#bab-3-buang-dengan-gelung-).

</details>

<details><summary>Jawapan 5</summary>

```rust
fn seimbang(teks: &str) -> bool {
    let mut stack: Vec<char> = Vec::new(); // penutup yang masih ditunggu
    for c in teks.chars() {
        match c {
            '(' => stack.push(')'),
            '[' => stack.push(']'),
            '{' => stack.push('}'),
            ')' | ']' | '}' if stack.pop() != Some(c) => return false,
            _ => {}
        }
    }
    stack.is_empty()
}

fn main() {
    for baik in ["", "{[()]}", "f(a[0]) { }"] {
        assert!(seimbang(baik), "{baik}");
    }
    for rosak in ["([)]", "(", ")", "(]"] {
        assert!(!seimbang(rosak), "{rosak}");
    }
}
```

Simpan **penutup yang ditunggu**, bukan pembukanya. Penutup kemudian hanya perlu dibandingkan dengan yang di atas. Dua kes yang sering terlupa: `")"`, apabila `pop()` memberi `None`, dan `"("`, yang hanya ditangkap oleh `is_empty()` di hujung.

`push`, `pop` dan `is_empty` sudah ada dalam `Vec`. Dengan `Senarai`, anda menulis ketiga-tiganya dahulu, dan setiap kurungan memerlukan satu peruntukan heap.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Pekerja mengambil kerja dari depan, dan kerja baru masuk di belakang. Biasanya 100 menunggu. Yang mana?

- A) `Vec`  B) `VecDeque`  C) `LinkedList`  D) `Senarai` dalam bab ini

<details><summary>Jawapan</summary>

**B.** Kedua-dua hujung O(1), dan itemnya bersebelahan dalam ingatan. C juga O(1), tetapi kira-kira 20 kali lebih perlahan dalam ukuran Bab 6. A menggerakkan semua item setiap kali mengambil dari depan. D hanya cepat di satu hujung.
</details>

**2. Ramal output.**

```rust
fn main() {
    let mut a = Some(Box::new(5));
    let b = a.take();
    let c = a.take();
    a = Some(Box::new(7));
    println!("{a:?} {b:?} {c:?}");
}
```

<details><summary>Jawapan</summary>

`Some(7) Some(5) None`. `take()` pertama mengambil 5 dan meninggalkan `None`. `take()` kedua mengambil `None` itu. Tiada panic.
</details>

**3. Cari bug.** Ujian `assert_eq!(s.panjang(), 3)` lulus.

```rust,ignore
fn panjang(&mut self) -> usize {
    let mut n = 0;
    while let Some(nod) = self.kepala.take() {
        self.kepala = nod.seterusnya;
        n += 1;
    }
    n
}
```

<details><summary>Jawapan</summary>

Ia mengira dengan betul, dan **mengosongkan** senarai itu. Panggilan kedua memberi 0. Petunjuknya ialah `&mut self` pada fungsi yang sepatutnya hanya membaca. Guna `&self` dan `as_deref()`; maka compiler tidak akan membenarkan `take()` langsung.
</details>

**4. Betulkan.** Server menyimpan senarai dua hala dengan `Rc` untuk `sebelum` dan `selepas`. Senarai dibina dan dibuang bagi setiap permintaan. Ingatan naik sepanjang hari.

<details><summary>Jawapan</summary>

Setiap pasangan jiran saling memiliki, jadi tiada yang dibuang. Nod dalam `Vec` dengan index menyelesaikannya, dan `Vec` dibuang sekali gus. `Weak` untuk `sebelum` juga memutuskan bulatan, tetapi senarai yang panjang masih dibuang secara rekursif. Dan tanya dahulu: adakah `VecDeque` sudah cukup?
</details>

**5. Terangkan.** Menyisip di tengah `Vec` dan `LinkedList` kedua-duanya O(n) tanpa cursor. Kenapa `Vec` jauh lebih laju?

<details><summary>Jawapan</summary>

n itu kerja yang berlainan. `Vec` menggerakkan satu blok ingatan yang bersebelahan, dan CPU sangat baik dalam hal itu. `LinkedList` mengikut penunjuk satu demi satu, dan setiap alamat hanya diketahui selepas nod sebelumnya dibaca. Big-O menyembunyikan kos setiap langkah.
</details>

**6. Senario.** Rakan anda menambah `fn slot(&self, kunci: &str) -> Option<usize>` pada `Cache`, supaya kod lain boleh menyimpan nombor itu dan "melangkau carian HashMap". Ujiannya lulus. Apa nasihat anda?

<details><summary>Jawapan</summary>

Jangan. Slot itu mungkin diberikan kepada barang lain sebelum nombor itu digunakan, dan jawapannya akan menjadi 700 sekali lagi. Ujian lulus kerana ia tidak mengisi cache selepas mengambil nombor itu. Jika pemegang luar benar-benar diperlukan, simpan nombor **versi** bersama setiap slot dan semak kedua-duanya; crate `slotmap` melakukannya.
</details>

---

# 📌 Intipati

- `Option<Box<Nod>>` ialah pautan. `take()` memindahkannya tanpa meninggalkan lubang.
- `as_deref()` untuk membaca, `&mut Option<Box<Nod>>` untuk mengubah rantai.
- Rantai yang panjang dibuang secara rekursif, dan stack habis. Tulis `Drop` sebagai gelung. Uji dengan sejuta, bukan sepuluh.
- `Rc` ke dua-dua arah bocor. Guna `Vec` dan index, dan jaga index yang basi.
- `LinkedList` menang untuk `append`. Untuk giliran, `VecDeque`. Untuk hampir semua yang lain, `Vec`.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Queue](queue_operations.md) | **Seterusnya:** `VecDeque`, dan giliran antara thread |
| [Smart Pointers](smart_pointers.md) | `Box`, `Rc` dan `Weak` secara mendalam |
| [Collections](collection.md) | Ukuran, dan memilih collection |
| [HashMap](hashmap.md) | `lokasi` dalam makmal, dan reka bentuk kunci |
| [Design Patterns](design_patterns.md) | Undo/redo |

---

# 📋 Rujukan Pantas: Linked List

| Mahu | Tulis |
|---|---|
| pautan | `Option<Box<Nod>>` |
| ambil isi, tinggalkan `None` | `self.kepala.take()` |
| berjalan, baca | `let mut kini = self.kepala.as_deref();` |
| berjalan, ubah isi | `let mut kini = self.kepala.as_deref_mut();` |
| berjalan, ubah rantai | `let mut kini = &mut self.kepala;` dengan `loop` + `match` |
| buang tanpa rekursi | `while let Some(mut nod) = kini { kini = nod.seterusnya.take(); }` |
| dua hala | `Vec<Nod>` dengan `Option<usize>` |
| sambung (`LinkedList`) | `a.append(&mut b)`; `b` menjadi kosong |
| potong (`LinkedList`) | `let b = a.split_off(i)`; panic jika `i > len` |
| buang ikut syarat (`LinkedList`) | `l.extract_if(\|x\| …).for_each(drop)` |

---

*Program itu sudah siap. Ia cuma tidak tahu bagaimana untuk berhenti.* 🦀
