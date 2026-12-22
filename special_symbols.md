# 🔣 Special Symbols dalam Rust: Cari Ikut Rupa

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Rujukan**
>
> 🎯 **Guna halaman ini untuk:**
> - cari maksud simbol mengikut rupa dan kedudukannya
> - tahu operator mana dikira dahulu
> - terjemah simbol PHP yang tiada dalam Rust
> - cari arahan format `{:…}`
>
> 🔗 **Berkaitan:** [Glosari](glosari.md), [Rust Quick Reference](rust_quick_reference.md), [Macros Deklaratif](macros_declarative.md)
<!-- meta:end -->

> Jumpa simbol yang anda tidak kenal? Cari **rupanya** di sini. Setiap baris memberi maksud ringkas, **nama Inggeris** untuk carian di internet, dan pautan ke bab yang menerangkannya.
>
> Enjin carian biasanya mengabaikan tanda baca. "rust turbofish" memberi jawapan; "rust ::<>" selalunya tidak.
>
> Semua mesej ralat di halaman ini daripada rustc 1.100.1, edition 2024.

---

## Tanya Dulu: Di Mana Simbol Itu Berdiri?

Simbol yang sama membawa maksud berbeza mengikut **kedudukannya**. Lihat `&` dan `*`:

```rust
use std::collections::*; // * di hujung `use`: semua nama awam di situ

fn jumlah(senarai: &[i32]) -> i32 { // & dalam jenis: "rujukan kepada"
    let mut n = 0;
    for &x in senarai { // & dalam corak: buka rujukan, ambil nilainya
        n += x;
    }
    n
}

fn main() {
    let harga = [3, 4];
    println!("{}", jumlah(&harga)); // & di hadapan nilai: pinjam
    println!("{}", 6 & 3); // & di antara dua nilai: bitwise AND

    let mut stok = 10;
    let s = &mut stok;
    *s += 5; // * di hadapan nilai: ikut rujukan
    println!("{}", stok * 2); // * di antara dua nilai: darab

    let kosong: HashMap<i32, i32> = HashMap::new();
    println!("{}", kosong.len());
}
```

```text
7
2
30
0
```

Empat kedudukan yang perlu dibezakan:

| Kedudukan | Contoh tempat |
|---|---|
| **Ekspresi** (nilai) | sebelah kanan `=`, hujah fungsi |
| **Jenis** | selepas `:` atau `->`, di dalam `<…>` |
| **Corak** (*pattern*) | sebelah kiri `=` dalam `let`, lengan `match`, selepas `for`, parameter |
| **Makro dan atribut** | selepas `#`, di dalam `macro_rules!` |

---

# 1. Cari Simbol 🔎

## `&` dan `*`

