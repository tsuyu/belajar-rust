# 🔗 References & Lifetimes dalam Rust — Beginner to Advanced

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md)
>
> 🎯 **Anda akan boleh:**
> - guna slice `&str` dan `&[T]`
> - tulis anotasi lifetime pada fungsi dan struct
> - faham peraturan elision dan `'static`
> - baca dan betulkan 5 ralat lifetime yang paling biasa
>
> ➡️ **Seterusnya:** [String vs &str](strings.md) · 🔗 **Berkaitan:** [Ownership](ownership.md), [Smart Pointers](smart_pointers.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk: slice (`&str`, `&[T]`), anotasi lifetime `'a` pada
> fungsi, struct dan `impl`, peraturan elision, `'static`, variance, HRTB dan NLL.
> Asas borrow (`&` dan `&mut`, peraturan pinjam) diterangkan sekali sahaja dalam
> [Ownership](ownership.md#bab-7-borrow--pinjam-dengan--); perbezaan `String` vs `&str`
> dari sudut pemilikan teks ada dalam [String vs &str](strings.md). Bab ini menjawab
> soalan seterusnya: **berapa lama sesuatu reference sah, dan bagaimana kita memberitahu
> compiler?**

---

## 🎬 Senario: Laporan yang Menunjuk ke Fail yang Sudah Ditutup

Sistem log audit membaca fail teks ke dalam `String`, kemudian mencari baris yang
mengandungi `ERROR`. Versi pertama berfungsi sempurna dalam ujian kerana menggunakan
literal:

```rust,ignore
let baris = cari_baris("ERROR: fail tiada", "ERROR");
```

Kemudian data sebenar datang daripada fail:

```rust,ignore
fn baca_laporan() -> String { ... }

let baris = cari_baris(&baca_laporan(), "ERROR");
println!("{baris}");
```

Tiga perkara berlaku serentak:

```text
1. baca_laporan() memulangkan String sementara
2. cari_baris meminjam &str daripada String itu dan memulangkan &str
3. String sementara di-drop di hujung penyataan — baris kini dangling (E0716)
```

Versi struct pula cuba menyimpan `&str` ke `String` tempatan dalam `Dokumen` lalu
memulangkannya keluar fungsi. Compiler menolak dengan E0515: nilai yang dipinjam tidak
hidup selama struct itu.

Bab ini menunjukkan cara membaca ralat tersebut dan memilih reka bentuk:

- **pinjam** (`&'a str`) jika pemilik data hidup lebih lama daripada pembaca;
- **simpan `String` sendiri** jika data perlu hidup lebih lama daripada pemanggil;
- atau ubah tanda tangan supaya compiler tahu hubungan lifetime dengan `<'a>`.

## 🤔 Fikir Dulu

Cuba jawab sebelum membaca. Jawapan ada dalam bab ini.

1. `fn terpanjang(a: &str, b: &str) -> &str` — kenapa compiler tidak boleh meneka sama ada
   hasilnya meminjam `a` atau `b`?
2. Jika fungsi ditulis `fn f<'a>(a: &'a str, b: &'a str) -> &'a str`, adakah `'a` bermaksud
   `a` dan `b` mesti hidup selama tempoh yang **sama**?
3. Bolehkah `fn f(s: &str) -> &str` ditulis tanpa `'a`? Kenapa?
4. Kenapa `let r = &String::from("hello")` boleh compile, tetapi
   `let r: &str = String::from("hello").as_str();` gagal dengan E0716?

<details>
<summary>💡 Petunjuk</summary>

1. Compiler tidak menjalankan `if` semasa compile; ia hanya nampak dua input yang mungkin.
2. Fikir "sekurang-kurangnya selama `'a`", bukan "sama".
3. Lihat [Peraturan Elision](#tiga-peraturan-elision).
4. Satu melibatkan *temporary lifetime extension*; satu lagi meminjam sementara yang
   di-drop pada akhir penyataan. Lihat [Di Bawah Tabir](#-di-bawah-tabir-apa-compiler-sebenarnya-buat).
</details>

---

## 🗺️ Visual: Di Mana Reference Boleh Hidup

```text
SATU SCOPE, DUA LIFETIME:

fn main() {                                  // ─┐
    let a = String::from("panjang");         //  │ 'a (a hidup)
    let hasil;                               //  │
    {                                        //  │
        let b = String::from("pendek");      //  │       ─┐ 'b (b hidup)
        hasil = terpanjang(&a, &b);          //  │        │
        println!("{hasil}");                 //  │        │ guna hasil
    }                                        //  │       ─┘ b di-drop
    // println!("{hasil}"); // ❌ E0597       //  │
}                                            // ─┘ a di-drop

Kenapa terpanjang perlu <'a>?
  fn terpanjang<'a>(a: &'a str, b: &'a str) -> &'a str
  'a = lifetime yang LEBIH PENDEK antara a dan b.
  Bukan "a dan b hidup sama lama".

TIGA SOALAN SEBELUM MENULIS LIFETIME:
  1. Ada reference dalam output?           tidak → tiada anotasi perlu
  2. Output meminjam daripada input mana?  satu → ikat output pada input itu
  3. Ada &self?                            ya → output ikut lifetime self (Rule 3)

JENIS REFERENCE → LIFETIME:
  &T          → covariant dalam 'a dan T: reference lebih panjang boleh dipendekkan
  &mut T      → covariant dalam 'a, INVARIANT dalam T: T tidak boleh ditukar jenis/lifetime
  &'static T  → reference sah sepanjang program
  T: 'static  → T tidak menyimpan pinjaman bukan-static (String ya; &String tempatan tidak)
```

## 📚 Analogi: Slip Pinjaman Perpustakaan

| Dalam Rust | Dalam perpustakaan |
|---|---|
| Nilai `String` | Buku fizikal di rak |
| Reference `&String` | Nombor rujukan buku: "buku di rak A3" |
| Lifetime `'a` | Tempoh buku itu masih di rak; slip pinjaman sah selama itu |
| `&'a str` | Slip yang bertulis "sah selama tempoh `'a`" |
| `'static` | Buku rujukan yang tidak pernah dibuang sepanjang perpustakaan dibuka |
| Struct `Dokumen<'a>` | Kad indeks yang menyimpan nombor rujukan buku, bukan menyalin bukunya |
| `T: 'static` | Benda yang tidak mengandungi nombor rujukan buku pinjaman; boleh disimpan selama-lamanya walaupun kita sendiri yang membuangnya |

Lifetime bukan "pemasa" yang berjalan semasa program. Ia **kontrak semasa compile**:
compiler memastikan tiada slip pinjaman digunakan selepas buku dikembalikan ke rak.
Kad indeks dengan dua buku berlainan (`Dokumen<'a, 'b>`) mencatat tempoh setiap buku;
ia boleh dipinjam secara berasingan mengikut tempoh masing-masing, tetapi kad itu sendiri
hanya boleh digunakan selagi kedua-dua tempoh masih aktif.

---

## Peta Pembelajaran

```text
Bab 1  → Ulang Kaji: Borrow dalam 5 Minit
Bab 2  → Dari Borrow ke Lifetime
Bab 3  → Slice References
Bab 4  → Lifetime Annotations Asas
Bab 5  → Lifetime dalam Fungsi
Bab 6  → Lifetime dalam Struct
Bab 7  → Lifetime Elision Rules
Bab 8  → Static Lifetime & 'static Bound
Bab 9  → Advanced Lifetime Patterns
🔬     → Di Bawah Tabir: apa compiler sebenarnya buat
🧪     → Dari Salah ke Betul: 5 ralat lifetime biasa
❓     → Apa Jadi Kalau…?
🏗️     → Makmal: Text Analyser — Pinjam, Jangan Salin
🏆     → Cabaran · ✅ Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan
```

---

# BAB 1: Ulang Kaji — Borrow dalam 5 Minit 🔗

> Asas borrow diterangkan sekali sahaja dalam [Ownership](ownership.md):
> [Borrow dengan &](ownership.md#bab-7-borrow--pinjam-dengan--),
> [&mut](ownership.md#bab-8-mutable-borrow--mut-),
> [Peraturan Borrow](ownership.md#peraturan-borrow) dan
> [Dangling Reference](ownership.md#bab-9-dangling-reference-). Baca di sana dulu jika
> konsep di bawah belum jelas.

| Konsep | Ringkasan |
|---|---|
| `&T` | Pinjam untuk baca. Banyak `&T` boleh wujud serentak |
| `&mut T` | Pinjam untuk ubah. Hanya satu, dan tiada `&T` lain serentak |
| `*r` | Dereference: akses nilai di sebalik reference (selalunya automatik untuk method dan `println!`) |
| NLL | Pinjaman tamat pada guna terakhir, bukan di hujung skop (sejak Rust 2018) |
| Dangling | Reference tidak boleh hidup lebih lama daripada data: compiler tolak |

Bab ini bermula dari situ dan menjawab soalan seterusnya: **bagaimana compiler tahu
berapa lama sesuatu reference sah**, dan bila anda perlu memberitahunya sendiri dengan
lifetime `'a`.

## 🧠 Brain Teaser #1

Mengapa kod ini tidak compile?

```rust,compile_fail,E0502
fn main() {
    let mut s = String::from("hello");

    let r1 = &s;       // pinjam immutable
    let r2 = &s;       // pinjam immutable lagi

    s.push_str(", world"); // ubah s

    println!("{} {}", r1, r2); // guna r1 dan r2
}
```

<details>
<summary>👀 Jawapan</summary>

**Error:** Cannot borrow `s` as mutable because it is also borrowed as immutable.

```
  let r1 = &s;           // r1 borrow immutable s
  let r2 = &s;           // r2 borrow immutable s
  s.push_str(...);       // Cuba ubah s — tapi r1 dan r2 masih aktif!
  println!("{}", r1);    // r1 masih guna s di sini
```

Peraturan: Tidak boleh ada `&mut` borrow semasa ada `&` borrow yang masih aktif.

**Penyelesaian:** Pastikan immutable borrows selesai sebelum buat mutable borrow:

```rust,noplayground
let mut s = String::from("hello");

let r1 = &s;
let r2 = &s;
println!("{} {}", r1, r2); // r1, r2 selesai di sini

s.push_str(", world");     // OK — tiada borrow aktif
println!("{}", s);
```

Sejak Rust 2018: Non-Lexical Lifetimes (NLL) — borrow berakhir pada **guna terakhir**, bukan hujung skop!
</details>

---

# BAB 2: Dari Borrow ke Lifetime 📏

## Dangling Reference — Rust Cegah!

```rust
// ❌ Ini tidak compile — dangling reference!
// fn buat_dangling() -> &String {
//     let s = String::from("hello");
//     &s   // return reference ke s
// }        // s di-drop di sini! reference tunjuk ke TIADA APA!

// ✔ Betul — return owned value
fn buat_string() -> String {
    let s = String::from("hello");
    s  // pindah ownership keluar, tidak drop
}

// ✔ Betul — reference hidup selagi data hidup
fn ambil_ref<'a>(s: &'a str) -> &'a str {
    s  // return reference yang sama — lifetime sama
}

fn main() {
    let s = buat_string();
    println!("{}", s);

    let teks = String::from("world");
    let r = ambil_ref(&teks);
    println!("{}", r); // r valid — teks masih hidup
}
```

> 💡 Perhatikan `ambil_ref<'a>` di atas: itulah **anotasi lifetime** pertama anda. Ia
> berkata "reference yang dipulangkan hidup selama input `s`". Bab 4 menerangkannya
> dengan terperinci.

---

## Copy Types vs Reference

```rust
fn main() {
    // Copy types (i32, f64, bool, char, dll)
    // — auto-copy, tidak perlu &
    let x = 5;
    let y = x;       // COPY, bukan move
    println!("{} {}", x, y); // kedua-dua masih valid!

    fn kuasa_dua(n: i32) -> i32 { n * n } // ambil copy, bukan borrow
    let hasil = kuasa_dua(x);
    println!("{}² = {}", x, hasil); // x masih valid!

    // Non-Copy types (String, Vec, dll)
    // — perlu & atau clone untuk tidak lose ownership
    let v = vec![1, 2, 3];

    fn jumlah_v(v: &Vec<i32>) -> i32 { v.iter().sum() } // borrow
    let j = jumlah_v(&v);
    println!("Jumlah: {}, v masih ada: {:?}", j, v);

    // Atau guna slice (lebih idiomatik):
    fn jumlah_s(v: &[i32]) -> i32 { v.iter().sum() }
    println!("Jumlah: {}", jumlah_s(&v));
}
```

---

# BAB 3: Slice References 🍕

## String Slice — &str

> `&str` ialah pinjaman kepada teks UTF-8 yang dimiliki orang lain (literal, `String`, atau
> slice lain). Perbezaan penuh `String` vs `&str` dan kenapa `s[0]` tidak dibenarkan ada
> dalam [String vs &str](strings.md).

```
String:           [ H | e | l | l | o |   | W | o | r | l | d ]
                    0   1   2   3   4   5   6   7   8   9  10

&s[0..5] = "Hello"    ← slice dari index 0 hingga 4
&s[6..11] = "World"   ← slice dari index 6 hingga 10
&s[..]    = "Hello World" ← seluruh string
```

```rust
fn main() {
    let s = String::from("Hello World");

    // Buat string slice
    let hello = &s[0..5];   // "Hello"
    let world = &s[6..11];  // "World"
    let semua = &s[..];     // "Hello World"
    let akhir = &s[6..];    // "World"
    let awal  = &s[..5];    // "Hello"

    println!("{} {} {}", hello, world, semua);

    // &str — string literal ADALAH slice!
    let literal: &str = "Hello, Rust!"; // simpan dalam binary, always valid

    // Fungsi yang terima &str boleh terima &String (auto-coerce)
    fn pertama_perkataan(s: &str) -> &str {
        let bytes = s.as_bytes();
        for (i, &b) in bytes.iter().enumerate() {
            if b == b' ' { return &s[..i]; }
        }
        &s[..]
    }

    let s1 = String::from("hello world");
    let s2 = "goodbye moon";

    println!("{}", pertama_perkataan(&s1)); // "hello" — &String → &str
    println!("{}", pertama_perkataan(s2));  // "goodbye" — &str terus
    println!("{}", pertama_perkataan("hi there")); // literal
}
```

---

## Array & Vec Slices

```rust
fn main() {
    let arr = [1, 2, 3, 4, 5];
    let v   = vec![10, 20, 30, 40, 50];

    // Array slice
    let bahagian: &[i32] = &arr[1..4]; // [2, 3, 4]
    println!("{:?}", bahagian);

    // Vec slice
    let tiga_pertama: &[i32] = &v[..3]; // [10, 20, 30]
    println!("{:?}", tiga_pertama);

    // Fungsi yang terima slice — berfungsi untuk array DAN vec!
    fn jumlah(data: &[i32]) -> i32 {
        data.iter().sum()
    }

    println!("Array sum: {}", jumlah(&arr));          // 15
    println!("Vec sum:   {}", jumlah(&v));             // 150
    println!("Slice sum: {}", jumlah(&arr[1..4]));     // 9
    println!("Slice sum: {}", jumlah(&v[2..]));        // 90

    // Mutable slice
    let mut nums = vec![3, 1, 4, 1, 5];
    let bahagian_mut: &mut [i32] = &mut nums[1..4];
    bahagian_mut.sort();
    println!("{:?}", nums); // [3, 1, 1, 4, 5]
}
```

---

## 🧠 Brain Teaser #2

Kenapa fungsi ini tidak compile, dan bagaimana betulkan?

```rust,compile_fail,E0597
fn pertama_perkataan(s: &str) -> &str {
    s.split_whitespace().next().unwrap_or("")
}

fn main() {
    let hasil;
    {
        let teks = String::from("hello world");
        hasil = pertama_perkataan(&teks);
    } // teks di-drop di sini!
    println!("{}", hasil); // dangling!
}
```

<details>
<summary>👀 Jawapan</summary>

**Error:** `teks` does not live long enough — `hasil` digunakan selepas `teks` di-drop.

Fungsi `pertama_perkataan` sendiri sah: elision mengikat output kepada input `s`. Masalahnya
dalam `main`: `hasil` menyimpan pinjaman ke `teks`, tetapi `teks` di-drop sebelum `hasil`
digunakan.

**Penyelesaian 1:** Kekalkan `teks` dalam scope yang sama dengan penggunaan `hasil`:

```rust,ignore
fn main() {
    let teks = String::from("hello world");
    let hasil = pertama_perkataan(&teks);
    println!("{}", hasil); // ✔ teks masih hidup!
}
```

**Penyelesaian 2:** Return owned `String` bukan reference:
```rust
fn pertama_perkataan(s: &str) -> String {
    s.split_whitespace().next().unwrap_or("").to_string()
}

fn main() {
    let hasil;
    {
        let teks = String::from("hello world");
        hasil = pertama_perkataan(&teks); // owned String, tidak bergantung pada teks
    }
    println!("{}", hasil); // ✔ hasil adalah String sendiri
}
```
</details>

---

# BAB 4: Lifetime Annotations Asas ⏳

## Bila Perlu Lifetime Annotation?

```
Bila compiler tidak boleh tahu lifetime sendiri:

  fn terpanjang(s1: &str, s2: &str) -> &str {
      // Compiler tanya: return &str ini tunjuk ke s1 atau s2?
      // Lifetime return bergantung pada RUNTIME — compiler tidak tahu!
      if s1.len() > s2.len() { s1 } else { s2 }
  }

  ERROR: missing lifetime specifier

Penyelesaian — beritahu compiler hubungan lifetime:

  fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str {
      if s1.len() > s2.len() { s1 } else { s2 }
  }

  'a = "output hidup sekurang-kurangnya selama input yang paling pendek"
```

---

## Lifetime Annotations dalam Fungsi

```rust
// 'a = nama lifetime (konvensyen: huruf kecil, biasanya 'a, 'b, 'c)
fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str {
    if s1.len() > s2.len() {
        s1
    } else {
        s2
    }
}

fn main() {
    let s1 = String::from("panjang sekali");
    let hasil;

    {
        let s2 = String::from("xyz");
        hasil = terpanjang(s1.as_str(), s2.as_str());
        println!("Terpanjang: {}", hasil);
        // ✔ OK — s1 dan s2 kedua-duanya hidup dalam scope ini
    }

    // Ini TIDAK BOLEH:
    // let hasil;
    // {
    //     let s2 = String::from("xyz");
    //     hasil = terpanjang(s1.as_str(), s2.as_str());
    // } // s2 mati!
    // println!("{}", hasil); // ERROR: s2 tidak hidup cukup lama

    // Contoh mudah — return reference ke satu sahaja
    fn pertama<'a>(s1: &'a str, _s2: &str) -> &'a str {
        s1 // sentiasa return s1, lifetime hanya perlu match s1
    }

    let a = String::from("hello");
    let b = String::from("world");
    let r = pertama(&a, &b);
    println!("{}", r);
}
```

---

## Apa 'a Sebenarnya Bermaksud?

```
fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str

Maksudnya:
  "Ada suatu lifetime 'a.
   s1 akan hidup sekurang-kurangnya selama 'a.
   s2 akan hidup sekurang-kurangnya selama 'a.
   Return value akan hidup selama 'a.

   'a = lifetime yang LEBIH PENDEK antara s1 dan s2."

Bukan bermaksud s1 dan s2 mesti ada lifetime yang SAMA.
Bermaksud return value tidak boleh hidup LEBIH LAMA dari mana-mana input.
```

```rust,compile_fail,E0597
fn main() {
    let s1 = String::from("lama");  // lifetime: 'seluruh main'

    let hasil = {
        let s2 = String::from("cd"); // lifetime: 'dalam scope ini sahaja'
        terpanjang(s1.as_str(), s2.as_str())
        // 'a = lifetime s2 (yang lebih pendek)
        // hasil mesti tidak hidup lebih dari s2
    };
    // 'a berakhir di sini (s2 drop), jadi hasil pun tidak valid
    //
    // ❌ Kod ini TIDAK compile — walaupun `hasil` belum digunakan:
    //    error[E0597]: `s2` does not live long enough
    // Rujukan yang mungkin tunjuk ke s2 cuba "keluar" dari blok tempat s2 mati.
}

fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str {
    if s1.len() > s2.len() { s1 } else { s2 }
}
```

---

# BAB 5: Lifetime dalam Fungsi 🔧

## Pelbagai Lifetime Parameters

```rust
// Dua input, dua lifetime berbeza — output hanya bergantung pada s1
fn pilih_pertama<'a, 'b>(s1: &'a str, _s2: &'b str) -> &'a str {
    s1 // sentiasa s1; 'b tidak perlu sama dengan 'a
}

// Kalau output boleh datang dari s1 ATAU s2, kedua-duanya perlu hidup
// selama lifetime output 'a. Bound 'b: 'a bermaksud s2 hidup sekurang-
// kurangnya selama 'a (diterangkan dalam Bab 9).
fn pilih<'a, 'b: 'a>(s1: &'a str, s2: &'b str, guna_s1: bool) -> &'a str {
    if guna_s1 { s1 } else { s2 }
}

fn main() {
    let lama = String::from("ini lebih panjang");
    let hasil;

    {
        let pendek = String::from("ab");
        // s1 = lama ('a), s2 = pendek ('b) — output &'a masih sah selepas blok
        hasil = pilih_pertama(lama.as_str(), pendek.as_str());

        // pilih memulangkan s2 ('b) yang boleh dipendekkan ke 'a:
        let pendekkan = pilih(pendek.as_str(), lama.as_str(), false);
        println!("Dalam blok: {pendekkan}");
    } // pendek drop, tetapi hasil meminjam lama — masih sah

    println!("{}", hasil); // ✔ "ini lebih panjang"
}
```

---

## Lifetime dengan Generic Types

```rust
use std::fmt::Display;

// Gabungan lifetime + generic + trait bound
fn cetak_jika_panjang<'a, T>(
    x:        &'a str,
    y:        &'a str,
    tambahan: T,
) -> &'a str
where
    T: Display,
{
    println!("Tambahan: {}", tambahan);
    if x.len() > y.len() { x } else { y }
}

fn main() {
    let s1 = String::from("hello world");
    let s2 = String::from("hi");

    let hasil = cetak_jika_panjang(
        s1.as_str(),
        s2.as_str(),
        42,  // T = i32
    );
    println!("Terpanjang: {}", hasil);
}
```

---

## 🧠 Brain Teaser #3

Ada berapa banyak lifetime annotation yang diperlukan untuk fungsi ini? Kenapa?

```rust,compile_fail,E0106
fn tiga_fungsi_berbeza() {
    // Fungsi 1: ambil satu &str, return &str
    fn satu(s: &str) -> &str {
        s
    }

    // Fungsi 2: ambil dua &str, return &str (bergantung pada kedua-dua)
    fn dua(s1: &str, s2: &str) -> &str {
        if s1.len() > s2.len() { s1 } else { s2 }
    }

    // Fungsi 3: ambil dua &str, return void (tidak return reference)
    fn tiga(s1: &str, s2: &str) {
        println!("{} {}", s1, s2);
    }
}
```

<details>
<summary>👀 Jawapan</summary>

- **Fungsi 1:** `0` lifetime annotation diperlukan!
  → Lifetime Elision Rule: satu input reference = auto-apply lifetime ke output.
  Compiler faham: output bergantung pada input.

- **Fungsi 2:** `1` lifetime annotation diperlukan (`<'a>`)!
  → Compiler tidak boleh tahu output bergantung pada s1 atau s2.
  Kena explicit: `fn dua<'a>(s1: &'a str, s2: &'a str) -> &'a str`

- **Fungsi 3:** `0` lifetime annotation diperlukan!
  → Tiada reference dalam output, tiada ambiguiti.
  Compiler tidak perlu tahu hubungan lifetime.

**Peraturan mudah:** Lifetime annotation manual diperlukan bila output mengandungi reference
yang tidak dapat dipautkan oleh elision — contohnya dua input reference tanpa `&self` atau
`&mut self`. Kalau ada `&self`, Peraturan 3 sudah memautkan output kepada `self`.
</details>

---

# BAB 6: Lifetime dalam Struct 🏗️

## Struct yang Menyimpan References

```rust
// Struct yang simpan &str — perlu lifetime!
#[derive(Debug)]
struct Petikan<'a> {
    kata:   &'a str,  // pinjam string dari luar
    penulis: &'a str,
}

impl<'a> Petikan<'a> {
    fn baru(kata: &'a str, penulis: &'a str) -> Self {
        Petikan { kata, penulis }
    }

    fn papar(&self) {
        println!("\"{}\" — {}", self.kata, self.penulis);
    }

    // Return reference dari struct — lifetime method
    fn kata_pertama(&self) -> &str {
        self.kata.split_whitespace().next().unwrap_or("")
        // Lifetime elision: input &self, output auto-tied ke &self lifetime
    }
}

fn main() {
    let novel = String::from(
        "Buku ni sangat best. Saya suka membaca."
    );
    let penulis = String::from("Ali Ahmad");

    // Petikan simpan &str yang menunjuk ke novel dan penulis
    let petikan = Petikan::baru(
        novel.split('.').next().expect("Perlu ada titik"),
        &penulis,
    );

    petikan.papar();
    println!("Kata pertama: {}", petikan.kata_pertama());

    // Petikan meminjam novel. Selepas novel di-drop, petikan tidak boleh DIGUNAKAN lagi!
    drop(novel);

    // println!("{:?}", petikan); // ❌ ralat borrow: novel sudah di-drop
}
```

> 💡 **Kenapa `drop(novel)` sendiri dibenarkan?** `Petikan` tidak mempunyai `Drop` yang
> membaca `novel`; pinjaman yang tersimpan dalam `petikan` tamat pada penggunaan terakhir
> (NLL). Selepas `drop(novel)`, sebarang cubaan membaca `petikan.kata` akan ditolak kerana
> ia akan menggunakan reference selepas pemiliknya mati. Compiler menyemak **penggunaan**,
> bukan sekadar kewujudan pemboleh ubah dalam scope.

---

## Struct dengan Multiple Lifetimes

```rust
// Dua bahagian dengan lifetime berbeza
#[derive(Debug)]
struct Teks<'a, 'b> {
    kepala: &'a str,  // bahagian pertama
    ekor:   &'b str,  // bahagian kedua — boleh dari sumber berbeza!
}

impl<'a, 'b> Teks<'a, 'b> {
    fn gabung(&self) -> String {
        format!("{} {}", self.kepala, self.ekor)
    }
}

fn main() {
    let s1 = String::from("Hello");

    let kepala_sahaja: &str;
    {
        let s2 = String::from("World");
        let teks = Teks {
            kepala: &s1,   // lifetime 'a = lifetime s1
            ekor:   &s2,   // lifetime 'b = lifetime s2
        };
        println!("{}", teks.gabung()); // ✔ kedua-dua s1, s2 masih hidup

        // Salin rujukan `kepala` keluar — ia hanya terikat pada 'a (s1)
        kepala_sahaja = teks.kepala;
    } // s2 drop — `teks` sendiri TIDAK boleh digunakan selepas ini

    // println!("{}", teks.kepala); // ❌ teks masih pegang &s2 — keseluruhan struct tak sah
    println!("{}", kepala_sahaja);  // ✔ s1 masih hidup
    // Faedah dua lifetime: kalau struct guna SATU 'a untuk kedua-dua medan,
    // `kepala_sahaja` akan terikat pada s2 juga — dan baris di atas akan error.
}
```

---

## Lifetime dalam impl Block

```rust
#[derive(Debug)]
struct Parser<'a> {
    input: &'a str,
    posisi: usize,
}

impl<'a> Parser<'a> {
    fn baru(input: &'a str) -> Self {
        Parser { input, posisi: 0 }
    }

    // Return &str yang bergantung pada 'input' — tied ke 'a lifetime struct
    fn seterusnya_perkataan(&mut self) -> Option<&'a str> {
        let mula = self.posisi;
        while self.posisi < self.input.len() {
            if self.input.as_bytes()[self.posisi] == b' ' {
                let perkataan = &self.input[mula..self.posisi];
                self.posisi += 1;
                return Some(perkataan);
            }
            self.posisi += 1;
        }
        if mula < self.input.len() {
            Some(&self.input[mula..])
        } else {
            None
        }
    }
}

fn main() {
    let teks = String::from("hello world rust programming");
    let mut parser = Parser::baru(&teks);

    while let Some(perkataan) = parser.seterusnya_perkataan() {
        println!("Perkataan: '{}'", perkataan);
    }
}
```

---

# BAB 7: Lifetime Elision Rules 🧹

## Tiga Peraturan Elision

```
Lifetime Elision = compiler auto-tambah lifetime annotation
                   mengikut peraturan, tidak perlu tulis manual

Peraturan 1 — SETIAP input reference dapat lifetime berbeza:
  fn f(s: &str, t: &str)
  →  fn f<'a, 'b>(s: &'a str, t: &'b str)

Peraturan 2 — Kalau ada SATU input lifetime, output dapat lifetime yang sama:
  fn f(s: &str) -> &str
  →  fn f<'a>(s: &'a str) -> &'a str

Peraturan 3 — Kalau ada &self atau &mut self, output dapat lifetime self:
  fn kaedah(&self, s: &str) -> &str
  →  fn kaedah<'a, 'b>(&'a self, s: &'b str) -> &'a str
```

```rust
// Semua contoh di bawah TIDAK perlu annotation manual:

// Peraturan 2: satu input → output tied ke input
fn pertama_bait(s: &str) -> &str {
    s.split_whitespace().next().unwrap_or("")
}

// Peraturan 3: method dengan &self → output tied ke self
struct Teks { isi: String }
impl Teks {
    fn perwakilan(&self, _tambah: &str) -> &str {
        // Output &str bergantung pada &self, bukan _tambah
        // Compiler tahu ini kerana ada &self — Peraturan 3
        self.isi.as_str()
    }
}

// Perlu annotation — dua input &str, output &str (ambiguiti)
fn gabung_pendek<'a>(s1: &'a str, s2: &str) -> &'a str {
    // Explicitly: return bergantung pada s1 sahaja
    &s1[..s1.len().min(3)]
}

fn main() {
    let t = Teks { isi: String::from("hello") };
    let tambahan = String::from("world");
    let hasil = t.perwakilan(&tambahan);
    println!("{}", hasil);
}
```

---

# BAB 8: Static Lifetime & 'static Bound ♾️

## 'static — Hidup Selama Program

```rust
fn main() {
    // String literals = 'static — disimpan dalam binary
    let s: &'static str = "Hello, world!";

    // 'static lifetime bermaksud data hidup selama program jalan
    static PESAN: &str = "Selamat datang ke BAYU!";
    println!("{}", PESAN);

    // Fungsi yang return 'static
    fn nama_versi() -> &'static str {
        "v2.1.0"  // literal — 'static
    }
    println!("Versi: {}", nama_versi());

    // 'static dalam Box
    let s: Box<dyn std::fmt::Display + 'static> = Box::new(42);
    println!("{}", s);
}
```

---

## 'static Bound dalam Generics

```rust
use std::thread;

// T: 'static bermaksud T tidak mengandungi reference dengan lifetime pendek
// (boleh selamat digunakan dalam thread yang mungkin hidup lama)
fn jalankan_dalam_thread<T: std::fmt::Debug + Send + 'static>(val: T) {
    thread::spawn(move || {
        println!("Thread: {:?}", val);
    }).join().unwrap();
}

fn main() {
    // i32 adalah 'static (tiada reference)
    jalankan_dalam_thread(42i32);

    // String adalah 'static (owned, tiada borrowed reference)
    jalankan_dalam_thread(String::from("hello"));

    // Vec<i32> adalah 'static
    jalankan_dalam_thread(vec![1, 2, 3]);

    // &str literal adalah 'static
    jalankan_dalam_thread("literal str");

    // &String TIDAK 'static — bergantung pada String luar
    // let s = String::from("borrowed");
    // jalankan_dalam_thread(&s); // ERROR! &s tidak 'static
}
```

> ⚠️ **Dua maksud `'static` yang sering dikelirukan:**
> - `&'static T` — reference yang sah sepanjang program (literal, `static`, atau data yang
>   di-*leak*).
> - `T: 'static` — **bound** yang bermaksud `T` tidak menyimpan pinjaman daripada lifetime
>   yang lebih pendek. `String` memenuhi `T: 'static` walaupun ia dimiliki dan di-drop pada
>   runtime; `&s` tempatan tidak memenuhinya. Bound ini tidak bermaksud nilai hidup
>   selama-lamanya.

---

## 🧠 Brain Teaser #4

Apakah perbezaan antara `&'static str` dan `String`?

```rust
fn main() {
    let a: &'static str = "hello";   // A
    let b: String       = String::from("hello");  // B

    // Bila A lebih sesuai?
    // Bila B lebih sesuai?
}
```

<details>
<summary>👀 Jawapan</summary>

```
&'static str:
  ✔ Data simpan dalam binary program
  ✔ Sangat laju (tiada heap allocation)
  ✔ Boleh share merentasi thread tanpa clone
  ✔ Sesuai untuk: literal, const, static values
  ✘ Tidak boleh diubah
  ✘ Tidak boleh dibina semasa runtime

String:
  ✔ Boleh dibina/diubah semasa runtime
  ✔ Boleh tambah, tukar, padam kandungan
  ✔ Sesuai untuk: user input, generated strings, dynamic content
  ✘ Heap allocation (sedikit lebih lambat)
  ✘ Perlu clone untuk share

Panduan:
  "Nilai akan selalu sama, tahu semasa compile?" → &'static str
  "Nilai bergantung pada runtime atau perlu diubah?" → String
```
</details>

---

# BAB 9: Advanced Lifetime Patterns 🎯

## Variance — Covariant vs Contravariant vs Invariant

Variance menjawab soalan: bila reference dengan lifetime **lebih panjang** boleh
digunakan di tempat yang meminta lifetime **lebih pendek**?

| Jenis | Variance | Maksud ringkas |
|---|---|---|
| `&'a T` | covariant dalam `'a` dan `T` | `&'static T` boleh dipendekkan kepada `&'short T` |
| `&'a mut T` | covariant dalam `'a`, **invariant dalam `T`** | `T` di sebalik `&mut` tidak boleh ditukar lifetime/ jenis |
| `fn(&'a str)` | contravariant dalam `'a` | fungsi yang menerima reference lebih pendek boleh menggantikan fungsi yang dijangka menerima reference lebih panjang |

```rust
// &'static str boleh dipendekkan kepada &'short str (covariant dalam 'a)
fn panjang(s: &str) -> usize {
    s.len()
}

fn main() {
    let s: &'static str = "hello";
    println!("{}", panjang(s)); // &'static str → &str

    let milik = String::from("world");
    let r: &str = milik.as_str();
    println!("{r}");
}
```

**Invariant dalam `T`:** `&mut &'static str` tidak boleh ditukar menjadi `&mut &'short str`.
Kalau dibenarkan, fungsi boleh menulis `&'short str` ke dalam pemboleh ubah yang diisytiharkan
`'static`, lalu meninggalkan reference dangling selepas nilai pendek di-drop:

```rust,compile_fail,E0597
fn simpan<'a>(slot: &mut &'a str, nilai: &'a str) {
    *slot = nilai;
}

fn main() {
    let mut aman: &'static str = "selamanya";
    {
        let sains = String::from("sementara");
        simpan(&mut aman, sains.as_str());
    }
    println!("{aman}");
}
```

---

## Higher-Ranked Trait Bounds (HRTB)

`for<'a>` dibaca "untuk **setiap** lifetime `'a`". Ia diperlukan bila fungsi atau closure
mesti berfungsi untuk sebarang pinjaman yang diberikan pemanggil, bukan terikat pada satu
lifetime tertentu.

```rust
// for<'a> — "untuk SEMUA lifetime 'a"
// Berguna bila closure perlu berfungsi dengan pelbagai lifetime

fn guna_closure<F>(f: F, s: &str)
where
    F: for<'a> Fn(&'a str) -> &'a str,
    // Bermaksud: F boleh terima &str dengan MANA-MANA lifetime
{
    println!("{}", f(s));
}

fn main() {
    guna_closure(|s| s, "hello");
    guna_closure(|s| &s[..3], "goodbye"); // "goo"

    // Contoh lebih praktikal — sort dengan comparator
    let mut v = vec!["banana", "apple", "cherry"];
    v.sort_by(|a: &&str, b: &&str| a.cmp(b));
    println!("{:?}", v);
}
```

---

## Lifetime Subtyping

```rust
// 'b: 'a — 'b hidup sekurang-kurangnya selama 'a
// Baca: "'b outlives 'a"

fn pilih<'a, 'b: 'a>(
    s1: &'a str,
    s2: &'b str,
    guna_s1: bool,
) -> &'a str {
    if guna_s1 {
        s1
    } else {
        s2 // ✔ OK: &'b str boleh dipendekkan ke &'a str kerana 'b: 'a
    }
}

fn main() {
    let lama = String::from("ini hidup paling lama");
    let hasil;

    {
        let pendek = String::from("pendek");
        // s1 = pendek ('a), s2 = lama ('b), dan 'b: 'a kerana lama outlives pendek.
        // Nilai pulangan bertipe &'a (terikat pada pendek), walaupun datanya dari lama.
        hasil = pilih(pendek.as_str(), lama.as_str(), false);
        println!("{hasil}");
    }

    // println!("{hasil}"); // ❌ E0597: 'a (pendek) sudah tamat
}
```

---

## NLL — Non-Lexical Lifetimes

```rust
fn main() {
    let mut data = vec![1, 2, 3];

    // Tanpa NLL (Rust lama), ini TIDAK compile:
    // Borrow dianggap aktif sehingga HUJUNG scope
    let r = &data[0];          // borrow start
    println!("r = {}", r);     // last use of r
    // Dengan NLL: borrow BERAKHIR di sini (selepas last use)

    data.push(4);              // ✔ OK dengan NLL! r tidak aktif lagi
    println!("{:?}", data);

    // Contoh lebih kompleks
    let mut s = String::from("hello");
    let kata = s.split_whitespace().next().unwrap_or(""); // &str borrow s
    println!("{}", kata);  // last use of kata

    s.push_str(" world"); // ✔ OK selepas last use kata
    println!("{}", s);
}
```

---

# 🔬 Di Bawah Tabir: Apa Compiler Sebenarnya Buat

Lifetime annotations **hanya wujud semasa semakan**. Tiada nilai masa, tiada bendera, dan
tiada semakan semasa runtime disimpan dalam reference. Selepas borrow checker selesai,
compiler melupuskan anotasi itu; `fn f<'a>(s: &'a str) -> &'a str` dan `fn f(s: &str) -> &str`
menghasilkan kod mesin yang sama.

| Bila | Apa berlaku |
|---|---|
| **Laluan compile** | Elision menukar `fn f(s: &str) -> &str` menjadi `fn f<'a>(s: &'a str) -> &'a str` secara sintaksis, kemudian borrow checker menyemak setiap penggunaan |
| **Borrow checker (NLL)** | Pinjaman dianggap aktif dari penciptaan hingga **penggunaan terakhir**, bukan sehingga hujung blok. Susunan `Drop` tetap mengikut skop; NLL hanya memendekkan *pinjaman* |
| **`&T` biasa** | Satu pointer (8 bait pada 64-bit), contohnya `&String` atau `&i32` |
| **`&str` dan `&[T]`** | *Fat pointer*: pointer + panjang (16 bait). Panjang itulah sebab slice tahu saiznya tanpa menjejak allocation |
| **`String`** | Pemilik buffer heap: pointer + panjang + kapasiti (24 bait) |
| **Slicing `&s[a..b]`** | Semakan sempadan dan sempadan aksara UTF-8 berlaku **semasa runtime** (panic jika tidak sah); `&str` sendiri sentiasa UTF-8 sah |
| **`'static`** | Data teks literal diletakkan dalam bahagian read-only binari; `static` item dan `Box::leak` juga memberi rujukan `'static` |
| **`T: 'static`** | Bound trait: `T` tidak mengandungi pinjaman bukan-`'static`. `String` memenuhinya; `&s` tempatan tidak. Ia tidak bermaksud nilai itu kekal |
| **Variance** | Dikira oleh compiler: `&'a T` covariant dalam `'a` dan `T`; `&'a mut T` covariant dalam `'a` tetapi **invariant dalam `T`**; `fn(&'a T)` contravariant dalam `'a` |
| **HRTB `for<'a>`** | Menerangkan bahawa fungsi/closure boleh menerima **sebarang** lifetime yang dipilih pemanggil; tiada satu `'a` tetap disimpan |

Saiz sebenar (diukur dengan `std::mem::size_of`, rustc 1.100.1, 64-bit):

```rust
use std::mem::size_of;

fn main() {
    println!("&str = {} bait", size_of::<&str>());
    println!("&[i32] = {} bait", size_of::<&[i32]>());
    println!("String = {} bait", size_of::<String>());
    println!("Option<&str> = {} bait", size_of::<Option<&str>>());
}
```

```text
&str = 16 bait
&[i32] = 16 bait
String = 24 bait
Option<&str> = 16 bait
```

Tiga implikasi praktikal:

1. **Anotasi tidak "memanjangkan" apa-apa.** Menulis `<'a>` hanya memberitahu compiler
   hubungan yang anda maksudkan; ia tidak boleh menjadikan reference kepada tempatan sah
   selepas pemiliknya di-drop.
2. **Lifetime bukan pemasa.** `&'a str` tidak menyimpan tarikh luput. Ia kontrak compile:
   pemanggil tidak boleh menggunakan nilai yang mungkin menunjuk ke memori yang sudah bebas.
3. **Elision tidak mengubah maksud.** Peraturan elision hanya menulis semula tanda tangan;
   lifetime tersembunyi itu tetap disemak sepenuhnya oleh borrow checker.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output di bawah ialah output sebenar `cargo check` dengan rustc 1.100.1, edition 2024, pada
Windows. Setiap contoh ialah fail `src\main.rs` dalam projek ujian.

## Ralat 1: E0106 — missing lifetime specifier

```rust,compile_fail,E0106
fn terpanjang(s1: &str, s2: &str) -> &str {
    if s1.len() >= s2.len() { s1 } else { s2 }
}

fn main() {
    println!("{}", terpanjang("padi", "getah"));
}
```

```text
error[E0106]: missing lifetime specifier
 --> src\main.rs:1:38
  |
1 | fn terpanjang(s1: &str, s2: &str) -> &str {
  |                   ----      ----     ^ expected named lifetime parameter
  |
  = help: this function's return type contains a borrowed value, but the signature does not say whether it is borrowed from `s1` or `s2`
help: consider introducing a named lifetime parameter
  |
1 | fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str {
  |              ++++      ++           ++          ++
```

**Kenapa:** ada dua input `&str`, jadi Peraturan 2 (satu input) tidak boleh digunakan dan
compiler enggan meneka sama ada output meminjam `s1` atau `s2`. Tambah lifetime bernama:

```rust
fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str {
    if s1.len() >= s2.len() { s1 } else { s2 }
}

fn main() {
    println!("{}", terpanjang("padi", "getah"));
}
```

Ini bermaksud output sah selama **lifetime yang lebih pendek** antara kedua-dua input —
bukan bermaksud kedua-dua input hidup sama lama.

## Ralat 2: E0515 — cannot return value referencing local variable

```rust,compile_fail,E0515
fn salinan_besar(s: &str) -> &str {
    let salinan = s.to_uppercase();
    &salinan[..]
}

fn main() {
    println!("{}", salinan_besar("padi"));
}
```

```text
error[E0515]: cannot return value referencing local variable `salinan`
 --> src\main.rs:3:5
  |
3 |     &salinan[..]
  |     ^-------^^^^
  |     ||
  |     |`salinan` is borrowed here
  |     returns a value referencing data owned by the current function
```

**Kenapa:** `salinan` ialah `String` tempatan yang di-drop di hujung `salinan_besar`. tiada
anotasi lifetime boleh menyelamatkannya: memulangkan pinjaman kepada nilai tempatan sentiasa
dilarang. Pulangkan nilai yang dimiliki:

```rust
fn salinan_besar(s: &str) -> String {
    s.to_uppercase()
}

fn main() {
    println!("{}", salinan_besar("padi"));
}
```

## Ralat 3: E0716 — temporary value dropped while borrowed

```rust,compile_fail,E0716
fn main() {
    let r: &str = String::from("hello").as_str();
    println!("{r}");
}
```

```text
error[E0716]: temporary value dropped while borrowed
 --> src\main.rs:2:19
  |
2 |     let r: &str = String::from("hello").as_str();
  |                   ^^^^^^^^^^^^^^^^^^^^^         - temporary value is freed at the end of this statement
  |                   |
  |                   creates a temporary value which is freed while still in use
3 |     println!("{r}");
  |                - borrow later used here
  |
help: consider using a `let` binding to create a longer lived value
  |
2 ~     let binding = String::from("hello");
3 ~     let r: &str = binding.as_str();
  |
```

**Kenapa:** `String::from("hello")` ialah nilai sementara dalam penyataan `let`; ia di-drop
pada penghujung penyataan itu juga, sedangkan `r` digunakan pada baris seterusnya. Ikat
pemiliknya dahulu:

```rust
fn main() {
    let milik = String::from("hello");
    let r: &str = milik.as_str();
    println!("{r}");
}
```

## Ralat 4: E0597 — `s2` does not live long enough

```rust,compile_fail,E0597
fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str {
    if s1.len() >= s2.len() { s1 } else { s2 }
}

fn main() {
    let s1 = String::from("panjang");
    let hasil;
    {
        let s2 = String::from("pendek");
        hasil = terpanjang(&s1, &s2);
    }
    println!("{hasil}");
}
```

```text
error[E0597]: `s2` does not live long enough
  --> src\main.rs:10:33
   |
 9 |         let s2 = String::from("pendek");
   |             -- binding `s2` declared here
10 |         hasil = terpanjang(&s1, &s2);
   |                                 ^^^ borrowed value does not live long enough
11 |     }
   |     - `s2` dropped here while still borrowed
12 |     println!("{hasil}");
   |                ----- borrow later used here
```

**Kenapa:** `terpanjang` menyatukan `'a` untuk `s1` dan `s2`, jadi `'a` terikat pada yang
lebih pendek, iaitu `s2`. `hasil` kemudiannya digunakan selepas `s2` di-drop. Kekalkan
kedua-dua pemilik dalam skop yang sama (atau pulangkan `String` jika hasil mesti hidup lebih
lama daripada input):

```rust
fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str {
    if s1.len() >= s2.len() { s1 } else { s2 }
}

fn main() {
    let s1 = String::from("panjang");
    let s2 = String::from("pendek");
    let hasil = terpanjang(&s1, &s2);
    println!("{hasil}");
}
```

## Ralat 5: E0597 — bound `'static` menolak pinjaman tempatan

```rust,compile_fail,E0597
fn perlu_statik<T: 'static>(_: T) {}

fn main() {
    let s = String::from("tempatan");
    perlu_statik(&s);
}
```

```text
error[E0597]: `s` does not live long enough
 --> src\main.rs:5:18
  |
4 |     let s = String::from("tempatan");
  |         - binding `s` declared here
5 |     perlu_statik(&s);
  |     -------------^^-
  |     |            |
  |     |            borrowed value does not live long enough
  |     argument requires that `s` is borrowed for `'static`
6 | }
  | - `s` dropped here while still borrowed
  |
note: requirement that the value outlives `'static` introduced here
 --> src\main.rs:1:20
  |
1 | fn perlu_statik<T: 'static>(_: T) {}
  |                    ^^^^^^^
```

**Kenapa:** `T = &String` yang dipinjam daripada `s` tempatan tidak memenuhi `T: 'static`.
Perhatikan bahawa `String` **sendiri** memenuhi bound itu kerana ia memiliki datanya; yang
gagal ialah pinjaman kepada `s`. Hantar pemilik (pindah) atau literal `&'static str`:

```rust
fn perlu_statik<T: 'static>(_: T) {}

fn main() {
    let s = String::from("tempatan");
    perlu_statik(s);          // String dimiliki — memenuhi T: 'static
    perlu_statik(42);         // i32 juga
    perlu_statik("literal");  // &'static str
}
```

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …pulangkan `&str` yang menunjuk ke `String` tempatan | E0515 (Ralat 2); tiada anotasi boleh menyelamatkan | Pulangkan `String` yang dimiliki, atau terima pemilik dari pemanggil |
| …campakkan `String::from(...).as_str()` terus ke dalam `let` | E0716 (Ralat 3): sementara di-drop pada penghujung penyataan | Ikat `String` dalam `let` dahulu, kemudian ambil `&str` |
| …simpan `&'a str` dalam struct tetapi pemilik teks di-drop awal | E0597: struct tidak boleh digunakan selepas pemilik mati | Hidupkan pemilik dalam skop yang cukup panjang, atau simpan `String` dalam struct |
| …anggap `T: 'static` bermaksud nilai kekal selama-lamanya | Salah faham: `String` memenuhi bound tetapi tetap di-drop | Baca `T: 'static` sebagai "tiada pinjaman bukan-`'static` dalam `T`" |
| …beri satu `'a` pada struct yang dua medannya dari sumber berbeza | Struct terikat pada lifetime yang paling pendek; medan lain pun tidak boleh dipinjam keluar | Guna `struct S<'a, 'b>` supaya setiap medan membawa lifetime sendiri |
| …menulis `<'a>` pada fungsi yang memulangkan rujukan kepada tempatan | Tetap E0515/E0597; anotasi hanya menerangkan kontrak, bukan memanjangkan hayat | Return `String`, atau ubah siapa yang memiliki data |
| …salin `.clone()` untuk senyapkan ralat borrow | Compile, tetapi kos allocation dan salinan tersembunyi | Cuba pinjam dahulu; lihat [Clone vs Alternatives](clone_vs_alternatives.md) |
| …gunakan `&mut` semasa `&` masih digunakan | E0502 (tidak boleh pinjam mutable kerana sudah dipinjam immutable) | Selesaikan penggunaan `&` dahulu; NLL menamatkan pinjaman pada guna terakhir |
| …anggap `&'static str` boleh diisi dengan teks runtime | Hanya dari literal, `static`, atau `Box::leak`; bukan dari `String` biasa | Guna `String` atau `Cow<'static, str>` |

---

# 🏗️ Makmal: Text Analyser — Pinjam, Jangan Salin

> 🎯 **Objektif:** bina `Analyser<'a>` yang menyimpan pinjaman `&'a str` kepada teks dokumen
> tanpa menyalin kandungan, memulangkan rujukan kepada dokumen di dalam `Vec`, dan membina
> peta frekuensi perkataan yang kuncinya ialah slice ke dalam teks asal. Hanya `std`; tiada
> crate.

**Peraturan:**

| Bahagian | Peraturan |
|---|---|
| `Dokumen<'a>` | Tiga medan `&'a str`: `tajuk`, `kandungan`, `penulis`. Tiada medan `String` |
| `Analyser<'a>` | Menyimpan `Vec<Dokumen<'a>>`. `tambah` menerima `Dokumen<'a>` tanpa menyalin |
| `terpanjang` / `cari_oleh_penulis` | Pulangkan **rujukan** ke dokumen dalam `self`, bukan salinan (`&Dokumen<'a>`) |
| `frekuensi_perkataan` | `HashMap<&'a str, usize>`: buang tanda baca bukan alfanumerik di hujung kata, kekalkan huruf asal, abaikan kata kosong |
| `top_perkataan(n)` | Susun ikut kiraan menurun; jika sama, ikut abjad menaik; pulangkan paling banyak `n` pasangan |
| `cari_ayat_dengan` | Pulangkan baris yang mengandungi `cari`; output mesti dipinjam dari `teks` (`'a`), bukan dari `cari` |
| Output | Guna format `laporan_ringkas` dan cetakan `main` seperti output dijangka |

**Kod permulaan.** Kod ini compile, tetapi panic apabila dijalankan sehingga setiap `todo!()`
diganti.

```rust
use std::collections::HashMap;

#[derive(Debug)]
struct Dokumen<'a> {
    tajuk: &'a str,
    kandungan: &'a str,
    penulis: &'a str,
}

impl<'a> Dokumen<'a> {
    fn baru(tajuk: &'a str, kandungan: &'a str, penulis: &'a str) -> Self {
        // Tugasan 1: bina Dokumen tanpa menyalin teks
        let _ = (tajuk, kandungan, penulis);
        todo!()
    }

    fn bilangan_perkataan(&self) -> usize {
        // Tugasan 1
        todo!()
    }

    fn bilangan_aksara(&self) -> usize {
        // Tugasan 1
        todo!()
    }

    fn bilangan_baris(&self) -> usize {
        // Tugasan 1
        todo!()
    }
}

struct Analyser<'a> {
    dokumen: Vec<Dokumen<'a>>,
}

impl<'a> Analyser<'a> {
    fn baru() -> Self {
        Analyser { dokumen: Vec::new() }
    }

    fn tambah(&mut self, dok: Dokumen<'a>) {
        // Tugasan 2
        let _ = dok;
        todo!()
    }

    fn terpanjang(&self) -> Option<&Dokumen<'a>> {
        // Tugasan 2: pulangkan pinjaman kepada elemen dalam self
        todo!()
    }

    fn cari_oleh_penulis(&self, penulis: &str) -> Vec<&Dokumen<'a>> {
        // Tugasan 3: perhatikan dua lifetime: &self dan 'a
        let _ = penulis;
        todo!()
    }

    fn frekuensi_perkataan(&self) -> HashMap<&'a str, usize> {
        // Tugasan 4: kunci HashMap ialah slice ke dalam kandungan
        todo!()
    }

    fn top_perkataan(&self, n: usize) -> Vec<(&'a str, usize)> {
        // Tugasan 4
        let _ = n;
        todo!()
    }

    fn laporan_ringkas(&self) {
        // Tugasan 5: cetak jadual mengikut format output dijangka
        todo!()
    }
}

fn cari_ayat_dengan<'a>(teks: &'a str, cari: &str) -> Vec<&'a str> {
    // Tugasan 6: output dipinjam dari teks, bukan dari cari
    let _ = cari;
    todo!()
}

fn perkataan_terpanjang_dalam<'a>(teks: &'a str) -> Option<&'a str> {
    teks.split_whitespace()
        .map(|w| w.trim_matches(|c: char| !c.is_alphanumeric()))
        .filter(|w| !w.is_empty())
        .max_by_key(|w| w.len())
}

fn main() {
    let kandungan1 = "\
BAYU telah meningkatkan pengeluaran padi tahun ini.
Program bantuan benih dan baja membantu petani tempatan.
Jumlah keluasan tanaman meningkat kepada dua puluh ribu hektar.
Kerjasama dengan petani di Seroja terus diperkukuhkan.
BAYU komited membangunkan sektor pertanian padi negara.";

    let kandungan2 = "\
Penanaman padi memerlukan persiapan tanah yang rapi dan teliti.
Petani perlu memastikan sistem pengairan berfungsi dengan baik.
Benih padi berkualiti tinggi perlu dipilih untuk hasil maksimum.
Pembajaan dilakukan mengikut jadual yang ditetapkan pakar BAYU.
Musim menuai biasanya berlaku dua kali setahun di kawasan Seroja.";

    let kandungan3 = String::from(
        "Semua kakitangan BAYU perlu menggunakan sistem BAYU Mobile App.\n\
         Sistem GPS digunakan untuk pengesahan lokasi kehadiran harian.\n\
         Gambar selfie diperlukan untuk pengesahan identiti pekerja ICT.\n\
         ICT Unit menyediakan sokongan teknikal untuk semua pengguna sistem.\n\
         Sebarang masalah teknikal perlu dilaporkan melalui sistem tiket.",
    );

    let tajuk1 = "Laporan Tahunan BAYU 2024";
    let tajuk2 = "Panduan Penanaman Padi";
    let tajuk3 = "Pekeliling ICT Terbaru";

    let mut analyser = Analyser::baru();
    analyser.tambah(Dokumen::baru(tajuk1, kandungan1, "Jabatan Perancangan"));
    analyser.tambah(Dokumen::baru(tajuk2, kandungan2, "Jabatan Pertanian"));
    analyser.tambah(Dokumen::baru(tajuk3, kandungan3.as_str(), "ICT Unit"));

    analyser.laporan_ringkas();

    println!("\n=== Terpanjang ===");
    if let Some(d) = analyser.terpanjang() {
        println!("{} — {} patah kata", d.tajuk, d.bilangan_perkataan());
    }

    println!("\n=== Dokumen oleh ICT Unit ===");
    for d in analyser.cari_oleh_penulis("ICT Unit") {
        println!("{} — {} baris", d.tajuk, d.bilangan_baris());
    }

    println!("\n=== Top 5 perkataan ===");
    for (kata, kali) in analyser.top_perkataan(5) {
        println!("  {kata:<12} {kali}x");
    }

    println!("\n=== Ayat mengandungi 'BAYU' ===");
    for baris in cari_ayat_dengan(kandungan1, "BAYU") {
        println!("  → {baris}");
    }

    println!("\n=== Perkataan terpanjang ===");
    for (tajuk, kandungan) in [
        (tajuk1, kandungan1),
        (tajuk2, kandungan2),
        (tajuk3, kandungan3.as_str()),
    ] {
        if let Some(kata) = perkataan_terpanjang_dalam(kandungan) {
            println!("  {tajuk}: '{kata}'");
        }
    }
}
```

**Tugasan:**

1. Lengkapkan `Dokumen`: `baru` hanya membina struct; `bilangan_perkataan` guna
   `split_whitespace().count()`, `bilangan_aksara` guna `chars().count()`, dan
   `bilangan_baris` guna `lines().count()`.
2. `tambah`: `self.dokumen.push(dok)`. `terpanjang`: cari elemen dengan kiraan perkataan
   maksimum melalui iterator; perhatikan output ialah `Option<&Dokumen<'a>>` yang dipinjam
   dari `&self`, jadi jangan pulangkan nilai dimiliki.
3. `cari_oleh_penulis`: **dua** lifetime terlibat — `&self` menentukan berapa lama `Vec`
   rujukan sah, `'a` menentukan berapa lama teks yang dirujuk sah. Tapis `self.dokumen`
   dengan `d.penulis == penulis`, kemudian `collect()`.
4. `frekuensi_perkataan`: lihat [BAB 7](#bab-7-lifetime-elision-rules-) — output
   `HashMap<&'a str, usize>` membolehkan kunci menunjuk terus ke dalam kandungan.
   `trim_matches` tanda baca bukan alfanumerik; abaikan kata kosong. `top_perkataan`:
   kumpul ke `Vec`, susun `b.1.cmp(&a.1).then_with(|| a.0.cmp(b.0))`, `truncate(n)`.
5. `laporan_ringkas`: cetak tajuk, jumlah dokumen, jumlah perkataan, dan jadual dengan
   lajur `Bil`, `Tajuk` (maksimum 26 aksara), `Perkataan`, `Aksara`, `Baris` seperti output
   dijangka. Guna `"═".repeat(62)` dan `"-".repeat(62)`.
6. `cari_ayat_dengan`: `teks.lines().filter(|baris| baris.contains(cari)).collect()`.
   Fikirkan kenapa `cari: &str` tidak perlu dikaitkan dengan `'a`: hasil hanya menyimpan
   slice daripada `teks`.

**Output yang dijangka:**

```text
══════════════════════════════════════════════════════════════
                    LAPORAN ANALISIS TEKS                     
══════════════════════════════════════════════════════════════
Jumlah dokumen: 3
Jumlah perkataan: 124
--------------------------------------------------------------
Bil  Tajuk                         Perkataan    Aksara   Baris
--------------------------------------------------------------
1    Laporan Tahunan BAYU 2024            38       283       5
2    Panduan Penanaman Padi               44       322       5
3    Pekeliling ICT Terbaru               42       323       5
--------------------------------------------------------------

=== Terpanjang ===
Panduan Penanaman Padi — 44 patah kata

=== Dokumen oleh ICT Unit ===
Pekeliling ICT Terbaru — 5 baris

=== Top 5 perkataan ===
  BAYU         5x
  padi         4x
  perlu        4x
  sistem       4x
  untuk        4x

=== Ayat mengandungi 'BAYU' ===
  → BAYU telah meningkatkan pengeluaran padi tahun ini.
  → BAYU komited membangunkan sektor pertanian padi negara.

=== Perkataan terpanjang ===
  Laporan Tahunan BAYU 2024: 'diperkukuhkan'
  Panduan Penanaman Padi: 'ditetapkan'
  Pekeliling ICT Terbaru: 'menyediakan'
```

<details>
<summary>💡 Petunjuk 1 — pulangkan rujukan, bukan salinan</summary>

`fn terpanjang(&self) -> Option<&Dokumen<'a>>` boleh ditulis tanpa anotasi pada `&self`
kerana Peraturan Elision 3 mengikat lifetime output kepada `self`:

```rust,ignore
self.dokumen.iter().max_by_key(|d| d.bilangan_perkataan())
```

`Option<&Dokumen<'a>>` bermaksud "pilihan rujukan kepada `Dokumen` yang kandungannya
dipinjam untuk `'a`, dan rujukan itu sendiri sah selama `self` dipinjam". Jangan pulangkan
`Dokumen<'a>` secara nilai (itu memerlukan salinan/clone).
</details>

<details>
<summary>💡 Petunjuk 2 — `HashMap<&'a str, usize>`</summary>

`frekuensi_perkataan` membaca dokumen melalui `&self`, tetapi kunci yang dikembalikan mesti
mempunyai lifetime `'a` teks asal, bukan lifetime pinjaman `&self` yang lebih pendek. Itu
berfungsi kerana medan `kandungan: &'a str` disalin (reference ialah `Copy`) keluar dari
`dok`: `dok.kandungan.split_whitespace()` menghasilkan slice `&'a str`.

```rust,ignore
let bersih = kata.trim_matches(|c: char| !c.is_alphanumeric());
if !bersih.is_empty() {
    *freq.entry(bersih).or_insert(0) += 1;
}
```
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::collections::HashMap;

#[derive(Debug)]
struct Dokumen<'a> {
    tajuk: &'a str,
    kandungan: &'a str,
    penulis: &'a str,
}

impl<'a> Dokumen<'a> {
    fn baru(tajuk: &'a str, kandungan: &'a str, penulis: &'a str) -> Self {
        Dokumen { tajuk, kandungan, penulis }
    }

    fn bilangan_perkataan(&self) -> usize {
        self.kandungan.split_whitespace().count()
    }

    fn bilangan_aksara(&self) -> usize {
        self.kandungan.chars().count()
    }

    fn bilangan_baris(&self) -> usize {
        self.kandungan.lines().count()
    }
}

struct Analyser<'a> {
    dokumen: Vec<Dokumen<'a>>,
}

impl<'a> Analyser<'a> {
    fn baru() -> Self {
        Analyser { dokumen: Vec::new() }
    }

    fn tambah(&mut self, dok: Dokumen<'a>) {
        self.dokumen.push(dok);
    }

    fn terpanjang(&self) -> Option<&Dokumen<'a>> {
        self.dokumen.iter().max_by_key(|d| d.bilangan_perkataan())
    }

    fn cari_oleh_penulis(&self, penulis: &str) -> Vec<&Dokumen<'a>> {
        self.dokumen.iter().filter(|d| d.penulis == penulis).collect()
    }

    fn frekuensi_perkataan(&self) -> HashMap<&'a str, usize> {
        let mut freq: HashMap<&'a str, usize> = HashMap::new();
        for dok in &self.dokumen {
            for kata in dok.kandungan.split_whitespace() {
                let bersih = kata.trim_matches(|c: char| !c.is_alphanumeric());
                if !bersih.is_empty() {
                    *freq.entry(bersih).or_insert(0) += 1;
                }
            }
        }
        freq
    }

    fn top_perkataan(&self, n: usize) -> Vec<(&'a str, usize)> {
        let mut senarai: Vec<(&'a str, usize)> =
            self.frekuensi_perkataan().into_iter().collect();
        senarai.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(b.0)));
        senarai.truncate(n);
        senarai
    }

    fn laporan_ringkas(&self) {
        println!("\n{}", "═".repeat(62));
        println!("{:^62}", "LAPORAN ANALISIS TEKS");
        println!("{}", "═".repeat(62));
        println!("Jumlah dokumen: {}", self.dokumen.len());
        let jumlah_kata: usize =
            self.dokumen.iter().map(|d| d.bilangan_perkataan()).sum();
        println!("Jumlah perkataan: {jumlah_kata}");
        println!("{}", "-".repeat(62));
        println!(
            "{:<4} {:<28} {:>10} {:>9} {:>7}",
            "Bil", "Tajuk", "Perkataan", "Aksara", "Baris"
        );
        println!("{}", "-".repeat(62));
        for (i, d) in self.dokumen.iter().enumerate() {
            let tajuk: String = d.tajuk.chars().take(26).collect();
            println!(
                "{:<4} {:<28} {:>10} {:>9} {:>7}",
                i + 1,
                tajuk,
                d.bilangan_perkataan(),
                d.bilangan_aksara(),
                d.bilangan_baris()
            );
        }
        println!("{}", "-".repeat(62));
    }
}

fn cari_ayat_dengan<'a>(teks: &'a str, cari: &str) -> Vec<&'a str> {
    teks.lines().filter(|baris| baris.contains(cari)).collect()
}

