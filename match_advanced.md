# 🎯 Match & Pattern Matching: Lengan Mana yang Menang?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Struct & Enum](struct_enum.md)
>
> 🎯 **Anda akan boleh:**
> - tulis `match` yang exhaustive dengan julat, or-pattern, guard dan `@`
> - susun lengan dengan betul, dan tahu kesilapan mana yang pengkompil nampak dan yang mana tidak
> - pilih antara `match x`, `match &x` dan `match &mut x`
> - putuskan dua nilai serentak dengan tuple, tanpa petak kosong
> - baca dan betulkan 6 ralat pattern yang paling biasa
>
> ➡️ **Seterusnya:** [if let, while let, let else](if_let.md) · 🔗 **Berkaitan:** [if let, while let, let else](if_let.md), [Destructuring](destructuring.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `match`: exhaustiveness, susunan lengan, guard, julat, or-pattern, `@`, `matches!`, dan beza `match x` dengan `match &x`.
> Memecahkan struct, tuple dan slice → [Destructuring](destructuring.md). Satu kes sahaja → [if let, while let, let else](if_let.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows 11. Program yang lengkap juga dijalankan pada Ubuntu; contoh yang memaparkan amaran dijalankan pada Windows sahaja.

---

## 🎬 Senario: Diskaun yang Tidak Pernah Naik

Kedai memberi diskaun mengikut jumlah belian: 5% dari RM100, 10% dari RM500, 15% dari RM1,000. Kodnya pendek, dan dibaca oleh dua orang sebelum diterima.

```rust
fn diskaun(jumlah: u32) -> u32 {
    match jumlah {
        n if n >= 100 => 5,
        n if n >= 500 => 10,
        n if n >= 1000 => 15,
        _ => 0,
    }
}

fn main() {
    for jumlah in [80, 100, 500, 1200] {
        println!("RM{jumlah}: {}%", diskaun(jumlah));
    }
}
```

```text
RM80: 0%
RM100: 5%
RM500: 5%
RM1200: 5%
```

Tiga bulan kemudian seorang pelanggan tetap bertanya kenapa belian RM1,200 hanya mendapat 5%.

`match` mencuba lengan dari **atas ke bawah**, dan yang pertama sepadan menang. 1200 memang `>= 100`. Dua lengan di bawahnya tidak pernah digunakan.

Pengkompil tidak memberi amaran. Clippy pun tidak. Sekarang tulis peraturan yang sama, dengan susunan yang sama salahnya, sebagai **pattern**:

```rust,noplayground
fn diskaun(jumlah: u32) -> u32 {
    match jumlah {
        100.. => 5,
        500.. => 10,
        1000.. => 15,
        _ => 0,
    }
}
```

```text
warning: unreachable pattern
 --> src\main.rs:4:9
  |
3 |         100.. => 5,
  |         ----- matches all the relevant values
4 |         500.. => 10,
  |         ^^^^^ no value can reach this
  |
  = note: `#[warn(unreachable_patterns)]` (part of `#[warn(unused)]`) on by default

warning: unreachable pattern
 --> src\main.rs:5:9
  |
3 |         100.. => 5,
  |         ----- matches all the relevant values
4 |         500.. => 10,
5 |         1000.. => 15,
  |         ^^^^^^ no value can reach this
```

Kesilapan yang sama. Kali ini pengkompil menunjuk kedua-dua baris itu.

Inilah idea seluruh bab ini: **pengkompil menyemak pattern, tetapi ia hanya mempercayai guard** (`if …`). Semakin banyak yang anda nyatakan dalam pattern, semakin banyak yang disemak untuk anda.

> 🐘 **Dari PHP:** `match` PHP 8 kelihatan serupa. Bezanya bila kesilapan dijumpai. Kes yang tertinggal dalam PHP ialah `UnhandledMatchError` semasa berjalan, apabila pelanggan sampai ke situ. Dalam Rust ia tidak compile.

## 🤔 Fikir Dulu

1. `match umur { u if u < 18 => …, u if u >= 18 => … }` meliputi setiap nombor. Adakah ia compile?
2. `4 | 7 if buka => …`. Adakah `if buka` untuk `7` sahaja?
3. Selepas `match nama { Some(n) => …, None => … }`, dengan `nama: Option<String>`, bolehkah `nama` digunakan lagi?

<details>
<summary>💡 Jawapan</summary>

1. Tidak. Pengkompil tidak menilai guard. [Ralat 2](#ralat-2-e0004--guard-tidak-dikira-untuk-exhaustiveness).
2. Tidak. Untuk kedua-duanya. [Bab 4](#bab-4-guards--if-dalam-match-).
3. Tidak. `String` itu sudah berpindah ke `n`. [Bab 3](#bab-3-match-x-match-x-match-mut-x-).
</details>

## 🗺️ Visual: Dari Atas ke Bawah

```text
              nilai: Some(7)
                   │
                   ▼
  lengan 1    None ───────────── bentuk sama? tidak ──┐
                                                      │
  lengan 2    Some(n @ 1..=5) ── bentuk sama? tidak ──┤   ◄─ PATTERN
                                                      │      disemak oleh pengkompil
  lengan 3    Some(n) if n > 9 ─ bentuk sama? ya      │
                       │         guard benar? tidak ──┤   ◄─ GUARD
                       │                              │      dinilai semasa berjalan sahaja
  lengan 4    Some(n) ────────── bentuk sama? ya ✔    │
                   │
                   ▼
              n = 7, jalankan lengan ini, dan berhenti

  Pengkompil bertanya dua soalan sebelum program wujud:
    1. Adakah nilai yang tiada lengan?        → ralat E0004
    2. Adakah lengan yang tiada nilai?        → amaran unreachable_patterns
```

## 🪙 Analogi: Mesin Pengasing Syiling

Syiling bergolek di atas satu landasan. Setiap lubang menangkap saiz tertentu.

| Mesin | `match` |
|---|---|
| Lubang dilalui mengikut turutan | lengan dicuba dari atas ke bawah |
| Lubang 50 sen diletak di depan: semua syiling jatuh di situ | pattern umum di atas pattern khusus |
| Baldi di hujung landasan | `_` |
| Tiada baldi, dan ada saiz tanpa lubang | E0004: mesin tidak boleh dijual |
| Pekerja di tepi lubang yang kadang-kadang berkata "yang ini jangan" | guard |
| Pereka mesin tidak tahu apa yang akan dikatakan pekerja itu | pengkompil tidak menilai guard |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bagaimana `match` ditulis, dan apa maksud "exhaustive"? |
| 2 | Lengan mana yang menang? |
| 3 | Siapa yang memiliki nilai selepas `match`? |
| 4 | Bila guard diperlukan, dan apa yang hilang apabila ia digunakan? |
| 5 | Bagaimana menguji **dan** menyimpan nilai? |
| 6 | Bagaimana dua nilai diputuskan serentak? |
| 🧪 | Enam ralat, dengan output sebenar |
| 🏗️ | Makmal: Interpreter Ekspresi |

---

# BAB 1: match Asas & Exhaustive 🎪

## Sintaks match

```rust
fn label(n: i32) -> &'static str {
    match n {
        1 => "satu",
        2 | 3 => "dua atau tiga",       // or-pattern
        4..=9 => "empat hingga sembilan", // julat, termasuk 9
        10.. => "sepuluh ke atas",      // julat tanpa hujung
        _ => "sifar atau negatif",      // selebihnya
    }
}

fn main() {
    for n in [1, 3, 9, 10, -5] {
        println!("{n}: {}", label(n));
    }

    // match ialah ungkapan. Lengan dengan { } boleh mengandungi beberapa baris.
    let markah = 78;
    let gred = match markah {
        80.. => 'A',
        50..80 => {
            println!("(lulus)");
            'B' // nilai lengan ini
        }
        _ => 'E',
    };
    println!("{markah} → {gred}");
}
```

```text
1: satu
3: dua atau tiga
9: empat hingga sembilan
10: sepuluh ke atas
-5: sifar atau negatif
(lulus)
78 → B
```

- Semua lengan mesti menghasilkan **jenis yang sama**. `1 => "satu", 2 => 2` memberi E0308.
- Lengan yang keluar (`return`, `continue`, `panic!`) boleh berada di sebelah mana-mana jenis.
- `50..80` tidak termasuk 80. Ia stabil sejak Rust 1.80; kod lama menulis `50..=79`.

## Exhaustive: Setiap Nilai Mesti Ada Tempat

"Semua" bermaksud semua nilai **jenis** itu. `u8` mempunyai 256 nilai, dan pengkompil memastikan setiap satunya mempunyai lengan:

```rust,compile_fail,E0004
fn jalur(v: u8) -> &'static str {
    match v {
        0..=99 => "rendah",
        101..=255 => "tinggi",
    }
}

