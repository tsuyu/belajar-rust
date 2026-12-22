# 🔤 String vs &str — Kenapa Rust Ada Dua Jenis String?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md)
>
> 🎯 **Anda akan boleh:**
> - pilih antara `String` dan `&str`
> - tulis fungsi yang terima `&str` dan pulangkan `String`
> - bezakan byte, aksara Unicode dan slicing teks yang selamat (`s[0]` tidak dibenarkan)
> - baca dan betulkan 5 ralat string yang paling biasa
>
> ➡️ **Seterusnya:** [Struct & Enum](struct_enum.md) · 🔗 **Berkaitan:** [Type Conversions](type_conversions.md), [References & Lifetimes](references_lifetimes.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk `String` vs `&str`, UTF-8, slicing teks, dan corak API teks
> harian. Konsep slice (`&str`) dan pinjaman ber-lifetime (`'a`) diterangkan dalam
> [References & Lifetimes](references_lifetimes.md#bab-3-slice-references-); asas borrow dalam
> [Ownership](ownership.md); penukaran jenis lanjut dalam
> [Type Conversions](type_conversions.md); senarai penuh fungsi PHP→Rust dalam
> [Cheat Sheet](cheat-sheet.md). Bab ini menjawab soalan: **bila teks perlu dimiliki sendiri,
> bila cukup dipinjam, dan bagaimana mengendalikan teks UTF-8 dengan selamat?**

---

## 🎬 Senario: Nama Pekerja yang Hilang Selepas Fail Dibaca

Program membaca fail CSV pekerja ke dalam satu `String`, kemudian memproses setiap baris nama:

```text
fail.csv ──▶ String (buffer di heap)
                │
                ├─ .lines() ──▶ &str meminjam buffer fail
                ├─ .trim()  ──▶ &str meminjam buffer fail
                └─ simpan ke Vec<Pekerja> ──▶ ??? apa yang perlu disimpan?
```

Versi pertama menyimpan `nama: &str` dalam `struct Pekerja`, kemudian memulangkan senarai
pekerja daripada fungsi yang membaca fail. Compiler menolak: `String` fail di-drop apabila
fungsi tamat, jadi pinjaman dalam senarai menjadi tergantung (E0515/E0597).

Versi kedua menukar `saba(nama: String)` untuk setiap fungsi kecil. Ia compile, tetapi setiap
panggilan memerlukan `.clone()` atau memindahkan pemilikan; borang dan jadual menjadi lambat
serta sukar dibaca.

Kemudian satu nama seperti `"Élodie Tan"` menyebabkan program panic apabila kod memotong
`&nama[..12]` pada indeks **bait** yang jatuh di tengah aksara UTF-8.

Bab ini membina penyelesaian yang bersih:

- **Parameter fungsi** guna `&str` — menerima literal, `&String` dan slice tanpa menyalin.
- **Data yang disimpan** guna `String` — dimiliki oleh struct dan sah selepas buffer input
  di-drop.
- **Teks yang dicipta atau diubah** dipulangkan sebagai `String`.
- **Potongan teks** dikira ikut aksara (`chars()`/`char_indices()`) atau disemak dengan
  `.get(..)`, bukan potong buta pada indeks bait.

## 🤔 Fikir Dulu

Jawab sebelum membaca; semua jawapan ada dalam bab ini.

1. Kenapa `let s: String = "hello";` gagal, sedangkan `let s: &str = "hello";` berjaya?
2. `fn sapa(nama: &str)` boleh dipanggil dengan nilai apa sahaja? Mengapa `&str` lebih
   fleksibel daripada `String` atau `&String` sebagai parameter?
3. `"Kopi ☕ panas".len()` dan `"Kopi ☕ panas".chars().count()` — mana lebih besar, dan kenapa
   `s[0]` tidak dibenarkan?
4. Bila fungsi patut memulangkan `String`, dan bila `&str` boleh dipulangkan?

<details>
<summary>💡 Petunjuk</summary>

1. Literal `"hello"` ialah pinjaman `&str`; `String` memerlukan buffer heap sendiri.
2. Fikir tentang deref coercion `&String → &str`.
3. `len()` mengira **bait UTF-8**; satu `char` boleh jadi 1–4 bait. `s[0]` akan memilih satu
   bait, yang mungkin separuh aksara.
4. Lihat [References & Lifetimes](references_lifetimes.md#bab-4-lifetime-annotations-asas-):
   `&str` hanya boleh menunjuk kepada data yang dimiliki orang lain dan hidup lebih lama.
</details>

---

## 🗺️ Visual: Pemilikan Teks dan Sempadan UTF-8

```text
PEMILIKAN DAN SUSUN ATUR

STACK                                  HEAP
nama: String [ ptr | len | cap ] ────▶ [ S | i | t | i |   | H | a | w | a ]
                    │
                    └── &nama / nama.as_str()
rujukan: &str [ ptr | len ] ──────────────┘      (16 bait, meminjam — tiada salinan)

literal "Ali": &str ──▶ [ A | l | i ] dalam bahagian read-only binari ('static)

&str TIDAK memilikinya; ia hanya (alamat, panjang).
String memiliki buffer heap itu dan membebaskannya apabila di-drop.
```

```text
UTF-8 "Kopi ☕ panas"

bait :  0   1   2   3   4   5   6   7   8   9  10  11  12  13
        K   o   p   i  ' '  ☕  ☕  ☕  ' '  p   a   n   a   s
aksara: 0   1   2   3   4   5           6   7   8   9  10  11

s.len()          = 14  (bait)
s.chars().count()= 12  (nilai skalar Unicode)

&s[0..4] = "Kopi"      ✔ 4 ialah sempadan aksara
&s[0..6] = PANIC       ✘ 6 berada dalam ☕ (bait 5..8)
s.get(0..6) = None     ✔ cara selamat
```

---

## 📚 Analogi: Buku Nota dan Papan Tanda

| Dalam Rust | Dalam kehidupan | Maksud |
|---|---|---|
| `String` | Buku nota yang anda miliki | Boleh tulis, tambah halaman, padam; anda yang buang apabila habis |
| `&str` | Rujukan "baca buku itu, baris 3 hingga 7" | Tidak memiliki buku; hanya menunjuk ke tempat dan panjang |
| Literal `"Ali"` | Papan tanda kekal di pejabat | Diletakkan dalam binari; sah sepanjang program (`&'static str`) |
| `String → &str` | Lihat dalam buku anda tanpa menyalin | Percuma, sifar peruntukan |
| `&str → String` | Salin petikan ke buku nota baharu | Perlu kertas (heap) dan masa menyalin |
| `.len()` | Kira **bait** pada pita mesin | Bukan bilangan huruf yang kelihatan |
| `.chars()` | Baca satu aksara Unicode demi satu | `char` sentiasa sah Unicode; saiz boleh 1–4 bait |
| `&s[a..b]` | Gunting muka surat ikut nombor bait | Panic jika guntingan jatuh di tengah satu aksara |
| `s.get(a..b)` | "Cuba gunting; kalau salah, tak jadi" | Pulangkan `Option<&str>`, tiada panic |

Satu lagi perkara penting: **`String` boleh membesar tanpa mengubah alamat rujukan?** Tidak
semestinya. Apabila buffer perlu diperbesar, `String` memperuntukkan buffer baharu di heap dan
memindahkan kandungan. Itulah sebabnya borrow checker melarang pinjaman aktif semasa mutasi
yang mungkin memperuntukkan semula buffer.

---

## Peta Pembelajaran

```text
Bab 1  → Dua Jenis String: String vs &str
Bab 2  → Tukar Antara Keduanya (&str ↔ String ↔ bytes)
Bab 3  → Reka Bentuk Fungsi: Terima &str, Pulangkan String
Bab 4  → UTF-8: Byte, Aksara dan Slicing Selamat
Bab 5  → Operasi String Harian (PHP → Rust)
Bab 6  → Corak Pemilikan dan Kesilapan Biasa
🔬     → Di Bawah Tabir: Susun atur, kos dan UTF-8
🧪     → Dari Salah ke Betul: 5 Ralat String
❓     → Apa Jadi Kalau…?
🏗️     → Makmal: Pembersih Senarai Nama daripada CSV
✅     → Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan · 📋 Rujukan Pantas
```

---

# BAB 1: Dua Jenis String 📦

Rust mempunyai **satu** jenis teks yang sentiasa sah UTF-8, tetapi dua cara memilikinya:

| | `String` | `&str` |
|---|---|---|
| Pemilikan | Milik sendiri (owned) | Pinjaman (borrowed) |
| Boleh ubah? | Ya, jika `mut` | Tidak (baca sahaja melalui rujukan kongsi) |
| Saiz | Boleh membesar (buffer heap) | Tetap: pointer + panjang |
| Disimpan di | Buffer di heap; struct 24 bait di stack | Di mana-mana: binari, heap, stack |
| Salinan (`Copy`)? | Tidak — `move` memindahkan pemilikan | Ya — menyalin pointer + panjang |
| Indeks `s[0]` | Tidak dibenarkan | Tidak dibenarkan |
| Setara PHP | `$s` yang boleh diubah suai | String literal yang dibaca sahaja |

```rust
fn main() {
    // &str — string literal; teks "Ali" disimpan dalam binari program ('static)
    let nama: &str = "Ali";

    // String — dimiliki, boleh diubah
    let mut salam: String = String::from("Hai, ");
    salam.push_str(nama);     // tambah pinjaman &str
    salam.push('!');          // tambah satu char

    println!("{}", salam);    // Hai, Ali!
}
```

> 📝 **Ingat:** Setiap literal `"..."` dalam kod anda ialah `&'static str` — pinjaman kepada
> teks yang disimpan dalam binari. Ia tidak memperuntukkan memori heap semasa program berjalan.

## Bila Guna `String`?

- Bila anda perlu **memilik** teks melepasi skop semasa (contoh: medan struct yang disimpan
  dalam `Vec`, konfigurasi yang dimuatkan, teks yang dipulangkan dari fungsi).
- Bila teks akan **diubah** (`push_str`, `push`, `replace`, `clear`, dsb.).
- Bila teks **dicipta semasa runtime** daripada input, fail, rangkaian atau `format!`.

## Bila Guna `&str`?

- Untuk **parameter fungsi** yang hanya membaca teks.
- Untuk **literal** dan teks statik.
- Untuk **slice** sementara daripada `String` yang pemiliknya masih hidup.

## 🧠 Brain Teaser #1

Adakah kod ini compile? Kenapa ya atau tidak?

```rust
fn main() {
    let a: &str = "Rust";
    let b = a;          // salin rujukan?
    println!("{a} {b}");
}
```

<details>
<summary>👀 Jawapan</summary>

**Ya, compile dan mencetak `Rust Rust`.**

`&str` ialah fat pointer (alamat + panjang) yang mengimplementasikan `Copy`. `let b = a;` menyalin
kedua-dua nilai pointer itu; `a` masih sah. Ini berbeza dengan `String`, yang memiliki buffer
heap dan **tidak** `Copy`:

```rust,compile_fail,E0382
fn main() {
    let a = String::from("Rust");
    let b = a;          // memindahkan pemilikan, bukan menyalin
    println!("{a} {b}");
}
```

Untuk `String`, guna `let b = a.clone();` (menyalin buffer) atau `let b = &a;` (pinjam).
Lihat [Move vs Copy](move_vs_copy.md) untuk peraturan penuh.
</details>

---

# BAB 2: Tukar Antara Keduanya 🔁

```rust
fn main() {
    // &str → String (perlu peruntukan heap dan salinan)
    let a: String = "satu".to_string();
    let b: String = String::from("dua");
    let c: String = "tiga".to_owned();
    let d: String = format!("{}-{}", a, b); // format! sentiasa pulangkan String

    // String → &str (percuma! hanya pinjam)
    let pinjam: &str = &d;          // deref coercion: &String → &str
    let pinjam2: &str = d.as_str(); // cara eksplisit

    println!("{c} {pinjam} {pinjam2}");
}
```

```text
Arah tukaran:

   &str ──── .to_string() / .to_owned() / String::from() / format! ───▶ String
          (kos: peruntukan heap + salin bait)

   String ───── &s  /  s.as_str() ────────────────────────────────▶ &str
          (kos: sifar — hanya (pointer, panjang))
```

> 💡 **Petua:** Tukar `String → &str` sentiasa murah. Tukar `&str → String` ada kos.
> **Simpan `String`, hantar `&str`.**

## Bila Guna Kaedah Mana?

| Keperluan | Kaedah | Nota |
|---|---|---|
| Literal/`&str` → dimiliki | `s.to_string()` atau `s.to_owned()` | Kedua-dua memperuntukkan `String` baharu |
| `&str` → dimiliki, gaya jelas | `String::from(s)` | Sama seperti di atas |
| Gabung beberapa bahagian | `format!("{a}-{b}")` | Sentiasa `String`; mudah dibaca |
| `String` → pinjam | `&s` atau `s.as_str()` | Sifar salinan; `&s` biasanya cukup |
| `String` → bytes | `s.as_bytes()` | `&[u8]`, sifar salinan |
| bytes → `String` | `String::from_utf8(vec)` | `Result`; mengesahkan UTF-8 |
| bytes → `&str` | `std::str::from_utf8(bytes)` | `Result`; mengesahkan UTF-8 |

```rust
fn main() {
    let s = String::from("padi");
    let bait: &[u8] = s.as_bytes();
    println!("{} {:?}", bait.len(), bait);           // 4 [112, 97, 100, 105]

    let sah = String::from_utf8(vec![0x70, 0x61, 0x64, 0x69]).unwrap();
    println!("{sah}");                               // padi

    let daripada_bait = std::str::from_utf8(b"getah").unwrap();
    println!("{daripada_bait}");                      // getah

    // Bait yang bukan UTF-8 ditolak, bukan diterima secara senyap
    println!("{}", String::from_utf8(vec![0x66, 0xff]).is_err()); // true
}
```

> ⚠️ `String` dan `&str` **tidak pernah** mengandungi UTF-8 tidak sah. Itulah sebabnya
> menukar `Vec<u8>` kembali kepada teks memerlukan semakan (`Result`), bukan cast ajaib.
> Untuk input yang memang bukan UTF-8 (nama fail sistem operasi), gunakan `OsString`/`PathBuf`
> dan rujuk [File Operations](file_operations.md).

## `String::from_utf8` vs `str::from_utf8`

- `String::from_utf8(Vec<u8>)` **mengambil pemilikan** `Vec`: jika sah, buffer digunakan terus
  tanpa salinan; jika tidak sah, `Err(FromUtf8Error)` memulangkan semula `Vec` anda.
- `std::str::from_utf8(&[u8])` hanya **meminjam** slice: jika sah, pulangkan `&str` yang
  menunjuk ke slice yang sama; tiada peruntukan.

---

# BAB 3: Fungsi — Terima &str, Pulangkan String 🔧

Peraturan emas untuk API teks:

```text
Parameter fungsi  → &str     (menerima literal, &String dan &str)
Nilai pulangan    → String   (jika fungsi mencipta atau mengubah teks)
Medan struct      → String   (struct memiliki datanya)
Pulangan &str     → hanya bila meminjam terus daripada parameter (perlu lifetime)
```

```rust
// ✔ Terima &str — paling fleksibel
fn salam(nama: &str) -> String {
    format!("Selamat datang, {}!", nama)
}

struct Pekerja {
    nama: String, // ✔ struct memiliki datanya
}

fn main() {
    let literal = "Ali";                  // &str
    let dimiliki = String::from("Siti");  // String

    println!("{}", salam(literal));       // &str terus
    println!("{}", salam(&dimiliki));     // &String → &str secara deref coercion

    let p = Pekerja { nama: dimiliki };   // ownership berpindah ke struct
    println!("{}", salam(&p.nama));
}
```

```rust,noplayground
// ❌ Kurang fleksibel — pemanggil terpaksa membuat String dahulu
fn salam_kaku(nama: String) -> String {
    format!("Hai {}", nama)
}
// salam_kaku("Ali");              // E0308: expected String, found &str
// salam_kaku("Ali".to_string());  // ✔ tetapi membazir peruntukan
```

## Parameter `&String` vs `&str`

```rust
fn panjang_str(s: &str) -> usize {
    s.len()
}

fn panjang_string(s: &String) -> usize {
    s.len()
}

fn main() {
    let milik = String::from("padi");

    println!("{}", panjang_str(&milik));   // ✔ &String → &str
    println!("{}", panjang_str("padi"));   // ✔ literal &str
    println!("{}", panjang_str(milik.as_str())); // ✔ &str

    println!("{}", panjang_string(&milik)); // ✔
    // println!("{}", panjang_string("padi")); // ❌ &str tidak boleh jadi &String
}
```

Parameter `&String` hanya berguna jika fungsi benar-benar perlukan ciri `String` (jarang).
Dalam amalan, guna `&str`; `cargo clippy` memberi amaran `ptr_arg` untuk `&String`.

## Bila Pulangkan `&str`?

Hanya apabila output ialah **potongan daripada input** dan lifetime input diikat dengan betul:

```rust
fn hadapan<'a>(teks: &'a str, n: usize) -> &'a str {
    // Pulangkan slice yang menunjuk ke dalam teks yang sama
    &teks[..teks.len().min(n)] // (contoh mudah ASCII; lihat Bab 4 untuk UTF-8)
}

fn main() {
    let milik = String::from("Rust");
    let r = hadapan(&milik, 2);
    println!("{r}"); // Ru
}
```

Jika fungsi mencipta teks baharu (contohnya uppercase, gabungan, trim yang mengubah), pulangkan
`String`. Jangan cuba memulangkan `&str` kepada `String` tempatan; compiler akan menolak
(E0106/E0515).

## Kaedah pada Struct

```rust
struct Pekerja {
    nama: String,
}

impl Pekerja {
    // Pulangkan pinjaman ke medan; elision mengikat output kepada &self
    fn nama(&self) -> &str {
        self.nama.as_str()
    }

    // Ubah suai memerlukan &mut self
    fn tukar_nama(&mut self, nama_baru: &str) {
        self.nama.clear();
        self.nama.push_str(nama_baru);
    }
}

fn main() {
    let mut p = Pekerja { nama: String::from("Ali") };
    println!("{}", p.nama());
    p.tukar_nama("Siti");
    println!("{}", p.nama());
}
```

> 💡 Jika fungsi kadang-kadang boleh meminjam dan kadang-kadang perlu mencipta teks, pertimbangkan
> `Cow<'a, str>` daripada [Smart Pointers](smart_pointers.md). Ia mengelak peruntukan apabila
> teks asal boleh dipinjam, dan hanya memperuntukkan bila perlu.

---

# BAB 4: UTF-8 — Kenapa `s[0]` Tak Boleh? 🌏

Di PHP, `$s[0]` mengambil bait pertama. Rust **tidak membenarkan** `s[0]` pada `String` atau
`&str`:

```rust,compile_fail,E0277,noplayground
let s = String::from("hello");
let c = s[0]; // ❌ E0277: the type `str` cannot be indexed by `{integer}`
```

Sebabnya: teks Rust sentiasa **UTF-8**. Satu nilai skalar Unicode boleh mengambil 1 hingga 4
bait:

```text
"a"   → 1 bait   (U+0061)
"é"   → 2 bait   (U+00E9)
"中"  → 3 bait   (U+4E2D)
"🦀"  → 4 bait   (U+1F980)
```

Jika Rust membenarkan `s[0]`, anda mungkin mendapat separuh aksara — data tidak sah. Jadi Rust
memaksa anda menyatakan dengan jelas sama ada anda mahu **aksara**, **bait**, atau **slice**
pada sempadan yang sah.

## `len()` vs `chars().count()`

```rust
fn main() {
    let s = "Kopi ☕ panas";

    // Panjang dalam BAIT (bukan huruf!)
    println!("len()          = {}", s.len());              // 14

    // Bilangan nilai skalar Unicode (char)
    println!("chars().count() = {}", s.chars().count());  // 12

    // Huruf pertama
    let pertama: Option<char> = s.chars().next();
    println!("pertama = {:?}", pertama);                  // Some('K')

    // Huruf ke-5 (indeks 5 dalam aksara)
    println!("ke-5 = {:?}", s.chars().nth(5));            // Some('☕')

    // Slice ikut BAIT — mesti jatuh di sempadan aksara
    println!("&s[0..4] = {}", &s[0..4]);                  // Kopi

    // Cara selamat: get() pulangkan None jika sempadan salah
    println!("get(0..6) = {:?}", s.get(0..6));            // None (potong ☕ di tengah)
}
```

> ⚠️ `&s[0..6]` (tanpa `get`) akan **panic** jika 6 bukan sempadan aksara. Guna `.get(..)`
> atau kira sempadan dengan `.char_indices()` bila teks datang daripada pengguna atau fail.

## Memetakan Bait dan Aksara

```rust
fn main() {
    let s = "Kopi ☕";

    for (bait, c) in s.char_indices() {
        println!("{bait}: {c} ({} bait)", c.len_utf8());
    }

    println!("sempadan 4 = {}", s.is_char_boundary(4)); // true
    println!("sempadan 6 = {}", s.is_char_boundary(6)); // false (dalam ☕)
}
```

```text
0: K (1 bait)
1: o (1 bait)
2: p (1 bait)
3: i (1 bait)
4: ' ' (1 bait)
5: ☕ (3 bait)
sempadan 4 = true
sempadan 6 = false
```

## PHP → Rust untuk Panjang dan Potongan

| PHP | Rust |
|---|---|
| `strlen($s)` (bait) | `s.len()` |
| `mb_strlen($s)` (aksara) | `s.chars().count()` |
| `mb_substr($s, 0, 3)` | `s.chars().take(3).collect::<String>()` |
| `$s[0]` | `s.chars().next()` (atau `s.as_bytes()[0]` jika pasti ASCII) |
| `substr($s, 0, 4)` (sifar salinan) | `s.get(..4)` → `Option<&str>`; `&s[..4]` jika sah |

## Fungsi Potong Mengikut Aksara

```rust
/// Pulangkan slice pertama `n` aksara tanpa memperuntukkan String baharu.
/// Output meminjam daripada `teks` yang sama.
fn hadapan_aksara(teks: &str, n: usize) -> &str {
    let akhir = teks
        .char_indices()
        .nth(n)
        .map_or(teks.len(), |(i, _)| i);
    &teks[..akhir]
}

fn main() {
    let s = "Kopi ☕ panas";
    println!("{:?}", hadapan_aksara(s, 0));  // ""
    println!("{:?}", hadapan_aksara(s, 5));  // "Kopi "
    println!("{:?}", hadapan_aksara(s, 6));  // "Kopi ☕"
    println!("{:?}", hadapan_aksara(s, 99)); // "Kopi ☕ panas"
}
```

`char_indices().nth(n)` mencari indeks **bait** bagi aksara ke-`n`; `map_or(teks.len(), ...)`
bermaksud jika teks lebih pendek daripada `n`, ambil keseluruhannya. Tiada panic kerana indeks
yang dipilih sentiasa sempadan aksara.

> ℹ️ **Aksara vs grafem:** `chars()` mengira **nilai skalar Unicode**, bukan "huruf yang mata
> manusia nampak" sepenuhnya. Contohnya `"e\u{301}"` (e + aksen gabung) ialah 2 `char` dan 3
> bait tetapi kelihatan seperti satu huruf. Emoji bendera atau keluarga juga boleh terdiri
> daripada beberapa `char`. Jika anda perlukan pemecahan mengikut grafem, gunakan crate
> `unicode-segmentation`; `std` tidak menyediakannya.

---

# BAB 5: Operasi String Harian (PHP → Rust) 🧰

```rust
fn main() {
    let teks = "  Ali Ahmad, Siti Hawa ,Amin  ";

    // trim()
    let bersih = teks.trim();
    println!("[{}]", bersih);

    // explode(",", $s)
    let nama: Vec<&str> = bersih.split(',').map(|n| n.trim()).collect();
    println!("{:?}", nama);                       // ["Ali Ahmad", "Siti Hawa", "Amin"]

    // implode(" | ", $arr)
    println!("{}", nama.join(" | "));

    // strtoupper / strtolower
    println!("{}", "rust".to_uppercase());        // RUST
    println!("{}", "RUST".to_lowercase());        // rust

    // str_contains / str_starts_with / str_ends_with
    println!("{}", bersih.contains("Siti"));      // true
    println!("{}", bersih.starts_with("Ali"));    // true
    println!("{}", bersih.ends_with("Amin"));     // true

    // str_replace
    println!("{}", "a-b-c".replace('-', "/"));    // a/b/c

    // strpos — pulangkan Option<usize> (indeks bait)
    println!("{:?}", bersih.find("Siti"));        // Some(11)
    println!("{:?}", bersih.find("Zara"));        // None

    // Gabung string
    let mut s = String::from("BAYU");
    s.push_str("-001");                           // .= dalam PHP
    s += "-A";                                    // juga boleh
    let gabung = format!("{s} / {}", "2026");     // cara paling jelas
    println!("{gabung}");

    // (int)"42"
    let n: i32 = "42".parse().unwrap();
    let gagal: Result<i32, _> = "abc".parse::<i32>();
    println!("{n} {:?}", gagal.is_err());         // 42 true
}
```

> 💡 Senarai penuh perbandingan fungsi PHP ada dalam [Cheat Sheet](cheat-sheet.md) seksyen
> *Strings*. Di bawah ini corak tambahan yang kerap digunakan.

## `split_once`, `strip_prefix` dan `lines`

```rust
fn main() {
    let pasangan = "kunci=nilai";
    match pasangan.split_once('=') {
        Some((k, v)) => println!("{k} -> {v}"),
        None => println!("tiada '='"),
    }

    if let Some(baris) = "nota: beli padi".strip_prefix("nota: ") {
        println!("[{}]", baris); // [beli padi]
    }

    let teks = "baris1\nbaris2\nbaris3";
    println!("{}", teks.lines().count()); // 3
}
```

## Mengubah Teks

```rust
fn main() {
    let mut s = String::from("  padi  ");
    println!("[{}]", s.trim()); // [padi] — trim() pulangkan &str, bukan ubah s

    let mut ubah = String::from("padi");
    ubah.push_str(" dan getah");      // tambah &str
    ubah.insert_str(0, "tanam ");     // sisip pada indeks bait (0 = awal, pasti sempadan)
    ubah.replace_range(6..10, "PADI"); // (6..10 = "padi", pasti sempadan ASCII di sini)
    println!("{ubah}");

    ubah.clear();                     // kosongkan kandungan, kapasiti dikekalkan
    println!("[{}] {}", ubah, ubah.is_empty()); // [] true
}
```

> ⚠️ Kaedah berasaskan indeks seperti `insert`, `insert_str`, `replace_range` dan `truncate`
> menggunakan **indeks bait** dan akan panic jika indeks itu bukan sempadan aksara. Untuk teks
> yang datang daripada pengguna, kira sempadan dengan `char_indices()` dahulu atau bina `String`
> baharu dengan `chars()`.

## Escape, Raw String dan Byte String

```rust
fn main() {
    let baris = "baris1\nbaris2";
    let raw = r"backslash \n bukan newline";
    let multi = "\
baris a
baris b";

    println!("{}", baris.lines().count()); // 2
    println!("{raw}");                     // backslash \n bukan newline
    println!("{multi}");                   // baris a / baris b

    let b: &[u8] = b"abc";                 // byte string, bukan UTF-8 string
    println!("{:?}", b);                   // [97, 98, 99]
}
```

- `"\n"`, `"\t"`, `"\""`, `"\\"` ialah escape biasa.
- `r"..."` (raw string) tidak memproses escape; berguna untuk laluan fail atau regex.
- `b"..."` ialah `&'static [u8; N]`; gunakan hanya untuk data bait, bukan teks umum.

---

# BAB 6: Corak Pemilikan dan Kesilapan Biasa ⚠️

## Corak Pilihan

```text
Saya ada teks ini, dan…
├─ hanya membaca dalam fungsi sekarang          → terima &str
├─ perlu simpan dalam struct / koleksi          → simpan String
├─ perlu pulangkan teks baharu                   → pulangkan String
├─ hanya pulangkan potongan input                → pulangkan &'a str (lifetime input)
└─ kadang pinjam, kadang perlu ubah              → pertimbangkan Cow<'a, str>
```

## `String` Tidak `Copy`; `&str` `Copy`

```rust
fn main() {
    let asal = String::from("Rust");
    let pindah = asal;            // move: asal tidak sah lagi
    println!("{pindah}");

    let teks: &str = "Rust";      // &str ialah Copy
    let salinan_rujukan = teks;   // menyalin pointer + panjang
    println!("{teks} {salinan_rujukan}");
}
```

Untuk mengekalkan akses kepada `String` selepas "menghantar"nya, pilih dengan sedar:

```rust
fn main() {
    let asal = String::from("Rust");

    let pindah = asal.clone();    // salin buffer (ada kos)
    println!("{asal} {pindah}");

    let pinjam: &String = &asal;  // pinjam, tiada salinan
    println!("{pinjam}");
}
```

## Gabungan String: `+`, `push_str` dan `format!`

```rust
fn main() {
    let mut s = String::from("padi");
    s.push_str(" dan getah");
    s.push('!');
    println!("{s}");

    // + mengambil pemilikan String di kiri dan menambah &str di kanan
    let kiri = String::from("BAYU ");
    let gabung = kiri + "2026";
    // println!("{kiri}"); // ❌ kiri sudah di-move ke dalam gabung
    println!("{gabung}");

    // format! tidak memindahkan pemilik input; paling fleksibel untuk pembaca
    let a = String::from("BAYU");
    let b = String::from("2026");
    println!("{}-{}", a, b);
    println!("{a} {b} masih hidup");
}
```

`"a" + "b"` gagal dengan E0369 kerana `&str + &str` tiada implementation `Add`:

```rust,compile_fail,E0369
fn main() {
    let s = "a" + "b";
    println!("{s}");
}
```

Betulkan dengan `String::from("a") + "b"` (mengambil pemilikan `String` kiri) atau
`format!("{}{}", "a", "b")`.

## Jadual Kesilapan Biasa

| Kesilapan | Mesej compiler | Betulkan |
|---|---|---|
| `let s: String = "x";` | E0308 `expected String, found &str` | `"x".to_string()` atau `String::from("x")` |
| `s[0]` | E0277 `the type str cannot be indexed by {integer}` | `s.chars().next()` atau slice dengan `.get(..)` |
| Guna `s` selepas `let t = s;` | E0382 `borrow of moved value` | `&s` (pinjam) atau `s.clone()` |
| `fn f(s: String)` dipanggil `f("x")` | E0308 `expected String, found &str` | Tukar parameter kepada `&str` |
| `"a" + "b"` | E0369 `cannot add &str to &str` | `String::from("a") + "b"` atau `format!` |
| Pulangkan `&str` dari teks tempatan | E0106/E0515 | Pulangkan `String` yang dimiliki |
| Potong `&s[..n]` pada sempadan salah | panic runtime | `.get(..n)` atau `char_indices()` |
| Ubah `s` semasa ada `&s` aktif | E0502 `cannot borrow as mutable` | Selesaikan penggunaan pinjaman dahulu (NLL) |

```rust,compile_fail,E0106,noplayground
// ❌ E0106 missing lifetime specifier — tiada input untuk dipinjam,
//    dan `hasil` di-drop apabila fungsi tamat
fn cipta() -> &str {
    let hasil = String::from("baru");
    &hasil
}

// ✔ Pulangkan String — pemilikan berpindah ke pemanggil
fn cipta_betul() -> String {
    String::from("baru")
}
```

> Untuk ralat borrow `&mut` semasa `&` aktif dan peraturan NLL, lihat
> [Ownership](ownership.md#peraturan-borrow) dan
> [References & Lifetimes](references_lifetimes.md#bab-9-advanced-lifetime-patterns-).

---

# 🔬 Di Bawah Tabir: Susun Atur, Kos dan UTF-8

| Aspek | Apa sebenarnya berlaku |
|---|---|
| **`String`** | Pemilik buffer heap UTF-8: `(ptr, len, capacity)` = 24 bait pada 64-bit. `len` ialah bilangan **bait** yang sah, bukan kapasiti |
| **`&str`** | Fat pointer `(ptr, len)` = 16 bait; `str` sendiri ialah jenis unsized |
| **`&String`** | Pointer biasa 8 bait ke struct `String`; deref coercion memberi `&str` apabila diperlukan |
| **`Option<&str>`** | Masih 16 bait (optimasi niche pada pointer) |
| **`char`** | 4 bait; mewakili satu nilai skalar Unicode, bukan grafem |
| **UTF-8** | 1–4 bait setiap `char`: U+0000–U+007F (1), U+0080–U+07FF (2), U+0800–U+FFFF (3), U+10000–U+10FFFF (4) |
| **`s.len()`** | O(1) — panjang bait disimpan dalam fat pointer/struct |
| **`s.chars().count()`** | O(n) — decoding UTF-8 setiap `char` |
| **`s.chars().nth(i)`** | O(i) — perlu scan dari awal kerana lebar bait berubah-ubah |
| **`&s[a..b]`** | Semakan julat + sempadan aksara berlaku **semasa runtime**; panic jika gagal |
| **`s.get(a..b)`** | Semakan sama, tetapi pulangkan `Option<&str>` tanpa panic |
| **`Deref<Target = str>`** | `String` mewarisi kaedah `str` dan `&String` boleh dipaksa kepada `&str` di tapak coercion |
| **Mutasi dan `len`** | `push_str`/`push` mungkin memperuntukkan buffer baharu jika kapasiti tidak cukup; ini sebab pinjaman aktif menghalang mutasi |
| **UTF-8 sentiasa sah** | Safe Rust hanya membina `String` melalui laluan yang mengesahkan UTF-8; `from_utf8_unchecked` unsafe (lihat [Unsafe Rust](unsafe_rust.md)) |

Saiz sebenar (diukur dengan `std::mem::size_of`, rustc 1.100.1, 64-bit):

```rust
use std::mem::size_of;

fn main() {
    println!("String       = {} bait", size_of::<String>());
    println!("&String      = {} bait", size_of::<&String>());
    println!("&str         = {} bait", size_of::<&str>());
    println!("char         = {} bait", size_of::<char>());
    println!("Option<&str> = {} bait", size_of::<Option<&str>>());
}
```

```text
String       = 24 bait
&String      = 8 bait
&str         = 16 bait
char         = 4 bait
Option<&str> = 16 bait
```

## Kos Operasi yang Kerap

| Operasi | Peruntukan? | Nota |
|---|---|---|
| `String → &str` (`&s`, `as_str()`) | Tidak | Hanya pointer + panjang |
| `&str → String` (`to_string`, `String::from`) | Ya | Salin bait ke buffer heap |
| `format!(...)` | Ya | Sentiasa buat `String` baharu |
| `s.push_str("...")` | Kadang-kadang | Guna kapasiti sedia ada; jika penuh, peruntuk semula dan salin |
| `s.replace('a', "b")` | Ya | `str::replace` memulangkan `String` baharu |
| `s.to_uppercase()` | Ya | Pemetaan Unicode boleh mengubah panjang bait (contoh `"ß" → "SS"`) |
| `s.parse::<i32>()` | Tidak | Membaca `&str` dan mengembalikan nombor |
| `.chars()`, `.bytes()`, `.char_indices()` | Tidak | Iterator pandangan (view) |

## `char` Bukan Grafem

```rust
fn main() {
    let gabung = "e\u{301}"; // e + combining acute accent
    println!("chars = {}", gabung.chars().count()); // 2
    println!("bait  = {}", gabung.len());           // 3
}
```

Jika aplikasi perlu memotong atau mengira "huruf yang dilihat pengguna", `std` sahaja tidak
cukup: perlukan segmentasi grafem (contohnya crate `unicode-segmentation`). Untuk regex dan
teks bahasa Melayu mudah, `chars()` biasanya mencukupi, tetapi jangan anggap
`chars().count()` sentiasa sama dengan bilangan grafem.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output di bawah ialah output sebenar `cargo check`/`cargo run` dengan rustc 1.100.1, edition
2024, pada Windows. Setiap contoh ialah fail `src\main.rs` dalam projek ujian.

## Ralat 1: E0308 — `String` diisi dengan `&str`

```rust,compile_fail,E0308
fn main() {
    let s: String = "hello";
    println!("{s}");
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:2:21
  |
2 |     let s: String = "hello";
  |            ------   ^^^^^^^ expected `String`, found `&str`
  |            |
  |            expected due to this
  |
help: try using a conversion method
  |
2 |     let s: String = "hello".to_string();
  |                            ++++++++++++
```

**Kenapa:** literal ialah `&'static str`, bukan `String`. Rust tidak menukar secara automatik
kerana penukaran itu memerlukan peruntukan heap. Jika teks hanya dibaca, tukar jenis pemboleh
ubah kepada `&str`; jika perlu dimiliki, guna `.to_string()` atau `String::from`.

```rust
fn main() {
    let s: String = "hello".to_string();
    println!("{s}");
}
```

## Ralat 2: E0277 — string tidak boleh diindeks dengan integer

```rust,compile_fail,E0277
fn main() {
    let s = String::from("hello");
    let c = s[0];
    println!("{c}");
}
```

```text
error[E0277]: the type `str` cannot be indexed by `{integer}`
   --> src\main.rs:3:15
    |
  3 |     let c = s[0];
    |               ^ string indices are ranges of `usize`
    |
    = help: the trait `SliceIndex<str>` is not implemented for `{integer}`
    = note: you can use `.chars().nth()` or `.bytes().nth()`
            for more information, see chapter 8 in The Book: <https://doc.rust-lang.org/book/ch08-02-strings.html#indexing-into-strings>
help: `usize` implements trait `SliceIndex<T>`
   --> …\library\core\src\slice\index.rs:179:1
    |
179 | const unsafe impl<T> SliceIndex<[T]> for usize {
    | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ `SliceIndex<[T]>`
    |
   ::: …\library\core\src\bstr\traits.rs:201:1
    |
201 | unsafe impl SliceIndex<ByteStr> for usize {
    | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ `SliceIndex<ByteStr>`
    = note: required for `String` to implement `Index<{integer}>`
```

(Laluan pustaka `std` dipendekkan kepada `…\library`.)

**Kenapa:** satu `char` boleh jadi 1–4 bait, jadi `s[0]` tidak mempunyai maksud yang selamat.
Pilih dengan sedar: `chars().nth(0)` untuk aksara, `bytes().nth(0)` untuk bait, atau slice
julat `&s[0..1]` jika anda tahu 1 ialah sempadan aksara (contohnya ASCII).

```rust
fn main() {
    let s = String::from("hello");
    println!("{:?}", s.chars().next()); // Some('h')
    println!("{:?}", s.get(0..1));      // Some("h")
}
```

## Ralat 3: E0382 — guna nilai selepas ia di-move

```rust,compile_fail,E0382
fn main() {
    let asal = String::from("Rust");
    let pindah = asal;
    println!("{pindah}");
    println!("{asal}");
}
```

```text
error[E0382]: borrow of moved value: `asal`
 --> src\main.rs:5:16
  |
2 |     let asal = String::from("Rust");
  |         ---- move occurs because `asal` has type `String`, which does not implement the `Copy` trait
3 |     let pindah = asal;
  |                  ---- value moved here
4 |     println!("{pindah}");
5 |     println!("{asal}");
  |                ^^^^ value borrowed here after move
  |
help: consider cloning the value if the performance cost is acceptable
  |
3 |     let pindah = asal.clone();
  |                      ++++++++
```

**Kenapa:** `String` tidak `Copy`; `let pindah = asal;` memindahkan pemilikan buffer heap.
`asal` tidak lagi sah. Pilih `asal.clone()` jika perlu dua salinan, atau `&asal` jika hanya
perlu pinjam.

```rust
fn main() {
    let asal = String::from("Rust");
    let pindah = asal.clone();
    println!("{pindah}");
    println!("{asal}");
}
```

## Ralat 4: E0106 — memulangkan `&str` tanpa sumber untuk dipinjam

```rust,compile_fail,E0106
fn cipta() -> &str {
    let hasil = String::from("baru");
    &hasil
}

fn main() {
    println!("{}", cipta());
}
```

```text
error[E0106]: missing lifetime specifier
 --> src\main.rs:1:15
  |
1 | fn cipta() -> &str {
  |               ^ expected named lifetime parameter
  |
  = help: this function's return type contains a borrowed value, but there is no value for it to be borrowed from
help: consider using the `'static` lifetime, but this is uncommon unless you're returning a borrowed value from a `const` or a `static`
  |
1 | fn cipta() -> &'static str {
  |                +++++++
help: instead, you are more likely to want to return an owned value
  |
1 - fn cipta() -> &str {
1 + fn cipta() -> String {
  |
```

**Kenapa:** `cipta` tiada parameter untuk dipinjam, jadi `&str` tidak mempunyai lifetime asal.
Menambah `'static` hanya memindahkan ralat: `hasil` tetap `String` tempatan yang di-drop pada
penghujung fungsi. Ikut cadangan compiler — pulangkan `String`:

```rust
fn cipta() -> String {
    String::from("baru")
}

fn main() {
    println!("{}", cipta());
}
```

## Ralat 5: panic runtime — potongan jatuh di tengah aksara UTF-8

```rust,should_panic
fn main() {
    let s = "Kopi ☕ panas";
    println!("{}", &s[0..6]);
}
```

Output sebenar (`cargo run`; ID thread berubah setiap kali):

```text
thread 'main' (30256) panicked at src\main.rs:3:22:
end byte index 6 is not a char boundary; it is inside '☕' (bytes 5..8 of string)
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

**Kenapa:** bait 5..8 ialah `☕` (3 bait). Indeks 6 jatuh di tengah aksara. Kod ini compile
kerana nilai julat `0..6` sah sebagai `usize`; semakan sempadan berlaku semasa runtime.

**Betulkan:** guna `.get()` jika potongan mungkin tidak sah, atau kira sempadan dengan
`char_indices()`:

```rust
fn main() {
    let s = "Kopi ☕ panas";

    match s.get(0..6) {
        Some(bahagian) => println!("{bahagian}"),
        None => println!("0..6 bukan sempadan aksara"),
    }

    let hadapan: String = s.chars().take(6).collect();
    println!("{hadapan}"); // Kopi ☕
}
```

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …tulis `let s: String = "teks";` | E0308; literal ialah `&str` | `"teks".to_string()` atau `String::from("teks")`; jika baca sahaja guna `&str` |
| …hantar `String` ke parameter `&str` tanpa `&` | E0308 `expected &str, found String` | `fungsi(&s)`; jika fungsi patut memiliki, ubah parameter kepada `String` dan pindahkan |
| …guna parameter `&String` | Hanya menerima `&String`; literal `"teks"` ditolak; clippy `ptr_arg` | Guna `&str` supaya menerima literal, `&String` dan slice |
| …simpan `&str` dalam struct tanpa lifetime | E0106 missing lifetime specifier | Tambah `struct S<'a> { s: &'a str }` dan pastikan pemilik hidup cukup lama, atau simpan `String` |
| …pulangkan `&str` kepada `String` tempatan | E0106 (tiada input) atau E0515 (ada input tetapi merujuk tempatan) | Pulangkan `String` yang dimiliki |
| …indeks `s[0]` | E0277; string tidak diindeks dengan integer | `s.chars().next()`, `s.bytes().next()`, atau slice julat yang sah |
| …potong `&s[a..b]` dengan indeks dari pengguna/fail | Panic jika di luar julat atau di tengah aksara | `.get(a..b)` atau `char_indices()` |
| …tulis `"a" + "b"` | E0369; `&str + &str` tiada `Add` | `String::from("a") + "b"` atau `format!("{a}{b}")` |
| …klon `String` di setiap panggilan untuk senyapkan borrow | Compile, tetapi menyalin heap berulang kali | Hantar `&str`/`&String`; lihat [Clone vs Alternatives](clone_vs_alternatives.md) |
| …ubah `s` semasa `&s` masih digunakan | E0502 `cannot borrow as mutable` | Selesaikan penggunaan pinjaman dahulu (NLL) atau bina teks baharu |
| …anggap `chars().count()` ialah bilangan huruf yang dilihat | Salah untuk aksen gabung/emoji kompleks | Faham grafem; guna `unicode-segmentation` bila perlu |
| …ubah `String` kepada `Vec<u8>` untuk disimpan | `into_bytes()` memindahkan pemilikan; `as_bytes()` hanya pinjam | Pilih `as_bytes()` jika tidak perlu memiliki salinan bait |

---

# 🏗️ Makmal: Pembersih Senarai Nama daripada CSV

> 🎯 **Objektif:** bina program yang membaca senarai nama daripada teks CSV ringkas, membuang
> ruang dan baris kosong, menormalkan ruang dalaman, menghasilkan singkatan serta paparan
> pendek tanpa memotong aksara UTF-8 di tengah, dan menyimpan hasil sebagai data **dimiliki**
> (`String`) supaya sah selepas teks input di-drop. Hanya `std`; tiada crate.

**Peraturan:**

| Bahagian | Peraturan |
|---|---|
| `bersihkan_baris` | Pulangkan `Vec<&str>` yang meminjam `teks`: trim setiap baris, buang baris kosong, kekalkan susunan |
| `hadapan_aksara` | Pulangkan `&str` pertama `max` **aksara** daripada `teks` tanpa peruntukan `String`; selamat untuk aksara berbilang bait; `max = 0` → `""`; `max` melebihi panjang → seluruh `teks` |
| `singkatan` | Ambil aksara pertama setiap perkataan (dipisah ruang putih), tukar ke huruf besar Unicode, gabungkan menjadi `String`; contoh `"Ali bin Ahmad"` → `"ABA"` |
| `rapikan_ruang` | Gantikan rentetan ruang putih dalaman dengan satu ruang dan buang ruang hujung; pulangkan `String` |
| `pendek_aksara` | Jika `teks` ≤ `max` aksara, pulangkan salinan penuh; jika lebih, pulangkan `max` aksara pertama + `"..."` |
| `Ringkasan` | Struct dengan medan `nama`, `singkatan`, `paparan` — ketiga-tiganya `String` yang dimiliki |
| `proses` | Untuk setiap baris bersih: normalkan ruang, bina `Ringkasan`; susunan dikekalkan |
| Output | Ikut format jadual dan ringkasan dalam output dijangka |

**Kod permulaan.** Kod ini compile, tetapi panic apabila dijalankan sehingga setiap `todo!()`
diganti. (Kod `main` dan data `DATA` sudah lengkap.)

```rust
const DATA: &str = "\
  Ali bin Ahmad
  SITI   Hawa

  Aminah binti Zulkifli
  Élodie Tan
";

fn bersihkan_baris(teks: &str) -> Vec<&str> {
    // Tugasan 1: lines + trim + buang kosong (rujukan, bukan salinan)
    let _ = teks;
    todo!()
}

fn hadapan_aksara(teks: &str, max: usize) -> &str {
    // Tugasan 2: potong ikut aksara, bukan bait
    let _ = (teks, max);
    todo!()
}

fn pendek_aksara(teks: &str, max: usize) -> String {
    // Tugasan 5
    let _ = (teks, max);
    todo!()
}

fn singkatan(nama: &str) -> String {
    // Tugasan 3
    let _ = nama;
    todo!()
}

fn rapikan_ruang(teks: &str) -> String {
    // Tugasan 4
    let _ = teks;
    todo!()
}

#[derive(Debug)]
struct Ringkasan {
    nama: String,
    singkatan: String,
    paparan: String,
}

fn proses(teks: &str) -> Vec<Ringkasan> {
    // Tugasan 6: hasil mesti dimiliki (String), bukan &str dari teks
    let _ = teks;
    todo!()
}

fn main() {
    let senarai = proses(DATA);
    println!("{}", "=".repeat(58));
    println!("{:^58}", "SENARAI NAMA BERSIH");
    println!("{}", "=".repeat(58));
    println!("{:<4} {:<24} {:<10} {}", "Bil", "Nama", "Singkatan", "Paparan");
    println!("{}", "-".repeat(58));
    for (i, r) in senarai.iter().enumerate() {
        println!("{:<4} {:<24} {:<10} {}", i + 1, r.nama, r.singkatan, r.paparan);
    }
    println!("{}", "-".repeat(58));
    println!("Jumlah nama: {}", senarai.len());
    let jumlah_aksara: usize = senarai.iter().map(|r| r.nama.chars().count()).sum();
    println!("Jumlah aksara nama: {jumlah_aksara}");
    let terpanjang = senarai.iter().max_by_key(|r| r.nama.chars().count());
    if let Some(r) = terpanjang {
        println!("Nama terpanjang: {} ({} aksara)", r.nama, r.nama.chars().count());
    }
}
```

**Tugasan:**

1. `bersihkan_baris`: `teks.lines().map(str::trim).filter(|b| !b.is_empty()).collect()`.
   Perhatikan output `Vec<&str>` meminjam `teks`; tiada `String` dicipta.
2. `hadapan_aksara`: cari indeks bait aksara ke-`max` dengan
   `teks.char_indices().nth(max)`. Jika tiada (teks lebih pendek), guna `teks.len()`; jika ada,
   guna indeks bait itu. Kemudian `&teks[..akhir]`. Jangan guna `&teks[..max]` — itu bait.
3. `singkatan`: untuk setiap perkataan `split_whitespace()`, ambil `chars().next()`, kemudian
   `hasil.extend(c.to_uppercase())`. Nota: `char::to_uppercase()` memulangkan **iterator** huruf
   besar (contohnya `'ß'` menjadi dua `'S'`), maka `extend` sesuai.
4. `rapikan_ruang`: `teks.split_whitespace().collect::<Vec<_>>().join(" ")`.
5. `pendek_aksara`: bandingkan `teks.chars().count() <= max`. Jika ya, `teks.to_string()`;
   jika tidak, `let mut s = hadapan_aksara(teks, max).to_string(); s.push_str("..."); s`.
6. `proses`: `bersihkan_baris(teks).into_iter().map(|baris| { let nama = rapikan_ruang(baris); Ringkasan { singkatan: singkatan(&nama), paparan: pendek_aksara(&nama, 12), nama } }).collect()`.
   Semua medan `Ringkasan` dimiliki `String`; sebab itu `proses` selamat apabila `teks`
   di-drop selepas dipanggil.

**Output yang dijangka:**

```text
==========================================================
                   SENARAI NAMA BERSIH                    
==========================================================
Bil  Nama                     Singkatan  Paparan
----------------------------------------------------------
1    Ali bin Ahmad            ABA        Ali bin Ahma...
2    SITI Hawa                SH         SITI Hawa
3    Aminah binti Zulkifli    ABZ        Aminah binti...
4    Élodie Tan               ÉT         Élodie Tan
----------------------------------------------------------
Jumlah nama: 4
Jumlah aksara nama: 53
Nama terpanjang: Aminah binti Zulkifli (21 aksara)
```

<details>
<summary>💡 Petunjuk 1 — sempadan bait bukan `max`</summary>

`&teks[..max]` mengira `max` **bait**. Untuk `"Kopi ☕ panas"` dengan `max = 6`, bait ke-6
berada dalam `☕` dan panic. `char_indices()` memberi `(indeks_bait, char)` untuk setiap aksara;
`nth(max)` ialah aksara pertama yang **tidak** termasuk dalam hasil, jadi indeks baitnya tepat
sebagai hujung slice.

```rust,ignore
let akhir = teks.char_indices().nth(max).map_or(teks.len(), |(i, _)| i);
&teks[..akhir]
```
</details>

<details>
<summary>💡 Petunjuk 2 — output dimiliki kerana input mungkin sekejap</summary>

`hadapan_aksara` mengembalikan `&str` yang meminjam `teks`. Jika anda menyimpannya terus dalam
`Ringkasan` sebagai `&str`, anda perlu menambah parameter lifetime pada struct dan memastikan
`teks` hidup lebih lama daripada senarai. Dalam makmal ini `Ringkasan` menyimpan `String`
(hasil `to_string()`), jadi `senarai` kekal sah walaupun `teks` di-drop. Untuk versi berbeza,
lihat cabaran di bawah.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
const DATA: &str = "\
  Ali bin Ahmad
  SITI   Hawa

  Aminah binti Zulkifli
  Élodie Tan
";

fn bersihkan_baris(teks: &str) -> Vec<&str> {
    teks.lines().map(str::trim).filter(|b| !b.is_empty()).collect()
}

fn hadapan_aksara(teks: &str, max: usize) -> &str {
    let akhir = teks
        .char_indices()
        .nth(max)
        .map_or(teks.len(), |(i, _)| i);
    &teks[..akhir]
}

fn pendek_aksara(teks: &str, max: usize) -> String {
    if teks.chars().count() <= max {
        teks.to_string()
    } else {
        let mut hasil = hadapan_aksara(teks, max).to_string();
        hasil.push_str("...");
        hasil
    }
}

fn singkatan(nama: &str) -> String {
    let mut hasil = String::new();
    for perkataan in nama.split_whitespace() {
        if let Some(c) = perkataan.chars().next() {
            hasil.extend(c.to_uppercase());
        }
    }
    hasil
}

fn rapikan_ruang(teks: &str) -> String {
    teks.split_whitespace().collect::<Vec<_>>().join(" ")
}

#[derive(Debug)]
struct Ringkasan {
    nama: String,
    singkatan: String,
    paparan: String,
}

fn proses(teks: &str) -> Vec<Ringkasan> {
    bersihkan_baris(teks)
        .into_iter()
        .map(|baris| {
            let nama = rapikan_ruang(baris);
            Ringkasan {
                singkatan: singkatan(&nama),
                paparan: pendek_aksara(&nama, 12),
                nama,
            }
        })
        .collect()
}

fn main() {
    let senarai = proses(DATA);
    println!("{}", "=".repeat(58));
    println!("{:^58}", "SENARAI NAMA BERSIH");
    println!("{}", "=".repeat(58));
    println!("{:<4} {:<24} {:<10} {}", "Bil", "Nama", "Singkatan", "Paparan");
    println!("{}", "-".repeat(58));
    for (i, r) in senarai.iter().enumerate() {
        println!("{:<4} {:<24} {:<10} {}", i + 1, r.nama, r.singkatan, r.paparan);
    }
    println!("{}", "-".repeat(58));
    println!("Jumlah nama: {}", senarai.len());
    let jumlah_aksara: usize = senarai.iter().map(|r| r.nama.chars().count()).sum();
    println!("Jumlah aksara nama: {jumlah_aksara}");
    let terpanjang = senarai.iter().max_by_key(|r| r.nama.chars().count());
    if let Some(r) = terpanjang {
        println!("Nama terpanjang: {} ({} aksara)", r.nama, r.nama.chars().count());
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn baris_kosong_dan_ruang_dibuang() {
        let hasil = bersihkan_baris("  Ali  \n\n  Siti Hawa \n");
        assert_eq!(hasil, vec!["Ali", "Siti Hawa"]);
    }

    #[test]
    fn hadapan_selamat_pada_aksara_berbilang_bait() {
        let s = "Kopi ☕ panas";
        assert_eq!(hadapan_aksara(s, 0), "");
        assert_eq!(hadapan_aksara(s, 5), "Kopi ");
        assert_eq!(hadapan_aksara(s, 6), "Kopi ☕");
        assert_eq!(hadapan_aksara(s, 99), s);
    }

    #[test]
    fn singkatan_dan_pendek() {
        assert_eq!(singkatan("Ali bin Ahmad"), "ABA");
        assert_eq!(singkatan("Élodie Tan"), "ÉT");
        assert_eq!(pendek_aksara("Kopi ☕ panas", 6), "Kopi ☕...");
        assert_eq!(pendek_aksara("Siti Hawa", 12), "Siti Hawa");
    }

    #[test]
    fn proses_menghasilkan_data_dimiliki() {
        let hasil = {
            let data = String::from("  Ali   bin Ahmad \n\n Élodie Tan ");
            proses(&data)
        }; // data di-drop — hasil kekal sah kerana semua String dimiliki
        assert_eq!(hasil.len(), 2);
        assert_eq!(hasil[0].nama, "Ali bin Ahmad");
        assert_eq!(hasil[0].singkatan, "ABA");
        assert_eq!(hasil[0].paparan, "Ali bin Ahma...");
        assert_eq!(hasil[1].singkatan, "ÉT");
    }
}
```

`cargo run` menghasilkan output di atas; `cargo test` → `test result: ok. 4 passed`.
</details>

**Kenapa begini:**

- `bersihkan_baris` dan `hadapan_aksara` memulangkan slice yang meminjam input — tiada
  peruntukan untuk pembersihan dan paparan sementara.
- `hadapan_aksara` menggunakan `char_indices()` supaya potongan sentiasa jatuh pada sempadan
  UTF-8; `"Élodie"` dan `"Kopi ☕"` tidak menyebabkan panic.
- `proses` menyimpan `String` dalam `Ringkasan` kerana hasil perlu kekal sah selepas `DATA`
  (atau buffer input masa depan) tidak lagi tersedia.
- `singkatan` mengembangkan `char::to_uppercase()` dengan `extend`, jadi huruf besar berbilang
  aksara seperti `ß → SS` tidak terpotong.

## 🏆 Cabaran

1. **Baca dari fail.** Ganti `DATA` dengan `std::fs::read_to_string(path)?`, kemudian panggil
   `proses(&isi)`. Mengapa `Vec<Ringkasan>` masih sah selepas `isi` di-drop pada penghujung
   fungsi? Jika anda menukar `Ringkasan` kepada `Ringkasan<'a>` yang meminjam `&str`, apa yang
   perlu berubah pada tanda tangan `proses` dan `main`?
2. **Versi zero-copy.** Bina `Ringkasan<'a> { nama: &'a str, singkatan: String, paparan: String }`
   yang meminjam baris yang sudah dinormalkan? Bolehkah anda meminjam terus daripada `DATA`
   tanpa menormalkan ruang dalaman? Terangkan hadnya.
3. **Kira perkataan dan aksara.** Tambah statistik: jumlah perkataan dalam semua nama, bilangan
   nama yang mempunyai aksara bukan ASCII (`!nama.is_ascii()`), dan nama pertama mengikut abjad
   (`sort_by`).
4. **Potong dengan elipsis aksara.** Ubah `pendek_aksara` supaya apabila dipotong, jumlah
   **aksara** hasil termasuk `"..."` tidak melebihi `max` (contohnya `max = 8` memberi 5 aksara
   asal + `"..."`). Uji dengan `"Kopi ☕ panas"` dan `max = 8`.
5. **Kes `to_lowercase` dan perbandingan.** Tambah fungsi `cari_nama(senarai, "siti hawa")`
   yang membandingkan tanpa mengira huruf besar/kecil. Bincangkan kesan `to_lowercase()` pada
   panjang bait dan bila `eq_ignore_ascii_case` mencukupi (hanya untuk ASCII).

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Tukar `const DATA` kepada pembacaan fail. Jadual kekal seperti asal:

```rust,ignore
fn main() -> std::io::Result<()> {
    let senarai = {
        let isi = std::fs::read_to_string("nama.csv")?;
        proses(&isi)
    }; // `isi` di-drop di sini
    // … jadual yang sama …
    Ok(())
}
```

`senarai` masih sah kerana setiap medan `Ringkasan` ialah `String` miliknya sendiri. `proses` membaca `isi`, dan tidak menyimpan satu pinjaman pun daripadanya.

Dengan `Ringkasan<'a>` yang meminjam:

- `proses` menjadi `fn proses(teks: &str) -> Vec<Ringkasan<'_>>`.
- Blok di atas tidak lagi compile: E0597, `` `isi` does not live long enough ``. `isi` mesti diisytiharkan **di luar** blok, dan hidup selama `senarai`.

</details>

<details><summary>Jawapan 2</summary>

Meminjam baris yang **sudah dinormalkan** tidak boleh: `rapikan_ruang` membina `String` baharu di dalam `proses`, dan `String` itu mati di hujung fungsi. Compiler memberi E0515.

Meminjam terus daripada `DATA` boleh, kerana `trim` hanya memendekkan slice:

```rust,ignore
#[derive(Debug)]
struct Ringkasan<'a> {
    nama: &'a str,
    singkatan: String,
    paparan: String,
}

fn proses(teks: &str) -> Vec<Ringkasan<'_>> {
    bersihkan_baris(teks)
        .into_iter()
        .map(|nama| Ringkasan { nama, singkatan: singkatan(nama), paparan: pendek_aksara(nama, 12) })
        .collect()
}
```

Hadnya: slice hanya boleh menunjuk kepada bait yang **sudah ada**, secara bersambung. Ruang di hujung boleh dibuang. Ruang berganda di tengah tidak, jadi baris kedua kekal `SITI   Hawa`. `singkatan` dan `paparan` pula teks baharu, jadi ia mesti dimiliki.

Ujian `proses_menghasilkan_data_dimiliki` tidak lagi compile (E0597). Ujian itu tidak salah: ia menguji janji yang baru anda lepaskan.

Jalan tengah ialah `nama: Cow<'a, str>`: pinjam jika baris itu sudah kemas, bina `String` hanya jika ada ruang berganda.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
fn statistik(senarai: &[Ringkasan]) -> (usize, usize, Option<&str>) {
    let perkataan = senarai.iter().map(|r| r.nama.split_whitespace().count()).sum();
    let bukan_ascii = senarai.iter().filter(|r| !r.nama.is_ascii()).count();
    let mut nama: Vec<&str> = senarai.iter().map(|r| r.nama.as_str()).collect();
    nama.sort_by(|a, b| a.to_lowercase().cmp(&b.to_lowercase()));
    (perkataan, bukan_ascii, nama.first().copied())
}
```

Untuk data makmal: `(10, 1, Some("Ali bin Ahmad"))`. `Vec<&str>` yang disusun, bukan `senarai`, jadi susunan jadual tidak berubah.

- Tanpa `to_lowercase`, semua huruf besar datang sebelum semua huruf kecil: `"Zara"` sebelum `"ali"`.
- `cmp` membandingkan kod aksara, bukan abjad manusia: `"Élodie"` datang **selepas** `"Zara"`. Susunan mengikut bahasa memerlukan collation, contohnya crate `icu_collator`.
- Untuk yang pertama sahaja, `min_by_key(|n| n.to_lowercase())` sudah cukup, tanpa menyusun.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
/// Paling banyak `max` aksara, termasuk "...".
fn pendek_aksara(teks: &str, max: usize) -> String {
    if teks.chars().count() <= max {
        return teks.to_string();
    }
    let titik = hadapan_aksara("...", max); // max < 3: tiada ruang untuk tiga titik
    let asal = hadapan_aksara(teks, max - titik.len());
    format!("{asal}{titik}")
}
```

```rust,ignore
    #[test]
    fn elipsis_dikira_dalam_had() {
        assert_eq!(pendek_aksara("Kopi ☕ panas", 8), "Kopi ...");
        assert_eq!(pendek_aksara("Kopi ☕ panas", 12), "Kopi ☕ panas"); // muat, tidak dipotong
        for max in 0..15 {
            assert!(pendek_aksara("Kopi ☕ panas", max).chars().count() <= max);
        }
    }
```

`max - 3` yang ditulis terus akan panic dalam build debug apabila `max` ialah 0, 1 atau 2. `titik.len()` mengira bait, tetapi titik ialah ASCII, jadi bait dan aksara sama banyak.

Kontraknya berubah, jadi dua jangkaan dalam ujian lama turut berubah: `max = 6` memberi `"Kop..."`, dan `hasil[0].paparan` menjadi `"Ali bin A..."`. Dalam jadual, baris 3 pula menjadi `Aminah bi...`.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
fn cari_nama<'a>(senarai: &'a [Ringkasan], cari: &str) -> Option<&'a Ringkasan> {
    let cari = cari.to_lowercase(); // sekali sahaja, di luar gelung
    senarai.iter().find(|r| r.nama.to_lowercase() == cari)
}
```

`cari_nama(&senarai, "siti hawa")` menjumpai `SITI Hawa`, dan `"élodie tan"` menjumpai `Élodie Tan`.

`to_lowercase` boleh mengubah **panjang**, jadi kedudukan bait daripada hasilnya tidak boleh digunakan pada teks asal:

```rust
fn main() {
    assert_eq!("İ".len(), 2);
    assert_eq!("İ".to_lowercase().len(), 3); // i + titik bergabung

    assert!("SITI".eq_ignore_ascii_case("siti"));
    assert!(!"ÉLODIE".eq_ignore_ascii_case("élodie")); // É bukan ASCII
}
```

`eq_ignore_ascii_case` tidak membuat `String` baharu. Guna ia untuk teks yang memang ASCII: nama header HTTP, kod negeri, sambungan fail. Nama orang bukan salah satunya.

`to_lowercase` pun bukan jawapan lengkap: `"STRASSE"` dan `"straße"` tetap berbeza. Jika ini penting, simpan versi yang sudah dinormalkan, atau serahkan perbandingan kepada collation pangkalan data.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Tandatangan fungsi mana paling fleksibel untuk fungsi yang hanya
membaca teks?

- A) `fn baca(s: String)`  B) `fn baca(s: &String)`  C) `fn baca(s: &str)`  D) `fn baca(s: Vec<u8>)`

<details><summary>Jawapan</summary>

**C.** `&str` menerima literal `&str`, `&String` (melalui deref coercion) dan slice `&str`.
`&String` menolak literal; `String` memaksa pemanggil memindahkan atau mengklon; `Vec<u8>`
bukan teks UTF-8.
</details>

**2. Ramal output.** Apa yang dicetak?

```rust
fn main() {
    let s = "Kopi ☕ panas";
    println!("{} {}", s.len(), s.chars().count());
    println!("{:?}", s.get(0..6));
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
14 12
None
```

`len()` mengira 14 bait; `chars().count()` mengira 12 nilai skalar Unicode. Julat `0..6`
bermula pada sempadan 0 tetapi berakhir di tengah `☕` (bait 5..8), jadi `get` memulangkan
`None` dan tidak panic.
</details>

**3. Cari bug.** Kenapa kod ini gagal, dan apakah pembetulan terkecil?

```rust,compile_fail,E0382
fn main() {
    let asal = String::from("Rust");
    let pindah = asal;
    println!("{pindah}");
    println!("{asal}");
}
```

<details><summary>Jawapan</summary>

E0382: `String` tidak `Copy`, jadi `let pindah = asal;` memindahkan pemilikan; `asal` tidak sah
selepasnya. Pembetulan terkecil bergantung tujuan:

- Perlu dua pemilik bersamaan → `let pindah = asal.clone();`
- Hanya perlu membaca kedua-dua → `let pindah = &asal;` (jenis `&String`; boleh coercion ke
  `&str`)
- Jika `pindah` boleh terus mengambil alih → buang cetakan `asal` kemudian.
</details>

**4. Cari bug.** Kenapa fungsi ini gagal compile?

```rust,compile_fail,E0515
fn ringkas(teks: &str) -> &str {
    let pendek: String = teks.chars().take(3).collect();
    &pendek
}

fn main() {
    println!("{}", ringkas("Kopi ☕ panas"));
}
```

<details><summary>Jawapan</summary>

E0515: `pendek` ialah `String` tempatan yang di-drop pada penghujung `ringkas`; `&pendek`
meminjam nilai tempatan. Pilih:

- Pulangkan `String` yang dimiliki: `fn ringkas(teks: &str) -> String`
- Atau jika mahu `&str` tanpa peruntukan, potong `teks` pada sempadan aksara dengan
  `char_indices()` dan ikat lifetime output kepada `teks`:

```rust
fn ringkas<'a>(teks: &'a str, n: usize) -> &'a str {
    let akhir = teks.char_indices().nth(n).map_or(teks.len(), |(i, _)| i);
    &teks[..akhir]
}
```
</details>

**5. Ramal output.** Adakah kod ini compile?

```rust,compile_fail,E0716
fn main() {
    let r: &str = String::from("hello").as_str();
    println!("{r}");
}
```

<details><summary>Jawapan</summary>

**Tidak — E0716.** `String::from("hello")` ialah nilai sementara yang di-drop pada penghujung
penyataan `let`; `r` kemudiannya menjadi rujukan tergantung. Ikat pemiliknya dahulu:

```rust
fn main() {
    let milik = String::from("hello");
    let r: &str = milik.as_str();
    println!("{r}");
}
```

Atau jika teks hanya literal, terus `let r: &str = "hello";` (`&'static str`).
</details>

**6. Senario.** Anda membaca fail konfigurasi ke dalam `String` di dalam fungsi `muat_senarai`,
kemudian menyimpan baris-baris yang sepadan ke dalam `struct Senarai`. Bolehkah medan itu
berjenis `&str`? Terangkan syaratnya.

<details><summary>Jawapan</summary>

Jika `Senarai` dikembalikan daripada `muat_senarai` dan `String` fail di-drop apabila fungsi
tamat, **tidak boleh**: `&str` akan menunjuk ke buffer yang sudah dibebaskan (compiler akan
menolak dengan ralat lifetime). Simpan `String` yang dimiliki untuk setiap baris.

Anda boleh guna `&'a str` hanya jika `Senarai<'a>` juga menerima buffer input sebagai pinjaman
daripada pemanggil (`fn muat_senarai<'a>(teks: &'a str) -> Senarai<'a>`), dan pemanggil
menyimpan `String` induk itu hidup lebih lama daripada `Senarai`. Jika `Senarai` dikembalikan
daripada fungsi yang membaca fail sendiri, `String` ialah pilihan yang betul.
</details>

---

# 📌 Intipati

- `String` **memiliki** buffer heap UTF-8 yang boleh membesar; `&str` **meminjam** teks sedia
  ada sebagai (pointer + panjang) dan tidak memiliki apa-apa. Literal `"..."` ialah
  `&'static str`.
- Tukar `String → &str` dengan `&s`/`s.as_str()` adalah percuma. Tukar `&str → String` dengan
  `to_string()`/`String::from`/`format!` memperuntukkan dan menyalin.
- Parameter fungsi: guna `&str` (paling fleksibel). Pulangan: `String` jika mencipta/mengubah
  teks; `&str` hanya jika meminjam daripada input dengan lifetime yang betul. Medan struct yang
  disimpan: `String` kecuali struct itu sengaja meminjam dengan parameter lifetime.
- `s[0]` tidak dibenarkan kerana teks UTF-8 mempunyai aksara 1–4 bait. `.len()` mengira bait;
  `.chars().count()` mengira nilai skalar Unicode; `.chars().nth(i)` mengambil aksara; `.bytes()`
  memberi bait.
- Slicing `&s[a..b]` menyemak julat dan sempadan aksara semasa runtime dan **panic** jika
  salah. Gunakan `.get(a..b)` untuk `Option<&str>` atau kira sempadan dengan `char_indices()`.
- `String` tidak `Copy`; `let b = a;` memindahkan pemilikan. Guna `&a` untuk pinjam atau
  `a.clone()` jika benar-benar perlukan salinan heap.
- `"a" + "b"` gagal (E0369). `String + &str` menggerakkan sebelah kiri; `format!` dan
  `push_str` selalunya lebih jelas.
- `String::from_utf8`/`str::from_utf8` mengesahkan bait dan memulangkan `Result`; `as_bytes()`
  memberi pandangan `&[u8]` tanpa salinan. `char` bukan grafem, jadi segmentasi grafem memerlukan
  crate tambahan.
- Bila memproses teks daripada fail, orang tengah (`&str`) boleh dipinjam semasa memproses, tetapi
  data yang disimpan melepasi hayat buffer mesti dimiliki (`String`) atau diikat dengan lifetime
  yang sah.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Ownership](ownership.md) | Move, `Copy`, borrow dan peraturan pinjaman yang mengawal `String` |
| [Move vs Copy](move_vs_copy.md) | Kenapa `&str` `Copy` dan `String` tidak |
| [References & Lifetimes](references_lifetimes.md) | Slice `&str`, anotasi lifetime `'a`, elision dan `'static` |
| [Type Conversions](type_conversions.md) | `From`/`Into`, `FromStr`, `parse` dan penukaran jenis lanjut |
| [Error Handling](error_handling.md) | Mengendalikan `Result` daripada `parse` dan `String::from_utf8` |
| [Collection](collection.md) | `Vec<&str>` dan `Vec<String>`; bila guna `HashMap<String, _>` |
| [Smart Pointers](smart_pointers.md) | `Cow<'a, str>` untuk pinjam-atau-milik, `Box<str>` |
| [Clone vs Alternatives](clone_vs_alternatives.md) | Bila `.clone()` String boleh diganti dengan borrow atau `Cow` |
| [File Operations](file_operations.md) | Membaca fail teks dengan `read_to_string`; `OsString`/`PathBuf` untuk laluan bukan UTF-8 |
| [Unsafe Rust](unsafe_rust.md) | `String::from_utf8_unchecked` dan tanggungjawab menjaga invarian UTF-8 |
| [Cheat Sheet](cheat-sheet.md) | Jadual penuh fungsi string PHP → Rust |
| [Glosari](glosari.md) | Istilah `String`, `&str`, slice, bait, aksara dan UTF-8 |

---

# 📋 Rujukan Pantas — String vs &str

```text
JENIS
  str            unsized, sentiasa UTF-8 sah (biasanya dilihat sebagai &str)
  &str           fat pointer (ptr + len) = 16 bait; meminjam, Copy
  String         pemilik buffer heap (ptr + len + capacity) = 24 bait; tidak Copy
  "literal"      &'static str — teks dalam binari, tiada peruntukan heap

CIPTA / TUKAR
  &str → String:   s.to_string() / s.to_owned() / String::from(s) / format!("{s}")
  String → &str:   &s / s.as_str()               (percuma, tiada salinan)
  String → bytes:  s.as_bytes()                  (&[u8], pinjam)
  bytes → String:  String::from_utf8(vec)        (Result, mengesahkan UTF-8)
  bytes → &str:    std::str::from_utf8(slice)    (Result, meminjam)

REKA BENTUK API
  parameter: &str                  (terima literal, &String, &str)
  pulangan : String                (teks baharu / diubah)
             &'a str               (hanya potongan input dengan lifetime)
  struct   : String                (medan dimiliki)
             &'a str               (hanya dengan struct S<'a> + pemilik hidup cukup)
  pilihan  : Cow<'a, str>          (pinjam jika sama, milik jika perlu ubah)

UTF-8 / SLICE
  s.len()              bilangan bait (O(1))
  s.chars().count()    bilangan nilai skalar Unicode (O(n))
  s.chars().next()     Option<char> aksara pertama
  s.chars().nth(i)     Option<char> aksara ke-i (O(i))
  s.bytes()            bait demi bait (&[u8])
  s.char_indices()     (indeks_bait, char) setiap langkah
  s.get(a..b)          Option<&str> — selamat, tiada panic
  &s[a..b]             &str — PANIC jika luar julat / bukan sempadan aksara
  s.is_char_boundary(i) bool
  potong n aksara:     s.chars().take(n).collect::<String>()
  hujung aksara ke-n:  s.char_indices().nth(n).map_or(s.len(), |(i,_)| i)

OPERASI HARIAN
  trim / trim_start / trim_end
  split / split_whitespace / split_once / lines
  contains / starts_with / ends_with / find / rfind
  replace / replacen / strip_prefix / strip_suffix
  push / push_str / insert / insert_str / replace_range / clear
  join(" | ") / format!(...) / parse::<i32>()
  to_uppercase / to_lowercase (Unicode, alloc) / eq_ignore_ascii_case (ASCII)
  escape: \n \t \" \\ · raw string r"..." · byte string b"..."

PERANGKAP BIASA
  let s: String = "x";         E0308  → "x".to_string()
  s[0]                         E0277  → chars().next() / get(..)
  guna s selepas let t = s;    E0382  → &s atau clone()
  "a" + "b"                    E0369  → String::from("a") + "b" / format!
  cipta() -> &str { let s=…; &s } E0106/E0515 → pulangkan String
  &s[..n] pada aksara unicode  panic  → get() / char_indices()
  ubah s semasa &s aktif       E0502  → tamatkan pinjaman dahulu (NLL)
```

---

*String vs &str — daripada literal dan UTF-8 hingga API teks yang bersih. Selamat belajar!* 🦀
