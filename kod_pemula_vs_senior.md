# 🧑‍🏫 Kod Pemula vs Kod Senior: Bentuk Lain, Hasil Sama

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Rujukan**
>
> 📋 **Prasyarat:** [Option & Result](option_result.md), [Closures & Iterators](closures_iterators.md)
>
> 🎯 **Guna halaman ini untuk:**
> - bezakan gaya (panjang atau pendek) daripada kelakuan (betul atau salah)
> - tukar enam kerja harian antara bentuk mudah dan bentuk ringkas tanpa mengubah hasilnya
> - kesan pemendekan yang menyembunyikan kegagalan
> - baca rantai orang lain dengan membukanya langkah demi langkah
> - semak kod orang lain dengan label wajib atau cadangan
>
> 🔗 **Berkaitan:** [Chaining & Idiomatic](chaining_idiomatic.md), [Idiomatic Rust](idiomatic_rust.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi satu soalan: apabila dua orang menulis kod yang berlainan rupa untuk kerja yang sama, apa yang **boleh** berbeza, dan apa yang **mesti** sama?
> Konvensyen nama dan API → [Idiomatic Rust](idiomatic_rust.md). Bila rantai patut dipecahkan → [Chaining](chaining_idiomatic.md). Asas `?` dan `match` → [Option & Result](option_result.md).
>
> Output daripada rustc 1.100.1 dan clippy 0.1.100, edition 2024.

---

## 🎬 Senario: Dua Pull Request

Kedai dalam talian memerlukan satu fungsi: harga produk didarab dengan kuantiti. Dua orang menulisnya.

```rust
#[derive(Debug)]
struct RalatDb;

/// Harga dalam sen. `putus` meniru pangkalan data yang tidak menjawab.
struct Db {
    putus: bool,
}

impl Db {
    fn cari_harga(&self, kod: &str) -> Result<Option<i64>, RalatDb> {
        if self.putus {
            return Err(RalatDb);
        }
        match kod {
            "KOPI" => Ok(Some(450)),
            "TEH" => Ok(Some(300)),
            _ => Ok(None),
        }
    }
}

// PR Aina, dua bulan belajar Rust
fn jumlah_aina(db: &Db, kod: &str, kuantiti: i64) -> Result<i64, String> {
    let harga = match db.cari_harga(kod) {
        Ok(Some(harga)) => harga,
        Ok(None) => return Err(format!("tiada produk {kod}")),
        Err(_) => return Err("cuba sebentar lagi".to_string()),
    };
    Ok(harga * kuantiti)
}

// PR Farid, lima tahun menulis Rust
fn jumlah_farid(db: &Db, kod: &str, kuantiti: i64) -> i64 {
    db.cari_harga(kod).ok().flatten().unwrap_or(0) * kuantiti
}

fn main() {
    let (hidup, putus) = (Db { putus: false }, Db { putus: true });
    for (nama, db, kod) in [("biasa", &hidup, "KOPI"), ("salah kod", &hidup, "KOPl"), ("DB putus", &putus, "KOPI")] {
        println!("{nama:<10} Aina: {:<28} Farid: {}", format!("{:?}", jumlah_aina(db, kod, 2)), jumlah_farid(db, kod, 2));
    }
}
```

```text
biasa      Aina: Ok(900)                      Farid: 900
salah kod  Aina: Err("tiada produk KOPl")     Farid: 0
DB putus   Aina: Err("cuba sebentar lagi")    Farid: 0
```

Penyemak meminta Aina "memendekkannya". PR Farid diluluskan dalam seminit. Malam itu pangkalan data dimulakan semula, dan setiap pesanan dalam tempoh itu dijual dengan harga RM0.

Kod yang kelihatan "pemula" itu betul. Kod yang kelihatan "senior" itu tidak.

(Satu perkara masih kurang dalam PR Aina: sebab kegagalan patut masuk ke log sebelum pengguna melihat "cuba sebentar lagi". [Pasangan 1](#pasangan-1-cari-satu-rekod) menunjukkannya.)

> 🐘 **Dari PHP:** `$harga = $db->cari($kod)['harga'] ?? 0;` ialah PR Farid. Pendek, biasa dilihat, dan ia menyamakan "tiada", "rosak" dan "percuma".

## 🤔 Fikir Dulu

1. Fungsi Aina mengambil lima baris untuk mendapatkan harga. Bolehkah ia menjadi satu baris **tanpa** mengubah hasilnya?
2. `for` dengan `push`, atau `filter().map().collect()`: yang mana lebih laju?
3. Rakan anda menulis `match` yang panjang tetapi betul. Patutkah anda menahan PR itu?

<details>
<summary>💡 Jawapan</summary>

1. Boleh. [Pasangan 1](#pasangan-1-cari-satu-rekod).
2. Lazimnya setanding. Kami mengukurnya dalam [Di Bawah Tabir](#-di-bawah-tabir).
3. Tidak, jika panjang ialah satu-satunya sebab. [Bab 6](#bab-6-menyemak-kod-orang-lain-).
</details>

## 🗺️ Visual: Dua Paksi, Bukan Satu

Ramai membayangkan satu garisan: panjang di sebelah kiri, pendek di sebelah kanan, dan kemahiran bergerak dari kiri ke kanan. Sebenarnya ada **dua** soalan yang berasingan:

```text
                     PANJANG                     PENDEK
              ┌───────────────────────┬───────────────────────┐
  SETIAP KES  │  Aina                 │  cari()               │
  DIJAWAB     │  match tiga cabang    │   .map_err(..)?       │
              │  ✔ terima             │   .ok_or(..)?         │
              │                       │  ✔ terima             │
              ├───────────────────────┼───────────────────────┤
  ADA KES     │  match, tetapi        │  Farid                │
  YANG HILANG │  Err(_) => 0          │  .ok().flatten()      │
              │  ✘ tolak              │   .unwrap_or(0)       │
              │                       │  ✘ tolak              │
              └───────────────────────┴───────────────────────┘

  Kiri ↔ kanan : GAYA. Pilihan penulis.
  Atas ↕ bawah : KELAKUAN. Tiada pilihan.
```

Belajar menjadi senior ialah bergerak **ke atas** dahulu. Ke kanan boleh datang kemudian, atau tidak datang langsung.

## 📌 Analogi: Arah ke Rumah

| Arah jalan | Kod |
|---|---|
| "Keluar simpang, 200 meter, belok kiri di masjid, rumah ketiga" | bentuk panjang |
| "Belakang masjid" | bentuk ringkas, untuk orang yang sudah kenal kawasan itu |
| Kedua-duanya sampai ke rumah yang sama | hasil yang sama |
| "Dekat-dekat situ" | pendek, dan salah |
| Orang tempatan **tahu** jalan mana ditutup waktu malam | pengalaman |

Baris terakhir itulah yang membezakan senior. Ia tidak ada kaitan dengan berapa pendek ayatnya.

---

## Peta Pembelajaran

| Bahagian | Soalan |
|---|---|
| Bab 1 | Apa yang bebas, dan apa yang wajib? |
| Bab 2 | Bagaimana rupa enam kerja harian dalam kedua-dua bentuk? |
| Bab 3 | Bagaimana membaca kod ringkas orang lain? |
| Bab 4 | Bila memendekkan kod mengubah maksudnya? |
| Bab 5 | Kalau bukan panjangnya, apa yang senior buat berbeza? |
| Bab 6 | Bentuk mana patut dipilih, dan bagaimana menyemak kod orang lain? |

---

# BAB 1: Bebas dan Wajib ⚖️

| Anda bebas | Semua orang wajib |
|---|---|
| guna `match` dan `if`, bukan rantai pendek | jawab setiap kes: ada, tiada, gagal |
| guna lebih banyak pembolehubah dan baris | tiada `unwrap` pada input luar |
| tulis komen bagi langkah yang sukar dilihat | semak log masuk, token dan input |
| salin contoh pasukan dan tukar nama | letak kod di lapisan yang betul: [Struktur Aplikasi](struktur_aplikasi.md) |
| guna gelung `for` sehingga `map` terasa mudah | lulus `cargo fmt`, `cargo clippy` dan `cargo test` |

Lajur kiri boleh berbeza daripada seorang ke seorang dalam projek yang sama. Lajur kanan tidak.

Ujian untuk menentukan lajur mana: *jika saya menukar bentuk ini, adakah pengguna, data atau log akan nampak perbezaannya?* Jika tidak, itu gaya.

---

# BAB 2: Enam Pasangan 👯

Dalam setiap pasangan, `mudah` dan `ringkas` memberi jawapan yang sama. Setiap program membuktikannya dengan `assert_eq!` bagi semua kes.

## Pasangan 1: Cari Satu Rekod

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
enum Ralat {
    Tiada,
    Db,
}

/// Tiga jawapan yang mungkin: ada, tiada, dan pangkalan data gagal.
fn cari(id: u32) -> Result<Option<&'static str>, &'static str> {
    match id {
        1 => Ok(Some("Kopi")),
        2 => Ok(None),
        _ => Err("sambungan putus"),
    }
}

fn mudah(id: u32) -> Result<String, Ralat> {
    let nama = match cari(id) {
        Ok(Some(nama)) => nama,
        Ok(None) => return Err(Ralat::Tiada),
        Err(e) => {
            eprintln!("ERROR cari: {e}");
            return Err(Ralat::Db);
        }
    };
    Ok(format!("Produk: {nama}"))
}

fn ringkas(id: u32) -> Result<String, Ralat> {
    let nama = cari(id).map_err(log_db)?.ok_or(Ralat::Tiada)?;
    Ok(format!("Produk: {nama}"))
}

fn log_db(e: &str) -> Ralat {
    eprintln!("ERROR cari: {e}");
    Ralat::Db
}

fn main() {
    for id in [1, 2, 3] {
        assert_eq!(mudah(id), ringkas(id));
        println!("{id}: {:?}", ringkas(id));
    }
}
```

```text
1: Ok("Produk: Kopi")
2: Err(Tiada)
3: Err(Db)
```

| Cabang dalam `mudah` | Bahagian dalam `ringkas` |
|---|---|
| `Err(e) => { …; return Err(Ralat::Db) }` | `.map_err(log_db)?` |
| `Ok(None) => return Err(Ralat::Tiada)` | `.ok_or(Ralat::Tiada)?` |
| `Ok(Some(nama)) => nama` | apa yang tinggal selepas dua `?` |

Tiga cabang, tiga bahagian. Dalam PR Farid, dua daripadanya hilang. Itulah cara mengesannya: **kira cabangnya**.

Dalam kod async, hanya `cari(id).await` yang bertambah. Bentuk lain tidak berubah.

## Pasangan 2: Semak Borang

```rust
fn papar_borang(nama: &str, ralat: &str) -> String {
    format!("<input value='{nama}'> {ralat}")
}

fn mudah(nama: &str, umur: u8) -> String {
    if nama.trim().is_empty() {
        return papar_borang(nama, "nama diperlukan");
    }
    if umur < 18 {
        return papar_borang(nama, "mesti 18 tahun ke atas");
    }
    "disimpan".to_string()
}

fn ringkas(nama: &str, umur: u8) -> String {
    let ralat = if nama.trim().is_empty() {
        Some("nama diperlukan")
    } else if umur < 18 {
        Some("mesti 18 tahun ke atas")
    } else {
        None
    };
    if let Some(ralat) = ralat {
        return papar_borang(nama, ralat);
    }
    "disimpan".to_string()
}

fn main() {
    for (nama, umur) in [("", 30), ("Ali", 17), ("", 17), ("Ali", 18)] {
        assert_eq!(mudah(nama, umur), ringkas(nama, umur));
        println!("{nama:?}, {umur}: {}", mudah(nama, umur));
    }
}
```

```text
"", 30: <input value=''> nama diperlukan
"Ali", 17: <input value='Ali'> mesti 18 tahun ke atas
"", 17: <input value=''> nama diperlukan
"Ali", 18: disimpan
```

Di sini bentuk "ringkas" sebenarnya **lebih panjang**. Ia hanya berbaloi apabila kerja selepas ralat itu besar dan anda tidak mahu mengulanginya lima kali. Untuk dua semakan, `if … return` ialah pilihan senior juga.

(`papar_borang` di sini tidak melakukan *escape*. Dalam projek sebenar, [Askama](askama_guide.md) melakukannya.)

## Pasangan 3: Padam

```rust
#[derive(Debug, PartialEq)]
enum Ralat {
    Tiada,
    Db(String),
}

/// `Ok(false)`: tiada baris dengan id itu.
fn padam(id: u32) -> Result<bool, String> {
    match id {
        1 => Ok(true),
        2 => Ok(false),
        _ => Err("jadual dikunci".to_string()),
    }
}

fn mudah(id: u32) -> Result<&'static str, Ralat> {
    match padam(id) {
        Ok(true) => Ok("dipadam"),
        Ok(false) => Err(Ralat::Tiada),
        Err(e) => Err(Ralat::Db(e)),
    }
}

fn ringkas(id: u32) -> Result<&'static str, Ralat> {
    if !padam(id).map_err(Ralat::Db)? {
        return Err(Ralat::Tiada);
    }
    Ok("dipadam")
}

fn main() {
    for id in [1, 2, 3] {
        assert_eq!(mudah(id), ringkas(id));
        println!("{id}: {:?}", mudah(id));
    }
}
```

```text
1: Ok("dipadam")
2: Err(Tiada)
3: Err(Db("jadual dikunci"))
```

`Ok(false)` mudah terlepas dalam mana-mana bentuk: `padam(id).map_err(Ralat::Db)?;` sebagai satu baris compile tanpa ralat, dan pengguna melihat "dipadam" untuk rekod yang tidak pernah wujud.

## Pasangan 4: Teks Kosong Bermaksud Tiada

```rust
fn mudah(input: Option<String>) -> Option<String> {
    match input {
        Some(teks) => {
            let teks = teks.trim();
            if teks.is_empty() {
                None
            } else {
                Some(teks.to_string())
            }
        }
        None => None,
    }
}

fn ringkas(input: Option<String>) -> Option<String> {
    input
        .map(|teks| teks.trim().to_string())
        .filter(|teks| !teks.is_empty())
}

fn main() {
    for input in [None, Some(""), Some("   "), Some(" kopi ")] {
        let input = input.map(str::to_string);
        assert_eq!(mudah(input.clone()), ringkas(input.clone()));
        println!("{input:?} → {:?}", ringkas(input.clone()));
    }
}
```

```text
None → None
Some("") → None
Some("   ") → None
Some(" kopi ") → Some("kopi")
```

`map` mengubah apa yang ada di dalam. `filter` membuangnya jika syarat gagal. `None` melalui kedua-duanya tanpa disentuh, jadi cabang `None => None` tidak perlu ditulis.

## Pasangan 5: Pilih daripada Senarai

```rust
struct Produk {
    nama: String,
    stok: u32,
}

fn mudah(senarai: &[Produk]) -> Vec<String> {
    let mut habis = Vec::new();
    for p in senarai {
        if p.stok == 0 {
            habis.push(p.nama.clone());
        }
    }
    habis
}

fn ringkas(senarai: &[Produk]) -> Vec<String> {
    senarai
        .iter()
        .filter(|p| p.stok == 0)
        .map(|p| p.nama.clone())
        .collect()
}

fn main() {
    let senarai = [("Kopi", 3), ("Teh", 0), ("Milo", 0)].map(|(nama, stok)| Produk { nama: nama.to_string(), stok });
    assert_eq!(mudah(&senarai), ringkas(&senarai));
    assert_eq!(mudah(&[]), ringkas(&[]));
    println!("{:?}", ringkas(&senarai));
}
```

```text
["Teh", "Milo"]
```

| Dalam gelung | Dalam rantai |
|---|---|
| `for p in senarai` | `.iter()` |
| `if p.stok == 0` | `.filter(…)` |
| `p.nama.clone()` | `.map(…)` |
| `Vec::new()` dan `push` | `.collect()` |

Guna gelung sehingga rantai terasa mudah. Yang patut dielakkan ialah bentuk ketiga: `for i in 0..senarai.len()` dengan `senarai[i]`, kerana indeks yang salah menjadi panic.

## Pasangan 6: Jumlah yang Boleh Gagal

```rust
use std::num::ParseIntError;

fn mudah(baris: &[&str]) -> Result<i64, ParseIntError> {
    let mut jumlah = 0;
    for teks in baris {
        let nilai: i64 = teks.parse()?;
        jumlah += nilai;
    }
    Ok(jumlah)
}

fn ringkas(baris: &[&str]) -> Result<i64, ParseIntError> {
    baris.iter().map(|teks| teks.parse::<i64>()).sum()
}

fn main() {
    for baris in [&["120", "80"][..], &["120", "35o", "80"], &[]] {
        assert_eq!(mudah(baris), ringkas(baris));
        println!("{baris:?} → {:?}", mudah(baris));
    }
}
```

```text
["120", "80"] → Ok(200)
["120", "35o", "80"] → Err(ParseIntError { kind: InvalidDigit })
[] → Ok(0)
```

`sum()` boleh mengumpul `Result`: ia berhenti pada `Err` yang pertama, sama seperti `?` dalam gelung. `collect::<Result<Vec<_>, _>>()` juga begitu.

Perhatikan bahawa `mudah` pun menggunakan `?`. "Bentuk mudah" tidak bermaksud mengelak semua alat Rust. Ia bermaksud **satu idea bagi setiap baris**.

---

# BAB 3: Membaca Kod Ringkas 🔍

Anda boleh menulis bentuk panjang selama-lamanya. Anda tetap perlu **membaca** bentuk ringkas, kerana dokumentasi, crate dan rakan sekerja menggunakannya.

| Ringkas | Panjangnya |
|---|---|
| `x?` pada `Result` | `match x { Ok(v) => v, Err(e) => return Err(e.into()) }` |
| `x?` pada `Option` | `match x { Some(v) => v, None => return None }` |
| `x.map_err(f)` | `match x { Ok(v) => Ok(v), Err(e) => Err(f(e)) }` |
| `x.ok_or(r)` | `match x { Some(v) => Ok(v), None => Err(r) }` |
| `x.map(f)` pada `Option` | `match x { Some(v) => Some(f(v)), None => None }` |
| `x.and_then(f)` pada `Option` | `match x { Some(v) => f(v), None => None }` |
| `x.unwrap_or_else(f)` pada `Option` | `match x { Some(v) => v, None => f() }` |
| `x.is_some_and(f)` | `match x { Some(v) => f(v), None => false }` |

`map` lawan `and_then`: jika `f` sendiri memulangkan `Option`, `map` memberi `Option<Option<_>>`. `and_then` tidak.

**Cara membuka satu rantai:** beri nama dan **jenis** kepada setiap langkah. Pengkompil akan memberitahu jika anda tersilap.

```rust
use std::collections::HashMap;

/// Rantai asal, seperti yang anda jumpa dalam projek.
fn port(tetapan: &HashMap<&str, &str>) -> Result<u16, String> {
    tetapan.get("port").map(|t| t.trim().parse::<u16>()).transpose().map_err(|e| e.to_string()).map(|p| p.unwrap_or(8080))
}

/// Langkah yang sama, dibuka satu demi satu.
fn port_dibuka(tetapan: &HashMap<&str, &str>) -> Result<u16, String> {
    let teks: Option<&&str> = tetapan.get("port");
    let nombor: Option<Result<u16, _>> = teks.map(|t| t.trim().parse::<u16>());
    let terbalik: Result<Option<u16>, _> = nombor.transpose();
    let port: Option<u16> = terbalik.map_err(|e| e.to_string())?;
    Ok(port.unwrap_or(8080))
}

/// Selepas faham maksudnya, tulis semula dengan cara yang mudah.
fn port_mudah(tetapan: &HashMap<&str, &str>) -> Result<u16, String> {
    let Some(teks) = tetapan.get("port") else {
        return Ok(8080); // tiada tetapan: guna lalai
    };
    match teks.trim().parse() {
        Ok(port) => Ok(port),
        Err(e) => Err(format!("{e}")), // ada tetapi salah: jangan guna lalai
    }
}

fn main() {
    for nilai in [None, Some(" 3000 "), Some("tiga"), Some("99999")] {
        let tetapan: HashMap<&str, &str> = nilai.map(|n| ("port", n)).into_iter().collect();
        assert_eq!(port(&tetapan), port_dibuka(&tetapan));
        assert_eq!(port(&tetapan), port_mudah(&tetapan));
        println!("{nilai:?} → {:?}", port(&tetapan));
    }
}
```

```text
None → Ok(8080)
Some(" 3000 ") → Ok(3000)
Some("tiga") → Err("invalid digit found in string")
Some("99999") → Err("number too large to fit in target type")
```

Kod asal itu betul. Ia cuma memerlukan `transpose`, yang jarang orang ingat. Dalam `port_mudah`, dua keputusan penting kini kelihatan: **tiada** menggunakan lalai, **salah** tidak.

---

# BAB 4: Bila Pendek Mengubah Maksud ⚠️

Lima pemendekan ini compile, kelihatan kemas, dan mengubah kelakuan.

```rust
fn cipta_akaun() -> u32 {
    println!("   (akaun baharu dicipta!)");
    99
}

fn semak(baris: &str) -> bool {
    let ok = baris.parse::<i64>().is_ok();
    if !ok {
        println!("   salah: {baris}");
    }
    ok
}

fn main() {
    let baris = ["120", "35o", "8O"];

    println!("1. filter_map + ok()");
    let gelung: Result<i64, _> = baris.iter().map(|t| t.parse::<i64>()).sum();
    let pendek: i64 = baris.iter().filter_map(|t| t.parse::<i64>().ok()).sum();
    println!("   patut: {:?}, jadi: {pendek}", gelung.map_err(|e| e.to_string()));

    println!("2. unwrap_or(f())");
    let sedia_ada = "7".parse::<u32>().ok();
    println!("   id {}", sedia_ada.unwrap_or(cipta_akaun()));

    println!("3. all() berhenti awal");
    println!("   semua sah: {}", baris.iter().all(|b| semak(b)));

    println!("4. zip() berhenti pada yang pendek");
    let (nama, gaji) = (["Ali", "Mei", "Raj"], [3000, 3200]);
    println!("   dibayar: {} daripada {}", nama.iter().zip(&gaji).count(), nama.len());

    println!("5. map_err(|_| ..)");
    let sebab = "99999".parse::<u16>();
    println!("   {:?} → {:?}", sebab, sebab.clone().map_err(|_| "port salah"));
}
```

```text
1. filter_map + ok()
   patut: Err("invalid digit found in string"), jadi: 120
2. unwrap_or(f())
   (akaun baharu dicipta!)
   id 7
3. all() berhenti awal
   salah: 35o
   semua sah: false
4. zip() berhenti pada yang pendek
   dibayar: 2 daripada 3
5. map_err(|_| ..)
   Err(ParseIntError { kind: PosOverflow }) → Err("port salah")
```

| # | Apa yang hilang | Gantinya |
|---|---|---|
| 1 | dua baris yang rosak dibuang dengan senyap | `sum` atau `collect` ke dalam `Result`, atau kumpul yang gagal |
| 2 | `cipta_akaun()` berjalan walaupun nilai sudah ada, kerana hujah dinilai dahulu | `unwrap_or_else(cipta_akaun)` |
| 3 | `8O` tidak pernah dilaporkan. Gelung yang melaporkan semua baris mesti kekal gelung | `for`, atau `filter(…).count()` |
| 4 | seorang pekerja tidak dibayar | bandingkan `len()` dahulu |
| 5 | sebab sebenar tidak masuk ke log | log `e` sebelum menukarnya |

PR Farid tergolong dalam kumpulan yang sama: `.ok()` membuang ralat, `.flatten()` membuang beza antara "tiada" dan "gagal", dan `unwrap_or(0)` menukar kedua-duanya menjadi harga.

Clippy tidak menegur satu pun baris dalam program ini dengan tetapan lalai. Hanya ujian dan mata manusia yang menemuinya.

---

# BAB 5: Apa yang Senior Buat Berbeza 🎓

Perbezaan sebenar tidak kelihatan pada panjang kod. Dalam contoh di bawah, versi yang lebih baik ditulis dengan sintaks yang sama mudah.

## Jadikan Kesilapan Mustahil

```rust
fn beli(pelanggan_id: u32, produk_id: u32) -> String {
    format!("pelanggan {pelanggan_id} membeli produk {produk_id}")
}

#[derive(Clone, Copy)]
struct IdPelanggan(u32);
#[derive(Clone, Copy)]
struct IdProduk(u32);

fn beli_selamat(pelanggan: IdPelanggan, produk: IdProduk) -> String {
    format!("pelanggan {} membeli produk {}", pelanggan.0, produk.0)
}

fn main() {
    let (pelanggan, produk) = (7, 42);
    println!("{}", beli(produk, pelanggan)); // tertukar, dan compile

    println!("{}", beli_selamat(IdPelanggan(pelanggan), IdProduk(produk)));
    // beli_selamat(IdProduk(produk), IdPelanggan(pelanggan)) → E0308
}
```

```text
pelanggan 42 membeli produk 7
pelanggan 7 membeli produk 42
```

Pemula bertanya *"betulkah susunan saya?"* Senior bertanya *"bolehkah orang seterusnya tersalah susun?"* Lagi: [Design Patterns](design_patterns.md).

## Fikir tentang Dua Orang Serentak

```rust
use std::sync::{Barrier, Mutex};
use std::thread;

struct Jadual {
    emel: Mutex<Vec<String>>,
    unik: bool, // seperti kekangan UNIQUE dalam pangkalan data
}

impl Jadual {
    fn ada(&self, emel: &str) -> bool {
        self.emel.lock().unwrap().iter().any(|e| e == emel)
    }

    fn simpan(&self, emel: &str) -> Result<(), &'static str> {
        let mut senarai = self.emel.lock().unwrap();
        if self.unik && senarai.iter().any(|e| e == emel) {
            return Err("sudah wujud");
        }
        senarai.push(emel.to_string());
        Ok(())
    }
}

fn daftar(jadual: &Jadual, serentak: &Barrier, emel: &str) -> Result<(), &'static str> {
    if jadual.ada(emel) {
        return Err("sudah wujud");
    }
    serentak.wait(); // paksa kedua-dua permintaan berada di sini bersama-sama
    jadual.simpan(emel)
}

fn main() {
    for unik in [false, true] {
        let jadual = Jadual { emel: Mutex::new(Vec::new()), unik };
        let serentak = Barrier::new(2);
        let berjaya = thread::scope(|s| {
            let kerja = [(); 2].map(|_| s.spawn(|| daftar(&jadual, &serentak, "ali@example.com")));
            kerja.into_iter().map(|k| k.join().unwrap()).filter(Result::is_ok).count()
        });
        println!("UNIQUE {unik:<5} → {berjaya} pendaftaran berjaya");
    }
}
```

```text
UNIQUE false → 2 pendaftaran berjaya
UNIQUE true  → 1 pendaftaran berjaya
```

`daftar` kelihatan betul, dan lulus setiap ujian yang menghantar satu permintaan pada satu masa. "Semak dahulu, simpan kemudian" memerlukan penjaga di tempat simpanan itu sendiri: [CRUD](crud.md) dan [Struktur Aplikasi](struktur_aplikasi.md).

## Berhenti apabila Tulisan Gagal

```rust
struct Stor {
    boleh_tulis: bool,
    fail_lama: bool,
}

impl Stor {
    fn simpan_baharu(&self) -> Result<(), String> {
        if self.boleh_tulis { Ok(()) } else { Err("cakera penuh".to_string()) }
    }
    fn padam_lama(&mut self) {
        self.fail_lama = false;
    }
}

fn ganti_cuai(stor: &mut Stor) -> &'static str {
    if let Err(e) = stor.simpan_baharu() {
        println!("   log: {e}"); // dilog, kemudian diteruskan
    }
    stor.padam_lama();
    "gambar ditukar"
}

fn ganti(stor: &mut Stor) -> &'static str {
    if let Err(e) = stor.simpan_baharu() {
        println!("   log: {e}");
        return "gagal, gambar lama dikekalkan";
    }
    stor.padam_lama();
    "gambar ditukar"
}

