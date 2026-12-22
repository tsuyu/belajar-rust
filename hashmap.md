# 🗺️ HashMap: Kunci Ialah Identiti

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Collections: Peta Besar](collection.md), [Vector](vector.md)
>
> 🎯 **Anda akan boleh:**
> - reka kunci yang betul, supaya benda yang sama tidak disimpan dua kali
> - bezakan "tiada" daripada "sifar" semasa mencari
> - kira, kumpul dan tolak pendua dengan satu carian menggunakan Entry API
> - pilih antara peta bersarang dan kunci tuple, dan bina cache yang selamat
> - percepatkan peta mengikut ukuran, dan tahu bila hasher lain berbahaya
> - baca dan betulkan 5 ralat `HashMap` yang paling biasa
>
> ➡️ **Seterusnya:** [HashSet](hashsets.md) · 🔗 **Berkaitan:** [HashSet](hashsets.md), [Derive](derive_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `HashMap<K, V>`: kunci, carian, Entry API, dan prestasinya.
> Memilih antara `HashMap` dan `BTreeMap`, dan kenapa susunannya rawak → [Collections](collection.md). Gabungkan dua map, atau susun mengikut nilai →
> [Teknik Array PHP → Rust](array_techniques.md). Menulis `Hash` sendiri → [Derive](derive_guide.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. Laluan fail dalam mesej ralat dipendekkan, dan beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Pemenang yang Salah

Lima undi untuk menu Jumaat. Kira, dan umumkan:

```rust
use std::collections::HashMap;

fn main() {
    let undi = ["Nasi Lemak", "Mee Goreng", "nasi lemak", "Mee Goreng", "Nasi Lemak "];

    let mut kiraan: HashMap<&str, u32> = HashMap::new();
    for u in undi {
        *kiraan.entry(u).or_insert(0) += 1; // belum ada? mula dengan 0
    }

    let juara = kiraan.iter().max_by_key(|(_, n)| **n);
    println!("{juara:?}");
}
```

```text
Some(("Mee Goreng", 2))
```

Kira semula dengan jari. Nasi Lemak mendapat **tiga**. Tetapi tiga orang mengejanya dengan tiga cara, jadi peta itu mengandungi:

```text
"Mee Goreng"  → 2     ← juara
"Nasi Lemak"  → 1
"nasi lemak"  → 1     huruf kecil
"Nasi Lemak " → 1     ruang di hujung
```

`HashMap` tidak silap. Ia menjawab soalan yang anda beri: adakah dua kunci ini **sama**? Tidak, tiga kali.

Betulkan di pintu masuk. Setiap kunci melalui satu fungsi:

```rust
use std::collections::HashMap;

fn kunci(teks: &str) -> String {
    teks.trim().to_lowercase()
}

fn main() {
    let undi = ["Nasi Lemak", "Mee Goreng", "nasi lemak", "Mee Goreng", "Nasi Lemak "];

    let mut kiraan: HashMap<String, u32> = HashMap::new();
    for u in undi {
        *kiraan.entry(kunci(u)).or_insert(0) += 1;
    }

    let juara = kiraan.iter().max_by_key(|(_, n)| **n);
    println!("{juara:?}");
}
```

```text
Some(("nasi lemak", 3))
```

(`|(_, n)| **n` ialah *closure*, fungsi kecil tanpa nama: "bandingkan mengikut bilangannya".)

Dalam [Vector](vector.md), index ialah kedudukan, bukan identiti. Di sini: **kunci ialah identiti.** Anda yang menentukan apa maksud "benda yang sama".

## 🤔 Fikir Dulu

1. `baki.get("Ali").copied().unwrap_or(0)` memberi 0. Adakah Ali tiada wang, atau tiada Ali?
2. `peta.insert(nama, 30);`, kemudian `println!("{nama}")`. Apa kata compiler?
3. Dua kunci yang berbeza mendapat nilai hash yang sama. Adakah satu menimpa yang lain?

<details>
<summary>💡 Petunjuk</summary>

1. Anda tidak tahu lagi. [Bab 2](#bab-2-cari-).
2. [Ralat 1](#ralat-1-kunci-yang-sudah-dipindahkan).
3. Tidak. [Di Bawah Tabir](#-di-bawah-tabir).
</details>

## 🗺️ Visual: Dari Kunci ke Tempat

```text
get("teh")
   │
   ▼
 hash("teh") = 0x9f3c…     nombor daripada isi kunci
   │
   ▼
┌──────┬──────┬──────┬──────┬──────┬──────┐
│      │ kopi │      │ teh  │      │ roti │    pergi TERUS ke sini
│      │ 320  │      │ 250  │      │ 180  │
└──────┴──────┴──────┴──────┴──────┴──────┘
                        │
                        ▼
                "teh" == "teh"?  →  Some(&250)
```

Dua langkah: **hash** memilih tempat, `==` mengesahkan. "Teh" dan "teh" selalunya jatuh di tempat yang berbeza, dan `==` pun menolaknya.

## 🧾 Analogi: Kaunter Simpanan Beg

Anda memberi nombor tag, dan petugas pergi terus ke rak itu. Tiada siapa memeriksa setiap beg. Tetapi jika tag anda tertulis "A-12" dan rekodnya "A12", jawapannya "tiada", walaupun beg itu ada di depan mata.

---

## Peta Pembelajaran

```text
Bab 1  → Buat, dan siapa memiliki kunci
Bab 2  → Cari: tiada bukan sifar
Bab 3  → Kunci: apa maksud "sama"
Bab 4  → Lalu, ubah dan buang
Bab 5  → Entry API
Bab 6  → Dua kunci: bersarang atau tuple?
Bab 7  → Cache
Bab 8  → Prestasi
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Kredit Kantin
```

---

# BAB 1: Buat, dan Siapa Memiliki Kunci 🏗️

```rust
use std::collections::HashMap; // tidak automatik seperti Vec

fn main() {
    let harga = HashMap::from([("teh", 250), ("kopi", 320)]); // terus dengan isi
    println!("{} {}", harga.len(), harga["teh"]);

    let mut umur: HashMap<String, u32> = HashMap::new(); // kosong
    let nama = String::from("Siti");
    umur.insert(nama, 30); // nama DIPINDAHKAN ke dalam peta

    let lama = umur.insert("Siti".to_string(), 31); // kunci sama: nilai diganti
    println!("{lama:?} {} {}", umur["Siti"], umur.len());
}
```

```text
2 250
Some(30) 31 1
```

- Peta **memiliki** kunci dan nilainya. `HashMap<&str, _>` sesuai untuk teks yang ditulis dalam kod, atau yang hidup lebih lama daripada peta itu. Untuk data daripada pengguna atau fail: `HashMap<String, _>`.
- `insert` memulangkan nilai yang **lama**. Jika `Some`, anda baru sahaja menimpa sesuatu.

---

# BAB 2: Cari 🔍

```rust
use std::collections::HashMap;

fn main() {
    let mut baki: HashMap<String, i64> = HashMap::new();
    baki.insert("Ali".to_string(), 0);
    baki.insert("Siti".to_string(), 500);

    // Kunci String, dicari dengan &str. Tiada to_string() diperlukan.
    println!("{:?} {:?}", baki.get("Siti"), baki.get("Zara"));

    for nama in ["Ali", "Zara"] {
        match baki.get(nama) {
            Some(sen) => println!("{nama}: {sen} sen"),
            None => println!("{nama}: tiada akaun"),
        }
    }

    if let Some(sen) = baki.get_mut("Siti") {
        *sen -= 200;
    }
    println!("{}", baki["Siti"]);
}
```

```text
Some(500) None
Ali: 0 sen
Zara: tiada akaun
300
```

**Tiada bukan sifar.** `unwrap_or(0)` menjadikan Ali dan Zara nampak sama. Untuk mengira undi, itu betul: tiada undi memang sifar. Untuk baki akaun, ia menyembunyikan nama yang tersalah eja.

| Tulis | Jika tiada | Bila |
|---|---|---|
| `m.get(k)` | `None` | kunci dari luar |
| `m[k]` | **panic** | anda yang memasukkannya, dan ketiadaannya ialah bug |
| `m.get(k).copied().unwrap_or(0)` | `0` | tiada **memang** bermaksud sifar |
| `m.contains_key(k)` | `false` | hanya ya atau tidak |

`if m.contains_key(k) { … m[k] … }` mencari dua kali. `if let Some(v) = m.get(k)` mencari sekali, dan tidak boleh panic.

---

# BAB 3: Kunci — Apa Maksud "Sama" 🔑

Kunci memerlukan `Eq` dan `Hash`. Teks, integer, `bool`, `char`, dan tuple daripadanya semua ada. `f64` tiada ([Collections](collection.md#ralat-3-f64-sebagai-kunci)). Untuk jenis anda sendiri, `derive`:

```rust
use std::collections::HashMap;

#[derive(PartialEq, Eq, Hash)]
enum Bahagian {
    It,
    Akaun,
    Stor,
}

struct Staf {
    nama: &'static str,
    bahagian: Bahagian,
}

fn main() {
    let staf = [
        Staf { nama: "Siti", bahagian: Bahagian::It },
        Staf { nama: "Ali", bahagian: Bahagian::Akaun },
        Staf { nama: "Mei", bahagian: Bahagian::It },
    ];

    let mut kumpulan: HashMap<&Bahagian, Vec<&str>> = HashMap::new();
    for s in &staf {
        kumpulan.entry(&s.bahagian).or_default().push(s.nama);
    }
    println!("{:?}", kumpulan.get(&Bahagian::It));
    println!("{:?}", kumpulan.get(&Bahagian::Akaun));
    println!("{:?}", kumpulan.get(&Bahagian::Stor));
}
```

```text
Some(["Siti", "Mei"])
Some(["Ali"])
None
```

`enum` ialah kunci yang paling selamat: tiada dua cara untuk mengejanya.

## Satu Pintu untuk Kunci Teks

Jika kunci itu teks daripada manusia, tulis **satu** fungsi `kunci()`, dan gunakannya di **setiap** `insert`, `get`, `entry` dan `remove`. Satu tempat yang terlupa sudah cukup untuk membuat rekod kedua.

Lebih kuat: jadikan ia satu jenis, supaya compiler yang mengingatkan:

```rust
use std::collections::HashMap;

#[derive(PartialEq, Eq, Hash)]
struct NoKad(String); // sentiasa buat melalui baru()

impl NoKad {
    fn baru(teks: &str) -> NoKad {
        NoKad(teks.trim().to_uppercase())
    }
}

fn main() {
    let mut pemilik: HashMap<NoKad, &str> = HashMap::new();
    pemilik.insert(NoKad::baru("a102 "), "Siti");
    println!("{:?}", pemilik.get(&NoKad::baru("A102")));
}
```

```text
Some("Siti")
```

`pemilik.get("a102")` kini tidak compile. Tetapi `NoKad("a102".into())` masih boleh ditulis dalam module yang sama. Letak `NoKad` dalam module sendiri, dan `baru()` menjadi satu-satunya jalan: [Modules](modules_project_structure.md).

⚠️ **Menulis `PartialEq` atau `Hash` sendiri?** Jika `a == b`, hash kedua-duanya **mesti** sama. Jika tidak, kunci yang ada di dalam peta tidak akan ditemui. Compiler tidak menyemaknya: [Derive](derive_guide.md#custom-hash--bila-nak-hash-sebahagian-field).

---

# BAB 4: Lalu, Ubah dan Buang 🔄

```rust
use std::collections::HashMap;

fn main() {
    let mut stok = HashMap::from([("teh", 5), ("kopi", 0), ("roti", 12)]);

    for bilangan in stok.values_mut() {
        *bilangan += 1; // ubah nilai semasa melaluinya
    }
    stok.retain(|_, bilangan| *bilangan > 1); // kekalkan yang memenuhi syarat
    println!("{:?} {:?}", stok.remove("roti"), stok.remove("susu"));

    // Untuk dibaca manusia: keluarkan, dan susun
    stok.insert("biskut", 3);
    let mut senarai: Vec<_> = stok.iter().collect();
    senarai.sort();
    println!("{senarai:?}");
}
```

```text
Some(13) None
[("biskut", 3), ("teh", 6)]
```

- Kunci tidak boleh diubah di tempatnya: ia akan berada di tempat yang salah. `remove` yang lama, `insert` yang baru.
- **Jangan bergantung pada susunan**, walaupun ia nampak tetap hari ini: [Collections](collection.md#-senario-laporan-yang-bertukar-sendiri).

---

# BAB 5: Entry API — Pattern Paling Power ⚡

"Jika ada, ubah. Jika tiada, masukkan." Dengan `get` dan `insert`, itu dua carian dan satu `if`. `entry` mencari **sekali**, dan memberi anda tempat itu, berisi atau kosong:

```rust
use std::collections::HashMap;

fn main() {
    let mut m: HashMap<&str, i32> = HashMap::new();

    *m.entry("ali").or_insert(0) += 10; //           tiada → 0, kemudian += 10
    *m.entry("ali").or_default() += 5; //            ada; or_default bermaksud i32::default(), 0
    m.entry("siti").and_modify(|v| *v += 1).or_insert(100); // tiada → 100
    m.entry("siti").and_modify(|v| *v += 1).or_insert(100); // ada   → += 1
    println!("{} {}", m["ali"], m["siti"]);
}
```

```text
15 101
```

`or_insert` memulangkan `&mut V`, iaitu tempat itu sendiri. Sebab itulah `*… += 10` berfungsi.

| Mahu | Tulis |
|---|---|
| kira | `*m.entry(k).or_insert(0) += 1` |
| kumpul | `m.entry(k).or_default().push(v)` |
| masukkan hanya jika tiada | `m.entry(k).or_insert(v)` |
| ... dan `v` mahal untuk dibina | `m.entry(k).or_insert_with(\|\| bina())` |
| buat perkara lain bergantung pada ada atau tiada | `match m.entry(k)` |

## Malas atau Tidak

Argumen `or_insert(…)` dikira **sentiasa**, walaupun kunci sudah ada. `or_insert_with` menerima closure, dan hanya memanggilnya apabila perlu:

```rust
use std::collections::HashMap;

fn muat() -> i32 {
    println!("  memuat dari cakera ...");
    7
}

fn main() {
    let mut m = HashMap::from([("a", 1)]);
    println!("or_insert:");
    m.entry("a").or_insert(muat());
    println!("or_insert_with:");
    m.entry("a").or_insert_with(muat);
    println!("{}", m["a"]);
}
```

```text
or_insert:
  memuat dari cakera ...
or_insert_with:
1
```

Untuk `0` atau `Vec::new()`, tiada bezanya: `Vec::new()` tidak meminta ingatan.

## Menolak Pendua dengan match

`insert` menimpa. Apabila pendua ialah **kesilapan**, tanya dahulu, tanpa mencari dua kali:

```rust
use std::collections::HashMap;
use std::collections::hash_map::Entry;

fn daftar(peta: &mut HashMap<String, u32>, emel: &str, id: u32) -> Result<(), String> {
    match peta.entry(emel.to_lowercase()) {
        Entry::Occupied(e) => Err(format!("{} milik pengguna {}", e.key(), e.get())),
        Entry::Vacant(e) => {
            e.insert(id);
            Ok(())
        }
    }
}

fn main() {
    let mut peta = HashMap::new();
    println!("{:?}", daftar(&mut peta, "siti@example.com", 1));
    println!("{:?}", daftar(&mut peta, "Siti@example.com", 2));
}
```

```text
Ok(())
Err("siti@example.com milik pengguna 1")
```

**Satu kos:** `entry` mengambil pemilikan kunci, jadi `entry(nama.to_string())` membuat `String` setiap kali, walaupun kunci sudah ada. Dalam gelung yang panas, cuba `get_mut(nama)` dahulu, dan `insert` hanya jika `None`.

---

# BAB 6: Dua Kunci — Bersarang atau Tuple? 🪆

Stok bagi setiap (cawangan, barang). Dua cara:

```rust
use std::collections::HashMap;

fn main() {
    let data = [("Utara", "teh", 5), ("Utara", "kopi", 2), ("Selatan", "teh", 9)];

    let mut tuple: HashMap<(&str, &str), u32> = HashMap::new();
    let mut sarang: HashMap<&str, HashMap<&str, u32>> = HashMap::new();
    for (cawangan, barang, n) in data {
        tuple.insert((cawangan, barang), n);
        sarang.entry(cawangan).or_default().insert(barang, n);
    }

    println!("{:?}", tuple.get(&("Utara", "teh")));
    println!("{:?}", sarang.get("Utara").and_then(|dalam| dalam.get("teh")));

    let utara: u32 = sarang["Utara"].values().sum();
    println!("semua di Utara: {utara}");
}
```

```text
Some(5)
Some(5)
semua di Utara: 7
```

| Soalan yang kerap | Pilih |
|---|---|
| "berapa teh di Utara?" sahaja | **tuple**: satu peta, satu carian |
| "semua yang ada di Utara" | **bersarang**: peta dalaman ialah jawapannya |
| kedua-duanya, dan output perlu tersusun | `BTreeMap<(cawangan, barang), _>` |

Kunci tuple dengan `String` di dalamnya menyusahkan carian: [Ralat 3](#ralat-3-tuple-string-dicari-dengan-str).

---

# BAB 7: Cache 🧠

Jangan kira perkara yang sama dua kali. Simpan jawapannya, dengan soalannya sebagai kunci:

```rust
use std::collections::HashMap;

#[derive(Default)]
struct Cache {
    jawapan: HashMap<u32, u64>,
    dikira: u32, // berapa kali kerja sebenar dibuat
}

impl Cache {
    fn jumlah_hingga(&mut self, n: u32) -> u64 {
        if let Some(j) = self.jawapan.get(&n) {
            return *j;
        }
        self.dikira += 1;
        let j = (1..=u64::from(n)).sum();
        self.jawapan.insert(n, j);
        j
    }
}

fn main() {
    let mut c = Cache::default();
    for n in [1000, 5, 1000, 1000, 5] {
        print!("{} ", c.jumlah_hingga(n));
    }
    println!("\n{} soalan, {} kiraan", 5, c.dikira);
}
```

```text
500500 15 500500 500500 15 
5 soalan, 2 kiraan
```

Tiga soalan sebelum menggunakannya:

1. **Adakah kunci itu lengkap?** Jika jawapan bergantung pada pengguna **dan** tarikh, kedua-duanya mesti ada dalam kunci. Yang tertinggal bermaksud seseorang melihat jawapan orang lain.
2. **Bila ia basi?** `HashMap` tidak tahu data asal sudah berubah.
3. **Bila ia berhenti membesar?** Tidak pernah, melainkan anda membuangnya.

Untuk cache dengan masa luput, atau yang dikongsi antara server: [Redis](redis_integration.md).

---

# BAB 8: HashMap Performance ⚙️

Ukur dahulu, dalam `--release`. Kemudian, mengikut susunan ini:

1. **`with_capacity(n)`**, jika anda tahu saiznya. Peta tidak perlu membesar dan memindahkan semuanya berulang kali.
2. **Kurangkan carian dan `to_string()`.** Satu `entry`, bukan `contains_key` + `insert`.
3. **Tukar hasher**, jika profil menunjukkan hash itulah yang lambat.

Diukur pada satu PC Windows, `--release`, 200,000 kunci (`u64` rawak, atau teks seperti `pelanggan-123`), dicari dalam susunan yang dikocok, masa terbaik daripada 15. Nombor anda akan berlainan:

| | bina, `u64` | cari, `u64` | bina, `String` | cari, `String` |
|---|---|---|---|---|
| `HashMap::new()` | 14.7 ms | 5.8 ms | 42 ms | 21 ms |
| `with_capacity` | 8.4 ms | 5.7 ms | 33 ms | 20 ms |
| `FxHashMap` (`rustc-hash`) | 8.9 ms | 1.2 ms | 33 ms | 11 ms |
| `FxHashMap` + kapasiti | 3.9 ms | 1.2 ms | 31 ms | 11 ms |

`with_capacity` membantu semasa **membina** sahaja. Selepas itu kedua-dua peta sama besar, jadi beza kecil pada lajur "cari" hanyalah turun naik ukuran. Fx membantu kedua-duanya, dan paling ketara semasa mencari: kira-kira lima kali untuk `u64`, dua kali untuk `String`.

```rust
use rustc_hash::FxHashMap; // rustc-hash = "2"

fn main() {
    let mut m: FxHashMap<u64, &str> = FxHashMap::default(); // bukan new()
    m.insert(7, "tujuh");
    println!("{:?}", m.get(&7));
}
```

```text
Some("tujuh")
```

⚠️ **Jangan guna Fx untuk kunci daripada orang luar** (parameter URL, nama pengguna). Hasher lalai Rust, SipHash, bermula dengan benih rawak supaya tiada siapa boleh meneka kunci yang semuanya jatuh di tempat yang sama. Fx tiada
perlindungan itu.

---
# 🔬 Di Bawah Tabir

1. **Perlanggaran (*collision*) itu biasa.** Dua kunci berbeza boleh mendapat tempat yang sama. Peta itu kemudian mencuba tempat seterusnya, dan `==` memastikan anda mendapat kunci yang betul. Data tidak pernah bercampur; carian hanya lebih lambat.
2. **O(1) ialah purata.** Kos hash bergantung pada panjang kunci: `String` 1 KB dibaca sepenuhnya pada setiap carian.
3. **Ia membesar berganda-ganda.** Dalam versi ini, ruangnya 3, 7, 14, 28, 56, 112. Setiap kali, semua item dipindahkan. `with_capacity(100)` memberi sekurang-kurangnya 100.
4. **`get("teh")` pada kunci `String` berfungsi melalui `Borrow`:** `String` boleh dipinjam sebagai `str`, dan kedua-duanya memberi hash yang sama. `(String, String)` tidak boleh dipinjam sebagai `(&str, &str)`.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

`m["x"] = 5` (E0594), kunci tanpa `Hash`, dan membuang semasa membaca sudah ada dalam [Collections](collection.md#-dari-salah-ke-betul-5-ralat).

## Ralat 1: kunci yang sudah dipindahkan

```rust,compile_fail,E0382
use std::collections::HashMap;

fn main() {
    let nama = String::from("Siti");
    let mut umur = HashMap::new();
    umur.insert(nama, 30);
    println!("{nama} didaftarkan, {} orang", umur.len());
}
```

```text
error[E0382]: borrow of moved value: `nama`
6 |     umur.insert(nama, 30);
  |                 ---- value moved here
7 |     println!("{nama} didaftarkan, {} orang", umur.len());
  |                ^^^^ value borrowed here after move
```

**Kenapa:** peta memiliki kuncinya. **Betulkan:** cetak dahulu, kemudian `insert`. Jika itu tidak boleh, `nama.clone()`.

## Ralat 2: `*get_mut()`

```rust,compile_fail,E0614
use std::collections::HashMap;

fn main() {
    let mut stok = HashMap::from([("Teh", 5)]);
    *stok.get_mut("Teh") += 1;
    println!("{stok:?}");
}
```

```text
error[E0614]: type `Option<&mut {integer}>` cannot be dereferenced
5 |     *stok.get_mut("Teh") += 1;
  |     ^^^^^^^^^^^^^^^^^^^^ can't be dereferenced
```

**Kenapa:** kunci itu mungkin tiada, jadi `get_mut` memberi `Option`. **Betulkan:** putuskan apa yang patut berlaku. Tiada ialah kesilapan: `if let Some(n) = stok.get_mut("Teh") { *n += 1; } else { … }`. Tiada bermaksud sifar:
`*stok.entry("Teh").or_insert(0) += 1`.

## Ralat 3: tuple `String` dicari dengan `&str`

```rust,compile_fail,E0308
use std::collections::HashMap;

fn main() {
    let mut stok: HashMap<(String, String), u32> = HashMap::new();
    stok.insert(("Utara".to_string(), "Teh".to_string()), 5);
    println!("{:?}", stok.get(&("Utara", "Teh")));
}
```

```text
error[E0308]: mismatched types
6 |     println!("{:?}", stok.get(&("Utara", "Teh")));
  |                                 ^^^^^^^ expected `String`, found `&str`
```

**Kenapa:** keajaiban `String` → `&str` tidak masuk ke dalam tuple. **Betulkan:** bina kunci penuh, `&("Utara".to_string(), "Teh".to_string())`. Jika carian itu kerap, guna peta bersarang, atau `id` integer sebagai kunci.

## Ralat 4: `get`, kemudian `insert`, dalam satu fungsi

```rust,compile_fail,E0502
use std::collections::HashMap;

fn panjang<'a>(cache: &'a mut HashMap<String, usize>, teks: &str) -> &'a usize {
    if let Some(n) = cache.get(teks) {
        return n;
    }
    cache.insert(teks.to_string(), teks.chars().count());
    &cache[teks]
}

fn main() {
    let mut cache = HashMap::new();
    println!("{}", panjang(&mut cache, "roti"));
}
```

```text
error[E0502]: cannot borrow `*cache` as mutable because it is also borrowed as immutable
4 |     if let Some(n) = cache.get(teks) {
  |                      ----- immutable borrow occurs here
5 |         return n;
  |                - returning this value requires that `*cache` is borrowed for `'a`
6 |     }
7 |     cache.insert(teks.to_string(), teks.chars().count());
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
```

**Kenapa:** anda memulangkan rujukan ke dalam peta, dan compiler menganggap pinjaman itu hidup sehingga hujung fungsi, termasuk di laluan yang tidak memulangkannya. Logik anda betul; pemeriksanya terlalu berhati-hati. **Betulkan:** badan fungsi menjadi satu baris:
`cache.entry(teks.to_string()).or_insert_with(|| teks.chars().count())`. Atau pulangkan **nilai** (`usize`, dengan `return *n`), seperti dalam Bab 7.

## Ralat 5: dua `get_mut` serentak

```rust,compile_fail,E0499
use std::collections::HashMap;

fn main() {
    let mut baki = HashMap::from([("Ali", 100), ("Siti", 50)]);
    let dari = baki.get_mut("Ali").unwrap();
    let ke = baki.get_mut("Siti").unwrap();
    *dari -= 30;
    *ke += 30;
    println!("{baki:?}");
}
```

```text
error[E0499]: cannot borrow `baki` as mutable more than once at a time
5 |     let dari = baki.get_mut("Ali").unwrap();
  |                ---- first mutable borrow occurs here
6 |     let ke = baki.get_mut("Siti").unwrap();
  |              ^^^^ second mutable borrow occurs here
7 |     *dari -= 30;
  |     ----------- first borrow later used here
```

**Kenapa:** "Ali" dan "Siti" mungkin kunci yang sama. Compiler tidak tahu, dan soalannya bagus: apa yang patut berlaku jika Ali memindahkan wang kepada Ali? **Betulkan:** semak kedua-duanya dahulu, kemudian ubah **satu demi satu**. Anda akan melakukannya dalam makmal.
(`get_disjoint_mut`, Rust 1.86+, memberi kedua-duanya serentak, tetapi **panic** dengan `duplicate keys found` jika kuncinya sama.)

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`let e = emel[&1];` dan nilainya `String`? | `E0507`. Pinjam `&emel[&1]`, atau `emel.remove(&1)` untuk mengambilnya. |
| …saya bandingkan dua `HashMap` dengan `==`? | Berfungsi, dan mengabaikan susunan. |
| …saya perlukan carian dua hala (kod → nama, nama → kod)? | Dua peta, dan **satu** fungsi yang mengubah kedua-duanya: [Collections](collection.md#bab-8-dua-collection-satu-kebenaran-). |
| …saya hanya mahu tahu "sudah pernah nampak?" | [HashSet](hashsets.md). |
| …beberapa thread menggunakannya serentak? | `Mutex<HashMap<…>>` atau `RwLock`: [Multithreading](multithreading.md). |
| …kuncinya 0, 1, 2, 3 …? | Itu `Vec`. |

---

# 🏗️ Makmal: Kredit Kantin

Setiap murid ada kad dengan kredit. Kad didaftarkan, ditambah nilai, dan kredit boleh dipindahkan kepada kawan. Kodnya compile tanpa amaran, dan kredit lenyap.

## Kod Permulaan

`cargo new kantin`, kemudian ganti `src/main.rs`:

```rust
use std::collections::{BTreeMap, HashMap};

struct Kad {
    kelas: String,
    sen: u64,
}

#[derive(Default)]
struct Kantin {
    kad: HashMap<String, Kad>,
}

/// Satu-satunya bentuk nombor kad di dalam peta: "a-102 " menjadi "A102".
fn kunci(teks: &str) -> String {
    teks.trim().to_string()
}

impl Kantin {
    fn daftar(&mut self, kad: &str, kelas: &str) -> Result<(), String> {
        self.kad.insert(kunci(kad), Kad { kelas: kelas.to_string(), sen: 0 });
        Ok(())
    }

    /// Tambah nilai, dan pulangkan baki baru.
    fn tambah(&mut self, kad: &str, sen: u64) -> Result<u64, String> {
        let k = kunci(kad);
        match self.kad.get_mut(&k) {
            Some(kad) => {
                kad.sen += sen;
                Ok(kad.sen)
            }
            None => Err(format!("tiada kad {k}")),
        }
    }

    /// None: kad itu tidak wujud.
    fn baki(&self, kad: &str) -> Option<u64> {
        Some(self.kad.get(&kunci(kad)).map_or(0, |k| k.sen))
    }

    fn pindah(&mut self, dari: &str, ke: &str, sen: u64) -> Result<(), String> {
        let baki_dari = self.baki(dari).unwrap_or(0);
        let baki_ke = self.baki(ke).unwrap_or(0);
        if baki_dari < sen {
            return Err(format!("baki {} tidak cukup", kunci(dari)));
        }
        self.tetapkan(dari, baki_dari - sen)?;
        self.tetapkan(ke, baki_ke + sen)
    }

    fn tetapkan(&mut self, kad: &str, sen: u64) -> Result<(), String> {
        let k = kunci(kad);
        let Some(kad) = self.kad.get_mut(&k) else {
            return Err(format!("tiada kad {k}"));
        };
        kad.sen = sen;
        Ok(())
    }

    /// Jumlah baki bagi setiap kelas.
    fn ikut_kelas(&self) -> BTreeMap<String, u64> {
        let mut jumlah = BTreeMap::new();
        for kad in self.kad.values() {
            jumlah.insert(kad.kelas.clone(), kad.sen);
        }
        jumlah
    }
}

fn main() -> Result<(), String> {
    let mut k = Kantin::default();
    k.daftar("A-102", "5 Bestari")?;
    k.daftar("A-103", "5 Bestari")?;
    k.daftar("B-201", "4 Cekal")?;

    println!("tambah: {:?}", k.tambah("A-102", 1000));
    println!("tambah: {:?}", k.tambah(" a102", 500));
    println!("daftar semula: {:?}", k.daftar("a-102", "5 Bestari"));
    println!("pindah: {:?}", k.pindah("A-102", "A-103", 400));
    println!("pindah: {:?}", k.pindah("A-102", "A-999", 100));
    println!("pindah: {:?}", k.pindah("A-102", "a102", 100));
    println!("baki A-102: {:?}", k.baki("A-102"));
    println!("baki C-001: {:?}", k.baki("C-001"));
    println!("{:?}", k.ikut_kelas());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A1 dan A2 dalam kelas "X", B1 dalam kelas "Y". Baki: 500, 200, 50.
    fn kantin() -> Kantin {
        let mut k = Kantin::default();
        for (kad, kelas, sen) in [("A1", "X", 500), ("A2", "X", 200), ("B1", "Y", 50)] {
            k.daftar(kad, kelas).unwrap();
            k.tambah(kad, sen).unwrap();
        }
        k
    }

    #[test]
    fn tambah_terkumpul() {
        assert_eq!(kantin().tambah("A1", 25), Ok(525));
        assert_eq!(kantin().tambah("Z9", 25), Err("tiada kad Z9".to_string()));
    }

    #[test]
    fn pindah_biasa() {
        let mut k = kantin();
        assert_eq!(k.pindah("A1", "A2", 100), Ok(()));
        assert_eq!((k.kad["A1"].sen, k.kad["A2"].sen), (400, 300));
    }

    #[test]
    fn pindah_melebihi_baki() {
        let mut k = kantin();
        assert_eq!(k.pindah("B1", "A1", 51), Err("baki B1 tidak cukup".to_string()));
        assert_eq!((k.kad["B1"].sen, k.kad["A1"].sen), (50, 500));
    }

    #[test]
    fn satu_kad_banyak_ejaan() {
        for ejaan in ["A102", "a102", " A-102 ", "a 102"] {
            assert_eq!(kunci(ejaan), "A102");
        }
    }

    #[test]
    fn daftar_dua_kali_ditolak() {
        let mut k = kantin();
        assert_eq!(k.daftar("A1", "Y"), Err("kad A1 sudah didaftarkan".to_string()));
        assert_eq!(k.kad["A1"].sen, 500);
    }

    #[test]
    fn kad_tiada_bukan_baki_sifar() {
        assert_eq!(kantin().baki("Z9"), None);
        assert_eq!(kantin().baki("B1"), Some(50));
    }

    #[test]
    fn pindah_gagal_tidak_mengubah_apa_apa() {
        let mut k = kantin();
        assert_eq!(k.pindah("A1", "Z9", 100), Err("tiada kad Z9".to_string()));
        assert_eq!(k.kad["A1"].sen, 500);
        assert_eq!(k.pindah("A1", "A1", 100), Err("kad yang sama".to_string()));
        assert_eq!(k.kad["A1"].sen, 500);
    }

    #[test]
    fn jumlah_setiap_kelas() {
        let jumlah = kantin().ikut_kelas();
        assert_eq!((jumlah["X"], jumlah["Y"]), (700, 50));
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal.

Jalankan `cargo run` juga. A-102 mula dengan 1000, dan memindahkan 400 dengan betul. Kemudian dua pemindahan **gagal**, dan bakinya 400. Ke mana perginya 200?

## Tugasan

1. **`kunci`**: `"a102"`, `" A-102 "` dan `"a 102"` ialah kad yang sama. Simpan huruf dan angka sahaja, dalam huruf besar.
2. **`daftar`**: mendaftar kad yang sudah ada mengosongkan bakinya. Tolak dengan `kad … sudah didaftarkan`.
3. **`baki`**: kad yang tiada bukan kad yang kosong.
4. **`pindah`**: pemindahan yang gagal tidak boleh mengubah apa-apa. Dan bagaimana dengan kad yang sama?
5. **`ikut_kelas`**: jumlah, bukan yang terakhir.

**Output yang dijangka:**

```text
tambah: Ok(1000)
tambah: Ok(1500)
daftar semula: Err("kad A102 sudah didaftarkan")
pindah: Ok(())
pindah: Err("tiada kad A999")
pindah: Err("kad yang sama")
baki A-102: Some(1100)
baki C-001: None
{"4 Cekal": 0, "5 Bestari": 1500}
```

<details>
<summary>💡 Petunjuk 1 — kunci</summary>

`c.is_ascii_alphanumeric()` dan `c.to_ascii_uppercase()`, satu `char` demi satu.
</details>

<details>
<summary>💡 Petunjuk 2 — daftar</summary>

`match self.kad.entry(…)` dengan `Entry::Occupied` dan `Entry::Vacant`. `e.key()` memberi kuncinya.
</details>

<details>
<summary>💡 Petunjuk 3 — baki</summary>

`get` sudah memberi `Option`. `.map(|k| k.sen)` menukar isinya dan membiarkan `None`.
</details>

<details>
<summary>💡 Petunjuk 4 — pindah</summary>

Bandingkan **`kunci`** kedua-duanya, bukan teks asal. Kemudian baca kedua-dua baki dengan `ok_or_else(…)?`. Hanya selepas semuanya lulus, panggil `tetapkan`. `checked_sub` memberi `None` jika baki tidak cukup.
</details>

<details>
<summary>💡 Petunjuk 5 — ikut_kelas</summary>

`BTreeMap` juga ada `entry`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Tambah `use std::collections::hash_map::Entry;` di atas. `tambah`, `tetapkan` dan `main` tidak berubah.

```rust,ignore
/// Satu-satunya bentuk nombor kad di dalam peta: "a-102 " menjadi "A102".
fn kunci(teks: &str) -> String {
    let mut hasil = String::new();
    for c in teks.chars() {
        if c.is_ascii_alphanumeric() {
            hasil.push(c.to_ascii_uppercase());
        }
    }
    hasil
}

// dalam impl Kantin:
    fn daftar(&mut self, kad: &str, kelas: &str) -> Result<(), String> {
        match self.kad.entry(kunci(kad)) {
            Entry::Occupied(e) => Err(format!("kad {} sudah didaftarkan", e.key())),
            Entry::Vacant(e) => {
                e.insert(Kad { kelas: kelas.to_string(), sen: 0 });
                Ok(())
            }
        }
    }

    /// None: kad itu tidak wujud.
    fn baki(&self, kad: &str) -> Option<u64> {
        self.kad.get(&kunci(kad)).map(|k| k.sen)
    }

    fn pindah(&mut self, dari: &str, ke: &str, sen: u64) -> Result<(), String> {
        let (d, k) = (kunci(dari), kunci(ke));
        if d == k {
            return Err("kad yang sama".to_string());
        }
        // Semak semuanya dahulu ...
        let baki_dari = self.baki(&d).ok_or_else(|| format!("tiada kad {d}"))?;
        let baki_ke = self.baki(&k).ok_or_else(|| format!("tiada kad {k}"))?;
        let Some(tinggal) = baki_dari.checked_sub(sen) else {
            return Err(format!("baki {d} tidak cukup"));
        };
        // ... kemudian ubah kedua-duanya
        self.tetapkan(&d, tinggal)?;
        self.tetapkan(&k, baki_ke + sen)
    }

    /// Jumlah baki bagi setiap kelas.
    fn ikut_kelas(&self) -> BTreeMap<String, u64> {
        let mut jumlah = BTreeMap::new();
        for kad in self.kad.values() {
            *jumlah.entry(kad.kelas.clone()).or_insert(0) += kad.sen;
        }
        jumlah
    }
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **Semak semuanya, kemudian ubah.** Kod asal menolak daripada penghantar sebelum mengetahui penerima wujud. Dalam database, *transaction* melakukannya untuk anda; dalam `HashMap`, susunan baris anda sahaja.
- `d == k` mesti disemak pada kunci yang sudah dibakukan. Dengan teks asal, `"A-102"` dan `"a102"` nampak seperti dua orang. Tanpa semakan itu, kedua-dua baki dibaca dahulu, dan yang kedua menimpa yang pertama: kredit tercipta daripada udara.
- `sen` ialah `u64`. Dengan `i64`, `pindah("A1", "B1", -100)` **mencuri** 100 daripada B1, dan semua semakan lulus.
- Membuang terlalu banyak juga berbahaya. `kunci` ini menganggap `"A1-02"` dan `"A10-2"` kad yang sama. Itu betul hanya jika sekolah anda tidak pernah mengeluarkan kedua-duanya.
- `kunci("--")` memberi teks kosong, dan kad kosong boleh didaftarkan. Lihat Cabaran 1.
</details>

## 🏆 Cabaran

1. Jadikan nombor kad satu jenis, `struct NoKad(String)`, dengan `NoKad::baru(teks) -> Result<NoKad, String>` yang menolak teks kosong. Berapa panggilan `kunci` yang hilang?
2. Tambah `buang(&mut self, kad)`. Apa yang patut berlaku jika kad itu masih ada kredit?
3. Simpan sejarah setiap kad: `HashMap<String, Vec<Transaksi>>`. Bolehkah baki dikira daripadanya? Yang mana satu kebenarannya?
4. Cari tiga kad dengan kredit tertinggi. Ujian anda mesti lulus setiap kali, walaupun ada seri.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

`kunci` tidak berubah, tetapi kini hanya `NoKad::baru` yang memanggilnya:

```rust,ignore
/// Nombor kad yang sudah dibakukan, dan tidak kosong.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
struct NoKad(String);

impl NoKad {
    fn baru(teks: &str) -> Result<NoKad, String> {
        let k = kunci(teks);
        if k.is_empty() {
            return Err(format!("nombor kad tidak sah: {teks:?}"));
        }
        Ok(NoKad(k))
    }
}
```

Peta menjadi `HashMap<NoKad, Kad>`. `daftar` menerima `NoKad`, dan method lain menerima `&NoKad`:

```rust,ignore
    fn pindah(&mut self, dari: &NoKad, ke: &NoKad, sen: u64) -> Result<(), String> {
        if dari == ke {
            return Err("kad yang sama".to_string());
        }
        let baki_dari = self.baki(dari).ok_or_else(|| format!("tiada kad {}", dari.0))?;
        let baki_ke = self.baki(ke).ok_or_else(|| format!("tiada kad {}", ke.0))?;
        let Some(tinggal) = baki_dari.checked_sub(sen) else {
            return Err(format!("baki {} tidak cukup", dari.0));
        };
        self.tetapkan(dari, tinggal)?;
        self.tetapkan(ke, baki_ke + sen)
    }
```

**Enam** panggilan dalam `impl Kantin` hilang, iaitu semuanya. Pemanggil menulis `k.tambah(&NoKad::baru("A-102")?, 1000)`, dan teks `"--"` ditolak di situ, sebelum sampai ke kantin.

Yang lebih penting daripada bilangannya: `self.kad.get("a102")` tidak lagi compile, jadi tiada method baru yang boleh terlupa membakukan. Letak `NoKad` dalam module sendiri supaya `NoKad(…)` tidak boleh ditulis terus: [Satu Pintu untuk Kunci Teks](#satu-pintu-untuk-kunci-teks).

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
    /// Buang kad yang sudah kosong.
    fn buang(&mut self, kad: &str) -> Result<(), String> {
        match self.kad.entry(kunci(kad)) {
            Entry::Occupied(e) if e.get().sen > 0 => {
                Err(format!("kad {} masih ada {} sen", e.key(), e.get().sen))
            }
            Entry::Occupied(e) => {
                e.remove();
                Ok(())
            }
            Entry::Vacant(e) => Err(format!("tiada kad {}", e.key())),
        }
    }
```

```rust,ignore
    #[test]
    fn buang_hanya_kad_kosong() {
        let mut k = kantin();
        assert_eq!(k.buang("B1"), Err("kad B1 masih ada 50 sen".to_string()));
        assert_eq!(k.baki("B1"), Some(50)); // tidak berubah
        k.pindah("B1", "A1", 50).unwrap();
        assert_eq!(k.buang("b-1"), Ok(()));
        assert_eq!(k.buang("B1"), Err("tiada kad B1".to_string()));
    }
```

Tolak. Kredit itu wang murid, dan `buang` tidak tahu ke mana ia patut pergi. Pemanggil mesti memutuskannya dahulu, dengan `pindah` atau bayaran balik. Memulangkan baki daripada `buang` juga boleh, tetapi pemanggil yang tidak melihat jawapan itu akan menghilangkan wang secara senyap.

</details>

<details><summary>Jawapan 3</summary>

Ya, baki boleh dikira daripada sejarah, tetapi sejarah tidak boleh dikira daripada baki. Jadi **sejarah ialah kebenaran**, dan `sen` hanyalah jumlah yang disimpan supaya tidak perlu dikira setiap kali. Buang `tetapkan`, dan biarkan satu fungsi mengubah kedua-duanya:

```rust,ignore
enum Transaksi {
    Tambah(u64),
    Terima { dari: String, sen: u64 },
    Hantar { ke: String, sen: u64 },
}

/// Baki, dikira semula daripada sejarah.
fn kira(sejarah: &[Transaksi]) -> u64 {
    let mut baki = 0;
    for t in sejarah {
        match t {
            Transaksi::Tambah(sen) | Transaksi::Terima { sen, .. } => baki += sen,
            Transaksi::Hantar { sen, .. } => baki -= sen,
        }
    }
    baki
}

// dalam impl Kantin, dengan medan baru `sejarah: HashMap<String, Vec<Transaksi>>`:
    /// Satu-satunya tempat yang mengubah baki. `k` sudah dibakukan.
    fn rekod(&mut self, k: &str, t: Transaksi) -> Result<u64, String> {
        let Some(kad) = self.kad.get_mut(k) else {
            return Err(format!("tiada kad {k}"));
        };
        let sejarah = self.sejarah.entry(k.to_string()).or_default();
        sejarah.push(t);
        kad.sen = kira(sejarah);
        Ok(kad.sen)
    }
```

`tambah` menjadi satu baris, `self.rekod(&kunci(kad), Transaksi::Tambah(sen))`. `pindah`, selepas semakan kad yang sama:

```rust,ignore
        let baki_dari = self.baki(&d).ok_or_else(|| format!("tiada kad {d}"))?;
        self.baki(&k).ok_or_else(|| format!("tiada kad {k}"))?;
        if baki_dari < sen {
            return Err(format!("baki {d} tidak cukup"));
        }
        self.rekod(&d, Transaksi::Hantar { ke: k.clone(), sen })?;
        self.rekod(&k, Transaksi::Terima { dari: d, sen })?;
        Ok(())
```

`kira` melihat seluruh sejarah kad itu setiap kali. Untuk beberapa ratus transaksi, tidak mengapa. Jika ia menjadi perlahan, tambah atau tolak `sen` terus dalam `rekod`, dan simpan `kira` untuk ujian yang membandingkan kedua-duanya selepas setiap operasi. Inilah [dua collection, satu kebenaran](collection.md#bab-8-dua-collection-satu-kebenaran-).

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
    /// `n` kad dengan kredit tertinggi. Seri disusun mengikut nombor kad.
    fn tertinggi(&self, n: usize) -> Vec<(&str, u64)> {
        let mut v: Vec<(&str, u64)> = self.kad.iter().map(|(k, kad)| (k.as_str(), kad.sen)).collect();
        v.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
        v.truncate(n);
        v
    }
```

```rust,ignore
    #[test]
    fn tiga_tertinggi_walaupun_seri() {
        for _ in 0..50 {
            let mut k = kantin(); // peta baru, susunan dalaman baru
            for kad in ["C1", "C2", "C3"] {
                k.daftar(kad, "Z").unwrap();
                k.tambah(kad, 200).unwrap();
            }
            assert_eq!(k.tertinggi(3), [("A1", 500), ("A2", 200), ("C1", 200)]);
        }
    }
```

Empat kad ada 200 sen, dan hanya dua yang masuk. Tanpa `.then(…)`, susunan `HashMap` yang memilih, dan ia berbeza bagi setiap peta. Gelung 50 kali itu menangkapnya: ujian yang berjalan sekali boleh lulus secara kebetulan. Untuk sejuta kad, [heap saiz tiga](binaryheap.md#bab-5-sepuluh-terbaik-daripada-sejuta-) tidak perlu menyusun semuanya.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Anda mengira berapa kali setiap perkataan muncul. Yang mana?

- A) `if m.contains_key(w) { m.insert(w, 1); }`  B) `*m.entry(w).or_insert(0) += 1`  C) `m.insert(w, m[w] + 1)`  D) `m.get(w).unwrap() + 1`

<details><summary>Jawapan</summary>

**B.** C panic pada perkataan yang pertama kali muncul. D juga panic, dan tidak menyimpan apa-apa. A hanya menulis 1, dan hanya untuk yang sudah ada.
</details>

**2. Ramal output.**

```rust
use std::collections::HashMap;

fn main() {
    let mut m = HashMap::from([("a", 1)]);
    let x = m.insert("a", 2);
    let y = m.insert("A", 3);
    m.entry("a").and_modify(|v| *v *= 10).or_insert(99);
    println!("{x:?} {y:?} {} {}", m["a"], m.len());
}
```

<details><summary>Jawapan</summary>

`Some(1) None 20 2`. `"a"` dan `"A"` ialah dua kunci. `and_modify` berjalan kerana `"a"` ada, jadi 99 tidak digunakan.
</details>

**3. Cari bug.** Siti mendaftar dengan `Siti@example.com`. Dia tidak pernah berjaya log masuk, walaupun menaip emel yang sama. Kodnya: `insert(emel, …)` semasa mendaftar, `get(&emel.to_lowercase())` semasa log masuk.

<details><summary>Jawapan</summary>

Kunci dibakukan semasa mencari, tetapi tidak semasa memasukkan. Akaun itu disimpan di bawah `"Siti@example.com"`, tetapi carian sentiasa meminta `"siti@example.com"`. Satu fungsi `kunci()`, digunakan di semua tempat, dan bakukan data yang sudah tersimpan.
</details>

**4. Betulkan.** `let harga = m.get(&kod).copied().unwrap_or(0);` dalam pengiraan bil. Kod yang tersalah eja memberi barang percuma.

<details><summary>Jawapan</summary>

`let harga = m.get(&kod).copied().ok_or_else(|| format!("kod tidak dikenali: {kod}"))?;`. Di sini tiada **bukan** sifar.
</details>

**5. Terangkan.** Kenapa kunci tidak boleh diubah melalui `iter_mut()`?

<details><summary>Jawapan</summary>

Tempat item ditentukan oleh hash kuncinya. Jika kunci berubah di tempatnya, item itu berada di tempat kunci yang lama, dan carian dengan kunci baru tidak akan menemuinya. `iter_mut` memberi `(&K, &mut V)`: hanya nilai yang boleh diubah.
</details>

**6. Senario.** Laman web anda menyimpan cache halaman dalam `HashMap<String, String>` dengan URL sebagai kunci. Selepas seminggu, server kehabisan ingatan. Kenapa, dan apa lagi yang mungkin salah?

<details><summary>Jawapan</summary>

Setiap URL yang berbeza, termasuk `?x=1`, `?x=2`, …, ialah kunci baru, dan tiada apa yang pernah dibuang. Sesiapa sahaja boleh mengisinya. Hadkan saiz, beri masa luput, dan bakukan URL. Dan jika halaman berbeza bagi setiap pengguna, URL sahaja bukan kunci yang
lengkap: seorang pengguna akan melihat halaman pengguna lain.
</details>

---

# 📌 Intipati

- **Kunci ialah identiti.** Bakukan teks dengan satu fungsi, di setiap pintu.
- Tiada bukan sifar. `get` memberitahu bezanya; `unwrap_or(0)` memadamkannya.
- `insert` menimpa, dan memulangkan yang lama.
- `entry` mencari sekali: kira, kumpul, atau tolak pendua.
- Semak semuanya, kemudian ubah.
- Lambat? Ukur, `with_capacity`, dan akhir sekali hasher.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [HashSet](hashsets.md) | **Seterusnya:** kunci sahaja, tanpa nilai |
| [Collections](collection.md) | `BTreeMap`, dan dua collection yang selaras |
| [Teknik Array PHP → Rust](array_techniques.md) | Gabung, kumpul, susun ikut nilai |
| [Derive](derive_guide.md) | `Hash` dan `Eq` untuk jenis sendiri |
| [Redis](redis_integration.md) | Cache yang luput dan dikongsi |

---

# 📋 Rujukan Pantas: HashMap

| Mahu | Tulis | Hasil |
|---|---|---|
| baca | `m.get(k)` | `Option<&V>` |
| ubah | `m.get_mut(k)` | `Option<&mut V>` |
| masukkan atau ganti | `m.insert(k, v)` | `Option<V>`, yang lama |
| buang | `m.remove(k)` | `Option<V>` |
| ada atau tidak | `m.contains_key(k)` | `bool` |
| kira | `*m.entry(k).or_insert(0) += 1` | |
| kumpul | `m.entry(k).or_default().push(v)` | |
| tolak pendua | `match m.entry(k) { Occupied … Vacant … }` | |
| ubah semua nilai | `for v in m.values_mut()` | |
| tapis | `m.retain(\|k, v\| …)` | |
| daripada dua `Vec` | `a.into_iter().zip(b).collect()` | semak panjangnya dahulu |
| tersusun untuk dicetak | `let mut v: Vec<_> = m.iter().collect(); v.sort();` | |

---

*Tiga orang mengundi Nasi Lemak. Peta itu hanya mendengar ejaan mereka.* 🦀
