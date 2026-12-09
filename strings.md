# 🔤 String vs &str — Kenapa Rust Ada Dua Jenis String?

> Untuk pemula: bab ini jawab soalan paling kerap dari programmer PHP —
> *"Kenapa `let s: String = "hello";` tak compile?"*
> Prasyarat: sudah baca [Ownership](ownership.md) (sekurang-kurangnya Bab 1–3).

---

## Peta Pembelajaran

```
Bab 1 → Dua jenis string: String vs &str
Bab 2 → Tukar antara keduanya
Bab 3 → Fungsi: terima &str, pulangkan String
Bab 4 → UTF-8: kenapa s[0] tak boleh
Bab 5 → Operasi biasa (PHP → Rust)
Bab 6 → Kesilapan biasa pemula
```

---

# BAB 1: Dua Jenis String 📦

## Analogi Mudah

```
String  = buku yang ANDA MILIKI
          → boleh conteng, tambah muka surat, buang
          → disimpan di heap, saiz boleh berubah

&str    = PINJAM buku orang (atau baca papan tanda)
          → baca sahaja, tak boleh ubah
          → hanya "penunjuk" + panjang ke teks yang wujud di tempat lain
```

| | `String` | `&str` |
|---|---|---|
| Pemilikan | Milik sendiri (owned) | Pinjaman (borrowed) |
| Boleh ubah? | Ya (kalau `mut`) | Tidak |
| Saiz | Boleh membesar | Tetap |
| Disimpan | Heap | Di mana-mana (binary, heap, stack) |
| Setara PHP | `$s = "..."` yang anda ubah-ubah | string literal yang anda hanya baca |

```rust
fn main() {
    // &str — string literal. Teks "Ali" disimpan dalam fail program (binary)
    let nama: &str = "Ali";

    // String — dimiliki, boleh diubah
    let mut salam: String = String::from("Hai, ");
    salam.push_str(nama);     // tambah di hujung
    salam.push('!');          // tambah satu char

    println!("{}", salam);    // Hai, Ali!
}
```

> 📝 **Ingat:** Semua teks dalam `"..."` dalam kod anda ialah `&str` (lebih tepat `&'static str` — hidup sepanjang program).

---

## 🧠 Brain Teaser #1

Kenapa kod ini tak compile?

```rust,ignore
fn main() {
    let s: String = "hello";
}
```

<details>
<summary>👀 Jawapan</summary>

`"hello"` ialah `&str` (pinjaman), bukan `String` (milik sendiri). Rust tak tukar secara automatik sebab `String` perlu **peruntukkan memori di heap** — Rust mahu anda nampak kos itu.

```text
error[E0308]: mismatched types
  expected `String`, found `&str`
help: try using a conversion method
  let s: String = "hello".to_string();
```

Betulkan:

```rust
fn main() {
    let s: String = "hello".to_string();
    // atau: String::from("hello")
    // atau: "hello".to_owned()
    println!("{s}");
}
```
</details>

---

# BAB 2: Tukar Antara Keduanya 🔁

```rust
fn main() {
    // &str → String (perlu peruntukan memori baru)
    let a: String = "satu".to_string();
    let b: String = String::from("dua");
    let c: String = "tiga".to_owned();
    let d: String = format!("{}-{}", a, b); // format! sentiasa pulangkan String

    // String → &str (percuma! hanya pinjam)
    let pinjam: &str = &d;          // auto-deref: &String → &str
    let pinjam2: &str = d.as_str(); // cara eksplisit

    println!("{c} {pinjam} {pinjam2}");
}
```

```
Arah tukaran:

   &str ──── .to_string() / String::from() ────▶ String   (kos: salin ke heap)
   &str ◀──────────── &s  /  s.as_str() ───────── String   (kos: sifar)
```

> 💡 **Petua:** Tukar `String → &str` sentiasa murah. Tukar `&str → String` ada kos. Jadi, **simpan `String`, hantar `&str`.**

---

# BAB 3: Fungsi — Terima &str, Pulangkan String 🔧

Peraturan emas untuk pemula:

```
Parameter fungsi  → guna &str   (boleh terima String DAN &str)
Nilai pulangan    → guna String (fungsi cipta teks baru)
Medan struct      → guna String (struct perlu MEMILIKI datanya)
```

```rust
// ✔ Terima &str — paling fleksibel
fn salam(nama: &str) -> String {
    format!("Selamat datang, {}!", nama)
}

struct Pekerja {
    nama: String, // ✔ struct memiliki datanya — guna String
}

fn main() {
    let literal = "Ali";                  // &str
    let dimiliki = String::from("Siti");  // String

    println!("{}", salam(literal));       // &str terus
    println!("{}", salam(&dimiliki));     // &String → &str secara automatik

    let p = Pekerja { nama: dimiliki };   // ownership berpindah ke struct
    println!("{}", salam(&p.nama));
}
```

```rust,ignore
// ❌ Kurang fleksibel — pemanggil terpaksa buat String dulu
fn salam_kaku(nama: String) -> String {
    format!("Hai {}", nama)
}
// salam_kaku("Ali");              // ❌ error: expected String, found &str
// salam_kaku("Ali".to_string());  // ✔ tapi membazir
```

---

## 🧠 Brain Teaser #2

Apa output program ini, dan kenapa baris terakhir tak boleh dinyahkomen?

```rust
fn main() {
    let asal = String::from("Rust");
    let pindah = asal;            // move!
    println!("{}", pindah);
    // println!("{}", asal);
}
```

<details>
<summary>👀 Jawapan</summary>

Output: `Rust`.