fn perkataan_terpanjang_dalam<'a>(teks: &'a str) -> Option<&'a str> {
    teks.split_whitespace()
        .map(|w| w.trim_matches(|c: char| !c.is_alphanumeric()))
        .filter(|w| !w.is_empty())
        .max_by_key(|w| w.len())
}

fn main() {
    let kandungan1 = "\
BAYU telah meningkatkan pengeluaran padi tahun ini.
Program bantuan benih dan baja membantu petani tempatan.
Jumlah keluasan tanaman meningkat kepada dua puluh ribu hektar.
Kerjasama dengan petani di Seroja terus diperkukuhkan.
BAYU komited membangunkan sektor pertanian padi negara.";

    let kandungan2 = "\
Penanaman padi memerlukan persiapan tanah yang rapi dan teliti.
Petani perlu memastikan sistem pengairan berfungsi dengan baik.
Benih padi berkualiti tinggi perlu dipilih untuk hasil maksimum.
Pembajaan dilakukan mengikut jadual yang ditetapkan pakar BAYU.
Musim menuai biasanya berlaku dua kali setahun di kawasan Seroja.";

    let kandungan3 = String::from(
        "Semua kakitangan BAYU perlu menggunakan sistem BAYU Mobile App.\n\
         Sistem GPS digunakan untuk pengesahan lokasi kehadiran harian.\n\
         Gambar selfie diperlukan untuk pengesahan identiti pekerja ICT.\n\
         ICT Unit menyediakan sokongan teknikal untuk semua pengguna sistem.\n\
         Sebarang masalah teknikal perlu dilaporkan melalui sistem tiket.",
    );

    let tajuk1 = "Laporan Tahunan BAYU 2024";
    let tajuk2 = "Panduan Penanaman Padi";
    let tajuk3 = "Pekeliling ICT Terbaru";

    let mut analyser = Analyser::baru();
    analyser.tambah(Dokumen::baru(tajuk1, kandungan1, "Jabatan Perancangan"));
    analyser.tambah(Dokumen::baru(tajuk2, kandungan2, "Jabatan Pertanian"));
    analyser.tambah(Dokumen::baru(tajuk3, kandungan3.as_str(), "ICT Unit"));

    analyser.laporan_ringkas();

    println!("\n=== Terpanjang ===");
    if let Some(d) = analyser.terpanjang() {
        println!("{} — {} patah kata", d.tajuk, d.bilangan_perkataan());
    }

    println!("\n=== Dokumen oleh ICT Unit ===");
    for d in analyser.cari_oleh_penulis("ICT Unit") {
        println!("{} — {} baris", d.tajuk, d.bilangan_baris());
    }

    println!("\n=== Top 5 perkataan ===");
    for (kata, kali) in analyser.top_perkataan(5) {
        println!("  {kata:<12} {kali}x");
    }

    println!("\n=== Ayat mengandungi 'BAYU' ===");
    for baris in cari_ayat_dengan(kandungan1, "BAYU") {
        println!("  → {baris}");
    }

    println!("\n=== Perkataan terpanjang ===");
    for (tajuk, kandungan) in [
        (tajuk1, kandungan1),
        (tajuk2, kandungan2),
        (tajuk3, kandungan3.as_str()),
    ] {
        if let Some(kata) = perkataan_terpanjang_dalam(kandungan) {
            println!("  {tajuk}: '{kata}'");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn terpanjang_meminjam_dokumen() {
        let mut a = Analyser::baru();
        a.tambah(Dokumen::baru("A", "satu dua", "X"));
        a.tambah(Dokumen::baru("B", "satu dua tiga", "Y"));
        assert_eq!(a.terpanjang().map(|d| d.tajuk), Some("B"));
    }

    #[test]
    fn frekuensi_menggunakan_slice_kandungan() {
        let mut a = Analyser::baru();
        a.tambah(Dokumen::baru("A", "padi, padi! getah", "X"));
        let f = a.frekuensi_perkataan();
        assert_eq!(f.get("padi"), Some(&2));
        assert_eq!(f.get("getah"), Some(&1));
    }

    #[test]
    fn cari_ayat_dipinjam_dari_teks() {
        let teks = "baris satu\nbaris dua\nbaris tiga";
        let hasil = cari_ayat_dengan(teks, "dua");
        assert_eq!(hasil, vec!["baris dua"]);
    }
}
```

`cargo run` menghasilkan output di atas; `cargo test` → `test result: ok. 3 passed`.
</details>

**Kenapa begini:**

- `Dokumen<'a>` dan `Analyser<'a>` tidak menyalin satu bait pun teks: ketiga-tiga kandungan
  (termasuk `kandungan3: String` yang bukan `'static`) hanya dipinjam.
- `terpanjang` dan `cari_oleh_penulis` memulangkan `&Dokumen<'a>` yang dipinjam dari
  `self`; lifetime `'a` dalam `Vec<Dokumen<'a>>` kekal berasingan daripada lifetime pinjaman
  `&self`.
- `frekuensi_perkataan` menggunakan `&'a str` sebagai kunci `HashMap`, jadi kunci menunjuk
  terus ke dalam kandungan tanpa `String` baharu.
- `cari_ayat_dengan` dan `perkataan_terpanjang_dalam` mengikat output kepada `teks`; parameter
  carian tidak perlu hidup selama hasilnya.
- Jika pemilik teks (contohnya `kandungan3`) di-drop sebelum `analyser`, compiler menolak
  penggunaan `analyser` dengan E0597 — itulah kontrak yang dilindungi.

## 🏆 Cabaran

1. **Kunci tanpa `clone`.** Tambah method `senarai_penulis(&self) -> Vec<&'a str>` yang
   memulangkan nama penulis unik tanpa menduplikasi `String`. Mengapa `HashSet<&'a str>`
   boleh digunakan di sini?
2. **Struct dua lifetime.** Bina `Petikan<'a, 'b> { baris: &'a str, label: &'b str }` di mana
   `baris` datang daripada `analyser` dan `label` daripada pemboleh ubah tempatan. Buktikan
   `baris` boleh dibawa keluar walaupun `label` sudah di-drop.
3. **`Cow<'a, str>`.** Ubah `Dokumen<'a>` supaya `tajuk` boleh sama ada `&'a str` atau
   `String` dimiliki. Bila `Cow` lebih sesuai daripada `&'a str` atau `String` sahaja?
4. **Analisis keratan.** Tambah `fn antara<'a>(teks: &'a str, mula: usize, tamat: usize) ->
   Option<&'a str>` yang memulangkan `None` jika julat di luar sempadan atau bukan sempadan
   aksara UTF-8. Uji dengan teks mengandungi aksara berbilang bait.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
use std::collections::HashSet;

impl<'a> Analyser<'a> {
    /// Nama penulis unik, mengikut susunan kemunculan pertama.
    fn senarai_penulis(&self) -> Vec<&'a str> {
        let mut dilihat = HashSet::new();
        self.dokumen.iter().map(|d| d.penulis).filter(|p| dilihat.insert(*p)).collect()
    }
}
```

`HashSet` memerlukan `Hash` dan `Eq`, dan `&str` mempunyai kedua-duanya. Ia membandingkan **teks**, bukan alamat, jadi dua `"ICT Unit"` daripada sumber berlainan tetap dikira satu.

`d.penulis` ialah `&'a str`, dan menyalinnya hanya menyalin pointer dan panjang. Kerana jenis pulangannya `&'a str`, senarai itu masih sah selepas `analyser` di-drop, asalkan teks asal masih hidup. Jika anda menulis `Vec<&str>`, elision mengikatnya kepada `&self`, dan ia mati bersama `analyser`.

</details>

<details><summary>Jawapan 2</summary>

```rust
struct Petikan<'a, 'b> {
    baris: &'a str,
    label: &'b str,
}

impl<'a> Petikan<'a, '_> {
    fn baris(&self) -> &'a str {
        self.baris
    }
}

