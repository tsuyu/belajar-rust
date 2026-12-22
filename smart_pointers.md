# 🧠 Smart Pointers: Siapa Pemilik Terakhir?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md), [Trait System](trait_system.md)
>
> 🎯 **Anda akan boleh:**
> - pilih antara `Box`, `Rc`, `Arc` dan `Weak` dengan bertanya siapa pemilik terakhir
> - kesan kebocoran kitaran `Rc`, dan putuskannya dengan `Weak`
> - ubah atau ambil semula isi `Rc` dengan `get_mut`, `make_mut` dan `try_unwrap`
> - elak array besar melalui stack semasa `Box::new`
> - tangguhkan salinan dengan `Cow`, dan tulis `Deref` serta guard sendiri
> - baca dan betulkan 5 ralat smart pointer yang biasa
>
> ➡️ **Seterusnya:** [Interior Mutability](interior_mutability.md) · 🔗 **Berkaitan:** [Interior Mutability](interior_mutability.md), [Rust Ownership Decision Tree](rust_ownership_tree.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `Box`, `Rc`, `Arc`, `Weak`, `Cow` dan `Deref`: siapa memiliki nilai, dan berapa ramai.
> Mengubah nilai yang dikongsi → [Interior Mutability](interior_mutability.md). Bila nilai dibuang → [Drop & Lifecycle](drop_lifecycle.md). Thread → [Multithreading](multithreading.md). Senarai berantai → [Linked List](linkedlists.md).
>
> Output daripada rustc 1.100.1, edition 2024, Windows 11 64-bit. Program yang lengkap juga dijalankan pada Ubuntu. Masa diukur pada satu PC, jadi nombor anda akan berbeza.

---

## 🎬 Senario: Bilik yang Tidak Pernah Ditutup

Sistem mesyuarat dalam talian. Bilik menyimpan senarai ahli. Ahli menyimpan biliknya. Kedua-duanya perlu, jadi kedua-duanya `Rc`. (`RefCell` membolehkan senarai itu diubah melalui `&`: [bab seterusnya](interior_mutability.md). `AtomicU32` di sini hanyalah kaunter global.)

```rust
use std::cell::RefCell;
use std::rc::Rc;
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};

static TERBUKA: AtomicU32 = AtomicU32::new(0);

struct Bilik {
    no: u32,
    ahli: RefCell<Vec<Rc<Ahli>>>,
}

struct Ahli {
    nama: &'static str,
    bilik: Rc<Bilik>,
}

impl Drop for Bilik {
    fn drop(&mut self) {
        TERBUKA.fetch_sub(1, Relaxed);
    }
}

fn mesyuarat(no: u32, nama: &[&'static str]) -> Vec<String> {
    TERBUKA.fetch_add(1, Relaxed);
    let bilik = Rc::new(Bilik { no, ahli: RefCell::default() });
    for nama in nama {
        let ahli = Rc::new(Ahli { nama, bilik: Rc::clone(&bilik) });
        bilik.ahli.borrow_mut().push(ahli);
    }
    bilik.ahli.borrow().iter().map(|a| format!("{} di bilik {}", a.nama, a.bilik.no)).collect()
} // mesyuarat tamat: `bilik` keluar daripada skop

fn main() {
    mesyuarat(0, &[]);
    println!("ujian: {} bilik terbuka", TERBUKA.load(Relaxed));

    println!("{:?}", mesyuarat(1, &["Aina", "Badrul"]));
    for no in 2..=10_000 {
        mesyuarat(no, &["Aina", "Badrul"]);
    }
    println!("sebulan: {} bilik terbuka", TERBUKA.load(Relaxed));
}
```

```text
ujian: 0 bilik terbuka
["Aina di bilik 1", "Badrul di bilik 1"]
sebulan: 10000 bilik terbuka
```

Ujian menggunakan bilik kosong, dan bilik kosong ditutup dengan betul. Dalam production, **tiada satu pun** bilik ditutup. Tiada ralat, tiada panic. Memori hanya naik, sehingga pelayan dimulakan semula.

Bilik memiliki ahli. Ahli memiliki bilik. Apabila fungsi tamat, masing-masing masih ada pemilik: satu sama lain.

Setiap smart pointer menjawab soalan yang sama: **siapa pemilik nilai ini, dan siapa hanya mengenalinya?** Kod di atas tersilap pada satu jenis. Ahli patut *mengenali* biliknya, bukan memilikinya.

> 🐘 **Dari PHP:** PHP juga mengira rujukan, tetapi ia mempunyai pengutip yang mencari bulatan. Kami membina bentuk yang sama 20,000 kali dalam PHP 8.3: tidak pernah lebih 5,001 bilik hidup serentak. `Rc` tidak mempunyai pengutip. Lagi pun, skrip PHP biasa mati selepas satu permintaan. Pelayan Rust hidup berbulan-bulan.

## 🤔 Fikir Dulu

1. `Rc::clone(&a)` pada `Vec` dengan sejuta elemen. Berapa bait disalin?
2. `Box::new([0u8; 4_000_000])` meletakkan array di heap. Adakah ia pernah menyentuh stack?
3. Nilai dalam `Rc` sudah dibuang, tetapi satu `Weak` masih ada. Adakah memorinya sudah dipulangkan?

<details>
<summary>💡 Jawapan</summary>

1. Lapan: satu penunjuk. Kiraannya naik satu. [Bab 2](#bab-2-rct--banyak-pemilik-).
2. Ya, dan program boleh mati di situ. [Bab 1](#data-besar-perangkap-boxnew).
3. Belum tentu. [Bab 6](#weak-menahan-bloknya).
</details>

## 🗺️ Visual: Milik atau Kenal

```text
  Box<T>    satu pemilik             [b] ──────► ( T )

  Rc<T>     beberapa pemilik         [a] ──────► ┌─────────────┐
            satu thread              [b] ──────► │ strong: 2   │
                                     [w] ┄┄┄┄┄►  │ weak:   1   │
  Weak<T>   kenal, bukan pemilik                 │ T           │
                                                 └─────────────┘
                                     strong sampai 0 → T dibuang
                                     w kini menjawab None

  BOCOR                              BETUL
  ┌───────┐ ─────► ┌──────┐          ┌───────┐ ─────► ┌──────┐
  │ Bilik │        │ Ahli │          │ Bilik │        │ Ahli │
  └───────┘ ◄───── └──────┘          └───────┘ ◄┄┄┄┄┄ └──────┘
  dua-dua memiliki                   satu memiliki, satu mengenali
```

## 🔑 Analogi: Kunci Pejabat

| Pejabat | Rust |
|---|---|
| Satu kunci sahaja, boleh diserahkan | `Box<T>` |
| Kunci pendua; orang terakhir yang keluar menutup lampu | `Rc<T>` |
| Kunci pendua dengan buku log yang selamat dikongsi antara bangunan | `Arc<T>` |
| Kad nama dengan alamat pejabat. Mungkin pejabat itu sudah berpindah | `Weak<T>` |
| Dua orang di dalam, masing-masing menunggu yang lain keluar dahulu | kitaran `Rc` |
| Baca salinan pejabat; fotostat hanya jika mahu menconteng | `Cow<T>` |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bila satu pemilik perlukan heap? |
| 2 | Bagaimana beberapa pemilik berkongsi satu nilai? |
| 3 | Apa harga `Arc`? |
| 4 | Bolehkah isi `Rc` diubah? |
| 5 | Bolehkah isinya diambil semula? |
| 6 | Bagaimana menunjuk tanpa memiliki? |
| 7 | Bagaimana menangguhkan salinan? |
| 8 | Bagaimana `rc.len()` berfungsi, dan bila anda menulis `Deref` sendiri? |

---

# BAB 1: Box\<T\> — Satu Pemilik, di Heap 📦

`Box<T>` ialah penunjuk yang memiliki. Apabila ia keluar daripada skop, isinya dibuang.

Tiga sebab untuk menggunakannya:

| Sebab | Contoh |
|---|---|
| Jenis yang mengandungi dirinya sendiri | pokok, ekspresi |
| Jenis sebenar hanya diketahui semasa berjalan | `Box<dyn Trait>` |
| Nilai besar yang kerap dipindahkan | varian enum yang gemuk |

"Supaya lebih laju" tiada dalam senarai itu. `String`, `Vec` dan `HashMap` sudah menyimpan isinya di heap; `Box<String>` menambah satu lompatan tanpa sebab.

## Jenis Rekursif

```rust
enum Pokok {
    Daun(i32),
    Cabang(Box<Pokok>, Box<Pokok>),
}

fn jumlah(p: &Pokok) -> i32 {
    match p {
        Pokok::Daun(n) => *n,
        Pokok::Cabang(kiri, kanan) => jumlah(kiri) + jumlah(kanan),
    }
}

fn main() {
    let daun = |n| Box::new(Pokok::Daun(n));
    let p = Pokok::Cabang(daun(1), Box::new(Pokok::Cabang(daun(2), daun(3))));

    println!("jumlah = {}", jumlah(&p));
    println!("saiz Pokok = {} bait", size_of::<Pokok>());
}
```

```text
jumlah = 6
saiz Pokok = 16 bait
```

Tanpa `Box`, saiz `Pokok` ialah saiz dua `Pokok` lagi, tanpa penghujung: [Ralat 1](#ralat-1-e0072--jenis-rekursif-tanpa-indirection). Dengan `Box`, setiap `Pokok` ialah 16 bait (dua penunjuk), tidak kira berapa dalam pokok itu.

Senarai yang sangat panjang dengan cara ini mempunyai masalah lain semasa dibuang: [Linked List › Buang dengan Gelung](linkedlists.md#bab-3-buang-dengan-gelung-).

## `Box<dyn Trait>`

```rust
trait Notis {
    fn hantar(&self, mesej: &str) -> String;
}

struct Emel(&'static str);
struct Sms(&'static str);

impl Notis for Emel {
    fn hantar(&self, mesej: &str) -> String {
        format!("emel {}: {mesej}", self.0)
    }
}

impl Notis for Sms {
    fn hantar(&self, mesej: &str) -> String {
        format!("sms {}: {mesej}", self.0)
    }
}

fn main() {
    let saluran: Vec<Box<dyn Notis>> = vec![Box::new(Emel("aina@example.com")), Box::new(Sms("012-0000000"))];
    for s in &saluran {
        println!("{}", s.hantar("Mesyuarat jam 3"));
    }
}
```

```text
emel aina@example.com: Mesyuarat jam 3
sms 012-0000000: Mesyuarat jam 3
```

`Emel` dan `Sms` ialah jenis yang berlainan. `Vec` memerlukan satu jenis, dan `Box<dyn Notis>` ialah jenis itu. Bila ia lebih baik daripada generik: [Trait System](trait_system.md).

## Data Besar: Perangkap `Box::new`

```rust,no_run,noplayground
fn main() {
    let data = Box::new([0u8; 4_000_000]);
    println!("{}", data.len());
}
```

```text
thread 'main' (…) has overflowed its stack
```

`Box::new` ialah fungsi biasa. Hujahnya dibina **dahulu**, di stack, dan kemudian dipindahkan ke heap. Thread utama pada Windows mempunyai stack 1 MB.

| Array | Windows, *debug* | Ubuntu, *debug* | Kedua-duanya, *release* |
|---|---|---|---|
| 4 MB | mati | berjalan | berjalan |
| 20 MB | mati | mati | berjalan |

Jadual itu lebih menakutkan daripada ralatnya. Ia berjalan pada PC anda dan mati pada PC rakan sekerja. Dalam *release* pengoptimum membuang salinan itu, tetapi tiada siapa menjanjikannya.

Bina terus di heap:

```rust
fn main() {
    let data: Box<[u8]> = vec![0u8; 20_000_000].into_boxed_slice();
    println!("{} bait, penunjuk {} bait", data.len(), size_of_val(&data));
}
```

```text
20000000 bait, penunjuk 16 bait
```

Selalunya `Vec` sahaja sudah cukup. `Box<[T]>` berguna apabila panjangnya tidak akan berubah lagi.

## 🧠 Brain Teaser #1

`Box<i32>` ialah 8 bait. `Box<[u8]>` di atas ialah 16. Dari mana datangnya 8 bait lagi?

<details>
<summary>👀 Jawapan</summary>

Panjangnya. `Box<i32>` menunjuk ke sesuatu yang saiznya diketahui oleh pengkompil. `[u8]` boleh sebesar mana pun, jadi penunjuknya membawa panjang bersama-samanya. `Box<dyn Notis>` juga 16: penunjuk ke data, dan penunjuk ke jadual method.
</details>

---

# BAB 2: Rc\<T\> — Banyak Pemilik 🔢

```rust
use std::rc::Rc;

fn main() {
    let a = Rc::new(vec![1, 2, 3]);
    let b = Rc::clone(&a);
    println!("dua pemilik  : {}", Rc::strong_count(&a));
    println!("data yang sama? {}", Rc::ptr_eq(&a, &b));

    {
        let c = Rc::clone(&b);
        println!("dalam blok   : {} (panjang {})", Rc::strong_count(&a), c.len());
    }
    println!("selepas blok : {}", Rc::strong_count(&a));

    drop(a);
    println!("tinggal b    : {}, masih {b:?}", Rc::strong_count(&b));
}
```

```text
dua pemilik  : 2
data yang sama? true
dalam blok   : 3 (panjang 3)
selepas blok : 2
tinggal b    : 1, masih [1, 2, 3]
```

- `Rc::clone` menyalin **penunjuk** dan menambah satu pada kiraan. `Vec` itu tidak disentuh.
- Tiada pemilik "utama". `a` dibuang dahulu, dan data itu tetap hidup.
- Tulis `Rc::clone(&a)`, bukan `a.clone()`. Kedua-duanya sama, tetapi yang pertama memberitahu pembaca bahawa ia murah.

## Bila Ia Diperlukan?

Apabila anda **tidak dapat menamakan** pemilik terakhir: sebuah gambar yang digunakan oleh beberapa tetingkap, dan tetingkap mana yang ditutup terakhir bergantung pada pengguna.

Jika anda boleh menunjuk satu struct dan berkata "ini pemiliknya", gunakan nilai biasa di sana dan `&` di tempat lain. Kebanyakan program jarang memerlukan `Rc`.

## `Rc<str>`: Teks yang Dikongsi

```rust
use std::rc::Rc;

fn main() {
    let jabatan: Rc<str> = Rc::from("Teknologi Maklumat");
    let staf: Vec<(&str, Rc<str>)> = ["Aina", "Badrul", "Chong"].map(|n| (n, Rc::clone(&jabatan))).into();

    for (nama, jabatan) in &staf {
        println!("{nama}: {jabatan}");
    }
    println!("satu teks, {} pemilik", Rc::strong_count(&jabatan));
}
```

```text
Aina: Teknologi Maklumat
Badrul: Teknologi Maklumat
Chong: Teknologi Maklumat
satu teks, 4 pemilik
```

`Rc<String>` menunjuk ke `String`, yang menunjuk ke teks: dua peruntukan memori. `Rc<str>` menyimpan teks itu terus di sebelah kiraannya: satu. (Kami mengiranya.)

---

# BAB 3: Arc\<T\> — Pemilik di Thread Lain ⚛️

`Rc` menaikkan kiraan dengan penambahan biasa. Dua thread yang melakukannya serentak boleh kehilangan satu kiraan, dan nilai dibuang semasa masih digunakan. Sebab itu `Rc` tidak boleh menyeberang ke thread lain, dan pengkompil menolaknya: [Multithreading › Ralat 1](multithreading.md#ralat-1-rc-ke-thread-lain).

`Arc` mempunyai API yang sama, dengan kiraan **atomik**. Harganya, pada PC kami (`--release`, klon kemudian buang):

| Operasi | Masa |
|---|---|
| `Rc::clone` | 2 ns |
| `Arc::clone`, satu thread | 29 ns |
| `Arc::clone`, 2 thread pada `Arc` yang sama | 77 ns |
| `Arc::clone`, 8 thread pada `Arc` yang sama | 300–350 ns |
| `String::clone`, 30 aksara | 84 ns |

Dua pengajaran:

- **Satu thread? `Rc`.** Bukan kerana 27 ns itu penting, tetapi kerana `Rc` memberitahu pembaca bahawa data ini tidak pernah menyeberang.
- **Klon sekali untuk setiap thread, bukan sekali untuk setiap pusingan gelung.** Semua thread berebut satu kiraan yang sama. Di dalam gelung, guna `&*arc`.

`Arc` hanya menjadikan **kiraan** selamat. Isinya masih baca sahaja, dan `Arc<RefCell<T>>` masih ditolak: [Multithreading › Bab 4](multithreading.md#bab-4-arc-berkongsi-tanpa-tarikh-tamat-).

## 🧠 Brain Teaser #2

`Rc` atau `Arc`?

1. Pokok sintaks yang dibina dan dibaca dalam satu fungsi.
2. Tetapan aplikasi yang dibaca oleh setiap handler Axum.
3. Ikon yang dikongsi oleh widget dalam GUI satu thread.

<details>
<summary>👀 Jawapan</summary>

1. Mungkin bukan kedua-duanya. Setiap cabang ada satu induk: `Box`.
2. `Arc`. Tokio memindahkan task antara thread.
3. `Rc`.

Jika anda tersilap memilih `Rc`, pengkompil memberitahu. Jika anda tersilap memilih `Arc`, tiada siapa memberitahu.
</details>

---

# BAB 4: Mengubah Isi `Rc` ✏️

`Rc` memberi `&T`, kerana orang lain mungkin sedang melihat nilai yang sama. Tetapi bagaimana jika tiada orang lain?

```rust
use std::rc::Rc;

fn main() {
    let mut a = Rc::new(vec![1, 2]);

    // Seorang pemilik: &mut dibenarkan
    if let Some(v) = Rc::get_mut(&mut a) {
        v.push(3);
    }

    // Dua pemilik: tidak
    let b = Rc::clone(&a);
    println!("get_mut: {:?}", Rc::get_mut(&mut a));

    // make_mut: salin dahulu jika dikongsi
    Rc::make_mut(&mut a).push(4);
    println!("a = {a:?}, b = {b:?}, sama? {}", Rc::ptr_eq(&a, &b));
}
```

```text
get_mut: None
a = [1, 2, 3, 4], b = [1, 2, 3], sama? false
```

| Kaedah | Seorang pemilik, tiada `Weak` | Dikongsi |
|---|---|---|
| `Rc::get_mut` | `Some(&mut T)` | `None` |
| `Rc::make_mut` | `&mut T`, tanpa salinan | **salin**, kemudian `&mut` pada salinan anda |
| `RefCell` di dalam | ubah; semua nampak | ubah; semua nampak |

`make_mut` ialah untuk "saya mahu versi saya sendiri". `RefCell` ialah untuk "kita semua mahu melihat perubahan ini".

| Perlu | Guna |
|---|---|
| Ubah bersama, satu thread | [`Rc<RefCell<T>>`](interior_mutability.md#bab-4-rcrefcellt--shared-mutable-data-) |
| Ubah bersama, banyak thread | [`Arc<Mutex<T>>`](multithreading.md#bab-5-mutex--thread-safe-mutability-) |

## Perangkap: `make_mut` dan `Weak`

```rust
use std::rc::Rc;

fn main() {
    let mut tetapan = Rc::new(String::from("tema=cerah"));
    let pemerhati = Rc::downgrade(&tetapan);

    println!("get_mut   : {:?}", Rc::get_mut(&mut tetapan));
    Rc::make_mut(&mut tetapan).push_str(";saiz=14");

    println!("tetapan   : {tetapan}");
    println!("pemerhati : {:?}", pemerhati.upgrade());
}
```

```text
get_mut   : None
tetapan   : tema=cerah;saiz=14
pemerhati : None
```

Hanya ada seorang pemilik. `get_mut` tetap menolak (`None`), kerana `Weak` itu boleh menjadi pemilik pada bila-bila masa. `make_mut` pula tidak menolak. Ia nampak satu `Weak`, memindahkan nilai itu ke blok baharu, dan meninggalkan pemerhati dengan alamat lama. Tetapan masih hidup; pemerhati menyangka ia sudah mati. Jika ada `Weak`, guna `RefCell`.

---

# BAB 5: Mengambil Semula Isinya 🎁

`*rc` tidak boleh memindahkan nilai keluar: orang lain mungkin masih memerlukannya ([Ralat 3](#ralat-3-e0507--memindahkan-nilai-keluar-daripada-rc)). Tanya dahulu:

```rust
use std::rc::Rc;

fn main() {
    let a = Rc::new(String::from("laporan"));
    let b = Rc::clone(&a);

    // Masih dikongsi: anda dapat Rc itu semula, bukan nilainya
    let a = Rc::try_unwrap(a).unwrap_err();
    println!("dikongsi oleh {}", Rc::strong_count(&a));

    drop(b);
    let teks: String = Rc::try_unwrap(a).unwrap();
    println!("milik saya: {teks}");

    // Ambil jika boleh, salin jika tidak
    let c = Rc::new(String::from("nota"));
    let d = Rc::clone(&c);
    println!("{} {}", Rc::unwrap_or_clone(c), Rc::unwrap_or_clone(d));
}
```

```text
dikongsi oleh 2
milik saya: laporan
nota nota
```

| Kaedah | Pemilik terakhir | Dikongsi |
|---|---|---|
| `Rc::try_unwrap(rc)` | `Ok(T)` | `Err(rc)`: dipulangkan kepada anda |
| `Rc::into_inner(rc)` | `Some(T)` | `None`, dan `rc` anda dibuang |
| `Rc::unwrap_or_clone(rc)` | `T` | salinan `T` |

Dengan `Arc` dan beberapa thread, guna `into_inner`. Jika dua thread memanggil `try_unwrap(…).ok()` serentak, kedua-duanya boleh gagal, dan nilai itu hilang. `into_inner` menjamin salah seorang mendapatnya.

---

# BAB 6: Weak\<T\> — Elak Reference Cycle 🔗

`Weak` mengenali nilai tanpa memilikinya. Sebelum digunakan, ia mesti ditanya: *masih adakah?*

Inilah Senario, dibetulkan. Satu jenis berubah, daripada `Rc<Bilik>` kepada `Weak<Bilik>`:

```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

struct Bilik {
    no: u32,
    ahli: RefCell<Vec<Rc<Ahli>>>, // bilik MEMILIKI ahli
}

struct Ahli {
    nama: &'static str,
    bilik: Weak<Bilik>, // ahli MENGENALI bilik
}

impl Ahli {
    fn lokasi(&self) -> String {
        match self.bilik.upgrade() {
            Some(b) => format!("{} di bilik {}", self.nama, b.no),
            None => format!("{}: bilik sudah ditutup", self.nama),
        }
    }
}

impl Drop for Bilik {
    fn drop(&mut self) {
        println!("bilik {} ditutup", self.no);
    }
}

fn main() {
    let bilik = Rc::new(Bilik { no: 7, ahli: RefCell::default() });
    let aina = Rc::new(Ahli { nama: "Aina", bilik: Rc::downgrade(&bilik) });
    bilik.ahli.borrow_mut().push(Rc::clone(&aina));

    println!("strong {}, weak {}", Rc::strong_count(&bilik), Rc::weak_count(&bilik));
    println!("{}", aina.lokasi());
    drop(bilik);
    println!("{}", aina.lokasi());
}
```

```text
strong 1, weak 1
Aina di bilik 7
bilik 7 ditutup
Aina: bilik sudah ditutup
```

- `Rc::downgrade(&rc)` memberi `Weak`. Kiraan strong tidak naik.
- `weak.upgrade()` memberi `Option<Rc<T>>`. Selagi anda memegang hasilnya, nilai itu tidak akan hilang.
- `upgrade().unwrap()` membuang satu-satunya kelebihan `Weak`. Tangani `None`.

## Arah Mana yang `Weak`?

Tanya: *jika yang ini dibuang, patutkah yang itu ikut dibuang?*

| Hubungan | Ke depan | Ke belakang |
|---|---|---|
| induk ↔ anak | `Rc` | `Weak` |
| bilik ↔ ahli | `Rc` | `Weak` |
| subjek → pemerhati | `Weak` | |
| cache → nilai yang digunakan orang lain | `Weak` | |
| nod ↔ nod dalam graf | `Weak`, dengan seorang pemilik di luar | `Weak` |

## Merujuk Diri Sendiri: `new_cyclic`

Kadang-kadang anak dicipta **di dalam** induknya, sebelum induk itu wujud:

```rust
use std::rc::{Rc, Weak};

struct Borang {
    tajuk: &'static str,
    butang: Butang,
}

struct Butang {
    borang: Weak<Borang>,
}

impl Butang {
    fn klik(&self) -> String {
        self.borang.upgrade().map_or("borang sudah ditutup".into(), |b| format!("hantar '{}'", b.tajuk))
    }
}

fn main() {
    let borang = Rc::new_cyclic(|saya| Borang {
        tajuk: "Permohonan Cuti",
        butang: Butang { borang: saya.clone() },
    });
    println!("{}", borang.butang.klik());
}
```

```text
hantar 'Permohonan Cuti'
```

`saya` ialah `Weak` ke nilai yang sedang dibina. Memanggil `saya.upgrade()` di dalam closure itu memberi `None`: nilainya belum ada.

## `Weak` Menahan Bloknya

Apabila strong sampai 0, **nilai** dibuang. **Blok memori** tempat ia tinggal menunggu sehingga weak juga habis. Kami mengira baitnya selepas `Rc` terakhir dibuang, dengan satu `Weak` yang tinggal:

| Jenis | Masih dipegang |
|---|---|
| `Rc<[u8; 100_000]>` | 100,016 bait |
| `Rc<Vec<u8>>`, 100,000 elemen | 40 bait |

`Vec` memulangkan buffernya sendiri apabila dibuang. Array tinggal di dalam blok itu. Jadi cache yang menyimpan ribuan `Weak` lama perlu dibersihkan sekali-sekala: `senarai.retain(|w| w.strong_count() > 0)`.

## 🧠 Brain Teaser #3

Seorang rakan membetulkan Senario dengan cara ini: `ahli: RefCell<Vec<Weak<Ahli>>>` **dan** `bilik: Weak<Bilik>`. Tiada kebocoran lagi. Apa yang rosak?

<details>
<summary>👀 Jawapan</summary>

Tiada siapa memiliki ahli. `Rc<Ahli>` yang dicipta dalam gelung dibuang pada hujung pusingan itu, dan senarai bilik penuh dengan `Weak` yang menjawab `None`.

Setiap nilai memerlukan **sekurang-kurangnya satu** pemilik. `Weak` di semua tempat hanya betul jika pemiliknya berada di luar, seperti `Graf` dalam makmal.
</details>

---

# BAB 7: Cow\<T\> — Clone on Write 🐄

Kebanyakan input sudah betul. Yang sedikit perlu dibaiki. `Cow` ("pinjam **atau** milik") membolehkan fungsi memulangkan pinjaman bagi yang pertama, dan `String` baharu hanya bagi yang kedua:

```rust
use std::borrow::Cow;

fn kemas_telefon(s: &str) -> Cow<'_, str> {
    if s.bytes().all(|b| b.is_ascii_digit()) {
        Cow::Borrowed(s) // tiada peruntukan
    } else {
        Cow::Owned(s.chars().filter(char::is_ascii_digit).collect())
    }
}

fn main() {
    for input in ["0123456789", "012-345 6789"] {
        let hasil = kemas_telefon(input);
        let jenis = if matches!(hasil, Cow::Borrowed(_)) { "pinjam" } else { "milik" };
        println!("{input:?} → {hasil} ({jenis}, {} digit)", hasil.len());
    }

    // to_mut: salin pada kali pertama anda mengubah
    let mut nama = Cow::Borrowed("laporan");
    nama.to_mut().push_str(".pdf");
    println!("{nama}, milik? {}", matches!(nama, Cow::Owned(_)));
}
```

```text
"0123456789" → 0123456789 (pinjam, 10 digit)
"012-345 6789" → 0123456789 (milik, 10 digit)
laporan.pdf, milik? true
```

| Fungsi anda… | Pulangkan |
|---|---|
| tidak pernah mengubah | `&str` |
| sentiasa mencipta teks baharu | `String` |
| kadang-kadang sahaja mengubah | `Cow<'_, str>` |

`into_owned()` memberi `String`, dan menyalin hanya jika ia masih pinjaman. Lebih banyak contoh, termasuk `Cow` di dalam struct: [Clone vs Alternatif › Bab 6](clone_vs_alternatives.md#bab-6-alternatif-4--cowt--clone-on-write-).

---

# BAB 8: Smart Pointer Anda Sendiri 🔨

Dua trait menjadikan sesuatu itu "smart pointer": `Deref` (ia berkelakuan seperti isinya) dan `Drop` (ia mengemas apabila selesai).

## Implement Deref

`Jejak<T>` membungkus nilai, dan mengingati sama ada ia pernah dibuka untuk diubah:

```rust
use std::ops::{Deref, DerefMut};

struct Jejak<T> {
    isi: T,
    berubah: bool,
}

impl<T> Jejak<T> {
    fn baru(isi: T) -> Self {
        Jejak { isi, berubah: false }
    }
}

impl<T> Deref for Jejak<T> {
    type Target = T;
    fn deref(&self) -> &T {
        &self.isi
    }
}

impl<T> DerefMut for Jejak<T> {
    fn deref_mut(&mut self) -> &mut T {
        self.berubah = true;
        &mut self.isi
    }
}

fn cetak(s: &str) {
    println!("[{s}]");
}

fn main() {
    let mut nota = Jejak::baru(String::from("beli susu"));

    println!("{} aksara", nota.len()); // method String
    cetak(&nota); // &Jejak<String> → &String → &str
    println!("perlu simpan? {}", nota.berubah);

    nota.push_str(" dan roti"); // memerlukan &mut: deref_mut
    println!("perlu simpan? {}", nota.berubah);
}
```

```text
9 aksara
[beli susu]
perlu simpan? false
perlu simpan? true
```

`nota.len()`: `Jejak` tiada `len`, jadi pengkompil mencuba `*nota`, iaitu `String`. Ini juga sebabnya `rc.len()` dan `kotak.len()` berfungsi.

Dan ini juga sebabnya anda menulis `Rc::strong_count(&a)`, bukan `a.strong_count()`. Jika ia method biasa, ia akan menutup method dengan nama yang sama pada `T`.

**Bila tidak:** `Deref` ialah untuk penunjuk. Menggunakannya supaya `Pengurus` "mewarisi" method `Pekerja` akan mengelirukan pembaca, dan `Pengurus` masih bukan `Pekerja` di mata trait. Tulis method yang anda perlukan. Newtype: [Orphan Rule](orphan_rule.md#kelemahan-newtype).

## RAII Guard Ringkas — Scoped Timer

`Drop` tanpa `Deref` juga berguna. Guard ini mencetak masa apabila skop tamat, walau dengan cara apa pun ia tamat:

```rust
use std::time::{Duration, Instant};

struct Pemasa {
    label: &'static str,
    mula: Instant,
}

impl Pemasa {
    fn baru(label: &'static str) -> Self {
        Pemasa { label, mula: Instant::now() }
    }
}

impl Drop for Pemasa {
    fn drop(&mut self) {
        println!("{}: {} ms", self.label, self.mula.elapsed().as_millis());
    }
}

fn eksport(kosong: bool) -> usize {
    let _pemasa = Pemasa::baru("eksport");
    if kosong {
        return 0; // masa tetap dicetak
    }
    std::thread::sleep(Duration::from_millis(20));
    500
}

fn main() {
    println!("{} baris", eksport(true));
    println!("{} baris", eksport(false));
}
```

```text
eksport: 0 ms
0 baris
eksport: 20 ms
500 baris
```

Nama `_pemasa` penting: `let _ = Pemasa::baru(…)` membuangnya serta-merta. `Drop` secara penuh, termasuk susunannya dan bila ia **tidak** berjalan: [Drop & Lifecycle](drop_lifecycle.md).

---

# 🔬 Di Bawah Tabir

```rust
use std::borrow::Cow;
use std::fmt::Display;
use std::rc::{Rc, Weak};
use std::sync::Arc;

fn main() {
    println!("Box<u64>          {:>2}", size_of::<Box<u64>>());
    println!("Box<[u8]>         {:>2}", size_of::<Box<[u8]>>());
    println!("Box<dyn Display>  {:>2}", size_of::<Box<dyn Display>>());
    println!("Rc<u64>, Arc<u64> {:>2} {}", size_of::<Rc<u64>>(), size_of::<Arc<u64>>());
    println!("Weak<u64>         {:>2}", size_of::<Weak<u64>>());
    println!("Option<Rc<u64>>   {:>2}", size_of::<Option<Rc<u64>>>());
    println!("Cow<str>, String  {:>2} {}", size_of::<Cow<str>>(), size_of::<String>());
}
```

```text
Box<u64>           8
Box<[u8]>         16
Box<dyn Display>  16
Rc<u64>, Arc<u64>  8 8
Weak<u64>          8
Option<Rc<u64>>    8
Cow<str>, String  24 24
```

- **Kiraan tinggal di heap, bukan dalam `Rc`.** Setiap `Rc` hanyalah satu penunjuk ke blok `[strong][weak][T]`. Blok `Rc<u64>` ialah 24 bait: 16 untuk kiraan, 8 untuk nilai.
- **`None` percuma.** Penunjuk ini tidak pernah null, jadi `Option` menggunakan null sebagai `None`.
- **`Cow<str>` sebesar `String`.** Penanda "pinjam" disimpan dalam nilai `capacity` yang mustahil, jadi ia tidak memerlukan bait tambahan.
- **Tiada siapa mencari bulatan.** Membuang satu `Rc` ialah: tolak satu, semak sifar. Itu sahaja. Murah, dan sebab itulah Senario boleh berlaku.

---

# 🧪 Dari Salah ke Betul: 5 Ralat Smart Pointer

## Ralat 1: E0072 — jenis rekursif tanpa indirection

```rust,compile_fail,E0072
enum Kategori {
    Daun(String),
    Cabang(String, Kategori),
}

fn main() {
    let _k = Kategori::Daun(String::from("Beras"));
}
```

```text
error[E0072]: recursive type `Kategori` has infinite size
 --> src\main.rs:1:1
  |
1 | enum Kategori {
  | ^^^^^^^^^^^^^
2 |     Daun(String),
3 |     Cabang(String, Kategori),
  |                    -------- recursive without indirection
  |
help: insert some indirection (e.g., a `Box`, `Rc`, or `&`) to break the cycle
  |
3 |     Cabang(String, Box<Kategori>),
  |                    ++++        +
```

Pengkompil perlu tahu saiz setiap jenis. Ikut cadangannya: `Cabang(String, Box<Kategori>)`. Jika satu cabang ada banyak anak, `Vec<Kategori>` juga memadai, kerana `Vec` sudah menyimpan isinya di heap.

## Ralat 2: E0596 — cuba ubah data dalam `Rc`

```rust,compile_fail,E0596
use std::rc::Rc;

fn main() {
    let troli = Rc::new(vec![String::from("beras")]);
    let troli2 = Rc::clone(&troli);
    troli2.push(String::from("gula"));
    println!("{troli:?}");
}
```

```text
error[E0596]: cannot borrow data in an `Rc` as mutable
 --> src\main.rs:6:5
  |
6 |     troli2.push(String::from("gula"));
  |     ^^^^^^ cannot borrow as mutable
  |
  = help: trait `DerefMut` is required to modify through a dereference, but it is not implemented for `Rc<Vec<String>>`
```

Melalui `Rc`, anda hanya mendapat `&T`. Menambah `mut` pada `troli2` sahaja tidak membantu. Tanya dahulu apa yang anda mahu:

- kedua-dua troli nampak gula → `Rc<RefCell<Vec<String>>>`
- hanya `troli2` nampak gula → `let mut troli2`, dan `Rc::make_mut(&mut troli2).push(…)`

Kedua-duanya dalam [Bab 4](#bab-4-mengubah-isi-rc-).

## Ralat 3: E0507 — memindahkan nilai keluar daripada `Rc`

```rust,compile_fail,E0507
use std::rc::Rc;

fn main() {
    let kongsi = Rc::new(String::from("Aina"));
    let nama: String = *kongsi;
    println!("{nama}");
}
```

```text
error[E0507]: cannot move out of an `Rc`
 --> src\main.rs:5:24
  |
5 |     let nama: String = *kongsi;
  |                        ^^^^^^^ move occurs because value has type `String`, which does not implement the `Copy` trait
  |
help: consider removing the dereference here
  |
5 -     let nama: String = *kongsi;
5 +     let nama: String = kongsi;
  |
help: consider cloning the value if the performance cost is acceptable
  |
5 -     let nama: String = *kongsi;
5 +     let nama: String = kongsi.clone();
  |
```

Berhati-hati: **kedua-dua cadangan itu tidak menyelesaikan masalah ini**. `= kongsi` dan `= kongsi.clone()` memberi `Rc<String>`, dan anda akan bertemu E0308. `kongsi.clone()` menyalin penunjuk, bukan teks.

```rust
use std::rc::Rc;

fn main() {
    let kongsi = Rc::new(String::from("Aina"));

    let salinan: String = (*kongsi).clone(); // salin isinya
    let asal: String = Rc::unwrap_or_clone(kongsi); // ambil, kerana kita pemilik terakhir
    println!("{salinan} {asal}");
}
```

```text
Aina Aina
```

`Box` berbeza: ia hanya ada seorang pemilik, jadi `*kotak` boleh memindahkan isinya keluar.

## Ralat 4: E0609 — menggunakan `Weak` seperti `Rc`

```rust,compile_fail,E0609
use std::rc::{Rc, Weak};

struct Jabatan {
    nama: String,
}

fn main() {
    let jabatan = Rc::new(Jabatan { nama: String::from("Kewangan") });
    let kenal: Weak<Jabatan> = Rc::downgrade(&jabatan);
    println!("{}", kenal.nama);
}
```

```text
error[E0609]: no field `nama` on type `std::rc::Weak<Jabatan>`
  --> src\main.rs:10:26
   |
10 |     println!("{}", kenal.nama);
   |                          ^^^^ unknown field
```

`Weak` sengaja tidak melaksanakan `Deref`: nilainya mungkin sudah tiada. Tanya dahulu:

```rust
use std::rc::{Rc, Weak};

struct Jabatan {
    nama: String,
}

fn main() {
    let jabatan = Rc::new(Jabatan { nama: String::from("Kewangan") });
    let kenal: Weak<Jabatan> = Rc::downgrade(&jabatan);
    if let Some(j) = kenal.upgrade() {
        println!("{}", j.nama);
    }
}
```

```text
Kewangan
```

## Ralat 5: E0040 — memanggil `.drop()` secara terus

```rust,compile_fail,E0040
struct Sambungan;

impl Drop for Sambungan {
    fn drop(&mut self) {
        println!("sambungan ditutup");
    }
}

fn main() {
    let s = Sambungan;
    s.drop();
}
```

```text
error[E0040]: explicit use of destructor method
  --> src\main.rs:11:7
   |
11 |     s.drop();
   |       ^^^^ explicit destructor calls not allowed
   |
help: consider using `drop` function
   |
11 -     s.drop();
11 +     drop(s);
   |
```

Jika ini dibenarkan, `drop` akan berjalan sekali lagi di hujung skop. `drop(s)` mengambil `s`, jadi ia berjalan sekali sahaja.

Dua ralat lain mempunyai rumah sendiri: [E0277, `Rc` ke thread lain](multithreading.md#ralat-1-rc-ke-thread-lain), dan [panic `RefCell already borrowed`](interior_mutability.md#bab-3-pinjaman-yang-hidup-terlalu-lama-).

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …membuat dua `Rc` saling menunjuk | bocor, senyap, dan `Drop` tidak berjalan | satu arah `Weak` |
| …menulis `Box::new([0u8; 4_000_000])` | mati pada Windows dalam *debug*, elok dalam *release* | `vec![…].into_boxed_slice()` |
| …menulis `Weak::upgrade().unwrap()` | panic pada hari nilai itu dibuang dahulu | `if let Some(…)` |
| …memanggil `make_mut` semasa ada `Weak` | `Weak` itu terputus, senyap | `RefCell` |
| …memanggil `Arc::clone` di dalam gelung panas | thread berebut satu kiraan | klon sekali, kemudian `&*arc` |
| …menulis `a.clone()` pada `Rc<String>` | `Rc` baharu, bukan `String` baharu | `Rc::clone(&a)` atau `(*a).clone()` |
| …membalut semuanya dalam `Rc<RefCell<T>>` | ralat pinjaman berpindah daripada pengkompil kepada pelanggan anda | namakan seorang pemilik |

---

# 🏗️ Makmal: Graf Berarah dengan `Rc` dan `Weak`

Peta bandar. Setiap bandar ialah nod, dan setiap jalan ialah tepi sehala dengan jaraknya. Kod di bawah menggunakan `Rc` pada tepi, dan berjalan dengan baik. Kemudian graf itu dibuang, dan empat daripada lima bandar masih hidup.

**Kenapa `Rc`, dan bukan nombor?** Jika graf ialah satu-satunya pemilik, `Vec` dan index [lebih mudah](linkedlists.md#vec-dan-index). Di sini, bahagian lain program (sebuah tetingkap butiran) juga memegang bandar, dan boleh hidup lebih lama daripada graf. `RefCell` membolehkan tepi ditambah melalui `&self`; ia bab [seterusnya](interior_mutability.md).

## Kod Permulaan

`cargo new peta`, kemudian `src/main.rs`:

```rust
use std::cell::RefCell;
use std::collections::HashMap;
use std::rc::{Rc, Weak};

struct Tepi {
    ke: Rc<Nod>, // TODO: tugasan 1. Siapa patut memiliki nod?
    km: u32,
}

struct Nod {
    nama: &'static str,
    tepi: RefCell<Vec<Tepi>>, // RefCell: tepi boleh ditambah melalui &self
}

impl Nod {
    /// Jiran yang masih wujud, mengikut turutan ditambah.
    fn jiran(&self) -> Vec<(&'static str, u32)> {
        self.tepi.borrow().iter().map(|t| (t.ke.nama, t.km)).collect()
    }
}

#[derive(Default)]
struct Graf {
    nod: HashMap<&'static str, Rc<Nod>>,
}

impl Graf {
    fn tambah(&mut self, nama: &'static str) -> Rc<Nod> {
        let baru = || Rc::new(Nod { nama, tepi: RefCell::default() });
        Rc::clone(self.nod.entry(nama).or_insert_with(baru))
    }

    /// Tepi sehala. `false` jika salah satu nod tiada.
    fn sambung(&self, dari: &str, ke: &str, km: u32) -> bool {
        let (Some(dari), Some(ke)) = (self.nod.get(dari), self.nod.get(ke)) else {
            return false;
        };
        dari.tepi.borrow_mut().push(Tepi { ke: Rc::clone(ke), km });
        true
    }

    /// `false` jika nod itu tiada.
    fn buang(&mut self, nama: &str) -> bool {
        self.nod.remove(nama).is_some()
    }

    /// Buang tepi yang menunjuk ke nod yang sudah tiada. Pulangkan bilangannya.
    fn kemas(&self) -> usize {
        0 // TODO: tugasan 4
    }

    /// Laluan dengan bilangan tepi paling sedikit.
    fn laluan(&self, _dari: &str, _ke: &str) -> Option<Vec<&'static str>> {
        None // TODO: tugasan 5
    }
}

fn peta() -> Graf {
    let mut g = Graf::default();
    for nama in ["KL", "Ipoh", "Penang", "JB", "Kuching"] {
        g.tambah(nama);
    }
    for (a, b, km) in [("KL", "Ipoh", 200), ("Ipoh", "Penang", 160), ("KL", "JB", 330), ("Ipoh", "KL", 200), ("JB", "KL", 330)] {
        g.sambung(a, b, km);
    }
    g.sambung("KL", "KL", 0); // tepi ke diri sendiri
    g
}

fn main() {
    // Weak untuk memerhati tanpa memiliki
    let perhati = |g: &Graf| -> Vec<Weak<Nod>> { g.nod.values().map(Rc::downgrade).collect() };
    let hidup = |w: &[Weak<Nod>]| w.iter().filter(|w| w.strong_count() > 0).count();

    let g = peta();
    let jiran = g.nod["KL"].jiran();
    let tiada = g.sambung("KL", "Melaka", 150);
    println!("KL → {jiran:?}");
    println!("KL ke Penang: {:?}", g.laluan("KL", "Penang"));

    let semua = perhati(&g);
    drop(g);
    println!("nod hidup selepas graf dibuang: {}", hidup(&semua));

    let mut g = peta();
    let jb = Rc::downgrade(&g.nod["JB"]);
    let buang = (g.buang("JB"), g.buang("JB"), jb.strong_count(), g.nod["KL"].jiran());

    let mut k = peta();
    k.buang("KL");
    let kemas = (k.kemas(), k.kemas(), k.nod["Ipoh"].jiran());

    let mut p = peta();
    p.sambung("JB", "Kuching", 710);
    p.sambung("Kuching", "Penang", 1200);
    let dekat = p.laluan("KL", "Penang");
    p.buang("Ipoh");
    let jauh = p.laluan("KL", "Penang");

    let mut s = peta();
    let kl = s.tambah("KL"); // tetingkap butiran masih memegang nod ini
    drop(s);

    let g = peta();
    let semakan = [
        ("jiran dan sambung", jiran == [("Ipoh", 200), ("JB", 330), ("KL", 0)] && !tiada),
        ("graf dibuang: semua nod dibebaskan", hidup(&semua) == 0),
        ("buang: satu nod dibebaskan serta-merta", buang == (true, false, 0, vec![("Ipoh", 200), ("KL", 0)])),
        ("kemas: tepi mati dikira dan dibuang", kemas == (2, 0, vec![("Penang", 160)])),
        (
            "laluan paling sedikit tepi",
            g.laluan("JB", "Penang") == Some(vec!["JB", "KL", "Ipoh", "Penang"])
                && dekat == Some(vec!["KL", "Ipoh", "Penang"])
                && jauh == Some(vec!["KL", "JB", "Kuching", "Penang"])
                && g.laluan("KL", "KL") == Some(vec!["KL"])
                && g.laluan("KL", "Kuching").is_none()
                && g.laluan("Melaka", "Melaka").is_none(),
        ),
        ("nod yang dipegang hidup, tanpa graf", kl.nama == "KL" && Rc::strong_count(&kl) == 1 && kl.jiran() == [("KL", 0)]),
    ];
    for (nama, ok) in semakan {
        println!("[{}] {nama}", if ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
}
```

```text
KL → [("Ipoh", 200), ("JB", 330), ("KL", 0)]
KL ke Penang: None
nod hidup selepas graf dibuang: 4
[x] jiran dan sambung
[ ] graf dibuang: semua nod dibebaskan
[ ] buang: satu nod dibebaskan serta-merta
[ ] kemas: tepi mati dikira dan dibuang
[ ] laluan paling sedikit tepi
[ ] nod yang dipegang hidup, tanpa graf
1/6 lulus
```

## Tugasan

Ubah `Tepi`, `Nod` dan `Graf`. Jangan ubah `peta` atau `main`.

1. **Betulkan kebocoran.** Apabila graf dibuang, setiap nod mesti dibebaskan, walaupun ada bulatan dan tepi ke diri sendiri.
2. `buang("JB")` mesti membebaskan nod itu **serta-merta**, dan ia hilang daripada `jiran` nod lain.
3. Nod yang dipegang dari luar terus hidup selepas graf dibuang. Namanya masih boleh dibaca.
4. `kemas` membuang tepi yang menunjuk ke nod yang sudah tiada, dan memulangkan bilangannya.
5. `laluan` mencari laluan dengan **tepi paling sedikit** (bukan kilometer paling sedikit). Dari KL ke KL ialah `["KL"]`. Nama yang tidak dikenali: `None`.

<details>
<summary>💡 Petunjuk 1: satu jenis berubah</summary>

`ke: Weak<Nod>`. Kemudian ikut ralat pengkompil: `Rc::downgrade(ke)` dalam `sambung`, dan `upgrade()` dalam `jiran`. Tugasan 1, 2 dan 3 siap bersama-sama.
</details>

<details>
<summary>💡 Petunjuk 2: `kemas`</summary>

`tepi.retain(|t| t.ke.strong_count() > 0)`. Bandingkan `len()` sebelum dan selepas.
</details>

<details>
<summary>💡 Petunjuk 3: `laluan`</summary>

`VecDeque` berisi laluan yang separuh siap, dan `HashSet` nama yang sudah dilihat. Ambil dari depan, tambah di belakang. Tanpa `HashSet`, bulatan KL → Ipoh → KL tidak akan berakhir.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan semuanya di antara `use` dan `fn peta`, dan tambah `HashSet` serta `VecDeque` pada `use std::collections`:

```rust,ignore
struct Tepi {
    ke: Weak<Nod>, // menunjuk sahaja. Graf ialah pemilik.
    km: u32,
}

struct Nod {
    nama: &'static str,
    tepi: RefCell<Vec<Tepi>>, // RefCell: tepi boleh ditambah melalui &self
}

impl Nod {
    /// Jiran yang masih wujud, mengikut turutan ditambah.
    fn jiran(&self) -> Vec<(&'static str, u32)> {
        self.tepi.borrow().iter().filter_map(|t| Some((t.ke.upgrade()?.nama, t.km))).collect()
    }
}

#[derive(Default)]
struct Graf {
    nod: HashMap<&'static str, Rc<Nod>>,
}

impl Graf {
    fn tambah(&mut self, nama: &'static str) -> Rc<Nod> {
        let baru = || Rc::new(Nod { nama, tepi: RefCell::default() });
        Rc::clone(self.nod.entry(nama).or_insert_with(baru))
    }

    /// Tepi sehala. `false` jika salah satu nod tiada.
    fn sambung(&self, dari: &str, ke: &str, km: u32) -> bool {
        let (Some(dari), Some(ke)) = (self.nod.get(dari), self.nod.get(ke)) else {
            return false;
        };
        dari.tepi.borrow_mut().push(Tepi { ke: Rc::downgrade(ke), km });
        true
    }

    /// `false` jika nod itu tiada.
    fn buang(&mut self, nama: &str) -> bool {
        self.nod.remove(nama).is_some()
    }

    /// Buang tepi yang menunjuk ke nod yang sudah tiada. Pulangkan bilangannya.
    fn kemas(&self) -> usize {
        let mut dibuang = 0;
        for nod in self.nod.values() {
            let mut tepi = nod.tepi.borrow_mut();
            let asal = tepi.len();
            tepi.retain(|t| t.ke.strong_count() > 0);
            dibuang += asal - tepi.len();
        }
        dibuang
    }

    /// Laluan dengan bilangan tepi paling sedikit.
    fn laluan(&self, dari: &str, ke: &str) -> Option<Vec<&'static str>> {
        let mula = self.nod.get(dari)?;
        let mut dilihat = HashSet::from([mula.nama]);
        let mut giliran = VecDeque::from([vec![mula.nama]]);
        while let Some(laluan) = giliran.pop_front() {
            let akhir = *laluan.last()?;
            if akhir == ke {
                return Some(laluan);
            }
            let Some(nod) = self.nod.get(akhir) else {
                continue; // sudah dibuang daripada graf, tetapi masih dipegang orang lain
            };
            for (jiran, _) in nod.jiran() {
                if dilihat.insert(jiran) {
                    let mut baru = laluan.clone();
                    baru.push(jiran);
                    giliran.push_back(baru);
                }
            }
        }
        None
    }
}
```

```text
KL → [("Ipoh", 200), ("JB", 330), ("KL", 0)]
KL ke Penang: Some(["KL", "Ipoh", "Penang"])
nod hidup selepas graf dibuang: 0
[x] jiran dan sambung
[x] graf dibuang: semua nod dibebaskan
[x] buang: satu nod dibebaskan serta-merta
[x] kemas: tepi mati dikira dan dibuang
[x] laluan paling sedikit tepi
[x] nod yang dipegang hidup, tanpa graf
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Kod yang bocor lulus ujian pertama.** Ia memberi jawapan yang betul. Hanya soalan "adakah ia dibebaskan?" yang menemui masalahnya.
- **`Weak` ialah alat ujian yang baik.** Pemeriksa menyimpan `Weak` ke setiap nod, membuang graf, dan mengira yang masih hidup. Ia memerhati tanpa mengubah jawapan.
- **Kuching dibebaskan walaupun dalam versi yang bocor.** Tiada tepi menunjuk kepadanya. Kebocoran bergantung pada data, dan sebab itu ia terlepas daripada ujian.
- **KL yang dipegang masih menyenaraikan dirinya sebagai jiran.** Tepi ke diri sendiri masih sah, kerana KL masih hidup. Yang lain sudah hilang.

## 🏆 Cabaran

1. `jarak(dari, ke) -> Option<u32>`: kilometer paling sedikit. (Petunjuk: `BinaryHeap`.)
2. Tulis semula `Graf` dengan `Vec<Nod>` dan index. Apa yang menjadi lebih mudah? Apa yang berlaku kepada `buang`?
3. Bina cache gambar: `HashMap<String, Weak<Gambar>>`. Gambar yang masih digunakan dikongsi; yang lain dimuat semula.
4. Tambah induk pada pokok `Kategori`: anak `Rc`, induk `Weak`. Cetak laluan penuh dari akar.
5. Tukar `Rc` kepada `Arc` dalam makmal ini. Apa lagi yang mesti berubah sebelum graf itu boleh menyeberang thread?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Tambah `BinaryHeap` pada `use std::collections`, dan `use std::cmp::Reverse;`. Kemudian, dalam `impl Graf`:

```rust,ignore
    /// Kilometer paling sedikit. `None` jika tiada laluan, atau nama tidak dikenali.
    fn jarak(&self, dari: &str, ke: &str) -> Option<u32> {
        let mula = self.nod.get(dari)?;
        let mut selesai = HashSet::new();
        let mut heap = BinaryHeap::from([Reverse((0, mula.nama))]);
        while let Some(Reverse((km, nama))) = heap.pop() {
            if nama == ke {
                return Some(km);
            }
            if !selesai.insert(nama) {
                continue; // entri basi: sudah sampai melalui jalan yang lebih dekat
            }
            let Some(nod) = self.nod.get(nama) else { continue };
            heap.extend(nod.jiran().into_iter().map(|(jiran, tambah)| Reverse((km + tambah, jiran))));
        }
        None
    }
```

```rust,ignore
    #[test]
    fn jauh_tetapi_dekat() {
        let mut g = peta();
        assert_eq!(g.jarak("JB", "Penang"), Some(330 + 200 + 160));
        assert_eq!(g.jarak("KL", "KL"), Some(0));
        assert_eq!(g.jarak("KL", "Kuching"), None);
        g.tambah("Taiping");
        g.sambung("KL", "Penang", 900); // terus, tetapi jauh
        assert_eq!(g.laluan("KL", "Penang"), Some(vec!["KL", "Penang"]));
        assert_eq!(g.jarak("KL", "Penang"), Some(360)); // melalui Ipoh
    }
```

Bentuknya sama dengan `laluan`. Yang bertukar hanyalah baris gilirannya: `VecDeque` memberi yang paling awal masuk, heap memberi yang paling dekat. Perbezaan kedua: nod ditanda selesai semasa ia **keluar** daripada heap, bukan semasa ia masuk. Lihat [Laluan Terpendek](binaryheap.md#bab-6-laluan-terpendek-).

</details>

<details><summary>Jawapan 2</summary>

```rust
struct Nod {
    nama: &'static str,
    tepi: Vec<(usize, u32)>, // (index, km)
}

#[derive(Default)]
struct Graf {
    nod: Vec<Option<Nod>>, // None: sudah dibuang
}

impl Graf {
    fn tambah(&mut self, nama: &'static str) -> usize {
        self.nod.push(Some(Nod { nama, tepi: Vec::new() }));
        self.nod.len() - 1
    }

    fn sambung(&mut self, dari: usize, ke: usize, km: u32) {
        if let Some(Some(nod)) = self.nod.get_mut(dari) {
            nod.tepi.push((ke, km));
        }
    }

    fn jiran(&self, i: usize) -> Vec<(&'static str, u32)> {
        let Some(Some(nod)) = self.nod.get(i) else { return Vec::new() };
        nod.tepi.iter().filter_map(|&(ke, km)| Some((self.nod.get(ke)?.as_ref()?.nama, km))).collect()
    }

    fn buang(&mut self, i: usize) -> bool {
        self.nod.get_mut(i).and_then(Option::take).is_some()
    }
}

fn main() {
    let mut g = Graf::default();
    let (kl, ipoh, jb) = (g.tambah("KL"), g.tambah("Ipoh"), g.tambah("JB"));
    g.sambung(kl, ipoh, 200);
    g.sambung(kl, jb, 330);
    g.sambung(jb, kl, 330); // bulatan, dan tiada apa-apa bocor
    assert!(g.buang(ipoh) && !g.buang(ipoh));
    assert_eq!(g.jiran(kl), [("JB", 330)]);
}
```

**Lebih mudah:** tiada `Rc`, `Weak` atau `RefCell`. `Vec` ialah pemilik tunggal, jadi bulatan tidak boleh bocor. Graf ini juga boleh menyeberang thread tanpa apa-apa perubahan.

**`buang` menjadi lebih sukar.** `Vec::remove(i)` menganjak semua nod selepas `i`, dan setiap tepi ke nod itu kini menunjuk ke bandar yang salah, tanpa ralat. `swap_remove` melakukan perkara yang sama kepada satu nod. Sebab itu slotnya dikosongkan dan tidak digunakan semula. `Vec` itu tidak mengecil sehingga anda membina semula graf.

**Yang hilang:** tugasan 3. Tetingkap butiran hanya memegang nombor, dan nombor tidak menghidupkan nod.

</details>

<details><summary>Jawapan 3</summary>

```rust
use std::collections::HashMap;
use std::rc::{Rc, Weak};

struct Gambar {
    piksel: Vec<u8>,
}

#[derive(Default)]
struct Cache {
    gambar: HashMap<String, Weak<Gambar>>,
    dimuat: u32,
}

impl Cache {
    fn ambil(&mut self, nama: &str) -> Rc<Gambar> {
        if let Some(g) = self.gambar.get(nama).and_then(Weak::upgrade) {
            return g;
        }
        self.gambar.retain(|_, g| g.strong_count() > 0); // buang entri yang mati
        self.dimuat += 1;
        let g = Rc::new(Gambar { piksel: vec![0; 1024] }); // baca fail di sini
        self.gambar.insert(nama.to_string(), Rc::downgrade(&g));
        g
    }
}

fn main() {
    let mut cache = Cache::default();
    let a = cache.ambil("logo.png");
    let b = cache.ambil("logo.png");
    assert!(Rc::ptr_eq(&a, &b) && cache.dimuat == 1); // dikongsi

    drop((a, b));
    assert_eq!(cache.ambil("logo.png").piksel.len(), 1024);
    assert_eq!(cache.dimuat, 2); // tiada yang menggunakannya, jadi dimuat semula

    cache.ambil("peta.png");
    assert_eq!(cache.gambar.len(), 1); // entri logo.png sudah dikemas
}
```

Tanpa `retain`, gambarnya dibebaskan tetapi **namanya** tinggal dalam `HashMap` selama-lamanya. `retain` hanya berjalan apabila gambar perlu dimuat, dan membaca fail jauh lebih perlahan daripada itu.

Cache ini tidak menyimpan apa-apa untuk kemudian. Jika gambar yang baru ditutup selalu dibuka semula, simpan juga beberapa `Rc` yang terakhir.

</details>

<details><summary>Jawapan 4</summary>

```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

struct Kategori {
    nama: &'static str,
    induk: Weak<Kategori>,
    anak: RefCell<Vec<Rc<Kategori>>>,
}

impl Kategori {
    fn akar(nama: &'static str) -> Rc<Self> {
        Rc::new(Kategori { nama, induk: Weak::new(), anak: RefCell::default() })
    }

    fn tambah(self: &Rc<Self>, nama: &'static str) -> Rc<Self> {
        let anak = Rc::new(Kategori { nama, induk: Rc::downgrade(self), anak: RefCell::default() });
        self.anak.borrow_mut().push(Rc::clone(&anak));
        anak
    }

    fn laluan(&self) -> String {
        match self.induk.upgrade() {
            Some(induk) => format!("{} > {}", induk.laluan(), self.nama),
            None => self.nama.to_string(),
        }
    }
}

fn main() {
    let kedai = Kategori::akar("Kedai");
    let beras = kedai.tambah("Makanan").tambah("Beras");
    assert_eq!(beras.laluan(), "Kedai > Makanan > Beras");

    drop(kedai);
    assert_eq!(beras.laluan(), "Beras"); // induknya sudah tiada
}
```

`self: &Rc<Self>` diperlukan kerana `Rc::downgrade` memerlukan `Rc`, bukan `&Kategori`.

Seseorang mesti memegang akar. Jika tidak, laluannya terpotong **tanpa ralat**, kerana `None` bermaksud "saya akar" dan juga "induk saya sudah dibuang". Jika perbezaan itu penting, simpan `Option<Weak<Kategori>>`: `None` hanya untuk akar.

</details>

<details><summary>Jawapan 5</summary>

`Arc` sahaja tidak cukup. Hantar `Arc<Nod>` ke `thread::spawn`, dan compiler berkata:

```text
error[E0277]: `RefCell<Vec<Tepi>>` cannot be shared between threads safely
…
    = note: if you want to do aliasing and mutation between multiple threads, use `std::sync::RwLock` instead
…
    = note: required for `Arc<Nod>` to implement `Send`
```

`Arc` menjadikan **kiraannya** selamat, bukan isinya. Tukar isinya juga:

| Dahulu | Sekarang |
|---|---|
| `std::rc::{Rc, Weak}` | `std::sync::{Arc, RwLock, Weak}` |
| `Rc::new`, `Rc::clone`, `Rc::downgrade` | `Arc::new`, `Arc::clone`, `Arc::downgrade` |
| `RefCell<Vec<Tepi>>` | `RwLock<Vec<Tepi>>` |
| `.borrow()` | `.read().unwrap()` |
| `.borrow_mut()` | `.write().unwrap()` |

`Mutex` juga boleh. `RwLock` dipilih kerana graf dibaca jauh lebih kerap daripada diubah.

Selepas itu makmal ini lulus 6/6, dan `&Graf` boleh dibaca oleh beberapa thread:

```rust,ignore
    let g = peta();
    std::thread::scope(|s| {
        s.spawn(|| g.sambung("KL", "Kuching", 1000));
        s.spawn(|| println!("{:?}", g.laluan("KL", "Penang")));
    });
```

`tambah` dan `buang` masih memerlukan `&mut self`. Jika thread perlu memanggilnya juga, bungkus graf itu: `RwLock<Graf>`. Ketika itu kunci pada setiap nod boleh dibuang, jika `sambung` dan `kemas` turut mengambil `&mut self` dan tiada siapa mengubah nod dari luar graf.

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.**

```rust,ignore
let a = Rc::new(5);
let b = Rc::clone(&a);
let w = Rc::downgrade(&b);
drop(a);
println!("{} {:?}", Rc::strong_count(&b), w.upgrade());
drop(b);
println!("{:?}", w.upgrade());
```

<details><summary>Jawapan</summary>

`1 Some(5)`, kemudian `None`. `w` dibuat daripada `b`, tetapi ia menunjuk ke nilai, bukan ke `b`.
</details>

**2. Pilihan berganda.** Bila `Box` **tidak** membantu?

- A) enum yang mengandungi dirinya  B) `Vec` berisi pelbagai jenis dengan trait yang sama  C) `Box<Vec<u8>>` supaya data berada di heap  D) memulangkan `dyn Trait`

<details><summary>Jawapan</summary>

**C.** Data `Vec` sudah berada di heap.
</details>

**3. Cari bug.** Pemerhati menyimpan `Weak<Tetapan>`. Selepas tetapan dikemas kini melalui `Rc::make_mut`, pemerhati berhenti menerima perubahan.

<details><summary>Jawapan</summary>

`make_mut` memindahkan nilai ke blok baharu kerana ada `Weak`. Pemerhati memegang alamat lama. Guna `Rc<RefCell<Tetapan>>`, dan `Weak<RefCell<Tetapan>>` untuk pemerhati.
</details>

**4. Terangkan.** Kenapa `Rc::strong_count(&a)`, bukan `a.strong_count()`?

<details><summary>Jawapan</summary>

Kerana `Deref`. `a.sesuatu()` patut bermaksud method pada isinya. Fungsi milik `Rc` sengaja bukan method, supaya ia tidak menutup method `T`. (`Weak` tiada `Deref`, jadi `w.strong_count()` ialah method biasa.)
</details>

**5. Betulkan.** `struct Pekerja { ketua: Option<Rc<Pekerja>>, bawahan: RefCell<Vec<Rc<Pekerja>>> }`

<details><summary>Jawapan</summary>

Ketua memiliki bawahan, dan bawahan memiliki ketua: bulatan. `ketua: Option<Weak<Pekerja>>`, atau `Weak<Pekerja>` dengan `Weak::new()` bagi yang tiada ketua.
</details>

**6. Senario.** Memori pelayan naik 50 MB sehari. Tiada panic, tiada ralat. Di mana anda mula mencari?

<details><summary>Jawapan</summary>

Dua tempat. Pertama, koleksi yang hanya bertambah: `HashMap` cache tanpa had. Itu lebih kerap daripada bulatan. Kedua, struct dengan `Rc` atau `Arc` yang menunjuk balik ke induknya. Tambah kaunter dalam `Drop`, seperti dalam Senario, dan lihat sama ada ia turun.
</details>

---

# 📌 Intipati

- Tanya "siapa pemilik terakhir?" sebelum memilih penunjuk.
- `Box`: seorang. `Rc`: ramai, satu thread. `Arc`: ramai, banyak thread. `Weak`: kenal sahaja.
- `Rc::clone` menyalin penunjuk. Isinya baca sahaja.
- Dua `Rc` yang saling menunjuk tidak pernah dibebaskan. Arah ke belakang ialah `Weak`.
- `Box::new(array besar)` melalui stack dahulu.
- `make_mut` menyalin apabila dikongsi, dan memutuskan `Weak`.
- `Cow`: pinjam selagi boleh, salin apabila perlu.
- `Deref` untuk penunjuk, bukan untuk pewarisan.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Interior Mutability](interior_mutability.md) | **Seterusnya:** mengubah nilai yang dikongsi |
| [Drop & Lifecycle](drop_lifecycle.md) | bila nilai dibuang, dan bila tidak |
| [Clone vs Alternatif](clone_vs_alternatives.md) | `Arc` dan `Cow` sebagai ganti salinan |
| [Linked List](linkedlists.md) | `Box` dan index dalam struktur sebenar |
| [Multithreading](multithreading.md) | `Arc` bersama `Mutex` |
| [Rust Ownership Decision Tree](rust_ownership_tree.md) | carta memilih |

---

# 📋 Rujukan Pantas: Smart Pointer

| Saya perlu… | Guna |
|---|---|
| jenis rekursif, atau `dyn Trait` yang dimiliki | `Box<T>` |
| berkongsi baca, satu thread | `Rc<T>` |
| berkongsi baca, banyak thread | `Arc<T>` |
| berkongsi teks yang tidak berubah | `Rc<str>`, `Arc<str>` |
| menunjuk balik, memerhati, cache | `Weak<T>` |
| berkongsi **dan** mengubah | `Rc<RefCell<T>>`, `Arc<Mutex<T>>` |
| mungkin pinjam, mungkin milik | `Cow<'_, T>` |

| Tulis | Dapat |
|---|---|
| `*kotak` | isi `Box`, dipindahkan keluar |
| `Rc::clone(&a)` | pemilik baharu |
| `Rc::ptr_eq(&a, &b)` | adakah nilai yang sama di heap? |
| `Rc::strong_count(&a)`, `Rc::weak_count(&a)` | kiraan |
| `Rc::get_mut(&mut a)` | `Option<&mut T>`: `None` jika ada pemilik lain atau `Weak` |
| `Rc::make_mut(&mut a)` | `&mut T`, salin jika dikongsi |
| `Rc::try_unwrap(a)`, `Rc::into_inner(a)` | isinya, jika pemilik terakhir |
| `Rc::unwrap_or_clone(a)` | isinya, atau salinan |
| `Rc::downgrade(&a)` | `Weak<T>` |
| `w.upgrade()` | `Option<Rc<T>>` |
| `Rc::new_cyclic(\|w\| …)` | nilai yang mengenali dirinya |
| `cow.to_mut()`, `cow.into_owned()` | `&mut`, nilai penuh |

Semua fungsi `Rc` di atas wujud pada `Arc` dengan nama yang sama.

---

*Setiap nilai perlukan seseorang yang bertanggungjawab ke atasnya. Yang lain cukup dengan tahu namanya.* 🦀
