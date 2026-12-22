# 🔀 Teknik Array PHP → Rust: Terjemah Maksud

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Collections: Peta Besar](collection.md), [Vector](vector.md), [Array](array.md)
>
> 🎯 **Anda akan boleh:**
> - kenal pasti janji tersembunyi fungsi `array_*` PHP: kunci, susunan, dan yang ganjil
> - ambil lajur, susun ikut beberapa kunci, dan kumpulkan data berbentuk jadual
> - pilih cara gabungan yang betul, supaya tetapan pengguna tidak ditimpa
> - bina pokok daripada baris `id`/`induk`, dan kesan baris yang tercicir
> - baca dan betulkan 5 ralat pemprosesan data yang paling biasa
>
> ➡️ **Seterusnya:** [HashMap](hashmap.md) · 🔗 **Berkaitan:** [Cheat Sheet (PHP → Rust)](cheat-sheet.md), [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md)
<!-- meta:end -->

> Bab ini tentang **memproses data berbentuk jadual** apabila anda datang daripada PHP: lajur, susunan berbilang kunci, gabungan, data bersarang, dan pokok.
> Mencari satu fungsi? → [Cheat Sheet](cheat-sheet.md). Kaedah iterator → [Closures & Iterators](closures_iterators.md). Entry API → [HashMap](hashmap.md).
> Perbezaan PHP yang lain → [Thinking in Rust](thinking_in_rust_from_php.md).
>
> Setiap blok PHP dijalankan dengan PHP 8.3, dan setiap blok Rust dengan rustc 1.100.1 (edition 2024). Laluan fail dalam mesej dipendekkan.

---

## 🎬 Senario: Siti Datang Dahulu, Dilayan Terakhir

Giliran kaunter. Siti menekan butang dua kali, jadi namanya muncul dua kali. Kod PHP lama:

```php
<?php
$giliran = ["Siti", "Ali", "Siti", "Mei"];
echo implode(", ", array_unique($giliran)), "\n";
```

```text
Siti, Ali, Mei
```

Anda mencari "array_unique in Rust", dan banyak jadual padanan memberi jawapan ini:

```rust
fn main() {
    let mut giliran = vec!["Siti", "Ali", "Siti", "Mei"];
    giliran.sort();
    giliran.dedup();
    println!("{}", giliran.join(", "));
}
```

```text
Ali, Mei, Siti
```

Tiada pendua. Tiada ralat. Dan Siti, yang sampai dahulu, kini dilayan terakhir.

`dedup` hanya membuang pendua yang **bersebelahan**, jadi `sort` diperlukan, dan `sort` memusnahkan giliran. Nama fungsinya sepadan. **Janjinya** tidak: `array_unique` juga mengekalkan susunan, dan tiada siapa
menulisnya dalam jadual itu.

Terjemah janji itu:

```rust
use std::collections::HashSet;

fn main() {
    let mut giliran = vec!["Siti", "Ali", "Siti", "Mei"];
    let mut nampak = HashSet::new();
    giliran.retain(|nama| nampak.insert(*nama)); // true hanya pada kali pertama
    println!("{}", giliran.join(", "));
}
```

```text
Siti, Ali, Mei
```

**Terjemah maksud, bukan nama fungsi.**

## 🤔 Fikir Dulu

1. `array_merge($lalai, $pengguna)`: siapa menang apabila kunci sama? Bagaimana pula `$lalai + $pengguna`?
2. `array_combine` menerima tiga kunci dan dua nilai. Apa yang berlaku? Apa yang `zip` lakukan?
3. Anda membina menu daripada jadual `id`, `induk_id`. Satu baris menunjuk ke induk yang sudah dipadam. Di mana ia muncul?

<details>
<summary>💡 Petunjuk</summary>