fn main() {
    let kandungan = String::from("padi\nbenih padi\nbaja");
    let baris = {
        let label = String::from("carian 1");
        let p = Petikan { baris: kandungan.lines().nth(1).unwrap(), label: &label };
        assert_eq!(format!("{}: {}", p.label, p.baris), "carian 1: benih padi");
        p.baris()
    }; // `p` dan `label` di-drop di sini
    assert_eq!(baris, "benih padi");
}
```

Yang boleh keluar ialah `baris`, bukan `Petikan` itu sendiri: `p` masih memegang `&label`. Dalam makmal, `baris` datang daripada `cari_ayat_dengan(d.kandungan, "BAYU")`.

Buktinya ialah versi yang gagal. Tukar kepada `Petikan<'a>` dengan kedua-dua medan `&'a str`, dan blok yang sama memberi E0597: `` `label` does not live long enough ``. Satu lifetime memaksa kedua-dua medan mengikut yang paling pendek. Lihat juga [Struct dengan Multiple Lifetimes](#struct-dengan-multiple-lifetimes).

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
use std::borrow::Cow;

#[derive(Debug)]
struct Dokumen<'a> {
    tajuk: Cow<'a, str>,
    kandungan: &'a str,
    penulis: &'a str,
}

impl<'a> Dokumen<'a> {
    fn baru(tajuk: impl Into<Cow<'a, str>>, kandungan: &'a str, penulis: &'a str) -> Self {
        Dokumen { tajuk: tajuk.into(), kandungan, penulis }
    }
}
```