`String` **tidak** `Copy` — `let pindah = asal;` **memindahkan** pemilikan. Selepas itu `asal` tidak sah lagi (error E0382 *borrow of moved value*). Kalau perlukan dua salinan: `let pindah = asal.clone();`.

Bandingkan `&str`: `let a = "Rust"; let b = a;` — kedua-dua sah, sebab menyalin *rujukan* itu murah (`&str` ialah `Copy`).
</details>

---

# BAB 4: UTF-8 — Kenapa `s[0]` Tak Boleh? 🌏

Dalam PHP, `$s[0]` ambil byte pertama. Rust **tidak benarkan** `s[0]` pada string:

```rust,ignore
let s = String::from("hello");
let c = s[0]; // ❌ error: the type `str` cannot be indexed by `{integer}`
```

Sebab: string Rust sentiasa **UTF-8**. Satu "huruf" boleh jadi 1 hingga 4 byte:

```
"a"   → 1 byte
"é"   → 2 byte
"中"  → 3 byte
"🦀"  → 4 byte
```

Kalau Rust benarkan `s[0]`, anda mungkin dapat separuh huruf — sampah. Jadi Rust paksa anda pilih apa yang anda maksudkan:

```rust
fn main() {
    let s = "Kopi ☕ panas";

    // Panjang dalam BYTE (bukan huruf!)
    println!("len()          = {}", s.len());              // 14

    // Bilangan huruf (char)
    println!("chars().count() = {}", s.chars().count());  // 12

    // Huruf pertama
    let pertama: Option<char> = s.chars().next();
    println!("pertama = {:?}", pertama);                  // Some('K')

    // Huruf ke-5 (indeks 5)
    println!("ke-5 = {:?}", s.chars().nth(5));            // Some('☕')

    // Slice ikut BYTE — mesti jatuh di sempadan huruf
    println!("&s[0..4] = {}", &s[0..4]);                  // Kopi

    // Cara selamat: get() pulangkan None kalau sempadan salah
    println!("get(0..6) = {:?}", s.get(0..6));            // None (potong ☕ di tengah)
}
```

> ⚠️ `&s[0..6]` (tanpa `get`) akan **panic** jika 6 bukan sempadan huruf. Guna `.get(..)` atau `.chars()` bila teks datang dari pengguna.

PHP setara:

| PHP | Rust |
|---|---|
| `strlen($s)` (byte) | `s.len()` |
| `mb_strlen($s)` (huruf) | `s.chars().count()` |
| `mb_substr($s, 0, 3)` | `s.chars().take(3).collect::<String>()` |
| `$s[0]` | `s.chars().next()` |

---

# BAB 5: Operasi Biasa (PHP → Rust) 🧰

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

    // strpos — pulangkan Option<usize> (indeks byte)
    println!("{:?}", bersih.find("Siti"));        // Some(11)
    println!("{:?}", bersih.find("Zara"));        // None

    // Gabung string
    let mut s = String::from("KADA");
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

> 💡 Senarai penuh perbandingan fungsi PHP ada di [Cheat Sheet](cheat-sheet.md) seksyen *4. Strings*.

---

# BAB 6: Kesilapan Biasa Pemula ⚠️

| Kesilapan | Mesej compiler | Betulkan |
|---|---|---|
| `let s: String = "x";` | `expected String, found &str` | `"x".to_string()` |
| `s[0]` | `cannot be indexed by {integer}` | `s.chars().next()` |
| Guna `s` selepas `let t = s;` | `borrow of moved value` (E0382) | `&s` atau `s.clone()` |
| `fn f(s: String)` dipanggil `f("x")` | `expected String, found &str` | Tukar parameter ke `&str` |
| Pulangkan `&str` dari teks yang dicipta dalam fungsi | `missing lifetime specifier` (E0106) | Pulangkan `String` |
| `"a" + "b"` | `cannot add &str to &str` | `format!("{}{}", a, b)` atau `String::from("a") + "b"` |

```rust,ignore
// ❌ E0106 missing lifetime specifier — fungsi tiada input untuk "dipinjam",
//    dan `hasil` mati bila fungsi tamat, jadi pinjaman akan "tergantung" (dangling)
fn cipta() -> &str {
    let hasil = String::from("baru");
    &hasil
}

// ✔ Pulangkan String — pemilikan berpindah ke pemanggil
fn cipta_betul() -> String {
    String::from("baru")
}
```

---

## 📋 Rujukan Pantas

```
Cipta:      "teks"  (&str)   String::from("teks")  "teks".to_string()  format!(..)
Pinjam:     &s   s.as_str()
Parameter:  &str          Pulangan: String          Medan struct: String
Panjang:    s.len() (byte)   s.chars().count() (huruf)
Huruf:      s.chars().next()   s.chars().nth(i)
Slice:      &s[a..b] (boleh panic)   s.get(a..b) (Option)
Ubah:       s.push('x')  s.push_str("xy")  s += "xy"
```

## 🏆 Cabaran

1. Tulis `fn singkatan(nama: &str) -> String` — `"Ali bin Ahmad"` → `"ABA"`.
2. Tulis `fn potong(teks: &str, max: usize) -> String` yang potong ikut **huruf** (bukan byte) dan tambah `"..."` jika dipotong. Uji dengan `"Kopi ☕ panas"`.
3. Kenapa `fn panjang(s: &String) -> usize` dianggap kurang baik berbanding `fn panjang(s: &str) -> usize`? (Petunjuk: `cargo clippy`.)

**Seterusnya:** [Closures & Iterators](closures_iterators.md)
