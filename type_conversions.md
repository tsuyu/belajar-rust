# 🔄 Type Conversions: Muat, Gagal, atau Dipotong Senyap?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Trait System](trait_system.md)
>
> 🎯 **Anda akan boleh:**
> - pilih antara `as`, `From`, `TryFrom` dan `FromStr` dengan dua soalan
> - ramal apa yang `as` potong, dan gantikannya bila ia salah
> - tulis `From` hanya bila penukaran itu pasti, tepat dan jelas
> - bina jenis yang mustahil salah dengan `TryFrom` dan medan peribadi
> - parse teks tanpa menerima `NaN` atau panic, dan uji pergi-balik dengan `Display`
> - bezakan coercion, `AsRef` dan penukaran sebenar
> - baca nombor daripada bait dengan tanda dan susunan yang betul
> - baca dan betulkan 5 ralat penukaran yang biasa
>
> ➡️ **Seterusnya:** [Closures & Iterators](closures_iterators.md) · 🔗 **Berkaitan:** [String vs &str](strings.md), [Nombor Besar & Overflow](large_numbers.md), [Orphan Rule](orphan_rule.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi menukar satu jenis kepada jenis lain: `as`, `From`/`Into`, `TryFrom`/`TryInto`, `FromStr`/`parse`, deref coercion, dan bait ↔ nombor.
> Overflow semasa mengira → [Nombor Besar](large_numbers.md). `&str` ↔ `String` dan UTF-8 → [String vs &str](strings.md#bab-2-tukar-antara-keduanya-). `impl From` untuk ralat → [Error Handling](error_handling.md#from-trait-untuk-error-conversion). `Vec<Result<T, E>>` → `Result<Vec<T>, E>` → [Option & Result](option_result.md). Pointer mentah dan `transmute` → [Unsafe Rust](unsafe_rust.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows 64-bit; output PHP daripada PHP 8.3. Beberapa mesej compiler hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Bil RM900 untuk Orang yang Salah

Syarikat anda berpindah daripada sistem lama. Sistem lama menghantar nombor pelanggan 64-bit. Pangkalan data baharu menyimpannya sebagai 32-bit. Compiler mengadu jenisnya tidak sama, jadi seseorang menambah dua patah perkataan: `as u32`.

```rust
use std::collections::BTreeMap;

fn main() {
    // (nombor pelanggan, sen)
    let sistem_lama: [(u64, i64); 3] = [(1, 5_000), (2, 1_200), (4_294_967_298, 90_000)];

    let mut bil: BTreeMap<u32, i64> = BTreeMap::new();
    for (pelanggan, sen) in sistem_lama {
        *bil.entry(pelanggan as u32).or_default() += sen;
    }
    println!("{bil:?}");
}
```

```text
{1: 5000, 2: 91200}
```

Tiga pelanggan masuk, dan dua keluar. Pelanggan 2 kini berhutang RM912. RM900 daripadanya milik orang lain.

Tiada panic, tiada `Err`, tiada amaran. Clippy pun diam. `4_294_967_298` tidak muat dalam 32 bit, jadi `as` membuang bit yang terlebih. Yang tinggal ialah `2`, dan `2` ialah nombor pelanggan yang sah.

Inilah versi yang menjawab soalan yang sebenar:

```rust
use std::collections::BTreeMap;

fn main() {
    let sistem_lama: [(u64, i64); 3] = [(1, 5_000), (2, 1_200), (4_294_967_298, 90_000)];

    let mut bil: BTreeMap<u32, i64> = BTreeMap::new();
    for (pelanggan, sen) in sistem_lama {
        match u32::try_from(pelanggan) {
            Ok(id) => *bil.entry(id).or_default() += sen,
            Err(e) => println!("pelanggan {pelanggan} DITOLAK: {e}"),
        }
    }
    println!("{bil:?}");
}
```

```text
pelanggan 4294967298 DITOLAK: number too large to fit in target type
{1: 5000, 2: 1200}
```

Compiler tidak pernah meminta `as`. Ia bertanya: *"nombor ini mungkin tidak muat. Apa yang anda mahu?"* `as u32` bermaksud *"diam, dan potong"*.

## 🤔 Fikir Dulu

Ramal hasilnya sebelum membaca jawapan:

1. `-5_i8 as u32`, dan `-5_i8 as u8 as u32`. Samakah?
2. Anda mahu nombor yang terlalu besar menjadi 255: `u8::try_from(n).unwrap_or(u8::MAX)`. Apa hasilnya bagi `n = -1`?
3. Borang web memerlukan berat dalam kg. Pengguna menaip `NaN`. Apa kata `"NaN".parse::<f64>()`?

<details>
<summary>💡 Jawapan</summary>

1. Tidak sama: `4294967291` dan `251`. [Bab 2](#bab-2-as-pantas-dan-senyap-).
2. `255`. Semua yang tidak muat menjadi 255, termasuk yang terlalu **kecil**. [Bab 2](#bab-2-as-pantas-dan-senyap-).
3. `Ok(NaN)`. Bagi `f64`, itu nilai yang sah. [Bab 5](#bab-5-teks--nilai-).
</details>

## 🗺️ Visual: Empat Pintu

```text
                    daripada TEKS?
                   ┌──── ya ────► FromStr      "42".parse::<u32>()        → Result
                   │
   nilai anda ─────┤
                   │              boleh GAGAL, atau HILANG maklumat?
                   └─── tidak ───┬── tidak ──► From / Into     u64::from(5_u32)
                                 │
                                 ├── ya ─────► TryFrom         u32::try_from(n)  → Result
                                 │
                                 └── ya, dan saya MEMANG
                                     mahu ia dipotong ─► as    hash as u32

   Pintu terakhir tidak berkunci, dan tidak berbunyi.
```

## 🧾 Analogi: Memindahkan Barang ke Kotak Lain

| Cara | Kod |
|---|---|
| Kotak baharu lebih besar. Letak sahaja. | `From` / `Into` |
| Ukur dahulu. Tidak muat? Pulangkan kepada tuannya. | `TryFrom` / `TryInto` |
| Baca label, dan bina barang itu daripadanya. Label tidak masuk akal? Tolak. | `FromStr` / `parse` |
| Gergaji apa yang terkeluar, dan tutup kotak. | `as` |
| Tidak memindahkan apa-apa. Tunjuk isinya melalui tingkap. | `&String` → `&str` (coercion) |

Gergaji ada gunanya. Tetapi tiada siapa menggunakannya kerana malas mengukur.

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Dua soalan yang memilih pintu |
| 2 | Apa sebenarnya yang `as` buat? |
| 3 | `From`/`Into`: bila penukaran sentiasa berjaya |
| 4 | `TryFrom`: tolak di pintu masuk, dan percaya selepas itu |
| 5 | Teks → nilai, dan kembali semula |
| 6 | Coercion dan `AsRef`: penukaran yang bukan penukaran |
| 7 | Bait daripada rangkaian atau fail |
| 8 | Penukaran untuk jenis anda sendiri |

---

# BAB 1: Dua Soalan ❓

Sebelum menukar apa-apa, tanya:

1. **Bolehkah ia gagal?** Adakah nilai yang tiada jawapan yang munasabah?
2. **Bolehkah ia hilang maklumat?** Jika saya tukar kembali, dapatkah saya nilai asal?

| Penukaran | Gagal? | Hilang? | Pintu |
|---|---|---|---|
| `u32` → `u64` | tidak | tidak | `u64::from(n)` |
| `u64` → `u32` | ya | – | `u32::try_from(n)?` |
| `u32` → `i32` | ya, di atas `i32::MAX` | – | `i32::try_from(n)?` |
| `i32` → `f64` | tidak | tidak | `f64::from(n)` |
| `i64` → `f64` | tidak | **ya**, di atas 2⁵³ | `n as f64`, dengan sedar |
| `&str` → `u32` | ya | – | `teks.parse()?` |
| `char` → `u32` | tidak | tidak | `u32::from(c)` |
| `u32` → `char` | ya | – | `char::from_u32(n)` → `Option` |
| `Kilometer` → `Meter` | tidak | tidak* | `From` yang anda tulis |
| borang → `Tempahan` | ya | – | `TryFrom` yang anda tulis |

\* Selain pembundaran biasa `f64`.

## Berbanding PHP

PHP juga menukar jenis. Bezanya, ia jarang memberitahu anda.

| Teks | PHP `(int)$t` | Rust `t.parse::<i64>()` |
|---|---|---|
| `"12"` | 12 | `Ok(12)` |
| `"12abc"` | **12** | `Err` |
| `"abc"` | **0** | `Err` |
| `""` | **0** | `Err` |
| `" 12"` | 12 | `Err`: `trim()` dahulu |
| `"1e3"` | **1000** | `Err` |
| `"99999999999999999999"` | **9223372036854775807** | `Err` |

> 🐘 `(bool)"false"` dalam PHP ialah `true`. Dalam Rust, `"false".parse::<bool>()` ialah `Ok(false)`, dan `"1"` pula `Err`: hanya `true` dan `false` diterima.
>
> Padanan PHP yang terdekat dengan `parse` ialah `filter_var($t, FILTER_VALIDATE_INT)`, tetapi ia menerima ruang di hujung dan memulangkan `false`, bukan sebabnya.

Rust **tidak** menukar nombor secara automatik, walaupun `i32` → `i64` yang selamat ([Ralat 1](#ralat-1-nombor-tidak-membesar-sendiri)). Yang automatik ialah **coercion**, contohnya `&String` → `&str` ([Bab 6](#bab-6-coercion-dan-asref-)).

---

# BAB 2: `as`: Pantas dan Senyap 🪚

`as` tidak pernah gagal. Ia sentiasa memberi **sesuatu**:

| Daripada → kepada | Peraturan |
|---|---|
| integer → integer lebih kecil | simpan bit bawah, buang yang lain |
| integer → integer lebih besar | tambah bit, mengikut tanda jenis **asal** |
| sama saiz (`i32` ↔ `u32`) | bit yang sama, dibaca dengan cara lain |
| float → integer | potong ke arah sifar; di luar julat berhenti di had; `NaN` → 0 |
| integer → float | bundarkan kepada float yang terdekat |
| `f64` → `f32` | bundarkan; terlalu besar → `inf` |
| `bool`, `char`, enum tanpa data → integer | 0/1, nombor Unicode, discriminant |

Contoh asas (`300 as u8`, `-1 as u32`, `NaN as u32`) ada dalam [Asas Bahasa](asas_bahasa.md#integer). Ini yang selalu mengejutkan:

```rust
fn main() {
    // 1. Tanda mengikut jenis ASAL, bukan jenis sasaran
    println!("{} {}", -5_i8 as u32, -5_i8 as u8 as u32);

    // 2. f64 hanya tepat sehingga 2^53
    println!("{}", 9_007_199_254_740_993_i64 as f64);

    // 3. char → u8 membuang bit, dan memberi aksara lain
    let simbol = '€';
    println!("{:?}", simbol as u8 as char);

    // 4. f64 → f32 tidak membundar kepada nombor bulat
    println!("{} {}", 3.999_f64 as f32, 1e40_f64 as f32);

    // 5. Float: potong, kemudian berhenti di had
    println!("{} {}", 4.999_f64 as u8, -3.0_f64 as u8);
}
```

```text
4294967291 251
9007199254740992
'¬'
3.999 inf
4 0
```

Baris 1: `i8` → `u32` membesar dahulu **dengan tanda** (`-5` sebagai 32 bit), kemudian dibaca sebagai nombor positif. Melalui `u8`, tandanya hilang lebih awal, dan yang ditambah hanya sifar.

## Apa Gantinya?

| Anda mahu | Tulis |
|---|---|
| jenis yang lebih besar | `u64::from(n)` |
| jenis yang mungkin tidak muat | `u32::try_from(n)?` |
| dihadkan pada julat | `n.clamp(0, 255) as u8` |
| bundarkan float | `x.round()`, semak julat, kemudian `as` |
| indeks daripada `u32` | `usize::try_from(i)?`, atau `as usize` |
| memang mahu bit bawah (hash, checksum) | `n as u32`, dengan komen kenapa |

`u32` → `usize` tiada `From`, kerana Rust turut menyokong sasaran yang `usize`-nya 16 bit. Pada komputer 32-bit dan 64-bit, `i as usize` daripada `u32` tidak kehilangan apa-apa. Arah sebaliknya, `usize as u32`, boleh.

Dan inilah "had" yang tidak menghadkan:

```rust
fn main() {
    for n in [100_i32, 300, -1] {
        let salah = u8::try_from(n).unwrap_or(u8::MAX);
        let betul = n.clamp(0, 255) as u8;
        println!("{n}: {salah} {betul}");
    }
}
```

```text
100: 100 100
300: 255 255
-1: 255 0
```

`unwrap_or` tidak tahu **kenapa** penukaran itu gagal. `-1` terlalu kecil, dan menjadi nilai yang paling besar. `clamp` membandingkan dahulu. Selepas itu `as` selamat, kerana anda sudah membuktikan bahawa nilainya muat.

## Suruh Clippy Mencari

Secara lalai, clippy hanya menegur beberapa kes yang jelas, seperti `'€' as u8` pada literal. Penukaran nombor antara pemboleh ubah dibiarkan. Lint ini perlu dihidupkan:

```toml
[lints.clippy]
cast_possible_truncation = "warn" # u64 as u32, f64 as i32
cast_sign_loss = "warn"           # i32 as u32
cast_possible_wrap = "warn"       # u64 as i64
cast_precision_loss = "warn"      # i64 as f64
cast_lossless = "warn"            # u8 as u32: guna u32::from
```

Dalam kod lama, amaran pertama ialah yang paling berbaloi. Ia menunjukkan tepat ke baris `pelanggan as u32` dalam senario tadi.

`cast_lossless` nampak cerewet: `u8 as u32` memang selamat. Tetapi jika esok seseorang menukar `u8` itu kepada `u64`, `as` terus compile dan mula memotong. `u32::from` berhenti compile, dan memberitahu anda.

## 🧠 Brain Teaser #1

```rust
fn main() {
    let baki: i64 = -3;
    let harga: u32 = 1050;
    println!("{}", harga as u8);
    println!("{}", baki as u64);
    println!("{}", (0.29_f64 * 100.0) as u32);
    let huruf = 'A';
    println!("{}", huruf as u8 + 1);
}
```

<details>
<summary>👀 Jawapan</summary>

```text
26
18446744073709551613
28
66
```

- `1050` = 4 × 256 + **26**.
- `-3` dibaca sebagai nombor positif: 2⁶⁴ − 3. Baki negatif menjadi baki yang sangat besar.
- `0.29 * 100.0` ialah sedikit kurang daripada 29, dan `as` memotong. Tulis `.round() as u32`, atau jangan simpan wang sebagai float: [Pengendalian Wang](currency_handling_rust.md).
- `'A'` ialah 65. Bagi huruf ASCII yang tetap, tulis `b'A'`, yang memang `u8`.
</details>

---

# BAB 3: `From` dan `Into`: Sentiasa Berjaya 🔄

`From<A> for B` ialah janji: **setiap** `A` ada `B`-nya.

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
struct Kilometer(f64);

#[derive(Debug, Clone, Copy, PartialEq)]
struct Meter(f64);

impl From<Kilometer> for Meter {
    fn from(km: Kilometer) -> Self {
        Meter(km.0 * 1000.0)
    }
}

fn pagar(panjang: Meter) -> String {
    format!("beli {} m pagar", panjang.0)
}

fn main() {
    let jarak = Kilometer(1.5);
    println!("{:?}", Meter::from(jarak));

    // Into datang percuma: jenis sasaran diketahui daripada parameter `pagar`
    println!("{}", pagar(jarak.into()));
}
```

```text
Meter(1500.0)
beli 1500 m pagar
```

`pagar(jarak)` tanpa `.into()` tidak compile. Itulah gunanya dua jenis: anda tidak boleh membeli 1.5 meter pagar untuk 1.5 kilometer.

## Tulis Satu, Dapat Tiga

```text
anda tulis:   impl From<Kilometer> for Meter

std beri:     Kilometer: Into<Meter>       jarak.into()
              Meter: TryFrom<Kilometer>    Meter::try_from(jarak)   → sentiasa Ok
              Kilometer: TryInto<Meter>    jarak.try_into()         → sentiasa Ok

std TIDAK beri:  Meter → Kilometer         arah itu perlu impl sendiri
```

Jadi, tulis `From`, jangan `Into`. Clippy (`from_over_into`) akan mengingatkan anda. `From` atau `Into` di tempat panggilan? `Meter::from(x)` menunjukkan sasarannya, dan `.into()` pendek apabila sasaran sudah jelas daripada konteks.

## Yang Sudah Ada, dan yang Sengaja Tiada

```rust
use std::net::Ipv4Addr;

fn main() {
    println!("{} {} {}", u64::from(7_u32), f64::from(3_i32), u8::from(true));
    println!("{} {:?}", u32::from('A'), char::from(65_u8));
    println!("{}", Ipv4Addr::from([192, 0, 2, 1]));

    let bait: Vec<u8> = String::from("ab").into(); // tanpa salinan
    let kongsi: Box<str> = "ab".into();
    println!("{bait:?} {kongsi}");
}
```

```text
7 3 1
65 'A'
192.0.2.1
[97, 98] ab
```

| Tiada `From` | Sebab | Guna |
|---|---|---|
| `u64` → `u32` | mungkin tidak muat | `u32::try_from(n)` |
| `i64` → `f64` | hilang ketepatan di atas 2⁵³ | `n as f64` |
| `i32` → `String` | ada banyak cara menulis nombor | `n.to_string()`, `format!` |
| `&str` → `i32` | mungkin bukan nombor | `t.parse()` |

## Bila `From` Pilihan yang Salah

`From` patut memenuhi **tiga** syarat: tidak gagal, tidak hilang maklumat, dan **maknanya jelas**. Syarat ketiga paling kerap dilupakan:

```rust,ignore
impl From<u64> for Ringgit { … }

let harga: Ringgit = 5000.into(); // RM5000, atau 5000 sen?
```

Compiler gembira. Pembaca meneka. Apabila satu nombor boleh bermaksud dua perkara, beri nama:

```rust
#[derive(Debug, PartialEq)]
struct Ringgit {
    sen: u64,
}

impl Ringgit {
    fn dari_sen(sen: u64) -> Self {
        Ringgit { sen }
    }

    fn dari_rm(rm: u32) -> Self {
        Ringgit { sen: u64::from(rm) * 100 }
    }
}

fn main() {
    println!("{:?} {:?}", Ringgit::dari_sen(5000), Ringgit::dari_rm(5000));
}
```

```text
Ringgit { sen: 5000 } Ringgit { sen: 500000 }
```

Std pun begitu: `Duration` tiada `From<u64>`. Ia ada `from_secs` dan `from_millis`.

> `fn baru(nama: impl Into<String>)` membolehkan pemanggil memberi `&str` atau `String`. Bila ia berbaloi, dan bila tidak: [Rust Idiomatik](idiomatic_rust.md#into--from-untuk-flexible-parameters).

---

# BAB 4: `TryFrom`: Tolak di Pintu Masuk 🛡️

Bagi integer, `TryFrom` sudah ada. Begitu juga slice → array:

```rust
fn main() {
    println!("{:?} {:?}", u8::try_from(200), u8::try_from(300));
    println!("{:?}", u8::try_from(-1));

    // TryInto: sasaran daripada jenis pemboleh ubah
    let port: Result<u16, _> = 70_000_i32.try_into();
    println!("{}", port.unwrap_err());

    let data = [1_u8, 2, 3, 4, 5];
    let empat: Result<[u8; 4], _> = data[..4].try_into();
    println!("{empat:?}");
}
```

```text
Ok(200) Err(TryFromIntError(PosOverflow))
Err(TryFromIntError(NegOverflow))
number too large to fit in target type
Ok([1, 2, 3, 4])
```

Mesejnya tidak menyebut nilai yang ditolak. Tambah sendiri: `.map_err(|_| format!("port {n} tidak sah"))`. `TryFrom` dan `TryInto` sudah berada dalam prelude sejak edition 2021, jadi `use std::convert::TryFrom` dalam kod lama boleh dibuang.

## Semak Sekali, Percaya Selamanya

Kuasa sebenar `TryFrom` muncul apabila jenis itu **tidak boleh wujud** dalam keadaan salah:

```rust
mod umur {
    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct Umur(u8); // medan ini tidak `pub`

    impl TryFrom<i32> for Umur {
        type Error = String;

        fn try_from(n: i32) -> Result<Self, String> {
            match u8::try_from(n) {
                Ok(tahun @ 0..=150) => Ok(Umur(tahun)),
                _ => Err(format!("umur {n} di luar 0 hingga 150")),
            }
        }
    }

    impl From<Umur> for u8 {
        fn from(umur: Umur) -> u8 {
            umur.0
        }
    }
}

use umur::Umur;

// Tiada semakan di sini. Jenisnya ialah bukti.
fn harga_tiket(umur: Umur) -> u32 {
    if u8::from(umur) < 12 { 800 } else { 1600 }
}

fn main() {
    for n in [8, 30, -1, 300] {
        match Umur::try_from(n) {
            Ok(umur) => println!("{n}: {} sen", harga_tiket(umur)),
            Err(sebab) => println!("{n}: {sebab}"),
        }
    }
}
```

```text
8: 800 sen
30: 1600 sen
-1: umur -1 di luar 0 hingga 150
300: umur 300 di luar 0 hingga 150
```

Dua butiran menjadikannya berfungsi:

- **Medan yang peribadi.** Di luar `mod umur`, `Umur(200)` gagal compile dengan `E0423`. Satu-satunya jalan masuk ialah `try_from`. Jika anda menulis `pub struct Umur(pub u8)`, semakan itu menjadi cadangan sahaja.
- **`From` ke arah luar.** Setiap `Umur` ialah `u8` yang sah, jadi arah itu tidak boleh gagal. Dua arah, dua trait yang berbeza. Itu biasa.

> ⚠️ Menyemak `f64`? `if x < 0.0 { return Err(…) }` membenarkan `NaN` masuk, kerana setiap perbandingan dengan `NaN` ialah `false`. Tulis syarat yang **diterima**: `if (0.0..=1000.0).contains(&x) { Ok(…) } else { Err(…) }`.

## 🧠 Brain Teaser #2

Pilih pintu bagi setiap satu: `From`, `TryFrom`, `FromStr`, atau fungsi bernama.

1. `Celsius` → `Fahrenheit`
2. `i64` (epoch, saat) → `Tarikh`, yang hanya menerima tahun 2000 hingga 2100
3. `"10MB"` → `SaizFail`
4. `f64` → `Berat`, dan `f64` itu mungkin kg atau paun

<details>
<summary>👀 Jawapan</summary>

1. `From`. Satu formula, sentiasa berjaya, dan jenisnya menyebut unitnya.
2. `TryFrom`. Ada `i64` yang ditolak.
3. `FromStr`. Ia teks, dan `"10MB".parse::<SaizFail>()` dibaca dengan baik.
4. Fungsi bernama: `Berat::dari_kg(x)` dan `Berat::dari_paun(x)`, yang memulangkan `Result` kerana `NaN` dan nilai negatif.
</details>

---

# BAB 5: Teks → Nilai 🔤

## `parse` Itu Tegas, Kecuali `f64`

```rust
fn main() {
    for t in ["12", "+12", " 12", "1_000", "12.0", "0x1F", ""] {
        println!("{t:?} → {:?}", t.parse::<i32>());
    }
    for t in ["1e3", ".5", "NaN", "inf", "1e999", "1,5"] {
        println!("{t:?} → {:?}", t.parse::<f64>());
    }
    println!("{:?}", i64::from_str_radix("1F", 16));
}
```

```text
"12" → Ok(12)
"+12" → Ok(12)
" 12" → Err(ParseIntError { kind: InvalidDigit })
"1_000" → Err(ParseIntError { kind: InvalidDigit })
"12.0" → Err(ParseIntError { kind: InvalidDigit })
"0x1F" → Err(ParseIntError { kind: InvalidDigit })
"" → Err(ParseIntError { kind: Empty })
"1e3" → Ok(1000.0)
".5" → Ok(0.5)
"NaN" → Ok(NaN)
"inf" → Ok(inf)
"1e999" → Ok(inf)
"1,5" → Err(ParseFloatError { kind: Invalid })
Ok(31)
```

| Perangkap | Tindakan |
|---|---|
| ruang di hujung (termasuk `\n` daripada `read_line`) | `t.trim().parse()` |
| `f64` menerima `NaN`, `inf`, dan `1e999` menjadi `inf` | selepas `parse`, semak `x.is_finite()` dan julatnya |
| `+12` diterima, juga dalam `from_str_radix` | semak digit sendiri jika formatnya ketat |
| `1,5` ditolak | tentukan format borang; jangan `replace(',', ".")` tanpa berfikir, kerana `1,500` mungkin seribu lima ratus |

Compiler perlu tahu jenis sasaran: `let n: u32 = t.parse()?` atau `t.parse::<u32>()?`.

## `FromStr` Anda Sendiri

Laksanakan `FromStr`, dan `.parse()` berfungsi untuk jenis anda. Ada satu perangkap di sini. Cuba cari bug dalam parser warna `#RRGGBB` ini:

```rust,should_panic
fn merah(t: &str) -> Option<u8> {
    if t.starts_with('#') && t.len() == 7 {
        u8::from_str_radix(&t[1..3], 16).ok()
    } else {
        None
    }
}

fn main() {
    println!("{:?} {:?}", merah("#FF8000"), merah("FF8000"));
    println!("{:?}", merah("#aéaaa"));
}
```

```text
Some(255) None

thread 'main' (…) panicked at src\main.rs:3:30:
end byte index 3 is not a char boundary; it is inside 'é' (bytes 2..4 of string)
```

`len()` mengira **bait**. `é` ialah dua bait, jadi `"#aéaaa"` ada tujuh. `[1..3]` memotong di tengah-tengah `é`, dan parser yang sepatutnya memulangkan `None` telah menjatuhkan program. Teks itu datang daripada pengguna.

Semak kandungan dahulu, dan potongan tidak lagi diperlukan:

```rust
use std::fmt;
use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Warna {
    r: u8,
    g: u8,
    b: u8,
}

impl FromStr for Warna {
    type Err = String;

    fn from_str(t: &str) -> Result<Self, String> {
        let ralat = || format!("{t:?} bukan #RRGGBB");
        let hex = t.strip_prefix('#').ok_or_else(ralat)?;
        if hex.len() != 6 || !hex.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err(ralat());
        }
        let n = u32::from_str_radix(hex, 16).map_err(|_| ralat())?;
        let [_, r, g, b] = n.to_be_bytes();
        Ok(Warna { r, g, b })
    }
}

impl fmt::Display for Warna {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "#{:02X}{:02X}{:02X}", self.r, self.g, self.b)
    }
}

fn main() {
    for t in ["#FF8000", "#ff8000", "#aéaaa", "#+F+F+F", "FF8000"] {
        match t.parse::<Warna>() {
            Ok(w) => println!("{t} → {w}"),
            Err(sebab) => println!("{sebab}"),
        }
    }
    let w = Warna { r: 0, g: 5, b: 255 };
    assert_eq!(w.to_string().parse(), Ok(w));
}
```

```text
#FF8000 → #FF8000
#ff8000 → #FF8000
"#aéaaa" bukan #RRGGBB
"#+F+F+F" bukan #RRGGBB
"FF8000" bukan #RRGGBB
```

`strip_prefix` membuang **satu** `#`. `trim_start_matches('#')` membuang semuanya, jadi `"###FF8000"` pun diterima. `to_be_bytes` diterangkan dalam [Bab 7](#bab-7-bait--nombor-).

## Pergi dan Balik

Nilai → teks datang daripada `Display`: tulis `fmt`, dan `to_string()` percuma. Jika jenis itu ada **kedua-duanya**, orang akan menganggap keduanya berpasangan:

```text
nilai ── to_string() ──► teks ── parse() ──► nilai yang SAMA
```

Baris `assert_eq!` tadi menguji janji itu. Pilih nilai yang ada **sifar di depan** (`g: 5`): tanpa `:02X`, ia ditulis `#05FF`, dan tidak boleh dibaca semula. Satu ujian pergi-balik menemui bug yang kedua-dua fungsi itu sembunyikan antara satu sama lain. Makmal nanti ada satu.

> `FromStr` atau `TryFrom<&str>`? `FromStr` memberi `.parse()`, dan itulah yang dicari oleh `clap` dan kebanyakan library. `TryFrom<&str>` sesuai apabila hasilnya perlu **meminjam** daripada teks itu, kerana `FromStr` tidak boleh. `Debug` (`{:?}`) bukan format untuk disimpan: ia untuk pembangun, dan boleh berubah.

---

# BAB 6: Coercion dan `AsRef` 🪟

```rust
fn panjang(teks: &str) -> usize {
    teks.len()
}

fn main() {
    let nama = String::from("Aina");
    let berkotak = Box::new(nama);

    println!("{}", panjang(&berkotak)); // &Box<String> → &String → &str

    let teks: &str = &berkotak;
    println!("{}", std::ptr::eq(teks.as_ptr(), berkotak.as_ptr()));
}
```

```text
4
true
```

`true`: alamat yang sama. Tiada teks baharu dibuat. Inilah **deref coercion**: apabila anda ada `&A` dan tempat itu memerlukan `&B`, compiler mengikut `Deref` sehingga jenisnya sepadan.

| Bermula dengan | Boleh menjadi |
|---|---|
| `&String` | `&str` |
| `&Vec<T>` | `&[T]` |
| `&Box<T>`, `&Rc<T>`, `&Arc<T>` | `&T` |
| `&mut T` | `&T` |

Ia berlaku pada **rujukan**, di tempat jenis sasaran sudah diketahui: argumen fungsi, `let` dengan jenis, medan struct, nilai pulangan. Ia tidak berlaku:

- pada nilai: `String` tidak menjadi `&str`. Tulis `&nama`.
- di dalam jenis lain: `&Vec<String>` menjadi `&[String]`, tetapi tidak pernah `&[&str]`.
- pada nombor.

Melaksanakan `Deref` sendiri → [Smart Pointers](smart_pointers.md#implement-deref). Ia untuk smart pointer, bukan jalan pintas bagi newtype: [Orphan Rule](orphan_rule.md#kelemahan-newtype).

## `AsRef`: Pinjam Sebagai

Coercion memerlukan satu sasaran. `AsRef<T>` membolehkan fungsi menerima **banyak** jenis yang boleh dipinjam sebagai `T`. Itulah sebabnya `File::open` menerima semua ini:

```rust
use std::path::{Path, PathBuf};

fn sambungan(fail: impl AsRef<Path>) -> Option<String> {
    let akhir = fail.as_ref().extension()?;
    Some(akhir.to_string_lossy().to_lowercase())
}

fn main() {
    println!("{:?}", sambungan("foto.JPG"));
    println!("{:?}", sambungan(String::from("laporan.pdf")));
    println!("{:?}", sambungan(PathBuf::from("README")));
}
```

```text
Some("jpg")
Some("pdf")
None
```

| Tanda tangan | Pemanggil | Bila |
|---|---|---|
| `teks: &str` | `&nama` | pilihan pertama untuk membaca teks |
| `fail: impl AsRef<Path>` | apa-apa yang seperti path | API fail |
| `nama: impl Into<String>` | `&str` atau `String` | constructor yang **menyimpan** nilainya |

---

# BAB 7: Bait ↔ Nombor 📡

Fail binari dan protokol rangkaian memberi bait. Nombor yang sama boleh disusun dengan dua cara:

```rust
fn main() {
    let n: u32 = 0x1234_5678;
    println!("{:x?} {:x?}", n.to_be_bytes(), n.to_le_bytes());

    // Dua bait daripada sensor: -5, big-endian
    let bait = [0xFF, 0xFB];
    println!("{}", i16::from_be_bytes(bait));
    println!("{}", u16::from_be_bytes(bait)); // tanda hilang
    println!("{}", i16::from_le_bytes(bait)); // susunan salah
}
```

```text
[12, 34, 56, 78] [78, 56, 34, 12]
-5
65531
-1025
```

Tiga-tiga bacaan itu "berjaya". Bait tidak tahu maksudnya sendiri. **Dokumen protokol** yang memberitahu saiz, tanda dan susunannya:

| Kaedah | Susunan | Biasa dalam |
|---|---|---|
| `_be_bytes` | bait terbesar dahulu | protokol rangkaian |
| `_le_bytes` | bait terkecil dahulu | banyak format fail, x86 |
| `_ne_bytes` | ikut komputer ini | **bukan** untuk data yang keluar dari komputer ini |

Data sebenar datang sebagai slice, jadi panjangnya perlu disemak:

```rust
#[derive(Debug, PartialEq)]
struct Kepala {
    versi: u16,
    panjang: u32,
}

impl TryFrom<&[u8]> for Kepala {
    type Error = String;

    fn try_from(data: &[u8]) -> Result<Self, String> {
        let Some((kepala, _isi)) = data.split_first_chunk::<6>() else {
            return Err(format!("{} bait, perlu sekurang-kurangnya 6", data.len()));
        };
        let [v0, v1, panjang @ ..] = *kepala;
        Ok(Kepala { versi: u16::from_be_bytes([v0, v1]), panjang: u32::from_be_bytes(panjang) })
    }
}

fn main() {
    println!("{:?}", Kepala::try_from(&[0, 2, 0, 0, 1, 0, 99][..]));
    println!("{:?}", Kepala::try_from(&[0, 2, 0][..]));
}
```

```text
Ok(Kepala { versi: 2, panjang: 256 })
Err("3 bait, perlu sekurang-kurangnya 6")
```

`[v0, v1, panjang @ ..]` pada array 6 bait memberi `panjang: [u8; 4]`. Compiler mengira saiznya, dan tiada indeks yang boleh terkeluar. Bagi float, `f64::to_bits` dan `f64::from_bits` memberi bit mentahnya tanpa `unsafe`.

---

# BAB 8: Jenis Anda Sendiri 🏗️

## Enum ↔ Nombor

`Status::Dihantar as u8` berfungsi. Arah sebaliknya, `5 as Status`, tidak: bukan setiap `u8` ada statusnya. Satu arah tidak boleh gagal, dan satu lagi boleh.

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
enum Status {
    Baharu = 1,
    Dibayar = 2,
    Dihantar = 5,
}

impl From<Status> for u8 {
    fn from(s: Status) -> u8 {
        s as u8
    }
}

impl TryFrom<u8> for Status {
    type Error = String;

    fn try_from(n: u8) -> Result<Self, String> {
        match n {
            1 => Ok(Status::Baharu),
            2 => Ok(Status::Dibayar),
            5 => Ok(Status::Dihantar),
            _ => Err(format!("status {n} tidak dikenali")),
        }
    }
}

fn main() {
    for s in [Status::Baharu, Status::Dibayar, Status::Dihantar] {
        assert_eq!(Status::try_from(u8::from(s)), Ok(s));
    }
    println!("{} {:?}", u8::from(Status::Dihantar), Status::try_from(3));
}
```

```text
5 Err("status 3 tidak dikenali")
```

Dua tabiat yang menyelamatkan data lama:

- Tulis nombornya (`= 1`, `= 5`). Tanpanya, varian yang diselitkan di tengah mengubah nombor yang ditulis oleh `s as u8` bagi semua varian selepasnya. Rekod baharu dan rekod lama tidak lagi bersetuju.
- `_ => Err(…)`, bukan `_ => Ok(Status::Baharu)`. Status yang tidak dikenali ialah berita, bukan nilai lalai.

## Borang → Domain → Respons

```rust
/// Tepat seperti yang ditaip pengguna.
struct Borang {
    nama: String,
    kerusi: String,
}

#[derive(Debug, PartialEq)]
struct Tempahan {
    nama: String,
    kerusi: u8,
}

struct Respons {
    mesej: String,
}

impl TryFrom<Borang> for Tempahan {
    type Error = String;

    fn try_from(b: Borang) -> Result<Self, String> {
        let nama = b.nama.trim();
        if nama.is_empty() {
            return Err("nama: kosong".into());
        }
        let kerusi = b.kerusi.trim().parse().map_err(|e| format!("kerusi {:?}: {e}", b.kerusi))?;
        if !(1..=8).contains(&kerusi) {
            return Err(format!("kerusi: {kerusi}, sepatutnya 1 hingga 8"));
        }
        Ok(Tempahan { nama: nama.to_string(), kerusi })
    }
}

impl From<&Tempahan> for Respons {
    fn from(t: &Tempahan) -> Self {
        Respons { mesej: format!("{} kerusi untuk {}", t.kerusi, t.nama) }
    }
}

fn hantar(nama: &str, kerusi: &str) -> Result<Respons, String> {
    let borang = Borang { nama: nama.into(), kerusi: kerusi.into() };
    let tempahan: Tempahan = borang.try_into()?;
    Ok(Respons::from(&tempahan))
}

fn main() {
    for (nama, kerusi) in [("Aina ", " 3"), ("Badrul", "300"), ("Chong", "0"), ("", "2")] {
        match hantar(nama, kerusi) {
            Ok(r) => println!("200 {}", r.mesej),
            Err(sebab) => println!("422 {sebab}"),
        }
    }
}
```

```text
200 3 kerusi untuk Aina
422 kerusi "300": number too large to fit in target type
422 kerusi: 0, sepatutnya 1 hingga 8
422 nama: kosong
```

```text
luar ── TryFrom ──► domain ── From ──► luar
        "boleh gagal"         "sudah pasti sah"
```

Masuk melalui `TryFrom`, dan keluar melalui `From`. Di tengah-tengah, tiada `parse`, tiada `as`, dan tiada semakan berulang. (`Respons` memang membuang maklumat: ia **paparan** bagi satu tempahan. Syarat "tidak hilang" dalam [Bab 3](#bila-from-pilihan-yang-salah) adalah untuk jenis yang mengaku membawa nilai yang sama.) Dalam handler axum, `serde` mengisi `Borang` daripada JSON; `TryFrom` masih kerja anda. `#[serde(try_from = "Borang")]` menyambungkan kedua-duanya: [Serde](serde.md).

## Penukaran yang Banyak

Tujuh unit panjang? Jangan tulis 42 `impl`. Pilih satu unit **asas** (meter), dan tulis penukaran ke dan daripada meter sahaja. Kaki → batu ialah `Batu::from(Meter::from(kaki))`. Std sudah memberi `Meter` → `Meter` (`impl<T> From<T> for T`); jika anda menulisnya sendiri, `E0119`.

---

# 🔬 Di Bawah Tabir

Tiada sihir. Inilah rantaian dalam `core`, dipendekkan:

```text
impl<T, U: From<T>> Into<U> for T        { fn into(self) -> U { U::from(self) } }
impl<T, U: Into<T>> TryFrom<U> for T     { type Error = !;  … Ok(U::into(value)) }
impl<T, U: TryFrom<T>> TryInto<U> for T  { … U::try_from(self) }
impl<T> From<T> for T                    { fn from(t: T) -> T { t } }
```

Baris kedua menerangkan [Ralat 5](#ralat-5-from-dan-tryfrom-untuk-pasangan-yang-sama), dan membolehkan fungsi ini menerima integer yang kecil atau besar:

```rust
fn id(n: impl TryInto<u32>) -> Option<u32> {
    n.try_into().ok()
}

fn main() {
    println!("{:?} {:?} {:?}", id(5_u8), id(5_000_000_000_u64), id(-1));
}
```

```text
Some(5) None None
```

Bagi `u8`, penukaran itu tidak boleh gagal, dan jenis ralatnya ialah `!`, jenis yang tiada nilai. (Dokumentasi dan kod lama menyebutnya `Infallible`; dalam 1.100, itu nama lain bagi `!`.) Compiler tahu cabang `Err` tidak wujud.

| Penukaran | Kos |
|---|---|
| `as` antara integer | paling banyak satu arahan CPU; kadang-kadang tiada |
| `u64::from(u32)` | sama seperti `as` |
| `u32::try_from(u64)` | satu perbandingan tambahan |
| `&String` → `&str` | membaca pointer dan panjang |
| `String` → `Vec<u8>` | tiada salinan; buffer yang sama |
| `&str` → `String`, `to_string()` | peruntukan heap dan salinan |

Mengelakkan `try_from` demi kelajuan jarang berbaloi: satu perbandingan, berbanding satu bil yang salah.

---
# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Nombor Tidak Membesar Sendiri

```rust,compile_fail,E0308
fn main() {
    let x: i32 = 5;
    let y: i64 = x;
    println!("{y}");
}
```

```text
error[E0308]: mismatched types
3 |     let y: i64 = x;
  |            ---   ^ expected `i64`, found `i32`
help: you can convert an `i32` to an `i64`
3 |     let y: i64 = x.into();
  |                   +++++++
```

**Kenapa:** Rust tidak menukar nombor secara automatik, walaupun yang selamat. **Betulkan:** `i64::from(x)` atau `x.into()`. Perhatikan bahawa compiler mencadangkan `.into()`, bukan `as`.

## Ralat 2: `as` pada Teks

```rust,compile_fail,E0606
fn main() {
    let teks = "42";
    let n = teks as i32;
    println!("{n}");
}
```

```text
error[E0606]: casting `&str` as `i32` is invalid
3 |     let n = teks as i32;
  |             ^^^^^^^^^^^
  = help: cast through a raw pointer first
```

**Kenapa:** `as` hanya untuk jenis primitif, dan `&str` ialah pointer kepada bait. ⚠️ **Abaikan cadangan itu:** jika anda mengikutinya sehingga compile, anda mendapat nombor daripada **alamat** teks, bukan 42. **Betulkan:** `teks.parse::<i32>()`. (Dengan `String`, kodnya `E0605`; pembetulannya sama.)

## Ralat 3: `From` yang Tidak Wujud

```rust,compile_fail,E0277
fn main() {
    let id: u64 = 7;
    let n = u32::from(id);
    println!("{n}");
}
```

```text
error[E0277]: the trait bound `u32: From<u64>` is not satisfied
3 |     let n = u32::from(id);
  |             ^^^ the trait `From<u64>` is not implemented for `u32`
```

**Kenapa:** `From` tidak boleh gagal, dan `u64` → `u32` boleh. Ketiadaan `impl` itulah mesejnya. **Betulkan:** `u32::try_from(id)`, dan putuskan apa yang berlaku jika `Err`. Ralat yang sama muncul apabila anda menulis `From<u32> for UserId` dan memanggil `id.into()` ke arah `u32`: satu `impl`, satu arah.

## Ralat 4: `.into()` Tanpa Destinasi

```rust,compile_fail,E0283
fn main() {
    let n = 5_u8.into();
    println!("{n}");
}
```

```text
error[E0283]: type annotations needed
2 |     let n = 5_u8.into();
  |         ^        ---- type must be known at this point
help: consider giving `n` an explicit type
```

**Kenapa:** `u8` boleh menjadi `u16`, `i64`, `f64`, `char`, … **Betulkan:** `let n: u32 = …`, atau `u32::from(5_u8)`. Bentuk kedua lebih mudah dibaca di tengah ungkapan, contohnya `10 + u64::from(n)`.

## Ralat 5: `From` dan `TryFrom` untuk Pasangan yang Sama

```rust,compile_fail,E0119
struct Kelvin(f64);
struct Celsius(f64);

impl From<Kelvin> for Celsius {
    fn from(k: Kelvin) -> Self {
        Celsius(k.0 - 273.15)
    }
}

impl TryFrom<Kelvin> for Celsius {
    type Error = String;
    fn try_from(k: Kelvin) -> Result<Self, String> {
        if k.0 >= 0.0 { Ok(Celsius(k.0 - 273.15)) } else { Err("bawah sifar mutlak".into()) }
    }
}

fn main() {
    println!("{}", Celsius::from(Kelvin(300.0)).0);
}
```

```text
error[E0119]: conflicting implementations of trait `TryFrom<Kelvin>` for type `Celsius`
10 | impl TryFrom<Kelvin> for Celsius {
   | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
   = note: conflicting implementation in crate `core`:
           - impl<T, U> TryFrom<U> for T
             where U: Into<T>;
```

**Kenapa:** `From` sudah memberi `TryFrom` percuma. **Betulkan:** pilih satu. Boleh gagal? `TryFrom` sahaja. Lebih baik lagi: semak semasa **membina** `Kelvin`, dengan medan yang peribadi. Kemudian setiap `Kelvin` sah, dan `From` memang betul.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`300 as u8`, dengan literal? | Tidak compile: `literal out of range for u8`. Dengan **pemboleh ubah**, 44, senyap. |
| …`a as i8 < b`? | Ralat sintaks: `<` dibaca sebagai permulaan generik. Tulis `(a as i8) < b`. |
| …`kod as char`, dengan `kod: u32`? | `E0604`. Hanya `u8` boleh. Guna `char::from_u32(kod)`, yang memberi `Option`. |
| …`n as bool`? | `E0054`. Tulis `n != 0`. |
| …`type Meter = f64;`, bukan `struct Meter(f64)`? | Hanya nama lain bagi `f64`. Meter dan kilometer masih boleh dicampur, tanpa ralat. |
| …`String::from("a").into()` kepada `String`? | Compile, kerana `From<T> for T`. Clippy: `useless_conversion`. |
| …`0.1_f32` ditukar kepada `f64`? | `0.10000000149011612`. Tiada yang hilang: itulah nilai `f32` yang sebenar sejak awal. |
| …saya menulis `impl From<Vec<u8>> for String`? | Ditolak oleh [Orphan Rule](orphan_rule.md): kedua-dua jenis itu bukan milik anda. |

---

# 🏗️ Makmal: Meter Tenaga

Beribu-ribu meter elektrik menghantar bacaan melalui satu gerbang. Program ini menukar bingkai mentah kepada `Bacaan`, dan menjumlahkan bil. Tiada satu ralat pun dalam log sejak ia dipasang.

Itulah masalahnya. Lima penukaran, dan kelima-limanya salah secara senyap. Tugasan dan komen dalam kod ialah spesifikasinya.

## Kod Permulaan

`cargo new meter`, kemudian ganti `src/main.rs`:

```rust
use std::collections::BTreeMap;
use std::fmt;
use std::str::FromStr;

#[derive(Debug, PartialEq)]
enum Ralat {
    Meter(u64),
    Status(u8),
    Tenaga(String),
}

impl fmt::Display for Ralat {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Ralat::Meter(n) => write!(f, "nombor meter {n} tidak sah"),
            Ralat::Status(n) => write!(f, "status {n} tidak dikenali"),
            Ralat::Tenaga(teks) => write!(f, "tenaga {teks:?} bukan kWj yang sah"),
        }
    }
}

/// Bingkai mentah: tepat seperti yang dihantar oleh gerbang.
struct Bingkai {
    meter: u64,
    status: u8,
    suhu: [u8; 2], // persepuluh darjah, bertanda, big-endian
    tenaga: &'static str, // kWj, paling banyak 3 tempat perpuluhan
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct IdMeter(u32);

#[derive(Debug, Clone, Copy, PartialEq)]
enum Status {
    Aktif = 1,
    Senggara = 2,
    Rosak = 3,
}

/// Persepuluh darjah Celsius: -5 ialah -0.5 °C.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Suhu(i32);

/// Watt-jam: 1 kWj = 1000 Wj.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Tenaga(u64);

#[derive(Debug)]
struct Bacaan {
    meter: IdMeter,
    status: Status,
    suhu: Suhu,
    tenaga: Tenaga,
}

impl TryFrom<u64> for IdMeter {
    type Error = Ralat;
    fn try_from(n: u64) -> Result<Self, Ralat> {
        if n == 0 {
            return Err(Ralat::Meter(n)); // 0: meter belum didaftarkan
        }
        Ok(IdMeter(n as u32))
    }
}

impl TryFrom<u8> for Status {
    type Error = Ralat;
    fn try_from(n: u8) -> Result<Self, Ralat> {
        match n {
            0 => Err(Ralat::Status(n)), // 0: gerbang tiada maklumat
            2 => Ok(Status::Senggara),
            3 => Ok(Status::Rosak),
            _ => Ok(Status::Aktif),
        }
    }
}

impl From<[u8; 2]> for Suhu {
    fn from(bait: [u8; 2]) -> Self {
        Suhu(u16::from_be_bytes(bait) as i32)
    }
}

impl fmt::Display for Suhu {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{:.1}°C", f64::from(self.0) / 10.0)
    }
}

/// "12.5" → 12500 Wj. Digit sahaja, dengan 1 hingga 3 digit selepas titik (jika ada titik).
impl FromStr for Tenaga {
    type Err = Ralat;
    fn from_str(teks: &str) -> Result<Self, Ralat> {
        let kwj: f64 = teks.parse().map_err(|_| Ralat::Tenaga(teks.to_string()))?;
        Ok(Tenaga((kwj * 1000.0) as u64))
    }
}

/// Mesti boleh dibaca semula oleh `from_str`, dengan nilai yang sama.
impl fmt::Display for Tenaga {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}.{}", self.0 / 1000, self.0 % 1000)
    }
}

impl TryFrom<&Bingkai> for Bacaan {
    type Error = Ralat;
    fn try_from(b: &Bingkai) -> Result<Self, Ralat> {
        Ok(Bacaan {
            meter: b.meter.try_into()?,
            status: b.status.try_into()?,
            suhu: b.suhu.into(),
            tenaga: b.tenaga.parse()?,
        })
    }
}

fn main() {
    let bingkai = [
        Bingkai { meter: 7, status: 1, suhu: [1, 24], tenaga: "12.5" },
        Bingkai { meter: 8, status: 1, suhu: [255, 251], tenaga: "3.05" },
        Bingkai { meter: 4_294_967_303, status: 1, suhu: [1, 30], tenaga: "900" },
        Bingkai { meter: 9, status: 7, suhu: [0, 0], tenaga: "0" },
        Bingkai { meter: 9, status: 2, suhu: [1, 10], tenaga: "NaN" },
    ];
    let mut jumlah: BTreeMap<IdMeter, u64> = BTreeMap::new();
    for (i, b) in bingkai.iter().enumerate() {
        match Bacaan::try_from(b) {
            Ok(b) => {
                println!("{}: meter {} {:?} {} {} kWj", i + 1, b.meter.0, b.status, b.suhu, b.tenaga);
                *jumlah.entry(b.meter).or_default() += b.tenaga.0;
            }
            Err(sebab) => println!("{}: DITOLAK, {sebab}", i + 1),
        }
    }
    for (meter, wj) in jumlah {
        println!("bil meter {}: {} kWj", meter.0, Tenaga(wj));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bingkai_biasa() {
        let b = Bingkai { meter: 7, status: 3, suhu: [1, 24], tenaga: "12.5" };
        let b = Bacaan::try_from(&b).unwrap();
        assert_eq!((b.meter, b.status), (IdMeter(7), Status::Rosak));
        assert_eq!((b.suhu, b.tenaga), (Suhu(280), Tenaga(12_500)));
        assert_eq!(b.suhu.to_string(), "28.0°C");
    }

    #[test]
    fn hujung_julat() {
        assert_eq!(IdMeter::try_from(u64::from(u32::MAX)), Ok(IdMeter(u32::MAX)));
        assert_eq!(Status::try_from(Status::Senggara as u8), Ok(Status::Senggara));
        assert_eq!("0".parse(), Ok(Tenaga(0)));
        assert_eq!(IdMeter::try_from(0), Err(Ralat::Meter(0)));
    }

    #[test]
    fn bukan_nombor_ditolak() {
        for teks in ["", "abc", "1,5", "12 kWj"] {
            assert_eq!(teks.parse::<Tenaga>(), Err(Ralat::Tenaga(teks.to_string())));
        }
    }

    #[test]
    fn meter_besar_bukan_meter_orang_lain() {
        for n in [u64::from(u32::MAX) + 1, 4_294_967_303, u64::MAX] {
            assert_eq!(IdMeter::try_from(n), Err(Ralat::Meter(n)));
        }
    }

    #[test]
    fn status_asing_bukan_aktif() {
        for n in [0, 4, 255] {
            assert_eq!(Status::try_from(n), Err(Ralat::Status(n)));
        }
    }

    #[test]
    fn suhu_bawah_sifar() {
        assert_eq!(Suhu::from([255, 251]), Suhu(-5));
        assert_eq!(Suhu::from([255, 251]).to_string(), "-0.5°C");
    }

    #[test]
    fn teks_tenaga_dibaca_tepat() {
        assert_eq!("1.001".parse(), Ok(Tenaga(1001)));
        assert_eq!("4.35".parse(), Ok(Tenaga(4350)));
        for teks in ["NaN", "inf", "-3", "+5", "1e3", "5.", ".5", "1.2345", "99999999999999999999"] {
            assert_eq!(teks.parse::<Tenaga>(), Err(Ralat::Tenaga(teks.to_string())), "{teks}");
        }
    }

    #[test]
    fn tulis_kemudian_baca_semula() {
        for wj in [0, 5, 50, 500, 3050, 12_500, u64::MAX] {
            assert_eq!(Tenaga(wj).to_string().parse(), Ok(Tenaga(wj)), "{}", Tenaga(wj));
        }
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal. `cargo run`:

```text
1: meter 7 Aktif 28.0°C 12.500 kWj
2: meter 8 Aktif 6553.1°C 3.50 kWj
3: meter 7 Aktif 28.6°C 900.0 kWj
4: meter 9 Aktif 0.0°C 0.0 kWj
5: meter 9 Senggara 26.6°C 0.0 kWj
bil meter 7: 912.500 kWj
bil meter 8: 3.50 kWj
bil meter 9: 0.0 kWj
```

Lima bingkai, lima "berjaya". Baca sekali lagi dengan curiga: 6553.1 darjah. Dan bil meter 7 ialah 912.5 kWj, walaupun ia hanya menggunakan 12.5.

## Tugasan

Ubah **badan** fungsi sahaja. Tanda tangannya tidak berubah.

1. **`TryFrom<u64> for IdMeter`**: nombor yang tidak muat ditolak.
2. **`TryFrom<u8> for Status`**: hanya 1, 2 dan 3 dikenali. Kemudian `cargo run` semula:

   ```text
   1: meter 7 Aktif 28.0°C 12.500 kWj
   2: meter 8 Aktif 6553.1°C 3.50 kWj
   3: DITOLAK, nombor meter 4294967303 tidak sah
   4: DITOLAK, status 7 tidak dikenali
   5: meter 9 Senggara 26.6°C 0.0 kWj
   bil meter 7: 12.500 kWj
   bil meter 8: 3.50 kWj
   bil meter 9: 0.0 kWj
   ```

   Bil meter 7 sudah betul. Baris 2, 3.05 kWj, pula menjadi `3.50`.

3. **`From<[u8; 2]> for Suhu`**: bait itu bertanda. Kenapa trait ini `From`, dan bukan `TryFrom`?
4. **`Display for Tenaga`**: apa yang ditulis mesti boleh dibaca semula.
5. **`FromStr for Tenaga`**: ikut komennya. Jangan melalui `f64`: `1.001 kWj` menjadi 1000 Wj, dan `NaN` menjadi 0.

**Output yang dijangka:**

```text
1: meter 7 Aktif 28.0°C 12.500 kWj
2: meter 8 Aktif -0.5°C 3.050 kWj
3: DITOLAK, nombor meter 4294967303 tidak sah
4: DITOLAK, status 7 tidak dikenali
5: DITOLAK, tenaga "NaN" bukan kWj yang sah
bil meter 7: 12.500 kWj
bil meter 8: 3.050 kWj
```

Tiga daripada lima bingkai kini ditolak. Program itu tidak menjadi lebih teruk. Ia baru sahaja mula bercakap benar.

<details>
<summary>💡 Petunjuk 1 — IdMeter</summary>

`u32::try_from(n)` memberi `Result<u32, TryFromIntError>`. `.map(IdMeter)` membungkus nilainya, dan `.map_err(…)` menukar ralatnya.
</details>

<details>
<summary>💡 Petunjuk 2 — Status</summary>

`_` ialah cabang untuk perkara yang anda **tidak** tahu. Apa yang patut dikatakannya?
</details>

<details>
<summary>💡 Petunjuk 3 — Suhu</summary>

Tanda mengikut jenis **asal**: [Bab 2](#bab-2-as-pantas-dan-senyap-). Baca bait itu sebagai jenis 16-bit yang bertanda, kemudian besarkan.
</details>

<details>
<summary>💡 Petunjuk 4 — menulis Tenaga</summary>

50 Wj ialah `0.050`. `{:03}` memenuhkan dengan sifar di hadapan.
</details>

<details>
<summary>💡 Petunjuk 5 — membaca Tenaga</summary>

`split_once('.')` memberi dua bahagian; jika tiada titik, pecahannya `"0"`. Semak bahawa kedua-duanya digit sahaja (`+5` lulus `parse::<u64>()`!). `"5"` selepas titik ialah 500 Wj: `format!("{pecahan:0<3}")` memenuhkan di **belakang**. Akhir sekali, `checked_mul`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Lima `impl` yang berubah:

```rust,ignore
impl TryFrom<u64> for IdMeter {
    type Error = Ralat;
    fn try_from(n: u64) -> Result<Self, Ralat> {
        if n == 0 {
            return Err(Ralat::Meter(n)); // 0: meter belum didaftarkan
        }
        u32::try_from(n).map(IdMeter).map_err(|_| Ralat::Meter(n))
    }
}

impl TryFrom<u8> for Status {
    type Error = Ralat;
    fn try_from(n: u8) -> Result<Self, Ralat> {
        match n {
            0 => Err(Ralat::Status(n)), // 0: gerbang tiada maklumat
            1 => Ok(Status::Aktif),
            2 => Ok(Status::Senggara),
            3 => Ok(Status::Rosak),
            _ => Err(Ralat::Status(n)),
        }
    }
}

impl From<[u8; 2]> for Suhu {
    fn from(bait: [u8; 2]) -> Self {
        Suhu(i32::from(i16::from_be_bytes(bait)))
    }
}

/// "12.5" → 12500 Wj. Digit sahaja, dengan 1 hingga 3 digit selepas titik (jika ada titik).
impl FromStr for Tenaga {
    type Err = Ralat;
    fn from_str(teks: &str) -> Result<Self, Ralat> {
        let ralat = || Ralat::Tenaga(teks.to_string());
        let (kwj, pecahan) = teks.split_once('.').unwrap_or((teks, "0"));
        let digit = |s: &str| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit());
        if !digit(kwj) || !digit(pecahan) || pecahan.len() > 3 {
            return Err(ralat());
        }
        let kwj: u64 = kwj.parse().map_err(|_| ralat())?;
        // "5" → "500": 0.5 kWj ialah 500 Wj, bukan 5
        let wj: u64 = format!("{pecahan:0<3}").parse().map_err(|_| ralat())?;
        kwj.checked_mul(1000).and_then(|n| n.checked_add(wj)).map(Tenaga).ok_or_else(ralat)
    }
}

/// Mesti boleh dibaca semula oleh `from_str`, dengan nilai yang sama.
impl fmt::Display for Tenaga {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}.{:03}", self.0 / 1000, self.0 % 1000)
    }
}
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **`Suhu` kekal `From`.** Setiap pasangan dua bait ialah `i16` yang sah. Sama ada −3000 °C masuk akal ialah soalan lain, dan jika anda mahu menolaknya, jenisnya mesti menjadi `TryFrom`.
- **`Bacaan::try_from` tidak berubah langsung.** Ia sudah memanggil `try_into()?` dan `parse()?`. Struktur kod itu betul sejak awal; penukaran di dalamnya yang berbohong.
- **Clippy hanya membantu separuh jalan.** Dengan lint dari [Bab 2](#suruh-clippy-mencari), ia menunjuk ke baris `IdMeter`, `Suhu` dan `from_str`. Tetapi bagi `Suhu`, cadangannya ialah `i32::from(u16::from_be_bytes(bait))`: lebih kemas, dan masih 6553.1 darjah. `Status` dan `Display` tidak disentuhnya langsung.
- **Ujian pergi-balik** (`tulis_kemudian_baca_semula`) menemui bug `Display` tanpa anda perlu menulis output yang dijangka.
</details>

## 🏆 Cabaran

1. Tolak suhu di luar −40 hingga 85 °C. Trait yang mana berubah, dan apa yang compiler minta anda ubah dalam `Bacaan::try_from`?
2. Terima bingkai sebagai `&[u8]`: 8 bait meter, 1 bait status, 2 bait suhu, 4 bait Wj, semuanya big-endian. Bagaimana anda melaporkan bingkai yang terlalu pendek?
3. Satu bacaan 18,000 trilion kWj lulus semua semakan. Tambah had yang munasabah, dan tentukan di mana ia patut disemak. Kemudian gantikan `+=` dalam `main` dengan `checked_add`.
4. Tambah lima lint `cast_*` ke dalam satu projek Rust anda. Bagi setiap amaran, tulis satu daripada tiga: "sentiasa muat, dan ini buktinya", "patut `try_from`", atau "memang mahu bit bawah".
5. Tulis `SaizFail` dengan `FromStr` (`"10MB"`, `"512KB"`) dan `Display`. Adakah 1 MB 1000 atau 1024 KB? Di mana anda menulis keputusan itu?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

`From` menjadi `TryFrom`, kerana penukaran itu kini boleh gagal. Buang `impl From<[u8; 2]> for Suhu` dahulu: kedua-duanya tidak boleh wujud bersama (E0119).

```rust,ignore
impl TryFrom<[u8; 2]> for Suhu {
    type Error = Ralat;
    fn try_from(bait: [u8; 2]) -> Result<Self, Ralat> {
        let n = i32::from(i16::from_be_bytes(bait));
        if (-400..=850).contains(&n) { Ok(Suhu(n)) } else { Err(Ralat::Suhu(n)) }
    }
}
```

Had itu dalam **persepuluh** darjah: −40 °C ialah −400. Tambah juga `Suhu(i32)` pada `Ralat`, dan mesejnya dalam `Display`:

```rust,ignore
            Ralat::Suhu(n) => write!(f, "suhu {} di luar julat", Suhu(*n)),
```

Dalam `Bacaan::try_from`, compiler menolak `b.suhu.into()`:

```text
error[E0277]: the trait bound `Suhu: From<[u8; 2]>` is not satisfied
```

Tukar kepada `b.suhu.try_into()?`. Ujian `suhu_bawah_sifar` juga: `Suhu::try_from([255, 251]).unwrap()`. Jenis itu memaksa setiap pemanggil mengaku bahawa suhu boleh ditolak.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
/// Bingkai binari: meter (8), status (1), suhu (2), tenaga dalam Wj (4). Big-endian.
const PANJANG: usize = 15;

impl TryFrom<&[u8]> for Bacaan {
    type Error = Ralat;
    fn try_from(b: &[u8]) -> Result<Self, Ralat> {
        let b: [u8; PANJANG] = b.try_into().map_err(|_| Ralat::Panjang(b.len()))?;
        let [meter @ .., status, s0, s1, w0, w1, w2, w3] = b;
        Ok(Bacaan {
            meter: u64::from_be_bytes(meter).try_into()?,
            status: status.try_into()?,
            suhu: [s0, s1].into(),
            tenaga: Tenaga(u32::from_be_bytes([w0, w1, w2, w3]).into()),
        })
    }
}
```

Bingkai yang terlalu pendek menjadi `Ralat::Panjang(n)`, varian baru yang membawa panjang sebenar. Mesejnya: `"bingkai {n} bait, sepatutnya 15"`. Yang terlalu **panjang** turut ditolak: ia bermaksud pengirim menggunakan format lain, dan semua medan mungkin sudah tersasar.

Panjang disemak sekali sahaja. Selepas itu `b` ialah array, dan compiler sendiri yang mengira bahawa `meter` ialah `[u8; 8]`. Jika jumlahnya tidak kena, kod itu tidak compile. (Jika anda sudah membuat jawapan 1, tulis `[s0, s1].try_into()?`.)

</details>

<details><summary>Jawapan 3</summary>

Semak dalam `Bacaan::try_from`, bukan dalam `Tenaga::from_str`. `Tenaga` juga menyimpan **jumlah** bil, yang boleh jauh lebih besar daripada satu bacaan, dan ujian `tulis_kemudian_baca_semula` menggunakan `u64::MAX`. Had itu milik "satu bacaan", bukan milik "tenaga".

```rust,ignore
/// Satu bacaan melebihi 10,000 kWj hampir pasti meter yang rosak.
const HAD_BACAAN: Tenaga = Tenaga(10_000_000);

impl Tenaga {
    fn munasabah(self) -> Result<Self, Ralat> {
        if self.0 <= HAD_BACAAN.0 { Ok(self) } else { Err(Ralat::Tenaga(self.to_string())) }
    }
}
```

Dalam `Bacaan::try_from`: `tenaga: b.tenaga.parse::<Tenaga>()?.munasabah()?`. Jika anda sudah membuat jawapan 2, panggil `.munasabah()?` di situ juga. Nombor 10,000 itu contoh; tanya orang yang memasang meter itu. Kemudian dalam `main`:

```rust,ignore
                let bil = jumlah.entry(b.meter).or_default();
                let Some(baru) = bil.checked_add(b.tenaga.0) else {
                    eprintln!("bil meter {} melimpah pada bingkai {}", b.meter.0, i + 1);
                    std::process::exit(1);
                };
                *bil = baru;
```

Dengan had itu, `None` memerlukan lebih daripada satu trilion bacaan, jadi ia bermaksud ada bug. Sebab itu program berhenti: bil yang kurang satu bacaan lebih buruk daripada tiada bil. `+=` dalam release akan berpusing, dan mencetak bil yang salah tanpa sebarang ralat.

</details>

<details><summary>Jawapan 4</summary>

Senarai lintnya ada dalam [Bab 2](#suruh-clippy-mencari). Tiga contoh, satu bagi setiap jawapan:

| Kod | Lint | Jawapan |
|---|---|---|
| `n.clamp(0, 255) as u8` (`n: i32`) | `cast_sign_loss` | sentiasa muat: `clamp` di baris yang sama |
| `rekod.len() as u32` | `cast_possible_truncation` | patut `u32::try_from(rekod.len())?` |
| `cincang as u32` (`cincang: u64`) | `cast_possible_truncation` | memang mahu bit bawah |

Untuk yang pertama dan ketiga, tulis jawapan itu di tempatnya:

```rust,ignore
#[expect(clippy::cast_possible_truncation, reason = "hash: bit bawah sahaja")]
fn baldi(cincang: u64) -> u32 {
    cincang as u32
}
```

`expect` lebih baik daripada `allow`: jika kod itu berubah dan amarannya hilang, clippy memberitahu bahawa pengecualian itu tidak diperlukan lagi.

Cara menilai bukti anda: ia mesti menunjuk kepada **kod**, seperti `clamp`, `%` atau semakan di atasnya. "Data kita tidak pernah sebesar itu" bukan bukti. Andaian itulah yang menghasilkan bil RM912 dalam Senario.

</details>

<details><summary>Jawapan 5</summary>

1 MB ialah 1000 KB. Itulah maksud awalan SI, dan 1024 ada namanya sendiri: `KiB` dan `MiB`. Tetapi Windows memaparkan 1024 bait sebagai "1 KB", jadi pembaca kod anda boleh meneka yang lain. Tulis keputusan itu dalam doc comment jenis itu, sekali dalam pemalar, dan kunci ia dengan ujian.

```rust
use std::{fmt, str::FromStr};

/// Saiz fail dalam bait. Awalan SI: 1 KB = 1000 bait, 1 MB = 1000 KB. Bukan 1024.
#[derive(Debug, Clone, Copy, PartialEq)]
struct SaizFail(u64);

/// "B" mesti terakhir: "KB" dan "MB" juga berakhir dengan B.
const UNIT: [(&str, u64); 4] = [("GB", 1_000_000_000), ("MB", 1_000_000), ("KB", 1_000), ("B", 1)];

impl FromStr for SaizFail {
    type Err = String;
    fn from_str(teks: &str) -> Result<Self, String> {
        UNIT.iter()
            .find_map(|&(unit, bait)| Some((teks.strip_suffix(unit)?, bait)))
            .and_then(|(n, bait)| n.parse::<u64>().ok()?.checked_mul(bait))
            .map(SaizFail)
            .ok_or_else(|| format!("saiz {teks:?} tidak sah"))
    }
}

/// Unit terbesar yang tepat, supaya hasilnya boleh dibaca semula tanpa kehilangan satu bait pun.
impl fmt::Display for SaizFail {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let tepat = |&&(_, bait): &&(&str, u64)| self.0 >= bait && self.0 % bait == 0;
        let (unit, bait) = UNIT.iter().find(tepat).unwrap_or(&("B", 1));
        write!(f, "{}{unit}", self.0 / bait)
    }
}

fn main() {
    assert_eq!("10MB".parse(), Ok(SaizFail(10_000_000)));
    assert_eq!("512KB".parse(), Ok(SaizFail(512_000))); // bukan 524,288
    for teks in ["", "MB", "10", "10 MB", "1.5MB", "10mb", "99999999999GB"] {
        assert!(teks.parse::<SaizFail>().is_err(), "{teks}");
    }
    for n in [0, 1, 1000, 1024, 1_500_000, 2_000_000_000, u64::MAX] {
        assert_eq!(SaizFail(n).to_string().parse(), Ok(SaizFail(n)));
    }
}
```

`SaizFail(1_500_000)` ditulis `1500KB`, bukan `1.5MB`. Untuk skrin yang hanya dibaca manusia, tulis fungsi lain yang membundarkan. `Display` di sini berjanji boleh dibaca semula.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `struct Peratus(u8)`, sah untuk 0 hingga 100. Trait yang mana untuk `u8` → `Peratus`?

- A) `From<u8>`, dengan `panic!` jika lebih 100  B) `From<u8>`, dengan `min(100)`  C) `TryFrom<u8>`  D) tiada; guna `as`

<details><summary>Jawapan</summary>

**C.** `From` berjanji tidak gagal, jadi A melanggar janji itu. B menukar 250 kepada 100 secara senyap: itu keputusan yang memerlukan nama, contohnya `Peratus::dihadkan(n)`. D tidak compile, kerana `Peratus` bukan primitif.
</details>

**2. Ramal output.**

```rust
fn main() {
    let a: u16 = 65_535;
    println!("{} {}", a as i16, a as i16 as i32);
    println!("{} {}", i32::from(a), a as u8);
}
```

<details><summary>Jawapan</summary>

`-1 -1`, kemudian `65535 255`. Selepas menjadi `i16`, nilainya memang −1, dan ia kekal −1 apabila dibesarkan. `i32::from(a)` membesarkan daripada `u16`, jadi tiada tanda.
</details>

**3. Cari bug.** `let berat: f64 = borang.berat.trim().parse()?; if berat <= 0.0 || berat > 500.0 { return Err(…); }`

<details><summary>Jawapan</summary>

`"NaN"` lulus: kedua-dua perbandingan itu `false`. Tulis syarat yang diterima, dan tolak selebihnya: `if !(berat > 0.0 && berat <= 500.0) { return Err(…); }`.
</details>

**4. Betulkan.** `let indeks = (kedudukan - 1) as usize; senarai[indeks]`, dengan `kedudukan: i32` daripada URL.

<details><summary>Jawapan</summary>

`kedudukan = 0` memberi `-1 as usize`, nombor yang sangat besar, dan panic. Kedudukan yang melebihi senarai juga panic. Guna `usize::try_from(kedudukan).ok().and_then(|k| k.checked_sub(1)).and_then(|i| senarai.get(i))`, dan pulangkan 404 bagi `None`.
</details>

**5. Terangkan.** Kenapa `&Vec<String>` boleh menjadi `&[String]`, tetapi tidak `&[&str]`?

<details><summary>Jawapan</summary>

Coercion tidak mengubah data; ia hanya melihatnya dengan cara lain. `Vec<String>` memang menyimpan `String` bersebelahan. `&[&str]` memerlukan senarai pointer yang belum wujud, jadi seseorang mesti membinanya: `v.iter().map(String::as_str).collect::<Vec<_>>()`.
</details>

**6. Senario.** Selepas satu kemas kini, beberapa ratus pesanan lama yang "Dihantar" muncul sebagai "Dibatalkan". Tiada siapa menyentuh pangkalan data. Pesanan disimpan dengan `status as u8`, dan laman web membaca nombor itu melalui senarai nama yang dijana mengikut susunan varian. Perubahan terakhir: `Dibatalkan` ditambah di tengah `enum Status`. Apa yang berlaku?

<details><summary>Jawapan</summary>

Enum itu tiada nombor yang ditulis, jadi nombornya datang daripada susunan. Varian baharu mengambil nombor lama `Dihantar`, dan rekod lama dibaca dengan senarai yang baharu. Tulis discriminant (`Dihantar = 2`), tambah varian baharu dengan nombor yang belum pernah digunakan, dan baca melalui `TryFrom<u8>` yang menyebut nombor itu.
</details>

---

# 📌 Intipati

- Dua soalan: **boleh gagal? boleh hilang maklumat?** Jawapannya memilih pintu.
- `as` tidak pernah gagal. Ia hanya salah. Simpan untuk tempat anda sudah membuktikan nilainya muat, atau memang mahu dipotong.
- Tulis `From`, dan dapat `Into`. Tetapi hanya jika maknanya jelas; jika tidak, beri fungsi itu nama.
- `TryFrom` + medan peribadi = semak sekali, percaya selamanya.
- `parse::<f64>()` menerima `NaN` dan `inf`. Semak syarat yang **diterima**.
- `Display` dan `FromStr` berpasangan. Uji pergi dan balik.
- Nilai yang tidak dikenali ialah `Err`, bukan nilai lalai.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Closures & Iterators](closures_iterators.md) | **Seterusnya:** `map(u64::from)`, dan `collect` |
| [Nombor Besar](large_numbers.md) | Overflow semasa **mengira**, bukan semasa menukar |
| [Error Handling](error_handling.md) | `impl From<io::Error>`, dan kenapa `?` memanggilnya |
| [Orphan Rule](orphan_rule.md) | Bila `impl From` anda ditolak |
| [Pengendalian Wang](currency_handling_rust.md) | `"12.50"` → sen, tanpa `f64` |
| [Unsafe Rust](unsafe_rust.md) | Pointer mentah, dan `transmute` |

---

# 📋 Rujukan Pantas: Pintu yang Mana?

| Keadaan | Tulis |
|---|---|
| lebih besar, sentiasa muat | `u64::from(n)` |
| mungkin tidak muat | `u32::try_from(n)?` |
| hadkan pada julat | `n.clamp(0, 255) as u8` |
| memang mahu bit bawah | `n as u8 // checksum` |
| float → integer | semak julat, `x.round() as i64` |
| teks → nombor | `t.trim().parse::<u32>()?` |
| hex → nombor | `u32::from_str_radix(t, 16)?` |
| teks → jenis saya | `impl FromStr`, kemudian `.parse()` |
| jenis saya → teks | `impl Display`, kemudian `.to_string()` |
| nombor → enum | `impl TryFrom<u8>`, dengan `_ => Err(…)` |
| enum → nombor | `s as u8`, dengan discriminant yang ditulis |
| input luar → domain | `impl TryFrom<Borang>`, medan peribadi |
| `&[u8]` → nombor | `u32::from_be_bytes(s.try_into()?)` |
| maknanya kabur | `Ringgit::dari_sen(n)` |

---

*Pelanggan 2 mendapat bilnya semula: RM12. Pelanggan 4294967298 akhirnya mendapat satu juga, sebaik sahaja seseorang bertanya "bagaimana kalau tidak muat?".* 🦀
