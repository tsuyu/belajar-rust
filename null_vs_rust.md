# 🚫 Null vs Rust — "The Billion Dollar Mistake"

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Struct & Enum](struct_enum.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan kenapa null berbahaya (termasuk dalam PHP 8)
> - terjemah corak null PHP (`??`, `?->`) ke Rust
> - kenal pasti anti-pattern penggunaan Option
>
> ➡️ **Seterusnya:** [Option & Result](option_result.md) · 🔗 **Berkaitan:** [Option & Result](option_result.md), [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md)
<!-- meta:end -->

> "I call it my billion-dollar mistake. It was the invention of the null reference."
> — Tony Hoare, QCon London 2009 (beliau memperkenalkan *null reference* dalam ALGOL W pada 1965)
>
> Safe Rust tiada null reference. Tapi ia ada sesuatu yang jauh lebih baik.
> Faham kenapa, dan cara Rust handle "tiada nilai".

---

## Masalah Null

```
Bahasa lain: null boleh muncul di MANA-MANA, BILA-BILA MASA

Java:
  String nama = pekerja.getNama();
  int panjang = nama.length(); // NullPointerException! 💥
  // Siapa tahu nama boleh null? Programmer kena "ingat"

PHP:
  $nilai = $data['kunci']; // Warning: Undefined array key "kunci"  → $nilai = null
  echo strlen($nilai);     // PHP 8.1+: Deprecated: Passing null to parameter #1…
                           // dan strlen() pulangkan 0 — program TERUS berjalan
                           // dengan nilai salah! (TypeError hanya jika strict_types=1)

JavaScript:
  const n = obj.pekerja.nama; // Cannot read property 'nama' of undefined
  console.log(n.toUpperCase()); // TypeError: null.toUpperCase

C:
  char* s = cari_nama(1001);
  printf("%d", strlen(s)); // Segmentation fault — s adalah NULL
  // Program CRASH! OS terpaksa bunuh proses!

Masalah utama:
  ✗ Null boleh ada DI MANA-MANA (setiap reference boleh null)
  ✗ Tidak ada cara tahu tanpa dokumentasi atau pengalaman
  ✗ Runtime error — crash semasa production!
  ✗ Sukar debug — crash jauh dari punca sebenar
  ✗ "Billion dollar" dalam kos debugging dan downtime
```

---

## Penyelesaian Rust: Option\<T\>

```rust,ignore
// Safe Rust TIADA null reference.
// (Null pointer hanya wujud sebagai raw pointer, *const T, dalam unsafe/FFI.)
// Sebaliknya ada Option<T>:

enum Option<T> {
    Some(T),  // Ada nilai
    None,     // Tiada nilai
}

// Perbezaan KRITIKAL:
//   Null: boleh ada pada mana-mana jenis, tidak nampak pada type
//   Option: NAMPAK pada type — terpaksa handle!

// Contoh:
let nama: String = "Ali".into();        // PASTI ada nilai
let nama: Option<String> = Some("Ali".into()); // MUNGKIN ada
let tiada: Option<String> = None;              // Tiada nilai

// Kalau fungsi return String → PASTI ada nilai
// Kalau fungsi return Option<String> → MUNGKIN tiada

// Compiler akan PAKSA anda handle None!
```

---

## Peta Pembelajaran

```
Bab 1  → Kenapa Null Bahaya
Bab 2–7 → Option<T>: rujukan ke Option & Result + terjemahan PHP
Bab 8  → Pattern Dunia Sebenar
Bab 9  → Anti-patterns — Jangan Buat Ini
Bab 10 → Mini Project: Perbandingan PHP vs Rust
```

---

# BAB 1: Kenapa Null Bahaya 💣

## Null Safety dalam Bahasa Lain

```java
// Java — NullPointerException (NPE) adalah bug paling biasa
public class Contoh {
    public static void main(String[] args) {
        String nama = null;
        System.out.println(nama.length()); // NPE! Crash!

        // Defensive programming yang melelahkan:
        if (nama != null) {
            System.out.println(nama.length()); // pelik dan verbose
        }

        // Masalah: kena check null DI MANA-MANA
        // Kalau lupa satu → production crash
    }
}
```

```php
// PHP — null boleh datang dari mana-mana
function dapatPekerja(Db $db, int $id): ?Pekerja {
    return $db->find($id); // null kalau tidak jumpa — tapi siapa ingat?
}

$p = dapatPekerja($db, 1001);
echo $p->getNama(); // Fatal error: Uncaught Error: Call to a member function
                    // getNama() on null  ← hanya bila $p memang null, semasa RUNTIME
```

```javascript
// JavaScript — undefined dan null berbeza tapi sama bahaya
function ambilNama(pengguna) {
    return pengguna.profil.nama; // TypeError kalau profil undefined
}

// Optional chaining (baru dalam JS, konsep dari bahasa lain):
const nama = pengguna?.profil?.nama; // Returns undefined kalau tidak ada
// Tapi masih mungkin guna undefined tanpa sedar!
```

---

## 🧠 Brain Teaser #1

Bahasa mana yang akan crash dan bahasa mana yang selamat?

```rust,compile_fail
// Rust
fn cari_pekerja(id: u32) -> Option<String> {
    if id == 1 { Some("Ali".into()) } else { None }
}

fn main() {
    let nama = cari_pekerja(99);
    println!("{}", nama); // Compile?
}
```

<details>
<summary>👀 Jawapan</summary>

```
RUST: TIDAK COMPILE! (compile error, bukan runtime crash)

Error:
  error[E0277]: `Option<String>` doesn't implement `Display`
  Tidak boleh println! secara terus Option<String>!
  Compiler PAKSA anda handle None!

  // Betul:
  match cari_pekerja(99) {
      Some(nama) => println!("{}", nama),
      None       => println!("Tidak dijumpai"),
  }

  // Atau:
  if let Some(nama) = cari_pekerja(99) {
      println!("{}", nama);
  }

JAVA: Compile OK, tapi crash bila run:
  String nama = cariPekerja(99); // return null
  System.out.println(nama);       // "null" (print perkataan null)
  nama.length();                  // NullPointerException! Crash!

PERBEZAAN FUNDAMENTAL:
  Null: Error semasa RUNTIME (production crash)
  Option: Error semasa COMPILE (sebelum deploy!)

  Rust: "Saya tidak boleh compile ini sampai anda handle None"
  Java: "Okay compile, tapi good luck dalam production 😈"
```
</details>

---

# BAB 2–7: Option\<T\> — Rujukan ke Bab Canonical ✅

Bab ini fokus pada **kenapa** null berbahaya dan cara menterjemah corak null PHP ke Rust.
Butiran `Option<T>` sendiri diterangkan sekali sahaja dalam
[Option & Result](option_result.md):

| Topik | Di mana |
|---|---|
| Definisi `Option<T>`, `Some`/`None` | [A1: Apa Itu Option?](option_result.md#a1-apa-itu-option) |
| Cara membaca nilai: `match`, `if let`, `let else`, `unwrap_or`… | [A3: Baca Nilai dari Option](option_result.md#a3-baca-nilai-dari-option) |
| Method: `map`, `and_then`, `filter`, `ok_or`, `zip`… | [A4: Method-method Option Penting](option_result.md#a4-method-method-option-penting) |
| Option dalam struct dan fungsi | [A5: Option dalam Struct & Fungsi](option_result.md#a5-option-dalam-struct--fungsi) |
| Rantaian Option (ganti semakan null berganda) | [C2: Pattern Idiomatik](option_result.md#c2-pattern-idiomatik), [Chaining & Idiomatic](chaining_idiomatic.md#bab-3-optionresult-chaining-) |
| Option atau Result? | [C3: Perbandingan](option_result.md#c3-perbandingan--bila-guna-option-vs-result) |

Terjemahan pantas corak PHP:

| PHP | Rust |
|---|---|
| `$x ?? 'lalai'` | `x.unwrap_or("lalai")` |
| `$p?->alamat?->bandar` | `p.as_ref()?.alamat.as_ref()?.bandar` (dalam fungsi yang pulangkan `Option`) |
| `if ($x !== null) { … }` | `if let Some(x) = x { … }` |
| `return null;` | `return None;` |

## 🧠 Brain Teaser #2

Apa output kod ini? Kenapa?

```rust
fn main() {
    let v: Vec<i32> = vec![10, 20, 30];

    let hasil = v.get(5)       // indeks 5 tidak ada
        .map(|&n| n * 2)
        .filter(|&n| n > 100)
        .unwrap_or(0);

    println!("{}", hasil);

    let hasil2 = v.get(1)      // indeks 1 = 20
        .map(|&n| n * 2)       // 40
        .filter(|&n| n > 100)  // 40 > 100? Tidak!
        .unwrap_or(0);

    println!("{}", hasil2);

    let hasil3 = v.get(2)      // indeks 2 = 30
        .map(|&n| n * 2)       // 60
        .filter(|&n| n > 50)   // 60 > 50? Ya!
        .unwrap_or(0);

    println!("{}", hasil3);
}
```

<details>
<summary>👀 Jawapan</summary>

```
Output:
  0    ← v.get(5) = None → map = None → filter = None → unwrap_or = 0
  0    ← v.get(1) = Some(&20) → map = Some(40) → filter(40>100=false) = None → 0
  60   ← v.get(2) = Some(&30) → map = Some(60) → filter(60>50=true) = Some(60) → 60

Kenapa ini hebat?
  Tiada crash! Tiada null check! Tiada IndexOutOfBounds!
  Chain method berfungsi dengan betul walaupun ada None.
  None "menular" — bila ada None dalam chain, semua lepas itu jadi None.
  Kita handle semuanya di HUJUNG dengan unwrap_or.

Berbanding Java:
  int[] v = {10, 20, 30};
  // v[5] → ArrayIndexOutOfBoundsException! CRASH!
  // Tiada cara yang elegan untuk chain seperti ini
```
</details>

---

# BAB 8: Pattern Dunia Sebenar 🌍

## Pattern yang Selalu Muncul

```rust
use std::collections::HashMap;

// ── Pattern 1: Default value ──────────────────────────────────
struct Tetapan {
    warna_tema:  Option<String>,
    bahasa:      Option<String>,
    ukuran_fon:  Option<u32>,
}

impl Tetapan {
    fn warna_tema(&self) -> &str {
        self.warna_tema.as_deref().unwrap_or("biru")
    }

    fn bahasa(&self) -> &str {
        self.bahasa.as_deref().unwrap_or("ms")
    }

    fn ukuran_fon(&self) -> u32 {
        self.ukuran_fon.unwrap_or(14)
    }
}

// ── Pattern 2: Early return dengan ? ─────────────────────────
fn proses(
    db: &HashMap<u32, String>,
    id: u32,
) -> Option<String> {
    let nama = db.get(&id)?;       // return None kalau tiada
    let trimmed = nama.trim();
    if trimmed.is_empty() { return None; }
    Some(trimmed.to_uppercase())
}

// ── Pattern 3: Collect Option ─────────────────────────────────
fn parse_semua(input: &[&str]) -> Option<Vec<i32>> {
    // Kalau ADA SATU gagal → semua None
    input.iter()
        .map(|s| s.parse::<i32>().ok())
        .collect()
}

fn main() {
    // Collect — semua mesti Some
    println!("{:?}", parse_semua(&["1", "2", "3"]));    // Some([1, 2, 3])
    println!("{:?}", parse_semua(&["1", "abc", "3"]));  // None (ada yang gagal)
}

// ── Pattern 4: Lazy initialization ───────────────────────────
struct LazyData {
    cache: Option<Vec<u8>>,
}

impl LazyData {
    fn baru() -> Self { LazyData { cache: None } }

    fn data(&mut self) -> &[u8] {
        // Kira hanya sekali, cache untuk seterusnya
        self.cache.get_or_insert_with(|| {
            println!("(mengira data...)");
            vec![1, 2, 3, 4, 5]
        })
    }
}

fn demo_lazy() {
    let mut ld = LazyData::baru();
    println!("{:?}", ld.data()); // (mengira data...) [1, 2, 3, 4, 5]
    println!("{:?}", ld.data()); // [1, 2, 3, 4, 5] ← tidak kira semula!
}

// ── Pattern 5: Option dalam HashMap ──────────────────────────
fn kemas_atau_tetap(
    map: &mut HashMap<String, i32>,
    kunci: &str,
    nilai: Option<i32>,
) {
    match nilai {
        Some(v) => { map.insert(kunci.into(), v); }
        None    => { /* tidak ubah apa-apa */ }
    }
}

// ── Pattern 6: Flatten nested Option ─────────────────────────
// 'a: hasil dipinjam dari map2 — compiler perlu tahu (dua input rujukan)
fn cari_berganda<'a>(
    map1: &HashMap<u32, u32>,
    map2: &'a HashMap<u32, String>,
    kunci1: u32,
) -> Option<&'a String> {
    let kunci2 = map1.get(&kunci1)?;  // Option<&u32>
    map2.get(kunci2)                   // Option<&String>
}
```

---

# BAB 9: Anti-patterns — Jangan Buat Ini ⛔

## Cara Salah Guna Option

```rust
fn main() {
    let opt: Option<i32> = Some(42);

    // ══════════════════════════════════════════════════════════
    // ❌ ANTI-PATTERN 1: unwrap() tanpa fikir
    // ══════════════════════════════════════════════════════════
    let n = opt.unwrap(); // PANIC kalau None!
    // Bila guna? Hanya bila PASTI ada nilai atau dalam test

    // ══════════════════════════════════════════════════════════
    // ❌ ANTI-PATTERN 2: is_some() + unwrap()
    // ══════════════════════════════════════════════════════════
    if opt.is_some() {
        let n = opt.unwrap(); // TIDAK PERLU! Guna if let!
        println!("{}", n);
    }

    // ✔ BETUL:
    if let Some(n) = opt {
        println!("{}", n);
    }

    // ══════════════════════════════════════════════════════════
    // ❌ ANTI-PATTERN 3: Simulate null dengan Option:None
    // ══════════════════════════════════════════════════════════
    fn cari(id: u32) -> Option<i32> {
        // JANGAN guna None sebagai "error" indicator
        // kalau ada sebab kenapa gagal → guna Result!
        if id == 0 { return None; } // kenapa gagal? "id = 0"?
        Some(id as i32)
    }

    // ✔ BETUL kalau ada maklumat error:
    fn cari_betul(id: u32) -> Result<i32, String> {
        if id == 0 { return Err("ID tidak boleh sifar".into()); }
        Ok(id as i32)
    }

    // ══════════════════════════════════════════════════════════
    // ⚠️ SELALUNYA ANTI-PATTERN 4: Nested Option
    // ══════════════════════════════════════════════════════════
    let nested: Option<Option<i32>> = Some(Some(42));
    // Selalunya tanda reka bentuk perlu disemak. (Ada kes sah: contohnya
    // HashMap<K, Option<V>>::get pulangkan Option<&Option<V>>, dan serde
    // guna Option<Option<T>> untuk beza "field tiada" vs "field null".)

    // ✔ BETUL: flatten atau reka semula
    let flat = nested.flatten(); // Some(42)

    // ══════════════════════════════════════════════════════════
    // ❌ ANTI-PATTERN 5: match untuk perkara yang ada method
    // ══════════════════════════════════════════════════════════
    let hasil = match opt {
        Some(n) => n * 2,
        None    => 0,
    };

    // ✔ BETUL: guna map_or
    let hasil = opt.map_or(0, |n| n * 2);

    // ══════════════════════════════════════════════════════════
    // ⚠️ SELALUNYA ANTI-PATTERN 6: Option<bool>
    // ══════════════════════════════════════════════════════════
    let aktif: Option<bool> = Some(true);
    // Option<bool> = tiga keadaan: Some(true), Some(false), None.
    // Untuk kolum DB nullable atau JSON, ini memang biasa. Dalam logik
    // aplikasi sendiri, enum bernama selalunya lebih jelas:

    enum StatusAktif { Aktif, TidakAktif, BelumDiketahui }
    // Ini lebih jelas!

    // ══════════════════════════════════════════════════════════
    // ❌ ANTI-PATTERN 7: Clone bila boleh borrow
    // ══════════════════════════════════════════════════════════
    let s: Option<String> = Some("hello".into());

    // Buruk:
    let panjang = s.clone().map(|x| x.len()); // clone tidak perlu!

    // ✔ Betul: as_deref atau as_ref
    let panjang = s.as_deref().map(|x| x.len()); // &str, tiada clone
    let panjang = s.as_ref().map(|x| x.len());   // &String, tiada clone
}
```

---

# BAB 10: Mini Project — PHP vs Rust 🆚

```rust
// ══════════════════════════════════════════════════════════════
// Simulasi: Sistem cari pekerja
// PHP vs Rust — lihat perbezaan keselamatan
// ══════════════════════════════════════════════════════════════

// ─── SIMULASI PHP (dalam komen) ───────────────────────────────
//
// function cariPekerja($id) {
//     // Mungkin return null atau Pekerja!
//     if ($id == 1) return new Pekerja("Ali", "ICT", 4500);
//     return null; // ← bahaya!
// }
//
// function prosesGaji($id) {
//     $p = cariPekerja($id);
//     // Programmer MESTI ingat $p boleh null!
//     // Kalau lupa: Fatal error: Call to member function
//     return $p->getGaji() * 1.1; // CRASH kalau $p null!
//
//     // Defensive (penat dan mudah lupa):
//     if ($p !== null) {
//         return $p->getGaji() * 1.1;
//     }
//     return 0;
// }
//
// ─── RUST ──────────────────────────────────────────────────────

use std::collections::HashMap;

#[derive(Debug, Clone)]
struct Pekerja {
    nama:     String,
    bahagian: String,
    gaji:     f64,
    emel:     Option<String>,      // OPTIONAL
    supervisor_id: Option<u32>,    // OPTIONAL
}

impl Pekerja {
    fn baru(nama: &str, bahagian: &str, gaji: f64) -> Self {
        Pekerja {
            nama:          nama.into(),
            bahagian:      bahagian.into(),
            gaji,
            emel:          None,
            supervisor_id: None,
        }
    }

    fn dengan_emel(mut self, emel: &str) -> Self {
        self.emel = Some(emel.into());
        self
    }

    fn dengan_supervisor(mut self, id: u32) -> Self {
        self.supervisor_id = Some(id);
        self
    }

    fn emel_domain(&self) -> Option<&str> {
        // Optional chaining yang selamat!
        self.emel
            .as_deref()
            .and_then(|e| e.split('@').nth(1))
    }
}

struct Sistem {
    pekerja: HashMap<u32, Pekerja>,
}

impl Sistem {
    fn baru() -> Self {
        Sistem { pekerja: HashMap::new() }
    }

    fn tambah(&mut self, id: u32, pekerja: Pekerja) {
        self.pekerja.insert(id, pekerja);
    }

    // Return type JELAS: Option<&Pekerja>
    // Caller MESTI handle None — compiler paksa!
    fn cari(&self, id: u32) -> Option<&Pekerja> {
        self.pekerja.get(&id)
    }

    fn kira_gaji_naik(&self, id: u32, kadar: f64) -> Option<f64> {
        // ? propagate None dengan elegan
        let pekerja = self.cari(id)?;
        Some(pekerja.gaji * (1.0 + kadar))
    }

    fn nama_supervisor(&self, id: u32) -> Option<&str> {
        let pekerja = self.cari(id)?;
        let sup_id  = pekerja.supervisor_id?;
        let sup     = self.cari(sup_id)?;
        Some(&sup.nama)
    }

    fn ringkasan_gaji(&self, id: u32) -> String {
        match self.cari(id) {
            Some(p) => format!(
                "{} ({}): RM{:.2}{}",
                p.nama,
                p.bahagian,
                p.gaji,
                p.emel.as_deref()
                    .map(|e| format!(" <{}>", e))
                    .unwrap_or_default()
            ),
            None => format!("Pekerja #{} tidak dijumpai", id),
        }
    }
}

fn main() {
    println!("{}", "═".repeat(60));
    println!("{:^60}", "Sistem Pekerja — Rust vs Null");
    println!("{}\n", "═".repeat(60));

    let mut sistem = Sistem::baru();

    // Tambah pekerja
    sistem.tambah(1, Pekerja::baru("Ali Ahmad", "ICT", 4500.0)
        .dengan_emel("ali@example.com")
        .dengan_supervisor(99)
    );
    sistem.tambah(2, Pekerja::baru("Siti Hawa", "HR", 3800.0)
        // Sengaja tiada emel — ini OK!
    );
    sistem.tambah(99, Pekerja::baru("Dr. Hassan", "Pengurusan", 8000.0)
        .dengan_emel("hassan@example.com")
    );

    println!("=== Cari Pekerja ===\n");

    // ── Cari yang ada ────────────────────────────────────────
    match sistem.cari(1) {
        Some(p) => println!("✔ Jumpa: {} ({})", p.nama, p.bahagian),
        None    => println!("✗ Tidak dijumpai"),
    }

    // ── Cari yang tidak ada ───────────────────────────────────
    match sistem.cari(999) {
        Some(p) => println!("✔ Jumpa: {}", p.nama),
        None    => println!("✗ ID 999 tidak dijumpai — SELAMAT, tiada crash!"),
    }

    println!("\n=== Ringkasan Gaji ===\n");
    for id in [1, 2, 99, 999] {
        println!("{}", sistem.ringkasan_gaji(id));
    }

    println!("\n=== Kira Kenaikan Gaji ===\n");
    for id in [1u32, 2, 999] {
        match sistem.kira_gaji_naik(id, 0.10) {
            Some(gaji_baru) => println!("Pekerja #{}: RM{:.2} → RM{:.2}",
                id,
                sistem.cari(id).unwrap().gaji,
                gaji_baru),
            None => println!("Pekerja #{} tidak dijumpai — tiada crash!", id),
        }
    }

    println!("\n=== Cari Supervisor ===\n");
    for id in [1u32, 2, 99, 999] {
        match sistem.nama_supervisor(id) {
            Some(nama) => println!("Supervisor pekerja #{}: {}", id, nama),
            None       => println!("Pekerja #{}: tiada supervisor atau tidak dijumpai", id),
        }
    }

    println!("\n=== Optional Fields ===\n");
    for id in [1u32, 2, 99] {
        if let Some(p) = sistem.cari(id) {
            // Akses emel — selamat!
            match p.emel_domain() {
                Some(domain) => println!("{}: domain emel = {}", p.nama, domain),
                None         => println!("{}: tiada emel", p.nama),
            }
        }
    }

    println!("\n{}", "═".repeat(60));
    println!("  Tiada satu pun NullPointerException!");
    println!("  Semua kes None dihandle — dipaksa oleh compiler.");
    println!("{}", "═".repeat(60));
}
```

---

# 📋 Rujukan Pantas — Option Cheat Sheet

## Buat Option

```rust,ignore
let ada:   Option<i32>    = Some(42);
let tiada: Option<i32>    = None;
let dari_kondisi          = if syarat { Some(nilai) } else { None };
```

## Handle Option

```rust,ignore
match opt { Some(v) => ..., None => ... }   // kawalan penuh
if let Some(v) = opt { ... }                 // bila hanya Some penting
if let Some(v) = opt { ... } else { ... }   // dengan else
while let Some(v) = iter.next() { ... }     // dalam loop
let Some(v) = opt else { return; };         // let else (Rust 1.65+)
opt?                                         // propagate None (dalam fungsi return Option)
```

## Methods Penting

```rust,ignore
// Semak
opt.is_some()               // → bool
opt.is_none()               // → bool

// Ambil (HATI-HATI)
opt.unwrap()                // PANIC kalau None
opt.expect("mesej")         // PANIC + mesej
opt.unwrap_or(default)      // nilai default
opt.unwrap_or_else(|| ...)  // lazy default
opt.unwrap_or_default()     // Default::default()

// Transform (selamat)
opt.map(|v| ...)            // ubah Some, kekalkan None
opt.map_or(d, |v| ...)      // transform dengan default
opt.and_then(|v| ...)       // chain yang mungkin None (flatmap)
opt.filter(|v| ...)         // None jika gagal predikat
opt.or(other)               // fallback kalau None
opt.or_else(|| ...)         // lazy fallback

// Borrow
opt.as_ref()                // Option<T> → Option<&T>
opt.as_deref()              // Option<String> → Option<&str>
opt.as_mut()                // Option<T> → Option<&mut T>

// Convert
opt.ok_or(err)              // Option → Result
opt.flatten()               // Option<Option<T>> → Option<T>
result.ok()                 // Result → Option (buang error)
```

## Peraturan Emas

```
1. Option BUKAN null — ia adalah null yang selamat dengan API
2. Compiler PAKSA handle None — tiada surprise
3. ? lebih baik dari unwrap() untuk propagate
4. unwrap() hanya dalam test atau bila pasti ada
5. Guna expect() dengan mesej berguna kalau terpaksa unwrap
6. map/and_then/filter lebih elegan dari match untuk transform
7. Option → tiada maklumat kenapa None
   Result → ada maklumat kenapa Err
8. as_deref() untuk Option<String> → Option<&str> tanpa clone
```

---

*Tony Hoare minta maaf atas null.*
*Rust tidak ada null — ada Option yang compiler paksa anda handle.*
*Billion dollar mistake bertukar jadi zero dollar problem.* 🦀
