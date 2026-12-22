# 🚫 Null vs Rust: Tiada, tetapi Tiada Apa?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Struct & Enum](struct_enum.md)
>
> 🎯 **Anda akan boleh:**
> - ramal apa yang PHP 8 buat dengan null: senyap, amaran, atau berhenti
> - terjemah `??`, `?:`, `?->`, `??=` dan `isset` ke Rust tanpa mengubah maksudnya
> - elak perangkap `None` dalam bandingan, susunan dan purata
> - tukar data yang boleh tiada kepada jenis yang pasti ada, di sempadan
> - pilih antara `Option`, enum bernama dan `Result<Option<T>, E>`
> - bezakan medan yang tiada daripada `null` dalam JSON, dan elak perangkap `NULL` dalam SQL
> - baca dan betulkan 5 ralat `Option` yang biasa bagi pengaturcara PHP
>
> ➡️ **Seterusnya:** [Option & Result](option_result.md) · 🔗 **Berkaitan:** [Option & Result](option_result.md), [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md), [Serde (JSON/TOML)](serde.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi null: apa yang PHP buat dengannya, cara menterjemah `??`, `?->` dan `isset`, dan tempat bug null masih hidup dalam Rust.
> Semua method `Option`, saiznya, dan pilihan antara `Option` dan `Result` → [Option & Result](option_result.md). `if let` dan `let else` → [if let](if_let.md).
>
> Semua output daripada rustc 1.100.1 (edition 2024, Windows) dan PHP 8.3.22. Laluan fail dalam mesej dibuang, dan beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Kupon yang Tidak Pernah Tamat

Kedai anda ada tiga kupon. SETIA5 untuk pelanggan setia, dan ia **tidak pernah tamat**, jadi tarikhnya `null`:

```php
<?php
$hariIni = "2026-12-22";
$semua = [
    ["kod" => "RAYA10", "tamat" => "2026-04-30"],
    ["kod" => "TAHUNBARU", "tamat" => "2027-01-31"],
    ["kod" => "SETIA5", "tamat" => null], // null: tiada tarikh tamat
];
foreach ($semua as $k) {
    $status = $k["tamat"] < $hariIni ? "TAMAT" : "sah";
    echo $k["kod"], ": $status\n";
}
```

```text
RAYA10: TAMAT
TAHUNBARU: sah
SETIA5: TAMAT
```

Kupon yang tidak pernah tamat, tamat. Tiada amaran, walaupun semua amaran dihidupkan. PHP menganggap `null` lebih kecil daripada mana-mana tarikh.

"Rust tiada null," kata rakan anda. Jadi anda menulisnya semula, baris demi baris:

```rust,compile_fail,E0308
struct Kupon {
    kod: &'static str,
    tamat: Option<&'static str>, // None: tiada tarikh tamat
}

fn main() {
    let hari_ini = "2026-12-22";
    let k = Kupon { kod: "SETIA5", tamat: None };
    let status = if k.tamat < hari_ini { "TAMAT" } else { "sah" };
    println!("{}: {status}", k.kod);
}
```

```text
error[E0308]: mismatched types
9 |     let status = if k.tamat < hari_ini { "TAMAT" } else { "sah" };
  |                               ^^^^^^^^ expected `Option<&str>`, found `&str`
help: try wrapping the expression in `Some`
9 |     let status = if k.tamat < Some(hari_ini) { "TAMAT" } else { "sah" };
  |                               +++++        +
```

Compiler berhenti tepat pada baris yang salah, dan memberi cadangan. Anda menerimanya:

```rust
struct Kupon {
    kod: &'static str,
    tamat: Option<&'static str>, // None: tiada tarikh tamat
}

fn main() {
    let hari_ini = "2026-12-22";
    let k = Kupon { kod: "SETIA5", tamat: None };
    let status = if k.tamat < Some(hari_ini) { "TAMAT" } else { "sah" };
    println!("{}: {status}", k.kod);
}
```

```text
SETIA5: TAMAT
```

Ia compile. Clippy senyap. **Bug PHP itu kini dalam Rust.**

Rust memang bertanya soalan yang betul: "bagaimana jika tiada?" Cadangan itu cuma menjawab soalan yang lain: "bagaimana supaya jenisnya sama?" Jawapan yang sebenar ada dalam peraturan kedai:

```rust
struct Kupon {
    kod: &'static str,
    tamat: Option<&'static str>, // None: tiada tarikh tamat
}

fn sudah_tamat(k: &Kupon, hari_ini: &str) -> bool {
    match k.tamat {
        Some(tarikh) => tarikh < hari_ini,
        None => false, // tiada tarikh tamat: tidak pernah tamat
    }
}

fn main() {
    let semua = [
        Kupon { kod: "RAYA10", tamat: Some("2026-04-30") },
        Kupon { kod: "TAHUNBARU", tamat: Some("2027-01-31") },
        Kupon { kod: "SETIA5", tamat: None },
    ];
    for k in &semua {
        let status = if sudah_tamat(k, "2026-12-22") { "TAMAT" } else { "sah" };
        println!("{}: {status}", k.kod);
    }
}
```

```text
RAYA10: TAMAT
TAHUNBARU: sah
SETIA5: sah
```

Bab ini tentang dua perkara: apa yang `Option` jaga untuk anda, dan apa yang ia **tidak** jaga.

## 🤔 Fikir Dulu

1. Kenapa ralat null selalunya muncul jauh daripada tempat null itu masuk?
2. `$x ?? 10` dan `$x ?: 10`. Beza apabila `$x` ialah 0?
3. Tiga harga: 500, tiada, 320. Yang paling murah?

<details>
<summary>💡 Petunjuk</summary>

1. Kerana kebanyakan operasi PHP menerima null dan terus berjalan. [Bab 1](#bab-1-satu-null-banyak-maksud-).
2. `??` memberi 0. `?:` memberi 10. [Bab 3](#bab-3-terjemah-----dan-isset-).
3. Bergantung pada cara anda bertanya. `min()` akan menjawab "tiada". [Bab 4](#bab-4-none-dalam-bandingan-dan-kiraan-).
</details>

## 🗺️ Visual: Di Mana Anda Diberitahu

```text
PHP     pangkalan data ──► susun ──► kira ──► simpan ──► papar 💥
           null masuk      diam      diam     diam       baru nampak

Rust    pangkalan data ──► [ tiada? ] ──► susun ──► kira ──► simpan ──► papar
         Option<Tarikh>    anda jawab     Tarikh: dijamin ada
                           SEKALI, di sini
```

## 🧾 Analogi: Kotak "Tarikh Tamat" yang Kosong

Borang kertas, dan satu kotak dibiarkan kosong. Kerani A membacanya sebagai "tiada had". Kerani B: "lupa diisi". Kerani C menaip `0`. Ketiga-tiganya munasabah, dan borang itu tidak membetulkan sesiapa.

| Borang | Kod |
|---|---|
| Kotak kosong | `null` |
| Kotak kosong, dan kerani **mesti** bertanya sebelum meneruskan | `Option<T>` |
| Kotak tanda: ☐ tiada had ☐ belum diisi ☐ tarikh: ____ | `enum` |

Kerani yang bertanya masih boleh tersalah menjawab. Kotak tanda lebih baik: soalannya sudah tertulis.

---

## Peta Pembelajaran

```text
Bab 1  Satu null, banyak maksud
Bab 2  Jenis yang bertanya
Bab 3  Terjemah ??, ?:, ?-> dan isset
Bab 4  None dalam bandingan dan kiraan
Bab 5  Semak sekali, di sempadan
Bab 6  Satu None, satu maksud
Bab 7  Null di luar: JSON dan SQL
Bab 8  Anti-pattern
🔬 Di Bawah Tabir · 🧪 5 Ralat · ❓ Apa Jadi Kalau
🏗️ Makmal: Kad Ahli
```

---

# BAB 1: Satu Null, Banyak Maksud 💣

> "I call it my billion-dollar mistake. It was the invention of the null reference."
> — Tony Hoare, 2009, tentang null yang ditambahnya ke dalam ALGOL W pada 1965

`null` hanya berkata "tiada". Ia tidak berkata tiada **apa**:

| Lajur | `null` bermaksud | Jawapan yang betul |
|---|---|---|
| `kupon.tamat` | tidak pernah tamat | sentiasa sah |
| `ahli.umur` | kita tidak tahu | jangan kira dalam purata |
| `ahli.diskaun` | tidak ditetapkan | guna kadar kedai |
| `pesanan.dihantar_pada` | belum berlaku | masih menunggu |
| hasil `cari($id)` | tiada rekod itu | 404 |

Lima `null`, lima jawapan. Kod yang membacanya mesti sudah **tahu**, kerana nilainya tidak memberitahu.

## Tiga Reaksi PHP

Apabila null sampai ke tempat yang salah, PHP 8 ada tiga reaksi:

```php
<?php
$n = null;
echo "tambah: ", $n + 5, "\n";
echo "teks: Hai ", $n, "!\n";
echo "banding: ", var_export($n < "2026-12-22", true), "\n";
echo "strlen: ", strlen($n), "\n";
echo "medan: ", $n->nama, "\n";
try {
    $n->simpan();
} catch (Error $e) {
    echo get_class($e), ": ", $e->getMessage(), "\n";
}
```

```text
tambah: 5
teks: Hai !
banding: true
strlen: 
Deprecated: strlen(): Passing null to parameter #1 ($string) of type string is deprecated
0
medan: 
Warning: Attempt to read property "nama" on null

Error: Call to a member function simpan() on null
```

| Reaksi | Bila | Anda perasan? |
|---|---|---|
| **Senyap** | `+`, gabung teks, `<` | Tidak |
| **Amaran, kemudian teruskan** | `strlen($n)`, `$n->nama`, `foreach ($n as …)` | Jika anda membaca log |
| **Berhenti** | `$n->simpan()`, parameter `int $x`, `count($n)` | Ya |

"Call to a member function on null" ialah kes yang **baik**. Yang mahal ialah baris pertama jadual itu: programnya terus berjalan, dengan nombor yang salah. (`declare(strict_types=1)` menukar `strlen(null)` menjadi `TypeError`. Ia tidak menyentuh `+` atau `<`.)

---

# BAB 2: Jenis yang Bertanya 📦

PHP ada `?Kupon`, dan itu janji yang jujur. Tetapi tiada apa yang memaksa pemanggil membacanya sebelum program berjalan. Dalam Rust, `Option<Kupon>` dan `Kupon` ialah dua jenis yang berlainan, dan bezanya bekerja **dua arah**:

- `Option<T>`: mungkin tiada. Anda tidak boleh menggunakannya sebagai `T`.
- `T`: **pasti ada**. Anda tidak perlu menyemak, dan tidak boleh tersilap menyemak.

Arah kedua lebih berharga daripada yang kelihatan:

```rust
struct Ahli {
    nama: String,
}

fn cari(id: u32) -> Option<Ahli> {
    if id == 1 { Some(Ahli { nama: "Aina".to_string() }) } else { None }
}

// Tiga fungsi ini tidak pernah perlu bertanya "bagaimana jika tiada?"
fn salam(a: &Ahli) -> String {
    format!("Hai {}", a.nama)
}

fn huruf(a: &Ahli) -> usize {
    a.nama.len()
}

fn papar(a: &Ahli) {
    println!("{} ({} huruf)", salam(a), huruf(a));
}

fn main() {
    for id in [1, 9] {
        match cari(id) {
            Some(a) => papar(&a), // semak sekali di sini
            None => println!("ahli {id} tiada"),
        }
    }
}
```

```text
Hai Aina (4 huruf)
ahli 9 tiada
```

Satu semakan, dan tiga fungsi di bawahnya bersih.

## Apa yang `Option` Tidak Janjikan

Ia memaksa anda **bertanya**. Ia tidak memaksa anda menjawab dengan betul:

| Tulis | Compile? | Jawapan untuk `None` |
|---|---|---|
| `match` dengan kedua-dua cabang | ya | anda yang pilih |
| `x.unwrap()` | ya | panic |
| `x.unwrap_or(0)` | ya | sifar, walaupun sifar bukan jawapannya |
| `x < Some(y)` | ya | `true` |
| `if let Some(n) = x { … }` | ya | tidak buat apa-apa, senyap |

Kelima-lima compile. Hanya anda yang tahu mana yang betul.

Dan "tiada" boleh menyamar: `""`, `0`, `-1`, `"0000-00-00"` dan `"NULL"` ialah nilai yang sah bagi compiler. [Bab 5](#bab-5-semak-sekali-di-sempadan-) menangkapnya.

> Rust masih ada penuding null: `*const T`, untuk kod `unsafe` dan pustaka C. `&T` dan `Box<T>` tidak pernah null.

## 🧠 Brain Teaser #1

Apa yang dicetak?

```rust,compile_fail,E0277
fn cari(id: u32) -> Option<String> {
    if id == 1 { Some("Aina".to_string()) } else { None }
}

fn main() {
    let nama = cari(9);
    println!("Hai {nama}");
}
```

<details>
<summary>👀 Jawapan</summary>

Tiada apa. Ia tidak compile:

```text
error[E0277]: `Option<String>` doesn't implement `std::fmt::Display`
7 |     println!("Hai {nama}");
  |                   ^^^^^^ `Option<String>` cannot be formatted with the default formatter
  = note: in format strings you may be able to use `{:?}` (or `{:#?}` for pretty-print) instead
```

PHP mencetak `Hai `, dan Java mencetak `Hai null`. Pernah menerima e-mel "Hai null,"? Beginilah ia berlaku.

⚠️ `{:?}` memang compile, dan mencetak `Hai None`. Itu bug yang sama, dalam bahasa Rust. Untuk pengguna: `nama.as_deref().unwrap_or("pelanggan")`.
</details>

---

# BAB 3: Terjemah `??`, `?:`, `?->` dan `isset` 🔁

| PHP | Rust | Awas |
|---|---|---|
| `$x ?? 'lalai'` | `x.as_deref().unwrap_or("lalai")` | untuk `Option<String>`; untuk nombor, `x.unwrap_or(10)` |
| `$x ?? kira()` | `x.unwrap_or_else(kira)` | `unwrap_or(kira())` **sentiasa** memanggil `kira` |
| `$x ?: 10` | `x.filter(\|&n\| n != 0).unwrap_or(10)` | `?:` juga menggantikan 0, `""`, `"0"`, `false` dan `[]` |
| `$x ??= 5` | `x.get_or_insert(5)` | |
| `$a?->alamat?->bandar` | `a?.alamat.as_ref()?.bandar.as_deref()` | `?` keluar dari **fungsi** |
| `$x !== null && $x > 3` | `x.is_some_and(\|n\| n > 3)` | tiada → `false` |
| `$x === null \|\| $x > 3` | `x.is_none_or(\|n\| n > 3)` | tiada → `true` |
| `return null;` | `return None;` | |

## `??` atau `?:`?

```php
<?php
function diskaunA(?int $d): int { return $d ?? 10; }
function diskaunB(?int $d): int { return $d ?: 10; }
foreach ([15, 0, null] as $d) {
    echo var_export($d, true), ": ", diskaunA($d), " ", diskaunB($d), "\n";
}
```

```text
15: 15 15
0: 0 10
NULL: 10 10
```

Pengurus menetapkan diskaun **0** untuk satu produk. `?:` memberi 10. Dalam Rust, `Some(0)` dan `None` tidak pernah tertukar, melainkan anda sendiri yang meleburkannya:

```rust
fn kira() -> u32 {
    println!("(mengira…)");
    10
}

fn main() {
    for d in [Some(15), Some(0), None] {
        let a = d.unwrap_or(10); // ??
        let b = d.filter(|&n| n != 0).unwrap_or(10); // ?:
        println!("{d:?}: {a} {b}");
    }

    for d in [Some(15), None] {
        println!("{}", d.unwrap_or_else(kira)); // hanya dipanggil apabila tiada
    }

    let mut cache: Option<u32> = None; // ??=
    println!("{}", cache.get_or_insert_with(kira));
    println!("{}", cache.get_or_insert_with(kira)); // sudah ada: tidak mengira
}
```

```text
Some(15): 15 15
Some(0): 0 10
None: 10 10
15
(mengira…)
10
(mengira…)
10
10
```

## `?->`

Sebelum melihat rantainya, satu method kecil: `as_ref()` menukar `Option<T>` yang dipinjam kepada `Option<&T>`, supaya anda **melihat** isinya tanpa mengambilnya. `as_deref()` sama, dan memberi `&str` untuk `String`.

```rust
struct Alamat {
    bandar: Option<String>,
}

struct Ahli {
    nama: String,
    alamat: Option<Alamat>,
}

/// $a?->alamat?->bandar
fn bandar(a: Option<&Ahli>) -> Option<&str> {
    a?.alamat.as_ref()?.bandar.as_deref()
}

fn main() {
    let aina = Ahli {
        nama: "Aina".to_string(),
        alamat: Some(Alamat { bandar: Some("Kota Bharu".to_string()) }),
    };
    let badrul = Ahli { nama: "Badrul".to_string(), alamat: None };

    for a in [Some(&aina), Some(&badrul), None] {
        let nama = a.map_or("(tiada ahli)", |a| a.nama.as_str());
        println!("{nama}: {}", bandar(a).unwrap_or("tidak diketahui"));
    }

    // Tanpa fungsi berasingan
    let b = badrul.alamat.as_ref().and_then(|a| a.bandar.as_deref());
    println!("{b:?}");
}
```

```text
Aina: Kota Bharu
Badrul: tidak diketahui
(tiada ahli): tidak diketahui
None
```

**Bezanya penting.** `?->` menghentikan ungkapan itu sahaja, dan baris berikutnya berjalan. `?` keluar dari **seluruh fungsi**. Sebab itu rantai `?` elok diletakkan dalam fungsi kecil seperti `bandar`. Di tengah fungsi yang besar, guna `and_then`.

Dan ingat: rantai itu memberi satu `None` untuk **tiga** sebab: ahli tiada, alamat tiada, atau bandar tiada. Jika bezanya penting, rantai bukan jawapannya: [Bab 6](#bab-6-satu-none-satu-maksud-).

## `isset` lawan `array_key_exists`

`isset($a['had'])` memberi `false` dalam dua keadaan: kunci itu tiada, atau kunci itu ada dan nilainya null. Rust menunjukkan kedua-dua lapisan:

```rust
use std::collections::HashMap;

fn main() {
    // None: tiada had
    let had: HashMap<&str, Option<u32>> = HashMap::from([("percuma", Some(5)), ("premium", None)]);

    for pelan in ["percuma", "premium", "emas"] {
        match had.get(pelan) {
            Some(Some(n)) => println!("{pelan}: had {n}"),
            Some(None) => println!("{pelan}: tiada had"),
            None => println!("{pelan}: pelan tidak wujud"),
        }
    }
}
```

```text
percuma: had 5
premium: tiada had
emas: pelan tidak wujud
```

| PHP | Rust |
|---|---|
| `array_key_exists('emas', $had)` | `had.contains_key("emas")` |
| `isset($had['emas'])` | `had.get("emas").is_some_and(Option::is_some)` |
| `$had['emas'] ?? 0` | `had.get("emas").copied().flatten().unwrap_or(0)` |
| `empty($teks)` | tiada setara; `empty("0")` pun `true`. Putuskan sendiri apa yang "kosong" |

⚠️ Baris ketiga meleburkan "tiada had" dan "pelan tidak wujud" menjadi 0. Dalam PHP ia kelihatan tidak berbahaya. Di sini anda terpaksa menaip `flatten`.

---

# BAB 4: `None` dalam Bandingan dan Kiraan ⚖️

Di sinilah null masih menggigit dalam Rust, kerana semuanya compile.

```rust
fn main() {
    // 1. None lebih kecil daripada semua Some
    let harga = [Some(500), None, Some(320)];
    println!("paling murah: {:?}", harga.iter().min());
    println!("paling murah yang diketahui: {:?}", harga.iter().flatten().min());

    // 2. None sama dengan None
    let emel_a: Option<&str> = None;
    let emel_b: Option<&str> = None;
    println!("akaun yang sama? {}", emel_a == emel_b);

    // 3. Jumlah: dua soalan yang berlainan
    println!("jumlah: {:?}", harga.iter().copied().sum::<Option<i32>>());
    println!("jumlah yang diketahui: {}", harga.iter().flatten().sum::<i32>());

    // 4. Susun: None di depan
    let mut ikut = harga;
    ikut.sort();
    println!("{ikut:?}");
    ikut.sort_by_key(|h| (h.is_none(), *h)); // None di belakang
    println!("{ikut:?}");
}
```

```text
paling murah: Some(None)
paling murah yang diketahui: Some(320)
akaun yang sama? true
jumlah: None
jumlah yang diketahui: 820
[None, Some(320), Some(500)]
[Some(320), Some(500), None]
```

**Kenapa `None` paling kecil?** Bukan kerana ia bermaksud sifar. `Option` membandingkan **susunan varian**, dan `None` ditulis dahulu dalam definisinya. `None < Some(i32::MIN)` pun `true`. Peraturan PHP lain pula (`null < -1` benar, `null < 0` palsu), jadi jangan bergantung pada kedua-duanya.

**Kenapa `None == None` berbahaya?** Dua ahli tanpa e-mel **bukan** orang yang sama. SQL bersetuju: di sana `NULL = NULL` bukan benar. Semasa mencari pendua, buang yang tiada dahulu.

| Soalan anda | Tulis |
|---|---|
| sudah melepasi had? (tiada had: belum) | `had.is_some_and(\|h\| x > h)` |
| masih dalam had? (tiada had: ya) | `had.is_none_or(\|h\| x <= h)` |
| yang terkecil antara yang diketahui | `v.iter().flatten().min()` |
| ambil yang ada sahaja | `v.iter().filter_map(\|a\| a.umur)` |
| semua mesti ada, jika tidak `None` | `….sum::<Option<i32>>()`, `….collect::<Option<Vec<_>>>()` |
| kedua-duanya ada, dan sama | `a.is_some() && a == b` |

`is_some_and` dan `is_none_or` berbeza pada satu perkara: jawapan untuk `None`. Memilihnya **ialah** menjawab soalan itu. Kedai yang menjual kepada 18 tahun ke atas sahaja:

```rust
fn main() {
    for umur in [Some(20), Some(15), None] {
        let jual = umur.is_some_and(|u| u >= 18); // tidak tahu: jangan jual
        let minta_ic = umur.is_none_or(|u| u < 18); // tidak tahu: minta IC
        println!("{umur:?}: jual {jual}, minta IC {minta_ic}");
    }
}
```

```text
Some(20): jual true, minta IC false
Some(15): jual false, minta IC true
None: jual false, minta IC true
```

## 🧠 Brain Teaser #2

Tiga penilaian: 4 bintang, tidak diisi, 5 bintang. Dua cara mengira purata. Yang mana betul?

```rust
fn main() {
    let bintang = [Some(4), None, Some(5)];

    let a: i32 = bintang.iter().map(|b| b.unwrap_or(0)).sum::<i32>() / 3;

    let ada: Vec<i32> = bintang.iter().flatten().copied().collect();
    let b = f64::from(ada.iter().sum::<i32>()) / ada.len() as f64;

    println!("{a} {b}");
}
```

<details>
<summary>👀 Jawapan</summary>

`3 4.5`. Yang kedua. `unwrap_or(0)` menganggap orang yang tidak menjawab sebagai orang yang memberi **sifar bintang**.

Cara kedua pun ada lubang. Jika tiada seorang pun menjawab, `0.0 / 0.0` ialah `NaN`. Jawapan yang jujur ialah `None`.
</details>

---

# BAB 5: Semak Sekali, di Sempadan 🚪

Data dari luar (borang, fail, API) memang boleh tiada. Kesilapan biasa: membiarkan `Option` itu berjalan masuk ke seluruh program, dan setiap fungsi menyemak semula.

Tukar jenisnya di pintu:

```rust
/// Seperti yang dihantar: apa-apa boleh tiada.
struct Borang {
    nama: Option<String>,
    emel: Option<String>,
    nota: Option<String>,
}

/// Seperti yang kita perlukan: hanya nota yang boleh tiada.
struct Pendaftaran {
    nama: String,
    emel: String,
    nota: Option<String>,
}

/// "" dan "   " bukan jawapan.
fn berisi(teks: Option<String>) -> Option<String> {
    teks.map(|t| t.trim().to_string()).filter(|t| !t.is_empty())
}

fn wajib(medan: &str, teks: Option<String>) -> Result<String, String> {
    berisi(teks).ok_or_else(|| format!("{medan}: wajib diisi"))
}

fn sahkan(b: Borang) -> Result<Pendaftaran, String> {
    Ok(Pendaftaran {
        nama: wajib("nama", b.nama)?,
        emel: wajib("emel", b.emel)?,
        nota: berisi(b.nota),
    })
}

/// Tiada semakan di sini, dan tiada yang diperlukan.
fn surat(p: &Pendaftaran) -> String {
    let nota = p.nota.as_deref().unwrap_or("(tiada nota)");
    format!("Kepada {} <{}>: {nota}", p.nama, p.emel)
}

fn main() {
    let teks = |t: &str| Some(t.to_string());
    let semua = [
        Borang { nama: teks("Aina"), emel: teks("aina@example.com"), nota: teks("  ") },
        Borang { nama: teks("Badrul"), emel: teks(""), nota: None },
        Borang { nama: None, emel: None, nota: None },
    ];
    for b in semua {
        match sahkan(b) {
            Ok(p) => println!("{}", surat(&p)),
            Err(sebab) => println!("DITOLAK: {sebab}"),
        }
    }
}
```

```text
Kepada Aina <aina@example.com>: (tiada nota)
DITOLAK: emel: wajib diisi
DITOLAK: nama: wajib diisi
```

Dua penjaga, dua tugas. **Compiler** menjamin medan `emel` itu ada. **`sahkan`** menjamin ia berisi: `emel: String::new()` tetap compile. Jadi letakkan `Pendaftaran` dalam modul dengan medan yang private ([Modul](modules_project_structure.md)), dan `sahkan` menjadi satu-satunya jalan masuk.

**Tandanya anda perlukan ini:** satu struct dengan lapan medan, dan kelapan-lapannya `Option`. Tanya setiap satu: "bolehkah program ini berfungsi tanpanya?" Jika tidak, ia bukan `Option`; ia ialah semakan yang belum dibuat.

**Penyamar.** Fail lama dan pangkalan data lama menulis "tiada" dengan cara sendiri: `""`, `"-"`, `"NULL"`, `"N/A"`, `0`, `-1`, `"0000-00-00"`. Tukar semuanya kepada `None` di pintu yang sama, dalam **satu** fungsi. Tetapi berhati-hati dengan `0`: kadangkala ia memang sifar.

---

# BAB 6: Satu `None`, Satu Maksud 🏷️

Dalam Senario, komen `// None: tiada tarikh tamat` memikul seluruh maksudnya. Komen tidak disemak oleh compiler. Enum disemak:

```rust
enum Tamat {
    TiadaHad,
    BelumDitetapkan,
    Pada(&'static str),
}

fn status(t: &Tamat, hari_ini: &str) -> &'static str {
    match t {
        Tamat::TiadaHad => "sah",
        Tamat::BelumDitetapkan => "draf",
        Tamat::Pada(tarikh) if *tarikh < hari_ini => "tamat",
        Tamat::Pada(_) => "sah",
    }
}

fn main() {
    for (kod, t) in [
        ("SETIA5", Tamat::TiadaHad),
        ("BARU", Tamat::BelumDitetapkan),
        ("RAYA10", Tamat::Pada("2026-04-30")),
        ("TAHUNBARU", Tamat::Pada("2027-01-31")),
    ] {
        println!("{kod}: {}", status(&t, "2026-12-22"));
    }
}
```

```text
SETIA5: sah
BARU: draf
RAYA10: tamat
TAHUNBARU: sah
```

`k.tamat < Some(…)` tidak lagi boleh ditulis. Dan apabila ada maksud keempat, setiap `match` yang tertinggal menjadi ralat compile, selagi ia tiada cabang `_`.

| Keadaan | Jenis |
|---|---|
| ada atau tiada, dan maksudnya jelas | `Option<T>` |
| "tiada" ada dua maksud | `enum` dengan nama |
| tiada **kerana sesuatu** | `Result<T, E>` |
| mungkin tiada, **dan** carian boleh gagal | `Result<Option<T>, E>` |
| ya, tidak, belum dijawab | `enum`, atau `Option<bool>` jika ia lajur pangkalan data |

Baris keempat selalu diperlukan. `find($id)` yang memulangkan `null` apabila pelayan pangkalan data putus menukar "rosak" kepada "tiada", dan pengguna melihat 404:

```rust
#[derive(Debug)]
struct Putus;

fn cari(id: u32, bersambung: bool) -> Result<Option<&'static str>, Putus> {
    if !bersambung {
        return Err(Putus);
    }
    Ok(if id == 1 { Some("Aina") } else { None })
}

fn main() {
    for (id, bersambung) in [(1, true), (9, true), (1, false)] {
        match cari(id, bersambung) {
            Ok(Some(nama)) => println!("200 {nama}"),
            Ok(None) => println!("404 tiada ahli {id}"),
            Err(e) => println!("500 {e:?}"),
        }
    }
}
```

```text
200 Aina
404 tiada ahli 9
500 Putus
```

Itulah bentuk yang diberi oleh `fetch_optional` dalam sqlx: [CRUD](crud.md).

---

# BAB 7: Null di Luar: JSON dan SQL 🌐

Rust tiada null, tetapi jiran-jirannya ada.

## JSON: Tiada, atau `null`?

Pengguna mengemas kini profilnya. `{}` bermaksud "jangan ubah telefon saya". `{"telefon": null}` bermaksud "buang telefon saya". Dengan `Option<String>`, serde memberi `None` untuk kedua-duanya:

```rust
use serde::{Deserialize, Deserializer};

/// Hanya dipanggil apabila medan itu ADA, termasuk apabila nilainya null.
fn dihantar<'de, D, T>(d: D) -> Result<Option<T>, D::Error>
where
    D: Deserializer<'de>,
    T: Deserialize<'de>,
{
    T::deserialize(d).map(Some)
}

#[derive(Deserialize)]
struct Mudah {
    telefon: Option<String>,
}

#[derive(Deserialize)]
struct Teliti {
    #[serde(default, deserialize_with = "dihantar")]
    telefon: Option<Option<String>>,
}

fn main() -> Result<(), serde_json::Error> {
    for json in [r#"{}"#, r#"{"telefon":null}"#, r#"{"telefon":"012"}"#] {
        let m: Mudah = serde_json::from_str(json)?;
        let t: Teliti = serde_json::from_str(json)?;
        let buat = match &t.telefon {
            None => "jangan ubah".to_string(),
            Some(None) => "buang".to_string(),
            Some(Some(no)) => format!("tukar kepada {no}"),
        };
        println!("{json}: {:?} | {buat}", m.telefon);
    }
    Ok(())
}
```

```text
{}: None | jangan ubah
{"telefon":null}: None | buang
{"telefon":"012"}: Some("012") | tukar kepada 012
```

⚠️ `Option<Option<String>>` **sahaja** tidak cukup. Tanpa `deserialize_with`, `null` tetap menjadi `None` di lapisan luar.

Untuk medan yang wajib, tulis `String`. serde menolak `{}` dan juga `null`, dengan mesej yang berlainan. `#[serde(default)]` menerima `{}`, tetapi masih menolak `null`.

## SQL: `NULL` Bukan Nilai

Jadual `ahli`, tiga baris:

```text
id  emel              umur  penaja
1   aina@example.com  30    NULL
2   NULL              NULL  1
3   NULL              50    1
```

Soalan yang kelihatan mudah (dijalankan pada SQLite; peraturan ini datang daripada standard SQL):

| Pertanyaan | Hasil | Kenapa |
|---|---|---|
| `SELECT id … WHERE emel <> 'aina@example.com'` | *(kosong)* | `NULL <> 'x'` bukan benar, dan bukan palsu |
| `SELECT id … WHERE id NOT IN (SELECT penaja FROM ahli)` | *(kosong)* | satu `NULL` dalam senarai itu menghapuskan semuanya |
| `… NOT IN (SELECT penaja FROM ahli WHERE penaja IS NOT NULL)` | 2, 3 | |
| `SELECT COUNT(*), COUNT(emel), AVG(umur)` | 3, 1, 40 | `COUNT(lajur)` dan `AVG` melangkau `NULL` |

**Dari Rust:**

- `.bind(None::<String>)` dalam `WHERE emel = ?` menghantar `emel = NULL`, dan mendapat sifar baris. Tulis `IS NULL` dalam cabang yang berasingan. (MySQL juga ada `<=>`.)
- Lajur yang boleh `NULL` → `Option<T>`. Jangan bergantung pada ralat jika anda terlupa. Dengan sqlx 0.9.1 dan SQLite, `NULL` yang dibaca ke dalam `String` menjadi `""`, dan ke dalam `i64` menjadi `0`: senyap.
- Lajur yang tidak patut kosong → `NOT NULL` dalam jadual. Kemudian `String` dalam Rust memang benar.

---

# BAB 8: Anti-pattern ⛔

| Jangan | Kenapa | Ganti |
|---|---|---|
| `if x.is_some() { x.unwrap() }` | dua langkah yang boleh terpisah semasa kod diubah | `if let Some(n) = x` |
| `x.unwrap()` pada data dari luar | `null` yang bertukar nama menjadi panic | `match`, `?`, `let … else` |
| `x.unwrap_or(0)` supaya ia compile | "tidak tahu" menjadi sifar yang sah | tanya: apa jawapannya apabila tiada? |
| `x < Some(y)` | `None` sentiasa lebih kecil | `is_some_and` / `is_none_or` |
| `None` untuk "gagal" | sebabnya hilang | `Result` |
| semua medan `Option` | semakan ditangguhkan ke mana-mana | tukar jenis di sempadan |
| `Some("")` | dua cara menulis "tiada" | `.filter(\|t\| !t.is_empty())` di pintu |
| `fn f(x: &Option<String>)` | memaksa pemanggil memiliki `Option<String>` | `fn f(x: Option<&str>)` |
| `x.clone().unwrap_or_default()` untuk membaca | salinan yang tidak perlu | `x.as_deref().unwrap_or("")` |

`cargo clippy` menangkap baris pertama. Ia tidak menangkap `unwrap_or(0)` atau `x < Some(y)`: kedua-duanya kod yang sah, cuma jawapannya mungkin salah.

Bila `unwrap` dan `expect` memang wajar: [unwrap vs ?](unwrap_vs_question_mark.md).

---

# 🔬 Di Bawah Tabir

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | `Option<T>` ialah enum biasa: `None` dahulu, `Some(T)` kedua. Susunan itulah yang menjadikan `None` paling kecil |
| **Masa compile** | Compiler menolak `Option<T>` di tempat `T`. Tiada penukaran automatik, jadi tiada tempat untuk terlupa |
| **Dalam ingatan** | `None` bagi `Option<&T>` ialah penuding sifar. Tepat null yang sama seperti dalam C, tetapi dengan jenis yang berlainan |
| **Masa runtime** | `match` pada `Option<&u32>` menjadi satu ujian dengan sifar dan satu lompatan |

Kod mesin untuk `match x { Some(v) => *v, None => 0 }`, x86-64, `-O`:

```text
testq   %rcx, %rcx      ; adakah penuding ini sifar?
je      .LBB0_1         ; ya: None
movl    (%rcx), %eax    ; tidak: baca nilainya
retq
.LBB0_1:
xorl    %eax, %eax      ; 0
retq
```

Semakan yang sama seperti yang pengaturcara C yang teliti akan tulis. Bezanya, di sini ia tidak boleh tertinggal. Saiz `Option` untuk jenis lain: [Option & Result](option_result.md#-di-bawah-tabir).

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: menaip `null`

```rust,compile_fail,E0425
fn main() {
    let emel: Option<String> = null;
    println!("{emel:?}");
}
```

```text
error[E0425]: cannot find value `null` in this scope
2 |     let emel: Option<String> = null;
  |                                ^^^^ not found in this scope
help: consider importing this function
1 + use std::ptr::null;
```

**Kenapa:** Rust tiada `null`. **Betulkan:** `None`.

⚠️ Jangan ikut cadangan itu. `std::ptr::null` ialah penuding mentah untuk kod C.

## Ralat 2: lalai yang lain jenisnya

```rust,compile_fail,E0308
fn main() {
    let bandar: Option<String> = None;
    let papar = bandar.unwrap_or("tiada");
    println!("{papar}");
}
```

```text
error[E0308]: mismatched types
3 |     let papar = bandar.unwrap_or("tiada");
  |                        --------- ^^^^^^^ expected `String`, found `&str`
help: try using a conversion method
3 |     let papar = bandar.unwrap_or("tiada".to_string());
  |                                         ++++++++++++
```

**Kenapa:** terjemahan `??` yang paling biasa, dan `"tiada"` bukan `String`. **Betulkan:** `bandar.as_deref().unwrap_or("tiada")`. Cadangan compiler juga betul, tetapi ia membina `String` baru hanya untuk dipaparkan.

## Ralat 3: `?->` yang mengambil isinya

```rust,compile_fail,E0507
struct Alamat {
    bandar: Option<String>,
}

struct Ahli {
    alamat: Option<Alamat>,
}

fn bandar(a: &Ahli) -> Option<&str> {
    a.alamat?.bandar.as_deref()
}

fn main() {
    let a = Ahli { alamat: None };
    println!("{:?}", bandar(&a));
}
```

```text
error[E0507]: cannot move out of `a.alamat` which is behind a shared reference
10 |     a.alamat?.bandar.as_deref()
   |     ^^^^^^^^-
   |     `a.alamat` moved due to the question mark operator
```

(Compiler juga memberi `E0515` untuk baris yang sama.)

**Kenapa:** `?` mengeluarkan isi `Option`, dan `a` hanya dipinjam. **Betulkan:** `a.alamat.as_ref()?.bandar.as_deref()`. Satu `as_ref()` bagi setiap `Option` yang bukan yang terakhir. Tidak perlu `#[derive(Clone)]` seperti yang dicadangkan.

## Ralat 4: medan yang "boleh ditinggalkan"

```rust,compile_fail,E0063
struct Ahli {
    nama: String,
    emel: Option<String>,
}

fn main() {
    let a = Ahli { nama: "Aina".to_string() };
    println!("{} {:?}", a.nama, a.emel);
}
```

```text
error[E0063]: missing field `emel` in initializer of `Ahli`
7 |     let a = Ahli { nama: "Aina".to_string() };
  |             ^^^^ missing `emel`
```

**Kenapa:** `Option` bermaksud nilainya boleh tiada. Medannya tetap mesti ditulis. **Betulkan:** `emel: None`. Untuk struct yang banyak medan pilihan, `#[derive(Default)]` dan `..Default::default()`: [Derive](derive_guide.md).

## Ralat 5: `None` daripada apa?

```rust,compile_fail,E0282
fn main() {
    let terbaik = None;
    println!("{:?}", terbaik);
}
```

```text
error[E0282]: type annotations needed for `Option<_>`
2 |     let terbaik = None;
  |         ^^^^^^^   ---- type must be known at this point
help: consider giving `terbaik` an explicit type, where the type for type parameter `T` is specified
2 |     let terbaik: Option<T> = None;
  |                +++++++++++
```

**Kenapa:** null PHP tiada jenis. `None` ada: ia "tiada `u32`" atau "tiada `String`". **Betulkan:** `let terbaik: Option<u32> = None;`. Ganti `T` dalam cadangan itu dengan jenis anda.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`if umur > 18`, dengan `umur: Option<u32>`? | `E0308`, dan cadangan `Some(18)`. Dengan `<`, cadangan itu ialah bug Senario. Guna `is_some_and`. |
| …saya ikut cadangan `.as_ref().unwrap_or_default()` untuk `Option<String>`? | Tidak compile: `&String` tiada `Default`. Guna `as_deref().unwrap_or_default()`, yang memberi `""`. |
| …`Some("")`? | Ia **ada**. Teks kosong bukan `None`, melainkan anda menukarnya. |
| …saya mahu mengosongkan medan? | `a.emel = None;`. Untuk mengambil nilai lamanya sekali: `a.emel.take()`. |
| …dua `Option` sama-sama `None` dan saya guna `==`? | `true`. Fikirkan sama ada itu yang anda maksudkan. |
| …fungsi PHP memulangkan `false`, bukan `null`? | `strpos` dan `strtotime` begitu. Dalam Rust, `Option` atau `Result`. `date('Y-m-d', strtotime('salah'))` memberi 1970-01-01. |

---

# 🏗️ Makmal: Kad Ahli

Satu kelab memindahkan ahlinya daripada fail lama. Kerani yang lama menulis "tiada" dengan tiga cara. Pengaturcara yang baru sudah menggunakan `Option` di semua tempat yang betul, kodnya compile, dan clippy senyap.

Salmah, 70, ahli seumur hidup, baru sahaja ditolak di pintu.

## Kod Permulaan

`cargo new ahli`, kemudian ganti `src/main.rs`:

```rust
type Tarikh = u32; // 20270331 = 31 Mac 2027

#[derive(Debug)]
struct Ahli {
    id: u32,
    nama: String,
    telefon: Option<String>, // None: tidak diberi
    umur: Option<u32>,       // None: tidak diberitahu
    tamat: Option<Tarikh>,   // None: ahli seumur hidup
    diskaun: Option<u32>,    // None: ikut kadar kelab. Some(0): tiada diskaun
    penaja: Option<u32>,     // None: mendaftar sendiri
}

const DISKAUN_KELAB: u32 = 10;

/// Satu lajur daripada fail lama. Kosong, "-" dan "NULL" semuanya bermaksud tiada.
fn teks(mentah: &str) -> Option<String> {
    if mentah.is_empty() {
        None
    } else {
        Some(mentah.trim().to_string())
    }
}

/// Tiada → Ok(None). Ada tetapi rosak → Err.
fn nombor(mentah: &str) -> Result<Option<u32>, String> {
    match teks(mentah) {
        None => Ok(None),
        Some(t) => match t.parse() {
            Ok(n) => Ok(Some(n)),
            Err(_) => Err(format!("{t:?} bukan nombor")),
        },
    }
}

/// id;nama;telefon;umur;tamat;diskaun;penaja
fn baca(baris: &str) -> Result<Ahli, String> {
    let lajur: Vec<&str> = baris.split(';').collect();
    let [id, nama, telefon, umur, tamat, diskaun, penaja] = lajur[..] else {
        return Err(format!("{} lajur, sepatutnya 7", lajur.len()));
    };
    Ok(Ahli {
        id: nombor(id)?.ok_or("id: tiada")?,
        nama: teks(nama).ok_or("nama: tiada")?,
        telefon: teks(telefon),
        umur: nombor(umur)?,
        tamat: nombor(tamat)?,
        diskaun: nombor(diskaun)?,
        penaja: nombor(penaja)?,
    })
}

/// Hari terakhir masih sah. Ahli seumur hidup tidak pernah tamat.
fn sudah_tamat(ahli: &Ahli, hari_ini: Tarikh) -> bool {
    ahli.tamat.unwrap_or(0) < hari_ini
}

/// Diskaun ahli dalam peratus. Yang tidak ditetapkan ikut kadar kelab.
fn diskaun(ahli: &Ahli) -> u32 {
    match ahli.diskaun.unwrap_or(0) {
        0 => DISKAUN_KELAB,
        d => d,
    }
}

/// Purata umur (bulat ke bawah) bagi yang memberitahu umurnya. None jika tiada seorang pun.
fn purata_umur(semua: &[Ahli]) -> Option<u32> {
    if semua.is_empty() {
        return None;
    }
    let jumlah: u32 = semua.iter().map(|a| a.umur.unwrap_or(0)).sum();
    Some(jumlah / semua.len() as u32)
}

/// Ok(None): mendaftar sendiri. Err(id): rekod penajanya tiada dalam senarai.
fn penaja<'a>(semua: &'a [Ahli], ahli: &Ahli) -> Result<Option<&'a Ahli>, u32> {
    let Some(id) = ahli.penaja else {
        return Ok(None);
    };
    Ok(semua.iter().find(|a| a.id == id))
}

fn main() {
    let fail = [
        "1;Aina;012-3456789;34;20270331;15;",
        "2;Badrul;-;;20260131;;1",
        "3;Salmah;019-1112222;70;;;",
        "4;Raj;;NULL;20270630;0;1",
        "5;Mei;013-9998888;28;20261222;;8",
    ];
    let mut semua = Vec::new();
    for baris in fail {
        match baca(baris) {
            Ok(a) => semua.push(a),
            Err(sebab) => println!("DITOLAK, {sebab}: {baris}"),
        }
    }
    for a in &semua {
        let status = if sudah_tamat(a, 20261222) { "TAMAT" } else { "sah" };
        let telefon = a.telefon.as_deref().unwrap_or("(tiada)");
        let oleh = match penaja(&semua, a) {
            Ok(Some(p)) => format!("ditaja {}", p.nama),
            Ok(None) => "daftar sendiri".to_string(),
            Err(id) => format!("PENAJA #{id} HILANG"),
        };
        println!("{}: {status}, {}%, tel {telefon}, {oleh}", a.nama, diskaun(a));
    }
    match purata_umur(&semua) {
        Some(u) => println!("Purata umur: {u}"),
        None => println!("Purata umur: tidak diketahui"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn semua(fail: &[&str]) -> Vec<Ahli> {
        fail.iter().map(|b| baca(b).unwrap()).collect()
    }

    #[test]
    fn ahli_biasa() {
        let v = semua(&["1;Aina;012;34;20270331;15;", "2;Raj;013;20;20260131;5;1"]);
        assert_eq!(v[0].telefon.as_deref(), Some("012"));
        assert!(!sudah_tamat(&v[0], 20270331)); // hari terakhir
        assert!(sudah_tamat(&v[0], 20270401));
        assert_eq!(diskaun(&v[0]), 15);
        assert_eq!(purata_umur(&v), Some(27));
        assert_eq!(penaja(&v, &v[1]).unwrap().unwrap().nama, "Aina");
    }

    #[test]
    fn rosak_bukan_tiada() {
        assert!(baca("1;Aina;;tiga puluh;;;").is_err());
        assert!(baca(";Aina;;;;;").is_err());
        assert!(baca("1;Aina").is_err());
    }

    #[test]
    fn mendaftar_sendiri() {
        let v = semua(&["1;Aina;;;;;"]);
        assert!(penaja(&v, &v[0]).unwrap().is_none());
    }

    #[test]
    fn tiada_ada_banyak_ejaan() {
        for t in ["", "  ", "-", "NULL", " - "] {
            assert_eq!(teks(t), None, "{t:?}");
        }
        assert_eq!(teks(" 0 ").as_deref(), Some("0"));
    }

    #[test]
    fn seumur_hidup_tidak_tamat() {
        let v = semua(&["3;Salmah;;;;;"]);
        assert!(!sudah_tamat(&v[0], 20991231));
    }

    #[test]
    fn sifar_bukan_tiada() {
        let v = semua(&["1;Aina;;;;;", "4;Raj;;;;0;"]);
        assert_eq!(diskaun(&v[0]), 10);
        assert_eq!(diskaun(&v[1]), 0);
    }

    #[test]
    fn purata_yang_diketahui_sahaja() {
        let v = semua(&["1;Aina;;30;;;", "2;Badrul;;;;;", "3;Salmah;;50;;;"]);
        assert_eq!(purata_umur(&v), Some(40));
        assert_eq!(purata_umur(&v[1..2]), None);
    }

    #[test]
    fn penaja_yang_hilang() {
        let v = semua(&["5;Mei;;;;;8"]);
        assert_eq!(penaja(&v, &v[0]).err(), Some(8));
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal. `cargo run`:

```text
DITOLAK, "NULL" bukan nombor: 4;Raj;;NULL;20270630;0;1
Aina: sah, 15%, tel 012-3456789, daftar sendiri
Badrul: TAMAT, 10%, tel -, ditaja Aina
Salmah: TAMAT, 10%, tel 019-1112222, daftar sendiri
Mei: sah, 10%, tel 013-9998888, daftar sendiri
Purata umur: 33
```

Raj tiada langsung. Badrul boleh dihubungi di `-`. Penaja Mei ialah ahli #8, yang rekodnya hilang, tetapi skrin berkata Mei mendaftar sendiri. Purata umur 33, kerana Badrul dikira berumur 0. Dan ada satu lagi bug yang anda belum nampak, kerana ia bersembunyi di belakang bug Raj.

## Tugasan

Jenis parameter dan hasil tidak berubah. Setiap medan `Ahli` ada komen: ia memberitahu maksud `None` di situ.

1. **`teks`**: ketiga-tiga ejaan "tiada" menjadi `None`, dengan atau tanpa ruang di tepi.
2. **`sudah_tamat`**: apa jawapannya untuk ahli seumur hidup?
3. **`diskaun`**: "tidak ditetapkan" dan "sifar" ialah dua perkara.
4. **`purata_umur`**: yang tidak memberitahu umurnya bukan berumur 0. Dan jika tiada seorang pun memberitahu?
5. **`penaja`**: tiga hasil: ada, tiada penaja, atau rekod yang hilang.

**Output yang dijangka:**

```text
Aina: sah, 15%, tel 012-3456789, daftar sendiri
Badrul: TAMAT, 10%, tel (tiada), ditaja Aina
Salmah: sah, 10%, tel 019-1112222, daftar sendiri
Raj: sah, 0%, tel (tiada), ditaja Aina
Mei: sah, 10%, tel 013-9998888, PENAJA #8 HILANG
Purata umur: 44
```

<details>
<summary>💡 Petunjuk 1 — teks</summary>

`trim()` **dahulu**, kemudian `match` pada hasilnya: `"" | "-" | "NULL" => None`.
</details>

<details>
<summary>💡 Petunjuk 2 — sudah_tamat</summary>

Jawapan untuk `None` ialah `false`. Method mana yang memberi `false`? Lihat jadual dalam [Bab 4](#bab-4-none-dalam-bandingan-dan-kiraan-).
</details>

<details>
<summary>💡 Petunjuk 3 — diskaun</summary>

Ini `??`, bukan `?:`. Satu baris.
</details>

<details>
<summary>💡 Petunjuk 4 — purata_umur</summary>

`filter_map(|a| a.umur)` ke dalam `Vec`. Pembahaginya ialah panjang `Vec` itu, bukan `semua.len()`. Semak kosong **selepas** menapis.
</details>

<details>
<summary>💡 Petunjuk 5 — penaja</summary>

`find` memberi `Option`. Apabila `id` ada tetapi `find` memberi `None`, itu bukan "tiada penaja". Itu `Err(id)`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Yang lain tidak berubah.

```rust,ignore
/// Satu lajur daripada fail lama. Kosong, "-" dan "NULL" semuanya bermaksud tiada.
fn teks(mentah: &str) -> Option<String> {
    match mentah.trim() {
        "" | "-" | "NULL" => None,
        t => Some(t.to_string()),
    }
}

/// Hari terakhir masih sah. Ahli seumur hidup tidak pernah tamat.
fn sudah_tamat(ahli: &Ahli, hari_ini: Tarikh) -> bool {
    ahli.tamat.is_some_and(|t| t < hari_ini)
}

/// Diskaun ahli dalam peratus. Yang tidak ditetapkan ikut kadar kelab.
fn diskaun(ahli: &Ahli) -> u32 {
    ahli.diskaun.unwrap_or(DISKAUN_KELAB)
}

/// Purata umur (bulat ke bawah) bagi yang memberitahu umurnya. None jika tiada seorang pun.
fn purata_umur(semua: &[Ahli]) -> Option<u32> {
    let umur: Vec<u32> = semua.iter().filter_map(|a| a.umur).collect();
    if umur.is_empty() {
        return None;
    }
    Some(umur.iter().sum::<u32>() / umur.len() as u32)
}

/// Ok(None): mendaftar sendiri. Err(id): rekod penajanya tiada dalam senarai.
fn penaja<'a>(semua: &'a [Ahli], ahli: &Ahli) -> Result<Option<&'a Ahli>, u32> {
    let Some(id) = ahli.penaja else {
        return Ok(None);
    };
    match semua.iter().find(|a| a.id == id) {
        Some(p) => Ok(Some(p)),
        None => Err(id),
    }
}
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **Tiada satu pun bug itu "terlupa null".** Kod permulaan sudah menjawab soalan `None` di mana-mana. Jawapannya yang salah. `Option` membawa anda ke soalan; komen pada medan itu yang memberi jawapannya.
- **`unwrap_or(0)` muncul tiga kali** dalam kod permulaan, dengan tiga maksud yang salah: tarikh paling lama, diskaun sifar, umur sifar. Apabila anda menaipnya, sebut kuat-kuat: "jika tiada, ia sifar". Benarkah?
- **`teks` memegang konvensyen fail ini, bukan peraturan dunia.** Kami menggunakannya untuk semua lajur, termasuk nama, supaya makmal ini pendek. Akibatnya, seorang ahli yang namanya memang `NULL` akan ditolak. Dalam sistem sebenar, beri lajur nama peraturannya sendiri.
- **`nombor` memisahkan tiada daripada rosak.** `""` ialah `Ok(None)`, dan `"tiga puluh"` ialah `Err`. Meleburkan kedua-duanya dengan `.ok()` akan menyembunyikan salah taip.
- **`penaja` boleh ditulis dalam satu baris:** `semua.iter().find(|a| a.id == id).map(Some).ok_or(id)`. Hasilnya sama. Pilih yang rakan anda boleh baca.
</details>

## 🏆 Cabaran

1. Tukar `tamat` kepada `enum Tamat { SeumurHidup, Pada(Tarikh) }`. Buang komennya. Berapa tempat yang compiler suruh anda ubah? Adakah salah satunya tempat yang anda sudah lupa?
2. Kemas kini profil: `enum Ubah<T> { Kekal, Buang, Tetapkan(T) }`, dan fungsi `guna(lama: Option<T>, ubah: Ubah<T>) -> Option<T>`. Kemudian bacanya daripada JSON dengan `Option<Option<T>>` dari [Bab 7](#bab-7-null-di-luar-json-dan-sql-).
3. `rantaian(semua, ahli) -> Vec<&str>`: penaja, penaja kepada penaja, dan seterusnya. Apa berlaku jika dua ahli menaja satu sama lain?
4. Ambil satu jadual MySQL anda. Untuk setiap lajur yang membenarkan `NULL`, tulis satu ayat: "NULL bermaksud ___". Lajur mana yang memerlukan dua ayat?
5. Cari `?:` dan `empty(` dalam projek PHP anda. Untuk setiap satu: apa berlaku apabila nilainya 0?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

**Dua** tempat: `sudah_tamat` (E0599, `is_some_and` tidak wujud pada `Tamat`) dan `baca` (E0308).

```rust,ignore
#[derive(Debug)]
enum Tamat {
    SeumurHidup,
    Pada(Tarikh),
}
```

```rust,ignore
        // dalam baca
        tamat: nombor(tamat)?.map_or(Tamat::SeumurHidup, Tamat::Pada),
```

```rust,ignore
fn sudah_tamat(ahli: &Ahli, hari_ini: Tarikh) -> bool {
    match ahli.tamat {
        Tamat::SeumurHidup => false,
        Tamat::Pada(t) => t < hari_ini,
    }
}
```

`sudah_tamat` mudah diingat. Yang mudah dilupakan ialah `baca`. Di situlah lajur kosong menjadi "seumur hidup", dan dengan `Option` keputusan itu tidak pernah ditulis dalam kod. Sekarang ia kelihatan, dan boleh dipersoalkan: kosong itu benar-benar seumur hidup, atau kerani terlupa mengisinya?

</details>

<details><summary>Jawapan 2</summary>

`dihantar` ialah fungsi dari [Bab 7](#json-tiada-atau-null).

```rust
# use serde::{Deserialize, Deserializer};
# fn dihantar<'de, D: Deserializer<'de>, T: Deserialize<'de>>(d: D) -> Result<Option<T>, D::Error> {
#     T::deserialize(d).map(Some)
# }
enum Ubah<T> {
    Kekal,
    Buang,
    Tetapkan(T),
}

impl<T> From<Option<Option<T>>> for Ubah<T> {
    fn from(medan: Option<Option<T>>) -> Self {
        match medan {
            None => Ubah::Kekal,
            Some(None) => Ubah::Buang,
            Some(Some(x)) => Ubah::Tetapkan(x),
        }
    }
}

fn guna<T>(lama: Option<T>, ubah: Ubah<T>) -> Option<T> {
    match ubah {
        Ubah::Kekal => lama,
        Ubah::Buang => None,
        Ubah::Tetapkan(baru) => Some(baru),
    }
}

#[derive(Deserialize)]
struct Borang {
    #[serde(default, deserialize_with = "dihantar")]
    telefon: Option<Option<String>>,
}

fn main() -> Result<(), serde_json::Error> {
    for (json, jangka) in [
        (r#"{}"#, Some("012")),
        (r#"{"telefon":null}"#, None),
        (r#"{"telefon":"019"}"#, Some("019")),
    ] {
        let borang: Borang = serde_json::from_str(json)?;
        let baru = guna(Some("012".to_string()), borang.telefon.into());
        assert_eq!(baru.as_deref(), jangka, "{json}");
    }
    Ok(())
}
```

`Option<Option<T>>` tinggal di sempadan sahaja. Selepas `.into()`, tiada siapa perlu mengingat `None` yang mana bermaksud apa.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
use std::collections::HashSet;

/// Berhenti pada ahli yang mendaftar sendiri, rekod yang hilang, atau ahli yang sudah dilawati.
fn rantaian<'a>(semua: &'a [Ahli], ahli: &Ahli) -> Vec<&'a str> {
    let mut dilawati = HashSet::from([ahli.id]);
    let mut nama = Vec::new();
    let mut semasa = penaja(semua, ahli);
    while let Ok(Some(p)) = semasa {
        if !dilawati.insert(p.id) {
            break; // pusingan
        }
        nama.push(p.nama.as_str());
        semasa = penaja(semua, p);
    }
    nama
}
```

```rust,ignore
    #[test]
    fn rantaian_berhenti() {
        let v = semua(&["1;Aina;;;;;2", "2;Badrul;;;;;1", "3;Mei;;;;;1", "4;Raj;;;;;9"]);
        assert_eq!(rantaian(&v, &v[0]), ["Badrul"]); // Aina dan Badrul menaja satu sama lain
        assert_eq!(rantaian(&v, &v[2]), ["Aina", "Badrul"]); // masuk ke dalam pusingan orang lain
        assert!(rantaian(&v, &v[3]).is_empty()); // penaja 9 tiada
    }
```

Tanpa `dilawati`, dua ahli yang menaja satu sama lain membuat gelung itu berjalan sehingga memori habis. Membandingkan dengan ahli **pertama** sahaja tidak cukup: rantaian Mei tidak pernah kembali kepada Mei. Simpan `id`, bukan nama, kerana dua orang boleh mempunyai nama yang sama.

`Vec` itu tidak memberitahu **kenapa** ia berhenti. Jika "rekod hilang" penting kepada pemanggil, pulangkan `Result<Vec<&str>, u32>`.

</details>

<details><summary>Jawapan 4</summary>

Jawapannya bergantung pada jadual anda. Mulakan dengan senarai lajurnya:

```sql
SELECT column_name, column_type
FROM information_schema.columns
WHERE table_schema = DATABASE() AND table_name = 'ahli' AND is_nullable = 'YES';
```

Tulis ayat itu daripada kod yang **membaca** lajur itu, bukan daripada namanya. Contoh:

| Lajur | NULL bermaksud | Tindakan |
|---|---|---|
| `dibatalkan_pada` | belum dibatalkan | biarkan; satu maksud |
| `telefon` | tidak diberi | biarkan; `Option<String>` |
| `gred` | belum dinilai, **atau** tidak layak dinilai | dua ayat: lajur `status`, dan enum dalam Rust |
| `nama` | (tiada ayat) | `NOT NULL` |

Petanda dua ayat: ada kod yang menyemak lajur **lain** untuk memahami `NULL` ini, atau dua orang dalam pasukan memberi jawapan yang berlainan. Petanda `NOT NULL`: anda tidak dapat menulis ayatnya, dan `SELECT COUNT(*) - COUNT(nama) FROM ahli` memberi 0.

</details>

<details><summary>Jawapan 5</summary>

```bash
grep -rnE '[^(]\?:|\bempty\(' --include='*.php' src/
```

`[^(]` mengelakkan `(?:` dalam regex. Kemudian tanya: bolehkah nilai ini 0, dan adakah 0 jawapan yang sah?

| Kod | Apabila 0 | Keputusan |
|---|---|---|
| `$diskaun ?: 10` | 0 menjadi 10 | bug: guna `??` |
| `empty($kuantiti)` → "wajib diisi" | 0 dianggap kosong | bug, jika 0 sah: `$kuantiti === null \|\| $kuantiti === ''` |
| `$halaman ?: 1` | 0 menjadi 1 | memang dikehendaki: tiada halaman 0 |
| `empty($senarai)` | tidak berlaku; ia array | selamat |

Ingat juga bahawa data borang ialah teks. `"0"` dianggap palsu, sama seperti 0, tetapi `"0.0"` dianggap benar. Jadi `"0.0" ?: 10` kekal `"0.0"`, sedangkan `"0" ?: 10` menjadi 10.

Tukar kepada `??` hanya jika nilainya benar-benar `null` apabila tiada. Medan borang yang dibiarkan kosong ialah `""`, dan `??` akan menerimanya.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `had: Option<u32>`, dan `None` bermaksud tiada had. Bolehkah pengguna memuat naik fail bersaiz `s`?

- A) `Some(s) <= had`  B) `had.is_some_and(|h| s <= h)`  C) `had.is_none_or(|h| s <= h)`  D) `s <= had.unwrap_or(0)`

<details><summary>Jawapan</summary>

**C.** Tiada had → boleh. A, B dan D compile, dan ketiga-tiganya menolak fail pengguna yang **tiada had**.
</details>

**2. Ramal output.**

```rust
fn main() {
    let markah = [Some(0), None, Some(80)];
    println!("{:?}", markah.iter().max());
    println!("{:?}", markah.iter().min());
    println!("{}", markah.iter().flatten().count());
}
```

<details><summary>Jawapan</summary>

`Some(Some(80))`, `Some(None)`, `2`. `Some(0)` ialah markah yang sah, jadi ia dikira. `None` paling kecil.
</details>

**3. Cari bug.** Skrip ini mencari akaun pendua: `if a.telefon == b.telefon { gabung(a, b); }`.

<details><summary>Jawapan</summary>

Semua akaun tanpa telefon "sama", dan akan digabungkan menjadi satu. `a.telefon.is_some() && a.telefon == b.telefon`.
</details>

**4. Betulkan.** `fn cari(id: u32) -> Option<Ahli>` membaca pangkalan data. Semalam pelayannya putus selama sepuluh minit, dan beribu-ribu pelanggan melihat "akaun tidak wujud".

<details><summary>Jawapan</summary>

`None` membawa dua maksud: tiada rekod, dan tidak dapat bertanya. `Result<Option<Ahli>, Ralat>`. `Ok(None)` → 404, `Err` → 500 atau cuba semula.
</details>

**5. Terangkan.** "Rust tiada null, jadi tiada bug null." Betul?

<details><summary>Jawapan</summary>

Separuh. Dalam Rust yang selamat, `T` tidak pernah null, jadi tiada "member function on null". Tetapi anda masih boleh menjawab `None` dengan salah: `unwrap_or(0)`, `x < Some(y)`, `if let` tanpa `else`. Semuanya compile. Dan pustaka di sempadan boleh menukar "tiada" kepada `""` sebelum anda sempat bertanya: [Bab 7](#bab-7-null-di-luar-json-dan-sql-).
</details>

**6. Senario.** Borang mempunyai `berat_kg: Option<f64>`. Fail lama menggunakan `0` untuk "belum ditimbang". Di mana anda menukarnya, dan bagaimana?

<details><summary>Jawapan</summary>

Di sempadan, semasa membaca fail: `berat.filter(|&b| b > 0.0)`. Di situ sahaja, supaya selebihnya tidak perlu tahu tentang konvensyen itu. Ini selamat **di sini**, kerana tiada benda yang beratnya sifar. Untuk diskaun atau markah, ia bug.
</details>

---

# 📌 Intipati

- `null` berkata "tiada", dan tidak berkata tiada apa. Setiap `None` patut ada satu maksud yang anda boleh sebut.
- `Option` memaksa anda bertanya. Ia tidak memaksa anda menjawab dengan betul.
- `??` ialah `unwrap_or` (atau `unwrap_or_else` jika lalainya perlu dikira). `?:` juga menelan 0 dan `""`. `?` keluar dari fungsi, bukan dari ungkapan.
- `None < Some(…)` sentiasa benar, dan `None == None`. Guna `is_some_and` atau `is_none_or`.
- Tukar jenis di sempadan: `Option` di luar, `T` di dalam.
- Dua maksud → `enum`. Ada sebab → `Result`. Tiada **atau** gagal → `Result<Option<T>, E>`.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Option & Result](option_result.md) | **Seterusnya:** semua method, `?`, dan `Result` |
| [Berfikir dalam Rust](thinking_in_rust_from_php.md) | Tabiat PHP yang lain. Makmalnya juga ada "tiada" lawan `"0"` |
| [unwrap vs ?](unwrap_vs_question_mark.md) | Bila `unwrap` wajar |
| [Struct & Enum](struct_enum.md) | Enum bernama untuk ganti `None` |
| [Serde](serde.md) | `default`, `skip_serializing_if`, `deserialize_with` |

---

# 📋 Rujukan Pantas: Null → Rust

| Mahu | Tulis |
|---|---|
| lalai, `Option<String>` | `x.as_deref().unwrap_or("tiada")` |
| lalai yang perlu dikira | `x.unwrap_or_else(kira)` |
| isi jika tiada | `x.get_or_insert_with(kira)` |
| rantai pada yang dipinjam | `a.alamat.as_ref()?.bandar.as_deref()` |
| rantai tanpa keluar fungsi | `a.alamat.as_ref().and_then(\|x\| x.bandar.as_deref())` |
| syarat, tiada → `false` | `x.is_some_and(\|n\| n > 3)` |
| syarat, tiada → `true` | `x.is_none_or(\|n\| n > 3)` |
| yang ada sahaja | `v.iter().filter_map(\|a\| a.umur)` |
| terkecil yang diketahui | `v.iter().flatten().min()` |
| `None` di belakang semasa susun | `v.sort_by_key(\|h\| (h.is_none(), *h))` |
| teks kosong → tiada | `x.filter(\|t\| !t.trim().is_empty())` |
| tiada → ralat | `x.ok_or("nama: tiada")?` |
| kosongkan, ambil yang lama | `x.take()` |

---

*SETIA5 akhirnya sah semula. `None` tidak pernah berubah; yang berubah ialah seseorang bertanya apa maksudnya.* 🦀
