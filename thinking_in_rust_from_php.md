# 🧠 Thinking in Rust sebagai PHP Developer

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Mula di sini** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Head First Rust (Lawatan Pantas)](head-first.md)
>
> 🎯 **Anda akan boleh:**
> - kenal pasti tabiat PHP yang compile dalam Rust tetapi masih salah
> - baca tandatangan fungsi: siapa memiliki, apa yang boleh tiada, apa yang boleh gagal
> - pilih antara `Vec`, `HashMap`, `struct` dan `enum` bagi satu array PHP
> - elak fungsi yang nampak setara tetapi berlainan maksud
> - terangkan beza proses Rust yang hidup lama dengan satu request PHP
>
> ➡️ **Seterusnya:** [Debugging & Baca Error Compiler](debugging_guide.md) · 🔗 **Berkaitan:** [Cheat Sheet (PHP → Rust)](cheat-sheet.md), [Null vs Rust](null_vs_rust.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi satu perkara: **tabiat fikiran** PHP yang perlu ditukar, dan kenapa. Ia bukan kamus.
> "Fungsi PHP ini, apa setaranya?" → [Cheat Sheet (PHP → Rust)](cheat-sheet.md). `?->` dan `??` → [Null vs Rust](null_vs_rust.md).
>
> Setiap contoh PHP di sini **dijalankan** dengan PHP 8.3.22 (`display_errors=1`, `error_reporting=-1`), dan setiap contoh Rust dengan rustc 1.100.1,
> edition 2024. PHP 5 dan 7 berbeza dalam beberapa perkara, terutamanya bahagi dengan sifar dan perbandingan `==`. Nama fail dalam mesej PHP dipendekkan.
>
> 🧭 Bab ini lawatan, bukan ujian. Pemilikan, trait dan `Result` masing-masing ada bab penuh kemudian. Tujuan di sini ialah supaya anda **tidak terkejut**.

---

## 🎬 Senario: Jumlah yang Senyap

Tiga harga (dalam sen) datang daripada fail yang dieksport oleh Excel. Satu daripadanya ada koma.

```php
<?php
$harga = ["250", "1,200", "90"];
$jumlah = 0;
foreach ($harga as $h) {
    $jumlah += (int) $h;
}
echo "Jumlah: $jumlah sen\n";
```

```text
Jumlah: 341 sen
```

Jawapan yang betul ialah 1540. `(int) "1,200"` memberi `1`: PHP membaca sehingga aksara pertama yang bukan digit, dan berhenti. Tiada amaran, walaupun
semua amaran dihidupkan.

Anda sedang belajar Rust, jadi anda menterjemahkannya. `(int)` menjadi `parse()`. Tetapi `parse()` memulangkan `Result`, dan itu menyusahkan, jadi:

```rust
fn main() {
    let harga = ["250", "1,200", "90"];
    let mut jumlah = 0;
    for h in harga {
        jumlah += h.parse().unwrap_or(0);
    }
    println!("Jumlah: {jumlah} sen");
}
```

```text
Jumlah: 340 sen
```

Ia compile. Tiada amaran. Dan ia **juga salah**, dengan cara yang sama: senyap. Bahasanya bertukar; tabiatnya tidak. `unwrap_or(0)` bermaksud "kalau rosak,
buat-buat ia sifar".

Rust sudah cuba memberitahu anda. `Result` ialah soalan: *"apa yang patut berlaku jika ini bukan nombor?"* Jawab soalan itu:

```rust
fn main() {
    let harga = ["250", "1,200", "90"];
    let mut jumlah = 0;
    for h in harga {
        match h.parse::<i64>() {
            Ok(n) => jumlah += n,
            Err(e) => println!("{h:?} ditolak: {e}"),
        }
    }
    println!("Jumlah: {jumlah} sen (tidak lengkap jika ada yang ditolak)");
}
```

```text
"1,200" ditolak: invalid digit found in string
Jumlah: 340 sen (tidak lengkap jika ada yang ditolak)
```

(Adil kepada PHP: `filter_var("1,200", FILTER_VALIDATE_INT)` memulangkan `false`. Cara yang betul **ada**. Bezanya ialah cara mana yang lebih pendek ditaip.)

**Masalahnya bukan sintaks Rust. Masalahnya menulis PHP dengan sintaks Rust.**

## 🤔 Fikir Dulu

Jawab dengan naluri PHP anda, kemudian semak.

1. Anda memberi satu array kepada fungsi. Selepas itu, adakah anda masih memilikinya?
2. Sebuah fungsi boleh gagal. Bagaimana pemanggilnya tahu, **tanpa** membaca dokumentasi?
3. Anda menyimpan kiraan dalam `static`. Berapa nilainya pada request kedua?
4. `"0"`: kosong, atau tidak?

<details>
<summary>💡 Petunjuk</summary>

1. PHP: ya. Rust: terpulang kepada tandatangan fungsi. [Bab 2](#bab-2-siapa-memiliki-nilai-ini-).
2. PHP: ia tidak tahu. Rust: jenis pulangannya. [Bab 6](#bab-6-exception--resultt-e-).
3. PHP biasa: bermula semula. Rust: bersambung. [Bab 9](#bab-9-satu-request-lawan-satu-proses-).
4. `empty("0")` ialah `true`. `"0".is_empty()` ialah `false`. [Bab 10](#bab-10-nampak-sama-tetapi-tidak-).
</details>

## 🗺️ Visual: Bila Kesilapan Ditemui

```text
              menaip        compile         ujian        production
                │              │              │               │
 PHP            │              ✗ (tiada)      │  ◄── jenis salah, null, kunci
                │                             │      tiada, case tertinggal
                │                             │
 Rust           │  ◄── jenis salah, null,     │  ◄── logik salah, input rosak,
                │      case tertinggal,       │      index luar had, bahagi sifar
                │      dua pemilik            │
                ▼                             ▼
            murah dibaiki                mahal dibaiki
```

Rust tidak menghapuskan bug. Ia mengalihkan **satu kelas** bug ke kiri. Yang di kanan masih ada, dan masih memerlukan ujian.

## 🧾 Analogi: Kaunter dan Borang

Pejabat PHP menerima borang yang tidak lengkap. Kerani meneka: ruang kosong dianggap sifar, tulisan yang tidak jelas dibaca separuh. Barisan bergerak laju, dan
kesilapan ditemui di hujung bulan.

Pejabat Rust menolak borang itu di kaunter, dan menunjukkan ruang yang salah. Barisan lebih perlahan pada minggu pertama. Tetapi apa yang sampai ke meja
belakang sentiasa lengkap, jadi tiada siapa di belakang perlu menyemak semula.

---

## Peta Pembelajaran

```text
Bab 1  → Pemboleh ubah
Bab 2  → Siapa memiliki nilai ini?
Bab 3  → Jenis: janji yang ditepati
Bab 4  → Satu array → empat jenis
Bab 5  → null → Option
Bab 6  → Exception → Result
Bab 7  → Class → struct + impl + trait
Bab 8  → Fungsi dan closure
Bab 9  → Satu request lawan satu proses
Bab 10 → Nampak sama, tetapi tidak
🧪     → Dari Salah ke Betul: 6 Ralat
🏗️     → Makmal: Borang Pesanan
```

---

# BAB 1: Pemboleh Ubah 📦

```php
<?php
$x = 5;
$x = "hello";   // dibenarkan
$x = null;      // dibenarkan
var_dump($x);
```

```text
NULL
```

Dalam PHP, **nilai** ada jenis, tetapi **nama** tidak. Dalam Rust, nama itu juga ada jenis, dan jenis itu tetap. Dua perkara berbeza daripada PHP:

```rust
fn main() {
    let harga = 250; // tidak boleh berubah
    let mut stok = 10; // boleh berubah, tetapi sentiasa nombor
    stok -= 1;

    let nama = "kopi"; // teks
    let nama = nama.len(); // pemboleh ubah BARU, nama sama, jenis nombor
    println!("{harga} {stok} {nama}");
}
```

```text
250 9 4
```

- **Tidak berubah ialah lalai.** Tulis `mut` hanya jika perlu. Pembaca kod anda kemudian tahu apa yang perlu diawasi.
- **Shadowing** (`let` kali kedua) mencipta pemboleh ubah baru. Ia kelihatan seperti PHP, tetapi yang lama tidak diubah; ia ditutup.

**Tukar fikiran:** "bekas yang boleh diisi apa-apa" → "nama bagi satu nilai, dengan jenis yang dijanjikan". Lagi: [Asas Bahasa](asas_bahasa.md).

---

# BAB 2: Siapa Memiliki Nilai Ini? 🔑

Ini perubahan yang paling besar. PHP ada **dua** peraturan, dan anda sudah biasa sehingga tidak perasan:

```php
<?php
class Pekerja { public function __construct(public string $nama) {} }

$a = [1, 2];
$b = $a;            // array: SALINAN
$b[] = 3;
echo count($a), "\n";

$p = new Pekerja("Ali");
$q = $p;            // object: pemegang yang SAMA
$q->nama = "Siti";
echo $p->nama, "\n";
```

```text
2
Siti
```

Array disalin, object dikongsi. Siapa yang membersihkannya? PHP, kemudian, dengan mengira rujukan. Rust menggantikan kedua-dua peraturan itu dengan satu
soalan yang anda jawab **dalam tandatangan fungsi**:

| Anda tulis | Maksud | Selepas panggilan, pemanggil |
|---|---|---|
| `f(v)` | **beri** | tidak lagi memilikinya |
| `f(&v)` | **pinjamkan** untuk dibaca | masih memilikinya |
| `f(&mut v)` | **pinjamkan** untuk diubah | masih memilikinya, mungkin berubah |
| `f(v.clone())` | beri **salinan** | masih memilikinya |

(Nombor, `bool` dan `char` disalin sahaja, seperti dalam PHP.)

## 🧠 Brain Teaser #1

Naluri PHP: "saya beri `$senarai` kepada fungsi, dan saya masih ada `$senarai`." Apa yang berlaku di sini?

```rust,compile_fail,E0382
fn jumlah(v: Vec<i32>) -> i32 {
    v.iter().sum()
}

fn main() {
    let senarai = vec![1, 2, 3];
    let j = jumlah(senarai);
    println!("{senarai:?} {j}");
}
```

<details>
<summary>👀 Jawapan</summary>

Tidak compile. `Vec<i32>` dalam tandatangan bermaksud fungsi itu **mengambil** senarai. Selepas panggilan, `main` tidak memilikinya lagi. Fungsi ini hanya membaca,
jadi ia patut meminjam:

```rust
fn jumlah(v: &[i32]) -> i32 {
    v.iter().sum()
}

fn main() {
    let senarai = vec![1, 2, 3];
    let j = jumlah(&senarai);
    println!("{senarai:?} {j}");
}
```

```text
[1, 2, 3] 6
```

Reaksi PHP yang biasa ialah menambah `.clone()` sehingga ia compile. Ia berjaya, tetapi anda membayar salinan untuk mengelak satu aksara `&`.
</details>

## `&` Bukan `&`

PHP juga ada `&`, dan ia **bukan** benda yang sama. Rujukan PHP ialah nama kedua yang kekal hidup selepas gelung:

```php
<?php
$harga = [10, 20, 30];
foreach ($harga as &$h) {
    $h *= 2;
}
foreach ($harga as $h) {
    // tidak berbuat apa-apa!
}
echo implode(" ", $harga), "\n";
```

```text
20 40 40
```

Bukan `20 40 60`. `$h` masih menunjuk ke elemen terakhir, dan gelung kedua menulis ke dalamnya. Dalam Rust, pinjaman tamat bersama gelung:

```rust
fn main() {
    let mut harga = vec![10, 20, 30];
    for h in &mut harga {
        *h *= 2;
    }
    for h in &harga {
        let _ = h;
    }
    println!("{harga:?}");
}
```

```text
[20, 40, 60]
```

Peraturannya: pada satu masa, **banyak pembaca** (`&`) atau **satu penulis** (`&mut`), tidak kedua-duanya. Penerangan penuh: [Ownership](ownership.md).

---

# BAB 3: Jenis — Janji yang Ditepati 🔒

Jenis PHP bukan "cadangan". Jika anda mengisytiharkannya, PHP menguatkuasakannya, tetapi **semasa berjalan**, dan dengan penukaran automatik:

```php
<?php
function kira(int $a, int $b): int { return $a + $b; }

echo kira("7", 5), "\n";    // "7" ditukar menjadi 7
echo kira(null, 5), "\n";
```

```text
12
Fatal error: Uncaught TypeError: kira(): Argument #1 ($a) must be of type int, null given
```

Dengan `declare(strict_types=1)`, `"7"` juga ditolak. Rust seperti `strict_types` yang sentiasa hidup, disemak **sebelum** program berjalan, dan tanpa pengecualian:

```rust
fn main() {
    let sen: i64 = 1250;
    let kadar: f64 = 0.5;
    // sen * kadar             // tidak compile: i64 dengan f64
    let separuh = sen as f64 * kadar;

    println!("{separuh}");
    println!("{} {}", 7 / 2, 7.0 / 2.0);
    println!("{:?} {}", 10_i32.checked_div(0), 1.0 / 0.0);
}
```

```text
625
3 3.5
None inf
```

| | PHP 8 | Rust |
|---|---|---|
| `7 / 2` | `3.5` | `3` (integer dengan integer) |
| `a / b`, `b` ialah 0 | `DivisionByZeroError` | integer: **panic** (`10 / 0` yang ditulis terus: tidak compile); `checked_div` memberi `None` |
| `1.0 / 0.0` | `DivisionByZeroError` | `inf` |
| nombor terlalu besar | bertukar menjadi `float` | panic dalam debug, **berbalik** dalam release |

Baris terakhir penting bagi wang: [Cargo › Senario](cargo.md). Penukaran jenis: [Type Conversions](type_conversions.md).

---

# BAB 4: Satu Array → Empat Jenis 🗃️

`array` PHP ialah senarai, kamus, rekod dan beg campuran sekali gus. Rust bertanya yang mana satu yang anda maksudkan:

| Dalam PHP anda tulis | Anda sebenarnya bermaksud | Rust |
|---|---|---|
| `[250, 90, 180]` | senarai benda yang sama | `Vec<i64>` |
| `["kopi" => 250, "teh" => 180]` | carian mengikut kunci | `HashMap<String, i64>` |
| `["nama" => "Ali", "umur" => 25]` | **rekod** dengan medan tetap | `struct` |
| `[1, "hello", true]` | salah satu daripada beberapa bentuk | `enum` |

Baris ketiga ialah yang paling kerap tersilap. Tabiat PHP membawa kepada `HashMap<String, String>` untuk segala-galanya. Gunakan `struct`:

```rust
#[derive(Debug)]
struct Pekerja {
    nama: String,
    umur: u32,
}

#[derive(Debug)]
enum Bayaran {
    Tunai,
    Kad { empat_akhir: String },
}

fn main() {
    let p = Pekerja { nama: "Ali".to_string(), umur: 25 };
    println!("{} {}", p.nama, p.umur); // p.nmaa tidak akan compile

    for b in [Bayaran::Tunai, Bayaran::Kad { empat_akhir: "4242".to_string() }] {
        match b {
            Bayaran::Tunai => println!("tunai"),
            Bayaran::Kad { empat_akhir } => println!("kad …{empat_akhir}"),
        }
    }
}
```

```text
Ali 25
tunai
kad …4242
```

`$p["nmaa"]` dalam PHP: satu amaran, kemudian `null`. `p.nmaa` dalam Rust: tidak compile.

(PHP 8.1 ke atas ada `enum` juga, dan `match`. Bezanya: kes yang tertinggal dalam `match` PHP ialah `UnhandledMatchError` semasa berjalan; dalam Rust ia ralat compile.)

**Akses:** `$a["tiada"]` memberi amaran dan `null`, dan program diteruskan. `map["tiada"]` dan `v[10]` dalam Rust **panic**. Apabila sesuatu mungkin tiada, guna
`.get(…)`, yang memulangkan `Option`. Lagi: [Vec](vector.md), [HashMap](hashmap.md), [Struct & Enum](struct_enum.md).

---

# BAB 5: null → Option 🚫

```php
<?php
class Pekerja { public function __construct(public string $nama) {} }
function cari(int $id): ?Pekerja { return $id === 1 ? new Pekerja("Ali") : null; }

echo cari(9)->nama;
echo "sampai sini\n";
```

```text
Warning: Attempt to read property "nama" on null
sampai sini
```

Tandatangan PHP itu jujur (`?Pekerja`), tetapi tiada apa yang **memaksa** pemanggil membacanya. Dalam Rust, `Option<Pekerja>` ialah jenis yang **berlainan** daripada
`Pekerja`:

```rust,compile_fail,E0609
struct Pekerja {
    nama: String,
}

fn cari(id: u32) -> Option<Pekerja> {
    if id == 1 { Some(Pekerja { nama: "Ali".to_string() }) } else { None }
}

fn main() {
    println!("{}", cari(9).nama);
}
```

```text
error[E0609]: no field `nama` on type `Option<Pekerja>`
help: one of the expressions' fields has a field of the same name
```

⚠️ Compiler menawarkan `.unwrap()`. Itu menukar ralat compile kepada **panic**. Buka kotak itu dengan sengaja:

```rust
struct Pekerja {
    nama: String,
}

fn cari(id: u32) -> Option<Pekerja> {
    if id == 1 { Some(Pekerja { nama: "Ali".to_string() }) } else { None }
}

fn main() {
    for id in [1, 9] {
        match cari(id) {
            Some(p) => println!("{id}: {}", p.nama),
            None => println!("{id}: tiada"),
        }
    }
}
```

```text
1: Ali
9: tiada
```

**Tukar fikiran:** "ingat untuk menyemak null" → "jenis itu tidak membenarkan saya lupa". Dan lebih penting: `Pekerja` **tanpa** `Option` dijamin ada. Terjemahan `??` dan
`?->`: [Null vs Rust](null_vs_rust.md).

---

# BAB 6: Exception → Result\<T, E\> 🚨

```php
<?php
function bacaHad(string $teks): int {
    $n = filter_var($teks, FILTER_VALIDATE_INT);
    if ($n === false) {
        throw new InvalidArgumentException("had tidak sah: $teks");
    }
    return $n;
}

try {
    echo bacaHad("banyak"), "\n";
} catch (InvalidArgumentException $e) {
    echo "Ralat: ", $e->getMessage(), "\n";
}
```

```text
Ralat: had tidak sah: banyak
```

Baca tandatangannya sahaja: `bacaHad(string $teks): int`. Ia tidak menyebut kegagalan. Rust meletakkannya dalam jenis pulangan:

```rust
fn baca_had(teks: &str) -> Result<i64, String> {
    match teks.parse() {
        Ok(n) => Ok(n),
        Err(_) => Err(format!("had tidak sah: {teks}")),
    }
}

fn jumlah(a: &str, b: &str) -> Result<i64, String> {
    Ok(baca_had(a)? + baca_had(b)?) // ? = jika Err, pulangkan Err itu sekarang
}

fn main() {
    println!("{:?}", jumlah("5", "7"));
    println!("{:?}", jumlah("5", "banyak"));
}
```

```text
Ok(12)
Err("had tidak sah: banyak")
```

| PHP | Rust | Beza |
|---|---|---|
| `throw` | `return Err(…)` | nilai biasa, bukan lompatan |
| exception naik sendiri | `?` | naik **hanya** jika anda menulis `?`; pembaca nampak setiap tempat |
| `catch` | `match` | |
| `finally` | tidak perlu | fail dan sambungan ditutup sendiri apabila pemiliknya tamat |
| terlupa `catch` | terlupa membuka `Result` | PHP: gagal semasa berjalan. Rust: nilainya **tidak boleh digunakan** |

Contoh baris terakhir:

```rust,compile_fail,E0599
use std::fs;

fn main() {
    let kandungan = fs::read_to_string("tiada.txt");
    println!("{}", kandungan.len());
}
```

```text
error[E0599]: no method named `len` found for enum `Result<T, E>` in the current scope
```

⚠️ Satu kes di mana Rust **lebih senyap**: jika anda tidak menggunakan nilainya langsung. `fs::write(…);` yang gagal hanya memberi *warning* semasa compile
(`unused Result that must be used`), dan program diteruskan. Exception PHP yang tidak ditangkap menghentikan skrip. Jangan abaikan warning itu.

**Panic bukan exception.** `panic!` ialah untuk "ini tidak sepatutnya berlaku", bukan untuk input pengguna yang rosak. Jangan cuba menangkapnya seperti `catch`.
Merancang ralat: [Error Handling](error_handling.md).

(Perangkap PHP yang berkaitan: `catch (Exception $e)` **tidak** menangkap `DivisionByZeroError` atau `TypeError`; kedua-duanya ialah `Error`.)

---

# BAB 7: Class → struct + impl + trait 🏗️

Class PHP mencampurkan tiga benda. Rust memisahkannya: **data** (`struct`), **kelakuan** (`impl`), dan **janji** (`trait`).

```php
<?php
interface BolehCetak { public function cetak(): string; }

class Pekerja implements BolehCetak {
    public function __construct(protected string $nama, protected int $gajiSen) {}
    public function cetak(): string {
        return sprintf("%s: RM%.2f", $this->nama, $this->gajiSen / 100);
    }
}

class PekerjaKanan extends Pekerja {
    public function __construct(string $nama, int $gajiSen, private int $tahun) {
        parent::__construct($nama, $gajiSen);
    }
    public function cetak(): string { return parent::cetak() . " ({$this->tahun} tahun)"; }
}

foreach ([new Pekerja("Ali", 350000), new PekerjaKanan("Siti", 520000, 12)] as $p) {
    echo $p->cetak(), "\n";
}
```

```text
Ali: RM3500.00
Siti: RM5200.00 (12 tahun)
```

```rust
trait BolehCetak {
    fn cetak(&self) -> String;
}

struct Pekerja {
    nama: String,
    gaji_sen: i64,
}

impl Pekerja {
    fn baru(nama: &str, gaji_sen: i64) -> Pekerja {
        Pekerja { nama: nama.to_string(), gaji_sen }
    }
}

impl BolehCetak for Pekerja {
    fn cetak(&self) -> String {
        format!("{}: RM{}.{:02}", self.nama, self.gaji_sen / 100, self.gaji_sen % 100)
    }
}

struct PekerjaKanan {
    asas: Pekerja, // MENGANDUNGI, bukan mewarisi
    tahun: u32,
}

impl BolehCetak for PekerjaKanan {
    fn cetak(&self) -> String {
        format!("{} ({} tahun)", self.asas.cetak(), self.tahun)
    }
}

fn main() {
    let ali = Pekerja::baru("Ali", 350_000);
    let siti = PekerjaKanan { asas: Pekerja::baru("Siti", 520_000), tahun: 12 };
    println!("{}", ali.cetak());
    println!("{}", siti.cetak());
}
```

```text
Ali: RM3500.00
Siti: RM5200.00 (12 tahun)
```

- **Tiada `extends`.** Jika PekerjaKanan *ada* data Pekerja, simpan satu di dalamnya. Jika dua jenis *boleh* berbuat perkara yang sama, beri mereka satu trait.
- **Tiada constructor khas.** `Pekerja::baru` hanyalah fungsi biasa; nama yang lazim ialah `new`.
- **`private` ialah milik module, bukan class.** Kod dalam fail yang sama boleh menyentuh medan itu; kod dalam module lain tidak. Tiada `protected`. Lihat
  [Modules](modules_project_structure.md).
- **`clone` PHP cetek**, `Clone` Rust biasanya mendalam: `clone $a` dalam PHP masih berkongsi object di dalam `$a`.

Reka bentuk dengan trait: [Trait System](trait_system.md).

---

# BAB 8: Fungsi dan Closure ⚙️

## Parameter Lalai dan Parameter Bernama

```php
<?php
function harga(int $sen, int $diskaun = 0): int { return $sen - $diskaun; }

echo harga(1000), " ", harga(diskaun: 100, sen: 1000), "\n";
```

```text
1000 900
```

Rust tiada kedua-duanya. Untuk satu parameter pilihan, guna `Option`. Untuk beberapa, guna `struct` dengan `Default`, yang juga memberi anda nama:

```rust
#[derive(Default)]
struct Tawaran {
    diskaun: i64,
    penghantaran: i64,
}

fn harga(sen: i64, t: Tawaran) -> i64 {
    sen - t.diskaun + t.penghantaran
}

fn main() {
    println!("{}", harga(1000, Tawaran::default()));
    println!("{}", harga(1000, Tawaran { diskaun: 100, ..Default::default() }));
}
```

```text
1000
900
```

## Apa yang Closure Ingat

```php
<?php
$faktor = 3;
$darab = function (int $n) use ($faktor) { return $n * $faktor; };
$faktor = 10;
echo $darab(5), "\n";
```

```text
15
```

`use ($faktor)` menyimpan **salinan** pada saat closure dicipta. Closure Rust secara lalai **meminjam** pemboleh ubah itu, dan tidak memerlukan `use`:

```rust
fn main() {
    let faktor = 3;
    let darab = |n: i32| n * faktor;
    println!("{}", darab(5));

    let mut kiraan = 0;
    let mut tambah = || kiraan += 1; // seperti use (&$kiraan)
    tambah();
    tambah();
    println!("{kiraan}");
}
```

```text
15
2
```

Kerana ia meminjam, menukar `faktor` semasa `darab` masih digunakan ditolak ([Ralat 6](#ralat-6-menukar-pemboleh-ubah-yang-dipegang-closure)). Lagi: [Closures &
Iterators](closures_iterators.md).

---

# BAB 9: Satu Request Lawan Satu Proses ⏳

Perubahan ini tidak kelihatan dalam sintaks, tetapi ia yang paling banyak mengejutkan pembangun web.

```php
<?php
class Kaunter { public static int $n = 0; }

Kaunter::$n++;
echo Kaunter::$n, "\n";
```

Tiga request kepada pelayan PHP biasa:

```text
1
1
1
```

Setiap request bermula dengan ingatan yang **kosong**. Itu melindungi anda daripada banyak perkara: kebocoran ingatan hilang apabila request tamat, dan `static` tidak pernah
bercampur antara pengguna.

Pelayan Rust ialah **satu program yang terus hidup**:

```rust,no_run
use std::io::{Read, Write};
use std::net::TcpListener;

fn main() -> std::io::Result<()> {
    let pelayan = TcpListener::bind("127.0.0.1:18734")?;
    let mut n = 0;
    for sambungan in pelayan.incoming() {
        let mut sambungan = sambungan?;
        let mut penimbal = [0; 1024];
        let _ = sambungan.read(&mut penimbal)?;
        n += 1;
        let isi = format!("{n}\n");
        write!(sambungan, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n{isi}", isi.len())?;
    }
    Ok(())
}
```

```text
1
2
3
```

(Contoh mainan. Pelayan sebenar menggunakan [Axum](axum_guide.md).)

| Soalan | PHP biasa (FPM, mod_php) | Pelayan Rust |
|---|---|---|
| Ingatan antara request | hilang | **kekal** |
| Sambungan pangkalan data | biasanya dibuka setiap request | satu *pool*, dibuka sekali |
| Senarai global yang terus membesar | tidak mengapa | kebocoran ingatan |
| Dua pengguna serentak | proses berasingan | proses yang **sama**: data dikongsi perlu dilindungi |
| Config berubah | biasanya request seterusnya membacanya | mulakan semula, atau tulis kod untuk membacanya semula |
| Deploy | salin fail | bina, kemudian mulakan semula servis |

Baris keempat ialah sebab compiler begitu tegas tentang `&mut`. Dalam PHP soalan itu jarang timbul. (PHP juga boleh berjalan lama, contohnya queue worker, Swoole atau RoadRunner; di situ
masalahnya sama, dan tiada compiler yang mengingatkan anda.)

---

# BAB 10: Nampak Sama, Tetapi Tidak 🎭

Terjemahan ini compile, dan maksudnya berubah. Setiap baris diuji pada kedua-dua belah.

| PHP | Hasil | Rust yang nampak sama | Hasil | Lakukan ini |
|---|---|---|---|---|
| `(int) "12abc"` | `12` | `"12abc".parse::<i64>()` | `Err` | kendalikan `Err` |
| `(int) " 42\n"` | `42` | `" 42\n".parse::<i64>()` | `Err` | `.trim().parse()` |
| `empty("0")` | `true` | `"0".is_empty()` | `false` | tanya soalan yang sebenar |
| `isset($a["k"])`, nilainya `null` | `false` | `m.contains_key("k")`, nilainya `None` | `true` | `matches!(m.get("k"), Some(Some(_)))` |
| `"10" == "1e1"` | `true` | `"10" == "1e1"` | `false` | (Rust seperti `===`) |
| `$a["tiada"]` | amaran, `null` | `m["tiada"]` | **panic** | `m.get("tiada")` |
| `substr("ab", 0, 5)` | `"ab"` | `&s[0..5]` | **panic** | `s.chars().take(5)` |
| `array_slice([1, 2], 0, 3)` | `[1, 2]` | `&v[0..3]` | **panic** | `v.iter().take(3)` |
| `array_shift($kosong)` | `null` | `v.remove(0)` | **panic** | `VecDeque::pop_front()` |
| `strtoupper("é")` | `"é"` | `"é".to_uppercase()` | `"É"` | (Rust faham Unicode) |
| `$a = ["10", "9"]; sort($a)` | `9, 10` | `["10", "9"]` dengan `.sort()` | `10, 9` | tukar kepada nombor dahulu |
| `echo "a"` | tiada baris baru | `println!("a")` | baris baru | `print!` |

**Dan yang satu ini, dalam JSON anda:**

```php
<?php
$positif = array_filter([5, -1, 7], fn($n) => $n > 0);
echo json_encode($positif), "\n";
```

```text
{"0":5,"2":7}
```

`array_filter` mengekalkan kunci lama, jadi JSON menjadi object. `filter` pada iterator Rust memberi senarai yang padat, `[5, 7]`. Jika klien API lama anda
bergantung pada bentuk object itu, port anda akan memecahkannya walaupun "lebih betul".

**Peraturan mudah:** apabila PHP memulangkan nilai yang munasabah untuk input yang tidak munasabah, Rust selalunya memberi `Option`, `Result` atau panic. Cari yang mana satu
**sebelum** menterjemah.

---

# 🔬 Di Bawah Tabir

1. **Nilai PHP membawa jenisnya bersama.** Setiap pemboleh ubah PHP ialah kotak kecil dengan label jenis yang diperiksa semasa berjalan. `i64` dalam Rust hanyalah 8 bait; jenisnya sudah
   disemak dan tidak wujud lagi dalam program.
2. **"Salinan" array PHP sebenarnya malas.** PHP menyalin hanya apabila salah satu diubah (*copy-on-write*), dengan mengira berapa nama yang memegangnya. Rust tidak mengira; pemiliknya
   satu, dan diketahui semasa compile.
3. **Pembersihan.** PHP membebaskan nilai apabila kiraan rujukannya sifar, dan membuang semuanya di hujung request. Rust membebaskannya apabila pemiliknya keluar dari skop:
   lihat [Drop](drop_lifecycle.md).
4. **`array` PHP ialah satu struktur**, jadual hash yang tersusun. `Vec<T>` ialah blok ingatan yang bersambung. Itu sebabnya Rust mahu tahu yang mana satu anda perlukan.
5. **`Option<T>` bukan `null` yang dibalut.** Ia enum biasa dengan dua varian. Compiler tidak mempunyai peraturan khas "semak null"; ia hanya menolak jenis yang salah.

---

# 🧪 Dari Salah ke Betul: 6 Ralat

Enam baris yang ditulis oleh tangan PHP secara automatik.

## Ralat 1: `if` tanpa soalan

PHP: `if (count($v))`, atau `if ($v)`.

```rust,compile_fail,E0308
fn main() {
    let v = vec![1, 2, 3];
    if v.len() {
        println!("ada");
    }
}
```

```text
error[E0308]: mismatched types
 --> src/main.rs:3:8
  |
3 |     if v.len() {
  |        ^^^^^^^ expected `bool`, found `usize`
```

**Kenapa:** tiada "truthy". Hanya `bool` boleh berada dalam `if`. **Betulkan:** tulis soalannya: `if !v.is_empty()`.

## Ralat 2: `"5" + 3`

```rust,compile_fail,E0369
fn main() {
    let n = "5" + 3;
    println!("{n}");
}
```

```text
error[E0369]: cannot add `{integer}` to `&str`
 --> src/main.rs:2:17
  |
2 |     let n = "5" + 3;
  |             --- ^ - {integer}
  |             |
  |             &str
```

**Kenapa:** PHP memberi 8. Rust tidak meneka sama ada anda mahu `8` atau `"53"`. **Betulkan:** `"5".parse::<i64>()` dan kendalikan `Result`, atau `format!("{}{}", "5", 3)`.

## Ralat 3: parameter yang ditinggalkan

```rust,compile_fail,E0061
fn harga(sen: i64, diskaun: i64) -> i64 {
    sen - diskaun
}

fn main() {
    println!("{}", harga(1000));
}
```

```text
error[E0061]: this function takes 2 arguments but 1 argument was supplied
 --> src/main.rs:6:20
  |
6 |     println!("{}", harga(1000));
  |                    ^^^^^------ argument #2 of type `i64` is missing
```

**Kenapa:** tiada nilai lalai. **Betulkan:** `Option`, atau `struct` dengan `Default` ([Bab 8](#parameter-lalai-dan-parameter-bernama)).

## Ralat 4: dua fungsi, satu nama

Ini juga ralat dalam PHP, tetapi ramai mencubanya selepas mendengar bahawa Rust "macam C++".

```rust,compile_fail,E0428
fn kira(a: i32) -> i32 { a }
fn kira(a: i32, b: i32) -> i32 { a + b }

fn main() {
    println!("{}", kira(1));
}
```

```text
error[E0428]: the name `kira` is defined multiple times
 --> src/main.rs:2:1
  |
1 | fn kira(a: i32) -> i32 { a }
  | ---------------------- previous definition of the value `kira` here
2 | fn kira(a: i32, b: i32) -> i32 { a + b }
  | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ `kira` redefined here
```

**Betulkan:** dua nama yang menerangkan bezanya. Jika kelakuannya memang sama bagi jenis berlainan, itu kerja trait.

## Ralat 5: menambah kepada senarai semasa membacanya

PHP membenarkannya, kerana `foreach` membaca salinan asal: `[1, 2, 3]` menjadi `1 2 3 10 20 30`.

```rust,compile_fail,E0502
fn main() {
    let mut a = vec![1, 2, 3];
    for x in &a {
        a.push(x * 10);
    }
    println!("{a:?}");
}
```

```text
error[E0502]: cannot borrow `a` as mutable because it is also borrowed as immutable
```

**Kenapa:** `push` mungkin memindahkan senarai itu ke tempat lain dalam ingatan, sedangkan gelung masih membacanya. **Betulkan:** kumpul dahulu, tambah kemudian:

```rust
fn main() {
    let mut a = vec![1, 2, 3];
    let baru: Vec<i32> = a.iter().map(|x| x * 10).collect();
    a.extend(baru);
    println!("{a:?}");
}
```

```text
[1, 2, 3, 10, 20, 30]
```

## Ralat 6: menukar pemboleh ubah yang dipegang closure

```rust,compile_fail,E0506
fn main() {
    let mut faktor = 3;
    let darab = |n: i32| n * faktor;
    faktor = 10;
    println!("{}", darab(5));
}
```

```text
error[E0506]: cannot assign to `faktor` because it is borrowed
 --> src/main.rs:4:5
  |
3 |     let darab = |n: i32| n * faktor;
  |                 --------     ------ borrow occurs due to use in closure
  |                 |
  |                 `faktor` is borrowed here
4 |     faktor = 10;
  |     ^^^^^^^^^^^ `faktor` is assigned to here but it was already borrowed
5 |     println!("{}", darab(5));
  |                    ----- borrow later used here
```

**Kenapa:** patutkah jawapannya 15 atau 50? PHP memilih 15 (`use`) atau 50 (`use (&…)`) mengikut ejaan. Rust menolak soalan yang kabur. **Betulkan:** jadikan `faktor`
parameter closure, atau tulis `move |n: i32| …` untuk menyimpan salinan seperti `use`.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …saya tulis `.unwrap()` di mana-mana dahulu? | Ia compile, dan setiap satu ialah tempat program boleh panic. Boleh untuk percubaan; cari semula dengan `grep unwrap` sebelum production. |
| …saya tulis `.clone()` di mana-mana dahulu? | Selalunya betul tetapi membazir. Awas: mengubah salinan **tidak** mengubah yang asal. Untuk belajar, itu tukaran yang munasabah. Lihat [Clone vs Alternatif](clone_vs_alternatives.md). |
| …satu request panic dalam pelayan Rust? | Bergantung pada framework dan profile. Jangan bergantung padanya; pulangkan `Result`. |
| …saya mahu "array campuran" juga? | `enum`, atau `serde_json::Value` jika bentuknya memang tidak diketahui. |
| …adakah Rust mustahil bocor atau panic? | Tidak. Rust yang selamat menghalang *data race* dan akses ingatan yang tidak sah. Bug logik, panic, dan ingatan yang terus membesar masih boleh berlaku. |
| …projek PHP saya berjalan dengan baik? | Biarkan ia. Rust berbaloi di mana kelajuan, ingatan atau ketepatan jangka panjang menjadi masalah. |

---

# 🏗️ Makmal: Borang Pesanan

Anda memindahkan pengendali borang ini. Data borang sentiasa **teks**, dan medan boleh tiada. Peraturan kedai: `hantar_sen` yang tidak diberi bermaksud RM5.00; `"0"` bermaksud penghantaran
percuma. Medan lain wajib.

```php
<?php
function jumlahSen(array $borang): int
{
    $harga = (int) $borang['harga_sen'];
    $kuantiti = (int) ($borang['kuantiti'] ?? 0);
    $hantar = empty($borang['hantar_sen']) ? 500 : (int) $borang['hantar_sen'];
    return $harga * $kuantiti + $hantar;
}

$semua = [
    "biasa" => ['harga_sen' => '250', 'kuantiti' => '4'],
    "hantar percuma" => ['harga_sen' => '250', 'kuantiti' => '4', 'hantar_sen' => '0'],
    "ada ruang" => ['harga_sen' => '2 500', 'kuantiti' => '1'],
    "tiada kuantiti" => ['harga_sen' => '250'],
];
foreach ($semua as $nama => $borang) {
    printf("%s: RM%.2f\n", $nama, jumlahSen($borang) / 100);
}
```

```text
biasa: RM15.00
hantar percuma: RM15.00
ada ruang: RM5.02
tiada kuantiti: RM5.00
```

Tiada amaran. Hanya baris pertama betul.

## Kod Permulaan

`cargo new borang`, kemudian ganti `src/main.rs`. Ini terjemahan **terus**, baris demi baris. Ia compile tanpa amaran:

```rust
use std::collections::HashMap;

/// Jumlah dalam sen, atau sebab borang itu ditolak.
fn jumlah_sen(borang: &HashMap<&str, &str>) -> Result<i64, String> {
    let harga: i64 = borang["harga_sen"].parse().unwrap_or(0);
    let kuantiti: i64 = borang.get("kuantiti").unwrap_or(&"0").parse().unwrap_or(0);
    let mut hantar: i64 = borang.get("hantar_sen").unwrap_or(&"0").parse().unwrap_or(0);
    if hantar == 0 {
        hantar = 500;
    }
    Ok(harga * kuantiti + hantar)
}

fn main() {
    let semua = [
        ("biasa", HashMap::from([("harga_sen", "250"), ("kuantiti", "4")])),
        ("hantar percuma", HashMap::from([("harga_sen", "250"), ("kuantiti", "4"), ("hantar_sen", "0")])),
        ("ada ruang", HashMap::from([("harga_sen", "2 500"), ("kuantiti", "1")])),
        ("tiada kuantiti", HashMap::from([("harga_sen", "250")])),
    ];
    for (nama, borang) in &semua {
        match jumlah_sen(borang) {
            Ok(sen) => println!("{nama}: RM{}.{:02}", sen / 100, sen % 100),
            Err(sebab) => println!("{nama}: DITOLAK, {sebab}"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn biasa() {
        let b = HashMap::from([("harga_sen", "250"), ("kuantiti", "4")]);
        assert_eq!(jumlah_sen(&b), Ok(1500));
    }

    #[test]
    fn hantar_percuma() {
        let b = HashMap::from([("harga_sen", "250"), ("kuantiti", "4"), ("hantar_sen", "0")]);
        assert_eq!(jumlah_sen(&b), Ok(1000));
    }

    #[test]
    fn harga_ada_ruang() {
        let b = HashMap::from([("harga_sen", "2 500"), ("kuantiti", "1")]);
        assert_eq!(jumlah_sen(&b), Err("harga_sen: \"2 500\" bukan nombor bulat".to_string()));
    }

    #[test]
    fn kuantiti_tiada() {
        let b = HashMap::from([("harga_sen", "250")]);
        assert_eq!(jumlah_sen(&b), Err("kuantiti: tiada".to_string()));
    }

    #[test]
    fn harga_tiada_tidak_panic() {
        let b = HashMap::from([("kuantiti", "4")]);
        assert_eq!(jumlah_sen(&b), Err("harga_sen: tiada".to_string()));
    }
}
```

`cargo test` sekarang: 1 lulus, 4 gagal.

## Tugasan

Bagi setiap baris dalam `jumlah_sen`, tanya: **"apa yang patut berlaku jika ini tiada? jika ini rosak?"** Dua soalan yang berlainan. Kemudian:

1. Tulis `nombor(medan, teks)`: teks menjadi `Ok(nombor)`, atau `Err` dengan nama medan. Buang ruang di **awal dan hujung** teks (`trim`), bukan di tengah.
2. Tulis `wajib(borang, medan)`: tiada → `Err`; ada → `nombor`.
3. Betulkan `hantar_sen`: **tiada** dan **`"0"`** mesti memberi jawapan berlainan.

**Output yang dijangka:**

```text
biasa: RM15.00
hantar percuma: RM10.00
ada ruang: DITOLAK, harga_sen: "2 500" bukan nombor bulat
tiada kuantiti: DITOLAK, kuantiti: tiada
```

<details>
<summary>💡 Petunjuk 1 — nombor</summary>

`fn nombor(medan: &str, teks: &str) -> Result<i64, String>`. `teks.trim().parse()` memberi `Result`. Guna `match`: `Ok(n) => Ok(n)`, dan `Err(_) => Err(format!(…))`. `{teks:?}` mencetak teks dengan tanda petik.
</details>

<details>
<summary>💡 Petunjuk 2 — wajib</summary>

`fn wajib(borang: &HashMap<&str, &str>, medan: &str) -> Result<i64, String>`. `borang.get(medan)` memberi `Option`. Dua cabang `match`: `Some(teks)` dan `None`.
</details>

<details>
<summary>💡 Petunjuk 3 — hantar</summary>

Jangan tukar kepada nombor sebelum bertanya sama ada ia ada. `match borang.get("hantar_sen")`: `None` → 500; `Some(teks)` → `nombor(…)?`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Ganti fungsi `jumlah_sen` dengan tiga fungsi ini:

```rust,ignore
fn nombor(medan: &str, teks: &str) -> Result<i64, String> {
    match teks.trim().parse() {
        Ok(n) => Ok(n),
        Err(_) => Err(format!("{medan}: {teks:?} bukan nombor bulat")),
    }
}

fn wajib(borang: &HashMap<&str, &str>, medan: &str) -> Result<i64, String> {
    match borang.get(medan) {
        Some(teks) => nombor(medan, teks),
        None => Err(format!("{medan}: tiada")),
    }
}

/// Jumlah dalam sen, atau sebab borang itu ditolak.
fn jumlah_sen(borang: &HashMap<&str, &str>) -> Result<i64, String> {
    let harga = wajib(borang, "harga_sen")?;
    let kuantiti = wajib(borang, "kuantiti")?;
    let hantar = match borang.get("hantar_sen") {
        Some(teks) => nombor("hantar_sen", teks)?,
        None => 500,
    };
    Ok(harga * kuantiti + hantar)
}
```

`cargo test` → `5 passed`.

**Kenapa begini:**

- "Tiada" (`None`) dan "rosak" (`Err`) ialah dua perkara. `unwrap_or(0)` dan `empty()` meleburkan kedua-duanya, bersama nilai sifar yang sah.
- `jumlah_sen` kini dibaca seperti peraturan kedai. Semua kerja kotor berada dalam dua fungsi kecil.
- Pemanggil **tidak boleh** mendapat nombor tanpa berurusan dengan penolakan.

⚠️ **Port ini masih mengubah satu kelakuan.** Ruang teks yang dibiarkan kosong dalam borang HTML dihantar sebagai `""`, bukan sebagai medan yang tiada. PHP lama:
`empty("")` ialah `true`, jadi RM5.00. Versi ini menolaknya. Itu keputusan kedai, bukan keputusan bahasa: lihat Cabaran 1.
</details>

## 🏆 Cabaran

1. `hantar_sen` ialah `""` (ruang dibiarkan kosong). RM5.00, atau ditolak? Putuskan, dan tulis ujiannya.
2. `kuantiti` ialah `"-2"`. Apa yang berlaku? Tolak ia, dengan ujian.
3. Betulkan versi **PHP** supaya memberi output yang sama. Gunakan `array_key_exists` dan `filter_var`. Berapa banyak daripada pembetulan itu boleh terlupa tanpa sesiapa perasan?
4. Laporkan **semua** medan yang salah sekali gus, bukan yang pertama sahaja. Apa yang perlu berubah dalam jenis pulangan?
5. Ambil satu fungsi PHP anda sendiri. Tanpa menterjemahnya, senaraikan setiap baris yang boleh memulangkan `null`, `false` atau membuang exception. Itulah tandatangan Rust-nya.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

RM5.00. Pengguna yang membiarkan ruang itu kosong tidak memberi apa-apa, dan peraturan kedai menyebut "tidak diberi". Ia juga mengekalkan kelakuan PHP yang lama.

```rust,ignore
    let hantar = match borang.get("hantar_sen").map(|teks| teks.trim()) {
        None | Some("") => 500,
        Some(teks) => nombor("hantar_sen", teks)?,
    };
```

```rust,ignore
    #[test]
    fn hantar_kosong_sama_seperti_tiada() {
        for teks in ["", "  "] {
            let b = HashMap::from([("harga_sen", "250"), ("kuantiti", "4"), ("hantar_sen", teks)]);
            assert_eq!(jumlah_sen(&b), Ok(1500), "{teks:?}");
        }
    }
```

`"  "` diuji sekali kerana PHP lama tersilap di situ: `empty("  ")` ialah `false`, dan `(int) "  "` ialah 0, jadi satu ruang memberi penghantaran percuma.

Hanya `hantar_sen` mendapat layanan ini. `harga_sen` yang kosong tetap ditolak, kerana ia wajib. Ujian `hantar_percuma` mesti kekal hijau: `"0"` ialah jawapan, bukan ruang kosong.

</details>

<details><summary>Jawapan 2</summary>

`"-2"` ialah nombor bulat yang sah, jadi ia diterima: 250 × -2 + 500 = 0. Pesanan itu lulus dengan `RM0.00`. `"-3"` lebih teruk: `RM-2.-50`.

```rust,ignore
fn nombor(medan: &str, teks: &str) -> Result<i64, String> {
    match teks.trim().parse::<i64>() {
        Ok(n) if n < 0 => Err(format!("{medan}: {n} kurang daripada sifar")),
        Ok(n) => Ok(n),
        Err(_) => Err(format!("{medan}: {teks:?} bukan nombor bulat")),
    }
}
```

```rust,ignore
    #[test]
    fn kuantiti_negatif_ditolak() {
        let b = HashMap::from([("harga_sen", "250"), ("kuantiti", "-2")]);
        assert_eq!(jumlah_sen(&b), Err("kuantiti: -2 kurang daripada sifar".to_string()));
    }
```

Peraturan itu berada dalam `nombor`, bukan dalam `jumlah_sen`, kerana `harga_sen` dan `hantar_sen` yang negatif sama salahnya.

`parse::<u32>()` nampak lebih pendek, dan ia juga menolak `-2`. Tetapi mesejnya menjadi `"-2" bukan nombor bulat`, dan itu tidak benar.

`"0"` masih diterima: tiada barang, tetapi RM5.00 untuk penghantaran. Jika kedai tidak mahu begitu, itu satu lagi semakan, dan satu lagi ujian.

</details>

<details><summary>Jawapan 3</summary>

```php
<?php
function nombor(string $medan, string $teks): int
{
    $n = filter_var($teks, FILTER_VALIDATE_INT);
    if ($n === false) {
        throw new InvalidArgumentException("$medan: \"$teks\" bukan nombor bulat");
    }
    return $n;
}

function wajib(array $borang, string $medan): int
{
    if (!array_key_exists($medan, $borang)) {
        throw new InvalidArgumentException("$medan: tiada");
    }
    return nombor($medan, $borang[$medan]);
}

function jumlahSen(array $borang): int
{
    $harga = wajib($borang, 'harga_sen');
    $kuantiti = wajib($borang, 'kuantiti');
    $hantar = array_key_exists('hantar_sen', $borang)
        ? nombor('hantar_sen', $borang['hantar_sen'])
        : 500;
    return $harga * $kuantiti + $hantar;
}
```

`$semua` kekal. Gelungnya:

```php
foreach ($semua as $nama => $borang) {
    try {
        printf("%s: RM%.2f\n", $nama, jumlahSen($borang) / 100);
    } catch (InvalidArgumentException $e) {
        printf("%s: DITOLAK, %s\n", $nama, $e->getMessage());
    }
}
```

Outputnya sama dengan versi Rust, baris demi baris. Kemudian kami membuang setiap pembetulan, satu demi satu:

| Buang | Kesan |
|---|---|
| semakan `=== false` | **senyap**: `ada ruang: RM5.00`. PHP menukar `false` kepada `0` untuk jenis pulangan `int` |
| `array_key_exists` bagi `hantar_sen` (kembali kepada `empty`) | **senyap**: `hantar percuma: RM15.00` |
| `wajib` bagi `kuantiti` (kembali kepada `?? 0`) | **senyap**: `tiada kuantiti: RM5.00` |
| `array_key_exists` di dalam `wajib` | lantang: amaran, kemudian `TypeError`, kerana `nombor` meminta `string` dan mendapat `null` |
| `try`/`catch` | lantang: *Fatal error* pada borang ketiga |

Tiga daripada lima, tanpa satu amaran pun. `declare(strict_types=1);` menjadikan yang pertama lantang (`TypeError`), tetapi bukan dua yang lain. Tulis juga `=== false`, bukan `!$n`: `"0"` memberi `0`, dan `!0` ialah `true`.

Dalam Rust anda tidak boleh **terlupa** kes itu: `parse` memberi `Result` dan `get` memberi `Option`, dan nombornya tidak boleh digunakan sebelum dibuka. Anda masih boleh membuangnya dengan sengaja. `unwrap_or(0)` dalam kod permulaan ialah buktinya.

Contoh perbezaan yang masih tinggal: `filter_var("007", FILTER_VALIDATE_INT)` ialah `false`, tetapi `"007".parse::<i64>()` ialah `Ok(7)`.

</details>

<details><summary>Jawapan 4</summary>

`Result<i64, String>` hanya ada tempat untuk satu sebab. Ia menjadi `Result<i64, Vec<String>>`. `?` juga mesti pergi, kerana ia berhenti pada ralat pertama. Di atas jawapan 1 dan 2:

```rust,ignore
/// Jumlah dalam sen, atau setiap sebab borang itu ditolak.
fn jumlah_sen(borang: &HashMap<&str, &str>) -> Result<i64, Vec<String>> {
    let harga = wajib(borang, "harga_sen");
    let kuantiti = wajib(borang, "kuantiti");
    let hantar = match borang.get("hantar_sen").map(|teks| teks.trim()) {
        None | Some("") => Ok(500),
        Some(teks) => nombor("hantar_sen", teks),
    };
    match (harga, kuantiti, hantar) {
        (Ok(harga), Ok(kuantiti), Ok(hantar)) => Ok(harga * kuantiti + hantar),
        (harga, kuantiti, hantar) => {
            Err([harga.err(), kuantiti.err(), hantar.err()].into_iter().flatten().collect())
        }
    }
}
```

```rust,ignore
    #[test]
    fn semua_medan_yang_salah_dilaporkan() {
        let b = HashMap::from([("harga_sen", "2 500"), ("hantar_sen", "-1")]);
        let sebab = ["harga_sen: \"2 500\" bukan nombor bulat", "kuantiti: tiada", "hantar_sen: -1 kurang daripada sifar"];
        assert_eq!(jumlah_sen(&b), Err(sebab.map(String::from).to_vec()));
    }
```

`nombor` dan `wajib` tidak berubah: setiap satu masih bercakap tentang satu medan. Yang berubah ialah pemanggil. `main` mencetak `sebab.join("; ")`, dan ujian lama yang menjangka `Err("…".to_string())` kini menjangka `Err(vec!["…".to_string()])`. Compiler menyenaraikan setiap tempat itu.

Guna `?` apabila langkah kedua memerlukan hasil langkah pertama. Kumpulkan apabila semakannya bebas, seperti medan borang.

</details>

<details><summary>Jawapan 5</summary>

Baca fungsi itu baris demi baris, dan cari pesalah biasa ini:

| Memberi `false` | Memberi `null` | Membuang exception |
|---|---|---|
| `file_get_contents`, `strpos`, `strtotime`, `PDOStatement::fetch` | `json_decode`, `$a['k']` yang tiada, `?->`, `array_shift([])` | `new DateTime($teks)`, PDO, `intdiv(1, 0)`, fungsi anda sendiri |

Contoh kecil:

```php
<?php
function hargaSen(string $fail): int
{
    $teks = file_get_contents($fail);     // false: fail tiada
    $data = json_decode($teks, true);     // null: bukan JSON
    return (int) $data['harga_sen'];      // null: kunci tiada
}
```

Tiga baris, tiga kegagalan. PHP memulangkan `0` bagi ketiga-tiganya, dengan amaran sahaja, dan tandatangannya hanya menyebut `int`. Dalam Rust:

```rust,ignore
enum RalatHarga {
    TidakBolehBaca(std::io::Error),
    BukanJson(serde_json::Error),
    TiadaHarga,
}

fn harga_sen(fail: &Path) -> Result<i64, RalatHarga>
```

Pilih jenisnya dengan satu soalan bagi setiap baris: **adakah ini keadaan biasa, atau kegagalan?**

- Biasa, contohnya "pengguna tiada nama tengah": `Option<T>`.
- Kegagalan yang pemanggil perlu tahu sebabnya: `Result<T, E>`.
- Kedua-duanya mungkin, contohnya mencari satu baris dalam pangkalan data: `Result<Option<T>, E>`.

Jika senarai anda kosong, semak sekali lagi setiap `[...]`, `(int)` dan `??`. Di situlah kegagalan paling kerap disembunyikan.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `fn simpan(p: Pekerja)`. Selepas `simpan(ali);`, apa status `ali`?

- A) Masih boleh digunakan, seperti PHP  B) `null`  C) Sudah diberi; menggunakannya ialah ralat compile  D) Disalin secara automatik

<details><summary>Jawapan</summary>

**C.** Tiada `&`, jadi ia diberi. Tiada nilai "kosong" yang tertinggal.
</details>

**2. Ramal output.**

```rust
fn main() {
    let x = 5;
    let y = {
        let x = x * 2;
        x + 1
    };
    println!("{x} {y}");
}
```

<details><summary>Jawapan</summary>

`5 11`. `x` di dalam blok ialah pemboleh ubah **baru**. Yang di luar tidak pernah berubah.
</details>

**3. Cari bug.** Port ini compile. Apa yang salah?

```rust,ignore
// PHP: $umur = $_POST['umur'] ?? 18;
let umur: u32 = borang.get("umur").and_then(|t| t.parse().ok()).unwrap_or(18);
```

<details><summary>Jawapan</summary>

`"dua puluh"` dan `"-5"` kedua-duanya menjadi 18, seolah-olah medan itu tidak diisi. `.ok()` membuang sebabnya. PHP hanya memberi 18 apabila medan itu **tiada**.
</details>

**4. Betulkan.** Rakan anda memodelkan pesanan sebagai `HashMap<String, String>` "supaya fleksibel".

<details><summary>Jawapan</summary>

Itu array PHP dengan ejaan Rust: salah eja kunci, medan yang tiada dan nombor yang rosak semuanya menjadi masalah semasa berjalan. Tukar kepada `struct Pesanan { harga_sen: i64, … }`
sekali, di sempadan (tempat borang dibaca). Selebihnya program menerima `Pesanan` yang sudah sah.
</details>

**5. Terangkan.** Kenapa senarai global untuk "cache" tidak mengapa dalam skrip PHP, tetapi berbahaya dalam pelayan Rust?

<details><summary>Jawapan</summary>

PHP biasa membuang ingatan pada akhir setiap request. Proses Rust terus hidup, jadi senarai itu membesar sehingga ingatan habis, dan data satu pengguna boleh dilihat oleh yang lain.
</details>

**6. Senario.** Anda memindahkan API. Klien lama rosak kerana medan `items` kini `[5,7]` dan bukan `{"0":5,"2":7}`. Siapa yang salah, dan apa yang anda buat?

<details><summary>Jawapan</summary>

Kod lama ada bug (`array_filter` tanpa `array_values`), tetapi klien sudah bergantung padanya. Kontrak API ialah apa yang **dihantar**, bukan apa yang diniatkan. Sama ada kekalkan bentuk lama dengan
sengaja, atau keluarkan versi API baru. Dan banding output lama dengan output baru **sebelum** bertukar.
</details>

---

# 📌 Intipati

- Jangan terjemah baris. Terjemah **niat**, dan jawab "bagaimana jika tiada? bagaimana jika rosak?".
- `unwrap_or(0)` boleh menjadi `(int)` dengan ejaan yang lebih panjang.
- Tandatangan fungsi menyatakan siapa memiliki, apa yang boleh gagal, dan apa yang boleh tiada.
- `HashMap<String, String>` untuk rekod ialah tabiat PHP. Guna `struct`.
- Tiada `extends`: simpan data di dalam, kongsi kelakuan dengan trait.
- Pelayan Rust hidup lama. `static`, cache dan sambungan kekal antara request.
- Rust menghapuskan satu kelas bug. Ujian masih kerja anda.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Debugging & Baca Error](debugging_guide.md) | Bab seterusnya: anda akan membaca banyak mesej |
| [Cheat Sheet (PHP → Rust)](cheat-sheet.md) | Kamus: fungsi, gelung, operator, OOP |
| [Asas Bahasa](asas_bahasa.md) | `let`, `mut`, jenis |
| [Ownership](ownership.md) | Bab 2, dengan terperinci |
| [Null vs Rust](null_vs_rust.md) | `??`, `?->`, anti-pattern |
| [Error Handling](error_handling.md) | Jenis ralat sendiri, `?` |
| [Trait System](trait_system.md) | Pengganti interface dan inheritance |
| [Axum](axum_guide.md) | Pelayan web sebenar |

---

# 📋 Rujukan Pantas — Tukar Tabiat

| Tangan anda menaip | Tanya | Kemudian tulis |
|---|---|---|
| `(int) $x` | jika bukan nombor? | `x.trim().parse()`, dan kendalikan `Err` |
| `$x = null` | bilakah ia tiada? | `Option<T>` |
| `throw` | bolehkah pemanggil pulih? | `Err(…)`; `panic!` hanya untuk "mustahil" |
| `["nama" => …, "umur" => …]` | adakah kuncinya tetap? | `struct` |
| `extends` | berkongsi data, atau kelakuan? | medan, atau trait |
| `function f($a, $b = 1)` | berapa pilihan? | `Option`, atau `struct` + `Default` |
| `if ($x)` | apa soalan sebenarnya? | `!x.is_empty()`, `x != 0`, `x.is_some()` |
| `foreach ($a as &$v)` | mengubah, atau membina baru? | `for v in &mut a`, atau `map` + `collect` |
| `$b = $a` (object) | siapa pemiliknya? | `&a`, atau `a.clone()` |
| `static $cache` | berapa lama ia hidup? | berhati-hati: selama proses itu |

---

*PHP bertanya "apa yang patut saya teka?". Rust bertanya "apa yang anda maksudkan?".* 🦀