`impl Into<Cow<'a, str>>` menerima kedua-duanya, jadi `main` tidak berubah:

```rust,ignore
Dokumen::baru("Panduan", teks, "ICT Unit");                 // Cow::Borrowed
Dokumen::baru(format!("Laporan {tahun}"), teks, "ICT Unit"); // Cow::Owned
```

Satu tempat rosak: ujian pertama, `a.terpanjang().map(|d| d.tajuk)`, memberi E0308: ia menjangka `Option<&str>`, dan kini mendapat `Option<Cow<'_, str>>`. Tulis `.map(|d| d.tajuk.as_ref())`.

| Tajuk anda | Guna |
|---|---|
| sentiasa ada dalam teks asal | `&'a str` |
| sentiasa dibina semasa program berjalan | `String` |
| biasanya dipinjam, kadang-kadang dibina | `Cow<'a, str>` |

`Cow` ada harganya: setiap pembaca perlu melalui `as_ref()` atau `&*`, dan lifetime `'a` masih ada. Jika kebanyakan tajuk dibina, `String` lebih ringkas.

</details>

<details><summary>Jawapan 4</summary>

```rust
fn antara<'a>(teks: &'a str, mula: usize, tamat: usize) -> Option<&'a str> {
    teks.get(mula..tamat)
}

fn main() {
    let teks = "Kopi ☕ panas"; // ☕ mengambil bait 5, 6 dan 7
    assert_eq!(antara(teks, 0, 4), Some("Kopi"));
    assert_eq!(antara(teks, 5, 8), Some("☕"));
    assert_eq!(antara(teks, 5, 6), None); // di tengah ☕
    assert_eq!(antara(teks, 0, 99), None); // luar sempadan
    assert_eq!(antara(teks, 4, 2), None); // terbalik
    assert_eq!(antara(teks, 14, 14), Some("")); // hujung teks: kosong, tetapi sah
}
```

