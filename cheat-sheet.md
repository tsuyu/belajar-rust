# PHP → Rust Cheat Sheet

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Rujukan**
>
> 🎯 **Guna halaman ini untuk:**
> - cari padanan Rust bagi fungsi, operator atau sintaks PHP
> - nampak perbezaan kelakuan antara kedua-duanya sebelum ia menjadi pepijat
> - cari crate yang menggantikan fungsi terbina dalam PHP
>
> 🔗 **Berkaitan:** [Rust Quick Reference](rust_quick_reference.md), [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md)
<!-- meta:end -->

> Anda tahu nama fungsi PHP. Halaman ini memberi padanannya dalam Rust, dan **apa yang berbeza** antara kedua-duanya.
>
> - Lajur **Awas** kosong? Tiada perbezaan besar untuk kegunaan biasa.
> - Mahu faham sebabnya? Ikut pautan ke bab. Halaman ini kamus, bukan pelajaran.
> - Baru datang dari PHP? Mulakan dengan [Cara Berfikir Rust](thinking_in_rust_from_php.md).
>
> Contoh dijalankan pada PHP 8.3.22 dan rustc 1.100.1, edition 2024. "*Panic*" bermaksud program (atau *thread* itu) berhenti dengan mesej ralat.

**Lompat ke:** [Strings](#4-strings) · [Numbers](#5-numbers) · [Operators](#6-operators) · [Loops](#8-loops) · [Arrays](#9-arrays) · [Functions](#10-functions) · [Error Handling](#11-error-handling) · [OOP](#12-object-oriented-programming) · [File](#13-file-handling) · [Regex](#14-regular-expressions) · [Date](#15-date--time) · [Web](#25-web)

---

## Tujuh yang Paling Kerap Menipu

Semua ini **nampak** sama. Jawapannya tidak.

| Anda tulis | PHP memberi | Rust memberi |
|---|---|---|
| `7 / 2` | 3.5 | 3 |
| `"42abc"` kepada integer | 42 | `Err` |
| `"0"` kosong atau tidak? | `empty("0")` ialah `true` | `"0".is_empty()` ialah `false` |
| elemen ke-6 bagi senarai satu elemen | `null` dan amaran | `v[5]` *panic*; `v.get(5)` memberi `None` |
| gelung melalui map | ikut susunan masuk | `HashMap`: susunan rawak |
| integer terbesar + 1 | menjadi `float`, senyap | *panic* (*debug*), berpusing (*release*) |
| 31 Januari 2024 + 1 bulan | 2 Mac | 29 Februari (crate `chrono`) |

---

## 1. Basic Syntax

| PHP | Rust | Awas |
|---|---|---|
| `echo $x;` `print $x;` | `print!("{x}");` | tiada baris baharu, kedua-duanya |
| `echo "$x\n";` | `println!("{x}");` | |
| `echo true;` | `print!("{}", true);` | PHP mencetak `1`, dan `false` tidak mencetak apa-apa. Rust mencetak `true` / `false` |
| `// …` `# …` `/* … */` | `// …` `/* … */` | `#` dalam Rust memulakan [atribut](special_symbols.md#--dan-komen) |
| `<?php … ?>` | `fn main() { … }` | |
| `print_r($x)` `var_dump($x)` | `println!("{x:#?}");` `dbg!(&x);` | jenis itu perlu `#[derive(Debug)]` |
| `die("…");` | `eprintln!("…"); std::process::exit(1);` | PHP mencetak ke *stdout* dan keluar dengan kod **0** (berjaya) |
| `exit(1);` | `std::process::exit(1);` | `Drop` tidak berjalan: fail mungkin [tidak lengkap](drop_lifecycle.md#bab-10-bila-drop-tidak-berjalan-) |
| `namespace App\Model;` `use App\Model\X;` | `mod model;` `use crate::model::X;` | |
| `require 'util.php';` | `mod util;` | [Modules](modules_project_structure.md#bab-4-split-ke-fail-berbeza-) |

## 2. Variables & Data Types

```php
<?php
$nama = "Ali";
$umur = 25;
$umur = 26;
echo "$nama, $umur\n";
```

```rust
fn main() {
    let nama = "Ali"; // tidak boleh diubah
    let mut umur = 25; // `mut`: boleh diubah
    println!("{nama}, {umur}");
    umur = 26;
    println!("{nama}, {umur}");
}
```

`let` tanpa `mut` tidak boleh diberi nilai baharu. [Asas Bahasa Rust](asas_bahasa.md)

### Data Types Comparison

| PHP | Rust | Awas |
|---|---|---|
| `int` | `i64` | PHP: melebihi had menjadi `float`, senyap. Rust: *panic* dalam *debug*, berpusing dalam *release*. [Nombor Besar](large_numbers.md#bab-2-empat-jawapan-apabila-tidak-muat-) |
| `float` | `f64` | kedua-duanya tidak tepat untuk [wang](currency_handling_rust.md) |
| `string` | `String`, `&str` | mesti UTF-8. Bait sebarang: `Vec<u8>`. [Strings](strings.md) |
| `bool` | `bool` | syarat `if` mesti `bool`; tiada "truthy" |
| `?int`, `null` | `Option<i64>`, `None` | [Null vs Rust](null_vs_rust.md) |
| `array` (senarai) | `Vec<T>` | semua elemen satu jenis |
| `array` (berkunci) | `HashMap<K, V>` | **susunan hilang.** Perlu tersusun? `BTreeMap`, atau `Vec<(K, V)>` |
| `array` (rekod tetap) | `struct` | medan yang salah eja ditangkap semasa compile |
| `int\|string`, `mixed` | `enum` dengan data | [Enum dengan Data](struct_enum.md#bab-5-enum-dengan-data-) |
| `callable` | `impl Fn(i64) -> i64` | |
| `void`, `never` | `()`, `!` | |

### Type Casting

| PHP | Rust | Awas |
|---|---|---|
| `(int)"42"` | `"42".parse::<i64>()` | PHP: `"42abc"` → 42, `"abc"` → 0. Rust: `Err` untuk kedua-duanya, dan untuk `" 42 "` |
| `(float)"3.14"` | `"3.14".parse::<f64>()` | Rust menerima `"NaN"` dan `"inf"` |
| `(int)3.99` | `3.99_f64 as i64` | kedua-duanya memotong: 3, dan `-3.99` → -3 |
| `(string)$n` | `n.to_string()` | |
| `(bool)$n` | `n != 0` | |
| `(bool)$s` | `!s.is_empty()` | PHP: `"0"` ialah `false` |

[Type Conversions](type_conversions.md) menerangkan bila `as` memotong nilai tanpa memberitahu anda.

## 3. Constants

| PHP | Rust | Awas |
|---|---|---|
| `const MAX = 5;` `define('MAX', 5);` | `const MAX: i32 = 5;` | jenis wajib; nilai mesti diketahui semasa compile |
| `class A { const X = 1; }` | `impl A { const X: i32 = 1; }` | dibaca sebagai `A::X` |
| (tiada) | `static NAMA: &str = "…";` | satu alamat sepanjang program. **Bukan** pembolehubah global yang boleh diubah |
| `global` yang diubah | `AtomicU64`, atau `Mutex` dalam `static` | [Interior Mutability](interior_mutability.md) |
| nilai dikira semasa mula | `static X: LazyLock<T>` | dikira sekali, pada penggunaan pertama |

## 4. Strings

`s` di bawah ialah `&str` atau `String`. Indeks dan panjang dikira dalam **bait**.

| PHP | Rust | Awas |
|---|---|---|
| `strlen($s)` | `s.len()` | bait, bukan aksara: `"é"` ialah 2 |
| `mb_strlen($s)` | `s.chars().count()` | |
| `"Hai $nama"` | `format!("Hai {nama}")` | di dalam `{}` hanya nama; `{x.y}` ditolak |
| `$a . $b` | `format!("{a}{b}")` | |
| `$a .= $b` | `a.push_str(b)` | `a` mesti `mut String` |
| `strtoupper($s)` `strtolower($s)` | `s.to_ascii_uppercase()` `s.to_ascii_lowercase()` | A–Z sahaja; `é` tidak berubah (PHP 8.2+) |
| `mb_strtoupper($s)` `mb_strtolower($s)` | `s.to_uppercase()` `s.to_lowercase()` | semua huruf: `é` → `É` |
| `"\n"` `"\t"` `"\\"` | sama | `"\$"` PHP menjadi `"$"`. `'…'` dalam Rust ialah **satu** aksara (`char`), bukan teks |
| `ucfirst($s)` | [tulis sendiri](#ucfirst-dan-number_format) | |
| `trim($s)` | `s.trim()` | Rust turut membuang ruang Unicode, contohnya *non-breaking space* |
| `ltrim($s)` `rtrim($s)` | `s.trim_start()` `s.trim_end()` | ruang Unicode juga, seperti `trim` |
| `trim($s, "/")` `ltrim($s, "0")` | `s.trim_matches('/')` `s.trim_start_matches('0')` | |
| `str_replace("a", "b", $s)` | `s.replace("a", "b")` | |
| `substr($s, 1, 3)` | `s.get(1..4)` | `Option`. PHP memendekkan julat yang terlebih; Rust memberi `None`. `None` juga jika memotong di tengah aksara seperti `é`. `&s[1..4]` pula *panic* |
| `mb_substr($s, 1, 3)` | `s.chars().skip(1).take(3).collect::<String>()` | |
| `strpos($s, $x)` `strrpos($s, $x)` | `s.find(x)` `s.rfind(x)` | `Some(0)` dan `None`, jadi pepijat `0 == false` tidak wujud |
| `str_contains` `str_starts_with` `str_ends_with` | `s.contains(x)` `s.starts_with(x)` `s.ends_with(x)` | |
| `explode(",", $s)` | `s.split(',').collect::<Vec<_>>()` | teks kosong memberi **satu** elemen kosong, bukan senarai kosong |
| `explode("=", $s, 2)` | `s.splitn(2, '=')` | tepat dua bahagian? `s.split_once('=')` |
| `implode(", ", $v)` | `v.join(", ")` | `v` mesti senarai teks. Nombor: `map(\|n\| n.to_string())` dahulu |
| `str_repeat($s, 3)` | `s.repeat(3)` | |
| `strrev($s)` | `s.chars().rev().collect::<String>()` | PHP menterbalikkan bait, dan merosakkan `é` |
| `mb_str_split($s)` | `s.chars()` | |
| `str_pad($s, 5)` | `format!("{s:<5}")` | PHP mengira bait, Rust mengira aksara |
| `str_pad($s, 5, "0", STR_PAD_LEFT)` | `format!("{s:0>5}")` | |
| `substr_count($s, $x)` | `s.matches(x).count()` | |
| `str_word_count($s)` | `s.split_whitespace().count()` | PHP tidak mengira nombor: `"3 ekor kucing"` ialah 2, bukan 3 |
| `strcmp($a, $b)` | `a.cmp(b)` | `Ordering`, bukan nombor |
| `strcasecmp($a, $b) == 0` | `a.eq_ignore_ascii_case(b)` | |
| `ctype_digit($s)` | `!s.is_empty() && s.bytes().all(\|b\| b.is_ascii_digit())` | tanpa `!s.is_empty()`, teks kosong lulus |
| `ord($s)` `chr(65)` | `s.as_bytes()[0]` `char::from(65u8)` | `s` kosong: Rust *panic* |
| `nl2br($s)` | `s.replace('\n', "<br>\n")` | *escape* HTML dahulu |
| `htmlspecialchars($s)` | `{{ s }}` dalam Askama | automatik: [Askama](askama_guide.md#bab-6-escape-bergantung-pada-tempat-) |
| `<<<EOT … EOT` | `"…"` merentasi baris, atau `r#"…"#` | [Raw String](strings.md#escape-raw-string-dan-byte-string) |

`replace`, `trim` dan lain-lain **tidak** mengubah `s`. Ambil nilai yang dipulangkan, seperti dalam PHP.

### ucfirst dan number_format

Pustaka standard Rust tidak menyediakan kedua-duanya. Tulis sekali, simpan dalam modul anda:

```rust
fn ucfirst(s: &str) -> String {
    let mut c = s.chars();
    match c.next() {
        Some(h) => h.to_uppercase().collect::<String>() + c.as_str(),
        None => String::new(),
    }
}

/// Seperti `number_format($n)` untuk integer.
fn ribu(n: i64) -> String {
    let digit = n.unsigned_abs().to_string();
    let mut keluar = String::new();
    for (i, c) in digit.chars().enumerate() {
        if i > 0 && (digit.len() - i) % 3 == 0 {
            keluar.push(',');
        }
        keluar.push(c);
    }
    if n < 0 { format!("-{keluar}") } else { keluar }
}

fn main() {
    println!("{} {}", ucfirst("ali baba"), ucfirst("élan"));
    println!("{} {} {}", ribu(999), ribu(1000), ribu(-1234567));
}
```

```text
Ali baba Élan
999 1,000 -1,234,567
```

`ucfirst` ini setara dengan `mb_ucfirst` (PHP 8.4): ia menukar `é` juga. `ucfirst` PHP biasa hanya menukar a–z. Untuk wang dengan sen, lihat [Wang & Currency](currency_handling_rust.md#bab-6-baca-dan-papar-).

## 5. Numbers

| PHP | Rust | Awas |
|---|---|---|
| `7 / 2` | `7 / 2` | **PHP 3.5, Rust 3.** Mahukan 3.5: `7.0 / 2.0`, atau `f64::from(a) / f64::from(b)` untuk `i32` |
| `intdiv($a, $b)` | `a / b` | sifar: PHP melontar, Rust *panic*. `a.checked_div(b)` memberi `None` |
| `$a % $b` | `a % b` | `-7 % 3` ialah -1 dalam kedua-duanya |
| `2 ** 8` `pow(2, 8)` | `2i64.pow(8)` | `float`: `x.powf(1.5)`. `2 ** -1` ialah 0.5: guna `2f64.powi(-1)` |
| `round($x)` | `x.round()` | separuh menjauhi sifar, kedua-duanya |
| `round($x, 2)` | `(x * 100.0).round() / 100.0` | `1.005`: PHP memberi 1.01, Rust 1.0. Untuk wang: [Wang](currency_handling_rust.md#bab-2-bahagi-bermaksud-bundar-) |
| `echo 0.1 + 0.2;` | `print!("{}", 0.1 + 0.2);` | PHP mencetak 0.3, Rust 0.30000000000000004. Nilainya sama; hanya paparan berbeza |
| `number_format($x, 2)` | [tulis sendiri](#ucfirst-dan-number_format) | `{:.2}` tidak memberi koma ribu |
| `random_int(1, 6)` `rand(1, 6)` `mt_rand(1, 6)` | `rand::random_range(1..=6)` | crate `rand` 0.10 |

`$n` daripada borang? Baca dengan `parse`, kemudian guna `checked_add` atau `checked_mul`. [Nombor Besar](large_numbers.md)

## 6. Operators

Aritmetik, perbandingan, `&&`, `||`, `!` dan `+=` sama. Yang berbeza:

| PHP | Rust | Awas |
|---|---|---|
| `$a === $b` | `a == b` | jenis berlainan tidak compile |
| `$a == $b` | tiada | PHP: `"1" == "01"` ialah `true`. Tukar jenis dahulu, kemudian banding |
| `$a <=> $b` | `a.cmp(&b)` | `f64`: `a.total_cmp(&b)` |
| `$a and $b` `$a or $b` | `a && b` `a \|\| b` | `and` PHP lebih **lemah** daripada `=` |
| `$a xor $b` | `a ^ b` | untuk `bool` |
| `$x ?? 'a'` | `x.unwrap_or("a")` | [`??`, `?:`, `?->`](null_vs_rust.md#bab-3-terjemah-----dan-isset-) |
| `$x ??= 'a'` | `x.get_or_insert("a")` | |
| `$i++` | `i += 1` | |
| `$x instanceof Foo` | `match` pada `enum` | jenis `struct` sudah diketahui semasa compile |

Simbol yang tiada dalam Rust, dengan mesej ralatnya: [Special Symbols](special_symbols.md#3-datang-dari-php-).

## 7. Conditionals

```php
<?php
$markah = 72;
if ($markah >= 80) {
    $gred = "A";
} elseif ($markah >= 50) {
    $gred = "B";
} else {
    $gred = "C";
}
$ulasan = match ($gred) {
    "A" => "cemerlang",
    "B", "C" => "teruskan",
};
echo "$gred: $ulasan\n";
```

```rust
fn main() {
    let markah = 72;
    let gred = if markah >= 80 {
        "A"
    } else if markah >= 50 {
        "B"
    } else {
        "C"
    };
    let ulasan = match gred {
        "A" => "cemerlang",
        _ => "teruskan", // wajib: `&str` ada nilai lain yang mungkin
    };
    println!("{gred}: {ulasan}");
}
```

Kedua-duanya mencetak:

```text
B: teruskan
```

| PHP | Rust | Awas |
|---|---|---|
| `if ($s)` | `if !s.is_empty()` | `"0"` ialah palsu dalam PHP |
| `$x = $ok ? 1 : 2;` | `let x = if ok { 1 } else { 2 };` | |
| `switch` | `match` | `switch` membanding dengan `==` dan jatuh ke `case` berikutnya tanpa `break`. `match` tidak |
| `match` (PHP 8) | `match` | tiada padanan: PHP melontar semasa berjalan, Rust menolak semasa compile |
| `case 'Sab': case 'Ahd':` | `"Sab" \| "Ahd" =>` | |

Lebih lanjut: [Match Lanjutan](match_advanced.md), [if let](if_let.md).

## 8. Loops

```php
<?php
$barang = ["buku" => 3, "pen" => 10];
foreach ($barang as $nama => $kuantiti) {
    echo "$nama: $kuantiti\n";
}
for ($i = 3; $i > 0; $i--) {
    if ($i === 2) continue;
    echo "$i\n";
}
```

```rust
fn main() {
    let barang = [("buku", 3), ("pen", 10)]; // tatasusunan pasangan: susunan kekal
    for (nama, kuantiti) in &barang {
        println!("{nama}: {kuantiti}");
    }
    for i in (1..=3).rev() {
        if i == 2 {
            continue;
        }
        println!("{i}");
    }
}
```

Kedua-duanya mencetak:

```text
buku: 3
pen: 10
3
1
```

| PHP | Rust | Awas |
|---|---|---|
| `for ($i = 0; $i < 5; $i++)` | `for i in 0..5` | `0..=5` termasuk 5 |
| `for ($i = 5; $i > 0; $i--)` | `for i in (1..=5).rev()` | `5..=1` ialah julat **kosong**, bukan menurun. `range(5, 1)` PHP menurun |
| `foreach ($v as $x)` | `for x in &v` | tanpa `&`, `v` habis digunakan |
| `foreach ($v as $i => $x)` | `for (i, x) in v.iter().enumerate()` | |
| `foreach ($v as &$x)` | `for x in &mut v` | `*x += 1`. Tiada pembolehubah `$x` yang tertinggal selepas gelung |
| `foreach ($m as $k => $x)` | `for (k, x) in &m` | susunan `HashMap` rawak |
| `while ($i < 5)` | `while i < 5` | |
| `do { … } while ($i < 5);` | `loop { …; if i >= 5 { break; } }` | |
| `break 2;` | `break 'luar;` | dengan [label](asas_bahasa.md#continue-break-dan-label-loop) |
| `while (true)` | `loop` | `let x = loop { break 42; };` memberi nilai |

## 9. Arrays

`array` PHP ialah senarai **dan** kamus. Dalam Rust anda memilih salah satu dahulu: `Vec` atau `HashMap`.

### Senarai (`Vec`)

| PHP | Rust | Awas |
|---|---|---|
| `count($v)` | `v.len()` | |
| `$v[0]` | `v[0]` | di luar julat: PHP memberi `null` dan amaran, Rust *panic*. `v.get(0)` memberi `Option` |
| `$v[] = $x` `array_push` | `v.push(x)` | |
| `array_pop($v)` | `v.pop()` | kosong: `null` / `None` |
| `array_shift($v)` | `v.remove(0)` | kosong: Rust *panic*. Kerap? [`VecDeque`](queue_operations.md) |
| `array_unshift($v, $x)` | `v.insert(0, x)` | |
| `in_array($x, $v)` | `v.contains(&x)` | PHP membanding dengan `==`: `in_array("1e0", ["1"])` ialah `true` |
| `array_search($x, $v)` | `v.iter().position(\|y\| *y == x)` | `None`, bukan `false` |
| `sort($v)` `rsort($v)` | `v.sort()` `v.sort_by(\|a, b\| b.cmp(a))` | `f64`: `v.sort_by(f64::total_cmp)` |
| `usort($v, fn($a, $b) => $a['umur'] <=> $b['umur'])` | `v.sort_by_key(\|a\| a.umur)` | [beberapa lajur](array_techniques.md#bab-3-susun-ikut-beberapa-lajur-) |
| `ksort($m)` `asort($m)` `uasort($m, $f)` | kumpul ke `Vec<(K, V)>`, susun | `HashMap` tidak boleh disusun. [Kenapa](array_techniques.md#uasort-susun-map-mengikut-nilai) |
| `array_reverse($v)` | `v.reverse()` | mengubah `v` sendiri. Salinan: `v.iter().rev()` |
| `array_unique($v)` | `v.retain(\|x\| nampak.insert(*x))` | `nampak` ialah `HashSet`. `sort` + `dedup` mengubah susunan. `String`: `x.clone()` |
| `array_slice($v, 1, 2)` | `v.iter().skip(1).take(2)` | `&v[1..3]` *panic* jika terlebih; PHP memendekkannya |
| `array_slice($v, -2)` | `&v[v.len().saturating_sub(2)..]` | |
| `array_merge($a, $b)` (senarai) | `a.extend(b)` | mengubah `a` |
| `array_merge($a, $b)` (berkunci) | `a.extend(b)` | yang kemudian menang, dalam kedua-duanya. [Empat cara](array_techniques.md#bab-5-gabung--empat-cara-empat-jawapan-) |
| `$a + $b` (berkunci) | `for (k, x) in b { a.entry(k).or_insert(x); }` | yang **pertama** menang |
| `array_map($f, $v)` | `v.iter().map(f).collect::<Vec<_>>()` | |
| `array_filter($v, $f)` | `v.iter().filter(f)` | PHP mengekalkan kunci lama, jadi ada lubang: `[0, 2]` |
| `array_reduce($v, $f, 0)` | `v.iter().fold(0, f)` | |
| `array_sum($v)` `array_product($v)` | `v.iter().sum::<i64>()` `v.iter().product::<i64>()` | |
| `array_column($v, 'umur')` | `v.iter().map(\|x\| x.umur).collect::<Vec<_>>()` | |
| `array_chunk($v, 2)` | `v.chunks(2)` | |
| `array_fill(0, 3, 'x')` | `vec!["x"; 3]` | |
| `range(1, 10)` | `(1..=10).collect::<Vec<_>>()` | |
| `array_diff($a, $b)` | `a.iter().filter(\|x\| !b.contains(x))` | senarai besar: [`HashSet`](hashsets.md) |
| `array_count_values($v)` | `*m.entry(x).or_insert(0) += 1` | [Entry API](hashmap.md#bab-5-entry-api--pattern-paling-power-) |
| `array_combine($k, $v)` | `k.into_iter().zip(v).collect::<HashMap<_, _>>()` | panjang berbeza: PHP melontar, `zip` memotong **senyap** |
| `array_flip($m)` | `m.into_iter().map(\|(k, x)\| (x, k)).collect::<HashMap<_, _>>()` | |

### Berkunci (`HashMap`)

| PHP | Rust | Awas |
|---|---|---|
| `$m['a']` | `m["a"]` | tiada kunci: PHP memberi `null` dan amaran, Rust *panic*. `m.get("a")` memberi `Option` |
| `$m['a'] = 1;` | `m.insert("a", 1);` | |
| `unset($m['a']);` | `m.remove("a");` | |
| `array_key_exists('a', $m)` | `m.contains_key("a")` | |
| `isset($m['a'])` | `m.get("a").is_some()` | PHP: `false` jika nilainya `null`. [Bezanya](null_vs_rust.md#isset-lawan-array_key_exists) |
| `array_keys($m)` `array_values($m)` | `m.keys()` `m.values()` | susunan rawak |

Fungsi yang nampak setara tetapi mengubah kunci, susunan atau jumlah baris: [Teknik Array PHP → Rust](array_techniques.md).

## 10. Functions

```php
<?php
function sapa(string $nama, string $salam = "Hai"): string {
    return "$salam, $nama";
}
function tambah(int ...$n): int {
    return array_sum($n);
}
echo sapa("Ali"), "\n";
echo sapa("Siti", "Selamat pagi"), "\n";
echo tambah(1, 2, 3), "\n";
```

```rust
fn sapa(nama: &str, salam: Option<&str>) -> String {
    let salam = salam.unwrap_or("Hai");
    format!("{salam}, {nama}") // tiada `;`: inilah nilai yang dipulangkan
}

fn tambah(n: &[i64]) -> i64 {
    n.iter().sum()
}

fn main() {
    println!("{}", sapa("Ali", None));
    println!("{}", sapa("Siti", Some("Selamat pagi")));
    println!("{}", tambah(&[1, 2, 3]));
}
```

Kedua-duanya mencetak:

```text
Hai, Ali
Selamat pagi, Siti
6
```

| PHP | Rust | Awas |
|---|---|---|
| `function f(int $n): int` | `fn f(n: i64) -> i64` | jenis wajib, dan tidak ditukar secara automatik |
| `$salam = "Hai"` (nilai lalai) | `salam: Option<&str>`, atau `struct` tetapan | Rust **tiada** parameter lalai dan tiada *overloading* |
| `f(nama: "Ali")` | `struct` dengan nama medan | |
| `int ...$n` | `n: &[i64]` | panggil `f(&[1, 2, 3])` |
| `array &$v` | `v: &mut Vec<i64>` | pemanggil turut menulis `&mut` |
| `return [$a, $b];` | `(a, b)` | terima dengan `let (a, b) = f();` |
| `callable $f` | `f: impl Fn(i64) -> i64` | [Closure sebagai Parameter](closures_iterators.md#bab-8-closure-sebagai-parameter-dan-nilai-pulangan-) |
| `static $n = 0;` | medan `struct`, atau [`AtomicU64`](atomic_cache.md) | |

Terima `&str`, bukan `&String`; `&[T]`, bukan `&Vec<T>`. Pemanggil boleh memberi kedua-duanya.

## 11. Error Handling

```php
<?php
function bahagi(int $a, int $b): int {
    if ($b === 0) {
        throw new InvalidArgumentException("bahagi dengan sifar");
    }
    return intdiv($a, $b);
}
function purata(int $jumlah, int $orang): string {
    $p = bahagi($jumlah, $orang); // exception naik sendiri
    return "purata $p";
}
foreach ([4, 0] as $orang) {
    try {
        echo purata(20, $orang), "\n";
    } catch (InvalidArgumentException $e) {
        echo "ralat: ", $e->getMessage(), "\n";
    }
}
```

```rust
fn bahagi(a: i64, b: i64) -> Result<i64, String> {
    if b == 0 {
        return Err("bahagi dengan sifar".to_string());
    }
    Ok(a / b)
}

fn purata(jumlah: i64, orang: i64) -> Result<String, String> {
    let p = bahagi(jumlah, orang)?; // `?`: ralat naik, dan anda nampak di mana
    Ok(format!("purata {p}"))
}

fn main() {
    for orang in [4, 0] {
        match purata(20, orang) {
            Ok(teks) => println!("{teks}"),
            Err(e) => println!("ralat: {e}"),
        }
    }
}
```

Kedua-duanya mencetak:

```text
purata 5
ralat: bahagi dengan sifar
```

`String` sebagai ralat cukup untuk contoh. Dalam aplikasi, guna `enum`: [Error Handling](error_handling.md#bab-6-custom-error-types-).

| PHP | Rust | Awas |
|---|---|---|
| `throw new X("…")` | `return Err(X::…)` | pemanggil **nampak** `Result` dalam tandatangan |
| `try { … } catch (X $e)` | `match f() { Ok(x) => …, Err(e) => … }` | |
| (biar ia naik) | `f()?` | naik **satu** fungsi, bukan sehingga `catch` terdekat |
| `catch (A \| B $e)` | `Err(X::A \| X::B) =>` | |
| `finally` | `Drop` | berjalan juga apabila `?` pulang awal. [RAII](drop_lifecycle.md#bab-1-raii--the-core-pattern-) |
| `$e->getMessage()` | `e.to_string()` | |
| `$e->getPrevious()` | `e.source()` | [Error context](error_handling.md#error-context) |
| `class X extends Exception` | `enum X` dengan `thiserror` | [Custom Error](error_handling.md#bab-7-thiserror--anyhow-) |
| `@f()` | `let _ = f();` | menyembunyikan ralat, sama buruknya |
| ralat yang tidak ditangkap | `panic!` | untuk pepijat sahaja, bukan input pengguna |

Bila `unwrap`, bila `?`: [unwrap vs ?](unwrap_vs_question_mark.md).

## 12. Object-Oriented Programming

```php
<?php
interface Pemberitahu {
    public function hantar(string $mesej): string;
}
class Emel implements Pemberitahu {
    public function __construct(private string $alamat) {}
    public function hantar(string $mesej): string {
        return "emel {$this->alamat}: $mesej";
    }
}
class Sms implements Pemberitahu {
    public function __construct(private string $nombor) {}
    public function hantar(string $mesej): string {
        return "sms {$this->nombor}: $mesej";
    }
}
function umum(array $senarai, string $mesej): void {
    foreach ($senarai as $p) echo $p->hantar($mesej), "\n";
}
umum([new Emel("ali@example.com"), new Sms("555-0100")], "Hai");
```

```rust
trait Pemberitahu {
    fn hantar(&self, mesej: &str) -> String;
}

struct Emel {
    alamat: String, // tanpa `pub`: peribadi kepada modul ini
}

impl Emel {
    fn baru(alamat: &str) -> Self {
        Self { alamat: alamat.to_string() }
    }
}

impl Pemberitahu for Emel {
    fn hantar(&self, mesej: &str) -> String {
        format!("emel {}: {mesej}", self.alamat)
    }
}

struct Sms {
    nombor: String,
}

impl Pemberitahu for Sms {
    fn hantar(&self, mesej: &str) -> String {
        format!("sms {}: {mesej}", self.nombor)
    }
}

fn umum(senarai: &[Box<dyn Pemberitahu>], mesej: &str) {
    for p in senarai {
        println!("{}", p.hantar(mesej));
    }
}

fn main() {
    let sms = Sms { nombor: "555-0100".to_string() };
    umum(&[Box::new(Emel::baru("ali@example.com")), Box::new(sms)], "Hai");
}
```

Kedua-duanya mencetak:

```text
emel ali@example.com: Hai
sms 555-0100: Hai
```

`Box<dyn Pemberitahu>` membolehkan jenis berlainan berada dalam satu senarai. [Trait System](trait_system.md)

| PHP | Rust | Awas |
|---|---|---|
| `class` | `struct` + `impl` | |
| `new Akaun("Ali")` | `Akaun::baru("Ali")` | tiada konstruktor khas; `new` hanyalah kelaziman nama |
| `$this->nama` | `self.nama` | |
| `$a->simpan(5)` | `a.simpan(5)` | mengubah medan? `&mut self`, dan `let mut a` |
| `Akaun::cari()` `self::X` `static::X` | `Akaun::cari()` `Self::X` | tiada *late static binding* |
| `public` | `pub` | lalai Rust ialah peribadi |
| `private` | (tiada `pub`) | peribadi kepada **modul**, bukan kepada `struct` |
| `protected` | tiada | `pub(crate)` atau `pub(super)` paling hampir |
| `readonly` | medan tanpa `pub`, dan satu *getter* | |
| `interface` | `trait` | boleh dilaksanakan untuk jenis yang sudah wujud |
| `abstract class` | `trait` dengan method lalai | trait tidak menyimpan medan |
| `trait` (`use T;`) | `trait` dengan method lalai | namanya sama, mekanismenya lain |
| `extends` | tiada | simpan induk sebagai medan, atau kongsi melalui trait |
| `$b = $a` (objek) | `Rc::clone(&a)` | `let b = a;` memindahkan `a`. [Smart Pointers](smart_pointers.md) |

### Magic Methods

| PHP | Rust | Awas |
|---|---|---|
| `__construct` | `fn baru(…) -> Self` | |
| `__destruct` | `impl Drop` | [Drop](drop_lifecycle.md#bab-2-drop-trait--custom-destructor-) |
| `__toString` | `impl Display` | memberi `.to_string()` percuma |
| `__clone`, `clone $a` | `#[derive(Clone)]`, `a.clone()` | PHP: cetek, objek di dalam masih dikongsi. Rust: setiap medan di-*clone* |
| `__get` `__set` `__call` | tiada | medan dan method ditentukan semasa compile |
| `__invoke` | method biasa, atau *closure* | melaksanakan `Fn` sendiri belum stabil |
| `__serialize` | `#[derive(Serialize)]` | [Serde](serde.md) |
| `ArrayAccess` | `impl Index` | [Index](advanced_traits.md#bab-3-index-dengan-kunci-sendiri-) |
| `Countable`, `IteratorAggregate` | `fn len(&self)`, `impl IntoIterator` | |

## 13. File Handling

`p` ialah `&Path`; `fs` ialah `std::fs`. Hampir semua memulangkan `Result`, sedangkan PHP memberi `false` dan amaran.

| PHP | Rust | Awas |
|---|---|---|
| `file_get_contents($p)` | `fs::read_to_string(p)?` | bukan UTF-8? `Err`. Guna `fs::read(p)?` untuk bait |
| `file($p)` | `teks.lines()` | PHP mengekalkan `\n` di hujung setiap baris; Rust tidak |
| `file_put_contents($p, $s)` | `fs::write(p, s)?` | menggantikan semuanya. [Tulis dengan selamat](file_operations.md#bab-4-tulis-fail-selamat--atomic-write-) |
| `file_put_contents($p, $s, FILE_APPEND)` | `OpenOptions::new().append(true).create(true).open(p)?` | tanpa `create(true)`, fail yang tiada memberi `Err` |
| `fopen` … `feof` … `fgets` … `fclose` | `BufReader::new(File::open(p)?).lines()` | tanpa `\n` di hujung, tidak seperti `fgets`. Ditutup sendiri oleh `Drop` |
| `file_exists($p)` `is_file` `is_dir` | `p.exists()` `p.is_file()` `p.is_dir()` | jangan semak kemudian guna: [cuba terus](file_operations.md) |
| `filesize($p)` | `fs::metadata(p)?.len()` | |
| `unlink` `copy` `rename` | `fs::remove_file` `fs::copy` `fs::rename` | |
| `mkdir($d, 0777, true)` | `fs::create_dir_all(d)?` | tanpa ralat jika sudah ada; PHP memberi amaran |
| `rmdir($d)` | `fs::remove_dir(d)?` | kosong sahaja, kedua-duanya |
| `scandir($d)` | `fs::read_dir(d)?` | Rust: tanpa `.` dan `..`, dan **tidak** disusun |
| `glob("*.csv")` | crate `glob` | [Direktori](file_operations.md#bab-5-direktori-) |
| `basename($p)` `dirname($p)` | `p.file_name()` `p.parent()` | `Option` |
| `pathinfo($p, PATHINFO_EXTENSION)` | `p.extension()` | tanpa titik, kedua-duanya |
| `tempnam()` | crate `tempfile` | [Fail Sementara](file_operations.md#bab-8-fail-sementara--async-) |

Tambah satu baris pada fail log:

```rust,no_run
use std::fs::OpenOptions;
use std::io::Write;

fn main() -> std::io::Result<()> {
    let mut f = OpenOptions::new().append(true).create(true).open("aktiviti.log")?;
    writeln!(f, "log masuk: ali")?; // `writeln!` menambah `\n`; `write!` tidak
    Ok(())
}
```

Nama fail datang daripada pengguna? Baca [ini](file_operations.md#nama-fail-daripada-pengguna) dahulu.

## 14. Regular Expressions

Crate `regex`. Bina `Regex` sekali dalam `LazyLock`, bukan setiap kali fungsi dipanggil: membina corak jauh lebih mahal daripada menggunakannya.

```rust
use regex::Regex;
use std::sync::LazyLock;

static TARIKH: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"([0-9]{4})-([0-9]{2})").expect("corak sah"));

fn main() {
    if let Some(caps) = TARIKH.captures("dikemas kini 2024-03") {
        println!("tahun {} bulan {}", &caps[1], &caps[2]);
    }
}
```

```text
tahun 2024 bulan 03
```

| PHP | Rust | Awas |
|---|---|---|
| `preg_match('/…/', $s)` | `re.is_match(s)` | |
| `preg_match('/…/', $s, $m)` | `re.captures(s)` | `caps[1]` *panic* jika kumpulan tiada; `caps.get(1)` memberi `Option` |
| `preg_match_all` | `re.find_iter(s)` `re.captures_iter(s)` | |
| `preg_replace('/…/', '-', $s)` | `re.replace_all(s, "-")` | `re.replace` hanya yang pertama |
| `'$2_$1'` dalam gantian | `"${2}_$1"` | Rust membaca `$2_` sebagai kumpulan bernama `2_`. Kumpulan itu tiada, jadi `"a b"` menjadi `"a"`, tanpa ralat |
| `preg_replace_callback` | `re.replace_all(s, \|c: &Captures\| …)` | |
| `preg_split('/…/', $s)` | `re.split(s)` | |
| `preg_quote($s)` | `regex::escape(s)` | |
| `/…/i` | `(?i)…` | |
| `$` di hujung corak | `$` | PHP: `/^\d+$/` menerima `"123\n"`. Rust menolaknya |
| `\d` `\w` | `[0-9]` `[A-Za-z0-9_]` | `\d` Rust menerima digit Unicode seperti `٣`; PHP hanya dengan `/u` |
| `(?=…)` `(?<!…)` `\1` | tiada | crate `regex` menolak *lookaround* dan *backreference*, supaya masanya terjamin |

`contains`, `starts_with` atau `split_once` selalunya cukup, tanpa regex.

## 15. Date & Time

Crate `chrono`. `tarikh` di bawah ialah `NaiveDate`.

| PHP | Rust | Awas |
|---|---|---|
| `date('Y-m-d H:i:s')` | `Local::now().format("%Y-%m-%d %H:%M:%S")` | `i` minit menjadi `%M`; `%m` ialah bulan. Zon: [Hari Ini, di Mana?](datetime_timezone.md#bab-2-hari-ini-di-mana-) |
| `d/m/y` `j/n/Y` | `%d/%m/%y` `%-d/%-m/%Y` | |
| `D, d M Y` `l, j F Y` | `%a, %d %b %Y` `%A, %-d %B %Y` | nama Inggeris, kedua-duanya |
| `h:i A` `N` | `%I:%M %p` `%u` | |
| `time()` | `Utc::now().timestamp()` | |
| `strtotime('+7 days')` | `tarikh + Days::new(7)` | |
| `strtotime('+1 month')` | `tarikh + Months::new(1)` | 31 Januari 2024: PHP memberi 2 Mac, chrono 29 Februari. [Bulan](datetime_timezone.md#bulan-tidak-sama-panjang) |
| `strtotime($teks)` `date_create($teks)` | `NaiveDate::parse_from_str(s, "%d/%m/%Y")` | tiada tekaan: anda nyatakan formatnya. [Baca Tarikh](datetime_timezone.md#bab-3-baca-tarikh-daripada-manusia-) |
| `date_diff($a, $b)->days` | `(b - a).num_days()` | PHP sentiasa positif; Rust negatif jika terbalik |
| `checkdate(2, 30, 2024)` | `NaiveDate::from_ymd_opt(2024, 2, 30).is_some()` | |
| `mktime(0, 0, 0, 13, 32, 2024)` | `from_ymd_opt(2024, 13, 32)` | PHP melimpah ke 2025-02-01; Rust memberi `None` |
| `microtime(true)` | `Instant::now()` … `t.elapsed()` | untuk mengukur tempoh sahaja |

Zon masa, tarikh dalam database dan had umur: [Datetime & Timezone](datetime_timezone.md).

## 16. Math Functions

`x` ialah `f64` atau integer; `v` ialah `Vec`.

| PHP | Rust | Awas |
|---|---|---|
| `abs($x)` | `x.abs()` | `abs(PHP_INT_MIN)` menjadi `float`; `i64::MIN.abs()` *panic* dalam *debug* |
| `ceil($x)` `floor($x)` | `x.ceil()` `x.floor()` | hasilnya masih `float` dalam kedua-duanya |
| `sqrt($x)` `exp($x)` | `x.sqrt()` `x.exp()` | |
| `log($x)` `log10($x)` `log($x, 2)` | `x.ln()` `x.log10()` `x.log2()` | `log` PHP ialah `ln` |
| `fmod($a, $b)` | `a % b` | |
| `max($a, $b)` `min($a, $b)` | `a.max(b)` `a.min(b)` | |
| `max($v)` `min($v)` | `v.iter().max()` `v.iter().min()` | `Option`: senarai kosong memberi `None`. PHP melontar `ValueError` |
| `max($v)` untuk `float` | `v.iter().copied().max_by(f64::total_cmp)` | `f64` tiada `Ord`, kerana [NaN](advanced_traits.md#bab-4-susunan-separa-) |
| `pi()` `M_E` | `std::f64::consts::PI` `std::f64::consts::E` | |
| `is_nan` `is_finite` `is_infinite` | `x.is_nan()` `x.is_finite()` `x.is_infinite()` | |
| `dechex($n)` `decbin($n)` | `format!("{n:x}")` `format!("{n:b}")` | |
| `hexdec($s)` `bindec($s)` | `i64::from_str_radix(s, 16)` `i64::from_str_radix(s, 2)` | PHP mengabaikan aksara yang salah (*deprecated*); Rust memberi `Err` |

## 17. Type Checking

| PHP | Rust | Awas |
|---|---|---|
| `is_int` `is_float` `is_bool` `is_string` `is_array` `is_object` | tidak perlu | jenis sudah diketahui. Data bebas: [`serde_json::Value`](serde.md#value-bentuk-yang-tidak-diketahui) |
| `is_null($x)` | `x.is_none()` | |
| `is_numeric($s)` | `s.parse::<f64>().is_ok()` | berbeza pada `" 42"` (PHP ya, Rust tidak) dan `"NaN"` (PHP tidak, Rust ya) |
| `empty($s)` | `s.is_empty()` | PHP: `"0"` juga kosong |
| `empty($v)` | `v.is_empty()` | |
| `isset($x)` | `x.is_some()` | hanya untuk `Option`; pembolehubah yang tiada tidak compile |
| `gettype($x)` | `std::any::type_name_of_val(&x)` | untuk *debug* sahaja |

## 18. Output & Formatting

| PHP | Rust | Awas |
|---|---|---|
| `%s` `%d` | `{}` | |
| `%f` | `{:.6}` | `%f` sentiasa enam perpuluhan |
| `%.2f` | `{:.2}` | |
| `%8.2f` | `{:8.2}` | |
| `%05d` | `{:05}` | |
| `%+d` | `{:+}` | |
| `%-10s` `%10s` | `{:<10}` `{:>10}` | PHP mengira bait, Rust aksara |
| `%'*10s` | `{:*>10}` | |
| `%.3s` | `{:.3}` | |
| `%x` `%X` `%o` `%b` | `{:x}` `{:X}` `{:o}` `{:b}` | |
| `%e` | `{:.6e}` | PHP `1.500000e+3`, Rust `1.500000e3`. `{:e}` tanpa `.6` memberi `1.5e3` |
| `%1$s %2$s %1$s` | `{0} {1} {0}` | |
| `%%` | `%` | tetapi `{` ditulis `{{` |
| `fwrite(STDERR, …)` | `eprintln!(…)` | |

`sprintf` menjadi `format!`, dan `printf` menjadi `print!`. Lebar daripada pembolehubah, `Debug` dan binari: [Dalam `println!`](special_symbols.md#4-dalam-println-).

## 19. Scope & Closures

```php
<?php
$kadar = 8;
$cukai = fn($harga) => $harga * $kadar / 100;
$kiraan = 0;
$catat = function () use (&$kiraan) { $kiraan++; };
$catat();
$catat();
echo $cukai(200), " ", $kiraan, "\n";
```

```rust
fn main() {
    let kadar = 8;
    let cukai = |harga: i32| harga * kadar / 100;
    let mut kiraan = 0;
    let mut catat = || kiraan += 1;
    catat();
    catat();
    println!("{} {}", cukai(200), kiraan);
}
```

Kedua-duanya mencetak:

```text
16 2
```

| PHP | Rust | Awas |
|---|---|---|
| `global $x;` | hantar `x` sebagai parameter | |
| `function ($n) use ($m)` | `move \|n\| n * m` | kedua-duanya mengambil nilai semasa *closure* **dibuat**. Jenis bukan `Copy`, contohnya `String`, dipindahkan masuk |
| `fn($n) => $n * $m` | `\|n\| n * m` | PHP menyalin; Rust **meminjam**, jadi `m` tidak boleh diubah selagi *closure* itu digunakan |
| `function () use (&$n) { $n++; }` | `let mut f = \|\| n += 1;` | |

[Closures & Iterators](closures_iterators.md#bab-2-closure-menangkap-variable-)

## 20. Enums

```php
<?php
enum Status: string {
    case Aktif = "aktif";
    case Gantung = "gantung";

    public function bolehMasuk(): bool {
        return $this === self::Aktif;
    }
}
foreach (["aktif", "gantung", "entah"] as $teks) {
    $s = Status::tryFrom($teks);
    echo $teks, ": ", $s === null ? "tidak dikenali" : ($s->bolehMasuk() ? "masuk" : "tolak"), "\n";
}
```

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
enum Status {
    Aktif,
    Gantung,
}

impl Status {
    fn boleh_masuk(self) -> bool {
        self == Status::Aktif
    }
}

impl TryFrom<&str> for Status {
    type Error = String;

    fn try_from(teks: &str) -> Result<Self, Self::Error> {
        match teks {
            "aktif" => Ok(Status::Aktif),
            "gantung" => Ok(Status::Gantung),
            lain => Err(format!("status tidak dikenali: {lain}")),
        }
    }
}

fn main() {
    for teks in ["aktif", "gantung", "entah"] {
        let jawapan = match Status::try_from(teks) {
            Ok(s) if s.boleh_masuk() => "masuk",
            Ok(_) => "tolak",
            Err(_) => "tidak dikenali",
        };
        println!("{teks}: {jawapan}");
    }
}
```

Kedua-duanya mencetak:

```text
aktif: masuk
gantung: tolak
entah: tidak dikenali
```

| PHP | Rust | Awas |
|---|---|---|
| `Status::Aktif->value` | method `nilai(&self)`, atau `Display` | |
| `Status::from('x')` | `Status::try_from("x")?` | PHP melontar `ValueError` |
| `Status::tryFrom('x')` | `Status::try_from("x").ok()` | `null` / `None` |
| `Status::cases()` | tatasusunan `const` anda sendiri, atau crate `strum` | |
| (tiada) | `enum` dengan data dalam setiap varian | [Enum dengan Data](struct_enum.md#bab-5-enum-dengan-data-) |

## 21. Generics

PHP tiada generics; `@template` dalam PHPDoc hanya dibaca oleh alat seperti PHPStan. Dalam Rust, `fn terbesar<T: Ord>(v: &[T])` disemak oleh compiler. [Generics](generics.md)

## 22. Ownership & Borrowing

PHP tiada padanan. `$b = $a` bagi array dalam PHP memberi anda dua array. `let b = a;` bagi `Vec` dalam Rust **memindahkannya**, dan `a` tidak boleh digunakan lagi.

| Anda mahu | Tulis |
|---|---|
| baca sahaja | `&a` |
| ubah di tempat asal | `&mut a` |
| dua salinan berasingan | `a.clone()` |
| serahkan terus | `a` |

[Ownership](ownership.md) · [Move vs Copy](move_vs_copy.md)

## 23. Cargo & Project Structure

| PHP | Rust | Awas |
|---|---|---|
| `composer init` | `cargo new nama` | |
| `composer require x` | `cargo add x` | |
| `composer install` | `cargo build` | memuat turun **dan** membina |
| `composer update` | `cargo update` | |
| `composer.json` `composer.lock` | `Cargo.toml` `Cargo.lock` | *commit* kedua-duanya |
| `vendor/` | `~/.cargo/registry` | dikongsi antara projek. `target/` ialah hasil binaan |
| `php index.php` | `cargo run` | |
| `phpunit` | `cargo test` | terbina dalam |
| `phpstan` | `cargo clippy` | |
| `php-cs-fixer` | `cargo fmt` | |
| autoload PSR-4 | `mod` dan `use` | fail tanpa `mod` diabaikan **senyap** |

[Cargo](cargo.md) · [Modules & Struktur Projek](modules_project_structure.md)

## 24. Turbofish `::<>` (Rust Unik)

`::<Jenis>` memberitahu fungsi generic jenis yang anda mahu. Anda memerlukannya apabila compiler tidak dapat meneka:

```rust,compile_fail
fn main() {
    let n = "42".parse().unwrap(); // parse kepada apa?
    println!("{n}");
}
```

```text
error[E0284]: type annotations needed
    --> src/main.rs:2:9
     |
   2 |     let n = "42".parse().unwrap(); // parse kepada apa?
     |         ^        ----- type must be known at this point
     |
     = note: cannot satisfy `<_ as FromStr>::Err == _`
     = note: the type must also implement `FromStr`
…
help: consider giving `n` an explicit type
     |
   2 |     let n: /* Type */ = "42".parse().unwrap(); // parse kepada apa?
     |          ++++++++++++
```

(`…`: nota tentang kod dalam pustaka standard, dipendekkan.)

Dua cara membetulkannya. Kedua-duanya sama:

```rust
fn main() {
    let a: i32 = "42".parse().unwrap(); // jenis pada pembolehubah
    let b = "42".parse::<i32>().unwrap(); // turbofish
    println!("{}", a + b);
}
```

```text
84
```

| Situasi | Tulis |
|---|---|
| ada pembolehubah | `let n: i32 = s.parse()?;` |
| di tengah rantaian, tiada pembolehubah | `s.parse::<i32>()? * 2` |
| kumpul ke koleksi | `.collect::<Vec<_>>()` (`_`: compiler teka jenis elemen) |
| tiada argumen untuk diteka | `size_of::<u64>()` |

Compiler meneka daripada penggunaan juga: jika `n` dihantar kepada fungsi yang menerima `i32`, anda tidak perlu menulis apa-apa. Kenapa `collect` perlu tahu: [`collect`](closures_iterators.md#collect-perlu-tahu-jenis-hasil).

## 25. Web

| PHP | Rust | Awas |
|---|---|---|
| `$_GET` `$_POST` | `Query<T>` `Form<T>` | [Axum: Extractors](axum_guide.md#bahagian-3-extractors--baca-request-) |
| `$_SESSION` | `tower-sessions` | [Session](session_management.md) |
| `header('Location: …')` | `Redirect::to("…")` | [Axum: Response](axum_guide.md#bahagian-4-response--hantar-balas-) |
| `mysqli`, `PDO` | `sqlx` | [Prepared Statement](ps.md) |
| `password_hash` `password_verify` | crate `argon2` | jangan `md5` atau `sha1`: [Password Hashing](web_security.md#bahagian-2-password-hashing-yang-betul-) |
| `json_encode($x)` | `serde_json::to_string(&x)?` | PHP menulis `é` sebagai `\u00e9` dan `/` sebagai `\/`; `1.0` menjadi `1`. [Serde](serde.md) |
| `json_decode($s)` | `serde_json::from_str::<T>(s)?` | PHP memberi `null` untuk JSON yang rosak, tanpa ralat |
| `base64_encode($s)` | `BASE64_STANDARD.encode(s)` | crate `base64`, `use base64::prelude::*` |
| `fgetcsv` `fputcsv` | crate `csv` | [CSV](csv_manipulation.md) |
| `curl_exec`, `file_get_contents('https://…')` | crate `reqwest` | [Klien HTTP](network_programming.md#bab-6-klien-http-dengan-reqwest-) |
| `getenv('X')` | `std::env::var("X")` | `Err`, bukan `false`. [Config](config_management.md) |
| `error_log($s)` | `tracing::error!(…)` | [Logging](audit_trail_logging.md) |
| `uniqid()` | `Uuid::new_v4()` | crate `uuid`. `uniqid` boleh diteka: jangan guna untuk token |
| `sleep(2)` | `thread::sleep(Duration::from_secs(2))` | dalam `async`: `tokio::time::sleep(…).await` |

Sebelum menulis borang log masuk: [Web Security](web_security.md).

---

## Rujukan Bersilang

| Anda mahu | Pergi ke |
|---|---|
| Kenapa tabiat PHP gagal dalam Rust | [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md) |
| `null`, `??`, `isset` | [Null vs Rust](null_vs_rust.md) |
| Maksud satu simbol | [Special Symbols](special_symbols.md) |
| Sintaks Rust tanpa PHP | [Rust Quick Reference](rust_quick_reference.md) |
| Maksud satu istilah | [Glosari](glosari.md) |