fn main() {
    println!("{}", jalur(100));
}
```

```text
error[E0004]: non-exhaustive patterns: `100_u8` not covered
 --> src\main.rs:2:11
  |
2 |     match v {
  |           ^ pattern `100_u8` not covered
```

Ia menamakan nilai yang tertinggal: `100_u8`. Betulkan julat itu, dan tiada `_` diperlukan:

```rust
fn jalur(v: u8) -> &'static str {
    match v {
        0..100 => "rendah",
        100.. => "tinggi",
    }
}

fn main() {
    println!("{} {}", jalur(99), jalur(100));
}
```

```text
rendah tinggi
```

Tulis `_ => "tinggi"` dalam contoh yang gagal tadi, dan ralatnya hilang bersama-sama maklumatnya.

## `_`: Mudah Hari Ini, Senyap Esok

| `match` pada | `_` |
|---|---|
| `i32`, `char`, `&str` | hampir selalu perlu: terlalu banyak nilai |
| enum daripada crate lain dengan `#[non_exhaustive]` | **wajib** |
| enum anda sendiri | elakkan: varian baharu akan masuk ke situ tanpa sesiapa tahu |

Tanpa `_`, menambah satu varian memberi anda senarai setiap `match` yang perlu difikirkan: [Ralat 1](#ralat-1-e0004--varian-enum-baru-belum-ditangani).

## Teks: `match` pada `&str`, Bukan `String`

```rust,compile_fail,E0308
fn main() {
    let jawapan = String::from("ya");
    match jawapan {
        "ya" => println!("teruskan"),
        _ => println!("berhenti"),
    }
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:4:9
  |
3 |     match jawapan {
  |           ------- this expression has type `String`
4 |         "ya" => println!("teruskan"),
  |         ^^^^ expected `String`, found `&str`
  |
help: consider converting the `String` to a `&str` using `.as_str()`
  |
3 |     match jawapan.as_str() {
  |                  +++++++++
```

Ikut cadangannya: `match jawapan.as_str()`. Perbandingan itu tepat: `"Ya"` dan `"ya "` tidak sepadan dengan `"ya"`. Untuk input manusia, bersihkan dahulu: `match jawapan.trim().to_lowercase().as_str()`.

## 🧠 Brain Teaser #1

```rust,noplayground
enum Status { Baru, Dibayar, Dihantar }

fn tindakan(s: &Status) -> &'static str {
    match s {
        Status::Baru => "tunggu bayaran",
        _ => "HANTAR BARANG",
    }
}
```

Minggu depan anda menambah `Status::Dibatalkan`. Apa kata pengkompil?

<details>
<summary>👀 Jawapan</summary>

Tidak ada apa-apa. Pesanan yang dibatalkan akan **dihantar**.

`_` bermaksud "selebihnya", dan selebihnya baru sahaja bertambah. Senaraikan setiap varian, dan `Dibatalkan` menjadi E0004 di sini.
</details>

---

# BAB 2: Susunan Lengan ⬇️

Khusus di atas, umum di bawah. Pengkompil membantu selagi lengan itu pattern:

| Anda tulis | Jawapan pengkompil |
|---|---|
| `100.. => …` sebelum `500.. => …` | amaran `unreachable_patterns` |
| `_ => …` sebelum apa-apa | amaran `unreachable_patterns` |
| `0..=100` dan `100..=200` | amaran `overlapping_range_endpoints`: 100 dalam kedua-duanya |
| `0..100` dan `101..`, dengan `_` di bawah | amaran `non_contiguous_range_endpoints`: 100 jatuh ke `_` |
| `100..=1000` dan `500..=2000` | **senyap**. Clippy: `match_overlapping_arm` |
| `n if n >= 100` sebelum `n if n >= 500` | **senyap**. Clippy pun senyap |

Empat yang pertama hampir selalu pepijat sebenar. Jangan matikan amaran itu.

Baris kelima ialah had yang perlu diingat. Pengkompil mencari lengan yang mati **sepenuhnya**. Lengan `500..=2000` masih menerima 1500, jadi pengkompil diam, walaupun 800 kini mendapat jawapan lengan pertama. Clippy melihatnya. Jalankan `cargo clippy` dalam CI.

Julat yang tidak bertindih mempunyai satu lagi kebaikan: susunannya tidak penting lagi. Inilah senario tadi, dibetulkan:

```rust
fn diskaun(jumlah: u32) -> u32 {
    match jumlah {
        0..100 => 0,
        100..500 => 5,
        500..1000 => 10,
        1000.. => 15,
    }
}

fn main() {
    for jumlah in [99, 100, 499, 500, 999, 1000] {
        println!("RM{jumlah}: {}%", diskaun(jumlah));
    }
}
```

```text
RM99: 0%
RM100: 5%
RM499: 5%
RM500: 10%
RM999: 10%
RM1000: 15%
```

Tiada `_`, tiada guard. Setiap julat bermula di tempat julat sebelumnya berakhir, jadi lubang memberi ralat, dan pertindihan mudah dilihat dengan mata.

## 🧠 Brain Teaser #2

Apa outputnya? (Pattern slice diterangkan dalam [Destructuring › Bab 5](destructuring.md#bab-5-destructuring-arrays--slices-).)

```rust,noplayground
fn analisis(data: &[i32]) -> &'static str {
    match data {
        [.., akhir] if *akhir > 100 => "besar di hujung",
        [awal, ..] if *awal < 0 => "negatif di depan",
        [0] => "sifar tunggal",
        [] => "kosong",
        _ => "biasa",
    }
}

fn main() {
    for data in [&[][..], &[0], &[-5, 10], &[-5, 200], &[1, 2, 3]] {
        println!("{data:?}: {}", analisis(data));
    }
}
```

<details>
<summary>👀 Jawapan</summary>

```text
[]: kosong
[0]: sifar tunggal
[-5, 10]: negatif di depan
[-5, 200]: besar di hujung
[1, 2, 3]: biasa
```

`[-5, 200]` sepadan dengan **dua** lengan pertama. Yang di atas menang. Tukar susunannya, dan jawapannya berubah, tanpa sebarang amaran: kedua-duanya mempunyai guard.
</details>

---

# BAB 3: `match x`, `match &x`, `match &mut x` 🔗

`&` menentukan sama ada lengan **memiliki**, **melihat** atau **mengubah** isi nilai itu.

```rust
fn main() {
    let mut nama = Some(String::from("Aina"));

    match &nama {
        Some(n) => println!("lihat : {n}"), // n: &String
        None => println!("tiada"),
    }

    match &mut nama {
        Some(n) => n.push_str(" Sofea"), // n: &mut String
        None => println!("tiada"),
    }

    match nama {
        Some(n) => println!("ambil : {}", n + "!"), // n: String
        None => println!("tiada"),
    }
    // nama tidak boleh digunakan lagi di sini
}
```

```text
lihat : Aina
ambil : Aina Sofea!
```

| Tulis | `n` ialah | Selepas itu `nama` |
|---|---|---|
| `match &nama` | `&String` | masih sah |
| `match &mut nama` | `&mut String` | masih sah, mungkin berubah |
| `match nama` | `String` | sudah berpindah |

Anda tidak menulis `&` di dalam pattern. Rust melihat bahawa nilainya ialah pinjaman, dan menjadikan setiap nama di dalamnya pinjaman juga. Ini dipanggil *match ergonomics*.

Dua perkara halus:

- **Pemindahan berlaku pada nama, bukan pada `match`.** `match nama { Some(_) => …, None => … }` tidak memindahkan apa-apa, kerana `_` tidak menyimpan apa-apa.
- **Jenis `Copy` disalin.** `match` pada `Option<i32>` tidak pernah merosakkan nilai asalnya.

Kesilapan biasa: [Ralat 5](#ralat-5-e0382--match-memindahkan-nilai) dan [Ralat 6](#ralat-6-edition-2024--ref-dalam-pattern-yang-sudah-meminjam). Pattern `&n` dan `Box`: [Destructuring › Bab 8](destructuring.md#bab-8-destructuring-dengan-references-).

---

# BAB 4: Guards — if dalam match 🛡️

Guard ialah syarat tambahan selepas pattern. Ia diperlukan apabila pattern tidak dapat menyatakan soalan itu:

| Soalan | Guna |
|---|---|
| Adakah `n` antara 1 dan 9? | pattern: `1..=9` |
| Adakah `n` sama dengan sifar? | pattern: `0` |
| Adakah `n` lebih daripada `had`, sebuah pembolehubah? | guard |
| Adakah dua medan berkaitan? | guard |
| Adakah `s.is_empty()`, `c.is_alphabetic()`? | guard |

```rust
struct Pesanan {
    jumlah: u32,
    had: u32,
    ahli: bool,
}

fn keputusan(p: &Pesanan) -> &'static str {
    match p {
        Pesanan { jumlah: 0, .. } => "tolak: kosong",
        Pesanan { jumlah, had, .. } if jumlah > had => "tunggu kelulusan",
        Pesanan { ahli: true, .. } => "terima, beri mata ganjaran",
        Pesanan { ahli: false, .. } => "terima",
    }
}

fn main() {
    for (jumlah, had, ahli) in [(0, 500, true), (900, 500, true), (200, 500, true), (200, 500, false)] {
        println!("{jumlah}: {}", keputusan(&Pesanan { jumlah, had, ahli }));
    }
}
```

```text
0: tolak: kosong
900: tunggu kelulusan
200: terima, beri mata ganjaran
200: terima
```

Perhatikan bahagiannya: tiga lengan ialah pattern. Hanya perbandingan dua medan menjadi guard. Pengkompil masih membuktikan bahawa `true` dan `false` kedua-duanya ditangani.

## Tiga Perkara Tentang Guard

```rust
use std::cell::Cell;

fn main() {
    // 1. Guard meliputi SEMUA pilihan `|`
    let buka = false;
    match 4 {
        4 | 7 if buka => println!("masuk"),
        _ => println!("tutup"),
    }

    // 2. Guard boleh dinilai lebih daripada sekali
    let kali = Cell::new(0);
    let semak = |n: i32| {
        kali.set(kali.get() + 1);
        n > 3
    };
    match (1, 5) {
        (n, _) | (_, n) if semak(n) => println!("jumpa {n}, selepas {} semakan", kali.get()),
        _ => println!("tiada"),
    }

    // 3. Guard yang gagal meneruskan ke lengan SETERUSNYA
    match Some(7) {
        Some(n) if n > 9 => println!("besar: {n}"),
        Some(n) => println!("biasa: {n}"),
        None => println!("tiada"),
    }
}
```

```text
tutup
jumpa 5, selepas 2 semakan
biasa: 7
```

Nombor 2 mengejutkan ramai orang. `(1, 5)` sepadan dengan kedua-dua pilihan, jadi guard dicuba bagi setiap satu. Jangan letak kerja yang mempunyai kesan sampingan di dalam guard: menulis ke log, mengurangkan stok, memanggil pelayan.

## `if let` dalam Guard (Rust 1.95+)

Sejak Rust 1.95, guard boleh membuka pattern kedua, dan nama yang dibukanya boleh digunakan dalam lengan:

```rust
fn huraikan(baris: &str) -> String {
    match baris.split_once('=') {
        Some(("umur", v)) if let Ok(n) = v.parse::<u32>() => format!("umur {n}"),
        Some(("umur", v)) => format!("umur tidak sah: {v:?}"),
        Some((kunci, _)) => format!("kunci tidak dikenali: {kunci}"),
        None => "tiada tanda =".into(),
    }
}

fn main() {
    for baris in ["umur=17", "umur=tujuh", "nama=Ali", "rosak"] {
        println!("{}", huraikan(baris));
    }
}
```

```text
umur 17
umur tidak sah: "tujuh"
kunci tidak dikenali: nama
tiada tanda =
```

Tanpanya anda perlu menulis `match` di dalam `match`. Ia masih guard: pengkompil tidak menganggap `umur` sudah selesai, jadi lengan kedua tetap diperlukan.

---

# BAB 5: Binding — @ Operator 🏷️

`nama @ pattern` bermaksud: uji pattern ini, **dan** simpan nilainya di bawah nama ini.

```rust
fn huraikan(kod: Option<u16>) -> String {
    match kod {
        Some(k @ 200..=299) => format!("berjaya ({k})"),
        Some(k @ (301 | 302 | 307 | 308)) => format!("pergi ke tempat lain ({k})"),
        Some(k @ 400..=499) => format!("salah anda ({k})"),
        Some(k @ 500..=599) => format!("salah kami ({k})"),
        Some(k) => format!("lain ({k})"),
        None => "tiada jawapan".into(),
    }
}

fn main() {
    for kod in [Some(204), Some(302), Some(404), Some(503), Some(700), None] {
        println!("{}", huraikan(kod));
    }
}
```

```text
berjaya (204)
pergi ke tempat lain (302)
salah anda (404)
salah kami (503)
lain (700)
tiada jawapan
```

**Bila ia benar-benar diperlukan?** Untuk `match n { 1..=5 => … }`, `n` sendiri masih ada, jadi `@` tidak wajib. Ia berguna apabila nilai itu berada **di dalam** sesuatu, seperti `Some(…)` di atas, atau datang terus daripada fungsi: `match baca_kod() { k @ 200..=299 => … }`.

Kurungan itu penting. `k @ 301 | 302` dibaca sebagai `(k @ 301) | 302`, dan pilihan kedua tidak mempunyai `k`: E0408.

## Simpan Keseluruhan, Uji Sebahagian

```rust
#[derive(Debug)]
struct Titik {
    x: i32,
    y: i32,
}

fn main() {
    for t in [Titik { x: 0, y: 4 }, Titik { x: 7, y: 3 }] {
        match &t {
            asal @ Titik { x: 0, y } => println!("{asal:?} pada paksi Y, tinggi {y}"),
            Titik { x, y } => println!("({x}, {y})"),
        }
    }
}
```

```text
Titik { x: 0, y: 4 } pada paksi Y, tinggi 4
(7, 3)
```

`asal` ialah seluruh titik. `y` ialah satu medannya. Kedua-duanya pinjaman, kerana kita menulis `match &t`. Dengan `match t`, `asal` akan mengambil titik itu dan `y` mengambil sebahagian daripadanya, yang hanya dibenarkan untuk jenis `Copy`.

## 🧠 Brain Teaser #3

```rust,noplayground
fn huraikan(n: i32) -> String {
    match n {
        0 => "sifar".into(),
        x @ 1..=9 => format!("satu digit ({x})"),
        x if x % 2 == 0 => format!("genap ({x})"),
        x @ (11 | 13 | 17) => format!("perdana kecil ({x})"),
        _ => "lain-lain".into(),
    }
}

fn main() {
    for n in [0, 8, 12, 13, 15, -4] {
        println!("{n}: {}", huraikan(n));
    }
}
```

<details>
<summary>👀 Jawapan</summary>

```text
0: sifar
8: satu digit (8)
12: genap (12)
13: perdana kecil (13)
15: lain-lain
-4: genap (-4)
```

`12` dan `15` berada di luar `1..=9`. `12` genap. `15` bukan genap, bukan 11, 13 atau 17, dan jatuh ke `_`. `-4` juga genap: `-4 % 2` ialah `0`.

Susunan lengan kedua dan ketiga penting: `8` ialah "satu digit", bukan "genap".
</details>

---

# BAB 6: `matches!` dan Jadual Keputusan 🎯

## `matches!`: Pattern sebagai Soalan

```rust
enum Token {
    Nombor(i64),
    Tambah,
    Kali,
    Tamat,
}

fn operator(t: &Token) -> bool {
    matches!(t, Token::Tambah | Token::Kali)
}

fn main() {
    let token = [Token::Nombor(3), Token::Tambah, Token::Nombor(40), Token::Kali, Token::Nombor(5), Token::Tamat];

    println!("operator   : {}", token.iter().filter(|t| operator(t)).count());
    println!("dua digit  : {}", token.iter().filter(|t| matches!(t, Token::Nombor(10..=99))).count());
    println!("genap      : {}", token.iter().filter(|t| matches!(t, Token::Nombor(n) if n % 2 == 0)).count());
}
```

```text
operator   : 2
dua digit  : 1
genap      : 1
```

`matches!(x, P)` ialah `match x { P => true, _ => false }`. Ada `_` di dalamnya: varian baharu akan menjawab `false` tanpa memberitahu anda.

## Dua Nilai Serentak

Letak kedua-duanya dalam satu tuple. `match` itu menjadi sebuah jadual yang boleh dibaca, dan pengkompil memastikan tiada petak kosong:

```rust
#[derive(Debug, Clone, Copy)]
enum Peranan {
    Admin,
    Staf,
    Tetamu,
}

#[derive(Debug, Clone, Copy)]
enum Dokumen {
    Draf,
    Dihantar,
}

fn boleh_ubah(p: Peranan, d: Dokumen) -> bool {
    match (p, d) {
        (Peranan::Admin, _) => true,
        (Peranan::Staf, Dokumen::Draf) => true,
        (Peranan::Staf, Dokumen::Dihantar) => false,
        (Peranan::Tetamu, _) => false,
    }
}

fn main() {
    for p in [Peranan::Admin, Peranan::Staf, Peranan::Tetamu] {
        for d in [Dokumen::Draf, Dokumen::Dihantar] {
            println!("{p:?} + {d:?}: {}", boleh_ubah(p, d));
        }
    }
}
```

```text
Admin + Draf: true
Admin + Dihantar: true
Staf + Draf: true
Staf + Dihantar: false
Tetamu + Draf: false
Tetamu + Dihantar: false
```

Tambah `Dokumen::Diarkib`, dan pengkompil bertanya tentang petak yang tepat:

```rust,compile_fail,E0004
enum Peranan { Admin, Staf, Tetamu }
enum Dokumen { Draf, Dihantar, Diarkib }

fn boleh_ubah(p: Peranan, d: Dokumen) -> bool {
    match (p, d) {
        (Peranan::Admin, _) => true,
        (Peranan::Staf, Dokumen::Draf) => true,
        (Peranan::Staf, Dokumen::Dihantar) => false,
        (Peranan::Tetamu, _) => false,
    }
}

fn main() {
    println!("{}", boleh_ubah(Peranan::Staf, Dokumen::Diarkib));
}
```

```text
error[E0004]: non-exhaustive patterns: `(Peranan::Staf, Dokumen::Diarkib)` not covered
  --> src\main.rs:5:11
   |
 5 |     match (p, d) {
   |           ^^^^^^ pattern `(Peranan::Staf, Dokumen::Diarkib)` not covered
```

Ia **tidak** bertanya tentang `Admin`, kerana baris itu menulis `_`. Bolehkah admin mengubah dokumen yang diarkibkan? Tiada siapa yang ditanya. Untuk kebenaran akses, `_` ialah keputusan dan bukan singkatan. Tulisnya pada baris yang menolak, dan berhati-hati pada baris yang membenarkan.

Bentuk `match (keadaan, peristiwa)` ialah cara biasa menulis mesin keadaan: [Struct & Enum](struct_enum.md#enum-untuk-state-machine) dan [Design Patterns](design_patterns.md#bahagian-8-state-machine-).

---

# 🔬 Di Bawah Tabir

**Masa compile.** Exhaustiveness dan lengan yang tidak boleh dicapai ialah soalan yang sama, ditanya dua kali: *adakah nilai yang sampai ke sini?* Di bawah lengan terakhir, jawapannya mesti "tidak" (jika tidak, E0004). Pada setiap lengan, jawapannya patut "ya" (jika tidak, amaran). Lengan dengan guard tidak dikira sebagai menangkap apa-apa, kerana guard itu mungkin palsu.

**Masa berjalan.** "Atas ke bawah" ialah **maksud** `match`, bukan cara ia mesti dijalankan. Kami mengkompil dua fungsi ini dengan `-O` (x86-64, Windows, rustc 1.100.1), bagi enum dengan lapan varian tanpa data:

```rust,ignore
pub fn nilai(s: S) -> u32 {
    match s { S::A => 11, S::B => 7, S::C => 93, /* … */ S::H => 3 }
}

pub fn berantai(s: S) -> u32 {
    if matches!(s, S::A) { 11 } else if matches!(s, S::B) { 7 } /* … */ else { 3 }
}
```

```text
berantai:
	movzbl	%cl, %eax
	leaq	switch.table.nilai(%rip), %rcx
	movzbl	(%rax,%rcx), %eax
	retq

switch.table.nilai:
	.ascii	"\013\007]\004:\025M\003"

nilai = berantai
```

Tiada perbandingan langsung. Lapan jawapan itu menjadi jadual lapan bait, dan varian menjadi indeksnya. Baris terakhir itu menarik: kedua-dua fungsi begitu serupa sehingga pengkompil menyimpan satu sahaja, dan menjadikan `nilai` nama kedua baginya. (Arahan untuk assembler dibuang daripada petikan ini.)

Apabila setiap lengan memanggil fungsi yang berlainan, ujian yang sama memberi *jump table*: satu lompatan terus ke lengan yang betul.

Jadi, bagi enum begini, `match` tidak dipilih kerana kelajuan. Ia dipilih kerana hanya `match` yang memberi E0004. Kod lain boleh menghasilkan bentuk lain; ukur dahulu sebelum mempercayai sesiapa, termasuk bab ini.

---

# 🧪 Dari Salah ke Betul: 6 Ralat Pattern Biasa

## Ralat 1: E0004 — varian enum baru belum ditangani

```rust,compile_fail,E0004
enum Status {
    Baru,
    Dibayar,
    Dihantar,
    Dibatalkan, // ditambah hari ini
}

fn label(s: &Status) -> &'static str {
    match s {
        Status::Baru => "menunggu bayaran",
        Status::Dibayar => "sedang disediakan",
        Status::Dihantar => "dalam perjalanan",
    }
}

fn main() {
    println!("{}", label(&Status::Dibatalkan));
}
```

```text
error[E0004]: non-exhaustive patterns: `&Status::Dibatalkan` not covered
  --> src\main.rs:9:11
   |
 9 |     match s {
   |           ^ pattern `&Status::Dibatalkan` not covered
   |
note: `Status` defined here
  --> src\main.rs:1:6
   |
 1 | enum Status {
   |      ^^^^^^
...
 5 |     Dibatalkan, // ditambah hari ini
   |     ---------- not covered
   = note: the matched value is of type `&Status`
help: ensure that all possible cases are being handled by adding a match arm with a wildcard pattern or an explicit pattern as shown
   |
12 ~         Status::Dihantar => "dalam perjalanan",
13 ~         &Status::Dibatalkan => todo!(),
   |
```

Ini bukan halangan. Ini senarai kerja. Tambah `Status::Dibatalkan => "dibatalkan"`, bukan `_ => …`, supaya varian seterusnya juga ditanya.

## Ralat 2: E0004 — guard tidak dikira untuk exhaustiveness

```rust,compile_fail,E0004
fn kategori(umur: i32) -> &'static str {
    match umur {
        u if u < 18 => "remaja",
        u if u >= 18 => "dewasa",
    }
}

fn main() {
    println!("{}", kategori(20));
}
```

```text
error[E0004]: non-exhaustive patterns: `i32::MIN..=i32::MAX` not covered
 --> src\main.rs:2:11
  |
2 |     match umur {
  |           ^^^^ pattern `i32::MIN..=i32::MAX` not covered
  |
  = note: the matched value is of type `i32`
  = note: match arms with guards don't count towards exhaustivity
help: ensure that all possible cases are being handled by adding a match arm with a wildcard pattern or an explicit pattern as shown
  |
4 ~         u if u >= 18 => "dewasa",
5 ~         i32::MIN..=i32::MAX => todo!(),
  |
```

Kita tahu kedua-dua guard itu meliputi semuanya. Pengkompil tidak cuba membuktikannya. Beri ia sesuatu yang boleh dibuktikan:

```rust
fn kategori(umur: i32) -> &'static str {
    match umur {
        ..18 => "remaja",
        18.. => "dewasa",
    }
}

fn main() {
    println!("{} {}", kategori(17), kategori(18));
}
```

```text
remaja dewasa
```

Jika guard memang diperlukan, buang `if` pada lengan yang **terakhir**.

## Ralat 3: E0005 — pattern *refutable* dalam `let`

```rust,compile_fail,E0005
fn main() {
    let input: Option<u32> = "42".parse().ok();
    let Some(n) = input;
    println!("{n}");
}
```

```text
error[E0005]: refutable pattern in local binding
 --> src\main.rs:3:9
  |
3 |     let Some(n) = input;
  |         ^^^^^^^ pattern `None` not covered
  |
  = note: `let` bindings require an "irrefutable pattern", like a `struct` or an `enum` with only one variant
  = note: for more information, visit https://doc.rust-lang.org/book/ch19-02-refutability.html
  = note: the matched value is of type `Option<u32>`
help: you might want to use `let...else` to handle the variant that isn't matched
  |
3 |     let Some(n) = input else { todo!() };
  |                         ++++++++++++++++
```

`let` tidak mempunyai lengan kedua. Beri ia satu:

```rust
fn main() {
    let input: Option<u32> = "42".parse().ok();
    let Some(n) = input else {
        println!("bukan nombor");
        return;
    };
    println!("{n}");
}
```

```text
42
```

Butiran: [`let else`](if_let.md#bab-5-let-else--early-return-pattern-) dan [refutable lawan irrefutable](destructuring.md#irrefutable-vs-refutable-patterns).

## Ralat 4: amaran — lengan tidak boleh dicapai (dan bug sebenar!)

Kod ini compile, dan `gred(90)` memulangkan `'B'`:

```rust,noplayground
fn gred(markah: u32) -> char {
    match markah {
        0..=49 => 'E',
        _ => 'B',
        80..=100 => 'A',
    }
}
```

```text
warning: unreachable pattern
 --> src\main.rs:5:9
  |
4 |         _ => 'B',
  |         - matches any value
5 |         80..=100 => 'A',
  |         ^^^^^^^^ no value can reach this
  |
  = note: `#[warn(unreachable_patterns)]` (part of `#[warn(unused)]`) on by default
```

`_` menangkap semuanya, jadi lengan di bawahnya mati. Pindahkan `_` ke hujung.

Amaran yang sama mempunyai punca kedua yang lebih sukar dilihat: **nama yang tersalah eja**.

```rust,noplayground
enum Status {
    Baru,
    Dibayar,
    Dihantar,
}
use Status::*;

fn label(s: &Status) -> &'static str {
    match s {
        Baru => "menunggu bayaran",
        Dibyar => "sedang disediakan",
        Dihantar => "dalam perjalanan",
    }
}
```

```text
warning: unreachable pattern
  --> src\main.rs:12:9
   |
11 |         Dibyar => "sedang disediakan",
   |         ------ matches any value
12 |         Dihantar => "dalam perjalanan",
   |         ^^^^^^^^ no value can reach this
   |
   = note: `#[warn(unreachable_patterns)]` (part of `#[warn(unused)]`) on by default

warning: unused variable: `Dibyar`
  --> src\main.rs:11:9
   |
11 |         Dibyar => "sedang disediakan",
   |         ^^^^^^
   |
   = note: `#[warn(unused_variables)]` (part of `#[warn(unused)]`) on by default
help: you might have meant to pattern match on the similarly named variant `Dibayar`
   |
11 -         Dibyar => "sedang disediakan",
11 +         Status::Dibayar => "sedang disediakan",
   |
help: if this is intentional, prefix it with an underscore
   |
11 |         _Dibyar => "sedang disediakan",
   |         +

warning: variable `Dibyar` should have a snake case name
  --> src\main.rs:11:9
   |
11 |         Dibyar => "sedang disediakan",
   |         ^^^^^^ help: convert the identifier to snake case: `dibyar`
   |
   = note: `#[warn(non_snake_case)]` (part of `#[warn(nonstandard_style)]`) on by default
```

Tiada varian bernama `Dibyar`. Maka ia menjadi **pembolehubah baharu**, yang menerima apa sahaja, dan pesanan yang sudah dihantar dilabel "sedang disediakan". Tiga amaran, satu huruf.

Tulis `Status::Dibyar` dan ia menjadi ralat, bukan amaran. Sebab itu elakkan `use Status::*` berhampiran `match`. Perkara yang sama berlaku pada nama `const`: [Destructuring › Nama dalam Pattern](destructuring.md#nama-dalam-pattern-mencipta-bukan-membandingkan).

## Ralat 5: E0382 — `match` memindahkan nilai

```rust,compile_fail,E0382
fn main() {
    let nama: Option<String> = Some(String::from("Aminah"));
    match nama {
        Some(n) => println!("Hai, {n}"),
        None => println!("Tiada nama"),
    }
    println!("{nama:?}");
}
```

```text
error[E0382]: borrow of partially moved value: `nama`
 --> src\main.rs:7:16
  |
4 |         Some(n) => println!("Hai, {n}"),
  |              - value partially moved here
...
7 |     println!("{nama:?}");
  |                ^^^^ value borrowed here after partial move
  |
  = note: partial move occurs because value has type `String`, which does not implement the `Copy` trait
help: borrow this binding in the pattern to avoid moving the value
  |
4 |         Some(ref n) => println!("Hai, {n}"),
  |              +++
```

Cadangan `ref n` betul. Cara yang lebih biasa ialah meminjam di atas, sekali sahaja:

```rust
fn main() {
    let nama: Option<String> = Some(String::from("Aminah"));
    match &nama {
        Some(n) => println!("Hai, {n}"),
        None => println!("Tiada nama"),
    }
    println!("{nama:?}");
}
```

```text
Hai, Aminah
Some("Aminah")
```

## Ralat 6: edition 2024 — `ref` dalam pattern yang sudah meminjam

Jangan gunakan kedua-dua cara serentak:

```rust,compile_fail
fn main() {
    let nama: Option<String> = Some(String::from("Aminah"));
    match &nama {
        Some(ref n) => println!("Hai, {n}"),
        None => println!("Tiada nama"),
    }
}
```

```text
error: cannot explicitly borrow within an implicitly-borrowing pattern
 --> src\main.rs:4:14
  |
4 |         Some(ref n) => println!("Hai, {n}"),
  |              ^^^ explicit `ref` binding modifier not allowed when implicitly borrowing
  |
  = note: for more information, see <https://doc.rust-lang.org/reference/patterns.html#binding-modes>
note: matching on a reference type with a non-reference pattern implicitly borrows the contents
 --> src\main.rs:4:9
  |
4 |         Some(ref n) => println!("Hai, {n}"),
  |         ^^^^^^^^^^^ this non-reference pattern matches on a reference type `&_`
help: remove the unnecessary binding modifier
  |
4 -         Some(ref n) => println!("Hai, {n}"),
4 +         Some(n) => println!("Hai, {n}"),
  |
```

Buang `ref`. Kod edition 2021 yang menulis `Some(ref n)` pada `&x` akan menemui ralat ini apabila dinaikkan ke edition 2024. Ia tidak mempunyai kod `E`.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …menulis `_ =>` pada enum anda sendiri | varian baharu masuk ke situ, senyap | senaraikan semuanya |
| …menyusun guard dari kecil ke besar | lengan bawah mati, tanpa amaran | julat |
| …menulis `match x` pada `String` yang diperlukan lagi | E0382 (Ralat 5) | `match &x` |
| …menulis `x @ 1 \| 2` | E0408: `x` tiada dalam pilihan kedua | `x @ (1 \| 2)` |
| …memberi `f64::NAN` kepada `match` dengan `..0.0` dan `0.0..` | kedua-duanya tidak sepadan, jadi `_` tetap wajib | tangani `is_nan()` dahulu |
| …mengubah data di dalam guard | ia mungkin berlaku dua kali, atau untuk lengan yang akhirnya tidak dipilih | ubah di dalam badan lengan |
| …menulis `match` untuk satu kes | berfungsi, tetapi panjang | [`if let`](if_let.md), `let else`, `matches!` |

---

# 🏗️ Makmal: Interpreter Ekspresi

Sebuah kalkulator kecil. Setiap ekspresi ialah pokok: `(x + y) * 2` ialah satu `Kali` dengan `Tambah` di sebelah kirinya.

```text
        Dua(Kali)
        /       \
  Dua(Tambah)   Tetap(2)
   /      \
Nama(x)  Nama(y)
```

Bentuk yang sama terdapat dalam penghurai SQL, templat Askama, dan pengkompil Rust sendiri. `Box` diperlukan kerana `Expr` mengandungi `Expr`: [Smart Pointers](smart_pointers.md).

## Kod Permulaan

`cargo new kalkulator`, kemudian `src/main.rs`. Bahagian atas dan pemeriksa sudah siap. (`?` memulangkan ralat dengan segera: [Option & Result](option_result.md).)

```rust
use std::collections::HashMap;
use std::fmt;

#[derive(Debug, Clone, Copy, PartialEq)]
enum Nilai {
    Nombor(i64),
    Bool(bool),
}
use Nilai::{Bool, Nombor};

#[derive(Debug, Clone, Copy, PartialEq)]
enum Op {
    Tambah,
    Tolak,
    Kali,
    Bahagi,
    Kurang, // a < b, hasilnya Bool
}

/// Pokok ekspresi. `Box` kerana Expr mengandungi Expr.
#[derive(Debug, PartialEq)]
enum Expr {
    Tetap(Nilai),
    Nama(&'static str),
    Negatif(Box<Expr>),
    Dua(Op, Box<Expr>, Box<Expr>),
    Jika(Box<Expr>, Box<Expr>, Box<Expr>), // syarat, ya, tidak
}

impl fmt::Display for Expr {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Expr::Tetap(Nombor(n)) => write!(f, "{n}"),
            Expr::Tetap(Bool(b)) => write!(f, "{b}"),
            Expr::Nama(s) => write!(f, "{s}"),
            Expr::Negatif(e) => write!(f, "-{e}"),
            Expr::Dua(op, a, b) => {
                let simbol = match op {
                    Op::Tambah => '+',
                    Op::Tolak => '-',
                    Op::Kali => '*',
                    Op::Bahagi => '/',
                    Op::Kurang => '<',
                };
                write!(f, "({a} {simbol} {b})")
            }
            Expr::Jika(s, y, t) => write!(f, "jika {s} maka {y} lain {t}"),
        }
    }
}

type Nama = HashMap<&'static str, Nilai>;

#[derive(Debug, PartialEq)]
enum Ralat {
    TiadaNama(&'static str),
    BahagiSifar,
    Limpah,
    SalahJenis,
    BelumSiap, // TODO: buang varian ini di akhir
}

/// Satu operasi ke atas dua nilai yang sudah siap.
fn kira(_op: Op, _a: Nilai, _b: Nilai) -> Result<Nilai, Ralat> {
    Err(Ralat::BelumSiap) // TODO: tugasan 2, 3 dan 4
}

fn nilaikan(e: &Expr, nama: &Nama) -> Result<Nilai, Ralat> {
    match e {
        Expr::Tetap(n) => Ok(*n),
        Expr::Nama(s) => nama.get(s).copied().ok_or(Ralat::BelumSiap), // TODO: tugasan 1
        _ => Err(Ralat::BelumSiap), // TODO: buang `_`, dan biar pengkompil menyenaraikan kerja anda
    }
}

/// Kira apa yang boleh dikira tanpa nama. Tidak boleh mengubah jawapan ATAU ralat.
fn ringkas(e: Expr) -> Expr {
    e // TODO: tugasan 6
}

fn num(n: i64) -> Expr {
    Expr::Tetap(Nombor(n))
}
fn neg(e: Expr) -> Expr {
    Expr::Negatif(Box::new(e))
}
fn dua(op: Op, a: Expr, b: Expr) -> Expr {
    Expr::Dua(op, Box::new(a), Box::new(b))
}
fn jika(syarat: Expr, ya: Expr, tidak: Expr) -> Expr {
    Expr::Jika(Box::new(syarat), Box::new(ya), Box::new(tidak))
}

fn main() {
    use Expr::Nama as N;
    use Op::*;
    let nama = Nama::from([("x", Nombor(10)), ("y", Nombor(3)), ("aktif", Bool(true))]);
    let n = |e: Expr| nilaikan(&e, &nama);
    let sifar = || dua(Bahagi, num(1), num(0));

    for e in [
        dua(Kali, dua(Tambah, N("x"), N("y")), num(2)),
        jika(dua(Kurang, num(5), N("x")), neg(N("y")), sifar()),
        dua(Bahagi, N("x"), dua(Tolak, N("y"), num(3))),
        dua(Tambah, N("z"), num(1)),
    ] {
        match nilaikan(&e, &nama) {
            Ok(Nombor(n)) => println!("{e} = {n}"),
            Ok(Bool(b)) => println!("{e} = {b}"),
            Err(r) => println!("{e} ! {r:?}"),
        }
    }

    let semakan = [
        (
            "nama dan negatif",
            n(neg(N("x"))) == Ok(Nombor(-10))
                && n(neg(N("z"))) == Err(Ralat::TiadaNama("z"))
                && n(neg(N("aktif"))) == Err(Ralat::SalahJenis)
                && n(neg(num(i64::MIN))) == Err(Ralat::Limpah),
        ),
        (
            "operasi nombor",
            [Tambah, Tolak, Kali, Bahagi].map(|op| kira(op, Nombor(10), Nombor(3)))
                == [13, 7, 30, 3].map(|n| Ok(Nombor(n)))
                && n(dua(Kurang, N("y"), N("x"))) == Ok(Bool(true))
                && n(dua(Kurang, N("x"), N("x"))) == Ok(Bool(false))
                && n(dua(Kali, num(i64::MAX), num(2))) == Err(Ralat::Limpah),
        ),
        (
            "salah jenis",
            [(Bool(true), Nombor(1)), (Nombor(1), Bool(true)), (Bool(true), Bool(false))]
                .iter()
                .all(|&(a, b)| kira(Tambah, a, b) == Err(Ralat::SalahJenis)),
        ),
        (
            "bahagi",
            kira(Bahagi, Nombor(7), Nombor(0)) == Err(Ralat::BahagiSifar)
                && kira(Bahagi, Nombor(0), Nombor(7)) == Ok(Nombor(0))
                && kira(Bahagi, Nombor(i64::MIN), Nombor(-1)) == Err(Ralat::Limpah),
        ),
        (
            "jika: satu cabang sahaja",
            n(jika(N("aktif"), num(1), sifar())) == Ok(Nombor(1))
                && n(jika(dua(Kurang, N("x"), N("y")), sifar(), num(2))) == Ok(Nombor(2))
                && n(jika(N("x"), num(1), num(2))) == Err(Ralat::SalahJenis),
        ),
        (
            "ringkas: jawapan dan ralat kekal",
            ringkas(dua(Kali, dua(Tambah, num(2), neg(num(5))), N("x"))) == dua(Kali, num(-3), N("x"))
                && ringkas(jika(dua(Kurang, num(1), num(2)), N("x"), N("z"))) == N("x")
                && ringkas(dua(Kali, sifar(), num(0))) == dua(Kali, sifar(), num(0))
                && ringkas(dua(Kali, N("z"), num(0))) == dua(Kali, N("z"), num(0)),
        ),
    ];
    for (nama, ok) in semakan {
        println!("[{}] {nama}", if ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
}
```

```text
((x + y) * 2) ! BelumSiap
jika (5 < x) maka -y lain (1 / 0) ! BelumSiap
(x / (y - 3)) ! BelumSiap
(z + 1) ! BelumSiap
[ ] nama dan negatif
[ ] operasi nombor
[ ] salah jenis
[ ] bahagi
[ ] jika: satu cabang sahaja
[ ] ringkas: jawapan dan ralat kekal
0/6 lulus
```

## Tugasan

Ubah `Ralat`, `kira`, `nilaikan` dan `ringkas` sahaja.

1. **Buang `_` dalam `nilaikan`** dan jalankan `cargo check`. Pengkompil memberi senarai kerja anda. Nama yang tiada: `TiadaNama`. `Negatif(e)` ialah `0 - e`.
2. `kira`: lima operasi. Jika hasilnya tidak muat dalam `i64`, `Limpah`. Jangan guna `_` pada `Op`.
3. `kira`: jika salah satu bukan nombor, `SalahJenis`.
4. `kira`: bahagi dengan sifar ialah `BahagiSifar`. `i64::MIN / -1` ialah `Limpah`.
5. `Jika`: nilaikan **satu** cabang sahaja. Syarat mesti `Bool`; nombor ialah `SalahJenis`.
6. `ringkas`: `(2 + 3) * x` menjadi `5 * x`. `jika 1 < 2 maka x lain z` menjadi `x`. Ekspresi yang akan gagal mesti **kekal**.

Akhirnya, buang `BelumSiap`. Jika ada tempat yang masih menggunakannya, pengkompil akan memberitahu.

<details>
<summary>💡 Petunjuk 1: jenis dahulu</summary>

`let (Nombor(a), Nombor(b)) = (a, b) else { return Err(Ralat::SalahJenis) };` Selepas baris itu, `match op` hanya perlu memikirkan nombor, dan ia boleh exhaustive tanpa `_`.
</details>

<details>
<summary>💡 Petunjuk 2: limpahan dan sifar</summary>

`a.checked_add(b)` memulangkan `Option<i64>`. `checked_div` memulangkan `None` bagi sifar **dan** limpahan, jadi sifar mesti diasingkan dahulu dengan guard: `Op::Bahagi if b == 0 => …`.
</details>

<details>
<summary>💡 Petunjuk 3: `ringkas`</summary>

Ringkaskan anak dahulu, kemudian lihat hasilnya: `match (ringkas(*a), ringkas(*b)) { … }`. `*a` mengeluarkan `Expr` daripada `Box`. Jika kedua-duanya `Tetap` dan `kira` berjaya, gabungkan. `if let` guard sesuai di sini.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan semuanya di antara `type Nama` dan `fn num`:

```rust,ignore
#[derive(Debug, PartialEq)]
enum Ralat {
    TiadaNama(&'static str),
    BahagiSifar,
    Limpah,
    SalahJenis,
}

/// Satu operasi ke atas dua nilai yang sudah siap.
fn kira(op: Op, a: Nilai, b: Nilai) -> Result<Nilai, Ralat> {
    // Jenis dahulu, sekali sahaja. Selepas ini a dan b ialah i64.
    let (Nombor(a), Nombor(b)) = (a, b) else {
        return Err(Ralat::SalahJenis);
    };
    let hasil = match op {
        Op::Tambah => a.checked_add(b),
        Op::Tolak => a.checked_sub(b),
        Op::Kali => a.checked_mul(b),
        Op::Bahagi if b == 0 => return Err(Ralat::BahagiSifar), // mesti sebelum lengan Bahagi biasa
        Op::Bahagi => a.checked_div(b),
        Op::Kurang => return Ok(Bool(a < b)),
    };
    hasil.map(Nombor).ok_or(Ralat::Limpah)
}

fn nilaikan(e: &Expr, nama: &Nama) -> Result<Nilai, Ralat> {
    match e {
        Expr::Tetap(n) => Ok(*n),
        Expr::Nama(s) => nama.get(s).copied().ok_or(Ralat::TiadaNama(s)),
        Expr::Negatif(e) => kira(Op::Tolak, Nombor(0), nilaikan(e, nama)?),
        Expr::Dua(op, a, b) => kira(*op, nilaikan(a, nama)?, nilaikan(b, nama)?),
        Expr::Jika(syarat, ya, tidak) => match nilaikan(syarat, nama)? {
            Bool(true) => nilaikan(ya, nama),
            Bool(false) => nilaikan(tidak, nama),
            Nombor(_) => Err(Ralat::SalahJenis),
        },
    }
}

/// Kira apa yang boleh dikira tanpa nama. Tidak boleh mengubah jawapan ATAU ralat.
fn ringkas(e: Expr) -> Expr {
    match e {
        Expr::Tetap(_) | Expr::Nama(_) => e,
        Expr::Negatif(e) => match ringkas(*e) {
            Expr::Tetap(n) if let Ok(n) = kira(Op::Tolak, Nombor(0), n) => Expr::Tetap(n),
            e => Expr::Negatif(Box::new(e)),
        },
        Expr::Dua(op, a, b) => match (ringkas(*a), ringkas(*b)) {
            (Expr::Tetap(a), Expr::Tetap(b)) if let Ok(n) = kira(op, a, b) => Expr::Tetap(n),
            (a, b) => Expr::Dua(op, Box::new(a), Box::new(b)),
        },
        Expr::Jika(syarat, ya, tidak) => match ringkas(*syarat) {
            Expr::Tetap(Bool(true)) => ringkas(*ya),
            Expr::Tetap(Bool(false)) => ringkas(*tidak),
            syarat => Expr::Jika(Box::new(syarat), Box::new(ringkas(*ya)), Box::new(ringkas(*tidak))),
        },
    }
}
```

```text
((x + y) * 2) = 26
jika (5 < x) maka -y lain (1 / 0) = -3
(x / (y - 3)) ! BahagiSifar
(z + 1) ! TiadaNama("z")
[x] nama dan negatif
[x] operasi nombor
[x] salah jenis
[x] bahagi
[x] jika: satu cabang sahaja
[x] ringkas: jawapan dan ralat kekal
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **E0004 ialah alat perancangan.** Dengan membuang `_`, anda mendapat senarai tugasan yang tepat daripada pengkompil.
- **Dua `match` yang kecil lebih baik daripada satu yang besar.** Jenis diselesaikan dahulu. Selepas itu `match op` tiada `_`, dan operator baharu akan menjadi ralat di sana.
- **Lengan `Bahagi` yang berguard mesti di atas.** Terbalikkannya, dan `x / 0` memberi `Limpah`. Kali ini pengkompil memberi amaran, kerana lengan yang di atas ialah pattern tanpa guard.
- **`x * 0` tidak boleh menjadi `0`.** Jika `x` tiada, atau ialah `1 / 0`, jawapannya ialah ralat. Memendekkannya akan menyembunyikan ralat itu.

## 🏆 Cabaran

1. Tambah `Op::Baki` (`%`). Kira berapa tempat yang ditunjuk oleh pengkompil sebelum ia compile semula.
2. Tambah `Expr::Biar(nama, nilai, badan)`: `biar a = 5 dalam a * 2`.
3. Cetak dengan kurungan yang minimum: `(x + y) * 2`, tetapi `x + y * 2`.
4. Tulis `fn nama_diguna(e: &Expr) -> Vec<&str>`, tanpa ulangan.
5. Tulis penghurai yang menukar teks `"3 + 4 * 2"` kepada `Expr`, dengan keutamaan yang betul.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

**Dua** tempat, kedua-duanya E0004: `match op` dalam `Display` dan `match op` dalam `kira`.

```rust,ignore
// Display
Op::Baki => '%',

// kira
Op::Bahagi | Op::Baki if b == 0 => return Err(Ralat::BahagiSifar),
Op::Bahagi => a.checked_div(b),
Op::Baki => Some(a.wrapping_rem(b)),
```

Pengkompil tidak menunjuk tempat ketiga: guard `b == 0`. Jika anda hanya menambah `Op::Baki => a.checked_rem(b)`, kod itu compile, tetapi `7 % 0` memberi `Limpah`. Exhaustive bermaksud setiap varian ada lengan. Ia tidak bermaksud lengan itu betul.

Kenapa `wrapping_rem`? `i64::MIN % -1` ialah 0, dan 0 muat. `checked_rem` memberi `None` untuk pasangan itu.

</details>

<details><summary>Jawapan 2</summary>

Tambah `Biar(&'static str, Box<Expr>, Box<Expr>)` pada `Expr`. Pengkompil menunjuk tiga tempat:

```rust,ignore
// Display
Expr::Biar(s, nilai, badan) => write!(f, "biar {s} = {nilai} dalam {badan}"),

// nilaikan
Expr::Biar(s, nilai, badan) => {
    let mut dalam = nama.clone();
    dalam.insert(s, nilaikan(nilai, nama)?);
    nilaikan(badan, &dalam)
}

// ringkas
Expr::Biar(s, nilai, badan) => Expr::Biar(s, Box::new(ringkas(*nilai)), Box::new(ringkas(*badan))),
```

- `nilai` dikira dengan `nama` yang **luar**, jadi `biar x = x + 1 dalam x` berfungsi.
- `clone` memastikan nama itu hilang selepas `badan`. Jika anda mengubah peta yang sama, `x` yang asal akan tertimpa.
- `ringkas` tidak membuang `Biar`, walaupun `badan` tidak menggunakan nama itu. `biar a = 1 / 0 dalam 2` ialah ralat, dan ralat mesti kekal.

</details>

<details><summary>Jawapan 3</summary>

Setiap ekspresi ada kekuatan. Kurungan hanya perlu apabila anak lebih longgar daripada yang diminta oleh induknya. Ganti seluruh `impl fmt::Display for Expr`:

```rust,ignore
fn cetak(e: &Expr, min: u8, f: &mut fmt::Formatter) -> fmt::Result {
    let kuat = match e {
        Expr::Jika(..) => 0,
        Expr::Dua(Op::Kurang, ..) => 1,
        Expr::Dua(Op::Tambah | Op::Tolak, ..) => 2,
        Expr::Dua(Op::Kali | Op::Bahagi, ..) => 3,
        Expr::Negatif(_) | Expr::Tetap(_) | Expr::Nama(_) => 4,
    };
    if kuat < min {
        write!(f, "(")?;
        cetak(e, 0, f)?;
        return write!(f, ")");
    }
    match e {
        Expr::Tetap(Nombor(n)) => write!(f, "{n}"),
        Expr::Tetap(Bool(b)) => write!(f, "{b}"),
        Expr::Nama(s) => write!(f, "{s}"),
        Expr::Negatif(e) => {
            write!(f, "-")?;
            cetak(e, 4, f)
        }
        Expr::Dua(op, a, b) => {
            let simbol = match op {
                Op::Tambah => '+',
                Op::Tolak => '-',
                Op::Kali => '*',
                Op::Bahagi => '/',
                Op::Kurang => '<',
            };
            cetak(a, kuat, f)?;
            write!(f, " {simbol} ")?;
            cetak(b, kuat + 1, f)
        }
        Expr::Jika(s, y, t) => write!(f, "jika {s} maka {y} lain {t}"),
    }
}

impl fmt::Display for Expr {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        cetak(self, 0, f)
    }
}
```

Jika anda sudah membuat jawapan 1 dan 2: `Op::Baki` berkekuatan 3, sama seperti `Kali`, dan `Expr::Biar(..)` berkekuatan 0, sama seperti `Jika`.

`kuat + 1` di sebelah kanan ialah bahagian yang mudah terlepas. `(10 - 3) - 2` tidak perlu kurungan, tetapi `10 - (3 - 2)` perlu, walaupun kedua-dua operatornya sama kuat.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
fn nama_diguna(e: &Expr) -> Vec<&str> {
    fn kumpul<'a>(e: &'a Expr, hasil: &mut Vec<&'a str>) {
        match e {
            Expr::Tetap(_) => {}
            Expr::Nama(s) if hasil.contains(s) => {}
            Expr::Nama(s) => hasil.push(s),
            Expr::Negatif(e) => kumpul(e, hasil),
            Expr::Dua(_, a, b) => {
                kumpul(a, hasil);
                kumpul(b, hasil);
            }
            Expr::Jika(syarat, ya, tidak) => {
                for e in [syarat, ya, tidak] {
                    kumpul(e, hasil);
                }
            }
        }
    }
    let mut hasil = Vec::new();
    kumpul(e, &mut hasil);
    hasil
}
```

Satu `Vec` dihantar ke semua cabang, jadi ulangan dapat dikesan di seluruh pokok, dan susunannya ikut kemunculan pertama. `contains` mencari satu demi satu. Itu memadai untuk beberapa nama; untuk beribu-ribu, guna `HashSet`.

Kedua-dua cabang `Jika` dikira, walaupun hanya satu yang akan dinilai. Fungsi ini menjawab "nama apa yang **mungkin** diperlukan".

Jika anda sudah menambah `Biar`, nama yang diikatnya tidak perlu dibekalkan dari luar:

```rust,ignore
Expr::Biar(s, nilai, badan) => {
    kumpul(nilai, hasil);
    for n in nama_diguna(badan) {
        if n != *s && !hasil.contains(&n) {
            hasil.push(n);
        }
    }
}
```

</details>

<details><summary>Jawapan 5</summary>

Setiap fungsi memulangkan ekspresi **dan** teks yang tinggal. `min` ialah kekuatan paling rendah yang boleh diambil:

```rust,ignore
fn ungkapan(teks: &'static str, min: u8) -> Option<(Expr, &'static str)> {
    let (mut kiri, mut baki) = atom(teks)?;
    loop {
        baki = baki.trim_start();
        let (op, kuat) = match baki.as_bytes() {
            [b'<', ..] => (Op::Kurang, 1),
            [b'+', ..] => (Op::Tambah, 2),
            [b'-', ..] => (Op::Tolak, 2),
            [b'*', ..] => (Op::Kali, 3),
            [b'/', ..] => (Op::Bahagi, 3),
            _ => return Some((kiri, baki)),
        };
        if kuat < min {
            return Some((kiri, baki)); // biar pemanggil yang mengambilnya
        }
        let (kanan, selepas) = ungkapan(&baki[1..], kuat + 1)?;
        (kiri, baki) = (dua(op, kiri, kanan), selepas);
    }
}

/// Nombor, nama, atau `( … )`.
fn atom(teks: &'static str) -> Option<(Expr, &'static str)> {
    let teks = teks.trim_start();
    if let Some(dalam) = teks.strip_prefix('(') {
        let (e, baki) = ungkapan(dalam, 1)?;
        return Some((e, baki.strip_prefix(')')?));
    }
    let hujung = teks.find(|c: char| !c.is_alphanumeric()).unwrap_or(teks.len());
    let (kata, baki) = teks.split_at(hujung);
    let e = match kata.as_bytes() {
        [] => return None,
        [b'0'..=b'9', ..] => num(kata.parse().ok()?),
        _ => Expr::Nama(kata),
    };
    Some((e, baki))
}

fn hurai(teks: &'static str) -> Option<Expr> {
    match ungkapan(teks, 1)? {
        (e, "") => Some(e),
        _ => None, // ada baki, seperti "3 4"
    }
}
```

`hurai("3 + 4 * 2")` memberi `(3 + (4 * 2))`, iaitu 11. Selepas `+`, bahagian kanan hanya menerima operator berkekuatan 3 ke atas, jadi ia mengambil `4 * 2` sekali gus. `kuat + 1` yang sama menjadikan `10 - 3 - 2` bermaksud `(10 - 3) - 2`.

`&'static str` datang daripada `Nama(&'static str)` dalam makmal. Untuk teks daripada pengguna, tukar varian itu kepada `Nama(String)`. Tanda negatif di hadapan (`-x`) dan `jika` belum disokong; kedua-duanya milik `atom`.

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.**

```rust,noplayground
let n = 6;
match n {
    x if x > 5 => println!("A"),
    6 => println!("B"),
    _ => println!("C"),
}
```

<details><summary>Jawapan</summary>

`A`. Lengan pertama yang sepadan menang, walaupun `6` lebih tepat. Tiada amaran, kerana lengan pertama mempunyai guard.
</details>

**2. Pilihan berganda.** Lengan mana yang **tidak** dikira apabila pengkompil menyemak exhaustiveness?

- A) `1..=9`  B) `Some(_)`  C) `n if n > 0`  D) `a | b`

<details><summary>Jawapan</summary>

**C.** Guard hanya dinilai semasa program berjalan.
</details>

**3. Cari bug.**

```rust,noplayground
fn gred(markah: u32) -> char {
    match markah {
        80..=100 => 'A',
        0..=49 => 'E',
        _ => 'B',
    }
}
```

<details><summary>Jawapan</summary>

`gred(950)` ialah `'B'`. `_` sepatutnya bermaksud 50 hingga 79, tetapi ia juga menerima setiap nombor di atas 100. Tulis `50..80 => 'B'`, dan pengkompil bertanya apa yang patut berlaku dari 101 ke atas. Jawapan yang baik ialah `Option<char>` dengan `101.. => None`.
</details>

**4. Terangkan ralat.** `match &nama { Some(ref n) => … }` dahulunya compile. Kini tidak.

<details><summary>Jawapan</summary>

Projek itu dinaikkan ke edition 2024. `match &nama` sudah menjadikan `n` pinjaman, dan `ref` meminta perkara yang sama sekali lagi. Buang `ref`. [Ralat 6](#ralat-6-edition-2024--ref-dalam-pattern-yang-sudah-meminjam).
</details>

**5. Betulkan.** `match (peranan, dokumen) { (Admin, _) => true, (_, _) => false }`. Bos mahu setiap jenis dokumen baharu dibincangkan dahulu.

<details><summary>Jawapan</summary>

Dua `_` itu menjawab bagi pihak bos. Senaraikan setiap varian `Dokumen` pada baris `Admin`, dan juga bagi peranan yang lain. Dokumen baharu kemudian menjadi E0004.
</details>

**6. Senario.** `Status` digunakan dalam 30 `match`. Pasukan mahu menambah `Dikembalikan`. Bagaimana anda memastikan tiada yang terlepas?

<details><summary>Jawapan</summary>

Tambah varian itu dan jalankan `cargo check`: setiap `match` tanpa `_` memberi E0004. Kemudian cari yang tidak akan menjerit: `_ =>` pada `Status`, `matches!` dan `if let`. Semuanya terus compile dengan jawapan lama.
</details>

---

# 📌 Intipati

- Lengan pertama yang sepadan menang. Khusus di atas, umum di bawah.
- Pengkompil menyemak **pattern**. Ia hanya mempercayai **guard**.
- Julat yang tidak bertindih lebih selamat daripada tangga `if`. Pertindihan separa hanya ditegur oleh clippy.
- `_` pada enum sendiri mematikan amaran masa depan anda.
- `match x` mengambil, `match &x` melihat, `match &mut x` mengubah.
- `nama @ pattern` menguji dan menyimpan. Letak kurungan pada `|`.
- Dua nilai? Satu tuple, satu jadual.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [if let, while let, let else](if_let.md) | **Seterusnya:** apabila hanya satu kes penting |
| [Destructuring](destructuring.md) | struct, tuple, slice, parameter dan `for` |
| [Struct & Enum](struct_enum.md) | mereka bentuk enum yang dipadankan |
| [Option & Result](option_result.md) | dua enum yang paling kerap anda `match` |
| [Ownership](ownership.md) | kenapa `match x` memindahkan |
| [Macro](macros_declarative.md) | corak yang sama, untuk kod |

---

# 📋 Rujukan Pantas: Pattern

| Pattern | Sepadan dengan | Nota |
|---|---|---|
| `5`, `'a'`, `"ya"`, `true` | nilai itu | `String` → `.as_str()` |
| `1..=5`, `1..5` | 1–5, 1–4 | `..` sejak 1.80 |
| `..0`, `10..` | tanpa had | |
| `'a'..='z'` | julat `char` | `'é'` tidak termasuk |
| `HAD` (`const`) | nilai `const` itu | tersalah eja = pembolehubah |
| `n` | apa sahaja, disimpan | |
| `_` | apa sahaja, tidak disimpan dan tidak dipindahkan | |
| `A \| B` | salah satu | nama yang sama dalam kedua-duanya |
| `n @ 1..=5` | julat, disimpan | `n @ (1 \| 2)` |
| `(a, _)`, `Titik { x, .. }`, `Some(n)` | bentuk itu | [Destructuring](destructuring.md) |
| `[]`, `[x]`, `[a, .., z]`, `[a, baki @ ..]` | slice mengikut panjang | |
| `P if syarat` | `P`, dan syarat benar | tidak dikira untuk exhaustiveness |
| `P if let Q = …` | `P`, dan `Q` sepadan | Rust 1.95+ |

| Mahu | Tulis |
|---|---|
| ya atau tidak | `matches!(x, P)` |
| satu kes sahaja | `if let P = x { … }` |
| teruskan hanya jika sepadan | `let P = x else { return };` |
| ulang selagi sepadan | `while let P = x { … }` |
| dua nilai | `match (a, b) { … }` |

---

*Beri pengkompil pattern, dan ia akan menjaga anda. Beri ia guard, dan ia akan mempercayai anda.* 🦀