`str::get` sudah membuat ketiga-tiga semakan. `&teks[mula..tamat]` membuat semakan yang sama, tetapi panic. Ingat bahawa `mula` dan `tamat` ialah kedudukan **bait**. Untuk "aksara ke-3 hingga ke-5", cari kedudukan baitnya dahulu dengan `char_indices`.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Untuk `fn f(&self, s: &str) -> &str`, peraturan elision mana yang
menentukan lifetime output?

- A) Peraturan 1  B) Peraturan 2  C) Peraturan 3  D) Tiada — perlu anotasi manual

<details><summary>Jawapan</summary>

**C.** Peraturan 3: output terikat kepada lifetime `&self`, bukan kepada `s`.
</details>

**2. Ramal output.** Apa yang dicetak, dan kenapa ia compile?

```rust
fn main() {
    let mut data = vec![1, 2, 3];
    let r = &data[0];
    println!("{r}");
    data.push(4);
    println!("{data:?}");
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
1
[1, 2, 3, 4]
```

Borrow immutable `r` berakhir pada penggunaannya dalam `println!("{r}")` (NLL), jadi
`data.push(4)` dibenarkan selepas itu walaupun `r` masih dalam skop secara leksikal.
</details>

**3. Cari bug.** Kenapa kod ini gagal, dan apakah pembetulan paling kecil?

