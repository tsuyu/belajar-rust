# ⚡ Rust — Quick Reference Cheatsheet

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Rujukan**
>
> 🎯 **Guna halaman ini untuk:**
> - cari sintaks Rust mengikut topik
>
> 🔗 **Berkaitan:** [Cheat Sheet (PHP → Rust)](cheat-sheet.md), [Special Symbols](special_symbols.md)
<!-- meta:end -->

> Rujukan pantas Rust.
> Cari topik, salin syntax, teruskan kerja.
>
> Setiap `assert_eq!(kod, hasil)` di sini lulus apabila dijalankan (rustc 1.100.1, edition 2024), jadi bahagian kanannya ialah hasil yang sebenar. Blok tanpa `fn main` perlu diletakkan di dalam `fn main() { … }`.

> 🧭 **Dua cheat sheet:** Halaman ini = **sintaks Rust tulen** ikut topik. Datang dari PHP? Lihat juga [PHP → Rust Cheat Sheet](cheat-sheet.md).

---

## 📑 Kandungan

| Topik | | Topik |
|---|---|---|
| [Hello World](#hello-world) | | [Closures](#closures) |
| [Fundamentals](#fundamentals) | | [Iterators](#iterators) |
| [Naming Conventions](#naming-conventions) | | [Error Handling](#error-handling) |
| [Variables](#variables) | | [Structs](#structs) |
| [Data Types](#data-types) | | [Enums](#enums) |
| [Operators](#operators) | | [Traits](#traits) |
| [Strings](#strings) | | [Generics](#generics) |
| [Functions](#functions) | | [Lifetimes](#lifetimes) |
| [Control Structures](#control-structures) | | [Modules](#modules) |
| [Ownership](#ownership) | | [Collections](#collections) |
| [Borrowing](#borrowing) | | [Files & IO](#files--io) |
| [Pattern Matching](#pattern-matching) | | [Smart Pointers](#smart-pointers) |
| [Option](#option) | | [Concurrency](#concurrency) |
| [Result](#result) | | [Cargo](#cargo) |
| [Attributes](#attributes) | | [Testing](#testing) |
| [Macros Biasa](#macros-biasa) | | [Common Patterns](#common-patterns) |

---

# Hello World

```rust
fn main() {
    println!("Hello, World!");
}
```

```bash
cargo new hello_world
cd hello_world
cargo run
```

---

# Fundamentals

```
Compiled:         rustc / cargo
Typed:            Static, Strong
Memory:           Ownership (no GC)
Paradigm:         Multi (functional + OOP-like)
Null:             None (guna Option<T>)
Exception:        None (guna Result<T,E>)
```

**Keyword Utama**

```
let       → declare variable (immutable by default)
mut       → buat variable mutable
const     → constant (perlu type annotation)
static    → static variable (hidup sepanjang program)
fn        → function
struct    → structure
enum      → enumeration
impl      → implement methods
trait     → define shared behaviour
type      → type alias
use       → import
mod       → module
pub       → public visibility
async     → async function
await     → tunggu async
unsafe    → unsafe block
where     → trait bound clause
```

---

# Naming Conventions

| Perkara | Konvensyen | Contoh |
|---|---|---|
| Variable | snake_case | `nama_pekerja` |
| Function | snake_case | `kira_jumlah()` |
| Constant | SCREAMING_SNAKE | `MAX_SAIZ` |
| Static | SCREAMING_SNAKE | `VERSI_APP` |
| Type / Struct / Enum | PascalCase | `RekodPekerja` |
| Trait | PascalCase | `BolehPapar` |
| Module | snake_case | `pengurusan_fail` |
| Lifetime | lowercase short | `'a`, `'static` |
| Generic | PascalCase / short | `T`, `K`, `V`, `Item` |

---

# Variables

```rust
use std::collections::HashMap;

// Immutable (default)
let x = 5;
let y: i32 = 10;

// Mutable
let mut kiraan = 0;
kiraan += 1;

// Constant — perlu type, known at compile time
const MAX: u32 = 100;

// Static — satu alamat sepanjang program
static NAMA_APP: &str = "BAYU";

// Shadowing — declare semula dengan nama sama
let x = 5;
let x = x + 1;         // x = 6
let x = x.to_string(); // x = "6" (boleh tukar type!)

// Destructuring
let (a, b, c) = (1, 2, 3);
let [d, e, f] = [1, 2, 3];

// Underscore
let _ = "42".parse::<i32>(); // buang nilai serta-merta
let _tidak_guna = 5;         // simpan, tanpa amaran "unused"

// Type inference
let v = vec![1, 2, 3];    // Vec<i32>
let mut m = HashMap::new();
m.insert("Ali", 25);      // baru sekarang: HashMap<&str, i32>
```

---

# Data Types

## Integer

| Type | Bits | Min | Max |
|---|---|---|---|
| `i8` | 8 | -128 | 127 |
| `i16` | 16 | -32,768 | 32,767 |
| `i32` | 32 | -2,147,483,648 | 2,147,483,647 |
| `i64` | 64 | -9,223,372,036,854,775,808 | 9,223,372,036,854,775,807 |
| `i128` | 128 | -2¹²⁷ | 2¹²⁷ - 1 |
| `isize` | ikut mesin (64 pada PC biasa) | seperti `i64` | seperti `i64` |
| `u8` | 8 | 0 | 255 |
| `u16` | 16 | 0 | 65,535 |
| `u32` | 32 | 0 | 4,294,967,295 |
| `u64` | 64 | 0 | 18,446,744,073,709,551,615 |
| `u128` | 128 | 0 | 2¹²⁸ - 1 |
| `usize` | ikut mesin (64 pada PC biasa) | 0 | seperti `u64`. Untuk indeks dan `len()` |

```rust
let a: i32 = -42;
let b: u64 = 1_000_000; // _ sebagai separator
let c = 0xFF;           // hex
let d = 0b1010;         // binary
let e = 0o17;           // octal
```

## Float

```rust
let x: f32 = 3.14;
let y: f64 = 2.71828;  // default
```

## Boolean

```rust
let t: bool = true;
let f: bool = false;
```

## Character

```rust
let c: char = 'A';
let emoji: char = '🦀';  // Unicode!
```

## Tuple

```rust
let t: (i32, f64, bool) = (42, 3.14, true);
let (x, y, z) = t;          // destructure
println!("{}", t.0);         // akses by index
```

## Array

```rust
let arr: [i32; 5] = [1, 2, 3, 4, 5];
let zeros = [0; 10];         // [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
println!("{}", arr[0]);      // akses by index
println!("{}", arr.len());   // 5
```

## Slice

```rust
let arr = [1, 2, 3, 4, 5];
let slice: &[i32] = &arr[1..3]; // [2, 3]
let semua: &[i32] = &arr[..];   // semua element
```

## Type Casting

```rust
let x: i32 = 42;
let y = x as f64;        // i32 → f64
let z = 300_i32 as u8;   // 44! Dipotong senyap. Selamat: u8::try_from(300_i32)
let s = x.to_string();   // i32 → String
let n: i32 = "42".parse().unwrap(); // String → i32
```

---

# Operators

## Arithmetic

```
+    Tambah
-    Tolak
*    Darab
/    Bahagi (integer div untuk int)
%    Modulo / Remainder
**   (tiada! guna .pow())
```

## Comparison

```
==   Equal
!=   Not equal
<    Less than
>    Greater than
<=   Less than or equal
>=   Greater than or equal
```

## Logical

```
&&   AND (short-circuit)
||   OR  (short-circuit)
!    NOT
```

## Bitwise

```
&    AND
|    OR
^    XOR
!    NOT
<<   Shift left
>>   Shift right
```

## Assignment

```
=    Assign
+=   Add assign
-=   Sub assign
*=   Mul assign
/=   Div assign
%=   Mod assign
&=   Bitwise AND assign
|=   Bitwise OR assign
^=   Bitwise XOR assign
<<=  Shift left assign
>>=  Shift right assign
```

## Lain-lain

```
..    Range (exclusive): 0..5 = 0,1,2,3,4
..=   Range (inclusive): 0..=5 = 0,1,2,3,4,5
?     Error propagation
&     Reference / borrow
&mut  Mutable reference
*     Dereference
::    Path separator
.     Field / method access
->    Return type
=>    Match arm
|     Closure parameter / OR pattern
@     Binding in pattern
_     Wildcard
```

## Operator Precedence (tinggi ke rendah)

```
method, medan, panggilan, ?  →  - ! * & (unary)  →  as  →  * / %  →  + -
→  << >>  →  &  →  ^  →  |  →  == < >  →  &&  →  ||  →  .. ..=  →  = +=
```

Jadual penuh, dan perangkapnya (`-2i32.pow(2)` ialah -4): [Keutamaan Operator](special_symbols.md#2-siapa-dahulu-keutamaan-operator-).

---

# Strings

## Dua Jenis String

```
&str    → pinjaman: alamat + panjang. Teksnya di tempat lain (binary, String, …)
String  → pemilik: teksnya di heap, boleh membesar
```

## Buat String

```rust
let s1: &str    = "Hello";                    // literal
let s2: String  = String::new();              // empty
let s3: String  = String::from("Hello");      // from literal
let s4: String  = "Hello".to_string();        // dari &str
let s5: String  = format!("{} {}", "Hello", "World");
```

## Convert

```rust
let s1: &str = "Hello";
let owned: String = s1.to_string();           // &str → String
let owned: String = s1.to_owned();            // &str → String

let s3: String = String::from("Hello");
let borrow: &str = &s3;                       // String → &str
let borrow: &str = s3.as_str();               // String → &str
```

## String Methods

```rust
let s = String::from("Hello, World!");

assert_eq!(s.len(), 13);                      // bytes, bukan chars!
assert!(!s.is_empty());
assert!(s.contains("World"));
assert!(s.starts_with("Hello"));
assert!(s.ends_with("!"));
assert_eq!(s.to_uppercase(), "HELLO, WORLD!");
assert_eq!(s.to_lowercase(), "hello, world!");
assert_eq!("  hai  ".trim(), "hai");          // buang whitespace depan + belakang
assert_eq!("  hai  ".trim_start(), "hai  ");
assert_eq!("  hai  ".trim_end(), "  hai");
assert_eq!(s.replace("World", "Rust"), "Hello, Rust!");
assert_eq!(s.replacen("l", "L", 2), "HeLLo, World!"); // 2 yang pertama sahaja
assert_eq!(s.find("World"), Some(7));         // kedudukan bait
assert_eq!(s.rfind("l"), Some(10));           // dari kanan
assert_eq!("ab".repeat(3), "ababab");
assert_eq!("42".parse::<i32>(), Ok(42));      // Result

// Iterator
assert_eq!(s.split(", ").collect::<Vec<_>>(), ["Hello", "World!"]);
assert_eq!("a  b c".split_whitespace().count(), 3);
assert_eq!("satu\ndua".lines().count(), 2);
assert_eq!("é☕".chars().count(), 2);          // aksara Unicode
assert_eq!("é☕".bytes().count(), 5);          // bait

// Slice — indeks bait; PANIC kalau di luar, atau di tengah aksara
assert_eq!(&s[0..5], "Hello");
assert_eq!(s.get(0..99), None);               // versi tanpa panic

// Concat
let a = "Hello".to_string() + " World";       // `+` mengambil String di kiri
let b = format!("{} {}", "Hello", "World");
assert_eq!(a, b);
```

## String Append

```rust
let mut s = String::from("Hello");
s.push(' ');              // tambah char
s.push_str("World");      // tambah &str
s += " Rust";             // += operator
```

---

# Functions

```rust
// Asas
fn salam() {
    println!("Halo!");
}

// Dengan parameter
fn tambah(a: i32, b: i32) -> i32 {
    a + b           // tiada semicolon = return value
}

// Dengan return eksplisit
fn bahagi(a: f64, b: f64) -> f64 {
    if b == 0.0 {
        return 0.0; // return awal
    }
    a / b
}

// Multiple return (tuple)
fn min_maks(v: &[i32]) -> (i32, i32) {
    let min = *v.iter().min().unwrap();
    let max = *v.iter().max().unwrap();
    (min, max)
}

// Generic function
fn terbesar<T: PartialOrd>(a: T, b: T) -> T {
    if a > b { a } else { b }
}

// Dengan where clause
fn cetak<T>(x: T)
where
    T: std::fmt::Display + std::fmt::Debug,
{
    println!("{} {:?}", x, x);
}

// Never return type
fn crash() -> ! {
    panic!("program berhenti!");
}

// Associated function (macam static method)
struct Pekerja { nama: String }
impl Pekerja {
    fn baru(nama: &str) -> Self {      // → Self, bukan &self
        Pekerja { nama: nama.into() }
    }
}
```

---

# Control Structures

## If / Else

```rust
let x = 7;

// Asas
if x > 0 {
    println!("positif");
} else if x < 0 {
    println!("negatif");
} else {
    println!("sifar");
}

// If sebagai expression
let label = if x > 0 { "positif" } else { "bukan positif" };
```

## Loop

```rust
// loop — infinite, perlu break
let mut kiraan = 0;
let hasil = loop {
    kiraan += 1;
    if kiraan == 10 {
        break kiraan * 2; // break dengan nilai
    }
};
assert_eq!(hasil, 20);

// while
let mut x = 3;
while x > 0 {
    x -= 1;
}

// while let
let mut iter = "a b".split(' ');
while let Some(nilai) = iter.next() {
    println!("{}", nilai);
}

// for
for i in 0..5 { print!("{} ", i); }       // 0 1 2 3 4
for i in 0..=5 { print!("{} ", i); }      // 0 1 2 3 4 5
for i in (0..5).rev() { print!("{} ", i); } // 4 3 2 1 0

// Enumerate
let senarai = vec!["buku", "pen"];
for (i, val) in senarai.iter().enumerate() {
    println!("{}: {}", i, val);
}

for item in &senarai { println!("{}", item); } // borrow
for item in senarai { println!("{}", item); }  // consume: `senarai` habis di sini

// Loop label (nested break)
'luar: for i in 0..5 {
    for j in 0..5 {
        if i * j == 6 { break 'luar; } // berhenti pada i = 2, j = 3
    }
}
```

## Match

```rust
let x = 7;

match x {
    1       => println!("satu"),
    2 | 3   => println!("dua atau tiga"),
    4..=10  => println!("empat hingga sepuluh"),
    n       => println!("lain: {}", n), // binding; guna `_` jika nilainya tidak diperlukan
}

// Match sebagai expression
let teks = match x {
    1 => "satu",
    2 => "dua",
    _ => "lain",
};

// Match dengan guard
match x {
    n if n < 0 => println!("negatif"),
    0          => println!("sifar"),
    n          => println!("positif: {}", n),
}

// Destructure dalam match
let titik = (3, 0);
match titik {
    (0, 0) => println!("origin"),
    (x, 0) => println!("x-axis: {}", x),
    (0, y) => println!("y-axis: {}", y),
    (x, y) => println!("({}, {})", x, y),
}
```

## if let / while let / let else

```rust
let pilihan = Some(5);

// if let
if let Some(nilai) = pilihan {
    println!("{}", nilai);
}

if let Ok(n) = "42".parse::<i32>() {
    println!("{}", n);
}

// while let
let mut stack = vec![1, 2, 3];
while let Some(item) = stack.pop() {
    println!("{}", item); // 3, 2, 1
}

// let else (Rust 1.65+)
let Some(nilai) = pilihan else {
    return; // atau panic!, break, continue
};
println!("{}", nilai); // nilai tersedia di sini
```

---

# Ownership

```
Peraturan Ownership:
  1. Setiap nilai ada owner
  2. Hanya SATU owner pada satu masa
  3. Bila owner keluar scope → nilai di-drop
```

```rust
// Move
let s1 = String::from("hello");
let s2 = s1;             // s1 tidak valid lagi!
// println!("{}", s1);  // ERROR

// Copy (untuk Copy types: i32, f64, bool, char, &T, array/tuple of Copy)
let x = 5;
let y = x;               // x masih valid (Copy)
println!("{}", x);       // OK

// Clone
let s1 = String::from("hello");
let s2 = s1.clone();     // deep copy — mahal!
println!("{}", s1);      // OK

// Move ke fungsi
fn ambil(s: String) { } // s masuk, s di-drop selepas fungsi
let s = String::from("hello");
ambil(s);
// println!("{}", s);   // ERROR — s sudah move

// Return ownership
fn beri() -> String { String::from("hello") }
let s = beri();           // dapat ownership
```

---

# Borrowing

```
Peraturan Borrow:
  1. BANYAK &T (immutable) ATAU SATU &mut T
  2. TIDAK KEDUA-DUANYA serentak
  3. Reference mesti sentiasa valid
```

```rust
// Immutable borrow — terima &str, bukan &String: kedua-duanya boleh dihantar
fn panjang(s: &str) -> usize { s.len() }
let s = String::from("hello");
let len = panjang(&s);
println!("{}", s); // masih valid!

// Mutable borrow
fn tambah(s: &mut String) { s.push_str(" world"); }
let mut s = String::from("hello");
tambah(&mut s);

// Tidak boleh: dua mutable borrow serentak
let r1 = &mut s;
// let r2 = &mut s; // ERROR! kerana r1 masih digunakan di bawah
r1.push('!');

// Tidak boleh: immutable + mutable serentak
let r1 = &s;
let r2 = &s;       // OK — banyak immutable boleh
// let r3 = &mut s; // ERROR! ada immutable aktif
println!("{} {}", r1, r2); // r1, r2 tamat di sini
let r3 = &mut s;   // OK sekarang
r3.push('?');

// Slice borrow
let arr = [1, 2, 3, 4, 5];
let slice = &arr[1..3];    // [2, 3]
```

---

# Pattern Matching

```rust
// Struct destructure
struct Titik { x: i32, y: i32 }
let titik = Titik { x: 3, y: 4 };
let Titik { x, y } = titik;

// Enum destructure
enum Mesej {
    Keluar,
    Pindah { x: i32, y: i32 },
    Tulis(String),
}

for mesej in [Mesej::Pindah { x, y }, Mesej::Tulis("hai".into()), Mesej::Keluar] {
    match mesej {
        Mesej::Keluar           => println!("Keluar"),
        Mesej::Pindah { x, y }  => println!("{} {}", x, y),
        Mesej::Tulis(teks)      => println!("{}", teks),
    }
}

// @ binding
match x {
    n @ 1..=10 => println!("dalam julat: {}", n),
    _          => println!("luar julat"),
}

// Tuple struct
struct Warna(u8, u8, u8);
let Warna(r, g, b) = Warna(255, 128, 0);

// Nested
match ((1, 2), (3, 4)) {
    ((x, _), (_, y)) => println!("{} {}", x, y), // 1 4
}

// Or pattern
match x {
    1 | 2 | 3 => println!("kecil"),
    _         => println!("besar"),
}

// Pinjam melalui pattern: match pada rujukan
let nama = Some(String::from("Ali"));
match &nama {
    Some(n) => println!("{}", n), // n ialah &String
    None    => println!("tiada"),
}
println!("{:?}", nama); // masih valid
```

---

# Option

```rust
// Buat
let ada:   Option<i32> = Some(42);
let tiada: Option<i32> = None;

// Semak
assert!(ada.is_some());
assert!(tiada.is_none());
assert!(ada.is_some_and(|n| n > 40));

// Ambil nilai
assert_eq!(ada.unwrap(), 42);                 // PANIC kalau None
assert_eq!(ada.expect("mesej"), 42);          // PANIC + mesej kalau None
assert_eq!(tiada.unwrap_or(0), 0);
assert_eq!(tiada.unwrap_or_else(|| 1 + 1), 2); // dikira hanya kalau None
assert_eq!(tiada.unwrap_or_default(), 0);     // Default bagi i32

// Transform
assert_eq!(ada.map(|n| n * 2), Some(84));
assert_eq!(ada.map_or(0, |n| n * 2), 84);
assert_eq!(ada.and_then(|n| n.checked_sub(2)), Some(40)); // closure memulangkan Option
assert_eq!(ada.filter(|&n| n > 50), None);
assert_eq!(tiada.or(Some(0)), Some(0));
assert_eq!(tiada.or_else(|| Some(0)), Some(0));
assert_eq!(ada.zip(Some("str")), Some((42, "str")));
assert_eq!(Some(ada).flatten(), Some(42));    // Option<Option<T>> → Option<T>

// Convert
assert_eq!(ada.ok_or("ralat"), Ok(42));       // Option → Result
assert_eq!("x".parse::<i32>().ok(), None);    // Result → Option (buang error)

// Ubah di tempat asal
let mut slot = Some(1);
assert_eq!(slot.take(), Some(1));             // ambil, tinggalkan None
assert_eq!(slot, None);

// Pattern
match ada {
    Some(n) => println!("{}", n),
    None    => println!("tiada"),
}

// ? operator dalam fungsi yang memulangkan Option
fn digit_pertama(s: &str) -> Option<u32> {
    let c = s.chars().next()?; // return None kalau None
    c.to_digit(10)
}
assert_eq!(digit_pertama("7up"), Some(7));
assert_eq!(digit_pertama(""), None);
```

---

# Result

```rust
type R = Result<i32, String>;

// Buat
let ok:  R = Ok(42);
let err: R = Err("gagal".into());

// Semak
assert!(ok.is_ok());
assert!(err.is_err());

// Ambil nilai. Kaedah di bawah MENGAMBIL Result itu; `.clone()` supaya `ok` dan `err` boleh diguna lagi
assert_eq!(ok.clone().unwrap(), 42);                // PANIC kalau Err
assert_eq!(ok.clone().expect("mesej"), 42);         // PANIC + mesej kalau Err
assert_eq!(err.clone().unwrap_or(0), 0);
assert_eq!(err.clone().unwrap_or_else(|e| e.len() as i32), 5);
assert_eq!(err.clone().unwrap_or_default(), 0);     // Default bagi i32

// Transform
assert_eq!(ok.clone().map(|n| n * 2), Ok(84));
assert_eq!(err.clone().map_err(|e| e.len()), Err(5)); // ubah error
assert_eq!(ok.clone().and_then(|n| n.checked_mul(2).ok_or("melimpah".to_string())), Ok(84));
assert_eq!(err.clone().or_else(|_| R::Ok(0)), Ok(0));

// Convert
assert_eq!(ok.clone().ok(), Some(42));
assert_eq!(ok.clone().err(), None);

// Pinjam sahaja: tidak perlu clone
match &ok {
    Ok(n)  => println!("{}", n),
    Err(e) => println!("ralat: {}", e),
}
assert_eq!(err.as_ref().unwrap_err(), "gagal");

// ? operator — propagate error
fn proses(teks: &str) -> Result<i32, std::num::ParseIntError> {
    let n: i32 = teks.parse()?;  // return Err kalau Err
    Ok(n + 1)
}
assert_eq!(proses("41"), Ok(42));

// Iterator Result → Result<Vec>: berhenti pada Err pertama
let hasil: Result<Vec<i32>, _> = ["1", "2", "3"].iter().map(|s| s.parse::<i32>()).collect();
assert_eq!(hasil, Ok(vec![1, 2, 3]));
```

---

# Closures

```rust
// Asas
let tambah = |a, b| a + b;
let hasil = tambah(2, 3); // 5

// Dengan type annotation
let tambah = |a: i32, b: i32| -> i32 { a + b };

// Capture environment
let x = 5;
let tambah_x = |n| n + x;    // borrow x
println!("{}", tambah_x(3));  // 8

// Move capture
let s = String::from("hello");
let cetak = move || println!("{}", s); // s di-move ke closure
cetak();
// println!("{}", s); // ERROR — s sudah move

// Tiga jenis trait closure:
// Fn    — boleh dipanggil berkali-kali, borrow immutable
// FnMut — boleh dipanggil berkali-kali, borrow mutable
// FnOnce — boleh dipanggil SEKALI, consume capture

// Dalam fungsi
fn guna<F: Fn(i32) -> i32>(f: F, x: i32) -> i32 { f(x) }
fn guna_dyn(f: &dyn Fn(i32) -> i32, x: i32) -> i32 { f(x) }
fn simpan(f: Box<dyn Fn()>) { f(); }
```

---

# Iterators

```rust
let v = vec![1, 2, 3, 4, 5];

// Buat iterator
let mut w = v.clone();
for x in w.iter() { println!("{x}"); }      // &T; sama dengan `for x in &w`
for x in w.iter_mut() { *x += 1; }          // &mut T; sama dengan `for x in &mut w`
for x in w.into_iter() { println!("{x}"); } // T; sama dengan `for x in w`, dan w habis

// Adapters (lazy): tiada apa berlaku sehingga ada consumer seperti `collect`
let i = || v.iter().copied(); // `copied`: &T → T. Bukan Copy? `cloned`

assert_eq!(i().map(|x| x * 2).collect::<Vec<_>>(), [2, 4, 6, 8, 10]);
assert_eq!(i().filter(|x| x % 2 == 0).collect::<Vec<_>>(), [2, 4]);
assert_eq!(i().filter_map(|x| if x > 3 { Some(x * 2) } else { None }).collect::<Vec<_>>(), [8, 10]);
assert_eq!(i().take(2).flat_map(|x| [x, x * 10]).collect::<Vec<_>>(), [1, 10, 2, 20]);
assert_eq!([vec![1], vec![2, 3]].into_iter().flatten().collect::<Vec<_>>(), [1, 2, 3]);
assert_eq!(i().take(3).collect::<Vec<_>>(), [1, 2, 3]);
assert_eq!(i().skip(2).collect::<Vec<_>>(), [3, 4, 5]);
assert_eq!(i().take_while(|x| *x < 4).collect::<Vec<_>>(), [1, 2, 3]);
assert_eq!(i().skip_while(|x| *x < 3).collect::<Vec<_>>(), [3, 4, 5]);
assert_eq!(i().chain([9]).collect::<Vec<_>>(), [1, 2, 3, 4, 5, 9]);
assert_eq!(i().rev().collect::<Vec<_>>(), [5, 4, 3, 2, 1]);
assert_eq!(i().step_by(2).collect::<Vec<_>>(), [1, 3, 5]);
assert_eq!(i().inspect(|x| eprintln!("{x}")).collect::<Vec<_>>(), v); // debug tanpa mengubah
assert_eq!(i().enumerate().last(), Some((4, 5)));              // (index, item)
assert_eq!(i().zip(["a", "b"]).last(), Some((2, "b")));        // berhenti pada yang pendek
assert_eq!(i().peekable().peek(), Some(&1));                   // lihat tanpa mengambil

// Consumers
assert_eq!(i().sum::<i32>(), 15);
assert_eq!(i().product::<i32>(), 120);
assert_eq!(i().count(), 5);
assert_eq!(i().min(), Some(1));                       // None kalau kosong
assert_eq!(i().max(), Some(5));
assert_eq!(i().max_by_key(|x| x % 3), Some(5));       // juga min_by_key; seri: yang terakhir
assert!(i().any(|x| x > 3));
assert!(i().all(|x| x > 0));
assert_eq!(i().find(|x| *x > 3), Some(4));            // item
assert_eq!(i().position(|x| x > 3), Some(3));         // index
assert_eq!(i().fold(100, |acc, x| acc + x), 115);
assert_eq!(i().reduce(|acc, x| acc + x), Some(15));   // tanpa nilai mula
assert_eq!(i().nth(2), Some(3));                      // dari 0
assert_eq!(i().last(), Some(5));
i().for_each(|x| println!("{}", x));

// collect: jenis sasaran menentukan hasilnya
use std::collections::HashMap;
let peta = ["a", "b"].into_iter().zip([1, 2]).collect::<HashMap<_, _>>();
let teks = ["x", "y"].into_iter().collect::<String>(); // "xy"
let (kecil, besar): (Vec<i32>, Vec<i32>) = i().partition(|x| *x < 3);
let (a, b): (Vec<i32>, Vec<i32>) = [(1, 2), (3, 4)].into_iter().unzip(); // [1, 3] dan [2, 4]

// Custom iterator
struct Kiraan(u32);
impl Iterator for Kiraan {
    type Item = u32;
    fn next(&mut self) -> Option<u32> {
        self.0 += 1;
        if self.0 < 6 { Some(self.0) } else { None }
    }
}
assert_eq!(Kiraan(0).sum::<u32>(), 15);
```

---

# Error Handling

```rust
use anyhow::{Context, bail, ensure};
use thiserror::Error;

// Panic — untuk bugs, bukan expected errors
let x = 5;
assert!(x > 0, "x mesti positif");
// panic!("sesuatu yang tidak sepatutnya berlaku");

// Result — untuk expected errors yang boleh di-handle
fn baca_fail(laluan: &str) -> Result<String, std::io::Error> {
    std::fs::read_to_string(laluan)
}

// ? operator
fn proses() -> Result<(), Box<dyn std::error::Error>> {
    let kandungan = std::fs::read_to_string("fail.txt")?;
    let n: i32 = kandungan.trim().parse()?;
    println!("{}", n);
    Ok(())
}

// Custom error dengan thiserror
#[derive(Debug, Error)]
enum AppError {
    #[error("Tidak dijumpai: {0}")]
    TidakJumpai(String),
    #[error("IO error: {0}")]
    Io(#[from] std::io::Error), // `?` menukar io::Error kepada AppError
}

// anyhow untuk application code
fn app(teks: &str) -> anyhow::Result<i32> {
    let n = teks.parse::<i32>().context("Gagal parse nombor")?;
    ensure!(n > 0, "Nombor mesti positif");
    if n > 100 { bail!("Terlalu besar: {}", n); }
    Ok(n)
}
assert_eq!(app("abc").unwrap_err().to_string(), "Gagal parse nombor");

// map_err
let hasil = "abc".parse::<i32>()
    .map_err(|e| format!("Parse gagal: {}", e));
```

---

# Structs

```rust
// Regular struct
struct Pekerja {
    id:       u32,
    nama:     String,
    gaji_sen: i64,     // wang dalam sen, bukan f64
    aktif:    bool,
}

// Buat
let mut p = Pekerja {
    id:       1,
    nama:     String::from("Ali"),
    gaji_sen: 450_000,
    aktif:    true,
};

// Akses
println!("{}", p.nama);
p.gaji_sen = 500_000;

// Struct update syntax
let p2 = Pekerja { id: 2, nama: "Siti".into(), ..p };

// Tuple struct
struct Titik(f64, f64);
let t = Titik(1.0, 2.0);
println!("{}", t.0); // akses by index

// Unit struct
struct Penanda;
let tanda = Penanda;

// Implement methods
impl Pekerja {
    // Associated function (constructor)
    fn baru(id: u32, nama: &str, gaji_sen: i64) -> Self {
        Pekerja { id, nama: nama.into(), gaji_sen, aktif: true }
    }

    // Method
    fn salam(&self) -> String {
        format!("Halo, saya {}", self.nama)
    }

    // Mutable method
    fn naikkan_gaji(&mut self, sen: i64) {
        self.gaji_sen += sen;
    }

    // Consuming method
    fn ke_nama(self) -> String {
        self.nama
    }
}

// Derive macros
#[derive(Debug, Clone, PartialEq, Eq, Hash, Default)]
struct Data { x: i32, y: i32 }
```

---

# Enums

```rust
// Asas
enum Arah { Utara, Selatan, Timur, Barat }

// Dengan data
enum Mesej {
    Keluar,
    Pindah { x: i32, y: i32 },    // named fields
    Tulis(String),                  // tuple-like
    Warna(u8, u8, u8),             // multiple values
}

// Implement methods
impl Mesej {
    fn proses(&self) {
        match self {
            Mesej::Keluar           => println!("Keluar"),
            Mesej::Pindah { x, y } => println!("{},{}", x, y),
            Mesej::Tulis(s)        => println!("{}", s),
            Mesej::Warna(r, g, b)  => println!("#{:02X}{:02X}{:02X}", r, g, b),
        }
    }
}
Mesej::Warna(255, 128, 0).proses(); // #FF8000

// Option dan Result ialah enum biasa dalam std:
//   enum Option<T>    { None, Some(T) }
//   enum Result<T, E> { Ok(T), Err(E) }

// Derive
#[derive(Debug, Clone, PartialEq)]
enum Status { Aktif, TidakAktif, Tangguh }
```

---

# Traits

```rust
use std::fmt;

// Define trait
trait BolehSalam {
    fn salam(&self) -> String;

    // Default method
    fn salam_rasmi(&self) -> String {
        format!("Selamat datang, {}!", self.salam())
    }
}

// Implement
struct Pekerja { nama: String }
impl BolehSalam for Pekerja {
    fn salam(&self) -> String { self.nama.clone() }
    // salam_rasmi() ada default — tidak perlu implement
}

// Trait sebagai parameter
fn cetak_a(x: &impl BolehSalam)     { println!("{}", x.salam()); } // impl Trait
fn cetak_b<T: BolehSalam>(x: &T)    { println!("{}", x.salam()); } // generic bound
fn cetak_c(x: &dyn BolehSalam)      { println!("{}", x.salam()); } // trait object

// Multiple bounds
fn proses_a<T: Clone + fmt::Debug>(x: T) { }
fn proses_b<T>(x: T) where T: Clone + fmt::Debug { }

// Return impl Trait
fn buat_salam() -> impl BolehSalam { Pekerja { nama: "Ali".into() } }

// Trait objects (dynamic dispatch)
let list: Vec<Box<dyn BolehSalam>> = vec![
    Box::new(Pekerja { nama: "Ali".into() }),
];

// Display tiada derive dalam std: tulis sendiri
impl fmt::Display for Pekerja {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "Pekerja {}", self.nama)
    }
}
assert_eq!(buat_salam().salam_rasmi(), "Selamat datang, Ali!");
```

**Boleh di-derive** (`#[derive(Debug, Clone)]`):

| Trait | Memberi |
|---|---|
| `Debug` | `{:?}` |
| `Clone` | `.clone()` |
| `Copy` | disalin, bukan dipindah (perlu `Clone`) |
| `PartialEq` | `==` dan `!=` |
| `Eq` | janji `a == a` sentiasa benar; `f64` tidak boleh (perlu `PartialEq`) |
| `PartialOrd` | `<` `>` `<=` `>=` (perlu `PartialEq`) |
| `Ord` | `.sort()`, `.max()`, kunci `BTreeMap` (perlu `Eq` + `PartialOrd`) |
| `Hash` | kunci `HashMap` (bersama `Eq`) |
| `Default` | `::default()` |

`Display` tiada dalam senarai ini. [Derive](derive_guide.md)

---

# Generics

```rust
// Generic function
fn terbesar<T: PartialOrd>(list: &[T]) -> &T {
    let mut largest = &list[0];
    for item in list.iter() {
        if item > largest { largest = item; }
    }
    largest
}

// Generic struct
struct Pasangan<T, U> {
    pertama:  T,
    kedua:    U,
}

// Generic impl
impl<T: std::fmt::Display, U: std::fmt::Display> Pasangan<T, U> {
    fn papar(&self) {
        println!("{} {}", self.pertama, self.kedua);
    }
}

// Generic enum
enum Sama<T> { Ada(T), Tiada }

// Const generic
fn panjang_array<const N: usize>(arr: &[i32; N]) -> usize { N }

// Associated types dalam trait
trait Iterator {
    type Item;
    fn next(&mut self) -> Option<Self::Item>;
}

// Trait alias (workaround)
trait KlonPapar: Clone + std::fmt::Display {}
impl<T: Clone + std::fmt::Display> KlonPapar for T {}
```

---

# Lifetimes

```rust
// Lifetime annotation
fn terpanjang<'a>(s1: &'a str, s2: &'a str) -> &'a str {
    if s1.len() >= s2.len() { s1 } else { s2 }
}

// Struct dengan lifetime
struct Petikan<'a> {
    teks: &'a str,
}
impl<'a> Petikan<'a> {
    fn papar(&self) -> &'a str { self.teks }
}

// Multiple lifetimes
fn gabung<'a, 'b>(s1: &'a str, _s2: &'b str) -> &'a str { s1 }

// 'static — hidup sepanjang program
let s: &'static str = "teks literal";

// Lifetime elision rules (tidak perlu tulis bila):
// 1. Setiap reference parameter dapat lifetime sendiri
// 2. Kalau satu input lifetime → assign ke semua output
// 3. Kalau ada &self/&mut self → assign ke output

fn kata_pertama(s: &str) -> &str { // OK tanpa annotation
    s.split(' ').next().unwrap_or("")
}
assert_eq!(kata_pertama("Élan baharu"), "Élan");
```

---

# Modules

```rust
// Dalam fail yang sama. Fail berasingan: tulis `mod matematik;`, dan letak isinya
// dalam src/matematik.rs atau src/matematik/mod.rs
mod matematik {
    pub fn tambah(a: i32, b: i32) -> i32 { a + b }

    pub mod luas {
        pub fn segi_empat(a: i32, b: i32) -> i32 { a * semak(b) }
        fn semak(n: i32) -> i32 { n.max(0) } // private by default
    }
}

mod induk {
    fn induk_fn() -> i32 { 1 }

    pub mod anak {
        use super::induk_fn; // super: modul induk. Anak nampak yang private
        pub fn guna() -> i32 { induk_fn() }
    }
}

// Import
use matematik::tambah;
use crate::induk::anak;                    // crate: dari root
use std::collections::{HashMap, HashSet}; // beberapa sekali gus
use std::io::{self, Read};                // `io` dan `io::Read`
use std::collections::BTreeMap as Peta;   // alias
use matematik::luas::*;                   // wildcard (guna berhati-hati)

// Re-export: pengguna crate ini nampak `segi_empat` di root
pub use matematik::luas::segi_empat;

fn main() {
    println!("{} {} {}", tambah(2, 3), segi_empat(2, 3), anak::guna()); // 5 6 1
}
```

---

# Collections

## Vec\<T\>

```rust
let kosong: Vec<i32> = Vec::new();
assert!(kosong.is_empty());
let mut v = vec![1, 2, 3];

v.push(4);                                    // [1, 2, 3, 4]
assert_eq!(v.pop(), Some(4));                 // None kalau kosong
v.insert(1, 99);                              // [1, 99, 2, 3]
assert_eq!(v.remove(1), 99);                  // PANIC kalau index tiada
assert_eq!(v.len(), 3);
assert!(v.contains(&3));
assert_eq!(v.get(9), None);                   // Option<&i32>
assert_eq!(v[0], 1);                          // PANIC kalau di luar julat
assert_eq!(v.first(), Some(&1));
assert_eq!(v.last(), Some(&3));

v.extend([3, 0, -1]);                         // [1, 2, 3, 3, 0, -1]
v.dedup();                                    // buang pendua BERTURUTAN: [1, 2, 3, 0, -1]
v.retain(|&x| x >= 0);                        // [1, 2, 3, 0]
v.sort();                                     // [0, 1, 2, 3]
v.sort_by(|a, b| b.cmp(a));                   // [3, 2, 1, 0]
v.sort_by_key(|&x| i32::abs(x - 2));          // [2, 3, 1, 0] (stabil)
v.reverse();
assert_eq!(v, [0, 1, 3, 2]);

let mut v2 = vec![7, 8];
v.append(&mut v2);                            // v2 kini kosong
v.truncate(5);                                // simpan 5 yang pertama
assert_eq!(v, [0, 1, 3, 2, 7]);
assert_eq!(v.split_at(2), (&[0, 1][..], &[3, 2, 7][..])); // PANIC kalau 2 > len
assert_eq!(v.windows(3).count(), 3);          // slice bertindih
assert_eq!(v.chunks(2).count(), 3);           // tidak bertindih; yang akhir mungkin pendek
assert_eq!(v.drain(1..3).collect::<Vec<_>>(), [1, 3]); // buang dan pulangkan
v.clear();
```

## HashMap\<K, V\>

```rust
use std::collections::HashMap;
let mut map: HashMap<String, i32> = HashMap::new();

map.insert("a".into(), 1);                    // pulangkan nilai lama: Option
assert_eq!(map.get("a"), Some(&1));
if let Some(n) = map.get_mut("a") { *n += 1; }
assert_eq!(map["a"], 2);                      // PANIC kalau tiada
assert!(map.contains_key("a"));
assert_eq!(map.remove("a"), Some(2));
assert_eq!(map.len(), 0);
assert!(map.is_empty());

// Entry API
map.entry("b".into()).or_insert(0);           // masukkan kalau tiada
map.entry("c".into()).or_default();
map.entry("d".into()).or_insert_with(|| 42);  // dikira hanya kalau tiada
map.entry("b".into()).and_modify(|v| *v += 1).or_insert(0);
assert_eq!(map["b"], 1);

// Iterator — susunan RAWAK
for (kunci, nilai) in &map { println!("{kunci}: {nilai}"); }
for nilai in map.values_mut() { *nilai += 1; }
let mut kunci: Vec<_> = map.keys().collect();
kunci.sort();
assert_eq!(kunci, ["b", "c", "d"]);
assert_eq!(map.values().sum::<i32>(), 46);

// Buat dari array atau iterator
let map = HashMap::from([("a", 1), ("b", 2)]);
let map: HashMap<_, _> = ["a", "b"].into_iter().zip([1, 2]).collect();
```

## HashSet\<T\>

```rust
use std::collections::HashSet;
let mut set: HashSet<i32> = HashSet::new();

assert!(set.insert(1));      // true: baharu
assert!(!set.insert(1));     // false: sudah ada
assert!(set.contains(&1));
assert!(set.remove(&1));     // true: memang ada
assert_eq!(set.len(), 0);
assert!(set.is_empty());

// Set operations
let a = HashSet::from([1, 2, 3]);
let b = HashSet::from([2, 3, 4]);
assert_eq!(&a | &b, HashSet::from([1, 2, 3, 4])); // a.union(&b)
assert_eq!(&a & &b, HashSet::from([2, 3]));       // a.intersection(&b)
assert_eq!(&a - &b, HashSet::from([1]));          // a.difference(&b)
assert_eq!(&a ^ &b, HashSet::from([1, 4]));       // a.symmetric_difference(&b)
assert!(HashSet::from([2]).is_subset(&a));
assert!(a.is_superset(&HashSet::from([2])));
```

## VecDeque\<T\>

```rust
use std::collections::VecDeque;
let mut dq: VecDeque<i32> = VecDeque::new();

dq.push_back(1);                     // masuk belakang
dq.push_back(2);
dq.push_front(0);                    // masuk depan: [0, 1, 2]
assert_eq!(dq.front(), Some(&0));
assert_eq!(dq.back(), Some(&2));
assert_eq!(dq.pop_front(), Some(0)); // None kalau kosong
assert_eq!(dq.pop_back(), Some(2));
```

## BinaryHeap\<T\>

```rust
use std::collections::BinaryHeap;
use std::cmp::Reverse;

let mut heap: BinaryHeap<i32> = BinaryHeap::from([3, 1, 4]);
assert_eq!(heap.peek(), Some(&4));   // lihat sahaja
assert_eq!(heap.pop(), Some(4));     // max keluar dulu!

// Min-heap
let mut min = BinaryHeap::from([Reverse(3), Reverse(1)]);
assert_eq!(min.pop(), Some(Reverse(1))); // min keluar dulu
```

---

# Files & IO

```rust
use std::fs;
use std::io::{BufRead, BufReader, BufWriter, Write};
use std::path::{Path, PathBuf};

fn main() -> std::io::Result<()> {
    // Tulis fail — ganti semua kandungan
    fs::write("fail.txt", "baris 1\n")?;

    // Append — tanpa create(true), fail yang tiada memberi Err
    let mut fail = fs::OpenOptions::new().append(true).create(true).open("fail.txt")?;
    writeln!(fail, "baris 2")?;

    // Baca fail
    let kandungan = fs::read_to_string("fail.txt")?; // Err kalau bukan UTF-8
    let bytes = fs::read("fail.txt")?;               // Vec<u8>
    assert_eq!(kandungan.as_bytes(), bytes);

    // Baca baris per baris
    let pembaca = BufReader::new(fs::File::open("fail.txt")?);
    for baris in pembaca.lines() {
        println!("{}", baris?);
    }

    // Tulis dengan buffer
    let mut penulis = BufWriter::new(fs::File::create("lama.txt")?);
    writeln!(penulis, "baris 1")?;
    penulis.flush()?; // wajib: tanpanya, ralat tulisan terakhir hilang senyap

    // Path operations
    let laluan = Path::new("/tmp/fail.txt");
    println!("{} {} {}", laluan.exists(), laluan.is_file(), laluan.is_dir());
    assert_eq!(laluan.extension().unwrap(), "txt");
    assert_eq!(laluan.file_name().unwrap(), "fail.txt");
    assert_eq!(laluan.parent().unwrap(), Path::new("/tmp"));

    // PathBuf (owned)
    let mut pb = PathBuf::from("/tmp");
    pb.push("subfolder");
    let pb = pb.join("fail.txt");

    // Fail dan folder
    fs::create_dir_all("contoh/a/b")?;               // semua peringkat; create_dir: satu sahaja
    fs::copy("fail.txt", "contoh/salinan.txt")?;
    fs::rename("lama.txt", "contoh/baru.txt")?;
    for masukan in fs::read_dir("contoh")? {
        println!("{}", masukan?.path().display());
    }
    fs::remove_file("fail.txt")?;
    fs::remove_dir("contoh/a/b")?;                   // folder kosong sahaja
    fs::remove_dir_all("contoh")?;                   // BAHAYA: padam semua isinya
    Ok(())
}
```

---

# Smart Pointers

```rust
// Box<T> — heap allocation
let b = Box::new(5);
println!("{}", *b); // dereference

// Recursive type
enum Senarai {
    Nod(i32, Box<Senarai>),
    Akhir,
}

// Rc<T> — reference counting (single thread)
use std::rc::Rc;
let a = Rc::new(5);
let b = Rc::clone(&a);   // clone pointer, bukan data
println!("{}", Rc::strong_count(&a)); // 2

// Arc<T> — atomic Rc (multi thread)
use std::sync::Arc;
let a = Arc::new(5);
let b = Arc::clone(&a);

// RefCell<T> — runtime borrow checking
use std::cell::RefCell;
let rf = RefCell::new(5);
*rf.borrow_mut() += 1;    // mutable borrow
println!("{}", *rf.borrow()); // immutable borrow

// Rc<RefCell<T>> — shared mutable (single thread)
let shared = Rc::new(RefCell::new(vec![1, 2, 3]));
shared.borrow_mut().push(4);

// Arc<Mutex<T>> — shared mutable (multi thread)
use std::sync::Mutex;
let shared = Arc::new(Mutex::new(0));
*shared.lock().unwrap() += 1;

// Cell<T> — interior mutability untuk Copy types
use std::cell::Cell;
let c = Cell::new(5);
c.set(10);
println!("{}", c.get());

// Weak<T> — non-owning reference (break cycles)
use std::rc::Weak;
let strong = Rc::new(5);
let weak: Weak<i32> = Rc::downgrade(&strong);
if let Some(val) = weak.upgrade() { println!("{}", val); }

// Cow<'a, B> — clone on write
use std::borrow::Cow;
fn process(s: &str) -> Cow<'_, str> {
    if s.contains(' ') {
        Cow::Owned(s.replace(' ', "_"))
    } else {
        Cow::Borrowed(s)
    }
}
```

---

# Concurrency

```rust
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::mpsc;
use std::sync::{Arc, Mutex, RwLock};
use std::thread;

// Spawn thread
let handle = thread::spawn(|| {
    println!("thread baru!");
});
handle.join().unwrap(); // tunggu selesai

// Move closure
let v = vec![1, 2, 3];
let h = thread::spawn(move || println!("{:?}", v));
h.join().unwrap();

// Scoped thread — boleh pinjam, tanpa Arc
let data = vec![1, 2, 3];
thread::scope(|s| {
    s.spawn(|| println!("{:?}", data));
    s.spawn(|| println!("{}", data.len()));
}); // semua thread tamat di sini

// Mutex
let m = Arc::new(Mutex::new(0));
let m1 = Arc::clone(&m);
thread::spawn(move || {
    *m1.lock().unwrap() += 1;
}).join().unwrap();
assert_eq!(*m.lock().unwrap(), 1);

// RwLock — lepaskan `read` sebelum `write` dalam thread yang sama,
// atau program tersangkut (atau panic)
let rw = RwLock::new(vec![1, 2, 3]);
{
    let a = rw.read().unwrap();   // banyak reader OK
    println!("{}", a.len());
} // guard dilepaskan
rw.write().unwrap().push(4);      // exclusive writer

// Channel (mpsc)
let (tx, rx) = mpsc::channel::<i32>();
let tx1 = tx.clone();
thread::spawn(move || tx1.send(1).unwrap());
thread::spawn(move || tx.send(2).unwrap());
assert_eq!(rx.iter().sum::<i32>(), 3); // tamat apabila semua `tx` sudah di-drop

// Bounded channel — `send` menunggu apabila penuh
let (tx, rx) = mpsc::sync_channel::<i32>(5);

// Atomic
let kiraan = AtomicU64::new(0);
kiraan.fetch_add(1, Ordering::Relaxed);
assert_eq!(kiraan.load(Ordering::Relaxed), 1);

// Thread safety traits
// Send: boleh hantar ke thread lain
// Sync: boleh share (&T) antara thread
```

---

# Attributes

Attribute melekat pada item **selepasnya**. `#![…]` (dengan `!`) melekat pada crate atau modul yang mengandunginya.

| Attribute | Letak pada | Maksud |
|---|---|---|
| `#[derive(Debug, Clone, …)]` | struct, enum | jana impl trait |
| `#[allow(unused_variables)]` | mana-mana item | senyapkan lint. `#[expect(…)]`: sama, tetapi memberi amaran jika lint itu tidak lagi berlaku |
| `#[warn(…)]` `#[deny(…)]` | mana-mana item | jadikan lint amaran atau ralat |
| `#[must_use]` | fungsi, jenis | amaran jika hasilnya diabaikan |
| `#[cfg(test)]` `#[cfg(debug_assertions)]` | mana-mana item | compile hanya jika syarat benar |
| `#[cfg(feature = "mysql")]` `#[cfg(target_os = "linux")]` | mana-mana item | ikut feature atau sistem |
| `#[test]` `#[ignore = "sebab"]` | fungsi | ujian; langkau secara lalai |
| `#[should_panic(expected = "mesej")]` | fungsi `#[test]` | lulus hanya jika ia panic dengan mesej itu |
| `#[inline]` `#[inline(never)]` | fungsi | petunjuk kepada compiler, bukan jaminan |
| `#[deprecated(since = "1.0.0", note = "…")]` | item | amaran kepada pengguna |
| `#[repr(C)]` | struct, enum | susunan medan seperti C |
| `#[repr(u8)]` | enum | simpan sebagai `u8` |
| `#[serde(rename = "…")]` `#[serde(default)]` `#[serde(skip)]` | medan | [Serde](serde.md) |
| `#[macro_export]` | `macro_rules!` | dedahkan macro kepada crate lain |
| `#![allow(dead_code)]` | baris pertama fail | berlaku untuk seluruh crate |
| `#![feature(…)]` | punca crate | nightly sahaja |

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
#[repr(u8)]
enum Aras {
    Rendah = 1,
    Tinggi = 9,
}

#[must_use]
fn aras(n: i32) -> Aras {
    if n > 50 { Aras::Tinggi } else { Aras::Rendah }
}

assert_eq!(aras(80) as u8, 9);

#[cfg(debug_assertions)]
println!("binaan debug");
```

---

# Testing

```rust
fn bahagi(a: i32, b: i32) -> i32 {
    assert!(b != 0, "pembahagi sifar");
    a / b
}

// Unit test dalam mod
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_bahagi() {
        assert_eq!(bahagi(6, 3), 2);
    }

    #[test]
    #[should_panic(expected = "pembahagi sifar")]
    fn test_sifar() {
        bahagi(1, 0);
    }

    #[test]
    fn test_result() -> Result<(), String> {
        let n: i32 = "42".parse().map_err(|_| "bukan nombor".to_string())?;
        assert_eq!(n, 42);
        Ok(())
    }

    #[test]
    #[ignore = "lambat"]
    fn test_lambat() { /* ... */ }

    // Macros assertion
    #[test]
    fn semua_assert() {
        let (a, b, opt) = (1, 2, Some(3));
        assert!(a < b);
        assert!(a < b, "a ialah {a}"); // mesej apabila gagal
        assert_eq!(a + 1, b);
        assert_ne!(a, b);
        assert!(matches!(opt, Some(n) if n > 0));
    }
}
```

---

# Cargo

## Perintah Utama

```bash
# Projek baru
cargo new nama_projek          # binary
cargo new nama_projek --lib    # library

# Build
cargo build                    # debug
cargo build --release          # optimized
cargo check                    # semak ralat tanpa menghasilkan binary (laju)
cargo clean                    # padam target/

# Run
cargo run                      # debug
cargo run --release            # optimized
cargo run --bin nama_binary    # specific binary

# Test
cargo test                     # semua test
cargo test nama_test           # filter
cargo test -- --nocapture      # tunjuk println!
cargo test -- --ignored        # test yg di-ignore

# Docs
cargo doc                      # jana docs
cargo doc --open               # buka dalam browser

# Dependencies
cargo add serde                # tambah dependency
cargo add serde --features derive
cargo update                   # update dependencies

# Lints
cargo clippy                   # linter
cargo fmt                      # formatter

# Audit
cargo audit                    # check vulnerabilities (perlu: cargo install cargo-audit)
cargo tree                     # dependency tree
```

## Cargo.toml

```toml
[package]
name    = "nama-projek"
version = "0.1.0"
edition = "2024"

[dependencies]
serde = { version = "1", features = ["derive"] }
tokio = { version = "1", features = ["full"] }
axum  = "0.8"
sqlx  = { version = "0.9", optional = true, features = ["runtime-tokio"] }

[dev-dependencies]
mockall = "0.13"

[features]
default  = []
mysql    = ["dep:sqlx", "sqlx/mysql"]
postgres = ["dep:sqlx", "sqlx/postgres"]

[profile.release]
opt-level = 3
lto       = true
```

Beberapa crate dalam satu repo? `Cargo.toml` di punca hanya mengandungi:

```toml
[workspace]
resolver = "3"
members  = ["crate-a", "crate-b"]
```

---

# Macros Biasa

```rust
use std::fmt::Write; // untuk write! ke String. Ke fail: std::io::Write

// Output
print!("tanpa newline");
println!("dengan newline");
eprintln!("ke stderr");

// Format
let nama = "Ali";
assert_eq!(format!("Hello, {}!", nama), "Hello, Ali!");
assert_eq!(format!("Hello, {nama}!"), "Hello, Ali!");
assert_eq!(format!("{:?}", "a\n"), r#""a\n""#);    // Debug; {:#?} berbilang baris
assert_eq!(format!("{:05}", 42), "00042");         // zero-padded
assert_eq!(format!("{:.2}", 3.14159), "3.14");     // 2 decimal places
assert_eq!(format!("{:>5}", "ab"), "   ab");       // align kanan
assert_eq!(format!("{:<5}", "ab"), "ab   ");       // align kiri
assert_eq!(format!("{:^6}", "ab"), "  ab  ");      // tengah
assert_eq!(format!("{:b}", 5), "101");             // binary
assert_eq!(format!("{:x} {:X}", 255, 255), "ff FF"); // hex
assert_eq!(format!("{:o}", 8), "10");              // octal
assert_eq!(format!("{:e}", 1500.0), "1.5e3");      // scientific notation

// Collections
assert_eq!(vec![0; 3], [0, 0, 0]);

// Assertion
assert!(1 < 2);
assert_eq!(1 + 1, 2);
assert_ne!(1, 2);
debug_assert!(1 < 2);     // dibuang dalam release

// Debug
let x = dbg!(2 + 3) * 2;  // cetak fail:baris dan nilai ke stderr, pulangkan nilainya

// Semasa compile
const V: Option<&str> = option_env!("APP_VERSI"); // env! gagal compile kalau tiada
assert_eq!(concat!("a", "b", 1), "ab1");
assert_eq!(stringify!(a + b), "a + b");           // kod sebagai teks

// Write to buffer
let mut s = String::new();
write!(s, "{}", 1).unwrap();     // ke String: tidak akan gagal
writeln!(s, "{}", 2).unwrap();
assert_eq!(s, "12\n");

// Panic — semuanya jenis `!`, jadi sah di mana-mana
fn belum() -> i32 { todo!("tulis kemudian") }
fn tidak_disokong() -> i32 { unimplemented!() }
fn mustahil() -> i32 { unreachable!("sudah disemak") }
```

---

# Common Patterns

## Type Alias

```rust
use std::collections::HashMap;

struct AppError;

type Hasil<T> = Result<T, AppError>;
type PetaGaji = HashMap<String, i64>; // nama → sen

fn cari(peta: &PetaGaji, nama: &str) -> Hasil<i64> {
    peta.get(nama).copied().ok_or(AppError)
}
```

## Newtype

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
struct Sen(i64);
struct PekerjaId(u32);

fn bayar(siapa: PekerjaId, jumlah: Sen) { /* ... */ }

bayar(PekerjaId(7), Sen(450_000)); // tertukar susunan? Tidak compile
```

## Builder

```rust
#[derive(Debug, PartialEq)]
struct Kotak { x: i32, y: i32 }

#[derive(Default)]
struct Pembina { x: i32, y: i32 }

impl Pembina {
    fn x(mut self, x: i32) -> Self { self.x = x; self }
    fn y(mut self, y: i32) -> Self { self.y = y; self }
    fn bina(self) -> Kotak { Kotak { x: self.x, y: self.y } }
}

let k = Pembina::default().x(1).y(2).bina();
assert_eq!(k, Kotak { x: 1, y: 2 });
```

## RAII Guard

```rust
struct Guard(&'static str);

impl Drop for Guard {
    fn drop(&mut self) { println!("tutup {}", self.0); }
}

{
    let _g = Guard("sambungan"); // `let _ = …` akan menutupnya serta-merta
    println!("bekerja");
} // cetak: bekerja, kemudian: tutup sambungan
```

---

# Quick Reference Table

Padanan fungsi, operator dan sintaks PHP kini berada di satu tempat sahaja: [PHP → Rust Cheat Sheet](cheat-sheet.md).

---

*quick reference untuk Rust* 🦀
