# 🔵 HashSet: Siapa, Bukan Berapa

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [HashMap](hashmap.md)
>
> 🎯 **Anda akan boleh:**
> - kira orang, bukan imbasan: guna `HashSet` apabila soalannya "siapa"
> - jawab "apa yang kurang?" dengan operasi set, pada arah yang betul
> - bezakan "mana-mana" daripada "semua", dan elak set kosong yang meluluskan segalanya
> - kesan pendua dan bulatan dengan `bool` daripada `insert`
> - cari yang sepunya antara banyak set
> - baca dan betulkan 5 ralat `HashSet` yang biasa
>
> ➡️ **Seterusnya:** [BinaryHeap](binaryheap.md) · 🔗 **Berkaitan:** [HashMap](hashmap.md), [Collections: Peta Besar](collection.md), [Web Security](web_security.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `HashSet<T>`: keunikan, operasi set, dan soalan "mana-mana atau semua?".
> Apa yang menjadikan dua item "sama", dan hasher → [HashMap](hashmap.md). `BTreeSet`, dan memilih collection → [Collections](collection.md). Buang pendua daripada `Vec` tanpa mengubah
> susunan → [Teknik Array PHP → Rust](array_techniques.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. Laluan fail dalam mesej ralat dibuang, dan beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Bas yang Bertolak Awal

Rombongan sekolah. Tiga murid didaftarkan, dan setiap seorang mengimbas kad semasa naik bas:

```rust
fn main() {
    let daftar = ["Ali", "Siti", "Mei"];
    let imbasan = ["Ali", "Siti", "Ali"];

    if imbasan.len() == daftar.len() {
        println!("{}/{} sudah naik. Bas boleh bertolak!", imbasan.len(), daftar.len());
    }
}
```

```text
3/3 sudah naik. Bas boleh bertolak!
```

Mei masih di tandas. Ali mengimbas dua kali.

Kod itu mengira **imbasan**, sedangkan soalannya tentang **orang**. Dan walaupun jawapannya "belum", ia tidak boleh memberitahu anda siapa yang perlu dicari. Dengan set:

```rust
use std::collections::HashSet;

fn main() {
    let daftar = HashSet::from(["Ali", "Siti", "Mei"]);
    let naik = HashSet::from(["Ali", "Siti", "Ali"]); // Ali disimpan sekali sahaja

    println!("{} orang naik", naik.len());
    for nama in daftar.difference(&naik) {
        println!("belum naik: {nama}");
    }
}
```

```text
2 orang naik
belum naik: Mei
```

`HashSet` ialah `HashMap` yang menyimpan kunci sahaja. Ia menjawab **siapa**, bukan **berapa kali**.

## 🤔 Fikir Dulu

1. Halaman memerlukan izin `Tulis` dan `Lulus`. Ali ada `Tulis`. "Ada izin yang sepadan?" Ya. Patutkah dia masuk?
2. Adakah set kosong sebahagian daripada `{Baca, Tulis}`?
3. Set sudah ada pekerja `id` 1 bernama "Ali". Anda `insert` pekerja `id` 1 bernama "Ali Ahmad". Nama mana yang tinggal?

<details>
<summary>💡 Petunjuk</summary>

1. Tidak. [Bab 3](#bab-3-mana-mana-atau-semua-).
2. Ya, dan itu boleh membuka pintu yang salah. [Bab 3](#set-kosong-lulus-setiap-ujian-semua).
3. "Ali". [Bab 1](#insert-mengekalkan-yang-lama).
</details>

## 🗺️ Visual: Dua Bulatan

```text
        daftar                naik
     ┌───────────────┬─────────────┬───────────────┐
     │               │             │               │
     │     Mei       │  Ali  Siti  │     Zul       │
     │               │             │               │
     └───────────────┴─────────────┴───────────────┘
      daftar − naik    daftar ∩ naik   naik − daftar
      belum naik       naik            tidak didaftarkan!

      daftar ∪ naik         = semua petak
      daftar △ naik         = petak kiri dan kanan
```

Setiap soalan tentang dua senarai ialah soalan tentang **petak mana**. Dan `daftar − naik` bukan `naik − daftar`.

## 🧾 Analogi: Cop di Tangan

Di pintu konsert, petugas mengecop tangan anda. Keluar dan masuk sepuluh kali, copnya tetap satu. Petugas tidak perlu tahu berapa kali anda masuk, hanya sama ada cop itu ada.

---

## Peta Pembelajaran

```text
Bab 1  → Masuk, keluar, dan bool yang selalu diabaikan
Bab 2  → Operasi set: gabung, sepunya, beza
Bab 3  → Mana-mana, atau semua?
Bab 4  → "Sudah pernah nampak?"
Bab 5  → Lebih daripada dua set
Bab 6  → Bila set berbaloi
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Izin Pengguna
```

---

# BAB 1: Masuk dan Keluar 🚪

```rust
use std::collections::HashSet;

fn main() {
    let mut tag: HashSet<String> = HashSet::new();

    println!("{}", tag.insert("rust".to_string())); // baru
    println!("{}", tag.insert("web".to_string()));
    println!("{}", tag.insert("rust".to_string())); // sudah ada

    println!("{} {}", tag.len(), tag.contains("web")); // dicari dengan &str
    println!("{} {}", tag.remove("web"), tag.remove("web"));

    // Set tiada susunan. Untuk mencetak: keluarkan, dan susun.
    tag.extend(["api".to_string(), "sql".to_string()]);
    let mut senarai: Vec<&String> = tag.iter().collect();
    senarai.sort();
    println!("{senarai:?}");
}
```

```text
true
true
false
2 true
true false
["api", "rust", "sql"]
```

`insert` dan `remove` memulangkan `bool`: **adakah sesuatu berubah?** Jika pendua ialah kesilapan, itulah tempat untuk menangkapnya.

Daripada data yang sudah ada: `let s: HashSet<_> = senarai.into_iter().collect();`.

## insert Mengekalkan yang Lama

Jika "sama" bermaksud `id` yang sama, dua item yang sama boleh berbeza isinya:

```rust
use std::collections::HashSet;
use std::hash::{Hash, Hasher};

#[derive(Debug)]
struct Pekerja {
    id: u32,
    nama: &'static str,
}

// Dua pekerja sama jika id mereka sama. Nama tidak dikira.
impl PartialEq for Pekerja {
    fn eq(&self, lain: &Self) -> bool {
        self.id == lain.id
    }
}
impl Eq for Pekerja {}
impl Hash for Pekerja {
    fn hash<H: Hasher>(&self, h: &mut H) {
        self.id.hash(h);
    }
}

fn main() {
    let mut staf = HashSet::from([Pekerja { id: 1, nama: "Ali" }]);

    let baru = staf.insert(Pekerja { id: 1, nama: "Ali Ahmad" });
    println!("{baru} {:?}", staf.iter().map(|p| p.nama).collect::<Vec<_>>());

    let lama = staf.replace(Pekerja { id: 1, nama: "Ali Ahmad" });
    println!("{lama:?} {:?}", staf.iter().map(|p| p.nama).collect::<Vec<_>>());
}
```

```text
false ["Ali"]
Some(Pekerja { id: 1, nama: "Ali" }) ["Ali Ahmad"]
```

`insert` membuang item yang **baru**. `replace` menggantikan yang lama. (`HashMap::insert` pula menggantikan nilainya.) Jika anda mendapati diri anda menulis `Hash` sendiri supaya boleh mencari ikut `id`, `HashMap<u32, Pekerja>` hampir selalu lebih
mudah. Peraturan menulis `Hash` sendiri: [Derive](derive_guide.md#custom-hash--bila-nak-hash-sebahagian-field).

---

# BAB 2: Operasi Set 🔵

```rust
use std::collections::HashSet;

fn tersusun(set: &HashSet<&str>) -> Vec<String> {
    let mut v: Vec<String> = set.iter().map(|s| s.to_string()).collect();
    v.sort();
    v
}

fn main() {
    let ali = HashSet::from(["Sejarah", "Fizik", "Seni"]);
    let siti = HashSet::from(["Fizik", "Seni", "Biologi"]);

    println!("salah seorang  {:?}", tersusun(&(&ali | &siti))); // union
    println!("kedua-duanya   {:?}", tersusun(&(&ali & &siti))); // intersection
    println!("Ali sahaja     {:?}", tersusun(&(&ali - &siti))); // difference
    println!("Siti sahaja    {:?}", tersusun(&(&siti - &ali)));
    println!("seorang sahaja {:?}", tersusun(&(&ali ^ &siti))); // symmetric_difference
}
```

```text
salah seorang  ["Biologi", "Fizik", "Sejarah", "Seni"]
kedua-duanya   ["Fizik", "Seni"]
Ali sahaja     ["Sejarah"]
Siti sahaja    ["Biologi"]
seorang sahaja ["Biologi", "Sejarah"]
```

Setiap operasi ada dua bentuk:

| Bentuk | Memberi | Bila |
|---|---|---|
| `&a - &b` | `HashSet` **baru**, isinya di-`clone` | anda mahu menyimpan hasilnya |
| `a.difference(&b)` | iterator **rujukan**, tiada salinan | anda hanya mahu melaluinya, mengira, atau menyusun |

Kedua-dua bentuk tidak mengubah `a`. Untuk mengubah `a` sendiri: `a.extend(b)` menambah, `a.retain(|x| b.contains(x))` mengekalkan yang sepunya.

⚠️ `extend` **menambah**; ia tidak pernah membuang. "Kemas kini peranan pengguna kepada senarai ini" dengan `extend` bermaksud peranan lama kekal selama-lamanya. Untuk menggantikan, tetapkan set yang baru.

---

# BAB 3: Mana-mana, atau Semua? 🚦

Halaman itu memerlukan `tulis` **dan** `lulus`. Dua ujian yang nampak serupa:

```rust
use std::collections::HashSet;

fn main() {
    let perlu = HashSet::from(["tulis", "lulus"]);
    let ali = HashSet::from(["baca", "tulis"]);

    println!("ada mana-mana? {}", !perlu.is_disjoint(&ali));
    println!("ada semua?     {}", perlu.is_subset(&ali));
    println!("terbalik:      {}", ali.is_subset(&perlu));
    println!("yang kurang:   {:?}", perlu.difference(&ali).collect::<Vec<_>>());
}
```

```text
ada mana-mana? true
ada semua?     false
terbalik:      false
yang kurang:   ["lulus"]
```

| Soalan | Kod |
|---|---|
| ada **mana-mana**? | `!perlu.is_disjoint(&ada)` |
| ada **semua**? | `perlu.is_subset(&ada)` |
| apa yang **kurang**? | `perlu.difference(&ada)` |
| betul-betul **sama**? | `perlu == ada` (susunan tidak dikira) |

Untuk izin, soalannya hampir selalu **semua**. "Mana-mana" membenarkan Ali menerbitkan berita dengan separuh kelayakan. Baca kuat-kuat: "yang **diperlukan** ialah *subset* daripada yang **ada**." Terbalikkan kepada `ada.is_subset(&perlu)`, dan dua perkara buruk berlaku: pengguna dengan izin
**tambahan** ditolak, dan tetamu **tanpa apa-apa izin** dibenarkan masuk.

## Set Kosong Lulus Setiap Ujian "Semua"

```rust
use std::collections::{HashMap, HashSet};

fn main() {
    let halaman = HashMap::from([("terbit", HashSet::from(["tulis", "lulus"]))]);
    let tetamu: HashSet<&str> = HashSet::new();

    // "terbti": tersalah eja, jadi tiada dalam peta
    let perlu = halaman.get("terbti").cloned().unwrap_or_default();
    println!("{} {}", perlu.len(), perlu.is_subset(&tetamu));
}
```

```text
0 true
```

Adakah tetamu mempunyai **semua** daripada sifar izin? Ya. Matematiknya betul, dan pintunya terbuka. Bug itu bukan dalam `is_subset`, tetapi dalam `unwrap_or_default()`: ia menukar "halaman tidak dikenali" menjadi "halaman yang tidak memerlukan apa-apa".
[Tiada bukan sifar](hashmap.md#bab-2-cari-), dan tiada juga bukan set kosong.

---

# BAB 4: "Sudah Pernah Nampak?" 👀

`insert` menyemak dan merekod dalam satu langkah. Mencari pendua:

```rust
use std::collections::HashSet;

fn main() {
    let resit = [1001, 1002, 1001, 1003, 1002, 1001];

    let mut nampak = HashSet::new();
    let mut berulang = HashSet::new();
    for no in resit {
        if !nampak.insert(no) {
            berulang.insert(no); // set juga, jadi 1001 dilaporkan sekali
        }
    }

    let mut berulang: Vec<_> = berulang.into_iter().collect();
    berulang.sort();
    println!("{berulang:?}");
}
```

```text
[1001, 1002]
```

Bentuk yang sama menghentikan gelung yang tiada penghujung. Halaman A menghala ke B, B ke C, dan seseorang menghalakan C ke A:

```rust
use std::collections::{HashMap, HashSet};

fn ikut(hala: &HashMap<&str, &str>, mula: &str) -> Result<String, String> {
    let mut nampak = HashSet::new();
    let mut kini = mula;
    while let Some(seterusnya) = hala.get(kini) {
        if !nampak.insert(kini) {
            return Err(format!("berpusing di {kini}"));
        }
        kini = seterusnya;
    }
    Ok(kini.to_string())
}

fn main() {
    let hala = HashMap::from([("/lama", "/baru"), ("/a", "/b"), ("/b", "/c"), ("/c", "/a")]);
    println!("{:?}", ikut(&hala, "/lama"));
    println!("{:?}", ikut(&hala, "/a"));
}
```

```text
Ok("/baru")
Err("berpusing di /a")
```

Di mana-mana sahaja data menunjuk kepada data lain (pautan, kategori induk, kebergantungan), seseorang akan membuat bulatan. Set ini ialah breknya.

Membuang pendua daripada `Vec` tanpa mengubah susunannya ialah satu baris, dan juga bergantung pada `bool` ini: [Teknik Array](array_techniques.md).

---

# BAB 5: Lebih daripada Dua Set 🧮

Subjek yang diambil oleh **semua** murid. Percubaan pertama yang biasa ialah mula dengan set kosong:

```rust
use std::collections::HashSet;

fn main() {
    let murid = [
        HashSet::from(["Fizik", "Seni", "Sejarah"]),
        HashSet::from(["Fizik", "Seni"]),
        HashSet::from(["Biologi", "Fizik"]),
    ];

    // ❌ kosong ∩ apa-apa = kosong
    let mut salah: HashSet<&str> = HashSet::new();
    for m in &murid {
        salah = &salah & m;
    }
    println!("{salah:?}");

    // ✅ mula dengan yang pertama
    let sepunya = murid.iter().cloned().reduce(|a, b| &a & &b);
    println!("{sepunya:?}");

    // Untuk union, mula dengan kosong memang betul
    let semua: HashSet<&str> = murid.iter().flatten().copied().collect();
    println!("{}", semua.len());
}
```

```text
{}
Some({"Fizik"})
4
```

`reduce` memberi `Option` kerana mungkin tiada murid langsung. "Subjek yang diambil oleh semua daripada sifar murid" tiada jawapan yang jelas, dan **anda** yang perlu memutuskannya.

Satu perangkap lagi: set yang **tiada** tidak mengambil bahagian. Jika kehadiran disimpan sebagai `HashMap<Kelas, HashSet<Nama>>`, dan sebuah kelas hanya wujud selepas orang pertama hadir, kelas yang kosong tidak pernah dikira. "Hadir semua kelas" pun menjadi terlalu murah
hati. Simpan senarai kelas secara berasingan.

---

# BAB 6: Bila Set Berbaloi ⚖️

Dua senarai `n` nombor, separuhnya sama. Berapa yang ada dalam `a` tetapi tiada dalam `b`? Masa ini **termasuk membina set** daripada `b`, `--release`, satu PC, terbaik daripada tujuh:

| `n` | `b.contains(x)` pada `Vec` | bina `HashSet`, kemudian cari |
|---|---|---|
| 10 | 0.03 µs | 0.39 µs |
| 100 | 1.9 µs | 3.7 µs |
| 1,000 | 180 µs | 33 µs |
| 20,000 | 69 ms | 0.75 ms |

Untuk 10 item, `Vec` menang. Untuk 20,000, set lebih kurang 90 kali lebih laju, dan jurangnya terus membesar. Tetapi kelajuan bukan sebab utama. Gunakan set apabila **soalannya** tentang keahlian: `perlu.is_subset(&ada)` menyatakan niat anda, walaupun untuk tiga item.

Tukar kepada `BTreeSet` jika hasilnya perlu tersusun, atau anda mahu julat dan yang terkecil. Semua operasi set dalam Bab 2 dan 3 ada padanya juga: [Collections](collection.md#bab-5-set-ada-atau-tiada-).

## Dari PHP

PHP tiada jenis set. Array memainkan peranan itu, dan membandingkan dengan caranya sendiri:

| PHP 8 | Rust | Beza |
|---|---|---|
| `in_array($x, $a)` | `set.contains(&x)` | `in_array("1e1", ["10"])` ialah `true`; Rust hanya menerima yang sama. (`in_array(…, true)` juga begitu.) |
| `array_diff($a, $b)` | `a.difference(&b)` | PHP mengekalkan pendua dan kunci, dan membandingkan sebagai teks |
| `array_intersect($a, $b)` | `a.intersection(&b)` | seperti `array_diff`: pendua dan kunci kekal, dibandingkan sebagai teks |
| `array_unique($a)` | [`retain` + `insert`](array_techniques.md) | |
| `$set[$x] = true; isset($set[$x])` | `insert`, `contains` | cara PHP yang paling hampir dengan set |

---

# 🔬 Di Bawah Tabir

1. **`HashSet<T>` ialah `HashMap<T, ()>`.** `()` tidak mengambil ruang, jadi yang disimpan hanya kunci. Semua tentang hash, susunan rawak, `with_capacity` dan hasher dalam [HashMap](hashmap.md) terpakai di sini.
2. **`a.union(&b)` belum mengira apa-apa.** Ia iterator, dan kerjanya berlaku semasa anda melaluinya.
3. **`intersection` melalui set yang lebih kecil**, tidak kira yang mana anda tulis dahulu. `difference` tidak boleh: ia mesti melalui seluruh set di sebelah kiri.
4. **Item tidak boleh diubah di dalam set**, sebab yang sama seperti kunci `HashMap`: tempatnya bergantung pada hash. `remove`, ubah, `insert`.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Jenis tanpa `Hash` atau `Eq` sudah ada dalam [Collections](collection.md#-dari-salah-ke-betul-5-ralat).

## Ralat 1: mengumpul rujukan

```rust,compile_fail,E0277
use std::collections::HashSet;

fn main() {
    let a = HashSet::from([1, 2, 3]);
    let b = HashSet::from([3, 4]);
    let semua: HashSet<i32> = a.union(&b).collect();
    println!("{}", semua.len());
}
```

```text
error[E0277]: a value of type `HashSet<i32>` cannot be built from an iterator over elements of type `&{integer}`
   6 |     let semua: HashSet<i32> = a.union(&b).collect();
     |                                           ^^^^^^^ value of type `HashSet<i32>` cannot be built from `std::iter::Iterator<Item=&{integer}>`
```

**Kenapa:** `union` meminjam item daripada `a` dan `b`. **Betulkan:** `a.union(&b).copied().collect()` (`cloned()` untuk `String`), atau `&a | &b`.

## Ralat 2: `a & b` tanpa `&`

```rust,compile_fail,E0369
use std::collections::HashSet;

fn main() {
    let a = HashSet::from([1, 2, 3]);
    let b = HashSet::from([3, 4]);
    let sama = a & b;
    println!("{}", sama.len());
}
```

```text
error[E0369]: no implementation for `HashSet<{integer}> & HashSet<{integer}>`
  6 |     let sama = a & b;
    |                - ^ - HashSet<{integer}>
    |                |
    |                HashSet<{integer}>
```

**Kenapa:** operator set hanya wujud untuk **rujukan**. **Betulkan:** `&a & &b`. Jarak itu penting: `&a && b` ialah "dan" logik, bukan persilangan.

## Ralat 3: `String` lawan `&str`

```rust,compile_fail,E0308
use std::collections::HashSet;

fn main() {
    let daftar: HashSet<String> = HashSet::from(["Ali".to_string()]);
    let hadir: HashSet<&str> = HashSet::from(["Ali"]);
    println!("{}", daftar.difference(&hadir).count());
}
```

```text
error[E0308]: mismatched types
  6 |     println!("{}", daftar.difference(&hadir).count());
    |                           ---------- ^^^^^^ expected `&HashSet<String>`, found `&HashSet<&str>`
```

**Kenapa:** kedua-dua set mesti mengandungi jenis yang **sama**. **Betulkan:** jadikan `daftar` satu set pinjaman: `let daftar: HashSet<&str> = daftar.iter().map(String::as_str).collect();`.

## Ralat 4: `contains(&String)` pada `HashSet<&str>`

```rust,compile_fail,E0277
use std::collections::HashSet;

fn main() {
    let tag = HashSet::from(["rust", "web"]);
    let cari = String::from("rust");
    println!("{}", tag.contains(&cari));
}
```

```text
error[E0277]: the trait bound `&str: Borrow<String>` is not satisfied
  6 |     println!("{}", tag.contains(&cari));
    |                        -------- ^^^^^ the trait `Borrow<String>` is not implemented for `&str`
```

**Kenapa:** `HashSet<String>` boleh dicari dengan `&str`, tetapi tidak sebaliknya. **Betulkan:** `tag.contains(cari.as_str())`.

## Ralat 5: set di dalam set

```rust,compile_fail,E0277
use std::collections::HashSet;

fn main() {
    let mut pasukan = HashSet::new();
    pasukan.insert(HashSet::from(["Ali", "Siti"]));
    println!("{}", pasukan.len());
}
```

```text
error[E0277]: the trait bound `HashSet<&str>: Hash` is not satisfied
   5 |     pasukan.insert(HashSet::from(["Ali", "Siti"]));
     |             ^^^^^^ ------------------------------ `HashSet<&str>` doesn't satisfy the trait bound
     |             |
     |             the trait `Hash` is not implemented for `HashSet<&str>`
```

**Kenapa:** `HashSet` tidak melaksanakan `Hash`. **Betulkan:** `BTreeSet` di dalam: `pasukan.insert(BTreeSet::from(["Ali", "Siti"]))`. Isinya tersusun, jadi dua pasukan yang sama mendapat hash yang sama.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`set[0]`? | `E0608`. Set tiada kedudukan. Mahu item pertama yang bermakna? `BTreeSet` dan `first()`. |
| …`set.sort()`? | `E0599`. Keluarkan ke `Vec`, atau guna `BTreeSet`. |
| …`set.iter_mut()`? | `E0599`. Item tidak boleh diubah di tempatnya. |
| …saya perlu tahu **berapa kali**? | Itu `HashMap<T, u32>` dan [`entry`](hashmap.md#bab-5-entry-api--pattern-paling-power-). |
| …`"Ali"` dan `"ali "`? | Dua orang. Bakukan sebelum memasukkan: [HashMap](hashmap.md#satu-pintu-untuk-kunci-teks). |
| …saya mahu mengeluarkan sebahagian item dan menggunakannya? | `extract_if` (Rust 1.88+). `retain` hanya membuangnya. |

---

# 🏗️ Makmal: Izin Pengguna

Sebuah laman berita. Pengguna mempunyai **peranan**, peranan memberi **izin**, dan halaman memerlukan izin. Kod ini compile tanpa amaran. Ali boleh menerbitkan berita tanpa kelulusan, dan Mei masih boleh memadam selepas jawatannya ditarik.

## Kod Permulaan

`cargo new izin`, kemudian ganti `src/main.rs`:

```rust
use std::collections::{HashMap, HashSet};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
enum Izin {
    Baca,
    Tulis,
    Padam,
    Lulus,
}
use Izin::*;

type Perubahan = (Vec<&'static str>, Vec<&'static str>);

struct Sistem {
    peranan: HashMap<&'static str, HashSet<Izin>>, // peranan → izin yang diberinya
    halaman: HashMap<&'static str, HashSet<Izin>>, // halaman → izin yang diperlukannya
    pengguna: HashMap<String, HashSet<&'static str>>, // nama → peranan
}

/// Set tiada susunan. Untuk dicetak dan dibandingkan, susun dahulu.
fn tersusun<T: Ord>(item: impl Iterator<Item = T>) -> Vec<T> {
    let mut v: Vec<T> = item.collect();
    v.sort();
    v
}

impl Sistem {
    fn contoh() -> Sistem {
        Sistem {
            peranan: HashMap::from([
                ("penulis", HashSet::from([Baca, Tulis])),
                ("penyemak", HashSet::from([Baca, Lulus])),
                ("admin", HashSet::from([Baca, Tulis, Padam, Lulus])),
            ]),
            halaman: HashMap::from([
                ("utama", HashSet::new()), // untuk semua orang
                ("draf", HashSet::from([Baca, Tulis])),
                ("terbit", HashSet::from([Tulis, Lulus])),
                ("buang", HashSet::from([Padam])),
            ]),
            pengguna: HashMap::from([
                ("Ali".to_string(), HashSet::from(["penulis"])),
                ("Siti".to_string(), HashSet::from(["penulis", "penyemak"])),
                ("Mei".to_string(), HashSet::from(["admin"])),
            ]),
        }
    }

    /// Semua izin pengguna, daripada semua peranannya.
    fn izin(&self, nama: &str) -> HashSet<Izin> {
        let mut hasil = HashSet::new();
        if let Some(senarai) = self.pengguna.get(nama) {
            for p in senarai {
                if let Some(izin) = self.peranan.get(p) {
                    hasil = &hasil ^ izin;
                }
            }
        }
        hasil
    }

    /// Bolehkah pengguna membuka halaman ini?
    fn boleh(&self, nama: &str, halaman: &str) -> bool {
        let perlu = self.halaman.get(halaman).cloned().unwrap_or_default();
        !perlu.is_disjoint(&self.izin(nama))
    }

    /// Izin yang masih kurang, tersusun. None: halaman itu tidak wujud.
    fn kurang(&self, nama: &str, halaman: &str) -> Option<Vec<Izin>> {
        let perlu = self.halaman.get(halaman)?;
        Some(tersusun(self.izin(nama).difference(perlu).copied()))
    }

    /// GANTIKAN peranan pengguna. Pulangkan (ditambah, ditarik), atau None: pengguna itu tidak wujud.
    fn tukar(&mut self, nama: &str, baru: &[&'static str]) -> Option<Perubahan> {
        let baru: HashSet<&'static str> = baru.iter().copied().collect();
        let sekarang = self.pengguna.get_mut(nama)?;
        let lama = sekarang.clone();
        sekarang.extend(&baru);
        Some((tersusun(baru.difference(&lama).copied()), tersusun(lama.difference(&baru).copied())))
    }

    /// Izin yang ada pada SETIAP peranan dalam senarai.
    fn sepunya(&self, peranan: &[&str]) -> HashSet<Izin> {
        let mut hasil = HashSet::new();
        for p in peranan {
            if let Some(izin) = self.peranan.get(p) {
                hasil = &hasil & izin;
            }
        }
        hasil
    }
}

fn main() {
    let mut s = Sistem::contoh();
    println!("izin Siti: {:?}", tersusun(s.izin("Siti").into_iter()));
    for (nama, halaman) in [("Ali", "draf"), ("Ali", "terbit"), ("Siti", "terbit"), ("Mei", "rahsia")] {
        println!("{nama} → {halaman}: {}", s.boleh(nama, halaman));
    }
    println!("Ali kurang: {:?}", s.kurang("Ali", "terbit"));
    println!("sepunya: {:?}", s.sepunya(&["penulis", "penyemak"]));
    println!("tukar Mei: {:?}", s.tukar("Mei", &["penulis"]));
    println!("Mei → buang: {}", s.boleh("Mei", "buang"));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn satu_peranan() {
        let s = Sistem::contoh();
        assert_eq!(s.izin("Ali"), HashSet::from([Baca, Tulis]));
        assert!(s.boleh("Ali", "draf"));
    }

    #[test]
    fn halaman_tidak_dikenali_ditolak() {
        assert!(!Sistem::contoh().boleh("Mei", "rahsia"));
        assert_eq!(Sistem::contoh().kurang("Mei", "rahsia"), None);
    }

    #[test]
    fn pengguna_tidak_dikenali_ditolak() {
        let mut s = Sistem::contoh();
        assert!(!s.boleh("Zara", "draf"));
        assert_eq!(s.tukar("mei", &["penulis"]), None); // bukan "Mei"
        assert_eq!(s.pengguna.len(), 3);
    }

    #[test]
    fn peranan_bertindih_digabung() {
        assert_eq!(Sistem::contoh().izin("Siti"), HashSet::from([Baca, Tulis, Lulus]));
    }

    #[test]
    fn semua_izin_diperlukan() {
        let s = Sistem::contoh();
        assert!(!s.boleh("Ali", "terbit")); // ada Tulis, tiada Lulus
        assert!(s.boleh("Siti", "terbit"));
        assert!(s.boleh("Zara", "utama")); // tidak memerlukan apa-apa
    }

    #[test]
    fn apa_yang_kurang() {
        let s = Sistem::contoh();
        assert_eq!(s.kurang("Ali", "terbit"), Some(vec![Lulus]));
        assert_eq!(s.kurang("Mei", "terbit"), Some(vec![]));
    }

    #[test]
    fn turun_pangkat() {
        let mut s = Sistem::contoh();
        assert_eq!(s.tukar("Mei", &["penulis"]), Some((vec!["penulis"], vec!["admin"])));
        assert_eq!(s.pengguna["Mei"], HashSet::from(["penulis"]));
    }

    #[test]
    fn izin_sepunya() {
        let s = Sistem::contoh();
        assert_eq!(s.sepunya(&["penulis", "penyemak"]), HashSet::from([Baca]));
        assert_eq!(s.sepunya(&["penulis", "penyemak", "tiada"]), HashSet::new());
        assert_eq!(s.sepunya(&[]), HashSet::new());
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal.

## Tugasan

1. **`izin`**: Siti penulis dan penyemak. Kedua-duanya memberi `Baca`, tetapi Siti tidak boleh `Baca`. Kenapa?
2. **`boleh`**: pengguna mesti ada **semua** izin yang diperlukan. `utama` tidak memerlukan apa-apa, jadi sesiapa boleh membukanya. Halaman yang **tidak dikenali** mesti ditolak.
3. **`kurang`**: apa yang belum ada pada pengguna, bukan apa yang berlebihan.
4. **`tukar`**: peranan lama mesti hilang. Laporannya sudah betul; yang disimpan tidak. Nama yang tidak dikenali mesti kekal `None`, dan tidak menambah pengguna baru.
5. **`sepunya`**: izin yang ada pada setiap peranan. Peranan yang tidak dikenali tidak memberi apa-apa izin, jadi hasilnya kosong. Untuk senarai kosong, kita memilih: kosong.

**Output yang dijangka:**

```text
izin Siti: [Baca, Tulis, Lulus]
Ali → draf: true
Ali → terbit: false
Siti → terbit: true
Mei → rahsia: false
Ali kurang: Some([Lulus])
sepunya: {Baca}
tukar Mei: Some((["penulis"], ["admin"]))
Mei → buang: false
```

<details>
<summary>💡 Petunjuk 1 — izin</summary>

`^` ialah "salah satu sahaja, bukan kedua-duanya". Anda mahu menambah.
</details>

<details>
<summary>💡 Petunjuk 2 — boleh</summary>

`perlu.is_subset(…)`. Kemudian jalankan ujian sekali lagi: `halaman_tidak_dikenali_ditolak`, yang tadi lulus, mungkin kini gagal. Lihat apa yang `unwrap_or_default()` berikan.
</details>

<details>
<summary>💡 Petunjuk 3 — kurang</summary>

`a.difference(&b)`: ada dalam `a`, tiada dalam `b`. Siapa `a`?
</details>

<details>
<summary>💡 Petunjuk 4 — tukar</summary>

`extend` tidak pernah membuang. `std::mem::replace(tempat, baru)` meletakkan yang baru dan memulangkan yang lama.
</details>

<details>
<summary>💡 Petunjuk 5 — sepunya</summary>

Kosong ∩ apa-apa = kosong. Mula dengan `None`, dan jadikan set yang pertama sebagai permulaan.
</details>

<details>
<summary>✅ Penyelesaian</summary>

`contoh`, `tersusun` dan `main` tidak berubah.

```rust,ignore
// dalam impl Sistem:
    /// Semua izin pengguna, daripada semua peranannya.
    fn izin(&self, nama: &str) -> HashSet<Izin> {
        let mut hasil = HashSet::new();
        if let Some(senarai) = self.pengguna.get(nama) {
            for p in senarai {
                if let Some(izin) = self.peranan.get(p) {
                    hasil.extend(izin);
                }
            }
        }
        hasil
    }

    /// Bolehkah pengguna membuka halaman ini?
    fn boleh(&self, nama: &str, halaman: &str) -> bool {
        match self.halaman.get(halaman) {
            Some(perlu) => perlu.is_subset(&self.izin(nama)),
            None => false, // tidak dikenali: tolak
        }
    }

    /// Izin yang masih kurang, tersusun. None: halaman itu tidak wujud.
    fn kurang(&self, nama: &str, halaman: &str) -> Option<Vec<Izin>> {
        let perlu = self.halaman.get(halaman)?;
        Some(tersusun(perlu.difference(&self.izin(nama)).copied()))
    }

    /// GANTIKAN peranan pengguna. Pulangkan (ditambah, ditarik), atau None: pengguna itu tidak wujud.
    fn tukar(&mut self, nama: &str, baru: &[&'static str]) -> Option<Perubahan> {
        let baru: HashSet<&'static str> = baru.iter().copied().collect();
        let sekarang = self.pengguna.get_mut(nama)?;
        let lama = std::mem::replace(sekarang, baru.clone());
        Some((tersusun(baru.difference(&lama).copied()), tersusun(lama.difference(&baru).copied())))
    }

    /// Izin yang ada pada SETIAP peranan dalam senarai.
    fn sepunya(&self, peranan: &[&str]) -> HashSet<Izin> {
        let mut hasil: Option<HashSet<Izin>> = None;
        for p in peranan {
            let izin = self.peranan.get(p).cloned().unwrap_or_default();
            hasil = Some(match hasil {
                None => izin, // yang pertama: mula di sini, bukan dengan set kosong
                Some(h) => &h & &izin,
            });
        }
        hasil.unwrap_or_default()
    }
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **Ujian yang lulus secara kebetulan.** Kod asal menolak halaman yang tidak dikenali, tetapi bukan kerana ia menyemaknya: "mana-mana daripada sifar" ialah `false`. Betulkan kepada "semua", dan "semua daripada sifar" ialah `true`. Pintu yang tertutup terbuka kepada
  semua orang, dan hanya ujian itu yang memberitahu anda.
- **`match` dengan `None => false`** menjadikan penolakan satu keputusan, bukan satu kebetulan. Untuk kawalan akses, yang tidak dikenali mesti ditolak.
- **Laporan `tukar` berbohong.** Kod asal melaporkan `ditarik: ["admin"]` sedangkan Mei masih admin. `mem::replace` mengambil "yang lama" daripada perubahan itu sendiri, jadi laporan dan data tidak boleh berbeza.
- **`tukar("mei", …)` memberi `None`.** Dengan `HashMap::insert`, ia akan mencipta pengguna baru bernama "mei" dan kelihatan berjaya, sementara Mei yang sebenar kekal admin.
- **Di mana set kosong selamat?** `izin` dan `sepunya` memberi set kosong untuk nama atau peranan yang tidak dikenali, dan itu betul: "**ada** sifar izin" menutup pintu. Yang berbahaya ialah set kosong di sebelah **perlu**: "**memerlukan** sifar izin" membukanya.
- `Izin` ialah `enum`, jadi izin tidak boleh tersalah eja. Peranan dan halaman masih teks: Cabaran 1.
</details>

## 🏆 Cabaran

1. Jadikan peranan satu `enum Peranan`. Ujian mana yang tidak lagi boleh ditulis, dan kenapa itu berita baik?
2. Tambah "larangan" bagi setiap pengguna: izin yang ditarik balik walaupun peranannya memberinya. Operasi set yang mana, dan pada langkah yang mana?
3. Tulis `siapa_boleh(&self, halaman) -> Vec<String>`, tersusun. Apa jawapannya untuk halaman yang tidak dikenali?
4. Cari peranan yang **berlebihan**: semua izinnya sudah diberi oleh satu peranan lain. Apa yang berlaku jika dua peranan memberi izin yang sama?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Peta `peranan` dalam `Sistem` hilang, dan `match` mengambil tempatnya:

```rust,ignore
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
enum Peranan {
    Penulis,
    Penyemak,
    Admin,
}

impl Peranan {
    fn izin(self) -> HashSet<Izin> {
        match self {
            Peranan::Penulis => HashSet::from([Baca, Tulis]),
            Peranan::Penyemak => HashSet::from([Baca, Lulus]),
            Peranan::Admin => HashSet::from([Baca, Tulis, Padam, Lulus]),
        }
    }
}
```

`pengguna` menjadi `HashMap<String, HashSet<Peranan>>`, `tukar` dan `sepunya` menerima `&[Peranan]`, `Perubahan` menjadi `(Vec<Peranan>, Vec<Peranan>)`, dan `sepunya` memanggil `p.izin()`. `Sistem::izin` pula tidak lagi perlu bertanya sama ada peranan itu wujud:

```rust,ignore
    fn izin(&self, nama: &str) -> HashSet<Izin> {
        let mut hasil = HashSet::new();
        if let Some(senarai) = self.pengguna.get(nama) {
            for p in senarai {
                hasil.extend(p.izin());
            }
        }
        hasil
    }
```

Baris dengan peranan `"tiada"` dalam `izin_sepunya` tidak lagi boleh ditulis. Itu berita baik: keadaan yang diujinya tidak boleh wujud, jadi compiler menguji setiap pemanggil, bukan satu contoh sahaja. Peranan baru yang terlupa diberi izin juga tidak compile, kerana `match` itu tidak lengkap.

Ujian untuk nama dan halaman yang tidak dikenali **kekal**, kerana kedua-duanya masih teks dari luar. Peranan yang dibaca daripada database pun teks, dan ditukar kepada `Peranan` di satu tempat, yang memberi `Err` untuk nama yang tidak dikenali.

</details>

<details><summary>Jawapan 2</summary>

Beza (*difference*), pada langkah **terakhir** `izin`, selepas semua peranan digabungkan. Dengan medan baru `larangan: HashMap<String, HashSet<Izin>>`:

```rust,ignore
    /// Semua izin pengguna, daripada semua peranannya, tolak larangannya.
    fn izin(&self, nama: &str) -> HashSet<Izin> {
        let mut hasil = HashSet::new();
        if let Some(senarai) = self.pengguna.get(nama) {
            for p in senarai {
                if let Some(izin) = self.peranan.get(p) {
                    hasil.extend(izin);
                }
            }
        }
        match self.larangan.get(nama) {
            Some(larangan) => &hasil - larangan,
            None => hasil,
        }
    }
```

```rust,ignore
    #[test]
    fn larangan_mengatasi_semua_peranan() {
        let mut s = Sistem::contoh();
        s.larangan.insert("Siti".to_string(), HashSet::from([Baca]));
        assert_eq!(s.izin("Siti"), HashSet::from([Tulis, Lulus]));
        assert_eq!(s.kurang("Siti", "draf"), Some(vec![Baca]));
        assert!(!s.boleh("Siti", "draf"));
    }
```

Siti mendapat `Baca` daripada **dua** peranan. Jika larangan ditolak terlalu awal, peranan yang digabungkan selepasnya memberikannya semula. `boleh` dan `kurang` tidak perlu diubah, kerana kedua-duanya bertanya kepada `izin`.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
    /// Pengguna berdaftar yang boleh membuka halaman ini, tersusun.
    fn siapa_boleh(&self, halaman: &str) -> Vec<String> {
        tersusun(self.pengguna.keys().filter(|nama| self.boleh(nama, halaman)).cloned())
    }
```

```rust,ignore
    #[test]
    fn senarai_yang_boleh() {
        let s = Sistem::contoh();
        assert_eq!(s.siapa_boleh("terbit"), ["Mei", "Siti"]);
        assert_eq!(s.siapa_boleh("utama"), ["Ali", "Mei", "Siti"]);
        assert!(s.siapa_boleh("rahsia").is_empty());
    }
```

Untuk halaman yang tidak dikenali: tiada sesiapa. Itu datang terus daripada `boleh`, jadi kedua-dua fungsi tidak boleh bercanggah. Ia juga selamat: senarai kosong tidak membuka apa-apa.

Kelemahannya, "halaman tidak wujud" dan "tiada siapa ada izin" kelihatan sama. Jika senarai ini dipaparkan kepada pentadbir, pulangkan `Option<Vec<String>>` seperti `kurang`, supaya nama halaman yang salah eja disedari. Ingat juga bahawa `utama` terbuka kepada pelawat yang tiada dalam `pengguna`, dan mereka tidak disenaraikan.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
    /// (peranan, peranan lain yang sudah memberi semua izinnya)
    fn berlebihan(&self) -> Vec<(&'static str, &'static str)> {
        let mut hasil = Vec::new();
        for (a, izin_a) in &self.peranan {
            for (b, izin_b) in &self.peranan {
                // Izin yang sama: kekalkan nama yang pertama mengikut abjad
                if izin_a.is_subset(izin_b) && (izin_a != izin_b || b < a) {
                    hasil.push((*a, *b));
                }
            }
        }
        tersusun(hasil.into_iter())
    }
```

```rust,ignore
    #[test]
    fn peranan_kembar_kekal_satu() {
        let mut s = Sistem::contoh();
        assert_eq!(s.berlebihan(), [("penulis", "admin"), ("penyemak", "admin")]);
        s.peranan = HashMap::from([("editor", HashSet::from([Tulis])), ("penulis", HashSet::from([Tulis]))]);
        assert_eq!(s.berlebihan(), [("penulis", "editor")]);
    }
```

Setiap set ialah subset kepada set yang sama dengannya. Dengan `is_subset` sahaja, dua peranan kembar menuduh satu sama lain, dan jika anda membuang kedua-duanya, izin itu hilang. Pemecah seri memastikan satu kekal. Ia juga menghalang satu peranan daripada dilaporkan meliputi dirinya sendiri.

"Berlebihan" bukan bermaksud "boleh dibuang". `penulis` diliputi oleh `admin`, tetapi memberi `admin` kepada semua penulis ialah lubang keselamatan. Laporan ini berguna untuk seorang pengguna yang memegang **kedua-dua** peranan itu.

</details>

Di laman web sebenar, semakan ini berada di server, pada setiap permintaan: [Web Security](web_security.md#role-based-access-control).

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Akaun perlu disahkan melalui e-mel **dan** telefon. `perlu` ialah set kedua-duanya, `selesai` ialah yang sudah dibuat. Bila akaun itu aktif?

- A) `selesai.is_subset(&perlu)`  B) `!perlu.is_disjoint(&selesai)`  C) `perlu.is_subset(&selesai)`  D) `perlu.len() == selesai.len()`

<details><summary>Jawapan</summary>

**C.** A benar walaupun belum ada apa-apa yang dibuat, kerana set kosong ialah subset. B cukup dengan satu sahaja. D membandingkan bilangan, bukan isi.
</details>

**2. Ramal output.**

```rust
use std::collections::HashSet;

fn main() {
    let mut s = HashSet::from([1, 2, 3]);
    let a = s.insert(3);
    let b = s.remove(&9);
    s.extend([3, 4]);
    let kosong: HashSet<i32> = HashSet::new();
    println!("{a} {b} {} {}", s.len(), kosong.is_subset(&s));
}
```

<details><summary>Jawapan</summary>

`false false 4 true`. 3 sudah ada, 9 tiada, `extend` hanya menambah 4, dan set kosong ialah subset bagi setiap set.
</details>

**3. Cari bug.** `fn anagram(a, b)` membandingkan `HashSet<char>` bagi kedua-dua perkataan dengan `==`. Ia menganggap `"aab"` dan `"abb"` anagram.

<details><summary>Jawapan</summary>

Set membuang bilangan. Kedua-duanya menjadi `{a, b}`. Kira setiap huruf dengan `HashMap<char, u32>`, atau susun huruf kedua-duanya dan bandingkan.
</details>

**4. Betulkan.** Skrip penyelarasan memadam langganan pengguna yang tiada dalam fail import: `import.difference(&pangkalan)`. Ia tidak memadam sesiapa yang sepatutnya.

<details><summary>Jawapan</summary>

Terbalik. Yang ada dalam pangkalan data tetapi tiada dalam import ialah `pangkalan.difference(&import)`. Dan sebelum memadam, semak bahawa import itu tidak kosong: fail yang gagal dimuatkan akan memadam **semua orang**.
</details>

**5. Terangkan.** Kenapa `HashSet` memadai untuk "siapa yang hadir?" tetapi tidak untuk "siapa yang paling kerap hadir?"

<details><summary>Jawapan</summary>

Set hanya ingat ada atau tiada. Kali kedua Ali diimbas, `insert` memulangkan `false` dan tiada apa yang berubah. Untuk kekerapan, anda perlu menyimpan satu nombor bagi setiap orang: `HashMap<Nama, u32>`.
</details>

**6. Senario.** Anda menggabungkan dua senarai pelanggan dengan `&lama & &baru`, dan "sama" bermaksud `id` yang sama. Kadang-kadang hasilnya mengandungi alamat lama, kadang-kadang yang baru. Kenapa?

<details><summary>Jawapan</summary>

`intersection` melalui set yang lebih **kecil**, dan memulangkan item daripadanya. Yang mana satu bergantung pada saiz kedua-dua senarai hari itu. Jika item yang "sama" boleh berbeza isinya, pilih dengan jelas:
`baru.iter().filter(|p| lama.contains(*p))`.
</details>

---

# 📌 Intipati

- Set menjawab **siapa**, bukan **berapa kali**.
- `insert` memulangkan `bool`. Itulah pengesan pendua anda, dan brek untuk gelung.
- Semua: `perlu.is_subset(&ada)`. Mana-mana: `!is_disjoint`. Izin mahukan **semua**.
- Set kosong ialah subset bagi segalanya. Jangan tukar **keperluan** yang tidak dikenali menjadi set kosong.
- `a.difference(&b)` ada arah. Baca kuat-kuat sebelum memadam sesuatu.
- `extend` menambah; ia tidak menggantikan.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [BinaryHeap](binaryheap.md) | **Seterusnya:** sentiasa ambil yang paling penting dahulu |
| [HashMap](hashmap.md) | Kunci dengan nilai, `entry`, hasher |
| [Collections](collection.md) | `BTreeSet`, dan memilih collection |
| [Benchmarking](benchmarking.md) | Mengukur `Vec` lawan `HashSet` pada mesin anda |
| [Web Security](web_security.md) | Peranan dan izin di laman sebenar |

---

# 📋 Rujukan Pantas: HashSet

| Mahu | Tulis | Hasil |
|---|---|---|
| tambah | `s.insert(x)` | `true` jika baru |
| ganti yang sama | `s.replace(x)` | `Option<T>`, yang lama |
| ada? | `s.contains(&x)` | `bool` |
| buang | `s.remove(&x)` | `true` jika tadinya ada |
| buang dan ambil | `s.take(&x)` | `Option<T>` |
| gabung | `&a \| &b`, `a.union(&b)` | set baru, atau iterator |
| sepunya | `&a & &b`, `a.intersection(&b)` | |
| dalam `a` sahaja | `&a - &b`, `a.difference(&b)` | |
| dalam satu sahaja | `&a ^ &b`, `a.symmetric_difference(&b)` | |
| semua ada? | `perlu.is_subset(&ada)` | `bool` |
| mana-mana ada? | `!a.is_disjoint(&b)` | `bool` |
| tambah banyak | `s.extend(lain)` | |
| tapis | `s.retain(\|x\| …)` | |
| tersusun | `let mut v: Vec<_> = s.iter().collect(); v.sort();` | |

---

*Bas itu penuh dengan imbasan Ali. Mei berjalan pulang.* 🦀