```rust,compile_fail,E0515
fn awal(s: &str) -> &str {
    let bersih = s.trim();
    let salinan = bersih.to_uppercase();
    &salinan[..3]
}

fn main() {
    println!("{}", awal("  padi  "));
}
```

<details><summary>Jawapan</summary>

Ralat E0515: `salinan` ialah `String` tempatan; `&salinan[..3]` meminjam nilai yang di-drop
pada hujung `awal`. Pembetulan terkecil: pulangkan `String`,
`fn awal(s: &str) -> String { s.trim().to_uppercase() }` (dan ambil `[..3]` di pemanggil jika
perlu).
</details>

**4. Terangkan.** Apakah beza `&'static str` dengan `T: 'static`? Beri satu contoh `T`
yang memenuhi `T: 'static` tetapi tetap di-drop pada penghujung skop.

<details><summary>Jawapan</summary>

`&'static str` ialah reference yang sah selama program berjalan (literal, `static`, atau
`Box::leak`). `T: 'static` ialah bound yang bermaksud `T` tidak mengandungi pinjaman bukan-
`'static`. `String` (atau `Vec<i32>`) memenuhi `T: 'static` walaupun ia dimiliki dan di-drop
pada penghujung skop; tiada nilai hidup "selama-lamanya".
</details>

