# 🪄 Macros Deklaratif: Menampal Kod, Bukan Nilai

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Trait System](trait_system.md), [Match & Pattern Matching](match_advanced.md)
>
> 🎯 **Anda akan boleh:**
> - tentukan bila fungsi lebih baik daripada macro
> - tulis `macro_rules!` dengan fragment, ulangan dan koma hujung
> - kesan dan baiki hujah yang dinilai lebih daripada sekali
> - ramal apa yang dilindungi oleh hygiene, dan apa yang tidak
> - jana struct, enum dan `impl` daripada satu senarai
> - kongsi macro dengan `pub(crate) use`, `#[macro_export]` dan `$crate`
> - lihat hasil sebenar dengan `cargo expand`
> - baca dan betulkan 5 ralat macro
> - pilih antara `macro_rules!` dengan tiga jenis proc macro
>
> ➡️ **Seterusnya:** [Unsafe Rust](unsafe_rust.md) · 🔗 **Berkaitan:** [Derive](derive_guide.md), [Special Symbols](special_symbols.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `macro_rules!`: fragment, ulangan, hygiene, skop, `$crate`, dan bila macro ialah jawapan yang salah.
> Menulis derive sendiri dengan `syn` dan `quote` → [Derive](derive_guide.md#bahagian-10-custom-derive-). Maksud simbol `$`, `!` dan `=>` → [Special Symbols](special_symbols.md).
>
> Semua output daripada rustc 1.100.1, edition 2024. Ralat compiler ialah petikan.

---

## 🎬 Senario: Maksimum yang Lebih Kecil

Bilik server menggunakan sensor suhu. Penggera tidak patut menerima nilai di bawah 30, jadi seorang pengaturcara menulis macro `maks!`, dan menghantar bacaan sensor kepadanya:

```rust
macro_rules! maks {
    ($a:expr, $b:expr) => {
        if $a > $b { $a } else { $b }
    };
}

fn main() {
    let mut sensor = [31, 28].into_iter(); // dua bacaan berturut-turut
    let mut baca = || sensor.next().unwrap();

    println!("{}", maks!(baca(), 30));
}
```

```text
28
```

Maksimum antara *sesuatu* dengan 30 ialah **28**. Matematik tidak rosak. Tulis `maks` sebagai fungsi biasa, dan jawapannya 31.

Fungsi menerima **nilai**. Macro menerima **kod**, dan menampalnya di setiap tempat `$a` muncul:

```text
maks!(baca(), 30)   ──►   if baca() > 30 { baca() } else { 30 }
                             31 > 30 ✔       28
```

Sensor dibaca dua kali. Compiler tidak memberi sebarang amaran. Seluruh bab ini tentang satu ayat: **macro menampal kod, bukan nilai.**

## 🤔 Fikir Dulu

1. `kuasa_dua!(a + 1)` menjadi `$x * $x`. Dengan `a = 3`, jawapannya 7 atau 16?
2. Macro mencipta `let x = 5;`. Bolehkah kod selepasnya menggunakan `x`?
3. Bagaimana `println!` boleh menerima dua hujah hari ini dan lima hujah esok, sedangkan fungsi Rust tidak boleh?

<details>
<summary>💡 Jawapan</summary>

1. 16. Ini berbeza daripada C. [Bab 2](#bab-2-fragment-specifiers-).
2. Tidak, kecuali nama `x` itu datang daripada pemanggil. [Bab 5](#bab-5-hygiene-).
3. Ia tidak menerima hujah. Ia menerima token, dan menghasilkan kod yang berbeza bagi setiap panggilan. [Bab 3](#bab-3-ulangan-).
</details>

## 🗺️ Visual: Di Mana Macro Berada

```text
 fail .rs ──► token ──► ┌──────────────┐ ──► pokok sintaks ──► jenis & borrow ──► program
                        │ KEMBANG MACRO│        lengkap            checker
                        └──────────────┘
                         nampak: token            nampak: jenis, trait, lifetime
                         tidak tahu: jenis
```

Dua akibat daripada kedudukan itu:

- Macro **tidak tahu jenis**. Ia tidak boleh bertanya "adakah `$x` ini `String`?".
- Kod yang dihasilkan **tetap diperiksa** seperti kod biasa. Macro tidak boleh melangkau borrow checker.

## 🍳 Analogi: Resipi, Bukan Masakan

| Dapur | Rust |
|---|---|
| Anda menghantar **masakan siap** kepada pelayan | fungsi: hujah dinilai dahulu, sekali |
| Anda menghantar **resipi** | macro: `$a:expr` ialah arahan |
| Resipi ditulis dua kali dalam menu, dimasak dua kali | `$a` muncul dua kali |
| "Masak sekali, letak dalam mangkuk, guna mangkuk itu" | `match $a { a => … }` |
| Mangkuk di dapur anda bukan mangkuk di dapur jiran | hygiene |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1–3 | Bagaimana macro memadankan dan mengulang token? |
| 4–5 | Dua perkara yang mengejutkan: nilai dua kali, dan nama yang tidak kelihatan |
| 6–7 | Menjana struct dan `impl`; rekursi dan hadnya |
| 8 | Berkongsi macro: module, crate, `$crate` |
| 9 | Melihat apa yang sebenarnya dihasilkan |
| 10 | Apabila `macro_rules!` tidak cukup |

---

# BAB 1: Macro Pertama 🌱

```rust
macro_rules! sapa {
    () => {
        println!("Hai, dunia!")
    };
    ($nama:expr) => {
        println!("Hai, {}!", $nama)
    };
    ($nama:expr, $kali:expr) => {
        for _ in 0..$kali {
            println!("Hai, {}!", $nama);
        }
    };
}

fn main() {
    sapa!();
    sapa!("Siti");
    sapa!["Ali", 2]; // (), [] dan {} semuanya sah
}
```

```text
Hai, dunia!
Hai, Siti!
Hai, Ali!
Hai, Ali!
```

```text
macro_rules! sapa {
    ($nama:expr) => { println!("Hai, {}!", $nama) };
     ─────┬─────       ──────────────┬────────────   ┬
       corak                     hasilnya            └─ `;` antara arm
}
```

Arm dicuba dari atas ke bawah, dan yang pertama sepadan digunakan. Itu sama seperti `match`, dengan satu perbezaan yang menyakitkan:

```rust,compile_fail
macro_rules! baca {
    ($e:expr) => { "ungkapan" };
    (if $a:ident maka $b:ident) => { "peraturan" };
}

fn main() {
    println!("{}", baca!(if x maka y));
}
```

```text
error: expected `{`, found `maka`
 --> src/main.rs:7:31
  |
2 |     ($e:expr) => { "ungkapan" };
  |      ------- while parsing argument for this `expr` macro fragment
...
7 |     println!("{}", baca!(if x maka y));
  |                               ^^^^ expected `{`
```

Arm kedua sepadan dengan tepat, tetapi tidak pernah dicuba. Apabila Rust mula membaca `$e:expr` dan ungkapan itu sendiri rosak di tengah jalan, **ia berhenti dengan ralat**. Ia tidak berundur. Peraturannya: **letak arm yang paling khusus di atas.** Tukar susunan dua arm itu, dan kod ini berjalan.

## Fungsi atau Macro?

Tulis fungsi dahulu. Fungsi ada jenis, ada autocomplete, dan ralatnya lebih jelas. Guna macro hanya apabila fungsi tidak boleh:

| Anda perlu | Fungsi? | Macro? |
|---|:---:|:---:|
| Mengira sesuatu daripada nilai | ✔ | |
| Berfungsi untuk banyak jenis | ✔ generik | |
| Bilangan hujah berubah-ubah | slice, jika jenisnya sama | ✔ |
| Mencipta `struct`, `enum`, `impl`, atau fungsi | ✘ | ✔ |
| `return` atau `break` dari kod pemanggil | ✘ | ✔ |
| Mencetak teks ungkapan itu sendiri | ✘ | ✔ `stringify!` |
| Tidak menilai hujah jika tidak perlu | closure | ✔ |

---

# BAB 2: Fragment Specifiers 🔖

`$x:expr` bermaksud "padankan satu ungkapan, dan namakannya `x`". Bahagian selepas `:` menentukan apa yang diterima.

| Fragment | Menerima | Contoh |
|---|---|---|
| `expr` | ungkapan | `2 + 3`, `f(x)`, `"hai"` |
| `ident` | nama | `umur`, `Pekerja` |
| `ty` | jenis | `Vec<u8>` |
| `literal` | literal, termasuk negatif | `-5`, `"hai"`, `true` |
| `tt` | satu token, atau satu kumpulan `(…)` `[…]` `{…}` | apa-apa |
| `pat` | corak | `Some(1..=9) \| None` |
| `block` | blok | `{ let x = 1; x }` |
| `stmt` | pernyataan, **tanpa** `;` di hujung | `let x = 5` |
| `item` | item penuh | `fn f() {}`, `struct A;` |
| `path` | laluan | `std::fmt::Display` |
| `meta` | isi atribut | `derive(Debug)` |
| `vis` | visibility, **boleh kosong** | `pub(crate)`, atau tiada |
| `lifetime` | lifetime | `'a` |

Pilih yang paling sempit. Ralatnya lebih jelas. Simpan `tt` untuk input yang benar-benar bebas.

## `$x:expr` Ialah Satu Unit

Jika anda pernah menulis macro dalam C, anda dilatih menulis `((x) * (x))`. Rust tidak memerlukannya:

```rust
macro_rules! kuasa_dua {
    ($x:expr) => { $x * $x };
}

macro_rules! kuasa_dua_token {
    ($($x:tt)*) => { $($x)* * $($x)* };
}

fn main() {
    let a = 3;
    println!("{}", kuasa_dua!(a + 1));
    println!("{}", 100 / kuasa_dua!(5));
    println!("{}", kuasa_dua_token!(a + 1));
}
```

```text
16
4
7
```

- `$x:expr` sudah dibaca sebagai satu ungkapan. Ia kekal utuh: `(a + 1) * (a + 1)`.
- Hasil macro dalam kedudukan ungkapan juga satu unit: `100 / (5 * 5)`.
- `$($x:tt)*` hanyalah token yang ditampal: `a + 1 * a + 1`. Di sinilah pepijat gaya C kembali.

## Apa yang Boleh Datang Selepas `$x:expr`

Hanya `=>`, `,` atau `;`. Rust mahu kebebasan menambah sintaks ungkapan baharu tanpa merosakkan macro lama. Lihat [Ralat 2](#ralat-2-kata-selepas-expr).

---

# BAB 3: Ulangan ✨

| Tulis | Maksud |
|---|---|
| `$( … )*` | sifar atau lebih |
| `$( … )+` | satu atau lebih |
| `$( … )?` | sifar atau satu |
| `$( … ),*` | sifar atau lebih, dipisahkan oleh `,` |
| `$(,)?` | koma hujung yang boleh ditinggalkan |

Tulis ulangan dalam corak, dan ulang bentuk yang sama dalam hasilnya:

```rust
macro_rules! peta {
    ($($kunci:expr => $nilai:expr),* $(,)?) => {
        std::collections::BTreeMap::from([$(($kunci, $nilai)),*])
    };
}

macro_rules! jumlah {
    ($($n:expr),*) => { 0 $(+ $n)* };
}

fn main() {
    let harga = peta! {
        "teh" => 180,
        "kopi" => 250,
    };
    println!("{harga:?}");
    println!("{} {} {}", jumlah!(), jumlah!(7), jumlah!(1, 2, 3));
}
```

```text
{"kopi": 250, "teh": 180}
0 7 6
```

```text
jumlah!(1, 2, 3)

  $( $n:expr ),*   padan   1 , 2 , 3
  0 $( + $n )*     hasil   0 + 1 + 2 + 3
```

`$(,)?` kelihatan remeh sehingga seseorang menulis koma selepas baris terakhir. Tanpanya: [Ralat 1](#ralat-1-koma-hujung).

Ulangan boleh bersarang: `$( $baris:expr => [ $( $sel:expr ),* ] ),*`. Setiap `$sel` mesti berada di dalam dua lapisan `$( … )` dalam hasilnya, seperti dalam coraknya.

---

# BAB 4: Nilai Sekali Sahaja ⚠️

Kembali kepada sensor. Pembaikannya ialah menilai setiap hujah **sekali**, dan memberi nilainya nama:

```rust
macro_rules! maks {
    ($a:expr, $b:expr) => {
        match ($a, $b) {
            (a, b) => if a > b { a } else { b }
        }
    };
}

fn main() {
    let mut sensor = [31, 28].into_iter();
    let mut baca = || sensor.next().unwrap();

    println!("{}", maks!(baca(), 30));
}
```

```text
31
```

> ⚠️ Menambah kurungan, `if ($a) > ($b) { ($a) }`, **tidak** membaiki apa-apa. Jawapannya masih 28. Kurungan mengubah susunan operasi. Ia tidak mengurangkan bilangan panggilan.

## Kenapa `match`, Bukan `let`?

`{ let a = $a; … }` juga berfungsi untuk nombor. Bezanya muncul apabila hujah meminjam daripada nilai sementara:

```rust,compile_fail,E0716
macro_rules! cetak {
    ($x:expr) => {{
        let x = $x;
        println!("{x}");
    }};
}

fn main() {
    cetak!(String::from("abc").as_str());
}
```

```text
error[E0716]: temporary value dropped while borrowed
 --> src/main.rs:9:12
  |
3 |         let x = $x;
  |                   - temporary value is freed at the end of this statement
4 |         println!("{x}");
  |                    - borrow later used here
...
9 |     cetak!(String::from("abc").as_str());
  |            ^^^^^^^^^^^^^^^^^^^ creates a temporary value which is freed while still in use
```

Nilai sementara dalam `let` biasanya mati pada `;`. Nilai sementara dalam `match` hidup sehingga `match` itu tamat. Dengan `match $x { x => println!("{x}") }`, kod ini berjalan. `assert_eq!` dalam standard library menggunakan `match` atas sebab yang sama.

## 🧠 Brain Teaser #1

Macro ini mencari nilai terkecil. `mahal` dipanggil berapa kali?

```rust
use std::cell::Cell;

macro_rules! min {
    ($a:expr) => { $a };
    ($a:expr, $b:expr) => { if $a < $b { $a } else { $b } };
    ($a:expr, $b:expr, $($baki:expr),+) => { min!(min!($a, $b), $($baki),+) };
}

fn main() {
    let kali = Cell::new(0);
    let mahal = |n: i32| {
        kali.set(kali.get() + 1);
        n
    };

    let kecil = min!(mahal(1), mahal(2), mahal(3), mahal(4));
    println!("{kecil}, {} panggilan", kali.get());
}
```

<details>
<summary>👀 Jawapan</summary>

```text
1, 15 panggilan
```

`min!($a, $b)` ditampal di dua tempat, dan setiap satunya ditampal lagi di dua tempat. Dengan nilai terkecil di hadapan, 10 hujah menghasilkan 1023 panggilan. Susunan lain memberi bilangan yang lain. Versi yang betul menilai setiap hujah sekali:

```rust,ignore
($a:expr $(,)?) => { $a };
($a:expr, $($baki:expr),+ $(,)?) => {
    match ($a, min!($($baki),+)) {
        (a, b) => if a < b { a } else { b }
    }
};
```

Untuk jenis yang sama, `[1, 2, 3].into_iter().min()` tidak memerlukan macro langsung.
</details>

---

# BAB 5: Hygiene 🛡️

```rust
macro_rules! ganda {
    ($x:expr) => {{
        let hasil = $x * 2;
        hasil
    }};
}

fn main() {
    let hasil = 100;
    println!("{} {hasil}", ganda!(hasil + 1));
}
```

```text
202 100
```

`hasil` di dalam macro dan `hasil` di luar ialah **dua pemboleh ubah berbeza**, walaupun ejaannya sama. Compiler menanda setiap nama dengan tempat ia ditulis. Itulah *hygiene*. Ia berfungsi dalam kedua-dua arah: macro tidak merosakkan nama anda, dan anda tidak nampak nama macro.

Untuk mencipta pemboleh ubah yang boleh digunakan oleh pemanggil, pemanggil mesti memberi namanya:

```rust
macro_rules! baca_nombor {
    ($nama:ident, $teks:expr) => {
        let $nama: u32 = $teks.parse().unwrap_or(0);
    };
}

fn main() {
    baca_nombor!(umur, "42");
    println!("{umur}");
}
```

```text
42
```

Had hygiene: ia melindungi **pemboleh ubah tempatan** (dan label). Ia **tidak** melindungi fungsi, jenis, atau module:

```rust
macro_rules! kira {
    () => { harga() };
}

fn main() {
    fn harga() -> u32 {
        2
    }
    println!("{}", kira!());
}
```

```text
2
```

`harga` dicari di tempat macro **dipanggil**. Sebab itu macro yang dikongsi menulis laluan penuh: `std::collections::BTreeMap`, dan `$crate::…` ([Bab 8](#bab-8-berkongsi-macro-)).

---

# BAB 6: Menjana Struct dan `impl` 🏭

Inilah kerja yang langsung tidak boleh dibuat oleh fungsi. Satu `impl` untuk setiap jenis dalam senarai:

```rust
macro_rules! impl_dari_f64 {
    ($($jenis:ident),+ $(,)?) => {
        $(
            impl From<f64> for $jenis {
                fn from(nilai: f64) -> Self {
                    $jenis(nilai)
                }
            }
        )+
    };
}

struct Meter(f64);
struct Kilogram(f64);

impl_dari_f64!(Meter, Kilogram);

fn main() {
    let tinggi: Meter = 1.7.into();
    let berat = Kilogram::from(65.5);
    println!("{} m, {} kg", tinggi.0, berat.0);
}
```

```text
1.7 m, 65.5 kg
```

Standard library membuat perkara yang sama untuk semua jenis nombor.

## Membaca Medan Struct

Macro boleh membaca nama medan jika **seluruh definisi** ditulis di dalamnya:

```rust
macro_rules! dengan_medan {
    (
        $(#[$meta:meta])*
        $vis:vis struct $nama:ident {
            $($medan:ident: $jenis:ty),* $(,)?
        }
    ) => {
        $(#[$meta])*
        $vis struct $nama {
            $($medan: $jenis),*
        }

        impl $nama {
            $vis const MEDAN: &[&str] = &[$(stringify!($medan)),*];
        }
    };
}

dengan_medan! {
    /// Satu baris dalam jadual `pekerja`.
    #[derive(Debug)]
    pub struct Pekerja {
        nama: String,
        umur: u32,
    }
}

fn main() {
    println!("SELECT {} FROM pekerja", Pekerja::MEDAN.join(", "));
    let p = Pekerja { nama: "Aina".into(), umur: 30 };
    println!("{}, {}: {p:?}", p.nama, p.umur);
}
```

```text
SELECT nama, umur FROM pekerja
Aina, 30: Pekerja { nama: "Aina", umur: 30 }
```

- `$(#[$meta:meta])*` menerima `derive` dan juga ulasan `///`, kerana `///` ialah atribut `#[doc = "…"]`.
- `$vis:vis` boleh kosong, jadi `struct` tanpa `pub` juga diterima.
- `stringify!` menukar token kepada teks semasa compile.

Yang **tidak** boleh pada stable:

| Mahu | Keadaan pada 1.100.1 |
|---|---|
| nama baharu daripada nama lama (`nama` → `get_nama`) | `${concat(…)}` tidak stabil (E0658). Guna crate `pastey`, pengganti `paste` |
| mengira ulangan dengan `${count($x)}` | tidak stabil (E0658). Lihat Bab 7 |
| `#[derive(Nama)]` dengan `macro_rules!` | tidak stabil (E0658). Guna proc macro |

---

# BAB 7: Rekursi dan Hadnya 🔄

Macro boleh memanggil dirinya. Corak lazim: ambil satu, proses, dan hantar bakinya. Arm dalaman biasanya bermula dengan `@nama`, supaya ia tidak bertembung dengan input pengguna:

```rust
macro_rules! arahan {
    (@baca) => {};
    (@baca tambah $n:literal ; $($baki:tt)*) => {
        println!("+ {}", $n);
        arahan!(@baca $($baki)*);
    };
    (@baca buang $n:literal ; $($baki:tt)*) => {
        println!("- {}", $n);
        arahan!(@baca $($baki)*);
    };
    (@baca $($lain:tt)*) => {
        compile_error!("arahan! hanya mengenali: tambah …; dan buang …;")
    };
    // Pintu masuk. Mesti di bawah: `$($baki:tt)+` menerima apa-apa, termasuk `@baca`.
    ($($baki:tt)+) => { arahan!(@baca $($baki)+) };
}

fn main() {
    arahan! { tambah "teh"; buang "kopi"; tambah "roti"; }
}
```

```text
+ teh
- kopi
+ roti
```

Arm `compile_error!` itu penting. Tanpanya, `arahan! { jual "teh"; }` jatuh ke pintu masuk, yang menambah satu lagi `@baca`, berulang-ulang. Pengguna melihat "recursion limit reached", bukan kesilapannya.

Corak ini dipanggil *tt muncher*. Ia cara `macro_rules!` membaca bahasa kecil ciptaan anda. Setiap langkah membaca semula semua baki, jadi input yang panjang memperlahankan compile.

**Hadnya 128 lapisan.** Macro yang mengira `1 + kira!(baki)` gagal pada senarai yang panjang:

```text
error: recursion limit reached while expanding `kira!`
  = help: consider increasing the recursion limit by adding a `#![recursion_limit = "256"]` attribute to your crate
```

Selalunya ulangan biasa sudah cukup, tanpa rekursi:

```rust
macro_rules! bilang {
    ($($x:expr),* $(,)?) => {
        <[&str]>::len(&[$(stringify!($x)),*])
    };
}

const N: usize = bilang!(10, 20 + 5, "tiga");

fn main() {
    println!("{N}");
}
```

```text
3
```

---

# BAB 8: Berkongsi Macro 📤

## Dalam Satu Crate

Macro tanpa apa-apa tambahan hanya kelihatan **di bawah** baris ia ditulis, termasuk dalam `mod` yang datang selepasnya. Jika ia ditulis di dalam `mod`, ia hilang apabila `mod` itu tamat. `pub(crate) use` membawanya keluar (cara lama: `#[macro_use]` di atas `mod`):

```rust
mod wang {
    macro_rules! rm {
        ($sen:expr) => { format!("RM{:.2}", f64::from($sen) / 100.0) };
    }
    pub(crate) use rm; // kini ia item biasa, dengan laluan
}

fn main() {
    println!("{}", wang::rm!(1250));
}
```

```text
RM12.50
```

`pub(crate) use` ialah cara yang paling kemas dalam satu crate. Selepas baris itu, susunan fail tidak penting lagi. (`pub macro_rules!` tidak sah.)

## Untuk Crate Lain

`#[macro_export]` menjadikan macro itu awam, dan meletakkannya di **punca crate**, walaupun ia ditulis dalam module. Dua fail ini membentuk crate `alat` dan program yang menggunakannya:

**`alat/src/lib.rs`**

```rust,noplayground
#[doc(hidden)]
pub fn format_rm(sen: u32) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

#[macro_export]
macro_rules! rm {
    ($sen:expr) => { $crate::format_rm($sen) };
}
```

**`src/main.rs`**

```rust,ignore
fn main() {
    println!("{}", alat::rm!(1250));
}
```

```text
RM12.50
```

`$crate` bermaksud "crate tempat macro ini ditulis". Buang `$crate::`, dan `alat` masih compile. Pengguna pula menerima:

```text
error[E0425]: cannot find function `format_rm` in this scope
2 |     println!("{}", alat::rm!(1250));
  |                    ^^^^^^^^^^^^^^^ not found in this scope
```

Dua perkara lagi yang hanya rosak di crate orang lain:

- **Rekursi.** Macro yang memanggil dirinya sebagai `maks!(…)` gagal apabila dipanggil sebagai `alat::maks!(…)`. Tulis `$crate::maks!(…)`.
- **Pembantu mesti `pub`.** Kod yang dihasilkan berada dalam crate pengguna. Tandakan `#[doc(hidden)]` supaya ia tidak muncul dalam dokumentasi.

Oleh itu, uji macro awam dari `tests/`, bukan hanya dari `mod tests`: [Unit Testing](unit_testing.md#bahagian-7-integration-tests-).

---

# BAB 9: Melihat Apa yang Dihasilkan 🔬

## `cargo expand`

`cargo install cargo-expand`, kemudian `cargo expand`. Bagi `println!("{}", kuasa_dua!(a + 1))`, dengan `$x * $x`:

```text
fn main() {
    let a = 3;
    {
        ::std::io::_print(format_args!("{0}\n", (a + 1) * (a + 1)));
    };
}
```

Kurungan itu cara alat tersebut menunjukkan kumpulan yang sudah wujud. Perhatikan juga `println!`: ia sendiri hanyalah macro.

## Kesilapan yang Menunggu Pemanggil

Macro yang tidak pernah dipanggil hampir tidak diperiksa. Ini compile tanpa ralat, dengan amaran `unused macro definition` sahaja:

```rust,noplayground
macro_rules! panjang {
    ($x:expr) => { $x.panjangnya() }; // method ini tidak wujud
}
```

Ralatnya (E0599) muncul apabila macro itu dipanggil. **Setiap arm perlu sekurang-kurangnya satu panggilan dalam ujian.**

## Beri Ralat yang Boleh Dibaca

Tanpa arm terakhir di bawah, pengguna melihat ``no rules expected `daripada` ``. Dengan `compile_error!`, anda menulis mesejnya sendiri:

```rust,compile_fail
macro_rules! peratus {
    ($n:literal) => { f64::from($n) / 100.0 };
    ($($lain:tt)*) => { compile_error!("peratus! perlu satu nombor, contohnya peratus!(6)") };
}

fn main() {
    println!("{}", peratus!(6 daripada 100));
}
```

```text
error: peratus! perlu satu nombor, contohnya peratus!(6)
 --> src/main.rs:3:25
3 |     ($($lain:tt)*) => { compile_error!("peratus! perlu satu nombor, contohnya peratus!(6)") };
  |                         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
7 |     println!("{}", peratus!(6 daripada 100));
  |                    ------------------------ in this macro invocation
```

---

# BAB 10: Procedural Macro 🔧

`macro_rules!` memadankan corak. *Proc macro* ialah **fungsi Rust yang berjalan di dalam compiler**: token masuk, token keluar, dan di tengahnya kod apa sahaja.

| Jenis | Panggilan | Contoh |
|---|---|---|
| derive | `#[derive(Nama)]` | `serde::Serialize`, `thiserror::Error` |
| attribute | `#[nama]` di atas item | `#[tokio::main]` |
| function-like | `nama!(…)` | `sqlx::query!` (`macro_rules!` nipis yang memanggil proc macro) |

Ia mesti tinggal dalam crate sendiri, dengan `[lib] proc-macro = true`:

**`alat/src/lib.rs`**

```rust,ignore
use proc_macro::TokenStream;

/// `#[derive(Ringkasan)]`: hasilnya DITAMBAH selepas struct.
#[proc_macro_derive(Ringkasan)]
pub fn derive_ringkasan(_struct: TokenStream) -> TokenStream {
    TokenStream::new() // belum menghasilkan apa-apa
}

/// `#[biarkan]`: hasilnya MENGGANTIKAN item di bawahnya.
#[proc_macro_attribute]
pub fn biarkan(_hujah: TokenStream, item: TokenStream) -> TokenStream {
    item
}

/// `dua_kali! { … }`: hasilnya menggantikan panggilan itu.
#[proc_macro]
pub fn dua_kali(input: TokenStream) -> TokenStream {
    let mut hasil = input.clone();
    hasil.extend(input);
    hasil
}
```

**`src/main.rs`**

```rust,ignore
use alat::{Ringkasan, biarkan, dua_kali};

#[derive(Ringkasan)]
struct Laporan;

#[biarkan]
fn cetak(_: &Laporan) {
    println!("laporan");
}

fn main() {
    let l = Laporan;
    dua_kali! { cetak(&l); }
}
```

```text
laporan
laporan
```

Crate itu tidak boleh mengeksport fungsi biasa, `struct`, atau `macro_rules!`. Itulah sebabnya anda melihat pasangan seperti `serde` dan `serde_derive`.

## Yang Mana Satu?

| Keperluan | `macro_rules!` | Proc macro |
|---|:---:|:---:|
| Mengulang corak kod | ✔ | berlebihan |
| Membaca medan, jika definisi ditulis di dalam macro | ✔ | ✔ |
| Menambah `impl` pada struct yang ditulis **biasa** (`#[derive]`) | ✘ pada stable | ✔ |
| Mencipta nama baharu (`get_nama`) | perlu `pastey` | ✔ |
| Memeriksa kandungan teks, contohnya SQL | ✘ | ✔ |
| Mengetahui **jenis** sebenar sesuatu ungkapan | ✘ | ✘ juga: ia pun hanya melihat token |
| Crate tambahan, dan masa compile | tiada | crate sendiri, biasanya dengan `syn` dan `quote` |

Proc macro ialah kod biasa yang berjalan pada komputer anda semasa build, dengan akses kepada fail dan rangkaian. Pilih crate itu seperti anda memilih mana-mana program.

Membina derive yang lengkap, langkah demi langkah: [Derive Guide](derive_guide.md#bahagian-10-custom-derive-).

---

# 🔬 Di Bawah Tabir

**Input macro ialah token, bukan kod.** Ia dipecahkan kepada token dahulu, dan itu sahaja syaratnya:

```rust
macro_rules! lima {
    () => { 5 };
}

macro_rules! teks {
    ($($t:tt)*) => { stringify!($($t)*) };
}

macro_rules! buang {
    ($($t:tt)*) => {};
}

buang! { ini bukan Rust: 5 + + jika (maka) { lain } @ ; }

fn main() {
    println!("{}", lima!() + 1);
    println!("{}", teks!(lima!() + 1));
}
```

```text
6
lima!() + 1
```

- `buang!` menerima ayat mengarut, kerana setiap perkataannya token yang sah. Ia menolak `( ]` (`mismatched closing delimiter`) dan `don't` (``prefix `don` is unknown``): kedua-duanya gagal sebelum macro itu bermula.
- **Macro luar berjalan dahulu.** `teks!` menerima token `lima!()`, bukan `5`. Ini bertentangan dengan fungsi, yang hujahnya siap dikira dahulu. Sebab itu anda tidak boleh memberi hasil satu macro kepada macro lain untuk dipadankan.

**Tanda di belakang hygiene.** [Bab 5](#bab-5-hygiene-) berkata compiler menanda setiap nama. Tanda itu boleh dilihat. Bagi `ganda!(hasil + 1)` (ringkasan output `-Zunpretty=expanded,hygiene`, bendera nightly):

```text
let hasil#0 = 100;
let y = {
    let hasil#4 = (hasil#0 + 1) * 2;
    hasil#4
};
```

`#0` ialah kod yang anda tulis. `#4` ialah nama yang lahir daripada kembangan ini. Bagi compiler, `hasil#0` dan `hasil#4` sama berbezanya dengan `a` dan `b`. Kembangan seterusnya mendapat nombor yang lain.

**Kosnya semasa compile.** Tiada macro yang tinggal dalam program siap. Yang tinggal ialah kod hasilnya, **satu salinan bagi setiap panggilan**. Macro lima puluh baris yang dipanggil seratus kali ialah lima ribu baris untuk diperiksa. Letak kerja sebenar dalam fungsi biasa, dan biarkan macro hanya memanggilnya.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Kebanyakan ralat macro tidak mempunyai kod `E0…`, jadi `rustc --explain` tidak membantu. Baca dua tempat: baris panggilan, dan baris di dalam macro.

## Ralat 1: Koma Hujung

```rust,compile_fail
macro_rules! senarai {
    ($($x:expr),*) => { [$($x),*] };
}

fn main() {
    println!("{:?}", senarai![1, 2,]);
}
```

```text
error: unexpected end of macro invocation
 --> src/main.rs:6:36
  |
1 | macro_rules! senarai {
  | -------------------- when calling this macro
...
6 |     println!("{:?}", senarai![1, 2,]);
  |                                    ^ missing tokens in macro arguments
```

**Kenapa:** selepas `,`, corak itu menjangka satu lagi `$x`. **Betulkan:** `($($x:expr),* $(,)?)`.

## Ralat 2: Kata Selepas `expr`

```rust,compile_fail
macro_rules! darab {
    ($a:expr kali $b:expr) => { $a * $b };
}

fn main() {
    println!("{}", darab!(3 kali 4));
}
```

```text
error: `$a:expr` is followed by `kali`, which is not allowed for `expr` fragments
 --> src/main.rs:2:14
  |
2 |     ($a:expr kali $b:expr) => { $a * $b };
  |              ^^^^ not allowed after `expr` fragments
  = note: allowed there are: `=>`, `,` or `;`
```

**Betulkan:** guna `;` sebagai pemisah, `($a:expr ; kali $b:expr)`. Atau guna `$a:tt`, jika hujah itu hanya satu token atau berada dalam kurungan.

## Ralat 3: Pemboleh Ubah yang Tidak Kelihatan

```rust,compile_fail,E0425
macro_rules! buka {
    () => { let sambungan = "db"; };
}

fn main() {
    buka!();
    println!("{sambungan}");
}
```

```text
error[E0425]: cannot find value `sambungan` in this scope
 --> src/main.rs:7:16
  |
1 | macro_rules! buka {
...
7 |     println!("{sambungan}");
  |                ^^^^^^^^^ not found in this scope
help: an identifier with the same name is defined here, but is not accessible due to macro hygiene
 --> src/main.rs:2:17
  |
2 |     () => { let sambungan = "db"; };
  |                 ^^^^^^^^^
```

**Kenapa:** hygiene. **Betulkan:** terima namanya, `($nama:ident) => { let $nama = "db"; }`, atau jadikan macro itu ungkapan: `let sambungan = buka!();`.

## Ralat 4: Ulangan Tanpa `$( … )*`

```rust,compile_fail
macro_rules! cetak {
    ($($x:expr),*) => { println!("{}", $x) };
}

fn main() {
    cetak!(1, 2);
}
```

```text
error: variable `x` is still repeating at this depth
 --> src/main.rs:2:40
  |
2 |     ($($x:expr),*) => { println!("{}", $x) };
  |                                        ^^
```

**Kenapa:** `$x` ialah senarai, tetapi hasilnya hanya ada satu tempat. **Betulkan:** `$( println!("{}", $x); )*`.

## Ralat 5: `;` dalam Kedudukan Ungkapan

```rust,compile_fail
macro_rules! log {
    ($mesej:expr) => { println!("[LOG] {}", $mesej); };
}

fn main() {
    match 1 {
        1 => log!("satu"),
        _ => log!("lain"),
    }
}
```

```text
error: trailing semicolon in macro used in expression position
 --> src/main.rs:2:52
  |
1 | macro_rules! log {
2 |     ($mesej:expr) => { println!("[LOG] {}", $mesej); };
  |                                                    ^
...
7 |         1 => log!("satu"),
  |              ------------ in this macro invocation
```

**Kenapa:** `log!(…);` sebagai pernyataan tidak bermasalah. Dalam `match`, ia mesti menjadi satu ungkapan. **Betulkan:** buang `;`. Jika ada beberapa pernyataan, guna kurungan berganda: `=> {{ a(); b() }}`. Pasangan luar milik macro, dan pasangan dalam menjadi blok.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …macro dipanggil sebelum ditulis? | `cannot find macro … in this scope`. Pindahkannya ke atas, atau guna `pub(crate) use`. |
| …dua ulangan berlainan panjang digunakan bersama? | ``meta-variable `a` repeats 2 times, but `b` repeats 1 time`` |
| …`$x:expr` dihantar kepada macro lain? | Ia menjadi bungkusan tertutup. Arm yang menunggu token `5` tidak lagi mengenalinya. Hantar sebagai `tt`. |
| …macro mengandungi `return`? | Ia keluar daripada fungsi **pemanggil**. Berguna, dan mengejutkan. Nyatakannya dalam dokumentasi. |
| …hujah mengandungi `self`? | Berfungsi jika `self` ditulis oleh pemanggil di dalam method. Jika macro itu sendiri menulis `fn f(&self)`, `self` daripada pemanggil tidak dikenali (E0424). |
| …macro membungkus hujah dalam `unsafe { $e }`? | Pemanggil menjalankan kod `unsafe` tanpa menulis perkataan itu. Nilai `$e` di luar blok `unsafe` dahulu. |
| …saya mahu `rustfmt` mengemaskan isi macro? | Ia mengemaskan panggilan seperti fungsi, `m!(1, 2)`. Sintaks ciptaan anda dibiarkan. |

---

# 🏗️ Makmal: Kaunter Tanpa Ulangan

Satu kaunter pesanan. Programnya berjalan tanpa amaran, tetapi:

- nombor resit melangkau;
- mesej ralat tidak memberitahu berapa stok yang tinggal;
- pesanan yang dibatalkan disimpan, tetapi tidak dapat dibaca semula. Satu varian ditulis di empat tempat, dan dua daripadanya tersilap.

## Kod Permulaan

`cargo new kaunter`, kemudian ganti `src/main.rs`:

```rust
//! Kaunter pesanan sebuah kedai.

// ── Macro ──────────────────────────────────────────────

/// Nilai itu, atau `min` jika nilai itu lebih kecil.
macro_rules! sekurang {
    ($nilai:expr, $min:expr) => {
        if $nilai > $min { $nilai } else { $min }
    };
}

/// Pulangkan `Err` dari fungsi pemanggil jika syarat tidak dipenuhi.
macro_rules! pastikan {
    ($syarat:expr, $mesej:expr) => {
        if !$syarat {
            return Err($mesej.to_string());
        }
    };
}

// ── Status: setiap varian ditulis di empat tempat ──────

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Status {
    Baharu,
    Dibayar,
    Dihantar,
    Dibatal,
}

impl Status {
    pub const SEMUA: &[Status] = &[Status::Baharu, Status::Dibayar, Status::Dihantar];

    pub fn teks(self) -> &'static str {
        match self {
            Status::Baharu => "baharu",
            Status::Dibayar => "dibayar",
            Status::Dihantar => "dihantar",
            Status::Dibatal => "batal",
        }
    }

    pub fn dari_teks(teks: &str) -> Option<Status> {
        match teks {
            "baharu" => Some(Status::Baharu),
            "dibayar" => Some(Status::Dibayar),
            "dihantar" => Some(Status::Dihantar),
            "dibatal" => Some(Status::Dibatal),
            _ => None,
        }
    }
}

// ── Kaunter ────────────────────────────────────────────

struct Kaunter {
    akhir: u32,
}

impl Kaunter {
    fn ambil(&mut self) -> u32 {
        self.akhir += 1;
        self.akhir
    }
}

fn semak(kuantiti: u32, stok: u32) -> Result<(), String> {
    pastikan!(kuantiti > 0, "kuantiti mesti lebih daripada 0");
    pastikan!(kuantiti <= stok, "stok tidak cukup");
    Ok(())
}

fn main() {
    println!("-- resit (bermula dari 1001)");
    let mut kaunter = Kaunter { akhir: 1000 };
    for _ in 0..3 {
        println!("{}", sekurang!(kaunter.ambil(), 1));
    }

    println!("-- semak");
    println!("{:?}", semak(2, 5));
    println!("{:?}", semak(0, 5));
    println!("{:?}", semak(8, 5));

    println!("-- status");
    for s in Status::SEMUA {
        println!("{} -> {:?}", s.teks(), Status::dari_teks(s.teks()));
    }
    println!("jumlah: {}", Status::SEMUA.len());
    let batal = Status::Dibatal;
    println!("disimpan {:?}, dibaca semula {:?}", batal.teks(), Status::dari_teks(batal.teks()));
}
```

```text
-- resit (bermula dari 1001)
1002
1004
1006
-- semak
Ok(())
Err("kuantiti mesti lebih daripada 0")
Err("stok tidak cukup")
-- status
baharu -> Some(Baharu)
dibayar -> Some(Dibayar)
dihantar -> Some(Dihantar)
jumlah: 3
disimpan "batal", dibaca semula None
```

## Langkah 1: Resit yang Tidak Melangkau

Baiki `sekurang!`. Jangan ubah `main`. **Output yang dijangka:** `1001`, `1002`, `1003`.

## Langkah 2: Mesej dengan Nombor

Biarkan `pastikan!` menerima teks format **dan hujahnya**, seperti `println!`. Kemudian tukar baris kedua dalam `semak`:

```rust,ignore
pastikan!(kuantiti <= stok, "stok tinggal {stok}, diminta {}", kuantiti);
```

**Output yang dijangka:** `Err("stok tinggal 5, diminta 8")`. Baris `pastikan!` yang pertama mesti masih berfungsi, tanpa diubah.

## Langkah 3: Satu Sumber Kebenaran

Tulis `enum_teks!`. Buang `enum Status` dan `impl Status` yang ditulis tangan, dan gantikan dengan ini:

```rust,ignore
enum_teks! {
    #[derive(Debug, Clone, Copy, PartialEq)]
    pub enum Status {
        Baharu = "baharu",
        Dibayar = "dibayar",
        Dihantar = "dihantar",
        Dibatal = "dibatal",
    }
}
```

Macro itu mesti menjana enum, `SEMUA`, `teks` dan `dari_teks`. `main` tidak berubah. **Output akhir:**

```text
-- resit (bermula dari 1001)
1001
1002
1003
-- semak
Ok(())
Err("kuantiti mesti lebih daripada 0")
Err("stok tinggal 5, diminta 8")
-- status
baharu -> Some(Baharu)
dibayar -> Some(Dibayar)
dihantar -> Some(Dihantar)
dibatal -> Some(Dibatal)
jumlah: 4
disimpan "dibatal", dibaca semula Some(Dibatal)
```

## Langkah 4: Bukti

Tambah satu baris sahaja: `Dipulangkan = "dipulangkan",`. Output bertambah satu status, dan jumlah menjadi 5. Dalam kod permulaan, berapa tempat yang perlu anda ubah? Berapa daripadanya yang akan diingatkan oleh compiler?

<details>
<summary>💡 Petunjuk 1 — resit</summary>

Berapa kali `$nilai` muncul dalam hasilnya? Kurungan tidak membantu: lihat [Bab 4](#bab-4-nilai-sekali-sahaja-).
</details>

<details>
<summary>💡 Petunjuk 2 — mesej</summary>

`format!` sudah tahu membaca teks format dan hujahnya. Anda hanya perlu menghantar **semua token** selepas koma pertama kepadanya: `$($mesej:tt)+`.
</details>

<details>
<summary>💡 Petunjuk 3 — corak enum</summary>

Mulakan daripada `dengan_medan!` dalam [Bab 6](#bab-6-menjana-struct-dan-impl-). Setiap baris ialah `$varian:ident = $teks:literal`.
</details>

<details>
<summary>💡 Petunjuk 4 — hasil enum</summary>

Empat hasil, empat ulangan daripada senarai yang sama. `$teks` ialah literal, jadi ia sah sebagai corak dalam `match`. Jangan lupa `_ => None` di luar ulangan.
</details>

<details>
<summary>✅ Penyelesaian</summary>

**Langkah 1**

```rust,noplayground
macro_rules! sekurang {
    ($nilai:expr, $min:expr) => {
        match ($nilai, $min) {
            (nilai, min) => if nilai > min { nilai } else { min }
        }
    };
}
```

**Langkah 2**

```rust,noplayground
macro_rules! pastikan {
    ($syarat:expr, $($mesej:tt)+) => {
        if !$syarat {
            return Err(format!($($mesej)+));
        }
    };
}
```

**Langkah 3**

```rust,noplayground
macro_rules! enum_teks {
    (
        $(#[$meta:meta])*
        $vis:vis enum $nama:ident {
            $($varian:ident = $teks:literal),+ $(,)?
        }
    ) => {
        $(#[$meta])*
        $vis enum $nama {
            $($varian),+
        }

        impl $nama {
            $vis const SEMUA: &[$nama] = &[$($nama::$varian),+];

            $vis fn teks(self) -> &'static str {
                match self {
                    $($nama::$varian => $teks,)+
                }
            }

            $vis fn dari_teks(teks: &str) -> Option<$nama> {
                match teks {
                    $($teks => Some($nama::$varian),)+
                    _ => None,
                }
            }
        }
    };
}
```

**Kenapa begini:**

- **`match ($nilai, $min)`** menilai kedua-duanya sekali. `let nilai = $nilai;` dalam blok `{{ … }}` juga betul di sini. `match` hanya lebih selamat apabila hujah meminjam nilai sementara.
- **`!$syarat`** tidak memerlukan kurungan, walaupun syaratnya `kuantiti > 0`. `expr` ialah satu unit.
- **`$($mesej:tt)+`** lebih baik daripada `$fmt:literal, $($x:expr),*`. Semua kebolehan `format!`, termasuk `{stok}` dan `nama = nilai`, datang secara percuma.
- **Ralat "terlupa satu tempat" sudah mustahil**, kerana hanya ada satu tempat. Itulah alasan terbaik untuk menulis macro: bukan untuk menaip kurang, tetapi supaya dua senarai tidak boleh bercanggah.

**Langkah 4:** empat tempat dalam kod permulaan: varian, `SEMUA`, `teks`, dan `dari_teks`. Compiler hanya mengingatkan tentang satu, iaitu `match self` dalam `teks`. Selepas anda membaikinya, compiler senyap. `SEMUA` dan `dari_teks` boleh tertinggal tanpa satu amaran pun, dan itulah yang berlaku kepada `Dibatal`.
</details>

## 🏆 Cabaran

1. Beri dua varian teks yang sama. Apa yang compiler katakan, dan kenapa ia tahu?
2. Tambah `impl std::fmt::Display` kepada `enum_teks!`.
3. Jadikan `sekurang!` menerima tiga nilai atau lebih, dan buktikan setiap hujah masih dinilai sekali.
4. Pindahkan ketiga-tiga macro ke crate library sendiri, dan gunakannya dari crate lain. Adakah mana-mana daripadanya memerlukan `$crate`? Bagaimana pula selepas Cabaran 3, jika `sekurang!` memanggil dirinya?
5. Tulis semula `sekurang!` sebagai fungsi generik. Mana yang lebih baik, dan kenapa?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Beri `Dihantar` dan `Dibatal` teks `"dihantar"`. Ia tetap compile, dengan amaran:

```text
warning: unreachable pattern
   |
   |         Dihantar = "dihantar",
   |                    ---------- matches all the relevant values
   |         Dibatal = "dihantar",
   |                   ^^^^^^^^^^ no value can reach this
   |
   = note: `#[warn(unreachable_patterns)]` (part of `#[warn(unused)]`) on by default
```

Amaran itu benar: `Dibatal` disimpan sebagai `"dihantar"`, dan dibaca semula sebagai `Some(Dihantar)`.

Compiler tidak tahu apa-apa tentang `enum_teks!`. Ia hanya melihat hasilnya: satu `match` biasa dengan dua cabang yang sama. Itulah kelebihan menghasilkan `match` dan bukan, contohnya, `HashMap`: semakan compiler datang percuma. Untuk menjadikannya ralat, letakkan `#[deny(unreachable_patterns)]` di atas `$vis fn dari_teks` dalam macro.

</details>

<details><summary>Jawapan 2</summary>

Tambah selepas `impl $nama { … }`, dalam hasil macro yang sama:

```rust,ignore
        impl ::std::fmt::Display for $nama {
            fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
                f.pad(match self {
                    $($nama::$varian => $teks,)+
                })
            }
        }
```

```rust,ignore
    println!("[{:<10}] {}", Status::Baharu, Status::Dibatal); // [baharu    ] dibatal
```

- `f.pad` menghormati lebar seperti `{:<10}`. `write!(f, "{}", …)` mengabaikannya, dan jadual anda tidak lagi sejajar.
- `match self` di sini tidak memanggil `self.teks()`, kerana `teks` mengambil `self`. Ia hanya berfungsi jika enum itu `Copy`, dan `derive` ditulis oleh pengguna macro, bukan oleh macro.

</details>

<details><summary>Jawapan 3</summary>

```rust
macro_rules! sekurang {
    ($nilai:expr $(,)?) => { $nilai };
    ($nilai:expr, $($baki:expr),+ $(,)?) => {
        match ($nilai, sekurang!($($baki),+)) {
            (a, b) => if a > b { a } else { b }
        }
    };
}

fn main() {
    let mut dinilai = Vec::new();
    let mut n = |x: i32| {
        dinilai.push(x);
        x
    };
    assert_eq!(sekurang!(n(3), n(9), n(5), n(1)), 9);
    assert_eq!(dinilai, [3, 9, 5, 1]); // setiap satu sekali, dari kiri ke kanan

    assert_eq!(sekurang!(2, 7), 7); // dua nilai masih berfungsi
}
```

Setiap hujah muncul **sekali** dalam hasilnya: sama ada sebagai `$nilai`, atau dihantar kepada panggilan seterusnya. `a` dan `b` pada setiap lapisan ialah pemboleh ubah berbeza, berkat [hygiene](#bab-5-hygiene-).

</details>

<details><summary>Jawapan 4</summary>

Tambah `#[macro_export]` di atas setiap macro dalam `alat/src/lib.rs`. Kemudian, dari crate lain:

```rust,ignore
alat::enum_teks! {
    #[derive(Debug, Clone, Copy, PartialEq)]
    pub enum Status { Baharu = "baharu", Dibatal = "dibatal" }
}

fn semak(kuantiti: u32, stok: u32) -> Result<(), String> {
    alat::pastikan!(kuantiti <= stok, "stok tinggal {stok}");
    Ok(())
}

fn main() {
    println!("{:?} {:?}", semak(8, 5), Status::dari_teks("dibatal"));
    println!("{}", alat::sekurang!(3, 9, 5));
}
```

```text
Err("stok tinggal 5") Some(Dibatal)
9
```

**Tiada satu pun versi makmal memerlukan `$crate`.** Kod yang dihasilkannya hanya menyebut nama pengguna sendiri dan nama prelude (`Err`, `Some`, `format!`), yang wujud di setiap crate.

Selepas Cabaran 3, `sekurang!` perlu. Dengan `sekurang!(…)` di dalamnya, baris terakhir tadi memberi ``cannot find macro `sekurang` in this scope``. Yang mengelirukan: pengguna yang menulis `use alat::sekurang;` tidak mendapat ralat itu. Betulkan di dalam macro:

```rust,ignore
        match ($nilai, $crate::sekurang!($($baki),+)) {
```

</details>

<details><summary>Jawapan 5</summary>

```rust
fn sekurang<T: PartialOrd>(nilai: T, min: T) -> T {
    if nilai > min { nilai } else { min }
}

fn main() {
    let mut akhir = 1000;
    let mut ambil = || {
        akhir += 1;
        akhir
    };
    assert_eq!(sekurang(ambil(), 1), 1001);
    assert_eq!(sekurang(ambil(), 1), 1002); // tidak melangkau
    assert_eq!([3, 9, 5].into_iter().fold(0, sekurang), 9); // fungsi ialah nilai
}
```

Fungsi lebih baik. Bug dalam Langkah 1 **tidak boleh ditulis** di sini, kerana hujah fungsi sentiasa dinilai sekali. Jenisnya tertulis pada tandatangan, ralatnya menunjuk ke tempat panggilan, dan ia boleh dihantar kepada `fold`.

Malah fungsi itu pun jarang perlu: `kaunter.ambil().max(1)` sudah ada dalam `std`, dan `[a, b, c].into_iter().max()` untuk senarai.

Macro menang dalam dua keadaan sahaja: bilangan hujah yang berubah-ubah, dan `const X: u32 = sekurang!(3, 9);`, kerana fungsi generic dengan `PartialOrd` tidak boleh dipanggil dalam `const` pada Rust stable. `pastikan!` dan `enum_teks!` pula memang mesti menjadi macro: satu memanggil `return` bagi pihak pemanggil, dan satu lagi mencipta jenis.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Yang mana **mesti** macro?

- A) Mencari nilai terbesar daripada dua nombor  B) Mencipta `impl` untuk lapan jenis  C) Menggabungkan dua `String`  D) Membaca fail

<details><summary>Jawapan</summary>

**B.** Fungsi tidak boleh mencipta item. Yang lain ialah fungsi biasa atau generik.
</details>

**2. Ramal output.**

```rust
macro_rules! apa {
    ($n:ident) => { "nama" };
    ($e:expr) => { "ungkapan" };
    ($($t:tt)*) => { "token" };
}

fn main() {
    println!("{} {} {} {}", apa!(a), apa!(1 + 2), apa!(a b), apa!());
}
```

<details><summary>Jawapan</summary>

```text
nama ungkapan token token
```

`a b` bukan satu nama, dan bukan satu ungkapan. Tiada satu pun yang **rosak** di tengah jalan: `a` dibaca dengan baik, cuma ada baki. Jadi Rust beralih ke arm seterusnya. Panggilan kosong juga sampai ke `tt`.
</details>

**3. Cari bug.** `($e:expr) => { if $e.is_err() { println!("gagal: {:?}", $e); } }`

<details><summary>Jawapan</summary>

`$e` dinilai dua kali apabila gagal. Jika `$e` ialah bayaran atau `INSERT`, ia dicuba dua kali. Tulis `if let Err(e) = $e { … }`.
</details>

**4. Betulkan.** Macro `#[macro_export]` ini berfungsi dalam crate sendiri, tetapi pengguna melihat "cannot find macro `hampir`": `($a:expr, $b:expr) => { hampir!($a, $b, 1e-9) };`

<details><summary>Jawapan</summary>

`$crate::hampir!($a, $b, 1e-9)`. Tanpa `$crate`, nama itu dicari dalam crate pengguna.
</details>

**5. Terangkan.** Kenapa `let temp` di dalam macro tidak merosakkan `temp` anda, tetapi `fn bantu` di dalam macro boleh bertembung dengan `bantu` anda?

<details><summary>Jawapan</summary>

Hygiene `macro_rules!` meliputi pemboleh ubah tempatan dan label sahaja. Item seperti fungsi dan struct dilihat oleh semua orang dalam module itu.
</details>

**6. Senario.** Rakan anda mahu macro `simpan!(pengguna, db)` untuk menggantikan tiga baris yang berulang di lima tempat. Apa nasihat anda?

<details><summary>Jawapan</summary>

Fungsi. Tiada hujah berubah-ubah, tiada item dicipta, dan jenisnya diketahui. Fungsi memberi ralat yang jelas dan boleh diuji. Pertimbangkan macro hanya jika fungsi itu tidak dapat ditulis.
</details>

---

# 📌 Intipati

- Macro menampal **kod**. Setiap `$x` yang dijalankan ialah satu penilaian lagi.
- `$x:expr` ialah satu unit. Kurungan gaya C tidak perlu, dan tidak membaiki penilaian berganda.
- Arm yang khusus di atas. Ralat di dalam `$e:expr` tidak berundur.
- Hygiene melindungi pemboleh ubah tempatan, bukan fungsi atau jenis.
- Macro untuk crate lain: `#[macro_export]`, `$crate::`, dan ujian dari luar.
- Alasan terbaik untuk macro: satu senarai yang menjana beberapa tempat, supaya semuanya sentiasa sama.
- Fungsi dahulu.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Unsafe Rust](unsafe_rust.md) | **Seterusnya:** janji yang compiler tidak dapat periksa |
| [Derive](derive_guide.md) | Menulis proc macro yang lengkap |
| [Match & Pattern Matching](match_advanced.md) | Corak yang sama, untuk nilai |
| [Unit Testing](unit_testing.md) | Menguji macro dari luar crate |
| [Modules](modules_project_structure.md) | `pub(crate) use`, laluan, dan visibility |

---

# 📋 Rujukan Pantas: `macro_rules!`

| Mahu | Tulis |
|---|---|
| senarai, koma hujung dibenarkan | `($($x:expr),* $(,)?)` |
| pasangan | `($($k:expr => $v:expr),* $(,)?)` |
| nilai sekali | `match $x { x => … }` |
| hasil sebagai blok | `=> {{ …; hasil }}` |
| hantar kepada `format!` | `$($t:tt)+` dan `format!($($t)+)` |
| atribut dan visibility | `$(#[$m:meta])* $vis:vis struct $nama:ident` |
| token kepada teks | `stringify!($x)` |
| ralat sendiri | `compile_error!("…")` |
| guna dalam crate ini | `pub(crate) use nama;` |
| guna dari crate lain | `#[macro_export]` dan `$crate::…` |
| lihat hasilnya | `cargo expand` |

---

*Penggera kini menerima 31, dan sensor dibaca sekali. Kadang-kadang pembaikan terbaik ialah memberi sesuatu itu nama.* 🦀
