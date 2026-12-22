# 📦 Move vs Copy dalam Rust — Panduan Mendalam

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan apa yang berlaku pada stack dan heap ketika move, copy dan clone
> - tentukan jenis mana `Copy` dengan bertanya kepada compiler
> - putuskan bila jenis sendiri patut (dan tidak patut) `Copy`
> - atasi partial move dengan pinjaman, `mem::take` dan destructuring
> - baca E0382 dalam gelung, E0184, E0507 dan E0509
>
> ➡️ **Seterusnya:** [References & Lifetimes](references_lifetimes.md) · 🔗 **Berkaitan:** [Ownership](ownership.md), [Derive](derive_guide.md)
<!-- meta:end -->

> Bab ini **pendalaman** kepada [Ownership](ownership.md), rumah canonical bagi stack vs heap, tiga
> peraturan, move, Copy dan clone. Di sini: apa sebenarnya yang disalin, jenis mana yang `Copy` (dan yang
> mengejutkan), bila patut memberi `Copy` kepada jenis sendiri, dan cara keluar daripada partial move.
> `derive` secara umum ada dalam [Derive](derive_guide.md); bila `clone()` wajar dalam
> [Clone vs Alternatif](clone_vs_alternatives.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows 64-bit.

---

## 🎬 Senario: Pekerja Yang Hilang Tanpa Ralat

Rakan anda menulis sistem kehadiran. Tiga pekerja didaftarkan, tetapi laporan hanya memaparkan **dua**.
Tiada ralat compile, tiada panic. Kodnya:

```rust,ignore
let p1 = Pekerja { id: 1, nama: "Ali Ahmad".into(), /* … */ };
let p2 = p1.clone();          // "supaya p1 masih boleh diguna"

sistem.daftar_pekerja(p1);    // HashMap::insert(1, …)
sistem.daftar_pekerja(p2);    // HashMap::insert(1, …)  ← ID yang SAMA: menimpa p1
sistem.daftar_masuk(2, lokasi_siti); // ID 2 tidak wujud: tiada apa berlaku
```

`.clone()` ditambah untuk mendiamkan E0382. Compiler gembira, tetapi klon itu membawa ID yang sama,
dan `daftar_pekerja` membuang rekod lama secara senyap. (Ini contoh sebenar: versi lama bab ini
mengandungi pepijat tersebut.) Dalam makmal, anda bina semula sistem itu supaya **ownership sendiri**
yang mendedahkan masalah: pendaftaran yang ditolak memulangkan pekerja kepada pemanggil.

## 🤔 Fikir Dulu

1. `let b = a;` untuk `i32` dan untuk `String`: apa yang berbeza **pada runtime**?
2. Struct dengan dua medan `i32`, tanpa sebarang `derive`. Copy atau move?
3. `for mut k in arr { k.n += 1; }` compile. Adakah `arr` berubah?
4. Adakah closure `Copy`? Adakah `0..3` `Copy`?

<details>
<summary>💡 Petunjuk</summary>

1. Tiada apa-apa yang penting: lihat [Bab 4](#bab-4-apa-yang-berlaku-di-sebalik-tabir-).
2. Move. `Copy` mesti diminta: lihat [Bab 6](#bab-6-copy-trait--implement-sendiri-).
3. Lihat [Tiga Perangkap Copy](#tiga-perangkap-copy).
4. Closure: bergantung. `0..3`: tidak. Lihat [Bab 5](#bab-5-jenis-copy-vs-jenis-move-).
</details>

## 🗺️ Visual: Bait Yang Sama, Peraturan Yang Berbeza

```text
            let b = a;     (a: i32)                 let t = s;     (s: String)

 stack      a [ 42 ]   ──salin 4 bait──►  b [ 42 ]   s [ptr|len|cap] ──salin 24 bait──► t [ptr|len|cap]
                                                       ╎                                    │
 heap                                                  ╎ (tidak boleh diguna lagi)          ▼
                                                       └╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌►  "hello"
                                                                                       (tidak disentuh)
 compiler   a dan b sah                             HANYA t sah; hanya t akan di-drop
```

## 🧾 Analogi: Fotokopi dan Geran Kereta

Nombor telefon di atas kertas boleh **difotokopi**: dua kertas, dua-dua berguna, tiada masalah (`Copy`).
Geran kereta berbeza. Anda boleh menyalin tulisannya, tetapi hanya **seorang** boleh menjadi pemilik,
kerana pemilik bertanggungjawab melupuskan kereta itu. Bila geran bertukar tangan, kereta tidak
bergerak dari tempat letaknya (heap tidak disentuh); yang berubah hanya **siapa yang berhak** (move).
Mahu dua kereta? Beli sebuah lagi (`clone`).

---

## Masalah Yang Selalu Mengelirukan

```rust,compile_fail,E0382
// Ini berfungsi:
let x: i32 = 5;
let y = x;
println!("{} {}", x, y); // OK! x masih boleh digunakan

// Ini TIDAK berfungsi:
let s1 = String::from("hello");
let s2 = s1;
println!("{} {}", s1, s2); // E0382: s1 sudah dipindah
```

Jawapan ringkas: `i32` implement trait `Copy`, `String` tidak. Kenapa `String` **tidak boleh**
`Copy` ialah cerita `Drop` (Bab 4).

---

## Peta Pembelajaran

```text
Bab 1  → Ulang kaji: Stack vs Heap (+ latihan saiz memori)
Bab 2  → Ulang kaji: Copy
Bab 3  → Ulang kaji: Move
Bab 4  → Apa yang Berlaku di Sebalik Tabir
Bab 5  → Jenis yang Copy vs Jenis yang Move
Bab 6  → Copy Trait — Implement Sendiri (dan perangkapnya)
Bab 7  → Move dalam Fungsi, Return & Closure
Bab 8  → Move dalam Struct & Enum
Bab 9  → Partial Move
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Kaunter Kehadiran
```

---

# BAB 1: Ulang Kaji — Stack vs Heap 🧠

> Penerangan penuh: [Ownership › Stack vs Heap](ownership.md#stack-vs-heap--perbezaan-kritikal)
> dan [Visualisasi String dalam Memori](ownership.md#visualisasi-string-dalam-memori).

```text
String = 24 bait (ptr, len, cap pada 64-bit) + kandungan di heap.
i32    = 4 bait, tiada apa di heap.
```

Latihan di bawah menguji sama ada anda boleh mengira saiz memori sendiri.

## 🧠 Brain Teaser #1

Berapa banyak memori yang digunakan, dan di mana?

```rust
let a: i32 = 42;
let b: [i32; 3] = [1, 2, 3];
let c: &str = "hello";
let d: String = String::from("world");
let e: Vec<i32> = vec![10, 20, 30];
let f: Box<i32> = Box::new(99);
```

<details>
<summary>👀 Jawapan</summary>

```text
a: i32          → 4 bytes STACK sahaja
b: [i32; 3]     → 12 bytes STACK sahaja (3 × 4 bytes, saiz tetap)
c: &str "hello" → Stack: 16 bytes (ptr + len)
                  Readonly memory: "hello" (dalam binary, bukan heap!)
d: String       → Stack: 24 bytes (ptr + len + cap)
                  Heap:  5 bytes ("world" kandungan)
e: Vec<i32>     → Stack: 24 bytes (ptr + len + cap)
                  Heap:  12 bytes (3 × 4 bytes elemen)
f: Box<i32>     → Stack: 8 bytes (pointer)
                  Heap:  4 bytes (nilai 99)

Jumlah saiz nilai di stack: 4 + 12 + 16 + 24 + 24 + 8 = 88 bytes
Jumlah di heap:             5 + 12 + 4 = 21 bytes
Readonly:     "hello" (dalam binary segment)

Penting: &str tidak allocate heap! Ia hanya pointer ke
         data yang sudah ada (string literal dalam binary).
```
</details>

---

# BAB 2: Ulang Kaji — Copy 📋

> Penerangan penuh: [Ownership › Apa Itu Copy?](ownership.md#apa-itu-copy).

`Copy` ialah **trait**, bukan "data yang duduk di stack". Struct dengan satu `i32` duduk di stack, tetapi
tetap di-*move* selagi anda tidak menulis `#[derive(Clone, Copy)]`. Sesuatu jenis boleh menjadi `Copy`
hanya jika **semua medannya `Copy`** dan ia **tidak implement `Drop`**.

# BAB 3: Ulang Kaji — Move 🚚

> Penerangan penuh, rajah dan empat situasi move: [Ownership › Move](ownership.md#bab-3-move--pindah-ownership-).

`let s2 = s1;` untuk `String` menjadikan `s1` tidak sah. Kalau kedua-duanya sah, kedua-duanya akan
membebaskan heap yang sama (*double free*). Tiada apa yang "dipadam" pada runtime: compiler cuma
melarang anda menggunakan `s1`.

---

# BAB 4: Apa yang Berlaku di Sebalik Tabir 🔍

## Move bukan "Pindah Bytes"

Salah faham biasa: "move menyalin bait, kemudian memadam yang asal". Sebenarnya `Copy` dan move
melakukan kerja mesin yang **sama**: menyalin `size_of::<T>()` bait. Bezanya hanya pada peraturan compiler
selepas itu. Mari lihat alamatnya:

```rust
use std::mem::{needs_drop, size_of};

fn main() {
    let s1 = String::from("hello");
    let heap_asal = s1.as_ptr(); // alamat kandungan di heap (raw pointer, tidak meminjam s1)

    let s2 = s1; // MOVE
    println!("selepas move : heap sama? {}", s2.as_ptr() == heap_asal);

    let s3 = s2.clone(); // CLONE
    println!("selepas clone: heap sama? {}", s3.as_ptr() == heap_asal);

    println!("String: {} bait, perlu drop? {}", size_of::<String>(), needs_drop::<String>());
    println!("i32   : {} bait, perlu drop? {}", size_of::<i32>(), needs_drop::<i32>());
    println!("&str  : {} bait, perlu drop? {}", size_of::<&str>(), needs_drop::<&str>());
    println!("[u8; 4096]: {} bait, perlu drop? {}", size_of::<[u8; 4096]>(), needs_drop::<[u8; 4096]>());
}
```

Output:

```text
selepas move : heap sama? true
selepas clone: heap sama? false
String: 24 bait, perlu drop? true
i32   : 4 bait, perlu drop? false
&str  : 16 bait, perlu drop? false
[u8; 4096]: 4096 bait, perlu drop? false
```

- **Move:** heap tidak disentuh. `s2` menunjuk ke bait yang sama. String 1 GB pun kosnya 24 bait.
- **Clone:** heap baru, kandungan disalin. Kos ikut panjang data.
- **`[u8; 4096]` ialah `Copy`**, tetapi setiap salinan boleh bermaksud 4 KB. `Copy` tidak bermaksud murah;
  ia bermaksud **boleh disalin bait demi bait dengan selamat**. (Optimizer selalu membuang salinan yang
  tidak perlu, tetapi itu bukan jaminan bahasa.)
- `needs_drop` menerangkan segalanya: jenis yang perlu `drop` tidak boleh `Copy`, kerana dua salinan
  bermaksud dua `drop` pada sumber yang sama.

## Siapa Yang Drop? — Drop Flag

Kalau move berlaku dalam `if`, compiler tidak tahu semasa compile sama ada nilai masih ada di hujung
fungsi. Ia menyimpan satu *drop flag* dan menyemaknya pada runtime:

```rust
struct Bising(&'static str);

impl Drop for Bising {
    fn drop(&mut self) {
        println!("  drop {}", self.0);
    }
}

fn mungkin_pindah(pindah: bool) {
    let b = Bising("b");
    if pindah {
        let _baru = b; // move HANYA jika `pindah` — _baru di-drop di hujung blok ini
    }
    println!("  hujung fungsi");
} // b di-drop di sini HANYA jika belum dipindah

fn main() {
    println!("pindah = true");
    mungkin_pindah(true);
    println!("pindah = false");
    mungkin_pindah(false);
}
```

Output:

```text
pindah = true
  drop b
  hujung fungsi
pindah = false
  hujung fungsi
  drop b
```

`drop b` berlaku **tepat sekali** dalam kedua-dua laluan. Untuk *menggunakan* `b` selepas `if` pula,
compiler lebih ketat: kalau **mana-mana** laluan memindahkannya, ia E0382
([Semak Kefahaman #3](#-semak-kefahaman)).

## Clone vs Move vs Copy

```rust
fn main() {
    // MOVE: s tidak sah lagi
    let s = String::from("hello");
    let dipindah = s;

    // CLONE: heap baru, kedua-dua sah
    let salinan = dipindah.clone();
    println!("{} {}", dipindah, salinan);

    // COPY: bait disalin, kedua-dua sah
    let n: i32 = 42;
    let m = n;
    println!("{} {}", n, m);

    // Pemboleh ubah yang sudah di-move boleh DIISI SEMULA (perlu `mut`)
    let mut nama = String::from("Ali");
    let lama = nama;
    nama = String::from("Siti");
    println!("{} {}", lama, nama);
}
```

Output:

```text
hello hello
42 42
Ali Siti
```

| | Yang disalin | Alokasi heap | Yang asal selepas itu |
|---|---|---|---|
| **Move** | `size_of::<T>()` bait | Tiada | Tidak sah (boleh diisi semula jika `mut`) |
| **Copy** | `size_of::<T>()` bait | Tiada | Masih sah |
| **Clone** | Apa yang ditulis dalam `clone()` | Bergantung: `String`/`Vec` ya, `Rc`/`Arc` tidak | Masih sah |

---

# BAB 5: Jenis Copy vs Jenis Move 📊

## Biar Compiler Yang Jawab

Jangan hafal senarai; tanya compiler. `fn mesti_copy<T: Copy>() {}` hanya compile jika `T` ialah `Copy`:

```rust
/// Hanya compile jika T ialah Copy. Tiada kerja pada runtime.
fn mesti_copy<T: Copy>() {}

fn main() {
    mesti_copy::<i32>();
    mesti_copy::<f64>();
    mesti_copy::<bool>();
    mesti_copy::<char>();
    mesti_copy::<()>();
    mesti_copy::<&String>(); // reference kongsi: Copy, walaupun String bukan
    mesti_copy::<&str>();
    mesti_copy::<[i32; 100]>(); // array: Copy jika elemennya Copy
    mesti_copy::<(i32, char)>(); // tuple: Copy jika semua ahlinya Copy
    mesti_copy::<Option<u8>>(); // Option/Result pun sama
    mesti_copy::<Option<&String>>();
    mesti_copy::<fn(i32) -> i32>(); // function pointer
    println!("semua jenis di atas Copy");
}
```

Output:

```text
semua jenis di atas Copy
```

Jenis berikut diuji dengan fungsi yang sama dan **semuanya ditolak** (E0277 `… : Copy` is not satisfied):

| Jenis | Kenapa bukan `Copy` |
|---|---|
| `String`, `Vec<T>`, `Box<T>` | Memiliki heap; ada `Drop` |
| `Rc<T>`, `Arc<T>` | `Drop` mengurangkan kiraan; `clone()` murah tetapi mesti eksplisit |
| `File`, `MutexGuard` | `Drop` menutup fail / membuka kunci |
| `[String; 2]`, `(i32, String)`, `Option<String>` | Satu ahli bukan `Copy` sudah cukup |
| `&mut T` | Dua `&mut` kepada data yang sama dilarang |
| `Range<i32>` (`0..3`) | Tiada heap, tiada `Drop`: **keputusan reka bentuk**. Ia iterator, dan salinan senyap akan mengelirukan |
| `Cell<i32>` | Juga keputusan reka bentuk, walaupun `i32` di dalamnya `Copy` |

Dua baris terakhir membuktikan "tiada heap → `Copy`" ialah peraturan yang **salah**. `Copy` ialah janji
yang dibuat oleh pengarang jenis.

**Closure** mengikut apa yang ditangkapnya: `Copy` jika semua tangkapannya `Copy` (termasuk `&T`), move jika
ia menyimpan `String` atau `&mut T`. Contohnya dalam [Bab 7](#move-dalam-closure).

## `&mut T` Bukan Copy, Jadi Kenapa Boleh Guna Dua Kali?

```rust
fn tambah(v: &mut Vec<i32>) {
    v.push(1);
}

fn main() {
    let mut v = Vec::new();
    let r = &mut v;
    tambah(r); // reborrow automatik: r dipinjamkan sebentar, bukan di-move
    tambah(r); // jadi r masih sah
    {
        let r2 = &mut *r; // reborrow eksplisit
        r2.push(2);
    }
    r.push(3);
    println!("{:?}", v);
}
```

Output:

```text
[1, 1, 2, 3]
```

Bila parameter fungsi berjenis `&mut T`, compiler **reborrow** (`&mut *r`): pinjaman baru yang pendek,
kemudian `r` aktif semula. Tetapi `let r2 = r;` tanpa anotasi jenis ialah move sebenar, dan `r`
selepas itu memberi E0382: "move occurs because `r` has type `&mut Vec<i32>`".

---

# BAB 6: Copy Trait — Implement Sendiri 🛠️

## Bila & Cara Implement Copy

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
struct Koordinat {
    lat: f64,
    lon: f64,
}

#[derive(Debug, Clone, Copy, PartialEq)]
enum Arah {
    Utara,
    Selatan,
}

fn log_koordinat(k: Koordinat) {
    println!("({}, {})", k.lat, k.lon);
}

fn terbalik(a: Arah) -> Arah {
    match a {
        Arah::Utara => Arah::Selatan,
        Arah::Selatan => Arah::Utara,
    }
}

fn main() {
    let k = Koordinat { lat: 3.14, lon: 101.69 };
    log_koordinat(k); // salinan masuk ke fungsi
    log_koordinat(k); // k masih sah
    let arah = Arah::Utara;
    println!("{:?} → {:?}", arah, terbalik(arah));
}
```

Output:

```text
(3.14, 101.69)
(3.14, 101.69)
Utara → Selatan
```

`Copy` memerlukan `Clone` (`trait Copy: Clone`), jadi kedua-duanya ditulis bersama. Tanpa `Clone` ia
E0277 ([Derive › Ralat 3](derive_guide.md#ralat-3-e0277--copy-tanpa-clone)).

| Beri `Copy` bila | Jangan beri `Copy` bila |
|---|---|
| Nilai kecil tanpa identiti: koordinat, warna, ID, status, arah | Ada `Drop` atau medan bukan `Copy` (compiler melarang) |
| Dua salinan bermaksud perkara yang sama | "Hanya satu" itu penting: token sekali guna, nombor giliran, kaunter |
| Anda pasti medannya kekal `Copy` | Jenis `pub` yang mungkin mendapat `String` nanti: membuang `Copy` memecahkan kod pengguna |
| | Struct besar: salinan 4 KB yang senyap |

## Tiga Perangkap Copy

Kod di bawah compile **tanpa amaran** dan tiada satu pun yang mengubah nilai asal:

```rust
#[derive(Debug, Clone, Copy)]
struct Kaunter {
    n: u32,
}

impl Kaunter {
    fn naik(&mut self) {
        self.n += 1;
    }
}

fn main() {
    // Perangkap 1: `let mut k = arr[0]` menyalin; asal tidak berubah
    let mut arr = [Kaunter { n: 0 }; 3];
    let mut k = arr[0];
    k.naik();
    println!("salinan: {:?}, asal: {:?}", k, arr[0]);

    // Perangkap 2: `for mut k in arr` mengubah salinan
    for mut k in arr {
        k.naik();
    }
    println!("for mut k in arr  : {:?}", arr.map(|k| k.n));
    for k in &mut arr {
        k.naik();
    }
    println!("for k in &mut arr : {:?}", arr.map(|k| k.n));

    // Perangkap 3: `move` pada nilai Copy menyalin ke dalam closure
    let mut jumlah = 0;
    let mut tambah = move || {
        jumlah += 1;
        jumlah
    };
    tambah();
    println!("dalam closure: {}, di luar: {}", tambah(), jumlah);
}
```

Output:

```text
salinan: Kaunter { n: 1 }, asal: Kaunter { n: 0 }
for mut k in arr  : [0, 0, 0]
for k in &mut arr : [1, 1, 1]
dalam closure: 2, di luar: 0
```

Ketiga-tiganya punca yang sama: anda mengubah **salinan**. Sebab itulah jenis yang diubah di tempatnya
(kaunter, iterator, penjana nombor rawak) lebih selamat **tanpa** `Copy`: dengan move, dua daripada tiga
kesilapan ini menjadi ralat compile, bukan jawapan yang salah.

## 🧠 Brain Teaser #2

Struct mana yang compile?

```rust,compile_fail,E0204
// A
#[derive(Copy, Clone)]
struct A {
    x: i32,
    y: &'static str,
}

// B
#[derive(Copy, Clone)]
struct B {
    x: i32,
    y: String,
}

// C
#[derive(Copy, Clone)]
struct C {
    x: i32,
    y: &str,
}
```

<details>
<summary>👀 Jawapan</summary>

- **A: ya.** `&'static str` ialah reference, dan `&T` sentiasa `Copy`.
- **B: tidak.** E0204: "this field does not implement `Copy`" pada `y: String`
  ([Derive › Ralat 2](derive_guide.md#ralat-2-e0204--copy-pada-field-string)).
- **C: tidak, tetapi bukan sebab `Copy`.** E0106 "missing lifetime specifier": reference dalam struct perlu
  lifetime. `struct C<'a> { x: i32, y: &'a str }` compile, dan ia `Copy`.
</details>

---

# BAB 7: Move dalam Fungsi & Return 🔄

## Ownership Flow

```rust
fn ambil(s: String) -> usize {
    s.len()
} // s di-drop di sini

fn pinjam(s: &str) -> usize {
    s.len()
}

fn buat() -> String {
    let s = String::from("dibuat dalam fungsi");
    s // move keluar kepada pemanggil; tiada drop, tiada clone
}

fn tambah_noktah(mut s: String) -> String {
    s.push('.'); // kita pemilik, jadi boleh ubah
    s // pulangkan ownership
}

fn main() {
    let a = String::from("hello world");
    println!("pinjam: {}", pinjam(&a)); // a masih sah
    println!("ambil : {}", ambil(a)); // a berpindah; tidak boleh guna lagi

    let b = tambah_noktah(buat()); // satu String yang sama berpindah tiga kali
    println!("{}", b);
}
```

Output:

```text
pinjam: 11
ambil : 11
dibuat dalam fungsi.
```

Tandatangan fungsi ialah kontrak: `String` = "beri kepada saya", `&str` = "tunjukkan sahaja", `-> String` =
"sekarang ini milik anda". Return ialah move, jadi tiada sebab untuk `clone()` sebelum `return`.

## Move dalam Closure

```rust
use std::thread;

struct Pekerja {
    nama: String,
    emel: String,
}

fn main() {
    // Closure tanpa `move` meminjam bila boleh
    let nama = String::from("Ali");
    let salam = || println!("Halo, {}!", nama);
    let salam2 = salam; // closure ini Copy: ia hanya menyimpan &nama
    salam();
    salam2();

    // `move`: nama berpindah ke dalam closure (perlu untuk thread::spawn)
    let t = thread::spawn(move || println!("Dari thread: {}", nama));
    t.join().unwrap();

    // Sejak edition 2021, closure menangkap MEDAN yang digunakan sahaja
    let p = Pekerja { nama: String::from("Siti"), emel: String::from("siti@example.com") };
    let cetak = move || println!("Medan dalam closure: {}", p.nama);
    println!("Medan yang tinggal: {}", p.emel); // p.emel tidak ditangkap
    cetak();
}
```

Output:

```text
Halo, Ali!
Halo, Ali!
Dari thread: Ali
Medan yang tinggal: siti@example.com
Medan dalam closure: Siti
```

- `let salam2 = salam;` tidak memindahkan `salam`: closure itu hanya menyimpan `&nama`, jadi ia `Copy`.
- `thread::spawn` memerlukan `move` kerana thread boleh hidup lebih lama daripada fungsi yang menciptanya.
- Sejak edition 2021, `move` hanya mengambil **medan yang disebut** (`p.nama`), bukan seluruh `p`.

`Fn` / `FnMut` / `FnOnce` diterangkan dalam [Closures & Iterators](closures_iterators.md).

---

# BAB 8: Move dalam Struct & Enum 🏗️

## Struct Update Syntax & Move, `match` pada Enum

```rust
struct Pekerja {
    id: u32,
    nama: String,
    bahagian: String,
    gaji_sen: i64,
}

#[derive(Debug)]
enum Respons {
    Berjaya(String),
    Gagal { kod: u32, sebab: String },
}

fn main() {
    let p1 = Pekerja { id: 1, nama: "Ali".into(), bahagian: "ICT".into(), gaji_sen: 450_000 };

    // `..p1` mengambil HANYA medan yang tidak disebut: bahagian (move) dan gaji_sen (copy)
    let p2 = Pekerja { id: 2, nama: "Siti".into(), ..p1 };
    println!("p2: {} {} {} {}", p2.id, p2.nama, p2.bahagian, p2.gaji_sen);
    println!("p1 yang tinggal: {} {} {}", p1.id, p1.nama, p1.gaji_sen);
    // println!("{}", p1.bahagian); // E0382: bahagian sudah berpindah ke p2

    for r in [Respons::Berjaya("Data diterima".into()), Respons::Gagal { kod: 404, sebab: "Tiada".into() }] {
        // `match &r` meminjam; `match r` akan memindahkan String keluar
        match &r {
            Respons::Berjaya(data) => println!("OK: {}", data),
            Respons::Gagal { kod, sebab } => println!("Gagal {}: {}", kod, sebab),
        }
        println!("  r masih sah: {:?}", r);
    }
}
```

Output:

```text
p2: 2 Siti ICT 450000
p1 yang tinggal: 1 Ali 450000
OK: Data diterima
  r masih sah: Berjaya("Data diterima")
Gagal 404: Tiada
  r masih sah: Gagal { kod: 404, sebab: "Tiada" }
```

- `..p1` hanya mengambil medan yang **tidak** disebut. `p1.nama` masih sah kerana `nama` diberi nilai baru;
  `p1.bahagian` berpindah; `p1.gaji_sen` (`i64`) disalin.
- `match r` dengan corak `Berjaya(data)` memindahkan `String` keluar; `match &r` meminjamnya. Lebih lanjut:
  [Match Lanjutan](match_advanced.md).

---

# BAB 9: Partial Move & Workarounds 🧩

## Partial Move

Memindahkan **satu** medan meninggalkan struct yang "berlubang": medan lain masih boleh diguna, tetapi
struct sebagai satu keseluruhan tidak. `println!("{:?}", r)` pada ketika itu memberi:

```text
error[E0382]: borrow of partially moved value: `r`
   = note: partial move occurs because `r.nama` has type `String`, which does not implement the `Copy` trait
```

Lubang itu boleh ditutup semula, atau dielakkan sama sekali:

```rust
#[derive(Debug)]
struct Rekod {
    id: u32,
    nama: String,
    data: Vec<u8>,
}

fn rekod(id: u32, nama: &str) -> Rekod {
    Rekod { id, nama: nama.to_string(), data: vec![1, 2, 3] }
}

fn main() {
    // Partial move: hanya r.nama berpindah
    let mut r = rekod(1, "Ali");
    let nama = r.nama;
    println!("{} | tinggal: {} {:?}", nama, r.id, r.data);
    r.nama = String::from("Aisyah"); // isi semula → r lengkap semula
    println!("{:?}", r);

    // Cara 1: pinjam
    let r2 = rekod(2, "Siti");
    let pinjam: &str = &r2.nama;
    println!("pinjam {} → {:?}", pinjam, r2);

    // Cara 2: mem::take — ambil, tinggalkan Default ("")
    let mut r3 = rekod(3, "Amin");
    let ambil = std::mem::take(&mut r3.nama);
    println!("take {} → {:?}", ambil, r3);

    // Cara 3: mem::replace — ambil, tinggalkan nilai pilihan anda
    let mut r4 = rekod(4, "Zara");
    let lama = std::mem::replace(&mut r4.nama, String::from("(dipadam)"));
    println!("replace {} → {:?}", lama, r4);

    // Cara 4: destructure — ambil semua medan sekali gus
    let Rekod { id, nama, data } = rekod(5, "Farid");
    println!("destructure {} {} {:?}", id, nama, data);
}
```

Output:

```text
Ali | tinggal: 1 [1, 2, 3]
Rekod { id: 1, nama: "Aisyah", data: [1, 2, 3] }
pinjam Siti → Rekod { id: 2, nama: "Siti", data: [1, 2, 3] }
take Amin → Rekod { id: 3, nama: "", data: [1, 2, 3] }
replace Zara → Rekod { id: 4, nama: "(dipadam)", data: [1, 2, 3] }
destructure 5 Farid [1, 2, 3]
```

| Anda perlu… | Guna | Kos |
|---|---|---|
| Baca sahaja | `&r.nama` | Tiada |
| Ambil medan, struct masih diperlukan, `Default` diterima | `std::mem::take(&mut r.nama)` | Tiada alokasi |
| Ambil medan, tinggalkan nilai tertentu | `std::mem::replace(&mut r.nama, baru)` | Nilai baru |
| Ambil semua, struct tidak diperlukan lagi | `let Rekod { id, nama, data } = r;` | Tiada |
| Dua salinan bebas memang diperlukan | `r.nama.clone()` | Alokasi + salin |

Dengan `&mut self`, anda **tidak boleh** memindahkan medan keluar walaupun sebentar (E0507): `take` dan
`replace` ialah jawapannya. Untuk medan `Option<T>`, `self.medan.take()` melakukan perkara yang sama.

---

# 🔬 Di Bawah Tabir

Bab 4 menunjukkan alamat dan saiz. Di sini kita lihat apa yang compiler **catat**. Fungsi ini menggunakan `n` dua kali dan `s` sekali:

```rust,noplayground
fn lihat(n: u64) {
    println!("{n}");
}

fn guna(s: String) {
    println!("{s}");
}

pub fn hantar(s: String, n: u64) {
    lihat(n);
    lihat(n);
    guna(s);
}
```

`rustc --emit=mir` (rustc 1.100.1, dipendekkan; `_1` ialah `s`, `_2` ialah `n`):

```text
_3 = lihat(copy _2) -> …
_4 = lihat(copy _2) -> …
_6 = move _1;
_5 = guna(move _6) -> …
```

- Anda tidak menulis `copy` atau `move`. Compiler memilihnya daripada **jenis**: `u64` ialah `Copy`, `String` bukan.
- Borrow checker bekerja pada versi MIR yang **lebih awal**. Di situ, menggunakan `_1` selepas `move _1` ialah E0382. Selepas `copy _2`, `_2` masih sah.
- Yang dicetak oleh `--emit=mir` sudah dikemaskan. Bagi `fn pindah(a: String) -> String { let b = a; b }`, kami melihat `_0 = copy _1`, walaupun itu satu move. Pada masa itu peraturannya sudah disemak, dan yang tinggal hanyalah menyalin bait.
- Dalam program siap, perkataan itu hilang. Kami mengkompil dua fungsi dengan `-O` dan `#[unsafe(no_mangle)]` (supaya namanya kekal). `sekali` memulangkan `String` yang diterimanya. `tiga_kali` memindahkannya melalui `b`, `c` dan `d` dahulu. Assembly-nya mengandungi baris `tiga_kali = sekali`: tiga move tambahan itu tidak meninggalkan satu arahan pun.

Baris terakhir itu keputusan optimizer dalam binaan ini, bukan jaminan bahasa.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

E0382 yang paling asas ada dalam [Ownership › Error 1](ownership.md#error-1-e0382--borrow-of-moved-value).
Lima ini ialah bentuk yang lebih licik.

## Ralat 1: E0382 — move dalam gelung

```rust,compile_fail,E0382
fn hantar(mesej: String) {
    println!("hantar: {mesej}");
}

fn main() {
    let mesej = String::from("Mesyuarat jam 3");
    for _ in 0..3 {
        hantar(mesej);
    }
}
```

```text
error[E0382]: use of moved value: `mesej`
 --> e1_loop.rs:8:16
  |
6 |     let mesej = String::from("Mesyuarat jam 3");
  |         ----- move occurs because `mesej` has type `String`, which does not implement the `Copy` trait
7 |     for _ in 0..3 {
  |     ------------- inside of this loop
8 |         hantar(mesej);
  |                ^^^^^ value moved here, in previous iteration of loop
  |
note: consider changing this parameter type in function `hantar` to borrow instead if owning the value isn't necessary
 --> e1_loop.rs:1:18
  |
1 | fn hantar(mesej: String) {
  |    ------        ^^^^^^ this parameter takes ownership of the value
  |    |
  |    in this function
help: consider cloning the value if the performance cost is acceptable
  |
8 |         hantar(mesej.clone());
  |                     ++++++++
```

**Kenapa:** pusingan pertama memindahkan `mesej`; pusingan kedua tiada apa untuk dihantar. Petunjuknya
ialah frasa "in previous iteration of loop". **Betulkan:** `fn hantar(mesej: &str)` dan `hantar(&mesej)`.
Compiler juga mencadangkan `.clone()`; itu tiga alokasi untuk teks yang hanya dibaca.

## Ralat 2: E0184 — `Copy` bersama `Drop`

```rust,compile_fail,E0184
#[derive(Clone, Copy)]
struct PemegangFail {
    id: i32,
}

impl Drop for PemegangFail {
    fn drop(&mut self) {
        println!("tutup fail {}", self.id);
    }
}

fn main() {
    let _f = PemegangFail { id: 3 };
}
```

```text
error[E0184]: the trait `Copy` cannot be implemented for this type; the type has a destructor
 --> e2_0184.rs:2:8
  |
1 | #[derive(Clone, Copy)]
  |                 ---- in this derive macro expansion
2 | struct PemegangFail {
  |        ^^^^^^^^^^^^ `Copy` not allowed on types with destructors
  |
note: destructor declared here
 --> e2_0184.rs:7:5
  |
7 |     fn drop(&mut self) {
  |     ^^^^^^^^^^^^^^^^^^
```

**Kenapa:** kalau `PemegangFail` disalin, "tutup fail 3" akan berlaku dua kali, dan kali kedua mungkin
menutup fail orang lain yang mendapat nombor yang sama. **Betulkan:** buang `Copy` (dan biasanya `Clone`).
Pemilik sumber patut di-move.

## Ralat 3: E0509 — memindahkan medan keluar daripada jenis yang ada `Drop`

```rust,compile_fail,E0509
struct Sesi {
    token: String,
}

impl Drop for Sesi {
    fn drop(&mut self) {
        println!("sesi tamat");
    }
}

fn main() {
    let s = Sesi { token: String::from("abc123") };
    let token = s.token;
    println!("{token}");
}
```

```text
error[E0509]: cannot move out of type `Sesi`, which implements the `Drop` trait
  --> e3_0509.rs:13:17
   |
13 |     let token = s.token;
   |                 ^^^^^^^
   |                 |
   |                 cannot move out of here
   |                 move occurs because `s.token` has type `String`, which does not implement the `Copy` trait
   |
help: consider borrowing here
   |
13 |     let token = &s.token;
   |                 +
help: consider cloning the value if the performance cost is acceptable
   |
13 |     let token = s.token.clone();
   |                        ++++++++
```

**Kenapa:** `drop(&mut self)` akan berjalan nanti dan berhak melihat struct yang **lengkap**. Partial move
dilarang pada jenis dengan `Drop`. **Betulkan:** pinjam, atau `mem::take`:

```rust
struct Sesi {
    token: String,
}

impl Drop for Sesi {
    fn drop(&mut self) {
        println!("sesi tamat, token dalam struct: {:?}", self.token);
    }
}

fn main() {
    let mut s = Sesi { token: String::from("abc123") };
    let token = std::mem::take(&mut s.token); // s kekal lengkap: token = ""
    println!("diambil: {token}");
}
```

Output:

```text
diambil: abc123
sesi tamat, token dalam struct: ""
```

## Ralat 4: E0507 — memindahkan elemen keluar daripada `Vec` dengan indeks

```rust,compile_fail,E0507
fn main() {
    let senarai = vec![String::from("Ali"), String::from("Siti")];
    let pertama = senarai[0];
    println!("{pertama}");
}
```

```text
error[E0507]: cannot move out of index of `Vec<String>`
 --> e4_0507.rs:3:19
  |
3 |     let pertama = senarai[0];
  |                   ^^^^^^^^^^ move occurs because value has type `String`, which does not implement the `Copy` trait
  |
help: consider borrowing here
  |
3 |     let pertama = &senarai[0];
  |                   +
help: consider cloning the value if the performance cost is acceptable
  |
3 |     let pertama = senarai[0].clone();
  |                             ++++++++
```

**Kenapa:** `Vec` tidak boleh ada lubang; ia tidak menjejaki elemen mana yang sudah dipindah. Dengan
`Vec<i32>` kod yang sama berfungsi, kerana `i32` disalin. **Betulkan** mengikut niat:

- baca: `&senarai[0]`
- keluarkan satu: `senarai.remove(0)` (mengekalkan susunan) atau `swap_remove(0)` (O(1))
- habiskan semua: `for nama in senarai` atau `senarai.into_iter()`

## Ralat 5: E0382 — `derive(Copy)` yang tidak menjadi `Copy`

```rust,compile_fail,E0382
#[derive(Clone, Copy)]
struct Rujukan<'a, T> {
    nilai: &'a T,
}

fn main() {
    let nama = String::from("Ali");
    let r1 = Rujukan { nilai: &nama };
    let r2 = r1;
    println!("{} {}", r1.nilai, r2.nilai);
}
```

```text
error[E0382]: borrow of moved value: `r1`
  --> e5_generik.rs:10:23
   |
 8 |     let r1 = Rujukan { nilai: &nama };
   |         -- move occurs because `r1` has type `Rujukan<'_, String>`, which does not implement the `Copy` trait
 9 |     let r2 = r1;
   |              -- value moved here
10 |     println!("{} {}", r1.nilai, r2.nilai);
   |                       ^^^^^^^^ value borrowed here after move
   |
help: consider cloning the value if the performance cost is acceptable
   |
 9 |     let r2 = r1.clone();
   |                ++++++++
```

**Kenapa:** `derive` menambah syarat pada setiap parameter jenis: `impl<T: Copy> Copy for Rujukan<'_, T>`.
`Rujukan<String>` tidak memenuhinya, walaupun medannya `&T` sentiasa `Copy`. **Betulkan** dengan `impl` sendiri:

```rust
struct Rujukan<'a, T> {
    nilai: &'a T,
}

// Tulis sendiri TANPA syarat `T: Copy`: yang disalin hanyalah reference
impl<T> Clone for Rujukan<'_, T> {
    fn clone(&self) -> Self {
        *self
    }
}
impl<T> Copy for Rujukan<'_, T> {}

fn main() {
    let nama = String::from("Ali");
    let r1 = Rujukan { nilai: &nama };
    let r2 = r1;
    println!("{} {}", r1.nilai, r2.nilai);
}
```

Output:

```text
Ali Ali
```

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Yang berlaku (diuji) |
|---|---|
| `let _ = a;` | **Bukan** move: `_` tidak mengikat apa-apa, `a` masih sah. `let _x = a;` memindahkannya |
| `vec![s; 3]` dengan `s: String` | `s` berpindah masuk dan diklon untuk elemen lain: hanya satu elemen memakai heap asal |
| `if let Some(x) = o` dengan `o: Option<String>` | `o` partially moved; guna `if let Some(x) = &o` |
| Move berlaku dalam `if false { … }` | Tetap E0382 selepasnya: compiler tidak menilai syarat |
| `let mut a = …; let b = a; a = baru;` | Sah: `a` diisi semula |
| `0..3` diguna dua kali selepas `.sum()` | E0382: `Range` bukan `Copy`. Guna `(0..3)` baru atau `.clone()` |
| `move ||` pada kaunter `i32` | Closure mengira salinannya; kaunter luar kekal 0 |

---

# 🏗️ Makmal: Kaunter Kehadiran

Bina semula sistem daripada Senario. Dua jenis `Copy` (`Titik`, `Status`) dan dua jenis move (`Pekerja`,
`Kaunter`). Peraturan makmal: **tiada `.clone()`**. Kalau anda rasa memerlukannya, tanya siapa yang
patut memiliki nilai itu.

## Kod Permulaan

Simpan sebagai `src/main.rs`. Ia compile tanpa amaran; `cargo run` panic pada `todo!()` pertama.

```rust
//! Makmal: Kaunter Kehadiran — siapa memiliki apa?

// ─── Jenis Copy: kecil, tiada heap, tiada Drop ────────────────

/// Kedudukan dalam meter dari satu titik rujukan.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Titik {
    x: i64,
    y: i64,
}

#[derive(Debug, Clone, Copy, PartialEq)]
enum Status {
    DalamKawasan,
    LuarKawasan,
}

// ─── Jenis Move: memiliki String ──────────────────────────────

#[derive(Debug, PartialEq)]
struct Pekerja {
    id: u32,
    nama: String,
}

struct Kaunter {
    pejabat: Titik,
    jejari: i64,
    pekerja: Vec<Pekerja>,
    log: Vec<String>,
}

impl Titik {
    /// Tugasan 1: true jika jarak ke `pusat` <= `jejari` meter.
    fn dalam_jejari(self, pusat: Titik, jejari: i64) -> bool {
        // TODO: dx*dx + dy*dy <= jejari*jejari (tiada punca kuasa dua diperlukan)
        let _ = (self.x, self.y, pusat, jejari);
        todo!()
    }
}

impl Kaunter {
    fn baru(pejabat: Titik, jejari: i64) -> Self {
        Kaunter { pejabat, jejari, pekerja: Vec::new(), log: Vec::new() }
    }

    /// Tugasan 2: simpan pekerja. Jika ID sudah wujud, PULANGKAN pekerja itu kepada pemanggil.
    fn daftar(&mut self, baru: Pekerja) -> Result<(), Pekerja> {
        // TODO: ID sudah ada → Err(baru); jika tidak, push dan Ok(())
        let _ = (&self.pekerja, baru);
        todo!()
    }

    /// Tugasan 3: catat kehadiran. None jika ID tidak dikenali.
    fn masuk(&mut self, id: u32, lokasi: Titik) -> Option<Status> {
        // TODO: cari pekerja (None jika tiada), kira Status, push "<nama> <Status:?>" ke log
        let _ = (id, lokasi.dalam_jejari(self.pejabat, self.jejari));
        let _ = [Status::DalamKawasan, Status::LuarKawasan];
        todo!()
    }

    /// Tugasan 4: serahkan log semasa dan tinggalkan log kosong. Tiada clone.
    fn ambil_log(&mut self) -> Vec<String> {
        // TODO: std::mem::take
        todo!()
    }

    /// Tugasan 5: keluarkan pekerja dari kaunter dan serahkan pemilikannya.
    fn keluarkan(&mut self, id: u32) -> Option<Pekerja> {
        // TODO: cari indeks dengan position, kemudian Vec::remove
        let _ = id;
        todo!()
    }
}

fn main() {
    let pejabat = Titik { x: 0, y: 0 };
    let mut kaunter = Kaunter::baru(pejabat, 100);
    println!("1. pejabat masih boleh diguna: {:?}", pejabat); // Copy

    let ali = Pekerja { id: 1, nama: String::from("Ali") };
    println!("2. daftar Ali  → {:?}", kaunter.daftar(ali));
    let siti = Pekerja { id: 1, nama: String::from("Siti") }; // ID tersilap
    match kaunter.daftar(siti) {
        Ok(()) => println!("3. daftar Siti → diterima"),
        Err(p) => {
            println!("3. daftar Siti → ID {} sudah wujud; cuba ID 2", p.id);
            let _ = kaunter.daftar(Pekerja { id: 2, ..p }); // nama berpindah, tiada clone
        }
    }

    let gerbang = Titik { x: 60, y: 80 }; // tepat 100 m
    println!("4. Ali di gerbang  → {:?}", kaunter.masuk(1, gerbang));
    println!("5. Siti di gerbang → {:?}", kaunter.masuk(2, gerbang)); // gerbang masih sah
    println!("6. Siti di rumah   → {:?}", kaunter.masuk(2, Titik { x: 5_000, y: 0 }));
    println!("7. ID 9            → {:?}", kaunter.masuk(9, gerbang));

    let log = kaunter.ambil_log();
    println!("8. log diambil: {:?}", log);
    println!("9. baki log: {}", kaunter.log.len());

    let keluar = kaunter.keluarkan(1);
    println!("10. keluarkan 1 → {:?}, tinggal {}", keluar, kaunter.pekerja.len());
}

#[cfg(test)]
mod ujian {
    use super::*;

    fn kaunter() -> Kaunter {
        let mut k = Kaunter::baru(Titik { x: 10, y: 10 }, 5);
        k.daftar(Pekerja { id: 1, nama: "Ali".into() }).unwrap();
        k
    }

    #[test]
    fn id_bertindih_memulangkan_pekerja() {
        let mut k = kaunter();
        let ditolak = k.daftar(Pekerja { id: 1, nama: "Siti".into() }).unwrap_err();
        assert_eq!(ditolak.nama, "Siti");
        assert_eq!(k.pekerja[0].nama, "Ali"); // yang asal tidak ditimpa
    }

    #[test]
    fn sempadan_jejari_dikira_dalam() {
        let pusat = Titik { x: 10, y: 10 };
        assert!(Titik { x: 13, y: 14 }.dalam_jejari(pusat, 5)); // 3-4-5
        assert!(!Titik { x: 14, y: 14 }.dalam_jejari(pusat, 5));
    }

    #[test]
    fn ambil_log_mengosongkan_tanpa_menyalin() {
        let mut k = kaunter();
        assert_eq!(k.masuk(1, Titik { x: 10, y: 10 }), Some(Status::DalamKawasan));
        let alamat = k.log.as_ptr();
        let log = k.ambil_log();
        assert_eq!(log.as_ptr(), alamat); // buffer heap yang sama: move, bukan clone
        assert!(k.log.is_empty());
        assert_eq!(k.masuk(9, Titik { x: 0, y: 0 }), None);
    }

    #[test]
    fn keluarkan_menyerahkan_pemilikan() {
        let mut k = kaunter();
        assert_eq!(k.keluarkan(1), Some(Pekerja { id: 1, nama: "Ali".into() }));
        assert_eq!(k.keluarkan(1), None);
    }
}
```

## Tugasan

1. **`dalam_jejari`** — bandingkan kuasa dua jarak dengan kuasa dua jejari. Kenapa `self` dan `pusat` boleh
   diambil dengan nilai tanpa menyusahkan pemanggil?
2. **`daftar`** — ID bertindih memulangkan `Err(baru)`: pekerja yang ditolak kembali kepada pemanggil.
3. **`masuk`** — `None` untuk ID tidak dikenali; jika tidak, tambah satu baris log dan pulangkan `Status`.
4. **`ambil_log`** — serahkan log dan tinggalkan log kosong, tanpa menyalin.
5. **`keluarkan`** — keluarkan pekerja dan serahkan pemilikannya. `self.pekerja[i]` akan memberi E0507.

**Eksperimen:** buang `Copy` daripada `Titik` dan jalankan `cargo check`. Berapa tempat rosak, dan mana
satu yang wajar menerima `&Titik`?

**Output yang dijangka:**

```text
1. pejabat masih boleh diguna: Titik { x: 0, y: 0 }
2. daftar Ali  → Ok(())
3. daftar Siti → ID 1 sudah wujud; cuba ID 2
4. Ali di gerbang  → Some(DalamKawasan)
5. Siti di gerbang → Some(DalamKawasan)
6. Siti di rumah   → Some(LuarKawasan)
7. ID 9            → None
8. log diambil: ["Ali DalamKawasan", "Siti DalamKawasan", "Siti LuarKawasan"]
9. baki log: 0
10. keluarkan 1 → Some(Pekerja { id: 1, nama: "Ali" }), tinggal 1
```

<details>
<summary>💡 Petunjuk 1 — <code>daftar</code></summary>

`self.pekerja.iter().any(|p| p.id == baru.id)` hanya meminjam. Selepas itu `baru` masih milik anda: sama ada
`push(baru)` atau `Err(baru)`, tidak kedua-duanya.
</details>

<details>
<summary>💡 Petunjuk 2 — <code>masuk</code></summary>

`let pekerja = self.pekerja.iter().find(|p| p.id == id)?;` meminjam `self.pekerja`. Bina `String` dengan
`format!`, kemudian `self.log.push(..)`: medan yang berbeza, jadi tiada konflik borrow.
</details>

<details>
<summary>💡 Petunjuk 3 — <code>ambil_log</code> dan <code>keluarkan</code></summary>

`std::mem::take(&mut self.log)`; `Vec::new()` yang ditinggalkan tidak membuat alokasi.
`position(..)?` memberi indeks, `remove(i)` memulangkan `Pekerja` (bukan reference).
</details>

<details>
<summary>✅ Penyelesaian</summary>

Tugasan 1 dalam `impl Titik`, selebihnya dalam `impl Kaunter`:

```rust,ignore
    /// Tugasan 1: true jika jarak ke `pusat` <= `jejari` meter.
    fn dalam_jejari(self, pusat: Titik, jejari: i64) -> bool {
        let (dx, dy) = (self.x - pusat.x, self.y - pusat.y);
        dx * dx + dy * dy <= jejari * jejari
    }

    /// Tugasan 2: simpan pekerja. Jika ID sudah wujud, PULANGKAN pekerja itu kepada pemanggil.
    fn daftar(&mut self, baru: Pekerja) -> Result<(), Pekerja> {
        if self.pekerja.iter().any(|p| p.id == baru.id) {
            return Err(baru); // ownership kembali; tiada data hilang
        }
        self.pekerja.push(baru);
        Ok(())
    }

    /// Tugasan 3: catat kehadiran. None jika ID tidak dikenali.
    fn masuk(&mut self, id: u32, lokasi: Titik) -> Option<Status> {
        let pekerja = self.pekerja.iter().find(|p| p.id == id)?;
        let status = if lokasi.dalam_jejari(self.pejabat, self.jejari) {
            Status::DalamKawasan
        } else {
            Status::LuarKawasan
        };
        let baris = format!("{} {:?}", pekerja.nama, status);
        self.log.push(baris); // baris berpindah ke log; tiada clone
        Some(status) // Status ialah Copy
    }

    /// Tugasan 4: serahkan log semasa dan tinggalkan log kosong. Tiada clone.
    fn ambil_log(&mut self) -> Vec<String> {
        std::mem::take(&mut self.log)
    }

    /// Tugasan 5: keluarkan pekerja dari kaunter dan serahkan pemilikannya.
    fn keluarkan(&mut self, id: u32) -> Option<Pekerja> {
        let i = self.pekerja.iter().position(|p| p.id == id)?;
        Some(self.pekerja.remove(i))
    }
```

`cargo test` → `4 passed` (ujian sudah ada dalam kod permulaan).

**Kenapa begini:**

- `Err(baru)` menjadikan kehilangan data **kelihatan**: `Result` yang diabaikan memberi amaran
  `unused_must_use`, tidak seperti `HashMap::insert` yang menimpa secara senyap.
- `Pekerja { id: 2, ..p }` dalam `main` memindahkan `nama` daripada pekerja yang ditolak: tiada `clone`.
- `Status` `Copy`, jadi ia boleh dicetak dalam log **dan** dipulangkan.
- Ujian `ambil_log_mengosongkan_tanpa_menyalin` membandingkan alamat heap: bukti ia move, bukan clone.
</details>

## 🏆 Cabaran

1. Tambah `tutup(self) -> (Vec<Pekerja>, Vec<String>)` yang menghabiskan kaunter. Kenapa memanggil
   `kaunter.masuk(..)` selepasnya menjadi ralat compile, dan kenapa itu bagus?
2. Tambah `impl Drop for Kaunter` yang mencetak bilangan log yang belum diambil. `tutup` anda kini gagal
   dengan E0509: betulkan dengan `mem::take`.
3. Jenis `Giliran(u32)` untuk nombor giliran yang hanya boleh digunakan **sekali**. Patutkah ia `Copy`?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
impl Kaunter {
    /// Tutup kaunter: serahkan pekerja dan log yang belum diambil.
    fn tutup(self) -> (Vec<Pekerja>, Vec<String>) {
        (self.pekerja, self.log)
    }
}
```

Panggil `kaunter.masuk(..)` selepasnya:

```text
error[E0382]: borrow of moved value: `kaunter`
…
note: `Kaunter::tutup` takes ownership of the receiver `self`, which moves `kaunter`
```

`tutup(self)` memindahkan kaunter ke dalam fungsi itu, jadi pemanggil tidak lagi memegang apa-apa. Itu bagus kerana kehadiran yang direkod selepas kaunter ditutup akan hilang. Dengan `tutup(&mut self)`, kesilapan itu compile, dan log yang ditambah selepasnya tidak pernah diambil sesiapa.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
impl Drop for Kaunter {
    fn drop(&mut self) {
        if !self.log.is_empty() {
            eprintln!("AWAS: {} log belum diambil", self.log.len());
        }
    }
}
```

`tutup` daripada jawapan 1 kini ditolak:

```text
error[E0509]: cannot move out of type `Kaunter`, which implements the `Drop` trait
```

`drop` menerima `&mut self` yang **lengkap**, jadi tiada medan boleh dikeluarkan dahulu. Tukar medan itu dengan yang kosong:

```rust,ignore
impl Kaunter {
    fn tutup(mut self) -> (Vec<Pekerja>, Vec<String>) {
        (std::mem::take(&mut self.pekerja), std::mem::take(&mut self.log))
    }
}
```

`Drop` masih berjalan di hujung `tutup`, tetapi `log` sudah kosong, jadi ia senyap. Kaunter yang dibuang **tanpa** `tutup` atau `ambil_log` pula memberi amaran. Tiada salinan dibuat: `take` memindahkan `Vec` itu dan meninggalkan `Vec::new()`.

</details>

<details><summary>Jawapan 3</summary>

Tidak, dan jangan beri `Clone` juga. Nilai `Copy` boleh digunakan seberapa banyak kali yang anda mahu: setiap penggunaan ialah salinan.

```rust
mod giliran {
    pub struct Giliran(u32); // medan private; tiada Copy, tiada Clone

    #[derive(Default)]
    pub struct Mesin {
        terakhir: u32,
    }

    impl Mesin {
        pub fn ambil(&mut self) -> Giliran {
            self.terakhir += 1;
            Giliran(self.terakhir)
        }
    }

    /// Mengambil nilai, bukan pinjaman: nombor itu habis di sini.
    pub fn layan(g: Giliran) -> u32 {
        g.0
    }
}

use giliran::{Mesin, layan};

fn main() {
    let mut mesin = Mesin::default();
    let (a, b) = (mesin.ambil(), mesin.ambil());
    assert_eq!(layan(b), 2);
    assert_eq!(layan(a), 1);
    // layan(a); // E0382: use of moved value
}
```

`u32` di dalamnya memang `Copy`, tetapi itu tidak menjadikan `Giliran` `Copy`: anda yang memilih, dengan `derive`. Medan private pula perlu kerana tanpanya, sesiapa boleh menulis `Giliran(2)` sekali lagi, dan "sekali sahaja" tidak lagi benar.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Yang mana `Copy`?

- A) `Box<i32>`  B) `&String`  C) `&mut i32`  D) `[String; 2]`

<details><summary>Jawapan</summary>

**B.** Reference kongsi sentiasa `Copy`, tidak kira apa yang ditunjuknya.
</details>

**2. Ramal output.**

```rust
fn main() {
    let mut n = 10;
    let mut f = move || {
        n -= 1;
        n
    };
    f();
    f();
    println!("{} {}", f(), n);
}
```

<details><summary>Jawapan</summary>

**`7 10`.** `move` menyalin `n` ke dalam closure. Closure mengurangkan salinannya sendiri.
</details>

**3. Compile atau tidak?**

```rust,compile_fail,E0382
fn main() {
    let s = String::from("Ali");
    let hantar = false;
    if hantar {
        drop(s);
    }
    println!("{s}");
}
```

<details><summary>Jawapan</summary>

**Tidak** (E0382). Salah satu laluan memindahkan `s`, dan itu sudah cukup. Compiler tidak menilai
`hantar == false`.
</details>

**4. Cari bug.** Markah semua pelajar patut naik 5, tetapi tiada yang berubah. Tiada amaran.

```rust,ignore
for mut p in pelajar {      // pelajar: [Pelajar; 3], Pelajar: Copy
    p.tambah_markah(5);
}
```

<details><summary>Jawapan</summary>

`Pelajar` ialah `Copy`, jadi gelung mengubah salinan. Guna `for p in &mut pelajar`. Kalau `Pelajar` bukan
`Copy`, menggunakan `pelajar` selepas gelung akan menjadi E0382 dan bug ini tertangkap semasa compile.
</details>

**5. Terangkan.** Memindahkan `String` sepanjang 1 GB: berapa bait yang disalin?

<details><summary>Jawapan</summary>

**24 bait** (ptr, len, cap) pada 64-bit. Kandungan heap tidak disentuh.
</details>

**6. Senario.** Pustaka anda ada `#[derive(Clone, Copy)] pub struct Tetapan { had: u32 }`. Versi baru perlu
medan `nama: String`. Apa akibatnya kepada pengguna?

<details><summary>Jawapan</summary>

`Copy` mesti dibuang (E0204), dan semua kod pengguna yang menggunakan `Tetapan` selepas memberikannya
kepada fungsi kini gagal dengan E0382. Itu perubahan *breaking*: perlu versi major. Sebab itu `Copy` pada
jenis `pub` ialah janji, bukan kemudahan.
</details>

---

# 📌 Intipati

- Move dan Copy menyalin bait yang **sama**; bezanya sama ada yang asal masih sah.
- `Copy` = semua medan `Copy` + tiada `Drop` + pengarang **memilih**nya. "Tiada heap" tidak mencukupi (`0..3`).
- `&T` `Copy`; `&mut T` tidak, tetapi di-*reborrow* secara automatik bila dihantar ke fungsi.
- Closure `Copy` jika semua tangkapannya `Copy`.
- Perangkap `Copy`: anda mengubah salinan, dan compiler diam.
- Partial move: pinjam, `mem::take`, `mem::replace`, atau destructure. Jenis dengan `Drop` melarangnya (E0509).
- `.clone()` untuk mendiamkan compiler boleh menyembunyikan pepijat. Tanya dahulu: siapa patut memiliki ini?

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Ownership](ownership.md) | Asas: tiga peraturan, borrow |
| [References & Lifetimes](references_lifetimes.md) | Bab seterusnya: `&T`, `&mut T`, lifetime dalam struct |
| [Derive](derive_guide.md) | `Clone`, `Copy` dan derive lain |
| [Clone vs Alternatif](clone_vs_alternatives.md) | Bila `clone()` memang jawapannya |
| [Closures & Iterators](closures_iterators.md) | Tangkapan, `FnOnce` |
| [Drop & Lifecycle](drop_lifecycle.md) | Bila dan bagaimana `drop` berjalan |

---

# 📋 Rujukan Pantas — Move vs Copy

## Carta Ringkas

```text
Ada impl Drop?                       ya → MOVE (E0184 jika cuba Copy)
Ada medan bukan Copy?                ya → MOVE (E0204 jika cuba Copy)
Ada #[derive(Clone, Copy)]?       tidak → MOVE (lalai untuk struct/enum)
                                     ya → COPY
Tidak pasti?   fn mesti_copy<T: Copy>() {}   mesti_copy::<JenisSaya>();
```

## Jadual Jenis

| Copy | Move |
|---|---|
| integer, float, `bool`, `char`, `()` | `String`, `Vec<T>`, `HashMap<K, V>` |
| `&T`, `fn(..) -> ..` | `&mut T` |
| `[T; N]`, tuple, `Option<T>` jika ahlinya `Copy` | `[T; N]`, tuple, `Option<T>` jika ada ahli bukan `Copy` |
| struct/enum dengan `derive(Clone, Copy)` | struct/enum tanpa derive itu |
| closure yang tangkapannya semua `Copy` | closure yang memiliki `String`, `Vec`, atau memegang `&mut` |
| | `Box`, `Rc`, `Arc`, `File`, `MutexGuard`, `Range` |

---

*Move semantics: bait yang sama, pemilik yang jelas.* 🦀