**5. Ramal output.** Adakah kod ini compile? Jika ya, cetak outputnya.

```rust,compile_fail,E0597
fn petik<'a>(teks: &'a str, cari: &str) -> &'a str {
    let awal = 0;
    let _ = cari;
    &teks[awal..1]
}

fn main() {
    let hasil;
    {
        let cari = String::from("x");
        let teks = String::from("padi");
        hasil = petik(&teks, &cari);
    }
    println!("{hasil}");
}
```

<details><summary>Jawapan</summary>

**Tidak compile — E0597.** Walaupun `cari` tidak berkaitan dengan output, `teks` juga
tempatan dan `hasil` menyimpan `&'a str` yang dipinjam daripada `teks`. Kedua-dua `cari` dan
`teks` di-drop pada penghujung blok, jadi `hasil` tidak boleh digunakan selepasnya. (Jika
`cari` sahaja yang di-drop dan `teks` kekal, ia compile kerana `cari` tidak diikat kepada
`'a`.)
</details>

**6. Senario.** Anda perlu menyimpan baris log yang dipilih daripada fail besar dalam struct
`Laporan<'a>` dan memaparkannya kemudian dalam `main`. Bila anda patut simpan `&'a str` dan
bila anda patut simpan `String`?

<details><summary>Jawapan</summary>