1. Bertentangan. [Bab 5](#bab-5-gabung--empat-cara-empat-jawapan-).
2. PHP menolak; `zip` diam. [Bab 1](#bab-1-tiga-soalan-).
3. Tidak di mana-mana. [Bab 7](#bab-7-baris-rata-menjadi-pokok-).
</details>

## 🗺️ Visual: Apa yang Dibawa oleh Array PHP

```text
$a = [3 => "Siti", 1 => "Ali"]

   ┌─ kunci ────┐ ┌─ nilai ─┐
   │ 3          │ │ "Siti"  │  ▲
   │ 1          │ │ "Ali"   │  │ susunan masuk
   └────────────┘ └─────────┘  ▼

Rust: anda memilih yang mana disimpan
   Vec<T>                 nilai + susunan           (kunci hilang)
   HashMap<K, V>          kunci + nilai             (susunan hilang)
   BTreeMap<K, V>         kunci + nilai             (susunan ikut KUNCI)
   Vec<(K, V)>            ketiga-tiganya            (carian perlahan)
```

## 🧾 Analogi: Pindah Rumah

Syarikat pemindah yang teliti melabel kotak, mengekalkan susunan rak buku, dan membuang yang pecah tanpa memberitahu. Anda tidak pernah memintanya. Apabila anda pindah sendiri kali ini, tiada satu pun
berlaku melainkan anda melakukannya. Itu lebih banyak kerja, dan kali ini anda tahu apa yang pecah.

---

## Peta Pembelajaran

```text
Bab 1  → Tiga soalan sebelum menterjemah
Bab 2  → Lajur: array_column dan array_map
Bab 3  → Susun ikut beberapa lajur
Bab 4  → Kumpul
Bab 5  → Gabung: empat cara, empat jawapan
Bab 6  → Data bersarang
Bab 7  → Baris rata menjadi pokok
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Menu Laman
```

---

# BAB 1: Tiga Soalan ❓

Sebelum menterjemah mana-mana `array_*`, tanya:

1. **Kunci:** adakah kod selepas ini menggunakan kuncinya?
2. **Susunan:** adakah susunannya bermakna?
3. **Yang ganjil:** apa berlaku kepada yang berulang, yang tiada, atau yang tidak sama panjang?

| PHP | Apa yang ia buat tanpa memberitahu | Rust yang nampak sama | Yang betul |
|---|---|---|---|
| `array_unique($a)` | kekalkan yang pertama, susunan, **dan kunci** (0, 1, 3: JSON menjadi object) | `sort()` + `dedup()`: susunan hilang | `HashSet` + `retain` |
| `array_combine($k, $v)` | panjang berbeza: `ValueError` | `k.zip(v)`: **berhenti senyap** pada yang pendek | semak `len()` dahulu |
| `array_map($f, $peta)` | kunci kekal | `.map()` pada `Vec`: tiada kunci | `.map(\|(k, v)\| (k, f(v)))` pada map |
| `array_flip(["a", "b", "a"])` | `{"a":2,"b":1}`: yang terakhir menang | `collect` ke map: sama | sama; adakah anda mahu itu? |
| `array_sum(["5", "3 kg"])` | `8`, dengan amaran | `"3 kg".parse::<i64>()`: `Err` | kendalikan `Err` |

`array_slice`, `array_shift`, dan kunci yang ditinggalkan `array_filter`: [Nampak Sama, Tetapi Tidak](thinking_in_rust_from_php.md#bab-10-nampak-sama-tetapi-tidak-).

Baris kedua dalam kod:

```rust
fn main() {
    let lajur = ["nama", "emel", "jabatan"];
    let nilai = ["Siti", "IT"]; // emel tertinggal

    for (l, n) in lajur.iter().zip(nilai) {
        println!("{l} = {n}");
    }
}
```

```text
nama = Siti
emel = IT
```

Emel Siti ialah "IT", dan jabatannya hilang. PHP akan membaling `ValueError` di sini. Kali ini PHP yang lebih tegas.

---

# BAB 2: Lajur — array_column dan array_map 📊

Array bersarang dengan medan yang tetap ialah `Vec<struct>`. ([Kenapa bukan `HashMap`?](thinking_in_rust_from_php.md#bab-4-satu-array--empat-jenis-))

```php
<?php
$staf = [
    ["nama" => "Siti", "umur" => 30, "emel" => "siti@example.com"],
    ["nama" => "Ali",  "umur" => 28],
    ["nama" => "Mei",  "umur" => 40, "emel" => null],
];
echo json_encode(array_column($staf, "umur")), "\n";
echo json_encode(array_column($staf, "emel")), "\n";
echo json_encode(array_column($staf, "umur", "nama")), "\n";
```

```text
[30,28,40]
["siti@example.com",null]
{"Siti":30,"Ali":28,"Mei":40}
```

Lihat baris kedua: tiga orang, dua hasil. Ali tiada medan `emel`, jadi ia **dilangkau**. Mei ada `null`, jadi ia **kekal**. Rust bertanya apa yang anda mahu:

```rust
use std::collections::BTreeMap;

struct Staf {
    nama: String,
    umur: u32,
    emel: Option<String>,
}

fn main() {
    let staf = vec![
        Staf { nama: "Siti".to_string(), umur: 30, emel: Some("siti@example.com".to_string()) },
        Staf { nama: "Ali".to_string(), umur: 28, emel: None },
        Staf { nama: "Mei".to_string(), umur: 40, emel: None },
    ];

    // map: satu masuk, satu keluar. collect: kumpulkan ke dalam jenis di kiri.
    let umur: Vec<u32> = staf.iter().map(|s| s.umur).collect();
    println!("{umur:?}");

    // filter_map: buang yang None
    let emel: Vec<&str> = staf.iter().filter_map(|s| s.emel.as_deref()).collect();
    println!("{emel:?}");

    // Pasangan (kunci, nilai) boleh dikumpul ke dalam map
    let ikut_nama: BTreeMap<&str, u32> = staf.iter().map(|s| (s.nama.as_str(), s.umur)).collect();
    println!("{ikut_nama:?}");
}
```

```text
[30, 28, 40]
["siti@example.com"]
{"Ali": 28, "Mei": 40, "Siti": 30}
```

**Emel Mei?** PHP mengekalkan `null` Mei; hasil Rust tiada langsung. `Option` tidak membezakan "medan tiada" (Ali) daripada "medan `null`" (Mei): kedua-duanya `None`, dan `filter_map` membuang kedua-duanya.
Mahu satu tempat bagi setiap orang? `.map(|s| s.emel.as_deref())` memberi `Vec<Option<&str>>` dengan tiga item.

⚠️ **Dua orang bernama Ali?** Kedua-dua bahasa mengekalkan yang **terakhir**, senyap. Indekskan mengikut sesuatu yang unik (`id`), atau semak semasa memasukkan: `insert` memulangkan `Some(lama)` apabila kunci itu sudah ada.

## array_map: Baru, atau di Tempatnya?

`array_map` PHP sentiasa membina array baru. Rust memberi pilihan:

```rust
struct Barang {
    nama: String,
    sen: i64,
}

struct Label {
    nama: String,
    harga: String,
}

fn main() {
    let mut barang = vec![
        Barang { nama: "Teh".to_string(), sen: 250 },
        Barang { nama: "Kopi".to_string(), sen: 320 },
    ];

    // Bentuk sama, nilai berubah: ubah di tempatnya
    for b in &mut barang {
        b.sen += 10;
    }

    // Bentuk lain: bina yang baru. into_iter mengambil, jadi nama dipindahkan, tidak disalin.
    let label: Vec<Label> = barang
        .into_iter()
        .map(|b| Label { nama: b.nama, harga: format!("{} sen", b.sen) })
        .collect();
    for l in &label {
        println!("{}: {}", l.nama, l.harga);
    }
}
```

```text
Teh: 260 sen
Kopi: 330 sen
```

---

# BAB 3: Susun Ikut Beberapa Lajur 🔀

Jabatan menaik, kemudian umur **menurun**. PHP membandingkan dua array:

```php
<?php
$staf = [["Siti", "IT", 30], ["Ali", "HR", 28], ["Mei", "IT", 40]];
usort($staf, fn($a, $b) => [$a[1], $b[2]] <=> [$b[1], $a[2]]);
echo json_encode($staf), "\n";
```

```text
[["Ali","HR",28],["Mei","IT",40],["Siti","IT",30]]
```

Rust: bandingkan yang pertama; `then_with` hanya bertanya yang kedua apabila seri.

```rust
fn main() {
    let mut staf = vec![("Siti", "IT", 30), ("Ali", "HR", 28), ("Mei", "IT", 40)];

    staf.sort_by(|a, b| {
        a.1.cmp(b.1) //                   jabatan: a dahulu = menaik
            .then_with(|| b.2.cmp(&a.2)) // umur:    b dahulu = menurun
    });
    println!("{staf:?}");
}
```

```text
[("Ali", "HR", 28), ("Mei", "IT", 40), ("Siti", "IT", 30)]
```

⚠️ `<=>` PHP membandingkan teks angka sebagai **nombor**: `"10" <=> "9"` ialah 1. `cmp` pada `&str` meletakkan `"10"` dahulu. Tukar kepada nombor sebelum menyusun ([lagi](thinking_in_rust_from_php.md#bab-10-nampak-sama-tetapi-tidak-)).

Ini juga jawapan untuk `array_multisort`, tanpa mengeluarkan lajur dahulu. Untuk satu kunci, `sort_by_key` lebih pendek; untuk `f64`, `total_cmp`. Kedua-duanya dalam [Vector](vector.md#bab-7-susun-dan-cari-).

## uasort: Susun Map Mengikut Nilai

Map Rust tidak boleh "disusun mengikut nilai": susunannya bukan milik anda. Keluarkan pasangannya:

```rust
use std::collections::HashMap;

fn main() {
    let markah = HashMap::from([("E001", 92), ("E002", 88), ("E003", 95), ("E004", 92)]);

    let mut senarai: Vec<(&str, i32)> = markah.into_iter().collect();
    senarai.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(b.0)));
    println!("{senarai:?}");
}
```

```text
[("E003", 95), ("E001", 92), ("E004", 92), ("E002", 88)]
```

- **Jangan** kumpulkan semula ke `HashMap`: susunan yang baru anda buat akan hilang. Kekalkan `Vec`.
- Kunci kedua (`a.0`) penting. Tanpanya, E001 dan E004 yang seri boleh bertukar tempat setiap kali program dijalankan, kerana `HashMap` memberi mereka dalam susunan rawak.
- `ksort`? Guna `BTreeMap` dari awal.

---

# BAB 4: Kumpul 🗂️

`$hasil[$s["jabatan"]][] = $s;` mencipta kumpulan apabila ia belum wujud. `entry(…).or_default()` melakukan perkara yang sama, secara terang:

```rust
use std::collections::BTreeMap;

fn main() {
    let staf = [("Siti", "IT", 30), ("Ali", "HR", 28), ("Mei", "IT", 40)];

    let mut kumpulan: BTreeMap<&str, Vec<&str>> = BTreeMap::new();
    let mut jumlah_umur: BTreeMap<&str, u32> = BTreeMap::new();
    for (nama, jabatan, umur) in staf {
        kumpulan.entry(jabatan).or_default().push(nama);
        *jumlah_umur.entry(jabatan).or_default() += umur;
    }

    for (jabatan, ahli) in &kumpulan {
        let purata = jumlah_umur[jabatan] / ahli.len() as u32;
        println!("{jabatan}: {ahli:?}, purata umur {purata}");
    }
}
```

```text
HR: ["Ali"], purata umur 28
IT: ["Siti", "Mei"], purata umur 35
```

Soalan kedua daripada Bab 1: PHP mengeluarkan IT dahulu, kerana Siti yang pertama. `BTreeMap` memberi susunan abjad; `HashMap` memberi susunan rawak. Untuk laporan, abjad selalunya lebih baik. Jika susunan
masuk memang diperlukan: `Vec<(kunci, kumpulan)>`, atau crate `indexmap`.

Lagi tentang `entry`: [HashMap](hashmap.md#bab-5-entry-api--pattern-paling-power-).

---

# BAB 5: Gabung — Empat Cara, Empat Jawapan 🔗

```php
<?php
$lalai    = ["host" => "localhost", "port" => 3306];
$pengguna = ["host" => "db.example.com"];
echo json_encode(array_merge($lalai, $pengguna)), "\n";
echo json_encode($lalai + $pengguna), "\n";
echo json_encode(array_merge_recursive($lalai, $pengguna)), "\n";
echo json_encode(array_merge([5 => "a"], [5 => "b"])), "\n";
```

```text
{"host":"db.example.com","port":3306}
{"host":"localhost","port":3306}
{"host":["localhost","db.example.com"],"port":3306}
["a","b"]
```

Baris ketiga selalunya mengejutkan orang. `array_merge_recursive` tidak menggantikan: ia **mengumpulkan** kedua-duanya. `host` kini array, dan sambungan database gagal di tempat lain.

| PHP | Siapa menang | Rust |
|---|---|---|
| `array_merge`, `array_replace` (kunci teks) | kanan | `a.extend(b)` |
| `+` | kiri | `a.entry(k).or_insert(v)` bagi setiap `(k, v)` dalam `b` |
| `array_merge` (senarai) | tiada; disambung | `a.extend(b)` pada `Vec` |
| `array_merge_recursive` | tiada; dikumpul | `BTreeMap<K, Vec<V>>` dan `push` |
| `array_replace_recursive` | kanan, pada **setiap aras** | gabung map dalaman satu demi satu |

```rust
use std::collections::BTreeMap;

fn main() {
    let lalai = BTreeMap::from([("host", "localhost"), ("port", "3306")]);
    let pengguna = BTreeMap::from([("host", "db.example.com")]);

    let mut kanan = lalai.clone();
    kanan.extend(pengguna.clone());
    println!("{kanan:?}");

    let mut kiri = lalai;
    for (k, v) in pengguna {
        kiri.entry(k).or_insert(v);
    }
    println!("{kiri:?}");
}
```

```text
{"host": "db.example.com", "port": "3306"}
{"host": "localhost", "port": "3306"}
```

⚠️ **`array_merge` dan `extend` hanya melihat aras pertama.** Jika lalai ialah `db: {host, port}` dan pengguna menulis `db: {host}`, seluruh `db` diganti, dan `port` hilang. Itulah tugas `array_replace_recursive`. Dalam Rust:
`a.entry(k).or_default().extend(v)` bagi setiap map dalaman.

Untuk konfigurasi sebenar, `struct` dengan medan `Option` lebih baik daripada map: kunci yang tersalah eja tidak dapat bersembunyi. Lihat [Config Management](config_management.md).

## 🧠 Brain Teaser

`a.extend(b)`: dengan `a` dan `b` sebagai `BTreeMap<i32, &str>`, kedua-duanya ada kunci `5`. Berapa item? Bagaimana dengan `array_merge([5 => "a"], [5 => "b"])`?

<details>
<summary>👀 Jawapan</summary>

Rust: **satu**, `{5: "b"}`. PHP: **dua**, `["a","b"]`, kerana `array_merge` menomborkan semula kunci **integer**. Jika kod PHP itu menggunakan `id` sebagai kunci, `array_merge` ialah bug di sana, dan
`extend` ialah versi yang betul.
</details>

---
# BAB 6: Data Bersarang 🪆

**Bentuknya diketahui?** `struct` di dalam `struct`. Tiada fungsi khas diperlukan: `array_walk_recursive` menjadi gelung biasa.

```rust
struct Zon {
    nama: String,
    jualan_sen: Vec<i64>, // satu setiap suku tahun
}

fn main() {
    let zon = vec![
        Zon { nama: "Utara".to_string(), jualan_sen: vec![1500, 1750] },
        Zon { nama: "Selatan".to_string(), jualan_sen: vec![1200, 1350] },
    ];
    for z in &zon {
        println!("{}: {}", z.nama, z.jualan_sen.iter().sum::<i64>());
    }
    // flat_map: semua suku daripada semua zon, sebagai satu aliran
    println!("semua: {}", zon.iter().flat_map(|z| &z.jualan_sen).sum::<i64>());
}
```

```text
Utara: 3250
Selatan: 2550
semua: 5800
```

**Bentuknya memang tidak diketahui?** (JSON daripada orang lain.) `serde_json::Value` ialah `enum` dengan setiap kemungkinan, dan fungsi rekursif anda ialah satu `match`. Tambah `serde_json = "1"` ke
`Cargo.toml`:

```rust
use serde_json::{Value, json};

/// {"db": {"host": "x"}} → ("db.host", "x")
fn ratakan(nilai: &Value, laluan: &str, hasil: &mut Vec<(String, String)>) {
    match nilai {
        Value::Object(peta) if !peta.is_empty() => {
            for (kunci, anak) in peta {
                let baru = if laluan.is_empty() { kunci.clone() } else { format!("{laluan}.{kunci}") };
                ratakan(anak, &baru, hasil);
            }
        }
        Value::String(teks) => hasil.push((laluan.to_string(), teks.clone())),
        lain => hasil.push((laluan.to_string(), lain.to_string())), // nombor, bool, null, senarai, {}
    }
}

fn main() {
    let tetapan = json!({"db": {"host": "db.example.com", "port": 3306, "opsyen": {}}, "zon": ["U", "S"]});
    let mut hasil = Vec::new();
    ratakan(&tetapan, "", &mut hasil);
    for (k, v) in hasil {
        println!("{k} = {v}");
    }
}
```

```text
db.host = db.example.com
db.opsyen = {}
db.port = 3306
zon = ["U","S"]
```

Dua perangkap yang dikendalikan di atas:

- `Value::String(…).to_string()` memberi JSON, iaitu **dengan tanda petik**: `"db.example.com"`. Sebab itu ada cabang `String`.
- Objek kosong tidak mempunyai anak. Tanpa `if !peta.is_empty()`, `opsyen` hilang.

Dan satu perbezaan: kunci keluar mengikut abjad. Secara lalai, `serde_json` tidak menyimpan susunan asal (ciri `preserve_order` menyimpannya). PHP menyimpannya.

Lagi: [Serde](serde.md).

---

# BAB 7: Baris Rata Menjadi Pokok 🌳

Ulasan berbalas, menu, carta organisasi: jadual dengan `id` dan `induk`. Fungsi rekursif ini ialah terjemahan terus daripada `buildTree` yang ada di mana-mana dalam PHP:

```rust
struct Baris {
    id: u32,
    induk: Option<u32>, // NULL dalam jadual
    teks: &'static str,
}

struct Nod {
    teks: &'static str,
    anak: Vec<Nod>,
}

fn bina(baris: &[Baris], induk: Option<u32>) -> Vec<Nod> {
    let mut hasil = Vec::new();
    for b in baris {
        if b.induk == induk {
            hasil.push(Nod { teks: b.teks, anak: bina(baris, Some(b.id)) });
        }
    }
    hasil
}

/// Cetak pokok, dan pulangkan bilangan nod di dalamnya.
fn cetak(nod: &[Nod], aras: usize) -> usize {
    let mut bilangan = 0;
    for n in nod {
        println!("{}- {}", "  ".repeat(aras), n.teks);
        bilangan += 1 + cetak(&n.anak, aras + 1);
    }
    bilangan
}

fn main() {
    let baris = [
        Baris { id: 1, induk: None, teks: "Bila kaunter dibuka?" },
        Baris { id: 2, induk: Some(1), teks: "Pukul 8" },
        Baris { id: 3, induk: Some(99), teks: "Terima kasih" }, // 99 sudah dipadam
        Baris { id: 4, induk: Some(5), teks: "Setuju" }, //        4 ↔ 5
        Baris { id: 5, induk: Some(4), teks: "Saya juga" },
    ];
    let bilangan = cetak(&bina(&baris, None), 0);
    println!("{} baris masuk, {bilangan} dalam pokok", baris.len());
}
```

```text
- Bila kaunter dibuka?
  - Pukul 8
5 baris masuk, 2 dalam pokok
```

Tiga ulasan lenyap. Rekursi bermula di akar dan hanya mengikut anak, jadi ia **tidak pernah melihat**:

- **Anak yatim** (3): induknya tidak wujud.
- **Kitaran** (4 dan 5): masing-masing menunggu yang lain diletakkan dahulu.

Versi PHP berkelakuan sama. Dan jika anda memulakannya **di dalam** kitaran, `bina(&baris, Some(4))`, ia tidak pernah berhenti: `thread 'main' has overflowed its stack`.

**Kira yang masuk dan yang keluar.** Jika tidak sama, laporkan. (Dalam database, `FOREIGN KEY` menghalang anak yatim, tetapi bukan kitaran.) Anda akan melakukannya dalam makmal.

**Laju?** `bina` melihat semua baris bagi setiap nod: 1000 baris, sejuta semakan. Untuk jadual besar, kumpulkan dahulu mengikut induk ke dalam `HashMap<Option<u32>, Vec<usize>>`, seperti Bab 4.

---

# 🔬 Di Bawah Tabir

1. **PHP tidak menyalin array apabila anda menghantarnya.** Ia *copy-on-write*: salinan dibuat hanya apabila salah satu diubah. Menghantar 200,000 nombor ke fungsi yang membaca memerlukan 0 bait tambahan (diukur).
   `&[T]` Rust juga tidak menyalin, tetapi atas sebab lain: compiler menjamin tiada siapa mengubahnya.
2. **`&$a` PHP bukan `&a` Rust.** Yang PHP boleh mengubah. Padanannya ialah `&mut a`.
3. **Rantai iterator berjalan sekali.** `.filter(…).map(…)` memproses satu item sepenuhnya, kemudian yang seterusnya. `array_map(…, array_filter(…))` membina array penuh di tengah-tengah.
4. **Kunci array PHP bertukar jenis.** `"7"` menjadi `7`, `true` menjadi `1`, tetapi `"07"` kekal teks. Kunci Rust kekal seperti yang anda beri.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: baris campuran

```rust,compile_fail,E0308
fn main() {
    let staf = vec!["Siti", 30];
    println!("{staf:?}");
}
```

```text
error[E0308]: mismatched types
2 |     let staf = vec!["Siti", 30];
  |                             ^^ expected `&str`, found integer
help: replace the comma with a semicolon to create a vector
2 +     let staf = vec!["Siti"; 30];
```

**Kenapa:** satu `Vec`, satu jenis. ⚠️ **Jangan ikut cadangan itu.** `vec!["Siti"; 30]` ialah tiga puluh Siti. **Betulkan:** ini satu rekod, jadi `struct Staf { nama, umur }`, atau tuple `("Siti", 30)`.

## Ralat 2: pembanding yang memulangkan `bool`

```rust,compile_fail,E0308
fn main() {
    let mut umur = vec![30, 28, 40];
    umur.sort_by(|a, b| a > b);
    println!("{umur:?}");
}
```

```text
error[E0308]: mismatched types
3 |     umur.sort_by(|a, b| a > b);
  |                         ^^^^^ expected `Ordering`, found `bool`
```

**Kenapa:** `bool` tidak dapat menyatakan "sama". PHP menerimanya, dengan `Deprecated: usort(): Returning bool from comparison function is deprecated`. **Betulkan:** `a.cmp(b)`, iaitu `<=>` Rust.

## Ralat 3: mengumpul yang dipinjam

```rust,compile_fail,E0308
use std::collections::HashMap;

struct Staf {
    nama: String,
    jabatan: String,
}

fn kumpul(staf: &[Staf]) -> HashMap<String, Vec<Staf>> {
    let mut hasil: HashMap<String, Vec<Staf>> = HashMap::new();
    for s in staf {
        hasil.entry(s.jabatan.clone()).or_default().push(s);
    }
    hasil
}

fn main() {
    let staf = [Staf { nama: "Siti".to_string(), jabatan: "IT".to_string() }];
    println!("{} {}", kumpul(&staf).len(), staf[0].nama);
}
```

```text
error[E0308]: mismatched types
 11 |         hasil.entry(s.jabatan.clone()).or_default().push(s);
    |                                                     ---- ^ expected `Staf`, found `&Staf`
```

**Kenapa:** fungsi ini meminjam staf, jadi ia tidak boleh memberikannya. **Betulkan:** kumpulkan rujukan, `HashMap<&str, Vec<&Staf>>`. Ini selalunya yang anda mahu: tiada salinan. Atau ambil pemilikan, `staf: Vec<Staf>`.

## Ralat 4: nilai tanpa kunci

```rust,compile_fail,E0277
use std::collections::HashMap;

struct Staf {
    nama: String,
    umur: u32,
}

fn main() {
    let staf = vec![Staf { nama: "Siti".to_string(), umur: 30 }];
    let ikut_nama: HashMap<&str, u32> = staf.iter().map(|s| s.umur).collect();
    println!("{:?} {}", ikut_nama, staf[0].nama);
}
```

```text
error[E0277]: a value of type `HashMap<&str, u32>` cannot be built from an iterator over elements of type `u32`
     = help: for that trait implementation, expected `(&str, u32)`, found `u32`
```

**Kenapa:** `array_column($staf, "umur")`, dan anda terlupa argumen ketiga. **Betulkan:** `.map(|s| (s.nama.as_str(), s.umur))`. Baris `help` memberitahu bentuk yang ditunggu.

## Ralat 5: mengubah melalui `&`

```rust,compile_fail,E0594
struct Staf {
    umur: u32,
}

fn main() {
    let staf = vec![Staf { umur: 30 }, Staf { umur: 28 }];
    for s in &staf {
        s.umur += 1;
    }
    println!("{}", staf[0].umur);
}
```

```text
error[E0594]: cannot assign to `s.umur`, which is behind a `&` reference
7 |     for s in &staf {
  |              ----- this iterator yields `&` references
help: use a mutable iterator instead
7 |     for s in &mut staf {
  |               +++
```

**Kenapa:** `&` membaca sahaja. **Betulkan:** `&mut staf`, **dan** `let mut staf`. Cadangan itu hanya menyebut yang pertama. Dalam PHP, `foreach ($staf as $s) { $s["umur"]++; }` berjalan tanpa ralat, dan tidak mengubah
apa-apa.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …saya guna `yield` untuk fail besar? | Pulangkan `impl Iterator`, atau lalui `BufReader::lines()`: [File Operations](file_operations.md). Jangan buang baris yang rosak dengan `.ok()`; kira, atau hentikan. |
| …saya perlukan "deep copy"? | `#[derive(Clone)]` dan `.clone()`. Tiada `json_decode(json_encode(…))`. |
| …saya mahu menetapkan `$c["db"]["timeout"] = 30` pada JSON? | `c["db"]["timeout"] = json!(30)` mencipta laluannya. Jika `db` ialah teks, ia **panic**; PHP membaling ralat. |
| …saya mahu purata satu lajur? | Semak kosong dahulu. `0 / 0` integer panic; `f64` memberi `NaN`. |
| …saya mahu memproses tiga lajur daripada CSV? | [CSV](csv_manipulation.md) memetakannya terus kepada `struct`. |

---

# 🏗️ Makmal: Menu Laman

Satu fail PHP sudah diterjemah ke Rust, satu fungsi demi satu fungsi. Ia compile tanpa amaran, `clippy` diam, dan lima janji hilang di tengah jalan.

## Kod Permulaan

`cargo new menu`, kemudian ganti `src/main.rs`:

```rust
use std::collections::BTreeMap;

struct Baris {
    id: u32,
    induk: Option<u32>, // None: peringkat paling atas
    slug: String,
    turutan: u32,
}

struct Menu {
    teks: Vec<String>,
    tercicir: Vec<u32>, // id yang tidak dapat diletakkan
}

/// array_unique
fn unik(tag: &[&str]) -> Vec<String> {
    let mut hasil: Vec<String> = tag.iter().map(|t| t.to_string()).collect();
    hasil.sort();
    hasil.dedup();
    hasil
}

/// array_column($baris, 'id', 'slug')
fn ikut_slug(baris: &[Baris]) -> Result<BTreeMap<String, u32>, String> {
    let mut hasil = BTreeMap::new();
    for b in baris {
        hasil.insert(b.slug.clone(), b.id);
    }
    Ok(hasil)
}

/// array_merge($lalai, $pengguna)
fn tetapan(lalai: &[(&str, &str)], pengguna: &[(&str, &str)]) -> BTreeMap<String, String> {
    let mut hasil = BTreeMap::new();
    for (k, v) in pengguna {
        hasil.insert(k.to_string(), v.to_string());
    }
    for (k, v) in lalai {
        hasil.insert(k.to_string(), v.to_string());
    }
    hasil
}

/// Tambah semua anak `induk`, dan anak kepada anak itu, ke dalam `teks`.
fn isi(baris: &[&Baris], induk: Option<u32>, aras: usize, teks: &mut Vec<String>) {
    for b in baris {
        if b.induk == induk {
            teks.push(format!("{}{}", "  ".repeat(aras), b.slug));
            isi(baris, Some(b.id), aras + 1, teks);
        }
    }
}

fn menu(baris: &[Baris]) -> Menu {
    let mut susunan: Vec<&Baris> = baris.iter().collect();
    susunan.sort_by_key(|b| b.turutan);

    let mut teks = Vec::new();
    isi(&susunan, None, 0, &mut teks);
    Menu { teks, tercicir: Vec::new() }
}

fn b(id: u32, induk: Option<u32>, slug: &str, turutan: u32) -> Baris {
    Baris { id, induk, slug: slug.to_string(), turutan }
}

fn main() {
    println!("{:?}", unik(&["penting", "borang", "penting", "awam"]));
    println!("{:?}", tetapan(&[("bahasa", "ms"), ("tema", "cerah")], &[("tema", "gelap")]));

    let baris = [
        b(1, None, "utama", 1),
        b(2, None, "servis", 2),
        b(3, Some(2), "lesen", 1),
        b(4, Some(2), "aduan", 1),
        b(5, Some(3), "baharu", 1),
        b(6, Some(99), "arkib", 1), // induk 99 sudah dipadam
        b(7, Some(8), "faq", 1),    // 7 dan 8 menunjuk sesama sendiri
        b(8, Some(7), "bantuan", 1),
    ];
    let m = menu(&baris);
    println!("{}", m.teks.join("\n"));
    println!("tercicir: {:?}", m.tercicir);

    match ikut_slug(&[b(1, None, "utama", 1), b(9, None, "utama", 2)]) {
        Ok(peta) => println!("indeks: {peta:?}"),
        Err(sebab) => println!("ditolak: {sebab}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn menu_bersarang() {
        let m = menu(&[b(1, None, "a", 1), b(2, Some(1), "b", 1), b(3, Some(2), "c", 1), b(4, None, "d", 2)]);
        assert_eq!(m.teks, ["a", "  b", "    c", "d"]);
    }

    #[test]
    fn slug_yang_berlainan() {
        let peta = ikut_slug(&[b(1, None, "a", 1), b(2, None, "b", 1)]).unwrap();
        assert_eq!(peta["b"], 2);
    }

    #[test]
    fn tetapan_tanpa_konflik() {
        let t = tetapan(&[("bahasa", "ms")], &[("tema", "gelap")]);
        assert_eq!((t.len(), t["bahasa"].as_str()), (2, "ms"));
    }

    #[test]
    fn unik_kekalkan_susunan() {
        assert_eq!(unik(&["z", "a", "z", "m"]), ["z", "a", "m"]);
    }

    #[test]
    fn slug_berulang_ditolak() {
        let hasil = ikut_slug(&[b(1, None, "a", 1), b(2, None, "a", 1)]);
        assert_eq!(hasil, Err("slug berulang: a (id 1 dan 2)".to_string()));
    }

    #[test]
    fn pengguna_mengatasi_lalai() {
        let t = tetapan(&[("tema", "cerah")], &[("tema", "gelap")]);
        assert_eq!(t["tema"], "gelap");
    }

    #[test]
    fn turutan_sama_ikut_slug() {
        let m = menu(&[b(1, None, "z", 1), b(2, None, "a", 1), b(3, None, "m", 0)]);
        assert_eq!(m.teks, ["m", "a", "z"]);
    }

    #[test]
    fn yang_tercicir_dilaporkan() {
        let m = menu(&[b(1, None, "a", 1), b(2, Some(99), "b", 1), b(3, Some(4), "c", 1), b(4, Some(3), "d", 1)]);
        assert_eq!(m.teks, ["a"]);
        assert_eq!(m.tercicir, [2, 3, 4]);
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal.

## Tugasan

1. **`unik`**: susunan pertama mesti kekal.
2. **`ikut_slug`**: dua halaman dengan slug yang sama. Tolak dengan `slug berulang: … (id … dan …)`.
3. **`tetapan`**: siapa patut menang?
4. **`menu`**: turutan yang sama disusun mengikut slug.
5. **`menu`**: laporkan `id` yang tidak dapat diletakkan, mengikut susunan asal.

**Output yang dijangka:**

```text
["penting", "borang", "awam"]
{"bahasa": "ms", "tema": "gelap"}
utama
servis
  aduan
  lesen
    baharu
tercicir: [6, 7, 8]
ditolak: slug berulang: utama (id 1 dan 9)
```

<details>
<summary>💡 Petunjuk 1 — unik</summary>

Senario. `HashSet::insert` memulangkan `true` hanya pada kali pertama.
</details>

<details>
<summary>💡 Petunjuk 2 — ikut_slug</summary>

`insert` pada map memulangkan nilai **lama**: `if let Some(lama) = hasil.insert(…)`.
</details>

<details>
<summary>💡 Petunjuk 3 — tetapan</summary>

`insert` yang terakhir menang. Komen di atas fungsi itu memberitahu susunan yang betul.
</details>

<details>
<summary>💡 Petunjuk 4 — turutan</summary>

`sort_by_key` boleh memulangkan tuple. Slug boleh dipinjam di sini, kerana `susunan` berisi rujukan.
</details>

<details>
<summary>💡 Petunjuk 5 — tercicir</summary>

Biarkan `isi` mencatat setiap `id` yang diletakkannya dalam satu lagi `&mut Vec<u32>`. Selepas itu, cari baris yang tiada dalam catatan.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Baris `use` menjadi `use std::collections::{BTreeMap, HashSet};`. `Baris`, `Menu`, `b` dan `main` tidak berubah.

```rust,ignore
/// array_unique
fn unik(tag: &[&str]) -> Vec<String> {
    let mut nampak = HashSet::new();
    let mut hasil = Vec::new();
    for t in tag {
        if nampak.insert(*t) {
            hasil.push(t.to_string());
        }
    }
    hasil
}

/// array_column($baris, 'id', 'slug')
fn ikut_slug(baris: &[Baris]) -> Result<BTreeMap<String, u32>, String> {
    let mut hasil = BTreeMap::new();
    for b in baris {
        if let Some(lama) = hasil.insert(b.slug.clone(), b.id) {
            return Err(format!("slug berulang: {} (id {lama} dan {})", b.slug, b.id));
        }
    }
    Ok(hasil)
}

/// array_merge($lalai, $pengguna)
fn tetapan(lalai: &[(&str, &str)], pengguna: &[(&str, &str)]) -> BTreeMap<String, String> {
    let mut hasil = BTreeMap::new();
    for (k, v) in lalai.iter().chain(pengguna) {
        hasil.insert(k.to_string(), v.to_string());
    }
    hasil
}

/// Tambah semua anak `induk`, dan anak kepada anak itu, ke dalam `teks`.
fn isi(baris: &[&Baris], induk: Option<u32>, aras: usize, masuk: &mut Vec<u32>, teks: &mut Vec<String>) {
    for b in baris {
        if b.induk == induk {
            masuk.push(b.id);
            teks.push(format!("{}{}", "  ".repeat(aras), b.slug));
            isi(baris, Some(b.id), aras + 1, masuk, teks);
        }
    }
}

fn menu(baris: &[Baris]) -> Menu {
    let mut susunan: Vec<&Baris> = baris.iter().collect();
    susunan.sort_by_key(|b| (b.turutan, &b.slug));

    let (mut masuk, mut teks) = (Vec::new(), Vec::new());
    isi(&susunan, None, 0, &mut masuk, &mut teks);

    let mut tercicir = Vec::new();
    for b in baris {
        if !masuk.contains(&b.id) {
            tercicir.push(b.id);
        }
    }
    Menu { teks, tercicir }
}
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- `ikut_slug` sudah memulangkan `Result` dari awal, tetapi tidak pernah memulangkan `Err`. Jenis yang betul tidak membantu jika tiada siapa menyemak.
- `(b.turutan, &b.slug)`: setiap seri mesti ada pemecahnya. Tanpanya, menu bergantung pada susunan baris daripada database, dan `SELECT` tanpa `ORDER BY` tidak menjanjikan apa-apa.
- `tercicir` tidak membetulkan data. Ia memastikan seseorang tahu. Menu masih dipaparkan.
- `masuk.contains` melihat seluruh `Vec` setiap kali. Untuk menu, tidak mengapa. Untuk 100,000 ulasan, `HashSet`.
</details>

## 🏆 Cabaran

1. Bezakan anak yatim daripada kitaran dalam `tercicir`. (Adakah induknya wujud dalam jadual?)
2. Letakkan anak yatim di peringkat atas, di bawah tajuk "Lain-lain". Bila ini lebih baik daripada melaporkannya, dan bila lebih buruk?
3. Tulis semula `isi` tanpa melihat semua baris bagi setiap nod: kumpulkan mengikut induk dahulu.
4. Tulis `beza(lama, baru)` untuk dua `BTreeMap`: kunci yang ditambah, dibuang, dan bertukar nilai (`array_diff_assoc`, dua hala).

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Melihat induknya sahaja tidak cukup. Anak kepada anak yatim ada induk dalam jadual, tetapi ia bukan dalam kitaran. Jadi, naik sehingga rantai itu putus atau berulang:

```rust,ignore
use std::collections::HashMap;

#[derive(Debug, PartialEq)]
enum Sebab {
    Yatim,
    Kitaran,
}

/// Kenapa `id` ini tercicir? Hanya untuk `id` yang ada dalam `Menu::tercicir`.
fn sebab(baris: &[Baris], id: u32) -> Sebab {
    let induk: HashMap<u32, Option<u32>> = baris.iter().map(|b| (b.id, b.induk)).collect();
    let mut nampak = HashSet::new();
    let mut kini = id;
    while nampak.insert(kini) {
        match induk.get(&kini) {
            Some(Some(atas)) => kini = *atas,
            _ => return Sebab::Yatim, // rantai putus: `kini` tiada dalam jadual
        }
    }
    Sebab::Kitaran // kita pernah berada di sini
}
```

```rust,ignore
    #[test]
    fn yatim_atau_kitaran() {
        let baris = [
            b(2, Some(99), "a", 1),
            b(3, Some(2), "b", 1), // anak kepada anak yatim
            b(4, Some(5), "c", 1),
            b(5, Some(4), "d", 1),
            b(6, Some(4), "e", 1), // tergantung pada kitaran
            b(7, Some(7), "f", 1), // induknya diri sendiri
        ];
        for id in [2, 3] {
            assert_eq!(sebab(&baris, id), Sebab::Yatim, "id {id}");
        }
        for id in [4, 5, 6, 7] {
            assert_eq!(sebab(&baris, id), Sebab::Kitaran, "id {id}");
        }
    }
```

Bezanya penting kerana pembaikannya berbeza: anak yatim perlukan induk baru, kitaran perlukan satu pautan diputuskan. `nampak` ialah [brek yang sama](hashsets.md#bab-4-sudah-pernah-nampak-) seperti untuk pautan yang berpusing.

</details>

<details><summary>Jawapan 2</summary>

Dalam `menu`, selepas `isi` yang pertama:

```rust,ignore
    let ada: HashSet<u32> = baris.iter().map(|b| b.id).collect();
    let mut tajuk_ada = false;
    for b in &susunan {
        if b.induk.is_some_and(|p| !ada.contains(&p)) {
            if !tajuk_ada {
                teks.push("Lain-lain".to_string());
                tajuk_ada = true;
            }
            masuk.push(b.id);
            teks.push(format!("  {}", b.slug));
            isi(&susunan, Some(b.id), 2, &mut masuk, &mut teks);
        }
    }
```

Ujian `yang_tercicir_dilaporkan` kini berubah: `teks` menjadi `["a", "Lain-lain", "  b"]`, dan `tercicir` tinggal `[3, 4]`. Kitaran **mesti** kekal di situ. `isi` yang bermula di dalam kitaran tidak pernah berhenti.

- **Lebih baik** apabila isinya masih diperlukan dan pelawat mesti dapat sampai kepadanya, contohnya halaman bantuan yang kategorinya digabungkan.
- **Lebih buruk** apabila induk itu dibuang atau disembunyikan **dengan sengaja**. Halaman di bawahnya muncul semula di peringkat atas, di hadapan semua orang.

Dalam kedua-dua kes, catat `id` itu dalam log juga. Menu yang nampak kemas tidak memberitahu sesiapa bahawa datanya rosak.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
use std::collections::HashMap;

type IkutInduk<'a> = HashMap<Option<u32>, Vec<&'a Baris>>;

/// Tambah semua anak `induk`, dan anak kepada anak itu, ke dalam `teks`.
fn isi(anak: &IkutInduk, induk: Option<u32>, aras: usize, masuk: &mut HashSet<u32>, teks: &mut Vec<String>) {
    for b in anak.get(&induk).into_iter().flatten() {
        masuk.insert(b.id);
        teks.push(format!("{}{}", "  ".repeat(aras), b.slug));
        isi(anak, Some(b.id), aras + 1, masuk, teks);
    }
}
```

Dalam `menu`, ganti panggilan `isi` dan baris di atasnya:

```rust,ignore
    let mut anak: IkutInduk = HashMap::new();
    for b in &susunan {
        anak.entry(b.induk).or_default().push(b);
    }
    let (mut masuk, mut teks) = (HashSet::new(), Vec::new());
    isi(&anak, None, 0, &mut masuk, &mut teks);
```

Kumpulkan daripada `susunan`, bukan `baris`: `push` mengekalkan susunan, jadi setiap kumpulan sudah tersusun. `masuk` juga bertukar kepada `HashSet`. Jika tidak, `masuk.contains` masih melihat semuanya bagi setiap baris, dan anda hanya membaiki separuh.

Untuk 20,000 baris, di komputer kami (release): 493 ms sebelum, 12 ms selepas. Baris digandakan bermaksud masa lama menjadi empat kali ganda, dan masa baru dua kali ganda.

</details>

<details><summary>Jawapan 4</summary>

```rust
use std::collections::BTreeMap;

type Peta<'a> = BTreeMap<&'a str, &'a str>;

#[derive(Debug, Default, PartialEq)]
struct Beza<'a> {
    ditambah: Vec<&'a str>,
    dibuang: Vec<&'a str>,
    bertukar: Vec<(&'a str, &'a str, &'a str)>, // kunci, lama, baru
}

fn beza<'a>(lama: &Peta<'a>, baru: &Peta<'a>) -> Beza<'a> {
    let mut hasil = Beza::default();
    for (k, v) in baru {
        match lama.get(k) {
            None => hasil.ditambah.push(k),
            Some(asal) if asal != v => hasil.bertukar.push((k, asal, v)),
            Some(_) => {}
        }
    }
    hasil.dibuang = lama.keys().filter(|k| !baru.contains_key(*k)).copied().collect();
    hasil
}

fn main() {
    let lama = BTreeMap::from([("bahasa", "ms"), ("tema", "cerah"), ("zon", "8")]);
    let baru = BTreeMap::from([("bahasa", "ms"), ("tema", "gelap"), ("saiz", "14")]);
    let b = beza(&lama, &baru);
    assert_eq!(b.ditambah, ["saiz"]);
    assert_eq!(b.dibuang, ["zon"]);
    assert_eq!(b.bertukar, [("tema", "cerah", "gelap")]);
    assert_eq!(beza(&lama, &lama), Beza::default());
}
```

Dua gelung diperlukan. Kunci yang dibuang tidak wujud dalam `baru`, jadi gelung pertama tidak pernah melihatnya. Dalam PHP, `array_diff_assoc($baru, $lama)` mencampurkan "ditambah" dan "bertukar" dalam satu array, dan anda perlu mengasingkannya sendiri.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `$tetapan = $env + $fail + $lalai;` Yang mana sama maksudnya?

- A) `lalai`, kemudian `extend(fail)`, kemudian `extend(env)`  B) `env`, kemudian `extend(fail)`, kemudian `extend(lalai)`  C) `lalai`, kemudian `extend(env)`, kemudian `extend(fail)`

<details><summary>Jawapan</summary>

**A.** Dengan `+`, yang kiri menang, jadi `env` paling kuat. Dengan `extend`, yang terakhir menang, jadi `env` mesti terakhir.
</details>

**2. Ramal output.**

```rust
use std::collections::BTreeMap;

fn main() {
    let baris = [("Ali", 1), ("Siti", 2), ("Ali", 3)];
    let peta: BTreeMap<&str, i32> = baris.into_iter().collect();
    let kunci = ["a", "b", "c"];
    println!("{} {:?} {}", peta.len(), peta["Ali"], kunci.iter().zip(peta.values()).count());
}
```

<details><summary>Jawapan</summary>

`2 3 2`. Ali yang kedua menimpa yang pertama. `zip` berhenti selepas dua pasangan, dan `"c"` hilang tanpa sebarang tanda.
</details>

**3. Cari bug.** Laporan "10 jualan tertinggi" kadang-kadang menunjukkan nama yang berlainan di tempat ke-10, walaupun datanya sama. Kodnya: `HashMap` → `Vec` → `sort_by(|a, b| b.1.cmp(&a.1))` → `truncate(10)`.

<details><summary>Jawapan</summary>

Dua orang seri di tempat ke-10, dan `HashMap` memberi mereka dalam susunan yang berbeza setiap kali. Tambah pemecah seri: `.then_with(|| a.0.cmp(&b.0))`.
</details>

**4. Betulkan.** `let v = [lajur.len(), nilai.len()].into_iter().min();` digunakan supaya `zip` "selamat". Apa yang lebih baik?

<details><summary>Jawapan</summary>

Itu menyembunyikan masalah yang sama. Jika panjangnya patut sama, semak dan tolak: `if lajur.len() != nilai.len() { return Err(…); }`, seperti `array_combine`.
</details>

**5. Terangkan.** Kenapa `HashMap` yang "sudah disusun" tidak wujud?

<details><summary>Jawapan</summary>

Kedudukan item dalam `HashMap` ditentukan oleh hash kuncinya, bukan oleh bila atau bagaimana ia dimasukkan. Tiada tempat untuk menyimpan susunan anda. Guna `Vec<(K, V)>`, `BTreeMap` (susunan kunci), atau `indexmap`.
</details>

**6. Senario.** Anda menterjemah laporan PHP 300 baris yang penuh dengan `array_*`. Dari mana anda bermula?

<details><summary>Jawapan</summary>

Simpan output PHP yang sebenar untuk beberapa input, termasuk yang ganjil: kosong, pendua, medan yang tiada, seri. Bandingkan output Rust dengannya. Kemudian tukar `array` kepada `struct`, dan bagi setiap `array_*`,
tanya tiga soalan daripada Bab 1. Apabila hasilnya berbeza, putuskan sama ada PHP yang betul.
</details>

---

# 📌 Intipati

- Setiap `array_*` membuat pilihan tentang kunci, susunan dan yang ganjil. Rust meminta anda menyatakannya.
- `sort` + `dedup` memusnahkan susunan. `HashSet` + `retain` mengekalkannya.
- `zip` berhenti senyap pada yang pendek. `collect` ke map menimpa pendua, senyap.
- `extend`: kanan menang. `entry().or_insert()`: kiri menang, seperti `+`.
- Setiap susunan memerlukan pemecah seri, terutama jika datanya datang daripada `HashMap`.
- Kira baris yang masuk dan yang keluar.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [HashMap](hashmap.md) | **Seterusnya:** kunci, Entry API, dan struct sebagai kunci |
| [Cheat Sheet](cheat-sheet.md) | Satu fungsi PHP, satu padanan |
| [Thinking in Rust](thinking_in_rust_from_php.md) | Tabiat, bukan fungsi |
| [Closures & Iterators](closures_iterators.md) | `map`, `filter`, `fold` dan rakan-rakannya |
| [Serde](serde.md) | JSON terus kepada `struct` |

---

# 📋 Rujukan Pantas: Maksud → Rust

| Maksud | Rust |
|---|---|
| satu lajur | `v.iter().map(\|s\| s.umur).collect::<Vec<_>>()` |
| satu lajur, buang yang tiada | `v.iter().filter_map(\|s\| s.emel.as_deref())` |
| indeks ikut kunci | `.map(\|s\| (s.id, s)).collect::<HashMap<_, _>>()` |
| buang pendua, kekalkan susunan | `v.retain(\|x\| nampak.insert(x.clone()))` |
| menaik, kemudian menurun | `a.x.cmp(&b.x).then_with(\|\| b.y.cmp(&a.y))` |
| susun map ikut nilai | kumpul ke `Vec<(K, V)>`, kemudian `sort_by` |
| kumpul | `m.entry(k).or_default().push(v)` |
| tindih tetapan | `lalai.extend(pengguna)` |
| ratakan satu aras | `v.into_iter().flatten().collect::<Vec<_>>()` |
| pasangkan dua senarai | semak `len()`, kemudian `a.iter().zip(&b)` |

---

*PHP menjaga giliran tanpa disuruh. Rust menunggu anda menyuruhnya.* 🦀
