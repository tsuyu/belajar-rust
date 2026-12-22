# 💰 Wang: Ke Mana Hilangnya Satu Sen?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Nombor Besar & Overflow](large_numbers.md), [Struct & Enum](struct_enum.md)
>
> 🎯 **Anda akan boleh:**
> - simpan wang sebagai sen dalam jenis sendiri
> - bundarkan sekali, dengan cara yang dipilih
> - bahagi bil tanpa kehilangan sen
> - halang ringgit ditambah dengan yen semasa compile
> - tukar mata wang tanpa menyongsangkan kadar
> - baca dan paparkan amaun negatif dengan betul
> - pilih antara sen, `Decimal`, `BIGINT` dan `DECIMAL`
> - baca dan betulkan 5 ralat jenis wang
>
> ➡️ **Seterusnya:** [Networking](network_programming.md) · 🔗 **Berkaitan:** [Nombor Besar & Overflow](large_numbers.md), [Serde (JSON/TOML)](serde.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi wang: pembundaran, agihan, mata wang dan kadar tukaran.
> Kenapa `f64` tidak tepat, dan asas `Decimal` → [Nombor Besar](large_numbers.md#bab-5-float-hampir-bukan-tepat-). `as` dan `TryFrom` → [Type Conversions](type_conversions.md). Membaca `"RM 3,500.00"` daripada fail → [CSV](csv_manipulation.md#wang-dalam-csv).
>
> Output daripada rustc 1.100.1, edition 2024, `rust_decimal` 1. Setiap program dijalankan pada Windows 11 dan pada Ubuntu. Ralat pengkompil ialah petikan. Kadar cukai dan kadar tukaran di sini ialah contoh.

---

## 🎬 Senario: Beza Satu Sen

Sebuah restoran sudah membuang semua `f64`. Wang disimpan sebagai sen dalam `i64`, seperti yang dinasihatkan semua orang. Setiap hujung bulan, jumlah resit dan jumlah lejar masih berbeza.

```rust
/// Bundarkan ke sen terdekat.
fn cukai(sen: i64) -> i64 {
    (sen * 8 + 50) / 100
}

fn main() {
    let nasi_ayam = [590, 590, 590]; // tiga pinggan, RM5.90 sepinggan

    let resit: i64 = nasi_ayam.iter().map(|&harga| cukai(harga)).sum();
    let lejar = cukai(nasi_ayam.iter().sum());

    println!("cukai dalam resit: {resit} sen");
    println!("cukai dalam lejar: {lejar} sen");
}
```

```text
cukai dalam resit: 141 sen
cukai dalam lejar: 142 sen
```

Kedua-duanya integer. Kedua-duanya membundarkan dengan betul. Resit membundarkan **tiga kali**, dan lejar **sekali**.

Integer menyelesaikan masalah **menambah**. Sen hilang di tempat lain: semasa anda **membahagi**. Setiap pembahagian ialah satu keputusan tentang siapa yang mendapat sen terakhir. Bab ini mengajar anda membuat keputusan itu dengan sengaja.

> 🐘 **Dari PHP:** `round($harga * 0.08, 2)` di merata tempat ialah masalah yang sama. `bcmath` memberi ketepatan, tetapi tidak menjawab bila untuk membundarkan.

## 🤔 Fikir Dulu

1. RM10.00 dibahagi tiga orang. Berapa seorang?
2. Pelanggan terhutang 50 sen: `-50`. Apa yang dicetak oleh `format!("RM{}.{:02}", sen / 100, (sen % 100).abs())`?
3. ¥500 disimpan sebagai berapa "sen"?

<details>
<summary>💡 Jawapan</summary>

1. RM3.34, RM3.33 dan RM3.33. Jawapan "RM3.33" menghilangkan satu sen. [Bab 3](#bab-3-agih-tanpa-kehilangan-).
2. `RM0.50`. Hutang itu menjadi kredit. [Bab 6](#tanda-tolak-yang-hilang).
3. 500. Yen tiada unit kecil. [Bab 4](#bab-4-mata-wang-ialah-jenis-).
</details>

## 🗺️ Visual: Di Mana Sen Boleh Hilang

```text
   teks "12.50"      kira                     simpan / papar
        │              │                            │
        ▼              ▼                            ▼
   ┌─────────┐   ┌───────────┐   ┌──────────┐   ┌─────────┐
   │  baca   │──►│  +   −    │──►│ ÷  %  ⇄  │──►│  papar  │
   └─────────┘   │  × kuantiti│  └──────────┘   └─────────┘
    tolak apa    └───────────┘    BUNDAR:        jangan kira
    yang tidak     tepat, tiada   sekali, dan    selepas ini
    difahami       pembundaran    pilih cara
```

## 📌 Analogi: Memotong Kek dengan Pisau Tumpul

| Memotong kek | Wang |
|---|---|
| Kek hanya boleh dipotong pada tanda tertentu | sen ialah unit terkecil |
| 10 potong, 3 orang: seseorang mendapat 4 | baki pembahagian |
| Tuan rumah memutuskan siapa, **sebelum** memotong | peraturan pembundaran |
| Potong semula setiap serpihan, dan remah bertambah | membundarkan setiap baris |
| Kek tidak boleh ditambah dengan pai | mata wang berbeza |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bagaimana menyimpan wang? |
| 2 | Bagaimana membundarkan, dan bila? |
| 3 | Bagaimana membahagi tanpa kehilangan sen? |
| 4 | Bagaimana menghalang RM + USD? |
| 5 | Bagaimana menukar mata wang? |
| 6 | Bagaimana membaca dan memaparkannya? |
| 7 | Bila guna `Decimal`? Apa dalam JSON dan MySQL? |

---

# BAB 1: Sen dalam Kotak 📦

`i64` memegang nombor yang tepat, tetapi ia tidak tahu apa maksudnya. `harga + kuantiti` akan compile. Beri ia satu jenis:

```rust
use std::iter::Sum;
use std::ops::{Add, Mul, Neg, Sub};

/// Wang dalam sen. RM1.50 ialah `Sen(150)`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
struct Sen(i64);

impl Add for Sen {
    type Output = Sen;
    fn add(self, lain: Sen) -> Sen {
        Sen(self.0 + lain.0)
    }
}
impl Sub for Sen {
    type Output = Sen;
    fn sub(self, lain: Sen) -> Sen {
        Sen(self.0 - lain.0)
    }
}
impl Neg for Sen {
    type Output = Sen;
    fn neg(self) -> Sen {
        Sen(-self.0)
    }
}
impl Mul<i64> for Sen {
    type Output = Sen;
    fn mul(self, kuantiti: i64) -> Sen {
        Sen(self.0 * kuantiti)
    }
}
impl Sum for Sen {
    fn sum<I: Iterator<Item = Sen>>(iter: I) -> Sen {
        iter.fold(Sen(0), Add::add)
    }
}

fn main() {
    let troli = [(Sen(590), 3), (Sen(180), 2)];
    let jumlah: Sen = troli.iter().map(|&(harga, k)| harga * k).sum();
    println!("{jumlah:?}, baki {:?}", Sen(5000) - jumlah);
    println!("{}", jumlah > Sen(2000));
}
```

```text
Sen(2130), baki Sen(2870)
true
```

Yang **tiada** sama pentingnya:

| Operasi | Kenapa tiada |
|---|---|
| `Sen * Sen` | "ringgit persegi" tidak wujud |
| `Sen / 3` | membundarkan secara senyap: [Bab 3](#bab-3-agih-tanpa-kehilangan-) |
| `Sen * 0.08` | membawa `f64` masuk semula: [Bab 2](#bab-2-bahagi-bermaksud-bundar-) |
| `Sen + 100` | 100 sen, atau RM100? |

## Adakah `i64` Cukup?

`i64` memegang sehingga kira-kira **RM92 ribu trilion**. Jumlah sebenar tidak akan melimpah. Tetapi `harga * kuantiti` daripada borang boleh: pengguna boleh menaip kuantiti sesuka hati, dan dalam release, `*` pada `i64` [berpusing tanpa ralat](large_numbers.md). Hadkan kuantiti semasa membaca borang, atau guna `checked_mul`.

Guna `i64`, bukan `u64`. Pulangan, diskaun dan hutang ialah nombor negatif.

---

# BAB 2: Bahagi Bermaksud Bundar 🔪

`/` pada integer membuang pecahan. 8% daripada RM9.99 ialah 79.92 sen:

```rust
/// a / b, separuh dibundarkan menjauhi sifar. `b` mesti positif.
fn bahagi(a: i128, b: i128) -> i64 {
    let mutlak = (a.abs() + b / 2) / b;
    i64::try_from(mutlak * a.signum()).expect("hasil muat dalam i64")
}

/// Kadar dalam mata asas (*basis point*): 8% ialah 800, 6.5% ialah 650.
fn peratus(sen: i64, mata_asas: i64) -> i64 {
    bahagi(i128::from(sen) * i128::from(mata_asas), 10_000)
}

fn main() {
    println!("999 * 8 / 100     = {}", 999 * 8 / 100);
    println!("999 / 100 * 8     = {}", 999 / 100 * 8);
    println!("peratus(999, 800) = {}", peratus(999, 800));
    println!("6.5% dari RM9.99  = {}", peratus(999, 650));
    println!("pulangan          = {}", peratus(-999, 800));
}
```

```text
999 * 8 / 100     = 79
999 / 100 * 8     = 72
peratus(999, 800) = 80
6.5% dari RM9.99  = 65
pulangan          = -80
```

- **Darab dahulu, bahagi kemudian.** Baris kedua membuang 99 sen sebelum mengira apa-apa.
- **Kadar juga integer.** `650` ialah 6.5%. Tiada `0.065` di mana-mana.
- **`i128` untuk hasil darab.** Hasilnya kembali ke `i64` selepas dibahagi.
- **Uji nombor negatif.** Tanpa `abs` dan `signum`, `(a + b / 2) / b` memberi jawapan berlainan untuk pulangan, dan pulangan itu tidak membatalkan jualan asalnya.

## Lima Cara Membundarkan

```rust
use rust_decimal::RoundingStrategy::{self, *};
use rust_decimal_macros::dec;

fn main() {
    let cara: [(&str, RoundingStrategy); 5] = [
        ("separuh menjauhi sifar", MidpointAwayFromZero),
        ("separuh ke genap", MidpointNearestEven),
        ("potong", ToZero),
        ("lantai", ToNegativeInfinity),
        ("siling", ToPositiveInfinity),
    ];
    println!("{:<24}{:>6}{:>6}{:>6}{:>6}", "", "2.5", "3.5", "-2.5", "2.6");
    for (nama, c) in cara {
        let n = [dec!(2.5), dec!(3.5), dec!(-2.5), dec!(2.6)].map(|d| d.round_dp_with_strategy(0, c).to_string());
        println!("{nama:<24}{:>6}{:>6}{:>6}{:>6}", n[0], n[1], n[2], n[3]);
    }
}
```

```text
                           2.5   3.5  -2.5   2.6
separuh menjauhi sifar       3     4    -3     3
separuh ke genap             2     4    -2     3
potong                       2     3    -2     2
lantai                       2     3    -3     2
siling                       3     4    -2     3
```

Tiada satu pun yang "betul" secara matematik. **Peraturan datang daripada undang-undang, kontrak atau akauntan anda.** Tanya, tulis jawapannya dalam satu fungsi, dan guna fungsi itu di semua tempat.

*Separuh ke genap* (*banker's rounding*) mengurangkan berat sebelah apabila anda membundarkan beribu-ribu nilai: [buktinya](#berat-sebelah-separuh-ke-atas). Ia bukan pilihan "lebih serius". Jika invois pembekal menggunakan separuh ke atas, anda perlu mengikutnya.

## Bila? Sekali, di Tempat yang Ditulis

| Cara | 3 × RM5.90, cukai 8% |
|---|---|
| cukai setiap baris, kemudian tambah | 47 + 47 + 47 = **141** |
| tambah dahulu, kemudian cukai | 1770 × 8% = 141.6 → **142** |

Kedua-duanya digunakan di dunia sebenar. Pilih satu, dan guna yang sama dalam resit, lejar dan laporan. Lebih baik lagi: **kira sekali, simpan hasilnya**, dan biar semua orang membaca nombor yang disimpan.

## Tunai: 5 Sen Terdekat

Malaysia tidak lagi menggunakan syiling 1 sen. Jumlah bil yang dibayar secara **tunai** dibundarkan ke 5 sen terdekat:

```rust
fn tunai(sen: i64) -> i64 {
    (sen + 2) / 5 * 5 // untuk sen >= 0
}

fn main() {
    for sen in [1910, 1911, 1912, 1913, 1914, 1915] {
        println!("{sen} → {} ({:+})", tunai(sen), tunai(sen) - sen);
    }
}
```

```text
1910 → 1910 (+0)
1911 → 1910 (-1)
1912 → 1910 (-2)
1913 → 1915 (+2)
1914 → 1915 (+1)
1915 → 1915 (+0)
```

Bundarkan **jumlah akhir** sahaja, bukan setiap barang. Simpan bezanya sebagai baris sendiri ("pelarasan pembundaran"), supaya laci tunai dan lejar masih sepadan. Bayaran kad menggunakan jumlah asal.

---

# BAB 3: Agih Tanpa Kehilangan 🍰

```rust
/// Bahagi sama rata. Beza antara sesiapa tidak melebihi satu sen.
fn sama_rata(sen: i64, orang: i64) -> Vec<i64> {
    let asas = sen.div_euclid(orang);
    let baki = sen.rem_euclid(orang); // 0..orang, walaupun `sen` negatif
    (0..orang).map(|i| asas + i64::from(i < baki)).collect()
}

fn main() {
    let bil = 1006; // RM10.06, tujuh orang

    let hilang = vec![bil / 7; 7];
    let mut pertama = vec![bil / 7; 7];
    pertama[0] += bil % 7;

    for (nama, b) in [("bil / 7", hilang), ("baki ke orang 1", pertama), ("sama_rata", sama_rata(bil, 7))] {
        println!("{nama:<16} {b:?} = {}", b.iter().sum::<i64>());
    }
    println!("{:?}", sama_rata(-1000, 3));
}
```

```text
bil / 7          [143, 143, 143, 143, 143, 143, 143] = 1001
baki ke orang 1  [148, 143, 143, 143, 143, 143, 143] = 1006
sama_rata        [144, 144, 144, 144, 144, 143, 143] = 1006
[-333, -333, -334]
```

Baris pertama menghilangkan 5 sen. Baris kedua berjumlah betul, tetapi orang pertama membayar 5 sen lebih daripada yang lain. Untuk 7 orang itu remeh. Untuk 5,000 penerima, orang pertama boleh mendapat sehingga RM49.99 lebih.

`orang` mesti lebih daripada sifar, kerana `div_euclid(0)` panik.

Lihat baris terakhir: RM10.00 dibahagi menjadi 334, 333, 333, tetapi `-1000` menjadi -333, -333, -334. Untuk pulangan, jangan bahagi semula. Ambil bahagian yang **disimpan**, dan tukar tandanya.

## Mengikut Pemberat

Kongsi keuntungan 50%, 30%, 20%? Kaedah **baki terbesar**:

```text
RM100.00 mengikut 50 : 30 : 20 : 7   (jumlah pemberat 107)

  4672.897…   2803.738…   1869.158…   654.205…     bahagian tepat
  4672        2803        1869        654          potong    → 9998
     .897        .738        .158        .205      pecahan yang dibuang
    +1          +1                                 2 sen lagi: pecahan terbesar dahulu
  4673        2804        1869        654          = 10000  ✓
```

Setiap orang tersasar kurang daripada satu sen, dan jumlahnya tepat. Anda akan menulisnya dalam [Makmal](#-makmal-sistem-invois).

## Kira Satu, Tolak untuk Yang Lain

Harga RM10.00 **sudah termasuk** cukai 8%. Berapa cukainya? Bundarkan sekali sahaja:

```rust
fn main() {
    let harga = 1000;
    let sebelum = (harga * 100 + 54) / 108; // 925.93 → 926
    let cukai = harga - sebelum;            // jangan kira 8% daripada `sebelum`
    println!("{sebelum} + {cukai} = {}", sebelum + cukai);
}
```

```text
926 + 74 = 1000
```

Apabila beberapa bahagian mesti berjumlah tepat, bahagian terakhir ialah **hasil tolak**, bukan hasil darab yang baharu.

---

# BAB 4: Mata Wang ialah Jenis 🌏

"Dua tempat perpuluhan" bukan peraturan dunia. ISO 4217 menetapkan bilangannya bagi setiap mata wang:

| Mata wang | Tempat perpuluhan | Nilai | Disimpan |
|---|---|---|---|
| MYR, USD, EUR, SGD | 2 | RM4.50 | 450 |
| JPY, KRW, VND | 0 | ¥500 | 500 |
| KWD, BHD, OMR | 3 | 1.500 KWD | 1500 |

Bayaran ¥500 yang dihantar sebagai `50000` mengecaj pelanggan seratus kali ganda.

Jika mata wang diketahui semasa menulis kod, letakkannya dalam jenis. Corak `PhantomData` ini ada dalam [Design Patterns](design_patterns.md):

```rust
use std::marker::PhantomData;
use std::ops::Add;

trait MataWang {
    const KOD: &'static str;
    const PERPULUHAN: u32;
}
#[derive(Clone, Copy)]
struct Myr;
#[derive(Clone, Copy)]
struct Jpy;
impl MataWang for Myr {
    const KOD: &'static str = "MYR";
    const PERPULUHAN: u32 = 2;
}
impl MataWang for Jpy {
    const KOD: &'static str = "JPY";
    const PERPULUHAN: u32 = 0;
}

#[derive(Clone, Copy)]
struct Wang<M> {
    unit: i64, // unit terkecil bagi M
    _mata_wang: PhantomData<M>,
}

impl<M: MataWang> Wang<M> {
    fn baru(unit: i64) -> Self {
        Wang { unit, _mata_wang: PhantomData }
    }
    fn papar(self) -> String {
        let tanda = if self.unit < 0 { "-" } else { "" };
        let (besar, lebar) = (10_u64.pow(M::PERPULUHAN), M::PERPULUHAN as usize);
        let u = self.unit.unsigned_abs();
        match lebar {
            0 => format!("{} {tanda}{u}", M::KOD),
            _ => format!("{} {tanda}{}.{:0lebar$}", M::KOD, u / besar, u % besar),
        }
    }
}

impl<M: MataWang> Add for Wang<M> {
    type Output = Self;
    fn add(self, lain: Self) -> Self {
        Wang::baru(self.unit + lain.unit)
    }
}

fn main() {
    let makan = Wang::<Myr>::baru(1250) + Wang::<Myr>::baru(-1300);
    let teksi = Wang::<Jpy>::baru(500);
    println!("{} dan {}", makan.papar(), teksi.papar());
    println!("{} bait", size_of::<Wang<Jpy>>());
}
```

```text
MYR -0.50 dan JPY 500
8 bait
```

`makan + teksi` [tidak compile](#ralat-3-ringgit-tambah-yen), dan label itu tidak memakan memori.

Jika mata wang datang daripada pangkalan data, jenis tidak dapat mengetahuinya. Simpan sebagai enum, dan semak semasa berjalan:

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum MataWang {
    Myr,
    Usd,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Wang {
    unit: i64,
    mata_wang: MataWang,
}

impl Wang {
    /// `None` jika mata wang berbeza, atau jumlahnya melimpah.
    fn tambah(self, lain: Wang) -> Option<Wang> {
        if self.mata_wang != lain.mata_wang {
            return None;
        }
        Some(Wang { unit: self.unit.checked_add(lain.unit)?, ..self })
    }
}

fn main() {
    let rm = Wang { unit: 100, mata_wang: MataWang::Myr };
    let usd = Wang { unit: 100, mata_wang: MataWang::Usd };
    println!("{:?}", rm.tambah(rm).map(|w| w.unit));
    println!("{:?}", rm.tambah(usd));
}
```

```text
Some(200)
None
```

| | `Wang<Myr>` | `Wang { mata_wang }` |
|---|---|---|
| Mata wang salah | tidak compile | `None` semasa berjalan |
| Mata wang daripada pengguna atau DB | sukar | mudah |
| `Vec` bercampur | tidak boleh | boleh |
| Aplikasi satu mata wang | `Sen` sudah cukup | |

Jangan tulis `impl Add` yang **panik** apabila mata wang berbeza. `a + b` kelihatan selamat, dan pembaca tidak akan menyemaknya.

---

# BAB 5: Tukar 💱

Kadar juga integer: 4.2356 disimpan sebagai `4_235_600`, iaitu × 1,000,000.

```text
           amaun  ×  kadar      ×  faktor(ke)
hasil  =  ───────────────────────────────────      bundar SEKALI, di hujung
              1,000,000  ×  faktor(dari)
```

`faktor` ialah 100 untuk MYR dan USD, 1 untuk JPY, dan 1000 untuk KWD.

```rust
fn bahagi(a: i128, b: i128) -> i64 {
    let mutlak = (a.abs() + b / 2) / b;
    i64::try_from(mutlak * a.signum()).expect("hasil muat dalam i64")
}

/// Antara dua mata wang yang kedua-duanya ada 2 tempat perpuluhan.
fn tukar(sen: i64, kadar: i64) -> i64 {
    bahagi(i128::from(sen) * i128::from(kadar), 1_000_000)
}

fn main() {
    let usd = 100_000_000; // USD 1,000,000.00
    let myr = tukar(usd, 4_235_600); // 1 USD = RM4.2356
    println!("USD ke MYR:           {myr}");

    // Kadar songsang yang dibundarkan ke 4 tempat: 0.2361
    println!("balik dengan 0.2361:  {}", tukar(myr, 236_100));
    // Bahagi dengan kadar ASAL
    println!("balik dengan ÷4.2356: {}", bahagi(i128::from(myr) * 1_000_000, 4_235_600));
}
```

```text
USD ke MYR:           423560000
balik dengan 0.2361:  100002516
balik dengan ÷4.2356: 100000000
```

USD 25 muncul daripada udara, hanya kerana kadar disongsangkan dan dibundarkan.

- **Simpan kadar yang digunakan**, bersama amaun asal, amaun hasil dan masanya. Kadar esok berbeza. Resit lama tidak patut berubah.
- **Kadar beli dan kadar jual ialah dua nombor.** Bank tidak menukar pergi dan balik pada kadar yang sama.
- **Semak arahnya.** "USD/MYR 4.2356" bermaksud satu dolar ialah RM4.2356. Letakkan `dari` dan `ke` dalam nama medan.
- **Jangan jumlahkan amaun yang sudah ditukar** jika anda boleh menjumlahkan amaun asal dahulu. Itu pembundaran setiap baris sekali lagi.

---

# BAB 6: Baca dan Papar ✍️

## Tanda Tolak yang Hilang

```rust
use std::fmt;
use std::str::FromStr;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Sen(i64);

impl fmt::Display for Sen {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let tanda = if self.0 < 0 { "-" } else { "" };
        let u = self.0.unsigned_abs();
        write!(f, "{tanda}RM{}.{:02}", u / 100, u % 100)
    }
}

impl FromStr for Sen {
    type Err = String;

    fn from_str(teks: &str) -> Result<Sen, String> {
        let salah = || format!("bukan amaun: {teks:?}");
        let digit = |t: &str| !t.is_empty() && t.bytes().all(|b| b.is_ascii_digit());

        let (tanda, angka) = match teks.trim().strip_prefix('-') {
            Some(baki) => (-1, baki),
            None => (1, teks.trim()),
        };
        let (ringgit, sen) = angka.split_once('.').unwrap_or((angka, "00"));
        if !digit(ringgit) || !digit(sen) || sen.len() != 2 {
            return Err(salah());
        }
        let unit: i64 = format!("{ringgit}{sen}").parse().map_err(|_| salah())?;
        Ok(Sen(tanda * unit))
    }
}

fn main() {
    let hutang = Sen(-50);
    println!("salah: RM{}.{:02}", hutang.0 / 100, (hutang.0 % 100).abs());
    println!("betul: {hutang}");

    for teks in ["12.50", "7", "-0.50", "1.234", "1.-5", "3,50", ".50", "99999999999999999999"] {
        match teks.parse::<Sen>() {
            Ok(sen) => println!("{teks:<8} → {sen}"),
            Err(e) => println!("{e}"),
        }
    }
}
```

```text
salah: RM0.50
betul: -RM0.50
12.50    → RM12.50
7        → RM7.00
-0.50    → -RM0.50
bukan amaun: "1.234"
bukan amaun: "1.-5"
bukan amaun: "3,50"
bukan amaun: ".50"
bukan amaun: "99999999999999999999"
```

`-50 / 100` ialah `0`, dan sifar tiada tanda. Ambil tanda itu **sebelum** membahagi, dalam kedua-dua arah. `"-0.50"` mempunyai perangkap yang sama: `"-0"` menjadi `0`.

- `"3,50"` ditolak. Ia RM3.50 di Jerman, dan mungkin RM350 bagi orang lain. Jangan teka.
- `FromStr` tidak pernah menyentuh `f64`. Digitnya disambung, dan dibaca sebagai integer.
- `Display` ialah untuk **manusia**. Jangan baca semula teks itu untuk mengira.

---

# BAB 7: Decimal, JSON dan MySQL 🗄️

Asas `Decimal` ada dalam [Nombor Besar](large_numbers.md#bab-6-decimal-). Mana satu untuk wang?

| | `i64` dalam sen | `rust_decimal::Decimal` |
|---|---|---|
| Harga, baki, jumlah | ✅ | ✅ |
| Kadar, peratus, harga per gram | perlu skala sendiri | ✅ semula jadi |
| Bila ia membundarkan? | setiap `/` memotong | hanya apabila anda minta, atau selepas kira-kira 28 digit |
| Terlupa membundarkan | mustahil: tiada pecahan sen | RM141.6 boleh sampai ke resit |
| MySQL | `BIGINT` | `DECIMAL(19,4)` |
| Saiz | 8 bait | 16 bait |

```rust
use rust_decimal::prelude::*;
use rust_decimal_macros::dec;
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
struct Bil {
    jumlah: Decimal,
}

fn main() {
    let cukai = dec!(9.99) * dec!(0.065);
    println!("{cukai}");
    let cukai = cukai.round_dp_with_strategy(2, RoundingStrategy::MidpointAwayFromZero);
    println!("{cukai}, dalam sen {:?}", (cukai * dec!(100)).to_i64());

    println!("{}", serde_json::to_string(&Bil { jumlah: dec!(12.50) }).unwrap());
    println!("{:?}", serde_json::from_str::<Bil>(r#"{"jumlah":"12.50"}"#));
    println!("{:?}", serde_json::from_str::<Bil>(r#"{"jumlah":0.1}"#));
}
```

```text
0.64935
0.65, dalam sen Some(65)
{"jumlah":"12.50"}
Ok(Bil { jumlah: 12.50 })
Ok(Bil { jumlah: 0.1 })
```

**JSON.** Dua bentuk yang selamat: `{"sen":1250,"mata_wang":"MYR"}`, atau `{"jumlah":"12.50","mata_wang":"MYR"}`. Nombor `12.50` tanpa petikan akan dibaca sebagai `f64` oleh JavaScript dan kebanyakan bahasa lain. Namakan medan itu `sen`, bukan `jumlah`, jika isinya sen.

**MySQL.** Guna `BIGINT` atau `DECIMAL`. Jangan guna `FLOAT` atau `DOUBLE`. `sqlx` membaca `DECIMAL` ke dalam `Decimal` dengan ciri `rust_decimal`. Jika anda menyimpan lebih banyak tempat perpuluhan daripada lajur itu, MySQL **membundarkannya tanpa ralat**. Bundarkan dalam Rust dahulu, supaya hanya ada satu peraturan.

---
# 🔬 Di Bawah Tabir

## Berat Sebelah Separuh ke Atas

Bundarkan 10,000 amaun yang semuanya berakhir dengan tepat setengah sen:

```rust
fn main() {
    // Dalam persepuluh sen: 5, 15, 25, … = 0.5, 1.5, 2.5 sen
    let amaun: Vec<i64> = (0..10_000).map(|i| i * 10 + 5).collect();
    let tepat: i64 = amaun.iter().sum::<i64>() / 10;

    let ke_atas: i64 = amaun.iter().map(|a| (a + 5) / 10).sum();
    let ke_genap: i64 = amaun
        .iter()
        .map(|a| {
            let bawah = a / 10;
            bawah + bawah % 2 // tepat separuh: ganjil naik, genap kekal
        })
        .sum();

    println!("ke atas:  {:+} sen", ke_atas - tepat);
    println!("ke genap: {:+} sen", ke_genap - tepat);
}
```

```text
ke atas:  +5000 sen
ke genap: +0 sen
```

Setiap separuh yang dibundarkan ke atas menambah setengah sen. Dengan *ke genap*, separuh naik dan separuh turun. Ini kes yang paling teruk. Dalam data biasa, hanya sebahagian kecil amaun jatuh tepat pada separuh.

## Kenapa Bukan `f64`?

`f64` menyimpan integer dengan tepat sehingga 2⁵³. Jadi "sen dalam `f64`" pun tepat, untuk menambah. Masalahnya bermula apabila nilai itu **ringgit**: 0.10 tiada bentuk yang tepat dalam binari.

```rust
fn main() {
    let harga = 19.99_f64;
    println!("{}", (harga * 100.0) as i64);
    println!("{}", (harga * 100.0).round() as i64);

    let syiling: f64 = std::iter::repeat_n(0.10, 1_000).sum();
    println!("{syiling} {}", syiling == 100.0);
}
```

```text
1998
1999
99.9999999999986 false
```

`.round()` menyelamatkan baris kedua. Ia tidak menyelamatkan `==` dalam baris terakhir, dan pengaudit akan bertanya tentang `==`.

## Kos Satu Jenis

`Sen(i64)` dan `Wang<Myr>` ialah 8 bait, sama seperti `i64`. `Option<Sen>` pula 16 bait, kerana setiap corak bit `i64` ialah amaun yang sah, dan [tiada nilai kosong](option_result.md) untuk `None`.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Darab dengan 0.08

```rust,compile_fail,E0308
use std::ops::Mul;

#[derive(Debug, Clone, Copy)]
struct Sen(i64);

impl Mul<i64> for Sen {
    type Output = Sen;
    fn mul(self, kuantiti: i64) -> Sen {
        Sen(self.0 * kuantiti)
    }
}

fn main() {
    println!("{:?}", Sen(999) * 0.08);
}
```

```text
error[E0308]: mismatched types
  --> src\main.rs:14:33
   |
14 |     println!("{:?}", Sen(999) * 0.08);
   |                                 ^^^^ expected `i64`, found floating-point number
```

**Kenapa:** hanya `Mul<i64>` wujud. Itu disengajakan.

**Betulkan:** `peratus(sen, 800)`. Jangan tambah `impl Mul<f64>`: ia mengembalikan pembundaran yang tidak kelihatan.

## Ralat 2: Tambah 100… Apa?

```rust,compile_fail,E0308
use std::ops::Add;

#[derive(Debug, Clone, Copy)]
struct Sen(i64);

impl Add for Sen {
    type Output = Sen;
    fn add(self, lain: Sen) -> Sen {
        Sen(self.0 + lain.0)
    }
}

fn main() {
    println!("{:?}", Sen(999) + 100);
}
```

```text
error[E0308]: mismatched types
  --> src\main.rs:14:33
   |
14 |     println!("{:?}", Sen(999) + 100);
   |                      --------   ^^^ expected `Sen`, found integer
   |                      |
   |                      expected because this is `Sen`
   |
help: try wrapping the expression in `Sen`
   |
14 |     println!("{:?}", Sen(999) + Sen(100));
   |                                 ++++   +
```

**Kenapa:** `100` boleh bermaksud RM1.00 atau RM100. Pengkompil memaksa anda menulisnya.

**Betulkan:** `Sen(999) + Sen(100)`.

## Ralat 3: Ringgit Tambah Yen

```rust,compile_fail,E0308
use std::marker::PhantomData;
use std::ops::Add;

struct Myr;
struct Jpy;
struct Wang<M>(i64, PhantomData<M>);

impl<M> Add for Wang<M> {
    type Output = Self;
    fn add(self, lain: Self) -> Self {
        Wang(self.0 + lain.0, PhantomData)
    }
}

fn main() {
    let makan: Wang<Myr> = Wang(1250, PhantomData);
    let teksi: Wang<Jpy> = Wang(500, PhantomData);
    println!("{}", (makan + teksi).0);
}
```

```text
error[E0308]: mismatched types
  --> src\main.rs:18:29
   |
18 |     println!("{}", (makan + teksi).0);
   |                             ^^^^^ expected `Wang<Myr>`, found `Wang<Jpy>`
   |
   = note: expected struct `Wang<Myr>`
              found struct `Wang<Jpy>`
```

**Betulkan:** tukar dahulu dengan kadar, kemudian tambah. Tiada jalan pintas, kerana memang tiada jawapan tanpa kadar.

## Ralat 4: `sum()` Tidak Kenal `Sen`

```rust,compile_fail,E0277
#[derive(Debug, Clone, Copy)]
struct Sen(i64);

fn main() {
    let troli = [Sen(590), Sen(180)];
    let jumlah: Sen = troli.iter().copied().sum();
    println!("{jumlah:?}");
}
```

```text
error[E0277]: a value of type `Sen` cannot be made by summing an iterator over elements of type `Sen`
    --> src\main.rs:6:45
     |
   6 |     let jumlah: Sen = troli.iter().copied().sum();
     |                                             ^^^ value of type `Sen` cannot be made by summing a `std::iter::Iterator<Item=Sen>`
     |
help: the trait `Sum` is not implemented for `Sen`
    --> src\main.rs:2:1
     |
   2 | struct Sen(i64);
     | ^^^^^^^^^^
     = help: the following other types implement trait `Sum<A>`:
```

**Kenapa:** `Add` sahaja tidak memberi `sum()`. Iterator kosong memerlukan nilai permulaan, dan hanya `Sum` menyatakannya.

**Betulkan:** `impl Sum for Sen`, seperti dalam [Bab 1](#bab-1-sen-dalam-kotak-).

## Ralat 5: `Eq` untuk Harga `f64`

```rust,compile_fail,E0277
#[derive(Debug, PartialEq, Eq, Hash)]
struct Harga {
    ringgit: f64,
}

fn main() {
    println!("{:?}", Harga { ringgit: 19.99 });
}
```

```text
error[E0277]: the trait bound `f64: Eq` is not satisfied
   --> src\main.rs:3:5
    |
  1 | #[derive(Debug, PartialEq, Eq, Hash)]
    |                            -- in this derive macro expansion
  2 | struct Harga {
  3 |     ringgit: f64,
    |     ^^^^^^^^^^^^ the trait `Eq` is not implemented for `f64`
```

**Kenapa:** `f64` mempunyai `NaN`, dan `NaN != NaN`. Ia tidak boleh menjanjikan `Eq`, atau menjadi kunci `HashMap`.

**Betulkan:** jangan buang `Eq`. Tukar medan itu kepada `sen: i64`. Mesej ini ialah pengkompil memberitahu anda bahawa jenis itu salah untuk wang.

---

# ❓ Apa Jadi Kalau…?

| Soalan | Jawapan |
|---|---|
| …diskaun 10% kemudian 5%? | Bukan 15%. RM100 → RM90 → RM85.50. Tulis susunannya dalam ujian. |
| …saya mengira cukai sebelum diskaun? | Jumlahnya lain. Peraturan cukai menentukan susunan, bukan pengaturcara. |
| …pelanggan memulangkan satu daripada tiga barang? | Pulangkan bahagian cukai yang **disimpan** untuk baris itu. Jika anda mengira semula, jumlahnya mungkin tidak sepadan. |
| …harga seunit lebih kecil daripada satu sen (minyak, data)? | Simpan harga dalam unit yang lebih kecil, atau `Decimal`. Bundarkan jumlah barisnya. |
| …saya guna `u64` untuk baki? | `baki - harga` yang negatif akan panik dalam debug, dan menjadi nombor gergasi dalam release. |
| …mata wang baharu ditambah pada enum? | Setiap `match` tanpa `_` akan gagal compile sehingga anda mengisinya. Sebab itu jangan tulis `_ => 100`. |

---

# 🏗️ Makmal: Sistem Invois

Restoran dari senario tadi membuka cawangan di Tokyo dan Kuwait. Enam fungsi ini semuanya compile, semuanya menggunakan integer, dan semuanya kehilangan sen.

## Kod Permulaan

`cargo new invois`, kemudian `src/main.rs`:

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
enum MataWang {
    Myr,
    Usd,
    Jpy,
    Kwd,
}

impl MataWang {
    /// Berapa unit terkecil dalam satu ringgit, dolar, yen, dinar?
    fn faktor(self) -> i64 {
        match self {
            MataWang::Myr | MataWang::Usd => 100,
            MataWang::Jpy => 1,
            MataWang::Kwd => 1000,
        }
    }
}

#[derive(Debug, PartialEq)]
struct Ringkasan {
    subtotal: i64,
    diskaun: i64,
    cukai: i64,
    jumlah: i64,
}

/// `123456` → `RM1,234.56`
fn papar(sen: i64) -> String {
    format!("RM{}.{:02}", sen / 100, (sen % 100).abs())
}

/// Kadar dalam mata asas: 8% ialah 800. Separuh sen dibundarkan menjauhi sifar.
fn peratus(sen: i64, mata_asas: i64) -> i64 {
    sen * mata_asas / 10_000
}

/// Diskaun atas subtotal, kemudian cukai atas baki. Setiap baris: (harga, kuantiti).
fn invois(baris: &[(i64, i64)], diskaun: i64, cukai: i64) -> Ringkasan {
    let subtotal = baris.iter().map(|(h, k)| h * k).sum();
    let d = baris.iter().map(|(h, k)| peratus(h * k, diskaun)).sum();
    let c = baris.iter().map(|(h, k)| peratus(h * k, cukai)).sum();
    Ringkasan { subtotal, diskaun: d, cukai: c, jumlah: subtotal - d + c }
}

/// Bahagikan mengikut pemberat. `None` jika jumlah pemberat sifar.
fn agih(jumlah: i64, pemberat: &[u32]) -> Option<Vec<i64>> {
    let semua: i64 = pemberat.iter().map(|&p| i64::from(p)).sum();
    if semua == 0 {
        return None;
    }
    Some(pemberat.iter().map(|&p| jumlah * i64::from(p) / semua).collect())
}

/// Bayaran tunai: 5 sen terdekat.
fn tunai(sen: i64) -> i64 {
    sen / 5 * 5
}

/// `kadar`: berapa `ke` bagi satu `dari`, didarab 1,000,000.
fn tukar(amaun: i64, dari: MataWang, ke: MataWang, kadar: i64) -> i64 {
    let _ = (dari.faktor(), ke.faktor());
    amaun * kadar / 1_000_000
}

fn main() {
    use MataWang::*;
    let nasi = invois(&[(590, 1), (590, 1), (590, 1)], 0, 800);
    let besar = invois(&[(499_900, 2), (8_900, 5)], 1_000, 800);
    let adil = |jumlah: i64, p: &[u32]| {
        let semua: i64 = p.iter().map(|&x| i64::from(x)).sum();
        agih(jumlah, p).is_some_and(|b| {
            b.len() == p.len()
                && b.iter().sum::<i64>() == jumlah
                && b.iter().zip(p).all(|(&s, &x)| (s * semua - jumlah * i64::from(x)).abs() < semua)
        })
    };
    let semakan = [
        (
            "paparan, termasuk hutang 50 sen",
            papar(5) == "RM0.05"
                && papar(99_999) == "RM999.99"
                && papar(123_456_789) == "RM1,234,567.89"
                && papar(-50) == "-RM0.50"
                && papar(-100_000) == "-RM1,000.00",
        ),
        (
            "peratus dibundarkan, besar dan negatif",
            peratus(999, 800) == 80
                && peratus(125, 1_000) == 13
                && peratus(-125, 1_000) == -13
                && peratus(90_000_000_000_000_000, 800) == 7_200_000_000_000_000,
        ),
        (
            "invois: diskaun, kemudian cukai, sekali",
            nasi == Ringkasan { subtotal: 1_770, diskaun: 0, cukai: 142, jumlah: 1_912 }
                && besar
                    == Ringkasan {
                        subtotal: 1_044_300,
                        diskaun: 104_430,
                        cukai: 75_190,
                        jumlah: 1_015_060,
                    },
        ),
        (
            "agihan: tiada sen hilang, tiada yang teraniaya",
            adil(1_000, &[1, 1, 1])
                && adil(1_006, &[1; 7])
                && adil(-1_000, &[1, 1, 1])
                && adil(10_000, &[50, 30, 20, 0, 7])
                && agih(500, &[0, 0]).is_none(),
        ),
        (
            "tunai: 5 sen terdekat",
            [1_912, 1_913, 1_917, 1_918, 1_920, -1_913].map(tunai)
                == [1_910, 1_915, 1_915, 1_920, 1_920, -1_915],
        ),
        (
            "tukar antara mata wang dengan 0, 2 dan 3 tempat perpuluhan",
            tukar(10_000, Usd, Myr, 4_235_600) == 42_356
                && tukar(1_000, Usd, Jpy, 149_850_000) == 1_499
                && tukar(100, Jpy, Usd, 6_700) == 67
                && tukar(1_000, Kwd, Usd, 3_265_000) == 327,
        ),
    ];
    for (nama, ok) in semakan {
        println!("[{}] {nama}", if ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
}
```

```text
[ ] paparan, termasuk hutang 50 sen
[ ] peratus dibundarkan, besar dan negatif
[ ] invois: diskaun, kemudian cukai, sekali
[ ] agihan: tiada sen hilang, tiada yang teraniaya
[ ] tunai: 5 sen terdekat
[ ] tukar antara mata wang dengan 0, 2 dan 3 tempat perpuluhan
0/6 lulus
```

## Tugasan

Ubah enam fungsi itu. Tambah fungsi pembantu jika perlu. Jangan ubah pemeriksa.

1. **`papar`**: pemisah ribuan, dan tanda untuk hutang 50 sen.
2. **`peratus`**: bundarkan, dan tahan amaun yang besar.
3. **`invois`**: diskaun atas subtotal, cukai atas baki. Setiap satu dibundarkan sekali.
4. **`agih`**: jumlahnya tepat, dan setiap orang tersasar kurang daripada satu sen.
5. **`tunai`**: 5 sen **terdekat**, termasuk untuk pulangan.
6. **`tukar`**: ambil kira tempat perpuluhan kedua-dua mata wang.

<details>
<summary>💡 Petunjuk 1: satu fungsi untuk empat tugasan</summary>

Tugasan 2, 3, 5 dan 6 semuanya memerlukan `bahagi(a, b)` dari [Bab 2](#bab-2-bahagi-bermaksud-bundar-). Bagi tugasan 5, `b` ialah 5.
</details>

<details>
<summary>💡 Petunjuk 2: agih</summary>

Potong dahulu, kemudian kira berapa sen yang tinggal. Bilangannya sentiasa kurang daripada bilangan orang. Susun **indeks** mengikut baki `%`, terbesar dahulu, dan beri satu sen setiap seorang. Untuk jumlah negatif, `signum()` memberi `-1`.
</details>

<details>
<summary>💡 Petunjuk 3: pemisah ribuan</summary>

Tukar bahagian ringgit kepada teks. Letak koma sebelum digit ke-`i` jika bilangan digit yang tinggal boleh dibahagi 3, kecuali di permulaan.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan enam fungsi itu:

```rust,ignore
/// a / b, separuh dibundarkan menjauhi sifar. `b` mesti positif.
fn bahagi(a: i128, b: i128) -> i64 {
    let mutlak = (a.abs() + b / 2) / b;
    i64::try_from(mutlak * a.signum()).expect("hasil muat dalam i64")
}

/// `123456` → `RM1,234.56`
fn papar(sen: i64) -> String {
    let tanda = if sen < 0 { "-" } else { "" };
    let mutlak = sen.unsigned_abs();
    let digit = (mutlak / 100).to_string();
    let mut ribu = String::new();
    for (i, c) in digit.chars().enumerate() {
        if i > 0 && (digit.len() - i).is_multiple_of(3) {
            ribu.push(',');
        }
        ribu.push(c);
    }
    format!("{tanda}RM{ribu}.{:02}", mutlak % 100)
}

/// Kadar dalam mata asas: 8% ialah 800. Separuh sen dibundarkan menjauhi sifar.
fn peratus(sen: i64, mata_asas: i64) -> i64 {
    bahagi(i128::from(sen) * i128::from(mata_asas), 10_000)
}

/// Diskaun atas subtotal, kemudian cukai atas baki. Setiap baris: (harga, kuantiti).
fn invois(baris: &[(i64, i64)], diskaun: i64, cukai: i64) -> Ringkasan {
    let subtotal: i64 = baris.iter().map(|(h, k)| h * k).sum();
    let diskaun = peratus(subtotal, diskaun);
    let bersih = subtotal - diskaun;
    let cukai = peratus(bersih, cukai);
    Ringkasan { subtotal, diskaun, cukai, jumlah: bersih + cukai }
}

/// Bahagikan mengikut pemberat. `None` jika jumlah pemberat sifar.
fn agih(jumlah: i64, pemberat: &[u32]) -> Option<Vec<i64>> {
    let semua: i128 = pemberat.iter().map(|&p| i128::from(p)).sum();
    if semua == 0 {
        return None;
    }
    let penuh = |i: usize| i128::from(jumlah) * i128::from(pemberat[i]);
    let mut bahagian: Vec<i64> = (0..pemberat.len()).map(|i| (penuh(i) / semua) as i64).collect();

    // Sen yang tinggal pergi kepada yang paling banyak kehilangan pecahan
    let baki = jumlah - bahagian.iter().sum::<i64>();
    let mut giliran: Vec<usize> = (0..pemberat.len()).collect();
    giliran.sort_by_key(|&i| std::cmp::Reverse((penuh(i) % semua).abs()));
    for &i in giliran.iter().take(baki.unsigned_abs() as usize) {
        bahagian[i] += baki.signum();
    }
    Some(bahagian)
}

/// Bayaran tunai: 5 sen terdekat.
fn tunai(sen: i64) -> i64 {
    bahagi(i128::from(sen), 5) * 5
}

/// `kadar`: berapa `ke` bagi satu `dari`, didarab 1,000,000.
fn tukar(amaun: i64, dari: MataWang, ke: MataWang, kadar: i64) -> i64 {
    let atas = i128::from(amaun) * i128::from(kadar) * i128::from(ke.faktor());
    bahagi(atas, 1_000_000 * i128::from(dari.faktor()))
}
```

```text
[x] paparan, termasuk hutang 50 sen
[x] peratus dibundarkan, besar dan negatif
[x] invois: diskaun, kemudian cukai, sekali
[x] agihan: tiada sen hilang, tiada yang teraniaya
[x] tunai: 5 sen terdekat
[x] tukar antara mata wang dengan 0, 2 dan 3 tempat perpuluhan
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Hanya satu `/` yang membundarkan wang**, iaitu dalam `bahagi`. Apabila akauntan menukar peraturan, anda mengubah satu fungsi.
- **`agih` menyemak dirinya sendiri** jika anda menulis satu ujian: jumlah bahagian sama dengan jumlah asal. Ujian itu berguna untuk apa-apa nombor, tanpa anda tahu jawapannya.
- **`jumlah` ialah `bersih + cukai`**, bukan pengiraan ketiga. Sebab itu keempat-empat baris invois sentiasa bersetuju.
- **`match` dalam `faktor` tiada `_`.** Tambah `Idr`, dan pengkompil membawa anda ke situ.

## 🏆 Cabaran

1. Bungkus `i64` itu dalam `Sen`, dan lihat berapa banyak tandatangan fungsi menjadi lebih jelas.
2. Agihkan diskaun invois kepada setiap baris dengan `agih`, supaya setiap baris boleh dipulangkan berasingan.
3. Tambah baris "pelarasan pembundaran" bagi bayaran tunai.
4. Baca kadar tukaran seperti `"4.2356"` ke dalam `i64` × 1,000,000, tanpa `f64`.
5. Tulis ujian dengan 1,000 set pemberat rawak bagi `agih`: [Unit Testing](unit_testing.md).

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Salin `Sen` dan operatornya dari [Bab 1](#bab-1-sen-dalam-kotak-). Lima daripada enam tandatangan berubah, dan juga keempat-empat medan `Ringkasan`:

```rust,ignore
fn papar(sen: Sen) -> String
fn peratus(sen: Sen, mata_asas: i64) -> Sen
fn invois(baris: &[(Sen, i64)], diskaun: i64, cukai: i64) -> Ringkasan
fn agih(jumlah: Sen, pemberat: &[u32]) -> Option<Vec<Sen>>
fn tunai(sen: Sen) -> Sen
fn tukar(amaun: i64, dari: MataWang, ke: MataWang, kadar: i64) -> i64 // kekal
```

`tukar` tidak patut menerima `Sen`: yen tiada sen. Nilainya ialah "unit terkecil bagi `dari`", dan jenis yang betul untuknya ialah `Wang<M>` atau `Wang { unit, mata_wang }` dari [Bab 4](#bab-4-mata-wang-ialah-jenis-).

Badan fungsi hampir tidak berubah. `.0` hanya muncul di tempat nombor dibundarkan:

```rust,ignore
fn peratus(sen: Sen, mata_asas: i64) -> Sen {
    Sen(bahagi(i128::from(sen.0) * i128::from(mata_asas), 10_000))
}

fn invois(baris: &[(Sen, i64)], diskaun: i64, cukai: i64) -> Ringkasan {
    let subtotal: Sen = baris.iter().map(|&(h, k)| h * k).sum();
    let diskaun = peratus(subtotal, diskaun);
    let bersih = subtotal - diskaun;
    let cukai = peratus(bersih, cukai);
    Ringkasan { subtotal, diskaun, cukai, jumlah: bersih + cukai }
}
```

Dahulu `peratus(800, harga)` compile, dan kebetulan memberi jawapan yang betul kerana darab boleh diterbalikkan. `tunai(kuantiti)` juga compile. Kini kedua-duanya ralat `E0308`. Yang masih boleh tertukar ialah `diskaun` dan `cukai`: kedua-duanya kadar. Jika itu merisaukan, beri medan bernama, bukan satu lagi pembungkus.

Pemeriksa perlu diubah: setiap amaun di dalamnya menjadi `Sen(…)`.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
/// (diskaun, cukai) bagi setiap baris. Jumlahnya tepat sama dengan `r`.
/// `None` jika semua baris sifar, atau satu baris negatif atau melebihi RM42 juta.
fn pecah(baris: &[(i64, i64)], r: &Ringkasan) -> Option<Vec<(i64, i64)>> {
    let pemberat: Vec<u32> = baris.iter().map(|(h, k)| u32::try_from(h * k).ok()).collect::<Option<_>>()?;
    let diskaun = agih(r.diskaun, &pemberat)?;
    let cukai = agih(r.cukai, &pemberat)?;
    Some(diskaun.into_iter().zip(cukai).collect())
}
```

```rust,ignore
    #[test]
    fn pulangan_setiap_baris_berjumlah_tepat() {
        let baris = [(333, 1), (333, 1), (333, 1)];
        let r = invois(&baris, 1_000, 800); // subtotal 999, diskaun 100, cukai 72
        let bahagian = pecah(&baris, &r).unwrap();
        assert_eq!(bahagian, [(34, 24), (33, 24), (33, 24)]);
        let pulangan: i64 = baris.iter().zip(&bahagian).map(|((h, k), (d, c))| h * k - d + c).sum();
        assert_eq!(pulangan, r.jumlah);
    }
```

Yang diagihkan ialah diskaun yang **sudah dibundarkan**, bukan 10% yang dikira semula bagi setiap baris. `peratus(333, 1_000)` memberi 33 tiga kali, iaitu 99, dan satu sen hilang.

Cukai mesti diagih juga, kerana pelanggan yang memulangkan satu barang mendapat cukainya semula. Simpan kedua-dua nombor itu pada baris invois semasa ia dicetak. Pulangan tiga bulan kemudian membaca nombor itu, dan tidak mengiranya semula.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
#[derive(Clone, Copy)]
enum Cara {
    Tunai,
    Kad,
}

/// (pelarasan pembundaran, amaun yang dibayar)
fn bayar(jumlah: i64, cara: Cara) -> (i64, i64) {
    let dibayar = match cara {
        Cara::Tunai => tunai(jumlah),
        Cara::Kad => jumlah,
    };
    (dibayar - jumlah, dibayar)
}
```

Bagi tiga pinggan nasi ayam tadi:

```text
Jumlah                    RM19.12
Pelarasan pembundaran    -RM0.02
Tunai                     RM19.10
```

Jangan tambah medan itu pada `Ringkasan`. Invois ditetapkan sebelum pelanggan memilih cara membayar, dan cukai dikira atas RM19.12, bukan RM19.10. Pelarasan ialah milik **bayaran**.

Simpan pelarasan itu dalam lejar sebagai baris sendiri. Pada akhir hari, jumlah invois tambah jumlah pelarasan mesti sama dengan wang dalam laci.

</details>

<details><summary>Jawapan 4</summary>

```rust
/// "4.2356" → 4_235_600. `None` jika bukan kadar positif dengan paling banyak 6 tempat perpuluhan.
fn baca_kadar(teks: &str) -> Option<i64> {
    let teks = teks.trim();
    let (bulat, pecahan) = teks.split_once('.').unwrap_or((teks, "0"));
    let digit = |t: &str| !t.is_empty() && t.bytes().all(|b| b.is_ascii_digit());
    if !digit(bulat) || !digit(pecahan) || pecahan.len() > 6 {
        return None;
    }
    format!("{bulat}{pecahan:0<6}").parse().ok().filter(|&kadar: &i64| kadar > 0)
}

fn main() {
    assert_eq!(baca_kadar("4.2356"), Some(4_235_600));
    assert_eq!(baca_kadar("0.0067"), Some(6_700));
    assert_eq!(baca_kadar("149"), Some(149_000_000));
    for salah in ["", "4.", ".5", "4,2356", "-4.2", "+4.2", "1e3", "0", "0.000000", "4.23561234", "99999999999999"] {
        assert_eq!(baca_kadar(salah), None, "{salah}");
    }
}
```

`{pecahan:0<6}` mengisi sifar di **kanan**: `"2356"` menjadi `"235600"`. Selepas itu titik boleh dibuang, dan digitnya dibaca sebagai satu integer.

Tujuh tempat perpuluhan ditolak, bukan dipotong. Kadar yang dipotong senyap-senyap tidak lagi sama dengan kadar yang diumumkan oleh bank. Jika anda memerlukan mata wang yang sangat kecil, seperti rupiah kepada dinar, besarkan skalanya bagi semua kadar.

</details>

<details><summary>Jawapan 5</summary>

`cargo add rand --dev`, kemudian:

```rust,ignore
#[cfg(test)]
mod tests {
    use super::*;
    use rand::{RngExt, SeedableRng, rngs::StdRng};

    #[test]
    fn agih_seribu_set_rawak() {
        let mut rng = StdRng::seed_from_u64(42); // benih tetap: kegagalan boleh diulang
        for _ in 0..1_000 {
            let orang = rng.random_range(1..=20);
            let had = if rng.random_bool(0.5) { 3 } else { u32::MAX }; // 0..=3 memberi banyak sifar
            let pemberat: Vec<u32> = (0..orang).map(|_| rng.random_range(0..=had)).collect();
            let jumlah = rng.random_range(-1_000_000_000_000_000..=1_000_000_000_000_000);
            let kes = format!("agih({jumlah}, &{pemberat:?})");

            let semua: i128 = pemberat.iter().map(|&p| i128::from(p)).sum();
            let Some(bahagian) = agih(jumlah, &pemberat) else {
                assert_eq!(semua, 0, "{kes}");
                continue;
            };
            assert_eq!(bahagian.len(), pemberat.len(), "{kes}");
            assert_eq!(bahagian.iter().sum::<i64>(), jumlah, "{kes}");
            for (&s, &p) in bahagian.iter().zip(&pemberat) {
                // |s - bahagian tepat| < 1 sen, didarab `semua` supaya kekal integer
                let beza = i128::from(s) * semua - i128::from(jumlah) * i128::from(p);
                assert!(beza.abs() < semua, "{kes}");
            }
        }
    }
}
```

Ujian ini tidak tahu satu pun jawapan yang betul. Ia hanya tahu apa yang **sentiasa** benar: jumlahnya tepat, dan tiada sesiapa tersasar satu sen atau lebih.

Rosakkan `agih` untuk memastikan ujian itu berguna. Tanpa gelung sen terakhir, semakan jumlah gagal. Jika semua baki diberi kepada orang pertama, jumlahnya betul, dan hanya semakan kedua yang menangkapnya.

`proptest` menulis gelung ini untuk anda, dan mengecilkan kes yang gagal: [Unit Testing](unit_testing.md#periksa-sifat-bukan-contoh).

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.** `println!("{}", 1999 * 6 / 100);`

<details><summary>Jawapan</summary>

`119`. Jawapan tepatnya 119.94. `/` memotong, tidak membundarkan.
</details>

**2. Pilihan berganda.** Tempat paling selamat untuk membundarkan cukai?

- A) setiap kali dipaparkan  B) sekali, kemudian simpan hasilnya  C) dalam pertanyaan SQL laporan  D) tidak perlu

<details><summary>Jawapan</summary>

**B.** Dengan A dan C, dua tempat mengira nombor yang sama, dan lambat-laun salah satunya berubah.
</details>

**3. Cari bug.** `let seorang = bil / orang; let kutipan = seorang * orang;`

<details><summary>Jawapan</summary>

`kutipan` kurang daripada `bil` sehingga `orang - 1` sen. Agihkan bakinya.
</details>

**4. Betulkan.** API menghantar `{"amount": 1250}`. Rakan anda memaparkan RM1,250.00.

<details><summary>Jawapan</summary>

Unitnya tidak dinyatakan. Guna `{"sen":1250,"mata_wang":"MYR"}`, atau teks `"12.50"`.
</details>

**5. Terangkan.** Kenapa `faktor` tidak patut ada `_ => 100`?

<details><summary>Jawapan</summary>

Mata wang baharu akan senyap-senyap mendapat dua tempat perpuluhan. Untuk yen, setiap amaun tersasar seratus kali. Tanpa `_`, pengkompil bertanya kepada anda.
</details>

**6. Senario.** Pembekal menghantar invois dengan cukai RM1.41. Sistem anda mengira RM1.42. Kedua-duanya "betul". Apa yang anda buat?

<details><summary>Jawapan</summary>

Simpan nombor **pada invois itu**: ia dokumen yang sah. Guna pengiraan anda untuk menyemak sahaja, dengan toleransi yang ditulis (contohnya satu sen setiap baris). Jangan ubah nombor orang lain supaya sepadan dengan kod anda.
</details>

---

# 📌 Intipati

- Integer menjadikan penambahan tepat. Pembahagian masih memerlukan keputusan.
- Darab dahulu dalam `i128`, bundarkan sekali, simpan hasilnya.
- Peraturan pembundaran datang daripada undang-undang dan kontrak. Tulis dalam satu fungsi.
- Agih baki sesen demi sesen. Bahagian terakhir ialah hasil tolak.
- Yen tiada sen, dan dinar ada tiga digit.
- Simpan kadar yang digunakan. Jangan songsangkan kadar yang sudah dibundarkan.
- Ambil tanda tolak sebelum membahagi.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Networking](network_programming.md) | **Seterusnya:** hantar nilai ini ke komputer lain |
| [Nombor Besar](large_numbers.md) | overflow, `f64` dan asas `Decimal` |
| [Type Conversions](type_conversions.md) | `FromStr` dan `TryFrom` |
| [Serde](serde.md) | tolak amaun negatif semasa membaca JSON |
| [CSV](csv_manipulation.md) | amaun daripada Excel |
| [Advanced Traits](advanced_traits.md) | `impl Add` dan rakan-rakannya |
| [Unit Testing](unit_testing.md) | uji sifat "jumlah tidak berubah" |

---

# 📋 Rujukan Pantas: Wang

| Mahu | Tulis |
|---|---|
| simpan | `struct Sen(i64)` |
| a ÷ b, bundar separuh | `(a.abs() + b / 2) / b * a.signum()` |
| 8% | `peratus(sen, 800)` |
| tunai Malaysia | `bahagi(sen, 5) * 5` |
| bahagi sama rata | `div_euclid`, `rem_euclid`, satu sen lebih untuk `baki` orang pertama |
| cukai dalam harga | `harga - bundar(harga × 100 ÷ 108)` |
| tukar | `amaun × kadar × faktor(ke) ÷ (skala × faktor(dari))` |
| papar | tanda dahulu, kemudian `unsigned_abs()` |
| `Decimal` ke 2 tempat | `d.round_dp_with_strategy(2, MidpointAwayFromZero)` |
| MySQL | `BIGINT` atau `DECIMAL(19,4)` |

---

*Tiga pinggan nasi ayam. Resit kata 142, dan lejar membaca nombor yang sama. Ia dikira sekali sahaja.* 🦀