Simpan `&'a str` bila pemilik teks (contohnya `String` fail atau `&'static str`) hidup lebih
lama daripada `Laporan` dan semua penggunaannya — ini mengelak salinan. Simpan `String` bila
baris perlu hidup melepasi pemilik asal (contohnya `Laporan` dipulangkan dari fungsi yang
membaca fail, atau disimpan dalam struct yang hidup lebih lama daripada buffer input). Jika
kedua-dua mungkin, `Cow<'a, str>` memberi pilihan tanpa mengunci satu reka bentuk.
</details>

---

# 📌 Intipati

- Reference tidak boleh hidup lebih lama daripada pemilik data. Lifetime ialah cara compiler
  menguatkuasakannya **semasa compile**; tiada kos runtime.
- `&T` dan `&mut T` mengikut peraturan borrow: banyak `&T` **atau** satu `&mut T`, tidak
  bercampur serentak. NLL menamatkan pinjaman pada penggunaan terakhir.
- `&str` dan `&[T]` ialah slice (fat pointer: pointer + panjang) yang meminjam data tanpa
  menyalin. `String` memiliki teks heap; `&str` boleh datang daripada literal, `String`, atau
  slice lain.
- Anotasi lifetime pada fungsi memberitahu hubungan input-output. `'a` bermaksud "sekurang-
  kurangnya selama `'a`", iaitu lifetime input yang paling pendek, bukan tempoh yang sama.
- Elision: Peraturan 1 (setiap input dapat lifetime sendiri), Peraturan 2 (satu input →
  output), Peraturan 3 (`&self`/`&mut self` → output). Tulis anotasi manual apabila elision
  tidak dapat menentukan hubungan.
- Struct, enum dan `impl` yang menyimpan reference perlu parameter lifetime (`struct S<'a>`).
  Guna `<'a, 'b>` bila medan datang daripada sumber berbeza.
- `&'static T` menunjuk data selama program; `T: 'static` hanyalah bound "tiada pinjaman
  bukan-`'static`". Kedua-duanya tidak sama dengan "nilai hidup selamanya".
- `&'a T` covariant dalam `'a` dan `T`; `&'a mut T` invariant dalam `T`. HRTB `for<'a>`
  menyatakan fungsi/closure sah untuk sebarang lifetime; `'b: 'a` bermaksud `'b` outlives
  `'a`.
- Bila merawat ralat lifetime: tanya (1) siapa pemilik data, (2) berapa lama hasil perlu
  hidup, (3) adakah pinjaman boleh diikat kepada pemilik yang cukup panjang. Jika tidak,
  pulangkan nilai dimiliki atau ubah reka bentuk.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Ownership](ownership.md) | Peraturan borrow, move, `Drop`, dan dangling reference — asas kepada semua lifetime |
| [Move vs Copy](move_vs_copy.md) | Kenapa reference ialah `Copy` tetapi `String` tidak; kesan pada struct ber-lifetime |
| [String vs &str](strings.md) | UTF-8, slicing teks, dan pilihan antara `String` dengan `&str` |
| [Struct & Enum](struct_enum.md) | Struct ber-medan reference dan `impl<'a>` |
| [Generics](generics.md) | Parameter jenis bersama parameter lifetime; bound `where` |
| [Trait System](trait_system.md) | HRTB `for<'a>`, `Fn` dan generic lifetime dalam trait |
| [Smart Pointers](smart_pointers.md) | `Box::leak`, `Rc`/`Weak`, dan pemilikan kongsi |
| [Clone vs Alternatives](clone_vs_alternatives.md) | Bila `.clone()` boleh diganti dengan borrow atau `Cow` |
| [Clone Bottleneck Refactor](clone_bottleneck_refactor.md) | Mengenal pasti clone yang tidak perlu dalam hot path |
| [Glosari](glosari.md) | Istilah lifetime, elision, variance, HRTB dan NLL |

---

# 📋 Rujukan Pantas — References & Lifetimes Cheat Sheet

## References

```rust,ignore
&T           // immutable reference — baca sahaja
&mut T       // mutable reference — baca dan tulis

*r           // dereference (akses nilai di sebalik reference)
&val         // pinjam val secara immutable
&mut val     // pinjam val secara mutable

// Peraturan borrow:
// 1. Banyak &T ATAU satu &mut T — tidak boleh bercampur serentak
// 2. Reference mesti sah — tidak boleh outlive pemilik data
// 3. NLL: pinjaman berakhir pada penggunaan terakhir
```

## Lifetime Annotations

```rust,ignore
// Fungsi
fn f<'a>(s: &'a str) -> &'a str { s }
fn f<'a>(s1: &'a str, s2: &'a str) -> &'a str { ... }
fn f<'a, 'b: 'a>(s1: &'a str, s2: &'b str) -> &'a str { ... }

// Struct, enum dan impl
struct S<'a> { s: &'a str }
impl<'a> S<'a> { fn method(&self) -> &str { ... } }

// Lifetime subtyping: 'b: 'a = 'b outlives 'a (hidup sekurang-kurangnya selama 'a)

// 'static
let s: &'static str = "literal";
// T: 'static = tiada pinjaman bukan-'static dalam T (bukan "hidup selamanya")

// HRTB
fn guna<F>(f: F) where F: for<'a> Fn(&'a str) -> &'a str { ... }
```

## Elision Rules (Bila Tidak Perlu Annotate)

```text
Rule 1: Setiap input reference → lifetime berbeza
Rule 2: Satu input reference → output dapat lifetime input itu
Rule 3: &self atau &mut self → output dapat lifetime self
        (mengatasi Rule 2)

Perlu anotasi manual bila:
  - Fungsi ada >1 input reference (tanpa &self) dan output reference → pilih input
  - Struct/enum/union menyimpan reference → <'a>
  - impl<'a> untuk struct ber-lifetime
  - Bound silang antara lifetime: 'b: 'a
Tidak perlu bila:
  - Tiada reference dalam output
  - Satu input reference (Rule 2) atau method &self (Rule 3)
```

## Slice Types

```rust,ignore
&str         // string slice (pointer + panjang, UTF-8)
&[T]         // array/vec slice (pointer + panjang)
&mut [T]     // mutable slice

s.as_str()   // String → &str
v.as_slice() // Vec<T> → &[T]
&s[a..b]     // slice dengan semakan sempadan + aksara UTF-8 semasa runtime
```

## Cara Fikir Lifetime

```text
"Adakah reference ini mungkin outlive nilai yang dipinjam?"
  Ya  → compiler akan ERROR; ubah reka bentuk atau hidupkan pemilik lebih lama
  Tidak → OK

"Return reference bergantung pada input mana?"
  Semua input sama-sama terlibat → satu 'a pada semua + output
  Bergantung pada satu input → ikat output pada input itu sahaja
  Tidak bergantung pada input → pulangkan nilai dimiliki (String/Vec)

"Adakah saya benar-benar perlu memiliki data ini?"
  Tidak → &'a str / &'a [T] / Cow<'a, str>
  Ya    → String / Vec<T>
```

---

*References & Lifetimes in Rust — dari `&T` mudah hingga HRTB dan NLL. Selamat belajar!* 🦀