fn main() {
    for (nama, f) in [("cuai", ganti_cuai as fn(&mut Stor) -> &'static str), ("betul", ganti)] {
        let mut stor = Stor { boleh_tulis: false, fail_lama: true };
        let mesej = f(&mut stor);
        println!("{nama}: {mesej}. Fail lama masih ada: {}", stor.fail_lama);
    }
}
```

```text
   log: cakera penuh
cuai: gambar ditukar. Fail lama masih ada: false
   log: cakera penuh
betul: gagal, gambar lama dikekalkan. Fail lama masih ada: true
```

Beza antara keduanya satu `return`. Versi cuai **menulis log**, jadi ia kelihatan bertanggungjawab.

## Ringkasnya

| Pemula cenderung bertanya | Senior bertanya juga |
|---|---|
| Adakah ia compile? | Apa jawapannya apabila pangkalan data mati? |
| Adakah ia berfungsi dengan data saya? | Dengan senarai kosong? Dengan dua permintaan serentak? |
| Bagaimana memendekkannya? | Bolehkah orang lain mengubahnya enam bulan lagi? |
| Apa yang kod ini buat? (dalam komen) | **Kenapa** ia begini? (dalam komen) |
| Adakah saya sudah siap? | Ujian mana yang akan merah jika saya tersilap? |

Setiap soalan di lajur kanan boleh ditanya oleh pemula, mulai hari ini, dengan `match` dan `for`.

---

# BAB 6: Menyemak Kod Orang Lain 🤝

## Bentuk Mana Patut Dipilih?

1. **Ikut fail itu.** Jika semua fungsi di dalamnya menggunakan `match`, gunakan `match`.
2. **Pilih yang anda boleh terangkan** tanpa menjalankannya.
3. **Panjang** jika setiap cabang membuat kerja yang berlainan, seperti menulis log dan memaparkan mesej.
4. **Ringkas** jika setiap langkah ialah satu perkataan: tapis, ambil, kumpul.
5. **Biar clippy memutuskan** bagi bentuk panjang yang memang tiada faedah:

| Bentuk panjang | Lint | Gantinya |
|---|---|---|
| `match x { Some(v) => Some(v + 1), None => None }` | `manual_map` | `x.map(…)` |
| `match x { Ok(v) => v, Err(e) => return Err(e) }` | `question_mark` | `x?` |
| `match x { Some(v) => v, None => 5 }` | `manual_unwrap_or` | `x.unwrap_or(5)` |
| `match x { Ok(n) => Some(n), Err(_) => None }` | `manual_ok_err` | `x.ok()` |
| `match x { Some(v) => …, None => {} }` | `single_match` | `if let Some(v) = x { … }` |
| `if a > 1 { true } else { false }` | `needless_bool` | `a > 1` |
| `for i in 0..v.len()` hanya untuk `v[i]` | `needless_range_loop` | `for x in v` |
| `return x;` pada baris terakhir | `needless_return` | `x` |
| `v.len() == 0` | `len_zero` | `v.is_empty()` |

Semuanya aktif secara lalai. Dua yang **tidak** ditegur: `for` dengan `if` dan `push`, dan `for` yang menjumlahkan. Clippy pun menganggapnya gaya.

Berhati-hati dengan baris keempat. Clippy hanya menilai bentuk: `x.ok()` memang sama dengan `match` itu, tetapi kedua-duanya membuang ralat.

Bab 2 pula: kesemua fungsi `mudah` di situ **lulus** `cargo clippy -- -D warnings`. Bentuk panjang yang menjawab setiap kes bukan kesalahan.

## Komen yang Membantu

| Kurang membantu | Lebih baik |
|---|---|
| "Terlalu panjang." | "**Cadangan:** ini boleh jadi `.filter().map()`. Terpulang kepada awak." |
| "Guna idiom Rust." | "**Wajib:** jika `cari_harga` gagal, harga menjadi 0. Pulangkan ralat." |
| "Kenapa tak guna `?`" | "`?` dan `match` ini sama. Saya cuma mahu pastikan `Ok(None)` disengajakan." |

Labelkan setiap komen **wajib** atau **cadangan**. Penulis baharu tidak dapat meneka yang mana satu, lalu menghabiskan sehari memendekkan kod yang sudah betul.

Penyemak boleh **mengajar** bentuk ringkas. Ia bukan sebab untuk menolak.

## Menukar Bentuk dengan Selamat

Menukar bentuk ialah *refactor*: hasilnya mesti sama. Buktikan, jangan agak.

1. **Simpan kedua-dua versi** buat sementara, dan jalankan input yang sama melalui kedua-duanya. Itulah yang dibuat oleh setiap program dalam Bab 2.
2. **Sertakan setiap cabang:** ada, tiada, gagal, kosong, dan tepat di sempadan. "Sama" untuk cabang yang tidak pernah dicuba tidak membuktikan apa-apa.
3. **Jangan ubah susunan semakan.** Dalam log masuk, susunan itu sebahagian daripada keselamatan.
4. **Jangan campur** pembetulan pepijat dengan perubahan bentuk dalam satu PR. Jika hasilnya berbeza, anda perlu tahu yang mana puncanya.
5. **Rosakkan versi baharu dengan sengaja.** Jika perbandingan masih hijau, perbandingan itu yang rosak: [Unit Testing](unit_testing.md).

---

# 🔬 Di Bawah Tabir

Adakah bentuk ringkas lebih laju? Kami mengkompil beberapa pasangan dengan `rustc -O`, dan membandingkan kod mesinnya bagi Windows dan Linux (x86-64, rustc 1.100.1).

```rust,noplayground
pub fn cabang_match(x: Result<Option<u32>, u8>) -> Result<u32, u8> {
    let v = match x {
        Ok(Some(v)) => v,
        Ok(None) => return Err(0),
        Err(e) => return Err(e),
    };
    Ok(v + 1)
}

pub fn cabang_tanya(x: Result<Option<u32>, u8>) -> Result<u32, u8> {
    let v = x?.ok_or(0)?;
    Ok(v + 1)
}

fn main() {
    for x in [Ok(Some(1)), Ok(None), Err(9)] {
        assert_eq!(cabang_match(x), cabang_tanya(x));
    }
}
```

**Lima belas arahan bagi setiap fungsi, dan kelima-lima belasnya sama**, pada kedua-dua sistem. `?` bukan mekanisme lain. Pengkompil menukarnya menjadi `match`, dan pengoptimum melihat perkara yang sama.

Gelung dan rantai pula tidak menjadi arahan yang serupa, jadi kami mengukur masanya. Satu juta `u32`, kira-kira separuh lulus tapisan, masa terbaik daripada 300 larian, julat bagi tiga pusingan:

| Kerja | Gelung | Rantai |
|---|---|---|
| tapis dan jumlah, Windows | 163–173 µs | 164–170 µs |
| tapis dan jumlah, Linux (WSL) | 162–172 µs | 168–172 µs |
| tapis, ubah dan kumpul, Windows | 7.5 ms | 8.2–8.3 ms |
| tapis, ubah dan kumpul, Linux (WSL) | 8.0–8.2 ms | 8.5–8.6 ms |

- **Jumlah:** tiada beza yang bermakna. Kedua-duanya memproses beberapa nombor serentak (SIMD).
- **Kumpul:** di sini gelung dengan `push` sedikit **lebih laju**. Ia boleh berbalik: dalam bab [Benchmarking](benchmarking.md), kod yang lain memberi iterator 20–30% lebih laju.

Kesimpulannya bukan "guna gelung". Kesimpulannya: **kelajuan bukan sebab untuk memilih antara kedua-duanya**. Jika satu fungsi benar-benar penting, ukur fungsi itu.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Kelima-limanya muncul semasa **menukar** bentuk panjang kepada bentuk ringkas.

## Ralat 1: E0728, `.await` di dalam closure

```rust,compile_fail,E0728
async fn cari(id: u32) -> Option<String> {
    (id == 1).then(|| "Kopi".to_string())
}

async fn nama(id: Option<u32>) -> Option<String> {
    id.and_then(|id| cari(id).await)
}

fn main() {
    let _ = nama(Some(1));
}
```

```text
error[E0728]: `await` is only allowed inside `async` functions and blocks
 --> src\main.rs:6:31
  |
6 |     id.and_then(|id| cari(id).await)
  |                 ----          ^^^^^ only allowed inside `async` functions and blocks
  |                 |
  |                 this is not `async`
```

Closure itu bukan `async`, walaupun fungsi di sekelilingnya `async`. **Betulkan** dengan bentuk panjang: `match id { Some(id) => cari(id).await, None => None }`, atau `cari(id?).await`. Inilah sebab kod web yang ditulis oleh senior pun penuh dengan `match`.

## Ralat 2: E0308, `return` yang keluar dari tempat yang salah

```rust,compile_fail,E0308
fn semak_semua(senarai: &[i32]) -> Result<(), String> {
    senarai.iter().for_each(|n| {
        if *n < 0 {
            return Err(format!("{n} negatif"));
        }
    });
    Ok(())
}

fn main() {
    println!("{:?}", semak_semua(&[1, -2]));
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:4:20
  |
4 |             return Err(format!("{n} negatif"));
  |                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `()`, found `Result<_, String>`
```

Dalam gelung `for`, `return` keluar dari **fungsi**. Dalam closure, ia hanya keluar dari **closure**. **Betulkan:** kekalkan `for`, atau guna `try_for_each`, yang berhenti pada `Err` pertama.

## Ralat 3: E0277, `?` di dalam `map`

```rust,compile_fail,E0277
use std::num::ParseIntError;

fn urai(baris: &[&str]) -> Result<Vec<i64>, ParseIntError> {
    let nombor = baris.iter().map(|t| t.parse::<i64>()?).collect();
    Ok(nombor)
}

fn main() {
    println!("{:?}", urai(&["1", "2"]));
}
```

```text
error[E0277]: the `?` operator can only be used in a closure that returns `Result` or `Option` (or another type that implements `FromResidual`)
 --> src\main.rs:4:55
  |
4 |     let nombor = baris.iter().map(|t| t.parse::<i64>()?).collect();
  |                                   ---                 ^ cannot use the `?` operator in a closure that returns `i64`
```

Punca yang sama seperti Ralat 2: `?` ialah `return` yang tersembunyi. **Betulkan:** buang `?` di dalam, dan letakkannya di luar: `.map(|t| t.parse::<i64>()).collect::<Result<Vec<_>, _>>()?`.

## Ralat 4: `collect()` tidak tahu mahu jadi apa

```rust,compile_fail,E0282
fn main() {
    let harga = [450, 300];
    let mahal = harga.iter().filter(|h| **h > 400).collect();
    println!("{}", mahal.len());
}
```

```text
error[E0282]: type annotations needed
 --> src\main.rs:3:9
  |
3 |     let mahal = harga.iter().filter(|h| **h > 400).collect();
  |         ^^^^^
4 |     println!("{}", mahal.len());
  |                    ----- type must be known at this point
```

`Vec::new()` dalam gelung sudah menyatakan jenisnya. `collect()` boleh menjadi `Vec`, `HashSet`, `String` dan banyak lagi. **Betulkan:** `let mahal: Vec<_> = …`.

## Ralat 5: E0308, `map` yang patut menjadi `and_then`

```rust,compile_fail,E0308
fn cari(id: u32) -> Option<String> {
    (id == 1).then(|| "Kopi".to_string())
}

fn nama(id: Option<u32>) -> Option<String> {
    id.map(|id| cari(id))
}

fn main() {
    println!("{:?}", nama(Some(1)));
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:6:5
  |
5 | fn nama(id: Option<u32>) -> Option<String> {
  |                             -------------- expected `Option<String>` because of return type
6 |     id.map(|id| cari(id))
  |     ^^^^^^^^^^^^^^^^^^^^^ expected `Option<String>`, found `Option<Option<String>>`
```

`cari` sendiri memulangkan `Option`, jadi `map` membalutnya sekali lagi. Pengkompil mencadangkan `?` di hujung baris itu, dan cadangan itu betul. **Lebih jelas:** `id.and_then(cari)`.

---

# ❓ Apa Jadi Kalau…?

**…separuh fail menggunakan `match` dan separuh lagi rantai?** Tiada kesalahan, tetapi pembaca bertukar gear pada setiap fungsi. Pilih satu bagi setiap fail, dan tukar dalam PR yang berasingan.

**…saya mahu belajar bentuk ringkas?** Tulis bentuk panjang dahulu sehingga ujian hijau. Kemudian tukar **satu** langkah, dan jalankan ujian semula. Makmal di bawah melatih perkara ini.

**…AI atau Stack Overflow memberi saya satu rantai yang panjang?** Buka rantai itu seperti dalam [Bab 3](#bab-3-membaca-kod-ringkas-), dan kira cabangnya. Jika anda tidak dapat menerangkannya, anda belum boleh menyelenggaranya.

**…bentuk panjang menyebabkan fungsi melebihi satu skrin?** Pecahkan kepada fungsi yang bernama. `muat_produk`, `semak_stok` dan `simpan_pesanan` lebih mudah dibaca daripada mana-mana rantai.

**…saya sudah senior. Patutkah saya sengaja menulis bentuk panjang?** Dalam fail yang diselenggara oleh orang baharu, ya, jika kedua-duanya sama jelas bagi anda. Kosnya beberapa baris. Faedahnya lebih ramai orang boleh membetulkannya pada pukul dua pagi.

---

# 🏗️ Makmal: Dua Bentuk, Satu Jawapan

Sistem pinjaman buku. `mod mudah` sudah betul. Tugas anda: tulis kembarnya dalam bentuk ringkas, buka satu rantai, dan betulkan satu PR yang terlalu pendek.

## Kod Permulaan

`cargo new pinjaman`, kemudian `src/main.rs`. Tiada crate tambahan.

```rust
use std::num::ParseIntError;

#[derive(Debug, Clone, PartialEq)]
enum Ralat {
    TiadaBuku,
    Db,
}

struct Pinjaman {
    tajuk: &'static str,
    hari: u32,
}

/// Bilangan naskhah. 1: ada, 2: tiada rekod, 3: ada tetapi sifar, lain-lain: pangkalan data gagal.
fn cari_naskhah(id: u32) -> Result<Option<u32>, String> {
    match id {
        1 => Ok(Some(5)),
        2 => Ok(None),
        3 => Ok(Some(0)),
        _ => Err("sambungan putus".to_string()),
    }
}

/// Betul. Jangan ubah.
mod mudah {
    use super::*;

    pub fn label(id: u32) -> Result<String, Ralat> {
        let naskhah = match cari_naskhah(id) {
            Ok(Some(n)) => n,
            Ok(None) => return Err(Ralat::TiadaBuku),
            Err(_) => return Err(Ralat::Db), // projek sebenar: log sebabnya dahulu
        };
        Ok(format!("{naskhah} naskhah"))
    }

    pub fn carian(input: Option<&str>) -> Option<String> {
        match input {
            Some(teks) => {
                let teks = teks.trim();
                if teks.is_empty() {
                    None
                } else {
                    Some(teks.to_lowercase())
                }
            }
            None => None,
        }
    }

    pub fn lewat(senarai: &[Pinjaman]) -> Vec<String> {
        let mut hasil = Vec::new();
        for p in senarai {
            if p.hari > 14 {
                hasil.push(format!("{} (+{})", p.tajuk, p.hari - 14));
            }
        }
        hasil
    }

    pub fn jumlah_denda(baris: &[&str]) -> Result<u32, ParseIntError> {
        let mut jumlah = 0;
        for teks in baris {
            let hari: u32 = teks.trim().parse()?;
            jumlah += hari * 20;
        }
        Ok(jumlah)
    }
}

/// Betul, tetapi sukar dibaca. Jangan ubah.
fn paling_lewat_rantai(senarai: &[Pinjaman]) -> Option<String> {
    senarai.iter().filter(|p| p.hari > 14).max_by_key(|p| p.hari).map(|p| p.tajuk.to_uppercase())
}

// ── Kerja anda bermula di sini ───────────────────────────────

/// Tugasan 1 hingga 4: kembar bagi `mod mudah`.
mod ringkas {
    use super::*;

    pub fn label(_id: u32) -> Result<String, Ralat> {
        Ok(String::new()) // TODO: map_err, ok_or
    }

    pub fn carian(_input: Option<&str>) -> Option<String> {
        Some("TODO".to_string()) // TODO: map, filter
    }

    pub fn lewat(_senarai: &[Pinjaman]) -> Vec<String> {
        Vec::new() // TODO: filter, map, collect
    }

    pub fn jumlah_denda(_baris: &[&str]) -> Result<u32, ParseIntError> {
        Ok(1) // TODO: map, sum
    }
}

/// Tugasan 5: buka `paling_lewat_rantai` dengan `for` dan `if`.
fn paling_lewat_mudah(_senarai: &[Pinjaman]) -> Option<String> {
    Some("TODO".to_string())
}

/// Tugasan 6: PR ini diluluskan kerana pendek. Betulkan kelakuannya. Bentuknya terpulang.
fn boleh_pinjam(id: u32) -> Result<bool, Ralat> {
    Ok(cari_naskhah(id).ok().flatten().unwrap_or(0) > 0)
}

// ── Pemeriksa ────────────────────────────────────────────────

fn main() {
    let p = |tajuk, hari| Pinjaman { tajuk, hari };
    let rak = [
        vec![],
        vec![p("Angin Petang", 14)],
        vec![p("Angin Petang", 15), p("Kapal Kertas", 3), p("Rumah Hujung", 30)],
        vec![p("Lampu Jalan", 20), p("Sungai Kecil", 20)], // seri
    ];
    let denda: [&[&str]; 4] = [&[], &["3", " 4 "], &["3", "x"], &["-1"]];

    let semakan = [
        ("1. label", (1..=4).all(|id| ringkas::label(id) == mudah::label(id))),
        (
            "2. carian",
            [None, Some(""), Some("  "), Some(" RUST ")].iter().all(|i| ringkas::carian(*i) == mudah::carian(*i)),
        ),
        ("3. lewat", rak.iter().all(|r| ringkas::lewat(r) == mudah::lewat(r))),
        ("4. jumlah_denda", denda.iter().all(|d| ringkas::jumlah_denda(d) == mudah::jumlah_denda(d))),
        ("5. paling_lewat", rak.iter().all(|r| paling_lewat_mudah(r) == paling_lewat_rantai(r))),
        (
            "6. boleh_pinjam",
            [1, 2, 3, 4].map(boleh_pinjam) == [Ok(true), Err(Ralat::TiadaBuku), Ok(false), Err(Ralat::Db)],
        ),
    ];
    for (nama, ok) in &semakan {
        println!("[{}] {nama}", if *ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
}
```

```text
[ ] 1. label
[ ] 2. carian
[ ] 3. lewat
[ ] 4. jumlah_denda
[ ] 5. paling_lewat
[ ] 6. boleh_pinjam
0/6 lulus
```

## Tugasan

1. `ringkas::label`: satu baris bagi `naskhah`, dengan dua `?`.
2. `ringkas::carian`: `map` dan `filter`. Jangan lupa huruf kecil.
3. `ringkas::lewat`: `filter`, `map`, `collect`.
4. `ringkas::jumlah_denda`: `map` di dalam `map`, kemudian `sum`.
5. `paling_lewat_mudah`: gelung `for`. Perhatikan kes seri.
6. `boleh_pinjam`: empat id, empat jawapan yang berlainan. Id 2 dan id 3 **tidak** sama.

Pemeriksa membandingkan kelakuan, bukan bentuk. Memanggil `mudah::label` dari dalam `ringkas::label` akan lulus, dan tidak mengajar apa-apa.

<details>
<summary>💡 Petunjuk 1: dua `?`</summary>

`cari_naskhah(id)` ialah `Result<Option<u32>, String>`. `?` yang pertama membuang `Result`, dan yang kedua membuang `Option`. Sebelum setiap `?`, tukar ralatnya kepada `Ralat`.
</details>

<details>
<summary>💡 Petunjuk 2: darab di dalam `Result`</summary>

`teks.trim().parse::<u32>()` memberi `Result<u32, _>`. `.map(|hari| hari * 20)` pada `Result` itu mengubah isi `Ok` sahaja.
</details>

<details>
<summary>💡 Petunjuk 3: seri</summary>

Jika dua item sama besar, `max_by_key` memulangkan yang **terakhir**. Dalam gelung anda, itu bermaksud `>=`, bukan `>`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan semuanya di antara "Kerja anda bermula di sini" dan "Pemeriksa":

```rust,ignore
/// Tugasan 1 hingga 4: kembar bagi `mod mudah`.
mod ringkas {
    use super::*;

    pub fn label(id: u32) -> Result<String, Ralat> {
        // projek sebenar: map_err(log_db), seperti Pasangan 1
        let naskhah = cari_naskhah(id).map_err(|_| Ralat::Db)?.ok_or(Ralat::TiadaBuku)?;
        Ok(format!("{naskhah} naskhah"))
    }

    pub fn carian(input: Option<&str>) -> Option<String> {
        input.map(|teks| teks.trim().to_lowercase()).filter(|teks| !teks.is_empty())
    }

    pub fn lewat(senarai: &[Pinjaman]) -> Vec<String> {
        senarai
            .iter()
            .filter(|p| p.hari > 14)
            .map(|p| format!("{} (+{})", p.tajuk, p.hari - 14))
            .collect()
    }

    pub fn jumlah_denda(baris: &[&str]) -> Result<u32, ParseIntError> {
        baris.iter().map(|teks| teks.trim().parse::<u32>().map(|hari| hari * 20)).sum()
    }
}

/// Tugasan 5: buka `paling_lewat_rantai` dengan `for` dan `if`.
fn paling_lewat_mudah(senarai: &[Pinjaman]) -> Option<String> {
    let mut pilihan: Option<&Pinjaman> = None;
    for p in senarai {
        if p.hari <= 14 {
            continue; // belum lewat
        }
        match pilihan {
            Some(lama) if lama.hari > p.hari => {} // yang lama masih menang
            _ => pilihan = Some(p),                // pertama, lebih lewat, atau seri
        }
    }
    match pilihan {
        Some(p) => Some(p.tajuk.to_uppercase()),
        None => None,
    }
}

/// Tugasan 6: setiap kes ada jawapannya sendiri.
fn boleh_pinjam(id: u32) -> Result<bool, Ralat> {
    match cari_naskhah(id) {
        Ok(Some(naskhah)) => Ok(naskhah > 0),
        Ok(None) => Err(Ralat::TiadaBuku),
        Err(_) => Err(Ralat::Db), // projek sebenar: log sebabnya dahulu
    }
}
```

```text
[x] 1. label
[x] 2. carian
[x] 3. lewat
[x] 4. jumlah_denda
[x] 5. paling_lewat
[x] 6. boleh_pinjam
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Tugasan 5 menemui peraturan yang tersembunyi.** Rantai itu tidak menyebut apa-apa tentang seri, tetapi ia mempunyai jawapan. Gelung memaksa anda memilih antara `>` dan `>=`.
- **Tugasan 6 menjadi lebih panjang, dan lebih baik.** Id 1, 2, 3 dan 4 kini memberi empat jawapan.
- **Kes `[]` dan `Some("  ")` ada dalam pemeriksa.** Tanpanya, beberapa versi yang salah akan lulus.
- **Clippy menegur penyelesaian Tugasan 5:** `match` yang terakhir boleh ditulis `pilihan.map(…)`. Kami membiarkannya supaya setiap langkah kelihatan. Dalam projek sebenar, ikut clippy.

## 🏆 Cabaran

1. Tambah "paling banyak tiga tajuk" pada kedua-dua bentuk `lewat`. Bentuk mana yang lebih mudah diubah dengan betul?
2. Tulis `banding(f, g, input)` yang memulangkan input **pertama** di mana dua fungsi memberi jawapan yang berbeza.
3. `filter_map(|t| t.parse().ok())` membuang baris yang rosak. Pulangkan jumlah **dan** senarai baris yang rosak, dalam kedua-dua bentuk.
4. Rosakkan setiap fungsi dalam `mod ringkas` dengan satu perubahan kecil. Adakah pemeriksa menemui semuanya?
5. Cari pemendekan yang berbahaya dalam projek anda sendiri.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust
fn mudah(hari: &[u32]) -> Vec<u32> {
    let mut hasil = Vec::new();
    for h in hari {
        if hasil.len() == 3 {
            break;
        }
        if *h > 14 {
            hasil.push(h - 14);
        }
    }
    hasil
}

fn ringkas(hari: &[u32]) -> Vec<u32> {
    hari.iter().filter(|h| **h > 14).take(3).map(|h| h - 14).collect()
}

fn main() {
    for hari in [&[][..], &[20, 1, 30], &[20, 1, 30, 40, 50]] {
        assert_eq!(mudah(hari), ringkas(hari));
        println!("{:?}", ringkas(hari));
    }
    let salah: Vec<u32> = [20, 1, 30, 40, 50].iter().take(3).filter(|h| **h > 14).map(|h| h - 14).collect();
    println!("take dahulu: {salah:?}");
}
```

```text
[]
[6, 16]
[6, 16, 26]
take dahulu: [6, 16]
```

Rantai hanya memerlukan satu perkataan, tetapi **kedudukannya** penting: `take` sebelum `filter` bermaksud "daripada tiga yang pertama, pilih yang lewat". Kedua-duanya compile. Dalam gelung, kesilapan yang setara ialah mengira setiap `h`, bukan setiap `push`.

</details>

<details><summary>Jawapan 2</summary>

```rust
fn banding<I: Copy, O: PartialEq>(f: impl Fn(I) -> O, g: impl Fn(I) -> O, input: &[I]) -> Option<I> {
    input.iter().copied().find(|i| f(*i) != g(*i))
}

fn main() {
    let input = ["", "7", " 7", "-7", "x"];
    let mudah = |t: &str| -> Option<i32> {
        match t.trim().parse() {
            Ok(n) => Some(n),
            Err(_) => None,
        }
    };
    println!("{:?}", banding(mudah, |t| t.trim().parse::<i32>().ok(), &input));
    println!("{:?}", banding(mudah, |t| t.parse::<i32>().ok(), &input)); // terlupa trim
    println!("{:?}", banding(mudah, |t| t.parse::<i32>().ok(), &["", "7", "x"])); // input lemah
}
```

```text
None
Some(" 7")
None
```

Baris ketiga ialah pengajarannya. Versi yang terlupa `trim` lulus kerana tiada input dengan ruang. `None` bermaksud "tiada beza **bagi input ini**", bukan "sama".

</details>

<details><summary>Jawapan 3</summary>

```rust
fn mudah<'a>(baris: &[&'a str]) -> (i64, Vec<&'a str>) {
    let mut jumlah = 0;
    let mut rosak = Vec::new();
    for teks in baris {
        match teks.parse::<i64>() {
            Ok(n) => jumlah += n,
            Err(_) => rosak.push(*teks),
        }
    }
    (jumlah, rosak)
}

fn ringkas<'a>(baris: &[&'a str]) -> (i64, Vec<&'a str>) {
    baris.iter().fold((0, Vec::new()), |(jumlah, mut rosak), teks| match teks.parse::<i64>() {
        Ok(n) => (jumlah + n, rosak),
        Err(_) => {
            rosak.push(*teks);
            (jumlah, rosak)
        }
    })
}

fn main() {
    let baris = ["120", "35o", "80", "8O"];
    assert_eq!(mudah(&baris), ringkas(&baris));
    println!("{:?}", mudah(&baris));
}
```

```text
(200, ["35o", "8O"])
```

Dua hasil daripada satu laluan: di sini gelung **menang**. `fold` membawa kedua-duanya melalui setiap langkah, dan pembaca perlu mengikutinya. Tiada senior akan menyuruh anda menukar `mudah` ini.

</details>

<details><summary>Jawapan 4</summary>

Kami mencuba lapan perubahan pada penyelesaian. Pemeriksa menemui kelapan-lapannya:

| Fungsi | Perubahan | Ditemui? |
|---|---|---|
| `label` | tukar `Ralat::Db` dengan `Ralat::TiadaBuku` | ya |
| `carian` | buang `trim()` | ya |
| `carian` | buang `to_lowercase()` | ya |
| `carian` | buang `filter` | ya |
| `lewat` | `> 14` menjadi `>= 14` | ya |
| `jumlah_denda` | buang `trim()` | ya |
| `jumlah_denda` | `filter_map(… .ok())` | ya |
| `paling_lewat_mudah` | `lama.hari > p.hari` menjadi `>=` | ya |

Kemudian kami membuang `Pinjaman` 14 hari dan pasangan seri daripada `rak`. Dua perubahan, `>= 14` dan `>=`, kini **tidak** ditemui. Data sempadan itulah yang membuat pemeriksa berguna, bukan bilangan kesnya.

</details>

<details><summary>Jawapan 5</summary>

```bash
grep -rnE '\.ok\(\)|unwrap_or(_default)?\(|filter_map|let _ =|map_err\(\|_\|' src/
```

Bagi setiap baris, tanya satu soalan: *apabila ini gagal, siapa yang tahu?*

| Jawapan | Tindakan |
|---|---|
| pengguna atau log | biarkan |
| tiada siapa, dan nilainya hanya hiasan | tambah komen "kenapa" |
| tiada siapa, dan nilainya **disimpan, dikira atau dibayar** | betulkan hari ini |

Mulakan daripada tempat nilai itu **pergi**, bukan daripada bilangan hasil `grep`. Satu `unwrap_or(0)` yang masuk ke dalam harga lebih penting daripada dua puluh yang masuk ke dalam tajuk halaman.

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.**

```rust
fn main() {
    let v = ["1", "dua", "3"];
    let a: Vec<i32> = v.iter().filter_map(|t| t.parse().ok()).collect();
    let b: Result<Vec<i32>, _> = v.iter().map(|t| t.parse::<i32>()).collect();
    println!("{} {}", a.len(), b.is_ok());
}
```

<details><summary>Jawapan</summary>

`2 false`. Yang pertama membuang `"dua"` dengan senyap. Yang kedua berhenti di situ dan memberitahu anda.
</details>

**2. Pilihan berganda.** Yang mana sebab yang baik untuk **menahan** sebuah PR?

- A) `match` boleh menjadi `?`  B) gelung boleh menjadi `map`  C) `Err(_) => 0` pada harga  D) terlalu banyak pembolehubah

<details><summary>Jawapan</summary>

**C.** Ia mengubah apa yang pengguna bayar. Selebihnya cadangan.
</details>

**3. Cari bug.** `let id = sesi.id.unwrap_or(cipta_sesi());`

<details><summary>Jawapan</summary>

`cipta_sesi()` berjalan setiap kali, walaupun `sesi.id` sudah ada. Guna `unwrap_or_else(cipta_sesi)`, atau `match`.
</details>

**4. Betulkan.** `padam(id)?; Ok("dipadam")`, dan `padam` memulangkan `Result<bool, _>`.

<details><summary>Jawapan</summary>

`Ok(false)` diabaikan. `if !padam(id)? { return Err(Ralat::Tiada); }`.
</details>

**5. Terangkan.** Kenapa `.await` di dalam `and_then` gagal, sedangkan `.await` di dalam `match` berjaya?

<details><summary>Jawapan</summary>

`and_then` menerima closure, iaitu fungsi lain yang bukan `async`. Cabang `match` masih sebahagian daripada fungsi `async` itu sendiri.
</details>

**6. Senario.** Rakan baharu menulis 40 baris `match` yang betul dan diuji. Anda boleh menulisnya dalam 12 baris.

<details><summary>Jawapan</summary>

Luluskan. Tunjukkan versi 12 baris sebagai **cadangan**, dan terangkan satu pasangan. Jika anda mahu fail itu berubah, buat PR sendiri dengan perbandingan input yang sama.
</details>

---

# 📌 Intipati

- Panjang ialah gaya. Kes yang hilang ialah pepijat.
- Kira cabangnya: ada, tiada, gagal. Kedua-dua bentuk mesti menjawab ketiga-tiganya.
- `.ok()`, `unwrap_or(0)` dan `filter_map` boleh menyembunyikan kegagalan. Tanya ke mana nilai itu pergi.
- Baca rantai dengan memberi nama dan jenis kepada setiap langkah.
- Senior dikenali melalui soalannya, bukan melalui bilangan barisnya.
- Menukar bentuk mesti dibuktikan dengan input yang sama, termasuk kes sempadan.
- Komen semakan: **wajib** atau **cadangan**.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Chaining & Idiomatic](chaining_idiomatic.md) | **Seterusnya:** menulis rantai yang kekal mudah dibaca |
| [Idiomatic Rust](idiomatic_rust.md) | nama, jenis parameter dan anti-pattern |
| [unwrap vs ?](unwrap_vs_question_mark.md) | siapa patut menangani sesuatu kegagalan |
| [Closures & Iterators](closures_iterators.md) | asas `map`, `filter` dan `collect` |
| [Tooling](tooling.md) | clippy, dan bila cadangannya perlu dinilai |
| [Unit Testing](unit_testing.md) | membuktikan ujian boleh merah |

---

# 📋 Rujukan Pantas: Tukar Bentuk

| Kerja | Mudah | Ringkas |
|---|---|---|
| cari satu rekod | `match` tiga cabang | `.map_err(f)?.ok_or(r)?` |
| semak input | `if … { return … }` | sama. Jangan pendekkan |
| ralat jika `false` | `match` tiga cabang | `if !f()? { return Err(r); }` |
| kosong → tiada | `match` dan `if` | `.map(…).filter(…)` |
| pilih daripada senarai | `for`, `if`, `push` | `.filter(…).map(…).collect()` |
| jumlah yang boleh gagal | `for` dan `?` | `.map(…).sum::<Result<_, _>>()` |
| dua hasil serentak | `for` | tiada yang lebih baik |
| ada `.await` di dalam | `match` | `f(x?).await`, jika `None` patut keluar |

### Sebelum anda memendekkan

- [ ] Setiap cabang masih ada jawapannya
- [ ] Tiada ralat yang bertukar menjadi `0`, `""` atau senarai kosong
- [ ] Kesan sampingan (log, simpanan) masih berlaku bilangan kali yang sama
- [ ] Susunan semakan tidak berubah
- [ ] Kedua-dua versi diuji dengan input yang sama
- [ ] Anda boleh menerangkan versi baharu kepada orang lain dalam satu ayat

---

*Kod yang baik bukan yang paling pendek. Ia yang paling sedikit menyembunyikan.* 🦀