| Rupa | Kedudukan | Maksud | Cari sebagai |
|---|---|---|---|
| `&x` | ekspresi | pinjam `x` | [borrow](ownership.md#bab-7-borrow--pinjam-dengan--) |
| `&mut x` | ekspresi | pinjam untuk ubah | [mutable borrow](ownership.md#bab-8-mutable-borrow--mut-) |
| `&T`, `&mut T` | jenis | rujukan kepada `T` | reference type |
| `&x` | corak | padankan rujukan, dan namakan nilai di belakangnya | [reference pattern](destructuring.md#ke-mana-perginya-) |
| `a & b` | ekspresi | AND bit demi bit. Dengan `bool`, kedua-dua belah tetap dikira | bitwise AND |
| `a && b` | ekspresi | AND logik. Berhenti jika `a` palsu | short-circuit AND |
| `&&x`, `&&T` | ekspresi, jenis | rujukan kepada rujukan | [double reference](closures_iterators.md#kenapa-g-dalam-filter) |
| `&raw const x`, `&raw mut x` | ekspresi | *raw pointer*, tanpa membuat rujukan dahulu | [raw borrow](unsafe_rust.md#bab-2-raw-pointer-) |
| `*r` | ekspresi | nilai di belakang `r` | [dereference](smart_pointers.md#implement-deref) |
| `a * b` | ekspresi | darab | multiplication |
| `*const T`, `*mut T` | jenis | *raw pointer* | [raw pointer](unsafe_rust.md#bab-2-raw-pointer-) |
| `use a::*` | `use` | semua nama awam dalam `a` | glob import |

`**r` bukan simbol tersendiri. Ia `*` dua kali: ikut dua lapis rujukan.

## `!` dan `?`

| Rupa | Kedudukan | Maksud | Cari sebagai |
|---|---|---|---|
| `nama!(…)`, `nama![…]`, `nama!{…}` | di mana-mana | panggil makro. Kurungan mana pun boleh | [macro](macros_declarative.md) |
| `!x` | ekspresi | NOT: `bool` diterbalikkan, atau setiap bit integer | logical / bitwise NOT |
| `a != b` | ekspresi | tidak sama | not equal |
| `-> !` | jenis | fungsi ini tidak pernah pulang | never type |
| `x?` | ekspresi | `Err` atau `None`: pulang sekarang. Selain itu, ambil isinya | [question mark operator](option_result.md#b4-operator---cara-idiomatik) |
| `T: ?Sized` | jenis | `T` **boleh** bersaiz tidak diketahui, contohnya `str` | [relaxed bound](generics.md#4-parameter-lain-lifetime-const-dan-sized) |

## `:` dan `::`

| Rupa | Kedudukan | Maksud | Cari sebagai |
|---|---|---|---|
| `x: i32` | `let`, parameter, medan `struct` | jenis `x` ialah `i32` | type annotation |
| `Kad { id: 7 }` | ekspresi | isi medan `id` dengan 7 | struct literal |
| `Kad { id: n }` | corak | ambil medan `id`, namakan `n` | [struct pattern](destructuring.md#bab-2-destructuring-structs-) |
| `T: Display` | jenis | `T` mesti melaksanakan `Display` | [trait bound](generics.md#bab-3-trait-bound--t-mesti-boleh-) |
| `T: 'a`, `T: 'static` | jenis | `T` tidak memegang rujukan yang lebih pendek daripada `'a` | [lifetime bound](references_lifetimes.md#static-bound-dalam-generics) |
| `a::b` | laluan | `b` di dalam `a`: modul, jenis atau enum | [path](modules_project_structure.md#laluan-crate-self-super) |
| `::serde::Value` | laluan | mula daripada nama **crate luar** | absolute path |
| `parse::<i32>()` | ekspresi | beritahu jenis generik | [turbofish](cheat-sheet.md#24-turbofish--rust-unik) |
| `<T as Tr>::f(x)` | ekspresi | `f` daripada trait `Tr`, bukan yang lain | [fully qualified syntax](advanced_traits.md#bab-6-nama-yang-sama-) |

## `.`, `..` dan `..=`

| Rupa | Kedudukan | Maksud | Cari sebagai |
|---|---|---|---|
| `x.nama`, `x.0`, `x.f()` | ekspresi | medan, medan tuple, method | field access, method call |
| `a..b` | ekspresi | dari `a` hingga **sebelum** `b` | range |
| `a..=b` | ekspresi, corak | dari `a` hingga **termasuk** `b` | inclusive range |
| `a..`, `..b`, `..=b`, `..` | ekspresi | hujung terbuka. `&v[..]` ialah semua | RangeFrom, RangeTo, RangeFull |
| `80..`, `..50` | corak | julat terbuka | [range pattern](match_advanced.md) |
| `(a, ..)`, `Kad { id, .. }` | corak | abaikan yang lain | rest pattern |
| `[a, baki @ ..]` | corak | simpan yang selebihnya dalam `baki` | [slice pattern](destructuring.md#bab-5-destructuring-arrays--slices-) |
| `Kad { id: 2, ..lama }` | ekspresi | medan lain diambil daripada `lama` | struct update syntax |

`...` dalam corak ialah ralat sejak edition 2021 (E0783). Tulis `..=`.

## `|`, `@` dan `_`

| Rupa | Kedudukan | Maksud | Cari sebagai |
|---|---|---|---|
| `1 \| 2` | corak | 1 atau 2 | or-pattern |
| `\|x\| x + 1` | ekspresi | fungsi tanpa nama | [closure](closures_iterators.md#bab-1-closure--fungsi-tanpa-nama-) |
| `\|\| 5` | ekspresi (permulaan) | *closure* tanpa parameter | closure |
| `a \| b` | ekspresi | OR bit demi bit | bitwise OR |
| `a \|\| b` | ekspresi | OR logik. Berhenti jika `a` benar | short-circuit OR |
| `n @ 1..=5` | corak | padankan julat **dan** namakan nilainya | [binding pattern](match_advanced.md#bab-5-binding---operator-) |
| `_` | corak | abaikan. Ia tidak menyimpan apa-apa | wildcard |
| `_x` | corak | nama biasa, tanpa amaran "unused" | [lihat perangkapnya](#_-bukan-_x) |
| `Vec<_>` | jenis | compiler, teka jenis ini | inferred type |
| `1_000_000` | nombor | pemisah untuk mata manusia sahaja | digit separator |

## `=`, `=>`, `->`, `;` dan `,`

| Rupa | Kedudukan | Maksud | Cari sebagai |
|---|---|---|---|
| `x = 5` | ekspresi | beri nilai. Hasilnya `()`, bukan 5 | assignment |
| `a == b` | ekspresi | sama. Jenisnya mesti sepadan | equality |
| `Iterator<Item = u8>` | jenis | tetapkan jenis bersekutu | [associated type](trait_system.md#bab-2-associated-types-vs-generic-parameters-) |
| `corak => kod` | `match`, `macro_rules!` | "jika sepadan, buat ini" | [match arm](match_advanced.md#bab-1-match-asas--exhaustive-) |
| `fn f() -> T` | jenis | `f` memulangkan `T` | return type |
| `kod;` | pernyataan | jalankan dan **buang** nilainya | [statement](asas_bahasa.md#statement-vs-expression) |
| `[0; 5]`, `[i32; 5]` | ekspresi, jenis | lima salinan 0; tatasusunan lima `i32` | [array](array.md#bab-1-buat-array-) |
| `(5,)` | ekspresi, jenis | tuple satu elemen. Tanpa koma, ia hanya 5 | one-element tuple |

## `<`, `>`, `+` dan `-`

| Rupa | Kedudukan | Maksud | Cari sebagai |
|---|---|---|---|
| `Vec<i32>`, `fn f<T>()` | jenis | parameter generik | [generics](generics.md) |
| `a < b`, `a > b`, `a <= b`, `a >= b` | ekspresi | bandingkan | comparison |
| `x << 2`, `x >> 2` | ekspresi | anjak bit | bit shift |
| `for<'a> Fn(&'a str)` | jenis | untuk **setiap** lifetime `'a` | [higher-ranked trait bound](references_lifetimes.md#higher-ranked-trait-bounds-hrtb) |
| `impl Iterator<…> + use<'a>` | jenis | jenis pulangan ini memegang `'a`, tidak lebih | precise capturing |
| `T: Debug + Clone` | jenis | mesti memenuhi kedua-duanya | multiple bounds |
| `a + b`, `a - b`, `-a` | ekspresi | tambah, tolak, negatif | arithmetic |

## `/`, `%`, `^` dan tugasan gabungan

| Rupa | Maksud | Awas |
|---|---|---|
| `a / b` | bahagi | integer dibahagi integer kekal integer: `7 / 2` ialah 3 dan `-7 / 2` ialah -3. PHP memberi 3.5 dan -3.5 |
| `a % b` | baki | `-7 % 3` ialah -1, seperti PHP. Mahukan 2? `(-7i32).rem_euclid(3)` |
| `a ^ b` | XOR | **bukan** kuasa. Kuasa ialah `a.pow(b)` |
| `+=` `-=` `*=` `/=` `%=` | kira, kemudian simpan | |
| `&=` `\|=` `^=` `<<=` `>>=` | operasi bit, kemudian simpan | |

Nombor yang tidak muat dalam jenisnya: [Nombor Besar](large_numbers.md#bab-2-empat-jawapan-apabila-tidak-muat-). Membuat operator untuk jenis anda sendiri: [Operator Overloading](advanced_traits.md#bab-1-operator-overloading-).

## `'` (petikan tunggal)

| Rupa | Maksud | Cari sebagai |
|---|---|---|
| `'A'`, `'\n'` | **satu** aksara (`char`), bukan teks | char literal |
| `'a` | nama lifetime | [lifetime](references_lifetimes.md#bab-4-lifetime-annotations-asas-) |
| `'static` | boleh hidup sehingga program tamat | [static lifetime](references_lifetimes.md#bab-8-static-lifetime--static-bound-) |
| `'_` | ada lifetime di sini; compiler, teka | [elided lifetime](references_lifetimes.md#bab-7-lifetime-elision-rules-) |
| `'luar: for …`, `break 'luar` | label gelung | [loop label](asas_bahasa.md#continue-break-dan-label-loop) |

Satu petikan (`'a`) ialah nama. Dua petikan (`'a'`) ialah aksara.

## `"`, `\` dan huruf di hadapan petikan

| Rupa | Jenisnya | Guna |
|---|---|---|
| `"teks"` | `&'static str` | teks biasa |
| `r"C:\temp"` | `&'static str` | `\` tidak diproses |
| `r#"kata "hai""#` | `&'static str` | boleh mengandungi `"` |
| `b'A'` | `u8` | satu bait: 65 |
| `b"hai"` | `&'static [u8; 3]` | bait, bukan teks |
| `c"hai"` | `&'static CStr` | teks untuk fungsi C, tamat dengan bait 0 |
| `r#type` | nama | guna kata kunci sebagai nama (*raw identifier*) |
| `\` di hujung baris | | sambung baris; ruang di awal baris berikutnya dibuang |

Lagi: [Escape, Raw String dan Byte String](strings.md#escape-raw-string-dan-byte-string).

## `#`, `$` dan komen

| Rupa | Maksud | Cari sebagai |
|---|---|---|
| `#[derive(Debug)]` | atribut untuk item **selepasnya** | [outer attribute](rust_quick_reference.md#attributes) |
| `#![allow(…)]` | atribut untuk fail atau modul yang **mengandunginya** | inner attribute |
| `$x:expr` | dalam `macro_rules!`: tangkap satu ungkapan sebagai `$x` | [fragment specifier](macros_declarative.md#bab-2-fragment-specifiers-) |
| `$( … ),*` | dalam `macro_rules!`: ulang, dipisahkan koma. `*` sifar atau lebih, `+` satu atau lebih, `?` paling banyak satu | [repetition](macros_declarative.md#bab-3-ulangan-) |
| `$crate::f` | dalam `macro_rules!`: `f` daripada crate yang menulis makro itu | [$crate](macros_declarative.md#bab-8-berkongsi-macro-) |
| `// …`, `/* … */` | komen. `/* */` boleh bersarang, tidak seperti PHP | comment |
| `/// …` | dokumentasi untuk item **selepasnya** | [doc comment](unit_testing.md#bahagian-8-doc-tests-) |
| `//! …` | dokumentasi untuk fail atau modul ini. Mesti di atas sekali, jika tidak E0753 | inner doc comment |

## Kurungan

| Rupa | Maksud |
|---|---|
| `( … )` | hujah, tuple, atau kumpulkan ungkapan |
| `()` | "tiada apa-apa": jenis **dan** nilainya. Fungsi tanpa `->` memulangkan ini (*unit*) |
| `[ … ]` | tatasusunan, atau indeks: `v[0]` |
| `{ … }` | blok. Ungkapan terakhir tanpa `;` menjadi nilainya |
| `{ }` dalam teks format | [tempat nilai](#4-dalam-println-) |

## Simbol yang Tidak Digunakan

`~` dan `<-` ialah *token* yang sah tetapi tiada maksud dalam Rust yang stabil. Satu akibatnya: `x<-1` tanpa ruang ialah ralat. Tulis `x < -1`.

---

# 2. Siapa Dahulu? Keutamaan Operator ⚖️

Daripada paling kuat kepada paling lemah, mengikut *Rust Reference*:

| | Operator | Nota |
|---|---|---|
| 1 | `a::b`, `x.f()`, `x.medan`, `f(x)`, `v[i]`, `x?` | melekat paling kuat |
| 2 | `-x` `!x` `*x` `&x` `&mut x` | |
| 3 | `as` | |
| 4 | `*` `/` `%` | |
| 5 | `+` `-` | |
| 6 | `<<` `>>` | |
| 7 | `&` | |
| 8 | `^` | |
| 9 | `\|` | |
| 10 | `==` `!=` `<` `>` `<=` `>=` | tidak boleh dirantai |
| 11 | `&&` | |
| 12 | `\|\|` | |
| 13 | `..` `..=` | tidak boleh dirantai |
| 14 | `=` `+=` `-=` … | kanan ke kiri |
| 15 | `return` `break` *closure* | paling lemah |

## 🧠 Teka Outputnya

```rust
fn main() {
    let kebenaran = 0b110; // 6
    println!("{}", kebenaran & 0b010 == 0b010);
    println!("{}", -2i32.pow(2));
    println!("{}", 1 << 2 + 3);
}
```

<details>
<summary>👀 Jawapan</summary>

```text
true
-4
32
```

- **`true`.** `&` lebih kuat daripada `==`, jadi Rust membaca `(kebenaran & 0b010) == 0b010`. **PHP terbalik:** di sana `6 & 2 == 2` dibaca `6 & (2 == 2)`, dan hasilnya 0. Kod yang disalin dari PHP dengan kurungan masih betul. Kod Rust yang disalin ke PHP tanpa kurungan tidak.
- **`-4`.** Method lebih kuat daripada tanda negatif: `-(2i32.pow(2))`. Tulis `(-2i32).pow(2)` untuk mendapat 4. rustc ada lint untuk ini, `ambiguous_negative_literals`, tetapi ia **tertutup** secara lalai.
- **`32`.** `+` lebih kuat daripada `<<`: `1 << (2 + 3)`. Clippy memberi amaran untuk yang ini.
</details>

## Yang Compiler Tangkap

| Anda tulis | Kenapa ditolak | Tulis |
|---|---|---|
| `0..5.rev()` | `.rev()` melekat pada 5, bukan pada julat (E0689) | `(0..5).rev()` |
| `1 < x < 5` | perbandingan tidak boleh dirantai | `1 < x && x < 5` |
| `"42".parse<i32>()` | `<` dibaca sebagai "kurang daripada" | `"42".parse::<i32>()` |
| `a as usize < n` | `<` dibaca sebagai permulaan generik | `(a as usize) < n` |

Yang terakhir kelihatan betul kepada mata, tetapi `<` selepas nama jenis sentiasa membuka senarai generik:

```rust,compile_fail
fn main() {
    let a = 3i32;
    let n = 5usize;
    if a as usize < n {
        println!("muat");
    }
}
```

```text
error: `<` is interpreted as a start of generic arguments for `usize`, not a comparison
 --> src/main.rs:4:19
  |
4 |     if a as usize < n {
  |                   ^ --- interpreted as generic arguments
  |                   |
  |                   not interpreted as comparison
  |
help: try comparing the cast value
  |
4 |     if (a as usize) < n {
  |        +          +
```

> 💡 Ragu-ragu? Tulis kurungan. Ia percuma, dan pembaca seterusnya tidak perlu menghafal jadual di atas.

---

# 3. Datang dari PHP 🐘

Simbol ini wujud dalam PHP, tetapi tidak dalam Rust, atau maksudnya lain.

| PHP | Dalam Rust | Tulis |
|---|---|---|
| `$x` | ``expected pattern, found `$` `` | `x` |
| `$x++` | `Rust has no postfix increment operator` | `x += 1` |
| `$a . $b` | ``no field `b` on type `&str` `` | `format!("{a}{b}")` |
| `$a . $b`, ditulis `a + b` | ``cannot add `&str` to `&str` `` | `format!("{a}{b}")` |
| `$a .= $b` | ``unexpected token: `=` `` | `a.push_str(b)` (`a` ialah `String`) |
| `$o->nama` | `` `->` is not valid syntax for field accesses and method calls `` | `o.nama` |
| `$a === $b` | ``invalid comparison operator `===` `` | `a == b` |
| `$a <=> $b` | ``invalid comparison operator `<=>` `` | `a.cmp(&b)` |
| `2 ** 3` | ``type `{integer}` cannot be dereferenced`` | `2i32.pow(3)` |
| `$s ? 1 : 2` | `Rust has no ternary operator` | `if s { 1 } else { 2 }` |
| `$s ?: 1` | mesej yang sama | [tanya apa maksud "kosong" dahulu](null_vs_rust.md#bab-3-terjemah-----dan-isset-) |
| `$x ?? 1` | ``expected one of `,`, `.`, `?`, or an operator, found `1` `` | [`x.unwrap_or(1)`](null_vs_rust.md#bab-3-terjemah-----dan-isset-) |
| `$o?->nama` | mesej `->` di atas | [`map` atau `?`](null_vs_rust.md#bab-3-terjemah-----dan-isset-) |
| `$a and $b` | `` `and` is not a logical operator `` | `a && b` |
| `~$n` | `` `~` cannot be used as a unary operator `` | `!n` |
| `'hello'` | `character literal may only contain one codepoint` | `"hello"` |
| `['nama' => 'Ali']` | ``found `=>` `` | [`HashMap`](hashmap.md) atau `struct` |
| `@fopen(…)` | ``expected expression, found `@` `` | uruskan `Result` itu |
| `# komen` | ``expected one of `!` or `[` `` | `// komen` |

Dua daripadanya lebih licik daripada yang lain:

- **`2 ** 3`** dibaca sebagai `2 * (*3)`: darab, kemudian *dereference*. Sebab itu mesejnya bercakap tentang *dereference*, bukan tentang kuasa.
- **`['nama' => 'Ali']`**: rustc mencadangkan `>=`. Cadangan itu salah untuk anda.

---

# 4. Dalam `println!` 🖨️

`{` dan `}` di sini milik `format!`, bukan bahasa Rust. Bentuk penuhnya: `{nilai:isian jajaran tanda # 0 lebar .ketepatan jenis}`, dan semua bahagian selain `{}` boleh ditinggalkan.

| Tulis | Dengan | Keluar (`·` ialah ruang) | Maksud |
|---|---|---|---|
| `{}` | `42` | `42` | bentuk biasa (`Display`) |
| `{:?}` | `"a\tb"` | `"a\tb"` | untuk pengaturcara (`Debug`) |
| `{:5}` | `42` | `···42` | lebar 5: nombor ke kanan |
| `{:5}` | `"ab"` | `ab···` | lebar 5: teks ke **kiri** |
| `{:<5}` | `42` | `42···` | jajar kiri |
| `{:^6}` | `"ab"` | `··ab··` | tengah |
| `{:>5}` | `"ab"` | `···ab` | jajar kanan |
| `{:*>6}` | `"ab"` | `****ab` | isian `*`, jajar kanan |
| `{:05}` | `-42` | `-0042` | isi dengan 0, selepas tanda |
| `{:+}` | `42` | `+42` | sentiasa tunjuk tanda |
| `{:.2}` | `3.14159` | `3.14` | dua tempat perpuluhan |
| `{:8.2}` | `3.14159` | `····3.14` | lebar 8, dua perpuluhan |
| `{:.3}` | `"abcdef"` | `abc` | teks: **potong** pada 3 aksara |
| `{:b}` | `5` | `101` | binari |
| `{:#010b}` | `5` | `0b00000101` | binari dengan awalan, lebar 10 |
| `{:x}` | `255` | `ff` | heksadesimal; `{:X}` huruf besar |
| `{:#x}` | `255` | `0xff` | heksadesimal dengan awalan |
| `{:o}` | `8` | `10` | oktal |
| `{:e}` | `1234567.0` | `1.234567e6` | saintifik |
| `{:#?}` | struct, `Vec` | satu medan setiap baris | `Debug` yang disusun |
| `{:>lebar$}` | `lebar = 4` | ikut nilai `lebar` | lebar daripada pemboleh ubah; `{:.n$}` untuk ketepatan |

Nama terus di dalam kurungan (`{nama}`) hanya untuk **nama**. `{x.y}` dan `{x + 1}` ditolak: tulis `println!("{}", x.y)`.

`println!("{ nama: 1 }")` memberi ``invalid format string: expected `}`, found `n` ``. Untuk mencetak kurungan itu sendiri, tulis `{{` dan `}}`.

---

# 5. Tiga Perangkap 🪤

## `_` Bukan `_x`

Kedua-duanya mendiamkan amaran. Hanya satu yang menyimpan nilainya:

```rust
struct Kunci(&'static str);

impl Drop for Kunci {
    fn drop(&mut self) {
        println!("lepas: {}", self.0);
    }
}

fn main() {
    let _pintu = Kunci("_pintu");
    let _ = Kunci("_");
    println!("kerja bermula");
}
```

```text
lepas: _
kerja bermula
lepas: _pintu
```

`_` melepaskan kuncinya **sebelum** kerja bermula, tanpa sebarang amaran. Untuk `Mutex` dalam `std`, rustc menolak `let _ = m.lock();` (lint `let_underscore_lock`). Untuk jenis lain, seperti `Kunci` di atas, anda sendiri yang perlu nampak. Lagi: [`_` vs `_nama`](drop_lifecycle.md#_-vs-_nama--perbezaan-kritikal).

## `+` dalam `dyn`

`T: Display + Debug` sah. `dyn Display + Debug` tidak:

```rust,compile_fail,E0225
use std::fmt::{Debug, Display};

fn cetak(x: Box<dyn Display + Debug>) {
    println!("{x}");
}

fn main() {
    cetak(Box::new(1));
}
```

```text
error[E0225]: only auto traits can be used as additional traits in a trait object
 --> src/main.rs:3:31
  |
3 | fn cetak(x: Box<dyn Display + Debug>) {
  |                     -------   ^^^^^ additional non-auto trait
  |                     |
  |                     first non-auto trait
  |
  = help: consider creating a new trait with all of these as supertraits and using that trait here instead: `trait NewTrait: std::fmt::Display + Debug {}`
  = note: auto-traits like `Send` and `Sync` are traits that have special properties; for more information on them, visit <https://doc.rust-lang.org/reference/special-types-and-traits.html#auto-traits>
```

Selepas trait yang pertama, hanya *auto trait* (seperti `Send` dan `Sync`) dan satu lifetime boleh ditambah: `Box<dyn Display + Send + 'static>` sah. Untuk dua trait biasa, buat satu [supertrait](advanced_traits.md#bab-5-supertraits-).

## `##` Tidak Mencantum Nama

Dalam C, `a##b` mencantum dua nama dalam makro. **Rust tiada operator ini:**

```rust,compile_fail
macro_rules! gabung {
    ($a:ident, $b:ident) => {
        fn $a ## $b() {}
    };
}

gabung!(salam, dunia);

fn main() {}
```

```text
error: reserved multi-hash token is forbidden
 --> src/main.rs:3:15
  |
3 |         fn $a ## $b() {}
  |               ^^
  |
  = note: sequences of two or more # are reserved for future use since Rust 2024
help: consider inserting whitespace here
  |
3 |         fn $a # # $b() {}
  |                +
```

Edition 2024 menyimpan `##` untuk kegunaan masa depan. Edition 2021 membacanya sebagai dua `#`, dan tetap gagal. Untuk mencipta nama baharu dalam makro, lihat [had `macro_rules!`](macros_declarative.md#yang-mana-satu).

---

# 6. Bit sebagai Suis 🎚️

Operator bit paling kerap dijumpai sebagai set suis dalam satu nombor:

```rust
const BACA: u8 = 0b001;
const TULIS: u8 = 0b010;
const PADAM: u8 = 0b100;

fn main() {
    let mut izin = BACA | TULIS; // hidupkan dua suis
    println!("{izin:03b} boleh padam? {}", izin & PADAM != 0);

    izin |= PADAM; // hidupkan
    izin &= !TULIS; // matikan
    izin ^= BACA; // terbalikkan
    println!("{izin:03b} boleh padam? {}", izin & PADAM != 0);
}
```

```text
011 boleh padam? false
100 boleh padam? true
```

Untuk kebenaran pengguna dalam kod anda sendiri, `HashSet` dengan `enum` lebih mudah dibaca: [HashSet](hashsets.md). Suis bit sesuai apabila formatnya sudah ditetapkan oleh orang lain: fail, protokol, atau lajur pangkalan data.

---

# 7. Masih Tidak Jumpa? 🧭

1. **Tentukan kedudukannya dahulu:** ekspresi, jenis, corak, atau makro.
2. **Adakah ia di dalam makro?** `html!{ <p>… }` atau `json!({ … })` boleh mempunyai sintaks sendiri. Baca dokumentasi makro itu, bukan dokumentasi Rust.
3. **Buka dokumentasi pada komputer anda,** tanpa internet: `rustup doc --book` (Appendix B menyenaraikan operator dan simbol) atau `rustup doc --reference`.
4. **Ada kod ralat?** `rustc --explain E0225`.
5. **Simbol dalam nama crate:** `tokio-util` dalam `Cargo.toml` menjadi `tokio_util` dalam kod, kerana `-` ialah tolak.

---

## 🏆 Cabaran: Baca Tanpa Rujukan

```rust
use std::{collections::HashMap as Peta, fmt::Display};

#[derive(Debug, Clone)]
struct Rak<'a, T: Display> {
    isi: &'a [T],
    petak: Peta<&'a str, usize>,
}

impl<'a, T: Display> Rak<'a, T> {
    fn cari(&self, nama: &str) -> Option<&T> {
        let &i = self.petak.get(nama)?;
        self.isi.get(i)
    }
}

fn main() {
    let isi = [10, 20, 30];
    let rak = Rak { isi: &isi, petak: [("teh", 1), ("kopi", 9)].into() };

    for nama in ["teh", "kopi", "milo"] {
        match rak.cari(nama) {
            Some(n @ ..=20) => println!("{nama:<5}|{n:>4}|"),
            Some(_) => println!("{nama:<5}| >20|"),
            None => println!("{nama:<5}|{:->4}|", ""),
        }
    }
}
```

1. Apakah outputnya?
2. `kopi` dan `milo` kedua-duanya `None`. Baris mana yang menghasilkan setiap satu?
3. Apa maksud `&` dalam `let &i`, dan dalam `isi: &isi`?
4. `<` muncul dalam `Rak<'a, T>` dan `{nama:<5}`. Apa beza keduanya?
5. Apa maksud `:` dalam `T: Display`, `isi: &isi` dan `{n:>4}`?

<details>
<summary>👀 Jawapan</summary>

1. Outputnya:

```text
teh  |  20|
kopi |----|
milo |----|
```

2. `milo` tiada dalam `petak`, jadi `?` memulangkan `None` dari baris `let &i`. `kopi` ada, dengan petak 9, tetapi `isi` hanya mempunyai tiga elemen: `self.isi.get(i)` yang memulangkan `None`. Dua masalah yang berbeza, satu `None`: lihat [Satu None, Satu Maksud](null_vs_rust.md#bab-6-satu-none-satu-maksud-).
3. `let &i`: corak. `get` memberi `&usize`, dan `&i` mengambil `usize` di belakangnya. `&isi`: ekspresi. Ia meminjam tatasusunan itu.
4. Yang pertama membuka senarai parameter generik. Yang kedua milik `format!`: jajar ke kiri.
5. Syarat trait; mengisi medan; permulaan arahan format.
</details>

---

*Tanya kedudukannya dahulu, kemudian baru simbolnya.* 🦀
