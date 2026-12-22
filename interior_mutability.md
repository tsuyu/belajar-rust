# 🔄 Interior Mutability: Peraturan Sama, Masa Lain

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Smart Pointers](smart_pointers.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan apa yang berpindah daripada compile ke runtime, dan harganya
> - guna `Cell` untuk salin dan ganti, dan `RefCell` untuk meminjam ke dalam
> - kenal pasti pinjaman yang hidup terlalu lama dalam `match`, gelung dan callback
> - elak panic apabila dua `Rc` menunjuk ke data yang sama
> - elak `Mutex` yang tergantung, dan kemas kini yang hilang antara dua kunci
> - isi nilai sekali dengan `OnceCell`/`OnceLock`/`LazyLock`, tanpa mengingati kegagalan
> - pilih alat yang betul, dan tahu bila `&mut` sudah cukup
> - baca dan betulkan 5 ralat interior mutability
>
> ➡️ **Seterusnya:** [Drop & Lifecycle](drop_lifecycle.md) · 🔗 **Berkaitan:** [Smart Pointers](smart_pointers.md), [Multithreading](multithreading.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi mengubah data melalui `&`: `Cell`, `RefCell`, `OnceCell`/`OnceLock`, `LazyCell`/`LazyLock`, dan bagaimana `Mutex`/`RwLock` meneruskan idea yang sama ke banyak thread.
> `Rc`, `Weak` dan kitaran → [Smart Pointers](smart_pointers.md#bab-6-weakt--elak-reference-cycle-). Poisoning, deadlock dua kunci dan `try_lock` → [Multithreading](multithreading.md#bab-5-mutex--thread-safe-mutability-). Bila guard di-drop → [Drop & Lifecycle](drop_lifecycle.md). Atomic → [Atomic & Cache](atomic_cache.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows 64-bit. ID thread ditulis `(…)`, dan baris nota `RUST_BACKTRACE` dibuang. Beberapa mesej compiler hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Cache yang Rosak Hanya Apabila Kosong

Mencari harga daripada pembekal mengambil masa dua saat, jadi anda menambah cache. `harga` menerima `&self`, kerana pemanggil hanya mahu **membaca** harga. Cache di dalamnya pula perlu berubah. `RefCell` membenarkannya:

```rust,should_panic
use std::cell::RefCell;
use std::collections::HashMap;

struct Kedai {
    cache: RefCell<HashMap<String, u32>>,
}

impl Kedai {
    fn harga(&self, kod: &str) -> u32 {
        match self.cache.borrow().get(kod).copied() {
            Some(sen) => sen,
            None => {
                let sen = 1250; // pura-pura: tanya pembekal
                self.cache.borrow_mut().insert(kod.to_string(), sen);
                sen
            }
        }
    }
}

fn main() {
    let kedai = Kedai { cache: RefCell::new(HashMap::from([("TEH".to_string(), 800)])) };
    println!("TEH: {}", kedai.harga("TEH"));
    println!("KOPI: {}", kedai.harga("KOPI"));
}
```

```text
TEH: 800

thread 'main' (…) panicked at src\main.rs:14:28:
RefCell already borrowed
```

Ia compile. Ujian anda lulus, kerana ujian itu mengisi cache dahulu. Demo pun lancar. Kemudian program dimulakan semula pada pagi Isnin dengan cache kosong, dan pelanggan pertama menjatuhkannya.

`.copied()` sudah menyalin nilai itu keluar. Jadi siapa yang masih meminjam?

`match` yang meminjam. Hasil `self.cache.borrow()` ialah nilai sementara, dan nilai sementara dalam `match` hidup sehingga **seluruh** `match` tamat. Dalam cabang `None`, pintu itu masih terbuka.

Pembaikannya satu baris:

```rust
use std::cell::RefCell;
use std::collections::HashMap;

struct Kedai {
    cache: RefCell<HashMap<String, u32>>,
}

impl Kedai {
    fn harga(&self, kod: &str) -> u32 {
        let ada = self.cache.borrow().get(kod).copied(); // pinjaman tamat di `;`
        match ada {
            Some(sen) => sen,
            None => {
                let sen = 1250;
                self.cache.borrow_mut().insert(kod.to_string(), sen);
                sen
            }
        }
    }
}

fn main() {
    let kedai = Kedai { cache: RefCell::default() };
    println!("KOPI: {} {}", kedai.harga("KOPI"), kedai.harga("KOPI"));
}
```

```text
KOPI: 1250 1250
```

Peraturan pinjaman tidak pernah hilang. `RefCell` hanya mengubah **bila** ia disemak, dan siapa yang mengetahuinya dahulu: anda, atau pelanggan.

## 🤔 Fikir Dulu

1. `for x in senarai.borrow().iter() { … }`. Bila pinjaman itu tamat?
2. Anda menggantikan `RefCell` dalam senario tadi dengan `Mutex`, dan `borrow` dengan `lock`. Apa yang pelanggan pertama nampak sekarang?
3. Dua thread menggunakan `Mutex` dengan betul: kunci, baca, lepas, kunci, tulis `n + 1`, lepas. Kiraan akhirnya?

<details>
<summary>💡 Jawapan</summary>

1. Selepas pusingan **terakhir**, bukan selepas setiap pusingan. [Bab 3](#bab-3-pinjaman-yang-hidup-terlalu-lama-).
2. Tiada apa-apa. Tiada panic, tiada jawapan: program menunggu dirinya sendiri. [Bab 5](#bab-5-mutext--thread-safe-mutability-).
3. Mungkin 1. Kedua-duanya mungkin membaca 0. [Bab 5](#bab-5-mutext--thread-safe-mutability-).
</details>

## 🗺️ Visual: Peraturan Sama, Penguat Kuasa Lain

```text
          "banyak pembaca, ATAU satu penulis"

  &mut T      ──►  compiler       ──►  tidak compile
  RefCell<T>  ──►  kiraan, runtime ─►  PANIC
  Mutex<T>    ──►  kunci, runtime  ─►  TUNGGU (mungkin selamanya)
  RwLock<T>   ──►  kunci, runtime  ─►  TUNGGU (pembaca boleh serentak)

  Cell<T>     ──►  tidak perlu disemak: tiada siapa diberi & ke dalam
  OnceCell<T> ──►  boleh ditulis sekali; selepas itu & sahaja
```

Semakin ke bawah, semakin lewat anda tahu. Sebab itu `&mut` ialah pilihan pertama.

## 🧾 Analogi: Papan Putih di Pejabat

| Alat | Papan putih |
|---|---|
| `&mut T` | Tempahan bilik dibuat sebelum hari mesyuarat. Pertindihan ditolak semasa menempah. |
| `Cell<T>` | Kad kecil di pintu. Tiada siapa berdiri membacanya; anda ambil satu salinan, atau tukar kad itu. |
| `RefCell<T>` | Buku log di pintu. Tandatangan masuk, tandatangan keluar. Masuk semasa orang lain menulis? Penggera berbunyi. |
| `Mutex<T>` | Satu kunci. Beratur. Jika **anda** yang memegang kunci dan beratur sekali lagi, anda menunggu diri sendiri. |
| `OnceCell<T>` | Plak batu. Diukir sekali. |
| `LazyLock<T>` | Kopi yang dibancuh apabila orang pertama memintanya, dan dikongsi selepas itu. |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | `Cell`: ubah tanpa meminjam |
| 2 | `RefCell`: pinjam, dengan semakan runtime |
| 3 | Di mana pinjaman hidup lebih lama daripada yang anda sangka? |
| 4 | `Rc<RefCell<T>>`: banyak pemilik, satu data |
| 5–6 | `Mutex` dan `RwLock`: idea yang sama, banyak thread |
| 7–8 | Isi sekali: `OnceCell`, `OnceLock`, `LazyCell`, `LazyLock` |
| 9 | Pilih, dan bila **jangan** |

---

# BAB 1: Cell\<T\> — Paling Ringan ⚡

`Cell` membenarkan dua perkara melalui `&`: **salin keluar**, dan **ganti**.

```rust
use std::cell::Cell;

struct Artikel {
    tajuk: String,
    dibaca: Cell<u32>,
}

impl Artikel {
    fn tajuk(&self) -> &str {
        self.dibaca.set(self.dibaca.get() + 1);
        &self.tajuk
    }
}

fn main() {
    let artikel = Artikel { tajuk: "Padi".into(), dibaca: Cell::new(0) }; // tiada `mut`
    println!("{} {}", artikel.tajuk(), artikel.tajuk());
    println!("dibaca {} kali", artikel.dibaca.get());

    // Bukan Copy? Tukar, jangan salin.
    let nota = Cell::new(String::from("draf"));
    let lama = nota.replace("siap".into());
    println!("{lama} → {}", nota.into_inner());
}
```

```text
Padi Padi
dibaca 2 kali
draf → siap
```

| Method | Perlu | Buat apa |
|---|---|---|
| `get()` | `T: Copy` | salinan nilai |
| `set(v)` | – | ganti; yang lama dibuang |
| `replace(v)` | – | ganti, dan pulangkan yang lama |
| `take()` | `T: Default` | ambil, dan tinggalkan nilai lalai |
| `update(f)` | `T: Copy` | `set(f(get()))` |

`Cell` tidak pernah memberi `&T` ke dalam. Jadi tiada rujukan yang boleh menjadi basi, tiada yang perlu disemak, dan tiada yang boleh panic.

## 🧠 Brain Teaser #1

```rust
use std::cell::Cell;
use std::rc::Rc;

fn main() {
    let a = Cell::new(1);
    let b = a.clone();
    b.set(5);

    let c = Rc::new(Cell::new(1));
    let d = Rc::clone(&c);
    d.set(5);

    println!("{} {}", a.get(), c.get());
}
```

<details>
<summary>👀 Jawapan</summary>

```text
1 5
```

`Cell::clone` membuat `Cell` **baharu** dengan salinan nilainya. `Rc::clone` pula memberi satu lagi pemilik kepada `Cell` yang sama. Kedua-duanya ditulis `clone`, dan hanya satu yang berkongsi.
</details>

---

# BAB 2: RefCell\<T\> — Runtime Borrow Check 🔍

Mahu `push` ke dalam `Vec`? Anda memerlukan `&mut`, bukan salinan. `RefCell` meminjamkannya, dan mengira:

```rust
use std::cell::RefCell;

fn main() {
    let senarai = RefCell::new(vec![1, 2, 3]);

    {
        let a = senarai.borrow();
        let b = senarai.borrow(); // banyak pembaca: boleh
        println!("{} {}", a.len(), b.len());
        println!("{:?}", senarai.try_borrow_mut().map(|_| ()));
    } // a dan b dipulangkan

    senarai.borrow_mut().push(4); // dipinjam dan dipulangkan dalam satu baris
    println!("{senarai:?}");

    let tulis = senarai.borrow_mut();
    println!("{senarai:?} {tulis:?}");
}
```

```text
3 3
Err(BorrowMutError)
RefCell { value: [1, 2, 3, 4] }
RefCell { value: <borrowed> } [1, 2, 3, 4]
```

`borrow()` memulangkan `Ref<T>`, dan `borrow_mut()` memulangkan `RefMut<T>`. Kedua-duanya bertindak seperti rujukan biasa, dengan satu tambahan: apabila di-drop, kiraan dibetulkan. **Pinjaman tamat apabila guard itu di-drop**, bukan apabila kali terakhir digunakan seperti `&` biasa.

| Sedang dipinjam | `borrow()` | `borrow_mut()` |
|---|---|---|
| tiada | ✔ | ✔ |
| `Ref` | ✔ | panic: `RefCell already borrowed` |
| `RefMut` | panic: `RefCell already mutably borrowed` | panic: `RefCell already borrowed` |

`try_borrow` dan `try_borrow_mut` memulangkan `Result`. Gunakannya apabila "sedang sibuk" ialah keadaan yang sah. Jika ia **sepatutnya** tidak sibuk, panic lebih baik: `if let Ok(…) = x.try_borrow_mut()` yang gagal secara senyap bermaksud satu perubahan hilang tanpa sesiapa tahu.

Jika anda memiliki `RefCell` itu sebagai `mut`, `get_mut()` memberi `&mut T` terus, dan compiler yang menyemaknya.

> "Satu thread" bermaksud **tidak boleh dikongsi**. `RefCell` boleh **dipindahkan** ke thread lain, selagi isinya boleh.

---

# BAB 3: Pinjaman yang Hidup Terlalu Lama ⏳

Panic `RefCell` jarang datang daripada dua `borrow` yang bersebelahan. Ia datang daripada pinjaman yang tidak kelihatan.

## Nilai Sementara dalam Kepala Pernyataan

| Kod | Pinjaman tamat |
|---|---|
| `let n = c.borrow().len();` | di `;` |
| `if c.borrow().is_empty() { … }` | sebelum `{` |
| `if let Some(x) = c.borrow().first() { … }` | selepas `}` |
| `if let … { } else { … }` | edition 2024: sebelum `else`. Edition 2021: selepas `else` |
| `while let Some(x) = c.borrow_mut().pop() { … }` | selepas `}` setiap pusingan |
| `match c.borrow().get(k) { … }` | selepas `}` |
| `for x in c.borrow().iter() { … }` | selepas **semua** pusingan |

```rust,should_panic
use std::cell::RefCell;

fn main() {
    let kerja = RefCell::new(vec!["hantar", "bungkus"]);
    while let Some(k) = kerja.borrow_mut().pop() {
        println!("{k}");
        if k == "bungkus" {
            kerja.borrow_mut().push("lekat label");
        }
    }
}
```

```text
bungkus

thread 'main' (…) panicked at src\main.rs:8:19:
RefCell already borrowed
```

`k` hanyalah `&str` yang sudah keluar daripada `Vec`. Pinjamannya masih hidup juga. Asingkan pinjaman daripada badan gelung:

```rust
use std::cell::RefCell;

fn main() {
    let kerja = RefCell::new(vec!["hantar", "bungkus"]);
    loop {
        let seterusnya = kerja.borrow_mut().pop();
        let Some(k) = seterusnya else { break };
        println!("{k}");
        if k == "bungkus" {
            kerja.borrow_mut().push("lekat label");
        }
    }
}
```

```text
bungkus
lekat label
hantar
```

> ⚠️ Lihat baris `if let … else` dalam jadual tadi. Kod yang sama berjalan dalam edition 2024, dan panic dalam edition 2021. Jika anda menyalin kod baharu ke projek lama, uji cabang `else` itu.

## Memanggil Kod Orang Lain Sambil Meminjam

```rust,should_panic
use std::cell::RefCell;

type Pendengar = Box<dyn Fn(&Loceng)>;

struct Loceng {
    pendengar: RefCell<Vec<Pendengar>>,
}

impl Loceng {
    fn langgan(&self, f: Pendengar) {
        self.pendengar.borrow_mut().push(f);
    }

    fn bunyi(&self) {
        for f in self.pendengar.borrow().iter() {
            f(self); // apa yang f buat? Loceng tidak tahu
        }
    }
}

fn main() {
    let loceng = Loceng { pendengar: RefCell::default() };
    loceng.langgan(Box::new(|_| println!("ting")));
    loceng.bunyi();

    loceng.langgan(Box::new(|l| l.langgan(Box::new(|_| println!("tong")))));
    loceng.bunyi();
}
```

```text
ting
ting

thread 'main' (…) panicked at src\main.rs:11:24:
RefCell already borrowed
```

`bunyi` nampak betul, dan `langgan` nampak betul. Bug itu hanya wujud apabila satu memanggil yang lain melalui callback. Tiada fungsi yang boleh dilihat sendirian untuk menemuinya.

Tabiat yang menghapuskan ketiga-tiga bentuk ini:

```text
1. SALIN keluar apa yang perlu      let ada = c.borrow().get(k).copied();
2. TAMATKAN pinjaman                di `;`
3. BARU panggil kod lain            tanya(), f(self), borrow_mut()
```

## Pinjaman yang Dipulangkan

Kadangkala anda memang mahu memberi pemanggil pandangan ke dalam `RefCell`. `&str` tidak boleh ([Ralat 3](#ralat-3-memulangkan--daripada-borrow)), tetapi `Ref` boleh:

```rust
use std::cell::{Ref, RefCell};

struct Profil {
    nama: RefCell<String>,
}

impl Profil {
    fn nama(&self) -> Ref<'_, str> {
        Ref::map(self.nama.borrow(), String::as_str)
    }

    fn tukar(&self, baharu: &str) {
        *self.nama.borrow_mut() = baharu.to_string();
    }
}

fn main() {
    let p = Profil { nama: RefCell::new("Aina".into()) };
    println!("{} ({})", &*p.nama(), p.nama().len());
    p.tukar("Badrul");
    println!("{}", &*p.nama());
}
```

```text
Aina (4)
Badrul
```

Harganya: selagi pemanggil menyimpan `Ref` itu, `tukar` akan panic. Anda telah menyerahkan peraturan dalaman anda kepada orang lain. Untuk API awam, pulangkan `String` melainkan salinan itu terbukti mahal.

---

# BAB 4: Rc\<RefCell\<T\>\> — Shared Mutable Data 🔀

`Rc` memberi banyak pemilik, tetapi hanya `&T`. `RefCell` menukar `&` itu kepada `&mut`, sebentar. Bersama-sama: **banyak pemilik yang boleh mengubah**.

```rust
use std::cell::RefCell;
use std::rc::Rc;

struct Kasir {
    nama: &'static str,
    laci: Rc<RefCell<Vec<String>>>,
}

impl Kasir {
    fn jual(&self, barang: &str) {
        self.laci.borrow_mut().push(format!("{}: {barang}", self.nama));
    }
}

fn main() {
    let laci = Rc::new(RefCell::new(Vec::new()));
    let aina = Kasir { nama: "Aina", laci: Rc::clone(&laci) };
    let badrul = Kasir { nama: "Badrul", laci: Rc::clone(&laci) };

    aina.jual("kopi");
    badrul.jual("teh");
    println!("{:?}, {} pemilik", laci.borrow(), Rc::strong_count(&laci));
}
```

```text
["Aina: kopi", "Badrul: teh"], 3 pemilik
```

## Dua Nama, Satu Data

Bahayanya ialah **alias**: dua pemboleh ubah yang nampak berbeza, tetapi menunjuk ke `RefCell` yang sama.

```rust,should_panic
use std::cell::RefCell;
use std::rc::Rc;

fn pindah(dari: &Rc<RefCell<i64>>, ke: &Rc<RefCell<i64>>, sen: i64) {
    let mut dari = dari.borrow_mut();
    let mut ke = ke.borrow_mut();
    *dari -= sen;
    *ke += sen;
}

fn main() {
    let simpanan = Rc::new(RefCell::new(1000));
    let semasa = Rc::new(RefCell::new(0));
    pindah(&simpanan, &semasa, 300);
    println!("{} {}", simpanan.borrow(), semasa.borrow());

    pindah(&simpanan, &simpanan, 50); // pengguna memilih akaun yang sama
}
```

```text
700 300

thread 'main' (…) panicked at src\main.rs:6:21:
RefCell already borrowed
```

Dengan `&mut i64` biasa, compiler akan menolak panggilan kedua itu. Dengan `RefCell`, ia menunggu pengguna memilih akaun yang sama. Pembaikan: pinjam satu demi satu, atau tolak akaun yang sama dengan `Rc::ptr_eq`.

`==` pun meminjam: `a == b` antara dua `RefCell` panic jika salah satunya sedang dipinjam untuk ditulis.

> `Rc` yang saling menunjuk tidak pernah dibebaskan. Pautan ke arah "induk" patut `Weak`: [Smart Pointers](smart_pointers.md#bab-6-weakt--elak-reference-cycle-).

## Sebelum Menulis `Rc<RefCell<…>>`

| Anda mahu | Cuba dahulu |
|---|---|
| dua fungsi mengubah struct yang sama | `&mut` sebagai parameter, satu demi satu |
| nod yang menunjuk satu sama lain | `Vec<Nod>`, dengan indeks sebagai pautan: [Linked List](linkedlists.md) |
| bahagian program berkongsi keadaan | satu pemilik; yang lain menghantar mesej atau memulangkan nilai |

---

# BAB 5: Mutex\<T\> — Thread-safe Mutability 🔒

`RefCell` mengira dengan nombor biasa, jadi dua thread boleh merosakkan kiraan itu. Compiler menolaknya ([Ralat 4](#ralat-4-cell-dalam-static)). `Mutex` ialah jawapannya:

```rust
use std::sync::Mutex;
use std::thread;

fn main() {
    let jumlah = Mutex::new(0);
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for _ in 0..1000 {
                    *jumlah.lock().unwrap() += 1;
                }
            });
        }
    });
    println!("{}", jumlah.into_inner().unwrap());
}
```

```text
4000
```

| `RefCell` | `Mutex` |
|---|---|
| `borrow_mut()` | `lock()` |
| `RefMut`, di-drop = dipulangkan | `MutexGuard`, di-drop = kunci dilepaskan |
| pertindihan → panic | pertindihan → **tunggu** |
| panic semasa memegang → tiada tanda | panic semasa memegang → *poisoned*, `lock()` memberi `Err` |

Jika thread itu hidup lebih lama daripada fungsi yang menciptanya, kongsi dengan `Arc<Mutex<T>>`.

## Bug yang Sama, Tanpa Panic

Tukar `borrow` dalam [Senario](#-senario-cache-yang-rosak-hanya-apabila-kosong) kepada `lock`:

```rust,ignore
match self.cache.lock().unwrap().get(kod).copied() {
    Some(sen) => sen,
    None => {
        self.cache.lock().unwrap().insert(…); // kunci itu masih di tangan kita
        …
    }
}
```

Pada komputer saya, ia berhenti di situ selama-lamanya. Std tidak menjanjikan yang mana: mengunci dua kali dalam thread yang sama mungkin tergantung, dan mungkin panic. Begitu juga `RwLock`, jika anda memegang `read()` dan memanggil `write()`. Kita boleh melihatnya dengan selamat melalui `try_lock`:

```rust
use std::sync::Mutex;

fn main() {
    let stok = Mutex::new(vec![5]);
    match stok.lock().unwrap().first() {
        Some(_) => println!("{:?}", stok.try_lock().map(|_| ()).map_err(|e| e.to_string())),
        None => println!("kosong"),
    }
    println!("{:?}", stok.try_lock().map(|g| g.len()).map_err(|e| e.to_string()));
}
```

```text
Err("try_lock failed because the operation would block")
Ok(1)
```

Tabiat Bab 3 sama pentingnya di sini: salin keluar, lepaskan, baru teruskan.

## Dua Kunci yang Betul, Satu Kiraan yang Salah

`Mutex` melindungi **setiap** akses. Ia tidak melindungi jarak **antara** dua akses:

```rust
use std::sync::{Barrier, Mutex};
use std::thread;

fn main() {
    let kiraan = Mutex::new(0);
    let serentak = Barrier::new(2); // memaksa masa yang malang itu berlaku setiap kali
    thread::scope(|s| {
        for _ in 0..2 {
            s.spawn(|| {
                let n = *kiraan.lock().unwrap(); // kunci dilepaskan di `;`
                serentak.wait();
                *kiraan.lock().unwrap() = n + 1; // n sudah basi
            });
        }
    });
    println!("{}", kiraan.into_inner().unwrap());
}
```

```text
1
```

Dua tambahan, dan jawapannya 1. Ini bukan data race, dan compiler tidak boleh mengesannya. **Semak dan ubah mesti berlaku di bawah guard yang sama**: `*kiraan.lock().unwrap() += 1`.

Jadi ada dua kesilapan yang bertentangan: memegang terlalu lama, dan melepaskan terlalu awal. Soalannya sentiasa: *apa yang mesti kekal benar dari saat saya membaca sehingga saya menulis?*

---

# BAB 6: RwLock\<T\> — Readers/Writer Lock 📖

`RwLock` ialah `RefCell` yang menunggu: banyak `read()`, atau satu `write()`.

```rust
use std::sync::RwLock;
use std::thread;

fn main() {
    let kadar = RwLock::new(vec![6, 8]);
    let jumlah: Vec<u32> = thread::scope(|s| {
        let pembaca: Vec<_> =
            (0..3).map(|_| s.spawn(|| kadar.read().unwrap().iter().sum())).collect();
        pembaca.into_iter().map(|p| p.join().unwrap()).collect()
    });
    println!("{jumlah:?}");

    kadar.write().unwrap().push(10);
    println!("{:?}", kadar.read().unwrap());
}
```

```text
[14, 14, 14]
[6, 8, 10]
```

| | `Mutex` | `RwLock` |
|---|---|---|
| Pembaca serentak | tidak | ya |
| `T` perlu | `Send` | `Send + Sync` |
| Pilih apabila | lalai | bacaan jauh lebih kerap, **dan** setiap bacaan memegang kunci agak lama |

"Banyak baca" sahaja tidak mencukupi. Pembaca pun mengemas kini kiraan yang dikongsi, jadi untuk bacaan yang singkat, `RwLock` mungkin tidak lebih laju. (Pada PC saya, dengan `--release`, satu thread tanpa persaingan: `Mutex` kira-kira 27 ns, `read()` 30 ns, dan `RefCell` 2 ns.) Mulakan dengan `Mutex`, dan ukur sebelum menukar. Siapa didahulukan, pembaca atau penulis, bergantung pada sistem operasi dan tidak dijanjikan oleh std.

Corak cache dengan `RwLock`: [Multithreading](multithreading.md#rwlock-pattern--cache). Dalam kod async: [Async](async.md#bab-6-mutex--shared-state-).

---

# BAB 7: OnceCell & OnceLock ☝️

Nilai yang **belum** ada semasa struct dibuat, dan tidak berubah selepas itu.

```rust
use std::cell::OnceCell;

struct Laporan {
    baris: Vec<u32>,
    jumlah: OnceCell<u32>,
}

impl Laporan {
    fn jumlah(&self) -> &u32 {
        self.jumlah.get_or_init(|| {
            println!("(mengira)");
            self.baris.iter().sum()
        })
    }
}

fn main() {
    let l = Laporan { baris: vec![5, 7], jumlah: OnceCell::new() };
    println!("{:?}", l.jumlah.get());
    println!("{} {}", l.jumlah(), l.jumlah());
    println!("{:?}", l.jumlah.set(99));
}
```

```text
None
(mengira)
12 12
Err(99)
```

Perhatikan: `jumlah()` memulangkan `&u32` biasa. `RefCell` tidak boleh berbuat demikian. `OnceCell` boleh, kerana selepas diisi, tiada siapa boleh menggantikannya melalui `&`.

`OnceLock` ialah versi untuk banyak thread, dan boleh menjadi `static`:

```rust
use std::sync::OnceLock;

static NAMA_KEDAI: OnceLock<String> = OnceLock::new();

fn main() {
    println!("{:?}", NAMA_KEDAI.set("Kedai Aina".into()));
    println!("{:?}", NAMA_KEDAI.set("Kedai Lain".into()));
    println!("{:?}", NAMA_KEDAI.get());
}
```

```text
Ok(())
Err("Kedai Lain")
Some("Kedai Aina")
```

`set` memulangkan nilai yang ditolak dalam `Err`. Jangan buang dengan `let _ =`: percubaan kedua biasanya bermaksud ada dua tempat yang menyangka ia pemiliknya.

## Kegagalan yang Diingati Selamanya

```rust,ignore
let kadar = self.kadar.get_or_init(|| tanya_pembekal().unwrap_or(0));
```

Pembekal gagal **sekali**, pada pukul 9 pagi. `0` disimpan, dan kadar itu kekal 0 sehingga program dimulakan semula. `get_or_init` tiada cara untuk berkata "belum berjaya". Versi yang boleh gagal, `get_or_try_init`, belum stabil dalam 1.100. Tulis tiga baris ini:

```rust,ignore
if let Some(kadar) = self.kadar.get() {
    return Some(*kadar);
}
let kadar = tanya_pembekal()?;              // gagal: sel kekal kosong
Some(*self.kadar.get_or_init(|| kadar))
```

---

# BAB 8: LazyCell & LazyLock 🦥

`OnceLock` diisi oleh sesiapa yang sampai dahulu. `LazyLock` pula membawa resipinya sendiri:

```rust
use std::collections::HashMap;
use std::sync::LazyLock;

static NEGERI: LazyLock<HashMap<&str, &str>> = LazyLock::new(|| {
    println!("(membina jadual)");
    HashMap::from([("KEL", "Kelantan"), ("PRK", "Perak")])
});

fn main() {
    println!("mula");
    println!("{:?} {:?}", NEGERI.get("KEL"), NEGERI.get("SBH"));
}
```

```text
mula
(membina jadual)
Some("Kelantan") None
```

Jadual itu dibina pada **akses pertama**, bukan semasa startup. Jika sepuluh thread sampai serentak, satu membina dan yang lain menunggu.

Dalam bahasa lain, ini kerja corak *Singleton*. Di Rust, satu `static` dengan `LazyLock` atau `OnceLock` sudah cukup.

| | Satu thread | Banyak thread, `static` |
|---|---|---|
| Diisi dari luar, atau nilai bergantung pada `self` | `OnceCell` | `OnceLock` |
| Resipi diketahui semasa menulis kod | `LazyCell` | `LazyLock` |

## Bila Malas Itu Salah

- **Konfigurasi wajib.** `LazyLock` yang membaca `API_KEY` tidak gagal semasa deploy. Ia gagal apabila permintaan pertama menyentuhnya, mungkin tiga jam kemudian. Baca semasa startup, dan hantar sebagai parameter: [Configuration Management](config_management.md#ralat-5-config-wajib-dimuat-secara-malas--panic-berjam-jam-selepas-deploy).
- **Resipi yang boleh gagal.** Jika closure `LazyLock` atau `LazyCell` panic, ia *poisoned*: setiap akses selepas itu panic juga. `OnceLock` pula membenarkan cubaan kedua.
- **Apa-apa yang perlu diuji dengan dua nilai.** `static` hanya ada satu bagi seluruh proses, dan semua ujian berkongsi.

---

# BAB 9: Pilih Yang Betul 🎯

```text
Bolehkah saya guna &mut?  ── ya ──►  &mut. Berhenti di sini.
        │ tidak
        ▼
Dikongsi antara thread?
        │
   tidak│                                   ya│
        ▼                                     ▼
 isi sekali?  ──► OnceCell / LazyCell   isi sekali?  ──► OnceLock / LazyLock
 salin/ganti? ──► Cell                  satu nombor? ──► Atomic*
 perlu &mut?  ──► RefCell               selebihnya   ──► Mutex  (RwLock jika diukur)
        │                                     │
        ▼                                     ▼
 banyak pemilik? tambah Rc              banyak pemilik? tambah Arc
```

| Jenis | Kongsi antara thread | Bila salah guna |
|---|---|---|
| `Cell<T>` | tidak | tiada panic; hanya nilai yang salah |
| `RefCell<T>` | tidak | panic |
| `OnceCell` / `LazyCell` | tidak | panic jika resipi memanggil dirinya sendiri |
| `Mutex` / `RwLock` | ya | tergantung |
| `OnceLock` / `LazyLock` | ya | tergantung atau panic jika resipi memanggil dirinya sendiri |

## Bila Jangan

Interior mutability sesuai apabila perubahan itu **tidak mengubah makna** di mata pemanggil: cache, kiraan akses, nilai yang dikira sekali. Dari luar, `harga(&self)` tetap "membaca harga".

Ia berbau apabila `fn padam_semua(&self)` wujud. `&mut self` memberitahu pemanggil bahawa sesuatu akan berubah, dan compiler menguatkuasakannya. Pengecualiannya ialah data yang memang dikongsi (`Rc`, `Arc`, `static`), seperti `Kasir` dalam Bab 4: `&mut` tidak mungkin di situ, jadi namakan method itu dengan jelas.

Menukar `&mut self` kepada `RefCell` semata-mata supaya ralat `E0502` hilang tidak menyelesaikan pertindihan itu. Ia menangguhkannya sehingga runtime.

## 🧠 Brain Teaser #2

Pilih satu bagi setiap keadaan:

1. Bilangan kali `&self` dipanggil, dalam program satu thread.
2. Regex yang digunakan oleh semua handler web.
3. Senarai sambungan aktif, diubah oleh banyak thread.
4. Fungsi yang menyusun `Vec` milik pemanggil.
5. Fon yang dimuatkan apabila tetingkap pertama dibuka, dalam struct aplikasi desktop satu thread.

<details>
<summary>👀 Jawapan</summary>

1. `Cell<u32>`.
2. `static` dengan `LazyLock<Regex>`. Resipinya tetap.
3. `Mutex<HashMap<…>>` dalam `Arc`.
4. Tiada. `&mut Vec<T>`, atau `&mut [T]`.
5. `OnceCell<Fon>`.
</details>

---

# 🔬 Di Bawah Tabir

Semua jenis ini dibina di atas satu jenis: `UnsafeCell<T>`. Ia satu-satunya cara sah dalam Rust untuk mengubah data di belakang `&`. Tanpanya, compiler berhak menganggap data di belakang `&T` tidak berubah, dan menyimpan salinan lama dalam daftar CPU. Yang lain ialah peraturan yang berbeza di atas `UnsafeCell`:

```text
Cell<T>     =  UnsafeCell<T>                      + "jangan sekali-kali beri &"
RefCell<T>  =  UnsafeCell<T> + kiraan pinjaman    + panic jika bertindih
Mutex<T>    =  UnsafeCell<T> + kunci + bendera poison
OnceCell<T> =  UnsafeCell<Option<T>>              + "sekali sahaja"
```

Peraturan itu mengambil ruang:

```rust
use std::cell::{Cell, OnceCell, RefCell};
use std::mem::size_of;
use std::sync::{Mutex, RwLock};

fn main() {
    println!("u64 {}, Cell {}", size_of::<u64>(), size_of::<Cell<u64>>());
    println!("RefCell {}, OnceCell {}", size_of::<RefCell<u64>>(), size_of::<OnceCell<u64>>());
    println!("Mutex {}, RwLock {}", size_of::<Mutex<u64>>(), size_of::<RwLock<u64>>());
}
```

```text
u64 8, Cell 8
RefCell 16, OnceCell 16
Mutex 16, RwLock 24
```

Saiz `Mutex` dan `RwLock` bergantung pada sistem operasi. `Cell` tidak menambah apa-apa, dan `RefCell` menambah satu kiraan yang dinaikkan dan diturunkan pada setiap pinjaman.

**Selepas panic.** `Mutex` menandakan dirinya *poisoned* jika thread panic semasa memegangnya. `RefCell` tidak. Jika satu panic ditangkap di tengah-tengah `borrow_mut()`, pinjaman itu dipulangkan, dan data yang separuh berubah kelihatan seperti biasa.

---
# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Mengubah Melalui `&self`

```rust,compile_fail,E0594
struct Kaunter {
    n: u32,
}

impl Kaunter {
    fn tambah(&self) {
        self.n += 1;
    }
}

fn main() {
    let k = Kaunter { n: 0 };
    k.tambah();
    println!("{}", k.n);
}
```

```text
error[E0594]: cannot assign to `self.n`, which is behind a `&` reference
7 |         self.n += 1;
  |         ^^^^^^^^^^^ `self` is a `&` reference, so it cannot be written to
help: consider changing this to be a mutable reference
6 |     fn tambah(&mut self) {
  |                +++
```

**Kenapa:** `&self` berjanji tidak mengubah medan biasa. **Betulkan:** ikut cadangan itu, `&mut self`. Hanya jika tidak boleh (trait menetapkan `&self`, atau nilai itu dikongsi), jadikan `n: Cell<u32>`.

## Ralat 2: `get` pada `Cell<String>`

```rust,compile_fail,E0599
use std::cell::Cell;

fn main() {
    let nama = Cell::new(String::from("Ali"));
    println!("{}", nama.get());
}
```

```text
error[E0599]: the method `get` exists for struct `Cell<String>`, but its trait bounds were not satisfied
5 |     println!("{}", nama.get());
  |                         ^^^
  = note: the following trait bounds were not satisfied:
          `String: Copy`
```

**Kenapa:** `get` menyalin, dan `String` bukan `Copy`. **Betulkan:** `RefCell<String>` jika anda mahu membacanya; `take()` atau `replace()` jika anda mahu mengeluarkannya.

## Ralat 3: Memulangkan `&` daripada `borrow()`

```rust,compile_fail,E0515
use std::cell::RefCell;

struct Kedai {
    nama: RefCell<String>,
}

impl Kedai {
    fn nama(&self) -> &str {
        &self.nama.borrow()
    }
}

fn main() {
    let k = Kedai { nama: RefCell::new("Ali".into()) };
    println!("{}", k.nama());
}
```

```text
error[E0515]: cannot return reference to temporary value
9 |         &self.nama.borrow()
  |         ^------------------
  |         ||
  |         |temporary value created here
  |         returns a reference to data owned by the current function
```

**Kenapa:** `&str` itu hanya sah selagi guard `Ref` hidup, dan guard itu di-drop di hujung fungsi. **Betulkan:** `fn nama(&self) -> String` dengan `.borrow().clone()`, atau pulangkan guard itu sendiri: [Bab 3](#pinjaman-yang-dipulangkan).

## Ralat 4: `Cell` dalam `static`

```rust,compile_fail,E0277
use std::cell::Cell;

static KIRA: Cell<u32> = Cell::new(0);

fn main() {
    KIRA.set(KIRA.get() + 1);
    println!("{}", KIRA.get());
}
```

```text
error[E0277]: `Cell<u32>` cannot be shared between threads safely
3 | static KIRA: Cell<u32> = Cell::new(0);
  |              ^^^^^^^^^ `Cell<u32>` cannot be shared between threads safely
  = help: the trait `Sync` is not implemented for `Cell<u32>`
  = note: if you want to do aliasing and mutation between multiple threads, use `std::sync::RwLock` or `std::sync::atomic::AtomicU32` instead
```

**Kenapa:** `static` boleh dicapai oleh semua thread, walaupun program anda hanya ada satu. **Betulkan:** `AtomicU32` untuk nombor, `Mutex` untuk yang lain, atau `thread_local!` jika setiap thread patut ada nilainya sendiri. Ralat yang sama muncul apabila `RefCell` **dikongsi** antara thread (contohnya `Arc<RefCell<T>>`), atau apabila `Rc` dihantar kepada `thread::spawn`.

## Ralat 5: `static` yang Memerlukan Heap

```rust,compile_fail,E0015
static NAMA: String = String::from("Kedai");

fn main() {
    println!("{NAMA}");
}
```

```text
error[E0015]: cannot call non-const associated function `<String as From<&str>>::from` in statics
1 | static NAMA: String = String::from("Kedai");
  |                       ^^^^^^^^^^^^^^^^^^^^^
  = note: calls in statics are limited to constant functions, tuple structs and tuple variants
  = note: consider wrapping this expression in `std::sync::LazyLock::new(|| ...)`
```

**Kenapa:** nilai `static` dikira semasa compile, dan `String::from` memerlukan heap semasa runtime. **Betulkan:** ikut nota itu: `static NAMA: LazyLock<String> = LazyLock::new(|| String::from("Kedai"));`. Bagi teks yang tetap, `&str` lebih mudah.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`let _ = c.borrow_mut();`? | Dipulangkan serta-merta. `let _g = …` menyimpannya sehingga hujung skop: [Drop & Lifecycle](drop_lifecycle.md#_-vs-_nama--perbezaan-kritikal). |
| …`const K: Cell<u32>` diubah dengan `K.set(5)`? | Compile, dan `K.get()` masih 0. Setiap sebutan `K` ialah `Cell` yang baharu. Guna `static` dengan atomic. |
| …`std::mem::forget` pada guard `RefMut`? | `RefCell` itu dianggap dipinjam selama-lamanya. Setiap `borrow` selepas itu panic. |
| …resipi `OnceCell` memanggil `get_or_init` yang sama? | Panic: `reentrant init`. Bagi `OnceLock`, program tergantung (hang) semasa saya mengujinya. |
| …`v[0]` dalam `RefCell` ditukar dengan `v[1]`? | `c.borrow_mut().swap(0, 1)`. Satu pinjaman, satu method. |
| …saya guna `RefCell` dalam `State` axum? | Tidak compile: handler memerlukan keadaan yang `Sync`. Guna `Mutex`, `RwLock` atau pool: [Axum](axum_guide.md). |

---

# 🏗️ Makmal: Kaunter Kedai

Satu kaunter jualan: harga dan cukai datang daripada pembekal yang perlahan, skrin dan log mendengar acara, dan stok dipindahkan antara rak. Semuanya melalui `&self`, dalam satu thread.

Ada lima bug. Tiga menjatuhkan program. Dua lagi hanya memberi nombor yang salah: `cargo run` tidak menunjukkannya sehingga tiga yang pertama dibaiki, tetapi `cargo test` menunjukkannya sekarang.

## Kod Permulaan

`cargo new kaunter`, kemudian ganti `src/main.rs`:

```rust
use std::cell::{Cell, OnceCell, RefCell};
use std::collections::{BTreeMap, HashMap};
use std::rc::Rc;

type Rak = Rc<RefCell<BTreeMap<String, u32>>>;
type Pembekal = Box<dyn Fn(&str) -> Option<u32>>;
type Pendengar = Rc<dyn Fn(&Kaunter, &str)>;

struct Kaunter {
    pembekal: Pembekal,   // perlahan, dan kadang-kadang gagal
    panggilan: Cell<u32>, // berapa kali pembekal ditanya
    harga: RefCell<HashMap<String, u32>>,
    cukai: OnceCell<u32>,
    pendengar: RefCell<Vec<Pendengar>>,
}

impl Kaunter {
    fn baharu(pembekal: impl Fn(&str) -> Option<u32> + 'static) -> Self {
        Kaunter {
            pembekal: Box::new(pembekal),
            panggilan: Cell::new(0),
            harga: RefCell::default(),
            cukai: OnceCell::new(),
            pendengar: RefCell::default(),
        }
    }

    /// Tanya pembekal, dan kira panggilan itu.
    fn tanya(&self, kod: &str) -> Option<u32> {
        let kira = self.panggilan.clone();
        kira.set(kira.get() + 1);
        (self.pembekal)(kod)
    }

    /// Harga daripada cache. Jika tiada, tanya pembekal dan simpan jawapannya.
    fn harga(&self, kod: &str) -> Option<u32> {
        match self.harga.borrow().get(kod).copied() {
            Some(sen) => Some(sen),
            None => {
                let sen = self.tanya(kod)?;
                self.harga.borrow_mut().insert(kod.to_string(), sen);
                Some(sen)
            }
        }
    }

    /// Peratus cukai, ditanya sekali sahaja. Pembekal gagal → None, dan cuba lagi lain kali.
    fn cukai(&self) -> Option<u32> {
        let peratus = self.cukai.get_or_init(|| self.tanya("CUKAI").unwrap_or(0));
        Some(*peratus)
    }

    fn langgan(&self, pendengar: Pendengar) {
        self.pendengar.borrow_mut().push(pendengar);
    }

    /// Beritahu semua pendengar. Pendengar boleh melanggan yang lain; yang baharu itu
    /// mula menerima daripada acara seterusnya.
    fn terbit(&self, acara: &str) {
        for pendengar in self.pendengar.borrow().iter() {
            pendengar(self, acara);
        }
    }
}

/// Pindahkan stok. Jika Err, tiada rak yang berubah. Rak yang sama: jumlahnya kekal.
fn pindah(dari: &Rak, ke: &Rak, kod: &str, n: u32) -> Result<(), String> {
    let mut dari = dari.borrow_mut();
    let mut ke = ke.borrow_mut();
    let ada = dari.get_mut(kod).ok_or_else(|| format!("{kod} tiada"))?;
    *ada = ada.checked_sub(n).ok_or_else(|| format!("{kod} tinggal {ada}"))?;
    *ke.entry(kod.to_string()).or_default() += n;
    Ok(())
}

fn main() {
    let cubaan = Cell::new(0);
    let kaunter = Kaunter::baharu(move |kod| match kod {
        "KOPI" => Some(1250),
        "CUKAI" => {
            cubaan.set(cubaan.get() + 1);
            if cubaan.get() == 1 { None } else { Some(6) } // cubaan pertama gagal
        }
        _ => None,
    });

    println!("harga: {:?} {:?}", kaunter.harga("KOPI"), kaunter.harga("KOPI"));

    kaunter.langgan(Rc::new(|kaunter, acara| {
        println!("log: {acara}");
        if acara == "buka" {
            kaunter.langgan(Rc::new(|_, acara| println!("skrin: {acara}")));
        }
    }));
    kaunter.terbit("buka");
    kaunter.terbit("jual");

    let depan: Rak = Rc::new(RefCell::new(BTreeMap::from([("KOPI".to_string(), 10)])));
    let stor: Rak = Rak::default();
    println!("pindah: {:?}", pindah(&depan, &stor, "KOPI", 4));
    println!("rak sama: {:?}", pindah(&depan, &Rc::clone(&depan), "KOPI", 2));
    println!("depan {:?}, stor {:?}", depan.borrow(), stor.borrow());

    println!("cukai: {:?} {:?}", kaunter.cukai(), kaunter.cukai());
    println!("panggilan: {}", kaunter.panggilan.get());
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rak(n: u32) -> Rak {
        Rc::new(RefCell::new(BTreeMap::from([("KOPI".to_string(), n)])))
    }

    #[test]
    fn harga_dalam_cache() {
        let k = Kaunter::baharu(|_| panic!("pembekal tidak perlu ditanya"));
        k.harga.borrow_mut().insert("KOPI".into(), 1250);
        assert_eq!((k.harga("KOPI"), k.harga("KOPI")), (Some(1250), Some(1250)));
    }

    #[test]
    fn pindah_antara_dua_rak() {
        let (a, b) = (rak(10), Rak::default());
        assert_eq!(pindah(&a, &b, "KOPI", 4), Ok(()));
        assert!(pindah(&a, &b, "KOPI", 7).is_err());
        assert!(pindah(&a, &b, "TEH", 1).is_err());
        assert_eq!((&*a.borrow(), &*b.borrow()), (&*rak(6).borrow(), &*rak(4).borrow()));
    }

    #[test]
    fn semua_pendengar_diberitahu() {
        let k = Kaunter::baharu(|_| None);
        let dengar = Rc::new(Cell::new(0));
        for _ in 0..3 {
            let d = Rc::clone(&dengar);
            k.langgan(Rc::new(move |_, _| d.set(d.get() + 1)));
        }
        k.terbit("jual");
        k.terbit("jual");
        assert_eq!(dengar.get(), 6);
    }

    #[test]
    fn harga_yang_belum_ada_dalam_cache() {
        let kali = Rc::new(Cell::new(0));
        let kira = Rc::clone(&kali);
        let k = Kaunter::baharu(move |kod| {
            kira.set(kira.get() + 1);
            (kod == "KOPI").then_some(1250)
        });
        assert_eq!((k.harga("KOPI"), k.harga("KOPI")), (Some(1250), Some(1250)));
        assert_eq!(kali.get(), 1, "harga kedua sepatutnya daripada cache");
        assert_eq!(k.harga("TEH"), None);
    }

    #[test]
    fn panggilan_dikira() {
        let k = Kaunter::baharu(|_| None);
        k.tanya("KOPI");
        k.tanya("TEH");
        assert_eq!(k.panggilan.get(), 2);
    }

    #[test]
    fn cukai_gagal_tidak_diingati() {
        let kali = Rc::new(Cell::new(0));
        let kira = Rc::clone(&kali);
        let k = Kaunter::baharu(move |_| {
            kira.set(kira.get() + 1);
            if kira.get() == 1 { None } else { Some(6) }
        });
        assert_eq!((k.cukai(), k.cukai(), k.cukai()), (None, Some(6), Some(6)));
        assert_eq!(kali.get(), 2, "cukai yang berjaya ditanya sekali sahaja");
    }

    #[test]
    fn melanggan_semasa_acara() {
        let k = Kaunter::baharu(|_| None);
        let log = Rc::new(RefCell::new(Vec::new()));
        let l = Rc::clone(&log);
        k.langgan(Rc::new(move |k, acara| {
            l.borrow_mut().push(format!("lama {acara}"));
            if acara == "buka" {
                let l = Rc::clone(&l);
                k.langgan(Rc::new(move |_, acara| l.borrow_mut().push(format!("baharu {acara}"))));
            }
        }));
        k.terbit("buka");
        k.terbit("jual");
        assert_eq!(*log.borrow(), ["lama buka", "lama jual", "baharu jual"]);
    }

    #[test]
    fn pindah_ke_rak_yang_sama() {
        let a = rak(10);
        assert_eq!(pindah(&a, &Rc::clone(&a), "KOPI", 4), Ok(()));
        assert!(pindah(&a, &a, "KOPI", 11).is_err());
        assert_eq!(*a.borrow(), *rak(10).borrow());
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal. `cargo run`:

```text
thread 'main' (…) panicked at src\main.rs:41:28:
RefCell already borrowed
```

## Tugasan

Jenis medan dan tanda tangan fungsi tidak berubah. `try_borrow` tidak diperlukan.

1. **`harga`**: bug daripada senario. Kemudian `cargo run` semula:

   ```text
   harga: Some(1250) Some(1250)
   log: buka

   thread 'main' (…) panicked at src\main.rs:53:24:
   RefCell already borrowed
   ```

2. **`terbit`**: log mahu menambah skrin semasa acara sedang diterbitkan. Jalankan lagi:

   ```text
   harga: Some(1250) Some(1250)
   log: buka
   log: jual
   skrin: jual
   pindah: Ok(())

   thread 'main' (…) panicked at src\main.rs:69:21:
   RefCell already borrowed
   ```

3. **`pindah`**: `dari` dan `ke` mungkin rak yang sama. Jalankan lagi:

   ```text
   harga: Some(1250) Some(1250)
   log: buka
   log: jual
   skrin: jual
   pindah: Ok(())
   rak sama: Ok(())
   depan {"KOPI": 6}, stor {"KOPI": 4}
   cukai: Some(0) Some(0)
   panggilan: 0
   ```

   Tiada panic. Tetapi baca dua baris terakhir: cukai 0%, dan "0 panggilan", walaupun harga KOPI jelas datang daripada pembekal.

4. **`cukai`**: kegagalan pertama tidak boleh menjadi jawapan selamanya.
5. **`tanya`**: siapa yang sebenarnya ditambah satu?

**Output yang dijangka:**

```text
harga: Some(1250) Some(1250)
log: buka
log: jual
skrin: jual
pindah: Ok(())
rak sama: Ok(())
depan {"KOPI": 6}, stor {"KOPI": 4}
cukai: None Some(6)
panggilan: 3
```

Tiga panggilan: KOPI sekali, dan CUKAI dua kali (gagal, kemudian berjaya).

<details>
<summary>💡 Petunjuk 1 — harga</summary>

Pinjaman dalam kepala `match` hidup sehingga `}`. Ikat hasil `.copied()` kepada satu `let` dahulu.
</details>

<details>
<summary>💡 Petunjuk 2 — terbit</summary>

Pendengar ialah `Rc<dyn Fn…>`. Menyalin `Vec<Rc<…>>` hanya menaikkan kiraan rujukan. Salin, tamatkan pinjaman, kemudian panggil.
</details>

<details>
<summary>💡 Petunjuk 3 — pindah</summary>

Kenapa meminjam kedua-duanya serentak? Selesaikan `dari` dalam satu blok `{ }`, dan pinjam `ke` selepas `}`.
</details>

<details>
<summary>💡 Petunjuk 4 — cukai</summary>

[Bab 7](#kegagalan-yang-diingati-selamanya): `get`, kemudian `?`, kemudian `get_or_init`.
</details>

<details>
<summary>💡 Petunjuk 5 — tanya</summary>

[Brain Teaser #1](#-brain-teaser-1).
</details>

<details>
<summary>✅ Penyelesaian</summary>

Lima fungsi yang berubah. `pindah` berada di luar `impl`:

```rust,ignore
impl Kaunter {
    /// Tanya pembekal, dan kira panggilan itu.
    fn tanya(&self, kod: &str) -> Option<u32> {
        self.panggilan.set(self.panggilan.get() + 1);
        (self.pembekal)(kod)
    }

    /// Harga daripada cache. Jika tiada, tanya pembekal dan simpan jawapannya.
    fn harga(&self, kod: &str) -> Option<u32> {
        let ada = self.harga.borrow().get(kod).copied(); // pinjaman tamat di `;`
        if ada.is_some() {
            return ada;
        }
        let sen = self.tanya(kod)?;
        self.harga.borrow_mut().insert(kod.to_string(), sen);
        Some(sen)
    }

    /// Peratus cukai, ditanya sekali sahaja. Pembekal gagal → None, dan cuba lagi lain kali.
    fn cukai(&self) -> Option<u32> {
        if let Some(peratus) = self.cukai.get() {
            return Some(*peratus);
        }
        let peratus = self.tanya("CUKAI")?; // gagal: OnceCell kekal kosong
        Some(*self.cukai.get_or_init(|| peratus))
    }

    /// Beritahu semua pendengar. Pendengar boleh melanggan yang lain; yang baharu itu
    /// mula menerima daripada acara seterusnya.
    fn terbit(&self, acara: &str) {
        let senarai = self.pendengar.borrow().clone(); // salin Rc, bukan closure
        for pendengar in &senarai {
            pendengar(self, acara);
        }
    }
}

/// Pindahkan stok. Jika Err, tiada rak yang berubah. Rak yang sama: jumlahnya kekal.
fn pindah(dari: &Rak, ke: &Rak, kod: &str, n: u32) -> Result<(), String> {
    {
        let mut dari = dari.borrow_mut();
        let ada = dari.get_mut(kod).ok_or_else(|| format!("{kod} tiada"))?;
        *ada = ada.checked_sub(n).ok_or_else(|| format!("{kod} tinggal {ada}"))?;
    } // `dari` dipulangkan sebelum `ke` dipinjam
    *ke.borrow_mut().entry(kod.to_string()).or_default() += n;
    Ok(())
}
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **`harga` memanggil `tanya` tanpa memegang apa-apa pinjaman.** `tanya` menjalankan closure pembekal, iaitu kod orang lain. Hari ini ia tidak menyentuh cache. Esok mungkin ya.
- **`terbit` tidak menggunakan `take()`.** Mengeluarkan senarai, memanggil semua, dan meletakkannya semula juga tidak panic. Tetapi pendengar yang melanggan semasa itu ditulis ganti, dan hilang. Ujian `melanggan_semasa_acara` menangkapnya.
- **`pindah` tidak memerlukan `Rc::ptr_eq`.** Tolak dahulu, kemudian tambah: jumlah pada rak yang sama kekal, dan stok yang tidak cukup masih ditolak. Pulang awal dengan `Ok` apabila raknya sama akan melangkau semakan itu.
- **Pendengar menerima `&Kaunter` sebagai parameter.** Jika closure itu menyimpan `Rc<Kaunter>`, kaunter memiliki pendengar, dan pendengar memiliki kaunter. Kitaran itu tidak pernah dibebaskan.
- **`OnceCell` untuk cukai, `RefCell` untuk harga.** Cukai ialah satu nilai yang tidak berubah. Harga ialah peta yang terus bertambah.
</details>

## 🏆 Cabaran

1. Tambah had 100 item kepada cache harga. Apabila penuh, buang satu. Pastikan **mengemas kini** harga yang sudah ada tidak membuang item lain.
2. Benarkan pendengar berhenti melanggan, juga semasa acara. Adakah pendengar yang baru dibuang masih menerima acara yang sedang berjalan? Tulis keputusan anda dalam komen, dan satu ujian.
3. Pembekal kini memanggil `kaunter.harga("KOPI")` untuk mengira harga set. Apa yang berlaku jika set itu merujuk dirinya sendiri?
4. Jadikan `Kaunter` boleh dikongsi antara thread. Jenis mana yang bertukar, dan apa pula yang compiler minta daripada `Pembekal` dan `Pendengar`?
5. Selepas cabaran 4, dua thread meminta harga KOPI serentak. Berapa kali pembekal ditanya? Bagaimana menjadikannya sekali, tanpa memegang kunci semasa menunggu pembekal?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Dalam `harga`, ganti baris `insert` dengan `self.simpan(kod, sen);`, kemudian:

```rust,ignore
const HAD: usize = 100;
```

```rust,ignore
    fn simpan(&self, kod: &str, sen: u32) {
        let mut harga = self.harga.borrow_mut();
        if harga.len() >= HAD && !harga.contains_key(kod) {
            let mangsa = harga.keys().next().cloned(); // sesiapa sahaja
            if let Some(mangsa) = mangsa {
                harga.remove(&mangsa);
            }
        }
        harga.insert(kod.to_string(), sen);
    }
```

```rust,ignore
    #[test]
    fn cache_ada_had() {
        let k = Kaunter::baharu(|_| Some(1));
        for i in 0..HAD {
            k.harga(&format!("P{i}"));
        }
        k.simpan("P0", 2); // kemas kini: tiada yang dibuang
        assert_eq!((k.harga.borrow().len(), k.harga("P0")), (HAD, Some(2)));
        k.harga("BAHARU");
        assert_eq!(k.harga.borrow().len(), HAD);
        assert!(k.harga.borrow().contains_key("BAHARU"));
    }
```

- Tanpa `contains_key`, mengemas kini satu harga dalam cache yang penuh membuang harga lain, dan cache mengecil tanpa sebab.
- `.cloned()` perlu: `mangsa` tidak boleh meminjam daripada peta yang akan diubah.
- `HashMap` tiada susunan, jadi yang dibuang ialah **mana-mana** satu. Itu cukup untuk menghadkan memori. Untuk membuang yang paling lama tidak digunakan, anda perlu merekodkan setiap bacaan juga.

</details>

<details><summary>Jawapan 2</summary>

Setiap pendengar mendapat nombor, dan `langgan` memulangkannya. Dalam `Kaunter`, `pendengar` menjadi `RefCell<Vec<(u32, Pendengar)>>`, dan tambah `id_akhir: Cell<u32>`:

```rust,ignore
    fn langgan(&self, pendengar: Pendengar) -> u32 {
        let id = self.id_akhir.get() + 1;
        self.id_akhir.set(id);
        self.pendengar.borrow_mut().push((id, pendengar));
        id
    }

    fn berhenti(&self, id: u32) {
        self.pendengar.borrow_mut().retain(|(i, _)| *i != id);
    }

    /// Beritahu semua pendengar. Yang melanggan semasa acara mula menerima daripada acara
    /// seterusnya. Yang dibuang semasa acara berhenti SERTA-MERTA, termasuk acara ini.
    fn terbit(&self, acara: &str) {
        let senarai = self.pendengar.borrow().clone();
        for (id, pendengar) in &senarai {
            let masih = self.pendengar.borrow().iter().any(|(i, _)| i == id);
            if masih {
                pendengar(self, acara);
            }
        }
    }
```

```rust,ignore
    #[test]
    fn berhenti_semasa_acara() {
        let k = Kaunter::baharu(|_| None);
        let log = Rc::new(RefCell::new(Vec::new()));
        let id_skrin = Rc::new(Cell::new(0));

        let (l, id) = (Rc::clone(&log), Rc::clone(&id_skrin));
        k.langgan(Rc::new(move |k, _| {
            l.borrow_mut().push("log");
            k.berhenti(id.get());
        }));
        let l = Rc::clone(&log);
        id_skrin.set(k.langgan(Rc::new(move |_, _| l.borrow_mut().push("skrin"))));

        k.terbit("tutup");
        assert_eq!(*log.borrow(), ["log"]);
    }
```

Keputusan kami: tidak, ia tidak lagi menerima. Orang yang memanggil `berhenti` biasanya sedang menutup sesuatu, dan panggilan selepas itu akan menyentuh benda yang sudah ditutup. Salinan `senarai` tidak tahu siapa yang sudah dibuang, jadi `terbit` bertanya semula sebelum setiap panggilan. Tanpa semakan `masih`, ujian ini mendapat `["log", "skrin"]`.

</details>

<details><summary>Jawapan 3</summary>

Pembekal perlu menerima kaunter itu, sama seperti pendengar:

```rust,ignore
type Pembekal = Box<dyn Fn(&Kaunter, &str) -> Option<u32>>;
```

Tukar tanda tangan `baharu` juga, dan panggil `(self.pembekal)(self, kod)` dalam `tanya`. Setiap closure pembekal dalam `main` dan ujian kini menerima dua parameter, contohnya `|_, kod|`. Set biasa terus berfungsi, kerana `harga` tidak memegang apa-apa pinjaman semasa memanggil pembekal:

```rust,ignore
    let kaunter = Kaunter::baharu(|kaunter, kod| match kod {
        "KOPI" => Some(1250),
        "SET" => Some(kaunter.harga("KOPI")? + 300),
        "GELUNG" => kaunter.harga("GELUNG"),
        _ => None,
    });
```

`harga("GELUNG")` memanggil pembekal, yang memanggil `harga("GELUNG")`, dan seterusnya sehingga stack habis:

```text
thread 'main' (…) has overflowed its stack
```

Ini bukan panic. Proses dimatikan terus: tiada `Drop`, dan `catch_unwind` tidak menangkapnya. `RefCell` juga tidak membantu, kerana setiap pinjaman sudah tamat. Catat apa yang sedang ditanya, dalam medan baharu `sedang: RefCell<HashSet<String>>`:

```rust,ignore
    fn harga(&self, kod: &str) -> Option<u32> {
        let ada = self.harga.borrow().get(kod).copied();
        if ada.is_some() {
            return ada;
        }
        if !self.sedang.borrow_mut().insert(kod.to_string()) {
            return None; // kod ini sedang ditanya: bulatan
        }
        let sen = self.tanya(kod); // belum `?`: `sedang` mesti dikemas dahulu
        self.sedang.borrow_mut().remove(kod);
        let sen = sen?;
        self.harga.borrow_mut().insert(kod.to_string(), sen);
        Some(sen)
    }
```

Bulatan yang panjang (A → B → A) turut ditangkap. `None` di sini bermaksud "tiada harga" dan juga "data anda berbulat". Dalam program sebenar, pulangkan `Result` supaya kedua-duanya boleh dibezakan.

</details>

<details><summary>Jawapan 4</summary>

| Dahulu | Sekarang |
|---|---|
| `panggilan: Cell<u32>` | `AtomicU32`, dan `fetch_add(1, Relaxed)` dalam `tanya` |
| `harga`, `pendengar`: `RefCell<…>` | `Mutex<…>`, dan `.lock().unwrap()` |
| `cukai: OnceCell<u32>` | `OnceLock<u32>` |
| `Rc<dyn Fn(…)>` | `Arc<dyn Fn(…) + Send + Sync>` |
| `Box<dyn Fn(…)>` | `Box<dyn Fn(…) + Send + Sync>` |

```rust,ignore
type Pembekal = Box<dyn Fn(&str) -> Option<u32> + Send + Sync>;
type Pendengar = Arc<dyn Fn(&Kaunter, &str) + Send + Sync>;
```

`dyn Fn` menyembunyikan apa yang ditangkap oleh closure, jadi compiler menganggapnya tidak selamat sehingga anda menulis sebaliknya. `Sync` kerana beberapa thread memanggil closure yang sama melalui `&self`. `Send` kerana thread terakhir yang memegang kaunter itu akan membuangnya.

Syarat itu kini jatuh kepada **pemanggil**. `baharu` menerima `impl Fn(&str) -> Option<u32> + Send + Sync + 'static`, dan `cubaan` dalam `main` ditolak:

```text
error[E0277]: `Cell<i32>` cannot be shared between threads safely
…
    = note: if you want to do aliasing and mutation between multiple threads, use `std::sync::RwLock` or `std::sync::atomic::AtomicI32` instead
```

Tukar ia kepada `AtomicU32`, begitu juga `Rc` dan `Cell` dalam ujian. `Rak` boleh kekal `Rc`: ia bukan sebahagian daripada `Kaunter`.

Bentuk kod tidak berubah, dan itu bukan kebetulan. `harga` versi permulaan, dengan pinjaman dalam kepala `match`, akan [tergantung](#bug-yang-sama-tanpa-panic) selepas `RefCell` menjadi `Mutex`.

</details>

<details><summary>Jawapan 5</summary>

Boleh jadi **dua** kali. Kedua-dua thread melihat cache kosong sebelum mana-mana satu sempat mengisinya. Dengan pembekal yang mengambil 50 ms, kami mendapat 2 setiap kali. Jawapannya masih betul, cuma pembekal bekerja dua kali.

Beri setiap kod kuncinya sendiri:

```rust,ignore
    harga: Mutex<HashMap<String, Arc<Mutex<Option<u32>>>>>,
```

```rust,ignore
    fn harga(&self, kod: &str) -> Option<u32> {
        let slot = Arc::clone(self.harga.lock().unwrap().entry(kod.to_string()).or_default());
        // kunci peta sudah dilepaskan: kod lain tidak perlu menunggu
        let mut sen = slot.lock().unwrap();
        if sen.is_none() {
            *sen = self.tanya(kod); // gagal: kekal None, dan yang seterusnya mencuba lagi
        }
        *sen
    }
```

```rust,ignore
    #[test]
    fn dua_thread_satu_panggilan() {
        let k = Kaunter::baharu(|_| {
            std::thread::sleep(std::time::Duration::from_millis(50));
            Some(1250)
        });
        std::thread::scope(|s| {
            for _ in 0..2 {
                s.spawn(|| assert_eq!(k.harga("KOPI"), Some(1250)));
            }
        });
        assert_eq!(k.panggilan.load(Relaxed), 1);
    }
```

Dalam ujian `harga_dalam_cache`, nilai yang dimasukkan terus ke dalam cache menjadi `Arc::new(Mutex::new(Some(1250)))`.

Kunci **peta** tidak dipegang semasa menunggu. Kunci **KOPI** masih dipegang, dan memang itu tujuannya: thread kedua mesti menunggu sesuatu. Yang meminta TEH tidak terjejas.

Harganya: gabungkan ini dengan cabaran 3, dan set yang merujuk dirinya akan mengunci slotnya dua kali dan tergantung, bukannya memulangkan `None`. Setiap kod yang tidak dikenali juga meninggalkan satu slot kosong, jadi had dalam cabaran 1 menjadi lebih penting.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `fn simpan(&self, rekod: Rekod)` dalam trait daripada library lain. Untuk ujian, anda mahu versi palsu yang mengingati semua rekod, dalam satu thread. Medan yang mana?

- A) `Vec<Rekod>`  B) `Cell<Vec<Rekod>>`  C) `RefCell<Vec<Rekod>>`  D) `OnceCell<Vec<Rekod>>`

<details><summary>Jawapan</summary>

**C.** Trait menetapkan `&self`, jadi A tidak boleh diubah. B boleh dipaksa dengan `take` dan `set`, tetapi janggal. D hanya boleh diisi sekali. Jika trait itu memerlukan `Sync`, guna `Mutex<Vec<Rekod>>`.
</details>

**2. Ramal output.**

```rust
use std::cell::RefCell;

fn main() {
    let v = RefCell::new(vec![1, 2]);
    let n = v.borrow().len();
    v.borrow_mut().push(n);
    let baca = v.borrow();
    println!("{:?} {}", baca, v.try_borrow_mut().is_err());
    drop(baca);
    println!("{}", v.try_borrow_mut().is_err());
}
```

<details><summary>Jawapan</summary>

`[1, 2, 2] true`, kemudian `false`. Pinjaman dalam `let n = …;` tamat di `;`. `baca` pula hidup sehingga `drop`.
</details>

**3. Cari bug.** `if stok.lock().unwrap().contains(&id) { stok.lock().unwrap().remove(&id); hantar(id); }`, dipanggil daripada banyak thread. `stok` ialah `Mutex<HashSet<u32>>`.

<details><summary>Jawapan</summary>

Ia tidak tergantung, kerana guard dalam syarat `if` biasa dilepaskan sebelum `{`. Tetapi dua thread boleh lulus `contains` sebelum mana-mana satu memanggil `remove`, dan barang dihantar dua kali. `remove` sudah memulangkan `bool`: `let ada = stok.lock().unwrap().remove(&id); if ada { hantar(id); }`.
</details>

**4. Betulkan.** `static KUNCI: LazyLock<String> = LazyLock::new(|| std::env::var("API_KEY").unwrap());`

<details><summary>Jawapan</summary>

`API_KEY` yang tiada hanya diketahui pada akses pertama, dan selepas itu setiap akses panic. Baca dalam `main`, pulangkan ralat yang jelas jika tiada, dan hantar nilainya kepada yang memerlukan.
</details>

**5. Terangkan.** Kenapa `OnceCell::get_or_init` boleh memulangkan `&T`, sedangkan `Cell` tidak pernah memberi `&T`?

<details><summary>Jawapan</summary>

`&T` hanya selamat jika nilainya tidak berubah selagi rujukan itu hidup. `Cell::set` boleh mengganti nilai pada bila-bila masa. `OnceCell` yang sudah diisi tidak boleh diganti melalui `&`; `take` memerlukan `&mut self`, dan compiler memastikan tiada `&T` yang masih hidup ketika itu.
</details>

**6. Senario.** Rakan anda menghadapi `E0502` dalam fungsi panjang, membalut medan itu dengan `RefCell`, dan compiler diam. Seminggu kemudian, `RefCell already borrowed` muncul dalam log. Apa yang anda katakan?

<details><summary>Jawapan</summary>

`E0502` itu betul: ada bacaan dan perubahan yang bertindih. `RefCell` tidak membuang pertindihan itu. Cari pinjaman yang pertama, salin keluar apa yang diperlukan, dan tamatkan. Selepas itu, `RefCell` mungkin tidak diperlukan langsung.
</details>

---

# 📌 Intipati

- Peraturan pinjaman tidak hilang. Ia berpindah: compile → panic → menunggu.
- `Cell` untuk salin dan ganti. `RefCell` untuk meminjam ke dalam. `Mutex` apabila ada thread lain.
- Guard hidup sehingga di-drop. Dalam `match`, `while let` dan `for`, itu bermaksud sehingga `}`.
- **Salin keluar, tamatkan pinjaman, baru panggil kod lain.**
- Dengan `Mutex`, semak dan ubah di bawah guard yang **sama**.
- `get_or_init` mengingati apa sahaja yang diberi, termasuk nilai lalai daripada kegagalan.
- Pilihan pertama masih `&mut`.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Drop & Lifecycle](drop_lifecycle.md) | **Seterusnya:** bila guard, fail dan sambungan dipulangkan |
| [Smart Pointers](smart_pointers.md) | `Rc`, `Arc`, dan `Weak` untuk memutuskan kitaran |
| [Multithreading](multithreading.md) | Poisoning, deadlock, `Condvar`, channel |
| [Atomic & Cache](atomic_cache.md) | Satu nombor, banyak thread, tanpa kunci |
| [Configuration Management](config_management.md) | Kenapa config wajib tidak patut malas |
| [Unsafe Rust](unsafe_rust.md) | Apa yang `UnsafeCell` minta daripada anda |

---

# 📋 Rujukan Pantas: Ubah Melalui `&`

| Keadaan | Tulis |
|---|---|
| kaunter, bendera, satu thread | `c.set(c.get() + 1)` |
| keluarkan nilai bukan `Copy` | `c.take()`, `c.replace(v)` |
| baca nilai dalam `RefCell` | `let n = r.borrow().len();` |
| ubah dalam satu baris | `r.borrow_mut().push(x);` |
| cache: ada atau tiada | `let ada = r.borrow().get(k).cloned();`, kemudian `match ada` |
| panggil callback | `let s = r.borrow().clone(); for f in &s { f(self) }` |
| pandangan ke dalam | `Ref::map(r.borrow(), \|x\| &x.medan)` |
| semak dan ubah, banyak thread | `let mut g = m.lock().unwrap(); if g.x { g.y = 1 }` |
| isi sekali, dari luar | `OnceLock::set(v)`, dan semak `Err` |
| kira sekali, pada akses pertama | `static X: LazyLock<T> = LazyLock::new(\|\| …);` |
| kira sekali, mungkin gagal | `get()` → `?` → `get_or_init` |

---

*Pagi Isnin berikutnya, cache itu kosong lagi. Pelanggan pertama menunggu dua saat, dan mendapat kopinya.* 🦀
