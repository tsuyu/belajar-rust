# 🔢 Nombor Besar: Apabila Nombor Tidak Muat

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Asas Bahasa](asas_bahasa.md)
>
> 🎯 **Anda akan boleh:**
> - pilih saiz daripada nombor terbesar, termasuk yang di tengah pengiraan
> - jawab overflow mengikut maksud: `checked`, `saturating`, `wrapping` atau `strict`
> - elak perangkap purata, peratus, beza dan `sum`
> - hantar ID besar ke JavaScript tanpa rosak
> - tahu bila `f64` sesuai, dan bila `Decimal` atau integer diperlukan
> - guna `u128` dan `BigUint` apabila `u64` tidak cukup
> - baca dan betulkan 5 ralat nombor yang biasa
>
> ➡️ **Seterusnya:** [Null vs Rust](null_vs_rust.md) · 🔗 **Berkaitan:** [Currency Handling](currency_handling_rust.md), [Type Conversions](type_conversions.md), [Cargo & Projek](cargo.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi nombor yang tidak muat: overflow dan empat cara menjawabnya, had `f64`, `u128`, `BigUint`, dan `Decimal`.
> Jadual jenis integer dan contoh pertama overflow → [Asas Bahasa](asas_bahasa.md#integer). Wang dan cara membundarkannya → [Currency Handling](currency_handling_rust.md). `as` dan `TryFrom` → [Type Conversions](type_conversions.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows, dengan num-bigint 0.4.8 dan rust_decimal 1.43.0. Laluan fail dalam mesej ralat dibuang, dan beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Server yang Jadi Muda Semula

Server anda melaporkan sudah berapa milisaat ia hidup. Fungsinya satu baris, dan ujiannya lulus:

```rust,should_panic
/// Berapa milisaat server sudah hidup?
fn milisaat(hari: u32) -> u32 {
    hari * 86_400_000
}

fn main() {
    for hari in [1, 49, 50] {
        println!("hari {hari}: {} ms", milisaat(hari));
    }
}
```

Di server, binaan `--release`:

```text
hari 1: 86400000 ms
hari 49: 4233600000 ms
hari 50: 25032704 ms
```

Pada hari ke-50, server menyangka ia baru hidup **tujuh jam**. Sesi yang sepatutnya tamat, tidak tamat. Tiada panic, tiada log, tiada amaran. `u32` hanya sampai 4,294,967,295, dan milisaat menghabiskannya dalam 49.7 hari. Windows 95 pernah tergantung kerana nombor yang sama.

Di komputer anda, `cargo run` biasa memberi jawapan yang lebih jujur:

```text
hari 1: 86400000 ms
hari 49: 4233600000 ms

attempt to multiply with overflow
```

Tetapi siapa yang menguji hari ke-50?

Pembetulannya satu perkataan, dan **tempatnya** penting:

```rust
fn lambat(hari: u32) -> u64 {
    u64::from(hari.wrapping_mul(86_400_000)) // darab dahulu: sudah rosak semasa ditukar
}

fn milisaat(hari: u32) -> u64 {
    u64::from(hari) * 86_400_000 // tukar dahulu, kemudian darab
}

fn main() {
    println!("{}", lambat(50));
    println!("{}", milisaat(50));
}
```

```text
25032704
4320000000
```

(`wrapping_mul` di sini meniru apa yang `*` lakukan dalam release.)

Bab ini tentang nombor yang salah tanpa sebarang ralat, dan cara memilih supaya ia tidak senyap.

## 🤔 Fikir Dulu

1. `let peratus = guna * 100 / had;`. Hasilnya tidak pernah melebihi 100. Bolehkah ia overflow?
2. Server menghantar `{"id": 9007199254740993}` kepada JavaScript. Apa yang diterimanya?
3. `Decimal` dibuat untuk ketepatan. Berapakah 1 ÷ 3 × 3?

<details>
<summary>💡 Petunjuk</summary>

1. Boleh. Tengahnya yang besar. [Bab 3](#bab-3-perangkap-di-tengah-pengiraan-).
2. Nombor orang lain. [Bab 4](#bab-4-nombor-yang-keluar-dari-rust-).
3. Bukan 1. [Bab 6](#bab-6-decimal-).
</details>

## 🗺️ Visual: Meter yang Berpusing

```text
                 u8:  0 ........................ 255
                      ▲                           │
                      └───────── + 1 ─────────────┘

   250 + 10 = ?
     checked_add      →  None        "tidak muat"
     saturating_add   →  255         "berhenti di hujung"
     wrapping_add     →  4           "pusing semula"
     strict_add       →  panic       "ini bug, berhenti"
```

## 🧾 Analogi: Meter Kereta Lama

Meter dengan lima digit menunjukkan 99,999, kemudian 00,000. Kereta itu tidak menjadi baru. Meter itu cuma kehabisan digit, dan ia **tidak memberitahu sesiapa**.

---

## Peta Pembelajaran

```text
Bab 1  → Pilih saiz daripada nombor terbesar
Bab 2  → Empat jawapan apabila tidak muat
Bab 3  → Perangkap di tengah pengiraan
Bab 4  → Nombor yang keluar dari Rust
Bab 5  → Float: hampir, bukan tepat
Bab 6  → Decimal
Bab 7  → BigUint: tiada had
Bab 8  → Pilih
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Kuota Storan
```

---

# BAB 1: Pilih Saiz daripada Nombor Terbesar 📏

Bukan "berapa nilainya hari ini?", tetapi "berapa yang **terbesar**, termasuk di tengah pengiraan?"

| Jenis | Terbesar | Habis apabila… |
|---|---|---|
| `u8` | 255 | umur masih muat; hari dalam setahun tidak |
| `u16` | 65,535 | port muat; baris Excel tidak |
| `i32` | 2,147,483,647 | saat sejak 1970: tahun 2038 |
| `u32` | 4,294,967,295 | bait: fail 4.3 GB; milisaat: 49.7 hari |
| `i64` | ±9.2 × 10¹⁸ | nanosaat sejak 1970: tahun 2262 |
| `u64` | 1.8 × 10¹⁹ | saiz fail, ID: jarang sekali |
| `u128` | 3.4 × 10³⁸ | pengiraan tengah untuk `u64` × `u64`, UUID |

**Mula dengan `u64` atau `i64`** untuk kiraan yang membesar. Memilih `u32` untuk satu nombor menjimatkan 4 bait. Ia hanya berbaloi apabila anda menyimpan berjuta-juta.

`u128` ada untuk apabila `u64` tidak cukup, tanpa crate:

```rust
/// None apabila jawapannya tidak muat.
fn faktorial(n: u128) -> Option<u128> {
    (1..=n).try_fold(1, |hasil: u128, i| hasil.checked_mul(i))
}

fn main() {
    for n in [20, 34, 35] {
        println!("{n}! = {:?}", faktorial(n));
    }
    println!("{}", u128::MAX);
}
```

```text
20! = Some(2432902008176640000)
34! = Some(295232799039604140847618609643520000000)
35! = None
340282366920938463463374607431768211455
```

`try_fold` ialah `fold` yang berhenti pada `None` pertama. Anda akan menggunakannya setiap kali menjumlahkan sesuatu yang mungkin tidak muat.

---

# BAB 2: Empat Jawapan Apabila Tidak Muat 🚦

`+` biasa bukan pilihan; ia berkelakuan berlainan dalam debug dan release. Empat keluarga method ini berkelakuan **sama** dalam kedua-duanya:

```rust
fn main() {
    let a: u8 = 250;

    println!("{:?} {:?}", a.checked_add(5), a.checked_add(10));
    println!("{} {}", a.saturating_add(10), a.saturating_sub(251));
    println!("{}", a.wrapping_add(10));
    println!("{}", a.strict_add(5)); // strict_add(10) akan panic, dalam release juga
}
```

```text
Some(255) None
255 0
4
255
```

Pilih mengikut **maksud**, bukan mengikut yang paling mudah ditaip:

| Soalan | Method | Contoh |
|---|---|---|
| Pemanggil patut tahu? | `checked_*` → `Option` | jumlah bil, input pengguna |
| Hujung itu jawapan yang **benar**? | `saturating_*` | baki yang tidak boleh negatif, bar kemajuan |
| Pusing semula itu memang **reka bentuknya**? | `wrapping_*` | hash, meter u32, nombor turutan rangkaian |
| Mustahil, jadi ia bug? | `strict_*` | indeks yang sudah disemak |
| Mahu nilai **dan** tanda? | `overflowing_*` → `(T, bool)` | jarang; aritmetik berbilang perkataan |

⚠️ `saturating_*` ialah yang paling mudah disalah guna. Jumlah bayaran yang "berhenti di hujung" masih jawapan yang **salah**; ia cuma kelihatan kemas. Jika `u32::MAX` bukan jawapan yang betul dalam dunia sebenar, guna `checked_*`.

💡 Anda juga boleh menghidupkan semakan untuk semua `+`, `-` dan `*` dalam release, dengan satu baris dalam `Cargo.toml`: [Cargo](cargo.md#ubah-profile). Itu jaring keselamatan yang baik, tetapi ia menukar jawapan salah kepada **panic**, bukan kepada jawapan yang betul.

---

# BAB 3: Perangkap di Tengah Pengiraan 🕳️

Input muat. Jawapan muat. Yang di **tengah** tidak:

```rust
fn main() {
    // Purata dua nombor: a + b tidak muat, tetapi puratanya muat
    let (a, b) = (4_000_000_000_u32, 3_000_000_000_u32);
    println!("{}", a.midpoint(b));

    // Beza dua nombor tidak bertanda: 3 - 10 tidak wujud dalam u32
    println!("{} {:?}", 3_u32.abs_diff(10), 3_u32.checked_sub(10));

    // Harga + 8%: darab dahulu, dalam jenis yang lebih besar
    let harga: u32 = 50_000_000; // sen
    println!("{}", u64::from(harga) * 108 / 100);
    println!("{}", harga / 100 * 108); // "bahagi dahulu" di sini betul…
    let kecil: u32 = 199;
    println!("{} {}", kecil * 108 / 100, kecil / 100 * 108); // …di sini tidak

    // Jumlah: kumpul dalam jenis yang lebih besar
    let fail = [3_000_000_000_u32, 2_000_000_000];
    println!("{}", fail.iter().map(|&f| u64::from(f)).sum::<u64>());

    // i32::MIN tiada pasangan positif
    println!("{:?} {}", i32::MIN.checked_abs(), i32::MIN.unsigned_abs());
}
```

```text
3500000000
7 None
54000000
54000000
214 108
5000000000
None 2147483648
```

| Anda menulis | Tidak muat apabila | Tulis |
|---|---|---|
| `(a + b) / 2` | kedua-duanya besar | `a.midpoint(b)` |
| `a - b` (`u32`) | `b > a` | `abs_diff`, `checked_sub`, atau `saturating_sub` |
| `a * 100 / b` | `a` melebihi 1/100 had | `u64::from(a) * 100 / u64::from(b)` |
| `v.iter().sum()` | banyak item | `v.iter().copied().map(u64::from).sum::<u64>()`, atau `try_fold` + `checked_add` |
| `x.abs()`, `-x`, `x / -1` | `x` ialah `MIN` | `unsigned_abs()`, `checked_neg()`, `checked_div()` |

⚠️ "Bahagi dahulu, supaya kecil" membuang baki. `199 / 100` ialah 1, dan 8% cukai anda hilang bersama 99 sen. Besarkan **jenis**, bukan tukar susunan.

⚠️ `sum()` mengikut jenis hasil, dan ia juga berpusing dalam release. Ia bukan method yang "selamat".

---

# BAB 4: Nombor yang Keluar dari Rust 🌍

`u64` anda betul. Kemudian ia keluar, dan yang menerimanya tidak ada `u64`:

```rust
fn main() {
    let id: u64 = 9_007_199_254_740_993;
    let terima = id as f64; // inilah yang dilakukan oleh JavaScript
    println!("{id}");
    println!("{terima}");
}
```

```text
9007199254740993
9007199254740992
```

JavaScript membaca semua nombor JSON sebagai `f64`. `JSON.parse('{"id":9007199254740993}').id` memberi `9007199254740992`: ID orang lain. `f64` hanya tepat untuk semua integer sehingga 2⁵³, iaitu kira-kira 9 × 10¹⁵.

| Ke mana | Had | Buat |
|---|---|---|
| JSON ke pelayar | 2⁵³ | hantar ID besar sebagai **teks**: `"9007199254740993"` |
| `BIGINT` dalam SQL | `i64` | `i64`; atau `BIGINT UNSIGNED` untuk `u64` (MySQL) |
| `INT` dalam SQL | `i32` | semak lajur itu sebelum memilih `u32` |
| PHP | `i64` | lihat di bawah |

ID yang bermula dari 1 mengambil masa yang sangat lama untuk sampai ke 2⁵³. ID **rawak** 64-bit biasanya melepasinya serta-merta. ID yang dibina daripada masa (seperti *snowflake*) melepasinya kira-kira 25 hari selepas tarikh mulanya.

## Dari PHP

| PHP 8 | Rust |
|---|---|
| `PHP_INT_MAX + 1` → `float(9.223372036854776E+18)`, senyap | debug: panic; release: berpusing |
| `PHP_INT_MAX + 1 == PHP_INT_MAX` → `true` | tidak mungkin berlaku pada integer |
| `(int) "99999999999999999999"` → `9223372036854775807` | `parse::<i64>()` → `Err` |
| `intdiv(7, 2)` | `7 / 2` |
| GMP | `num-bigint` |
| BCMath | `rust_decimal` |

---

# BAB 5: Float: Hampir, Bukan Tepat 〰️

`f64` menyimpan kira-kira 15 hingga 17 digit penting, dalam **binari**. 0.1 tiada bentuk binari yang tamat, sama seperti 1/3 dalam perpuluhan.

```rust
fn main() {
    let sepuluh: f64 = (0..10).map(|_| 0.1).sum();
    println!("{sepuluh} {}", sepuluh == 1.0);

    // Yang kecil hilang di sebelah yang sangat besar
    println!("{}", [1e16, 1.0, -1e16].iter().sum::<f64>());
    println!("{}", [1e16, -1e16, 1.0].iter().sum::<f64>());

    // Banding dengan toleransi yang sesuai dengan DATA anda
    let (ukur, sasaran) = (20.000_001_f64, 20.0);
    println!("{}", (ukur - sasaran).abs() < 0.01); // sensor: 0.01 °C

    // Tiada jawapan: NaN, bukan panic
    let akar = (-1.0_f64).sqrt();
    println!("{akar} {}", akar.is_nan());
}
```

```text
0.9999999999999999 false
0
1
true
NaN true
```

- **Susunan penambahan mengubah jawapan.** Dua jumlah di atas menambah tiga nombor yang sama.
- **Jangan guna `==`** untuk hasil pengiraan float. Toleransi datang daripada masalah anda (0.01 °C), bukan daripada nombor ajaib seperti `1e-10`. `f64::EPSILON` pula hanya sesuai untuk nombor di sekitar 1.
- **Mencetak bukan bukti.** `println!("{:.10}", 19.99 * 0.06)` mencetak `1.1994000000`. Nilai sebenarnya 1.19939999999999979963.
- **`f64` sesuai** untuk suhu, jarak, purata, grafik: apa-apa yang sudah diukur dengan ralat. Ia salah untuk apa-apa yang **dikira**: wang, stok, undi.
- Menyusun `Vec<f64>`: `v.sort_by(f64::total_cmp)`. Kenapa `sort()` tidak boleh: [BinaryHeap](binaryheap.md#ralat-1-nombor-perpuluhan).

---

# BAB 6: Decimal 💵

`rust_decimal` menyimpan nombor dalam asas **sepuluh**, sehingga 28 digit penting. 0.1 ialah 0.1.

```toml
[dependencies]
rust_decimal = "1"
rust_decimal_macros = "1"
```

```rust
use rust_decimal::{Decimal, RoundingStrategy};
use rust_decimal_macros::dec;

fn main() {
    println!("{} {}", dec!(0.1) + dec!(0.2), dec!(0.1) + dec!(0.2) == dec!(0.3));

    println!("{}", dec!(1) / dec!(3));
    println!("{}", dec!(1) / dec!(3) * dec!(3)); // bukan 1

    let x = dec!(2.345);
    println!("{}", x.round_dp(2)); // separuh → ke digit GENAP
    println!("{}", x.round_dp_with_strategy(2, RoundingStrategy::MidpointAwayFromZero));

    println!("{:.2}", dec!(2.349)); // ⚠️ memotong, tidak membundarkan
    println!("{:?}", Decimal::MAX.checked_add(dec!(1)));
}
```

```text
0.3 true
0.3333333333333333333333333333
0.9999999999999999999999999999
2.34
2.35
2.34
None
```

Tiga perkara yang mengejutkan:

1. **Decimal bukan sihir.** Ia tepat untuk pecahan yang tamat dalam perpuluhan. 1/3 masih tidak. Bahagi **sekali**, di hujung.
2. **`round_dp` membundarkan separuh ke digit genap** (*banker's rounding*): 2.345 → 2.34, tetapi 2.355 → 2.36. Invois anda mungkin mahukan 2.35. Nyatakan `RoundingStrategy`.
3. **`{:.2}` memotong.** 2.349 dicetak sebagai 2.34. Dengan `f64`, format yang sama membundarkan. Panggil `round_dp…` **sebelum** mencetak.

`+` dan `*` pada `Decimal` panic jika tidak muat, dalam release juga. `checked_add` dan `checked_mul` ada.

**Wang: `Decimal`, atau integer dalam sen?** Kedua-duanya betul. Sen lebih laju dan mudah disimpan; `Decimal` lebih mudah untuk kadar dan peratus. Dan dengan sen, pembahagian juga memotong: 6% daripada 1,999 sen ialah `1999 * 6 / 100` = 119, sedangkan 119.94 patut menjadi 120. Butirannya: [Currency Handling](currency_handling_rust.md).

---

# BAB 7: BigUint: Tiada Had 🐘

Apabila `u128` pun tidak cukup, `num-bigint` memberi nombor yang membesar seperti `Vec`:

```toml
[dependencies]
num-bigint = "0.4"
```

```rust
use num_bigint::BigUint;

fn faktorial(n: u32) -> BigUint {
    (1..=n).fold(BigUint::from(1_u32), |hasil, i| hasil * i)
}

fn main() {
    println!("{}", faktorial(35)); // u128 gagal di sini
    println!("{} digit", faktorial(1000).to_string().len());

    let a: BigUint = "123456789012345678901234567890".parse().unwrap();
    println!("{}", &a + 1_u32); // & supaya a tidak dipindahkan
    println!("{:?}", u64::try_from(&a).is_err()); // terlalu besar untuk kembali
}
```

```text
10333147966386144929666651337523200000000
2568 digit
123456789012345678901234567891
true
```

- `BigUint` tidak boleh negatif: `1 - 2` **panic**, dalam release juga. Guna `BigInt`, atau semak `a >= b` dahulu.
- Ia memegang ingatan di heap, jadi ia tidak `Copy`. Tulis `&a + &b`.
- **Had panjang input.** "Tiada had" bermaksud pengguna boleh menghantar nombor dengan sejuta digit, dan membuat server anda bekerja keras. Semak `teks.len()` sebelum `parse`.
- **Bukan untuk kriptografi.** Masa pengiraannya bergantung pada nilai rahsia, dan itu boleh membocorkannya. Guna crate kriptografi yang sudah diaudit.

---

# BAB 8: Pilih ⚖️

| Data | Jenis |
|---|---|
| kiraan, ID, saiz fail | `u64` (`i64` jika ke SQL) |
| masa | `Duration`, `Instant`; bukan milisaat dalam `u32` |
| beza, suhu, baki yang boleh negatif | `i64` |
| wang | sen dalam `i64`, atau `Decimal` |
| ukuran, purata, grafik | `f64` |
| pengiraan tengah `u64 * u64` | `u128` |
| lebih daripada 38 digit | `BigUint`, `BigInt` |

Kos menjumlahkan 1,000,000 nombor, `--release`, satu PC, masa terbaik. **Nombor anda akan berlainan.**

| Cara | Masa |
|---|---|
| `u64`, `wrapping_add` | 0.4 ms |
| `u64`, `checked_add` | 0.5 ms |
| `u128` | 0.5 ms |
| `f64` | 1.3 ms |
| `Decimal` | 13 ms |
| `BigUint` | 14 ms |

Dua baris pertama itu yang penting: semakan hampir percuma. "Kelajuan" bukan sebab untuk membiarkan jumlah bil berpusing. Dan `Decimal` yang 30 kali lebih perlahan masih 13 nanosaat setiap satu.

---

# 🔬 Di Bawah Tabir

- **Kenapa berpusing?** CPU menambah dalam bilangan bit yang tetap, dan bit yang ke-33 dibuang. Untuk `i32`, bit yang tertinggi bermaksud "negatif", jadi `i32::MAX + 1` menjadi `i32::MIN`.
- **Overflow dalam Rust bukan *undefined behavior*.** Dalam C, overflow integer bertanda membenarkan compiler membuat apa sahaja. Dalam Rust, hanya dua kemungkinan: panic, atau berpusing.
- **`checked_add` murah** kerana CPU sudah tahu. Selepas menambah, ia menyimpan satu tanda "tidak muat". Rust hanya membacanya.
- **`Decimal`** ialah integer 96 bit, tanda, dan tempat titik perpuluhan: 16 bait, tanpa heap.
- **Jika compiler boleh mengiranya, ia menolaknya.** `let a = i32::MAX; let b = a + 1;` tidak dibina langsung: `this arithmetic operation will overflow`. (`cargo check` tidak menangkapnya; `cargo build` menangkapnya.) Ia hanya menangkap nilai yang ia tahu semasa compile, dan nilai anda biasanya datang daripada pengguna.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: dua saiz dalam satu pengiraan

```rust,compile_fail,E0308
fn main() {
    let harga: u32 = 1500;
    let bilangan: u64 = 3;
    println!("{}", harga * bilangan);
}
```

```text
error[E0308]: mismatched types
4 |     println!("{}", harga * bilangan);
  |                            ^^^^^^^^ expected `u32`, found `u64`
```

(Compiler juga memberi `E0277` untuk baris yang sama.)

**Kenapa:** Rust tidak membesarkan nombor secara senyap. **Betulkan:** `u64::from(harga) * bilangan`. Jangan kecilkan yang besar dengan `bilangan as u32`: `as` membuang bit tanpa memberitahu.

## Ralat 2: menukar jenis di hujung `sum`

```rust,compile_fail,E0277
fn main() {
    let fail: Vec<u32> = vec![3_000_000_000, 2_000_000_000];
    let jumlah: u64 = fail.iter().sum();
    println!("{jumlah}");
}
```

```text
error[E0277]: a value of type `u64` cannot be made by summing an iterator over elements of type `&u32`
```

**Kenapa:** `sum` menambah dalam jenis hasilnya, dan ia tidak tahu cara menambah `&u32` ke `u64`. Ralat ini menyelamatkan anda. **Betulkan:** `fail.iter().map(|&f| u64::from(f)).sum()`.

⚠️ Menukar `jumlah` kepada `u32` juga "membetulkan" ralat itu, dan memberi anda Senario.

## Ralat 3: negatif pada `u32`

```rust,compile_fail,E0600
fn main() {
    let baki: u32 = 5;
    println!("{}", -baki);
}
```

```text
error[E0600]: cannot apply unary operator `-` to type `u32`
3 |     println!("{}", -baki);
  |                    ^^^^^ cannot apply unary operator `-`
  = note: unsigned values cannot be negated
```

**Kenapa:** `u32` tiada nombor negatif. **Betulkan:** `-i64::from(baki)`. Jika nilainya boleh negatif, jenisnya patut `i64` dari awal.

## Ralat 4: nombor tanpa jenis

```rust,compile_fail,E0689
fn main() {
    let x = 200;
    println!("{:?}", x.checked_add(100));
}
```

```text
error[E0689]: can't call method `checked_add` on ambiguous numeric type `{integer}`
help: you must specify a type for this binding, like `i32`
2 |     let x: i32 = 200;
  |          +++++
```

**Kenapa:** jawapannya bergantung pada jenis: 300 muat dalam `i32`, tidak dalam `u8`. **Betulkan:** nyatakan jenis yang **anda** mahu, `let x: u8 = 200;` atau `200_u8`. `i32` hanyalah contoh daripada compiler.

## Ralat 5: `BigUint` selepas `+`

```rust,compile_fail,E0382
use num_bigint::BigUint;

fn main() {
    let a = BigUint::from(2_u32).pow(200);
    let b = a + 1_u32;
    println!("{a} {b}");
}
```

```text
error[E0382]: borrow of moved value: `a`
5 |     let b = a + 1_u32;
  |             --------- `a` moved due to usage in operator
6 |     println!("{a} {b}");
  |                ^ value borrowed here after move
note: calling this operator moves the left-hand side
```

**Kenapa:** `BigUint` memiliki ingatan di heap, jadi `+` mengambilnya. **Betulkan:** `&a + 1_u32`. Compiler mencadangkan `a.clone()`; ia betul, tetapi membuat salinan yang tidak perlu.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`let had: i32 = 3_000_000_000;`? | Tidak compile: `literal out of range for i32`. |
| …`sen * 1.06`, dengan `sen: i64`? | `E0277`. Integer dan float tidak bercampur. Guna `sen * 106 / 100`, dan fikirkan pembundaran. |
| …`"300".parse::<u8>()`? | `Err`, dengan `kind()` = `PosOverflow`. `parse` tidak pernah berpusing. |
| …`300_i32 as u8`? | 44, senyap. `u8::try_from(300)` → `Err`: [Type Conversions](type_conversions.md). |
| …`-7 % 3`? | `-1`. Untuk 2 (hari dalam minggu, jam), guna `(-7_i32).rem_euclid(3)`. |
| …`1e20 as i32`? | `i32::MAX`. Float ke integer berhenti di hujung; integer ke integer berpusing. |
| …saya hidupkan `overflow-checks` dalam release? | `+` yang tidak muat menjadi panic. Lebih baik daripada senyap, tetapi masih gagal. |

---

# 🏗️ Makmal: Kuota Storan

Storan awan. Semua saiz dalam KB, dalam `u32`. Mei baru menurunkan pelannya, dan kini menggunakan **lebih** daripada hadnya. Skrinnya menunjukkan ruang yang tinggal: 4.3 TB. Raj hampir penuh, dan skrinnya menunjukkan 4%.

Lima fungsi, lima nombor yang tidak muat, dan **lima jawapan yang berlainan**. Ujian dengan nombor kecil semuanya lulus.

## Kod Permulaan

`cargo new kuota`, kemudian ganti `src/main.rs`:

```rust
use std::num::{IntErrorKind, ParseIntError};

#[derive(Debug, PartialEq)]
enum RalatSaiz {
    Format,
    TerlaluBesar,
}

/// Teks seperti "250 GB" kepada KB.
fn baca(teks: &str) -> Result<u32, RalatSaiz> {
    let (nombor, unit) = teks.split_once(' ').ok_or(RalatSaiz::Format)?;
    let nombor: u32 = nombor.parse().map_err(|e: ParseIntError| match e.kind() {
        IntErrorKind::PosOverflow => RalatSaiz::TerlaluBesar,
        _ => RalatSaiz::Format,
    })?;
    let kb = match unit {
        "KB" => 1,
        "MB" => 1_000,
        "GB" => 1_000_000,
        "TB" => 1_000_000_000,
        _ => return Err(RalatSaiz::Format),
    };
    Ok(nombor * kb)
}

/// Ruang yang tinggal. Had boleh diturunkan di bawah guna; ketika itu tiada yang tinggal.
fn baki(had: u32, guna: u32) -> u32 {
    had - guna
}

/// Peratus yang digunakan, dibundarkan ke bawah, paling tinggi 100. None jika had 0.
fn peratus(guna: u32, had: u32) -> Option<u32> {
    if had == 0 {
        return None;
    }
    Some((guna * 100 / had).min(100))
}

/// Jumlah semua fail. None jika tidak muat.
fn jumlah(fail: &[u32]) -> Option<u32> {
    Some(fail.iter().sum())
}

/// Bait yang lalu antara dua bacaan meter. Meter itu u32, dan selepas
/// 4,294,967,295 ia kembali ke 0.
fn trafik(dahulu: u32, kini: u32) -> u32 {
    kini - dahulu
}

fn main() {
    println!("pelan 5 TB: {:?}", baca("5 TB"));
    println!("baki Mei: {} KB", baki(10_000_000, 12_000_000));
    println!("Raj guna (%): {:?}", peratus(45_000_000, 50_000_000));
    println!("jumlah: {:?}", jumlah(&[3_000_000_000, 2_000_000_000]));
    println!("trafik: {} bait", trafik(4_294_967_000, 500));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn nilai_kecil() {
        assert_eq!(baca("250 GB"), Ok(250_000_000));
        assert_eq!(baki(500, 200), 300);
        assert_eq!(peratus(1, 3), Some(33));
        assert_eq!(peratus(29, 100), Some(29));
        assert_eq!(jumlah(&[1, 2, 3]), Some(6));
        assert_eq!(trafik(100, 250), 150);
    }

    #[test]
    fn teks_yang_salah() {
        for teks in ["", "250", "250GB", "-1 GB", "1.5 TB", "5 ZB"] {
            assert_eq!(baca(teks), Err(RalatSaiz::Format), "{teks}");
        }
    }

    #[test]
    fn kes_tepi() {
        assert_eq!(peratus(5, 0), None);
        assert_eq!(peratus(12, 10), Some(100));
        assert_eq!(jumlah(&[]), Some(0));
        assert_eq!(baca("4294967295 KB"), Ok(u32::MAX));
        assert_eq!(baca("4294967296 KB"), Err(RalatSaiz::TerlaluBesar));
    }

    #[test]
    fn saiz_yang_tidak_muat() {
        assert_eq!(baca("4 TB"), Ok(4_000_000_000));
        assert_eq!(baca("5 TB"), Err(RalatSaiz::TerlaluBesar));
    }

    #[test]
    fn guna_melebihi_had() {
        assert_eq!(baki(10_000_000, 12_000_000), 0);
    }

    #[test]
    fn peratus_untuk_pelan_besar() {
        assert_eq!(peratus(45_000_000, 50_000_000), Some(90));
        assert_eq!(peratus(u32::MAX, u32::MAX), Some(100));
    }

    #[test]
    fn jumlah_yang_tidak_muat() {
        assert_eq!(jumlah(&[u32::MAX, 0]), Some(u32::MAX));
        assert_eq!(jumlah(&[3_000_000_000, 2_000_000_000]), None);
    }

    #[test]
    fn meter_berpusing() {
        assert_eq!(trafik(4_294_967_000, 500), 796);
        assert_eq!(trafik(u32::MAX, 0), 1);
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal.

`cargo run` berhenti pada baris pertama. Untuk melihat apa yang **pelanggan** nampak, jalankan `cargo run --release`:

```text
pelan 5 TB: Ok(705032704)
baki Mei: 4292967296 KB
Raj guna (%): Some(4)
jumlah: Some(705032704)
trafik: 796 bait
```

Empat daripada lima salah, dan semuanya kelihatan munasabah.

## Tugasan

Jenis parameter dan hasil tidak berubah. Baca komen setiap fungsi: ia memberitahu apa jawapan yang betul apabila nombor tidak muat.

1. **`baca`**: "5 TB" tidak muat dalam `u32`. Pulangkan `TerlaluBesar`.
2. **`baki`**: tiada yang tinggal bermaksud 0.
3. **`peratus`**: input muat, jawapan muat. Betulkan yang di tengah.
4. **`jumlah`**: `None` jika tidak muat.
5. **`trafik`**: meter itu memang berpusing. Bait yang lalu tetap boleh dikira.

**Output yang dijangka** (`cargo run`):

```text
pelan 5 TB: Err(TerlaluBesar)
baki Mei: 0 KB
Raj guna (%): Some(90)
jumlah: None
trafik: 796 bait
```

<details>
<summary>💡 Petunjuk 1 — baca</summary>

`checked_mul` memberi `Option`. `ok_or` menukarnya kepada `Result`.
</details>

<details>
<summary>💡 Petunjuk 2 — baki</summary>

Di sini, hujung itu jawapan yang benar. Jadual dalam [Bab 2](#bab-2-empat-jawapan-apabila-tidak-muat-).
</details>

<details>
<summary>💡 Petunjuk 3 — peratus</summary>

Tukar kepada `u64` **sebelum** darab. Selepas `min(100)`, ia pasti muat semula. `f64` kelihatan mudah, tetapi 29 daripada 100 akan menjadi 28.
</details>

<details>
<summary>💡 Petunjuk 4 — jumlah</summary>

`try_fold` + `checked_add`, seperti `faktorial` dalam Bab 1.
</details>

<details>
<summary>💡 Petunjuk 5 — trafik</summary>

Meter 24 jam: dari pukul 23 ke pukul 2 ialah 3 jam. `2 - 23`, dipusingkan pada 24.
</details>

<details>
<summary>✅ Penyelesaian</summary>

`main` dan ujian tidak berubah.

```rust,ignore
/// Teks seperti "250 GB" kepada KB.
fn baca(teks: &str) -> Result<u32, RalatSaiz> {
    let (nombor, unit) = teks.split_once(' ').ok_or(RalatSaiz::Format)?;
    let nombor: u32 = nombor.parse().map_err(|e: ParseIntError| match e.kind() {
        IntErrorKind::PosOverflow => RalatSaiz::TerlaluBesar,
        _ => RalatSaiz::Format,
    })?;
    let kb = match unit {
        "KB" => 1,
        "MB" => 1_000,
        "GB" => 1_000_000,
        "TB" => 1_000_000_000,
        _ => return Err(RalatSaiz::Format),
    };
    nombor.checked_mul(kb).ok_or(RalatSaiz::TerlaluBesar)
}

/// Ruang yang tinggal. Had boleh diturunkan di bawah guna; ketika itu tiada yang tinggal.
fn baki(had: u32, guna: u32) -> u32 {
    had.saturating_sub(guna)
}

/// Peratus yang digunakan, dibundarkan ke bawah, paling tinggi 100. None jika had 0.
fn peratus(guna: u32, had: u32) -> Option<u32> {
    if had == 0 {
        return None;
    }
    let peratus = u64::from(guna) * 100 / u64::from(had);
    Some(peratus.min(100) as u32)
}

/// Jumlah semua fail. None jika tidak muat.
fn jumlah(fail: &[u32]) -> Option<u32> {
    fail.iter().try_fold(0_u32, |a, &b| a.checked_add(b))
}

/// Bait yang lalu antara dua bacaan meter. Meter itu u32, dan selepas
/// 4,294,967,295 ia kembali ke 0.
fn trafik(dahulu: u32, kini: u32) -> u32 {
    kini.wrapping_sub(dahulu)
}
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **Lima fungsi, lima keputusan.** Compiler tidak boleh memilih untuk anda, kerana kesemuanya "betul" dari segi jenis. Komen fungsi itulah spesifikasinya.
- **`trafik` sudah betul dalam release, secara kebetulan.** `cargo test --release` hanya gagal empat ujian. `-` berpusing di sana, dan itulah yang kita mahu. `wrapping_sub` menjadikan kebetulan itu satu keputusan, dan ia sama dalam kedua-dua binaan.
- **`trafik` mengandaikan satu pusingan sahaja.** Pada 1 Gbps, 4 GB lalu dalam 34 saat. Jika anda membaca meter seminit sekali, jawapannya salah dan tiada cara untuk mengetahuinya. Jika meter dimulakan semula, ia kelihatan seperti trafik yang sangat besar.
- **`saturating_sub` menyembunyikan sesuatu:** Mei melebihi hadnya sebanyak 2 GB, dan 0 tidak menyebutnya. Itu betul **di sini**, kerana komen itu meminta "ruang yang tinggal". Untuk invois lebihan, anda perlukan fungsi lain.
- **Kenapa tidak `u64` sahaja?** Itu patut anda buat, dan ia menyelesaikan `baca`, `peratus` dan `jumlah` untuk saiz yang munasabah. Tetapi `baki` masih boleh pergi ke bawah sifar, dan meter itu tetap `u32`, kerana perkakasannya begitu. Jenis yang besar menjauhkan hujungnya; ia tidak membuangnya.
</details>

## 🏆 Cabaran

1. Tukar `baca` supaya menerima `"1.5 TB"`, tanpa `f64`. Keluarkan `"1.5 TB"` daripada ujian `teks_yang_salah` dahulu. Baca bahagian sebelum dan selepas titik secara berasingan. Apa jawapan untuk `"0.0000001 KB"`?
2. Tulis `papar(kb: u32) -> String` yang memberi `"1.5 TB"` atau `"250 GB"`. Uji bahawa `baca(&papar(x))` hampir sama dengan `x`.
3. `purata(&[u64]) -> Option<u64>` yang betul walaupun jumlahnya tidak muat dalam `u64`. Uji dengan `[u64::MAX, u64::MAX]`.
4. Kira 2¹⁰⁰⁰ dengan `BigUint`, dan jumlahkan digitnya. Jawapannya 1366.
5. Tulis `digit(teks: &str) -> Result<BigUint, _>` yang menolak lebih daripada 1,000 aksara **sebelum** `parse`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Pecahan ialah digit, dan setiap digit bernilai sepersepuluh daripada digit sebelumnya. 1.5 TB ialah 1 × 1,000,000,000 KB, tambah 5 × 100,000,000 KB. Semuanya integer.

```rust,ignore
fn baca(teks: &str) -> Result<u32, RalatSaiz> {
    let (nombor, unit) = teks.split_once(' ').ok_or(RalatSaiz::Format)?;
    let kb: u32 = match unit {
        "KB" => 1,
        "MB" => 1_000,
        "GB" => 1_000_000,
        "TB" => 1_000_000_000,
        _ => return Err(RalatSaiz::Format),
    };
    let (bulat, pecahan) = nombor.split_once('.').unwrap_or((nombor, "0"));
    let digit = |s: &str| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit());
    if !digit(bulat) || !digit(pecahan) {
        return Err(RalatSaiz::Format);
    }

    let (mut nilai, mut kecil) = (kb, 0);
    for d in pecahan.trim_end_matches('0').bytes() {
        if nilai == 1 {
            return Err(RalatSaiz::Format); // lebih halus daripada 1 KB
        }
        nilai /= 10;
        kecil += u32::from(d - b'0') * nilai;
    }
    // Hanya digit yang tinggal, jadi satu-satunya ralat parse ialah nombor yang terlalu besar
    let bulat: u32 = bulat.parse().map_err(|_| RalatSaiz::TerlaluBesar)?;
    bulat.checked_mul(kb).and_then(|n| n.checked_add(kecil)).ok_or(RalatSaiz::TerlaluBesar)
}
```

`"0.0000001 KB"` memberi `Err(Format)`. `Ok(0)` pun boleh dipertahankan, tetapi ia menukar "ada sedikit" kepada "tiada", senyap. Peraturan yang sama menolak `"0.5 KB"` dan `"1.0005 MB"`. Jika anda mahu membundarkannya, tulis peraturan itu dalam komen fungsi.

- `kecil` tidak boleh melimpah: pecahan sentiasa kurang daripada satu unit, dan unit terbesar muat dalam `u32`.
- `checked_add` diperlukan: `"4.294967295 TB"` muat, `"4.294967296 TB"` tidak.
- `ParseIntError` dan `IntErrorKind` tidak lagi digunakan. Buang `use` itu.

</details>

<details><summary>Jawapan 2</summary>

Di atas jawapan 1, kerana `baca` yang asal menolak `"1.5 TB"`:

```rust,ignore
/// Satu tempat perpuluhan, dipotong ke bawah.
fn papar(kb: u32) -> String {
    let (satu, unit) = match kb {
        1_000_000_000.. => (1_000_000_000, "TB"),
        1_000_000.. => (1_000_000, "GB"),
        1_000.. => (1_000, "MB"),
        _ => return format!("{kb} KB"),
    };
    match kb % satu / (satu / 10) {
        0 => format!("{} {unit}", kb / satu),
        persepuluh => format!("{}.{persepuluh} {unit}", kb / satu),
    }
}
```

```rust,ignore
    #[test]
    fn papar_kemudian_baca() {
        assert_eq!(papar(1_500_000_000), "1.5 TB");
        assert_eq!(papar(250_000_000), "250 GB");
        for x in (0..=u32::MAX).step_by(9973).chain([999, 1000, 999_999, u32::MAX]) {
            let y = baca(&papar(x)).unwrap();
            assert!(y <= x && x - y <= x / 10, "{x} → {y}");
        }
    }
```

"Hampir sama" perlu had yang boleh diuji. Kerana dipotong, `y` tidak pernah melebihi `x`, dan bezanya kurang daripada sepersepuluh unit, iaitu paling banyak 10% daripada `x`.

Memotong juga menyelamatkan hujungnya. `u32::MAX` ialah 4.29 TB. Dibundarkan, ia menjadi `"4.3 TB"`, dan `baca` menolaknya sebagai `TerlaluBesar`.

`kb % satu * 10 / satu` nampak lebih biasa, tetapi `* 10` itu boleh melimpah untuk TB: [Bab 3](#bab-3-perangkap-di-tengah-pengiraan-).

</details>

<details><summary>Jawapan 3</summary>

```rust
/// Dibundarkan ke bawah. None jika kosong.
fn purata(v: &[u64]) -> Option<u64> {
    let jumlah: u128 = v.iter().map(|&n| u128::from(n)).sum();
    let purata = jumlah.checked_div(v.len() as u128)?; // None jika panjangnya 0
    Some(purata as u64) // purata tidak pernah melebihi nilai yang terbesar
}

fn main() {
    assert_eq!(purata(&[u64::MAX, u64::MAX]), Some(u64::MAX));
    assert_eq!(purata(&[1, 2]), Some(1));
    assert_eq!(purata(&[]), None);
}
```

`u128` sendiri tidak akan melimpah di sini: anda memerlukan lebih daripada 2⁶⁴ item, dan tiada komputer dapat menyimpannya. `checked_add` pada `u64` bukan jawapan. Ia memberi `None` untuk `[u64::MAX, u64::MAX]`, walaupun puratanya wujud dan muat.

</details>

<details><summary>Jawapan 4</summary>

```rust
use num_bigint::BigUint;

fn main() {
    let n = BigUint::from(2_u32).pow(1000);
    let teks = n.to_string();
    let jumlah: u32 = teks.bytes().map(|b| u32::from(b - b'0')).sum();
    assert_eq!((teks.len(), jumlah), (302, 1366));
}
```

Jumlahnya kecil (302 digit × 9 = 2718 paling banyak), jadi `u32` memadai. Hanya nombor asalnya yang memerlukan `BigUint`.

</details>

<details><summary>Jawapan 5</summary>

```rust
use num_bigint::BigUint;

#[derive(Debug, PartialEq)]
enum RalatDigit {
    TerlaluPanjang(usize),
    BukanDigit,
}

fn digit(teks: &str) -> Result<BigUint, RalatDigit> {
    if teks.len() > 1000 {
        return Err(RalatDigit::TerlaluPanjang(teks.len()));
    }
    if !teks.bytes().all(|b| b.is_ascii_digit()) {
        return Err(RalatDigit::BukanDigit);
    }
    teks.parse().map_err(|_| RalatDigit::BukanDigit) // teks kosong
}

fn main() {
    assert_eq!(digit("42"), Ok(BigUint::from(42_u32)));
    assert!(digit(&"9".repeat(1000)).is_ok());
    assert_eq!(digit(&"9".repeat(1001)), Err(RalatDigit::TerlaluPanjang(1001)));
    for teks in ["", "+5", "1_000", "-5", "12a"] {
        assert_eq!(digit(teks), Err(RalatDigit::BukanDigit), "{teks}");
    }
}
```

`len()` mengira bait, bukan aksara. Untuk digit kedua-duanya sama, dan `len()` tidak perlu membaca teks itu.

Kenapa sebelum? Masa `parse` tumbuh lebih laju daripada panjangnya. Di komputer kami, dalam release:

| Digit | Masa |
|---|---|
| 1,000 | 0.005 ms |
| 10,000 | 0.2 ms |
| 100,000 | 15 ms |
| 1,000,000 | kira-kira 2 s |

Bagi teks yang panjang, sepuluh kali lebih panjang bermaksud kira-kira seratus kali lebih lama. Satu permintaan sebesar 1 MB menyibukkan satu teras selama kira-kira dua saat, dan penyerang boleh menghantar banyak.

Semakan digit itu ada sebab lain: `parse` milik `BigUint` menerima `"+5"` dan `"1_000"`.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Permainan menambah mata pemain. Skor maksimum yang **dipaparkan** ialah 999,999, dan selepas itu ia kekal di situ. Yang mana?

- A) `checked_add`  B) `wrapping_add`  C) `saturating_add(x).min(999_999)`  D) `+`

<details><summary>Jawapan</summary>

**C.** Hujung itu memang jawapan yang benar mengikut peraturan permainan. `min` memberi had permainan, dan `saturating_add` menjaga had jenis.
</details>

**2. Ramal output.**

```rust
fn main() {
    let a: u8 = 200;
    println!("{:?} {} {}", a.checked_mul(2), a.saturating_mul(2), a.wrapping_mul(2));
    println!("{}", u32::from(a) * 2);
}
```

<details><summary>Jawapan</summary>

`None 255 144`, kemudian `400`. 400 − 256 = 144.
</details>

**3. Cari bug.** `let id = pengguna.id as i32;`, dengan `id: u64` daripada pangkalan data. Ia berfungsi selama tiga tahun.

<details><summary>Jawapan</summary>

`as` membuang bit. Selepas ID 2,147,483,647, nilainya menjadi negatif, dan kemudian menjadi ID **orang lain**. `i32::try_from(pengguna.id)?` gagal dengan jelas; membiarkannya `u64` tidak gagal langsung.
</details>

**4. Betulkan.** `println!("RM{:.2}", jumlah);`, dengan `jumlah: Decimal` = 10.999. Pelanggan melihat RM10.99.

<details><summary>Jawapan</summary>

`{:.2}` memotong pada `Decimal`. Bundarkan dahulu, dengan cara yang dipilih: `jumlah.round_dp_with_strategy(2, RoundingStrategy::MidpointAwayFromZero)` → 11.00.
</details>

**5. Terangkan.** Kenapa "kami sudah uji, tiada panic" bukan bukti tiada overflow di server?

<details><summary>Jawapan</summary>

Dua sebab. Ujian menggunakan nombor kecil. Dan server menjalankan binaan release, di mana `+` tidak panic: ia berpusing. Ketiadaan panic dalam release tidak memberitahu apa-apa. Uji dengan nilai di hujung (`u32::MAX`, 0, had + 1), dan pilih `checked_*` untuk yang penting.
</details>

**6. Senario.** Undian dalam talian. Pembangun menyimpan kiraan undi dalam `f32`, "supaya mudah mengira peratus". Selepas 16,777,216 undi, kiraan berhenti naik. Kenapa?

<details><summary>Jawapan</summary>

`f32` hanya tepat untuk semua integer sehingga 2²⁴ = 16,777,216. Pada nilai itu, `x + 1.0` dibundarkan semula kepada `x`. Kiraan ialah integer: `u64`. Tukar kepada `f64` hanya semasa memaparkan peratus.
</details>

---

# 📌 Intipati

- Overflow: panic dalam debug, berpusing secara senyap dalam release.
- Pilih saiz daripada nombor terbesar, termasuk yang di **tengah** pengiraan. Tukar jenis **sebelum** darab.
- Pilih jawapan mengikut maksud: `checked`, `saturating`, `wrapping`, `strict`.
- Integer melebihi 2⁵³ rosak dalam JavaScript. Hantar ID besar sebagai teks.
- `f64` untuk yang diukur; integer atau `Decimal` untuk yang dikira.
- `Decimal`: `{:.2}` memotong, dan `round_dp` memilih digit genap. Nyatakan cara membundarkan.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Null vs Rust](null_vs_rust.md) | **Seterusnya:** apabila tiada nilai langsung |
| [Currency Handling](currency_handling_rust.md) | Wang, kadar tukaran, pembundaran |
| [Type Conversions](type_conversions.md) | `as`, `From`, `TryFrom` |
| [Cargo](cargo.md) | `overflow-checks` dalam release |
| [Asas Bahasa](asas_bahasa.md) | Semua jenis integer dan float |

---

# 📋 Rujukan Pantas: Nombor

| Mahu | Tulis | Hasil |
|---|---|---|
| tahu jika tidak muat | `a.checked_add(b)` | `Option<T>` |
| berhenti di hujung | `a.saturating_sub(b)` | `T` |
| pusing semula | `a.wrapping_sub(b)` | `T` |
| panic, debug dan release | `a.strict_add(b)` | `T` |
| nilai dan tanda | `a.overflowing_add(b)` | `(T, bool)` |
| beza | `a.abs_diff(b)` | tidak bertanda |
| purata dua | `a.midpoint(b)` | `T` |
| jumlah yang disemak | `v.iter().try_fold(0_u32, \|a, &b\| a.checked_add(b))` | `Option<u32>` |
| besarkan | `u64::from(x)` | sentiasa muat |
| kecilkan | `u8::try_from(x)` | `Result` |
| baki yang sentiasa positif | `x.rem_euclid(n)` | `T` |
| had | `u32::MAX`, `i32::MIN` | |
| perpuluhan tepat | `dec!(19.99)` | `Decimal` |
| tiada had | `BigUint::from(x)`, `teks.parse()` | `BigUint` |

---

*Pada hari ke-50, server itu berumur tujuh jam. Ia tidak berbohong. Ia cuma kehabisan digit.* 🦀
