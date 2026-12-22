# 🔁 Closures & Iterators — Asas untuk Pemula

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md), [Vector](vector.md)
>
> 🎯 **Anda akan boleh:**
> - tulis closure dan bezakan cara tangkap (`&`, `&mut`, `move`) daripada trait (`Fn`, `FnMut`, `FnOnce`)
> - guna `iter`/`iter_mut`/`into_iter`, `map`, `filter`, `collect` dan faham iterator malas
> - terima dan pulangkan closure (`impl Fn`, `F: FnMut`, `Box<dyn Fn>`)
> - baca dan betulkan 5 ralat closure dan iterator yang paling biasa
>
> ➡️ **Seterusnya:** [Smart Pointers](smart_pointers.md) · 🔗 **Berkaitan:** [Chaining & Idiomatic](chaining_idiomatic.md), [Vector](vector.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk: closure (sintaks, tangkapan, `Fn`/`FnMut`/`FnOnce`,
> `move`, closure sebagai parameter dan nilai pulangan) dan asas iterator (`iter`/`iter_mut`/
> `into_iter`, `map`/`filter`/`collect`, method biasa, sifat malas). Gaya rantai yang panjang
> ada dalam [Chaining & Idiomatic](chaining_idiomatic.md); iterator untuk jenis sendiri
> (`impl Iterator`) ada dalam [Design Patterns › Iterator Pattern](design_patterns.md#bahagian-4-iterator-pattern-).

---

## 🎬 Senario: Laporan Jualan Tiga Cawangan

Setiap petang, tiga cawangan kedai menghantar fail teks jualan:

```text
KB,beras,10,2600
KB,gula,5,320
PC,minyak,6,1290
KB,minyak,x,1290      ← baris rosak (kuantiti bukan nombor)
...
```

Pengurus mahu laporan: jumlah setiap cawangan, tiga produk terlaris, dan senarai transaksi
besar. Dalam PHP anda akan menulis `array_filter`, `array_map`, `usort` dengan *callback*.
Dalam Rust, alatnya ialah **closure** (fungsi kecil tanpa nama yang boleh "membawa" nilai dari
sekelilingnya) dan **iterator** (cara melalui koleksi satu elemen demi satu elemen).

Soalan yang akan dijawab oleh bab ini:

- Kenapa sesetengah closure perlu `mut`, dan sesetengah hanya boleh dipanggil sekali?
- Bagaimana menghantar "penapis" sebagai parameter, atau memulangkannya daripada fungsi?
- Kenapa `.map(...)` tanpa `.collect()` tidak berbuat apa-apa?
- Loop `for` atau iterator: mana yang patut digunakan?

## 🤔 Fikir Dulu

1. `let tambah = |n| jumlah += n;` kemudian `tambah(5);`. Kenapa compiler menolak?
2. Closure yang ditulis dengan `move` — adakah ia hanya boleh dipanggil sekali?
3. `v.iter().map(|x| x * 2);` sebagai satu baris sendiri. Berapa kali `x * 2` dikira?
4. Bolehkah dua closure yang kelihatan sama diletakkan dalam dua cabang `if`/`else`?

---

## 🗺️ Visual: Closure Itu Struct Kecil

```text
let kadar = 8;
let nama = String::from("Ali");
let mut kiraan = 0;

let c = move || println!("{nama}");      let d = |h| h * kadar;      let mut e = || kiraan += 1;
┌──────────────────────┐                 ┌───────────────────┐       ┌─────────────────────────┐
│ closure c            │                 │ closure d         │       │ closure e               │
│  nama: String (milik)│                 │  kadar: &i32      │       │  kiraan: &mut i32       │
└──────────────────────┘                 └───────────────────┘       └─────────────────────────┘
 hanya membaca → Fn                       hanya membaca → Fn          mengubah → FnMut
 (move menentukan CARA tangkap,
  badan menentukan TRAIT)

Iterator: hujung rantai "menarik" satu elemen pada satu masa

  collect() ──tarik──► take(2) ──tarik──► filter ──tarik──► map ──tarik──► iter() ──► [1,2,3,4,5]
            ◄─nilai──           ◄─nilai──          ◄─nilai──     ◄─nilai──
```

## 🎒 Analogi: Beg Galas dan Tali Sawat

**Closure ialah pekerja yang membawa beg galas.** Sebelum keluar, dia memasukkan apa yang
diperlukan dari rumah (pembolehubah di sekelilingnya):

- **`Fn`**: dia hanya **melihat** barang dalam beg. Boleh diutus berkali-kali.
- **`FnMut`**: dia **menconteng** barang itu (contohnya menambah kiraan). Boleh diutus berkali-kali,
  tetapi hanya seorang pada satu masa, dan anda mesti membenarkannya mengubah (`mut`).
- **`FnOnce`**: dia **memberikan** barang itu kepada orang lain. Selepas itu beg kosong, jadi dia
  hanya boleh diutus sekali.
- **`move`**: barang dimasukkan ke beg sebagai **milik** pekerja, bukan dipinjam. Itu tidak
  bermakna dia akan memberikannya: dia masih boleh sekadar melihat (`Fn`).

**Iterator ialah tali sawat kilang yang hanya bergerak bila hujungnya menarik.** Stesen
`map` dan `filter` tidak berbuat apa-apa sehingga seseorang di hujung (`collect`, `sum`, `for`)
meminta barang seterusnya.

---

## Peta Pembelajaran

```text
Bab 1  → Closure: fungsi tanpa nama
Bab 2  → Closure menangkap variable (Fn, FnMut, FnOnce, move)
Bab 3  → Iterator: iter() vs iter_mut() vs into_iter()
Bab 4  → map, filter, collect — trio paling penting
Bab 5  → Method iterator yang selalu digunakan
Bab 6  → Iterator itu MALAS (lazy)
Bab 7  → Loop for vs iterator — bila guna mana
Bab 8  → Closure sebagai parameter dan nilai pulangan
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 5 ralat
🏗️     → Makmal: Laporan Jualan
```

---

# BAB 1: Closure — Fungsi Tanpa Nama 🎯

PHP:

```php
$gandaDua = fn($x) => $x * 2;
echo $gandaDua(5); // 10
```

Rust:

```rust
fn main() {
    let ganda_dua = |x: i32| x * 2;          // closure satu baris
    println!("{}", ganda_dua(5));            // 10

    let tambah = |a: i32, b: i32| -> i32 {   // closure berbilang baris
        let hasil = a + b;
        hasil                                // baris terakhir tanpa ; = nilai pulangan
    };
    println!("{}", tambah(2, 3));            // 5

    let salam = || println!("Hai!");         // tiada parameter
    salam();
}
```

```text
Anatomi closure:

   |x: i32|  x * 2
   ───┬───   ──┬──
      │        └── badan (body) — ungkapan yang dipulangkan
      └── parameter dalam | |  (jenis boleh diteka oleh compiler)
```

> 📝 Jenis parameter biasanya **boleh ditinggalkan**: compiler meneka daripada cara closure
> digunakan, contohnya `let ganda = |x| x * 2;`. Sekali diteka, jenis itu tetap: memanggil
> `ganda(5)` kemudian `ganda(2.5)` ialah ralat.

---

# BAB 2: Closure Menangkap Variable 🪤

Beza besar dengan fungsi biasa: closure boleh **guna variable di luar** dirinya.

```rust
fn main() {
    let kadar_cukai_peratus = 8;

    // Closure "menangkap" kadar_cukai_peratus dari luar
    let kira_cukai = |harga_sen: u32| harga_sen * kadar_cukai_peratus / 100;
    println!("{} sen", kira_cukai(10_000)); // 800 sen

    // fn biasa TIDAK boleh buat begini:
    // fn kira(harga: u32) -> u32 { harga * kadar_cukai_peratus / 100 } // ❌ can't capture
}
```

PHP perlu `use` untuk ini (`function($h) use ($kadarCukai) {..}`). Rust melakukannya secara
automatik, dan memilih cara tangkapan paling ringan yang mencukupi.

Dua soalan berbeza, dua jawapan berbeza:

| Soalan | Ditentukan oleh | Pilihan |
|---|---|---|
| **Bagaimana** pembolehubah ditangkap? | Badan closure, kecuali anda tulis `move` | Pinjam `&`, pinjam `&mut`, atau ambil milik (`move`) |
| **Trait** apa yang closure laksanakan? | Apa yang badan **buat** dengan tangkapannya | `Fn`, `FnMut`, `FnOnce` |

| Badan closure buat apa pada tangkapan | Trait | Boleh dipanggil |
|---|---|---|
| Baca sahaja | `Fn` (juga `FnMut` dan `FnOnce`) | Berkali-kali |
| Ubah | `FnMut` (juga `FnOnce`) | Berkali-kali; closure mesti `let mut` |
| Pindahkan keluar (pulangkan, drop, beri kepada fungsi lain) | `FnOnce` sahaja | Sekali sahaja |

```rust
fn main() {
    // Fn — baca sahaja
    let nama = String::from("Ali");
    let cetak = || println!("Nama: {}", nama);
    cetak();
    cetak();
    println!("masih boleh guna nama: {}", nama); // ✔ hanya dipinjam

    // FnMut — ubah variable luar
    let mut kiraan = 0;
    let mut tambah = || kiraan += 1;   // closure itu sendiri mesti `mut`
    tambah();
    tambah();
    println!("kiraan = {}", kiraan);   // 2

    // FnOnce — pindahkan pemilikan keluar
    let mesej = String::from("selamat tinggal");
    let buang = || mesej;              // pulangkan mesej → move keluar
    let dapat = buang();
    // buang();                        // ❌ sudah digunakan (Ralat 2)
    println!("{}", dapat);
}
```

## `move` — Paksa Ambil Pemilikan

Bila closure perlu hidup **lebih lama** daripada pembolehubah asal (contohnya dihantar ke
thread, atau dipulangkan daripada fungsi), guna `move`:

```rust
use std::thread;

fn main() {
    let data = vec![1, 2, 3];

    // Tanpa `move`: ralat E0373 — thread mungkin hidup lebih lama daripada `data` (Ralat 3)
    let handle = thread::spawn(move || {
        println!("Dalam thread: {:?}", data);
    });

    handle.join().unwrap();
    // println!("{:?}", data); // ❌ data sudah dipindah ke thread
}
```

> ⚠️ `move` **tidak** menjadikan closure `FnOnce`. Closure `move` yang hanya membaca
> tangkapannya masih `Fn` dan boleh dipanggil berkali-kali (lihat [Di Bawah Tabir](#-di-bawah-tabir-apa-sebenarnya-berlaku)).

> 💡 Anda akan jumpa `move ||` banyak kali dalam [Multithreading](multithreading.md) dan
> `async move {}` dalam [Async](async.md).

---

## 🧠 Brain Teaser #1

Kenapa kod ini tak compile, dan apa pembetulan paling kecil?

```rust,compile_fail,E0596
fn main() {
    let mut jumlah = 0;
    let tambah = |n: i32| jumlah += n;
    tambah(5);
    println!("{}", jumlah);
}
```

<details>
<summary>👀 Jawapan</summary>

Closure itu **mengubah** `jumlah`, jadi ia `FnMut`, dan memanggil `FnMut` perlukan pengikatan
`mut`. Output sebenar (rustc 1.100.1):

```text
error[E0596]: cannot borrow `tambah` as mutable, as it is not declared as mutable
 --> src\bin\e1.rs:4:5
  |
3 |     let tambah = |n: i32| jumlah += n;
  |                           ------ calling `tambah` requires mutable binding due to mutable borrow of `jumlah`
4 |     tambah(5);
  |     ^^^^^^ cannot borrow as mutable
  |
help: consider changing this to be mutable
  |
3 |     let mut tambah = |n: i32| jumlah += n;
  |         +++
```

Betulkan: `let mut tambah = |n: i32| jumlah += n;`

Perhatikan juga: `println!("{}", jumlah)` hanya OK kerana closure **tidak digunakan lagi** selepas
itu. Kalau closure dipanggil semula selepas `println!`, pembolehubah itu masih dipinjam `&mut`
oleh closure, dan compiler menolak. Output sebenar untuk contoh yang sama dengan pembolehubah
`kiraan` (`let mut tambah = || kiraan += 1; tambah(); println!(..kiraan..); tambah();`):

```text
error[E0502]: cannot borrow `kiraan` as immutable because it is also borrowed as mutable
 --> src\bin\e6.rs:5:25
  |
3 |     let mut tambah = || kiraan += 1;
  |                      -- ------ first borrow occurs due to use of `kiraan` in closure
  |                      |
  |                      mutable borrow occurs here
4 |     tambah();
5 |     println!("kiraan = {kiraan}");
  |                         ^^^^^^ immutable borrow occurs here
6 |     tambah();
  |     ------ mutable borrow later used here
```
</details>

---

# BAB 3: Iterator — Tiga Cara Lalu Koleksi 🚶

```rust
fn main() {
    let mut nombor = vec![1, 2, 3];

    // 1. iter() — PINJAM setiap elemen (&T). Vec masih boleh guna selepas ini.
    for n in nombor.iter() {
        println!("baca {}", n);          // n: &i32
    }

    // 2. iter_mut() — PINJAM UNTUK UBAH (&mut T)
    for n in nombor.iter_mut() {
        *n *= 10;                         // * = "ikut rujukan ke nilai sebenar"
    }
    println!("{:?}", nombor);             // [10, 20, 30]

    // 3. into_iter() — AMBIL PEMILIKAN (T). Vec habis digunakan.
    for n in nombor.into_iter() {
        println!("milik {}", n);          // n: i32
    }
    // println!("{:?}", nombor);          // ❌ nombor sudah dipindah
}
```

| Tulis | Sama dengan | Dapat | Koleksi selepas itu |
|---|---|---|---|
| `for x in &v` | `v.iter()` | `&T` | Masih ada |
| `for x in &mut v` | `v.iter_mut()` | `&mut T` | Masih ada (mungkin berubah) |
| `for x in v` | `v.into_iter()` | `T` | **Hilang** (dipindah) |

> 💡 **Petua pemula:** Mula dengan `for x in &v`. Tukar ke `&mut v` kalau perlu ubah. Guna
> `for x in v` hanya bila anda tak perlukan `v` lagi.

---

# BAB 4: map, filter, collect — Trio Paling Penting 🧪

PHP:

```php
$gaji = [3000, 4500, 2800, 5200];
$tinggi = array_filter($gaji, fn($g) => $g > 3000);
$naik   = array_map(fn($g) => $g * 1.1, $tinggi);
```

Rust (wang dalam **integer**, kenaikan 10% sebagai `* 110 / 100`):

```rust
fn main() {
    let gaji: Vec<u32> = vec![3000, 4500, 2800, 5200];

    let naik: Vec<u32> = gaji
        .iter()                     // 1. mula iterator (pinjam)
        .filter(|&&g| g > 3000)     // 2. tapis — simpan yang true
        .map(|g| g * 110 / 100)     // 3. ubah setiap elemen
        .collect();                 // 4. kumpul jadi koleksi baru

    println!("{:?}", naik);         // [4950, 5720]
}
```

Dengan `f64` dan `* 1.1`, output sebenar ialah `[4950.0, 5720.000000000001]`: float ialah
anggaran binari. Untuk wang, guna integer sen ([Currency Handling](currency_handling_rust.md)).

```text
Aliran data:

[3000, 4500, 2800, 5200]
   │ .iter()
   ▼
 &3000  &4500  &2800  &5200
   │ .filter(> 3000)
   ▼
        &4500         &5200
   │ .map(* 110 / 100)
   ▼
        4950          5720
   │ .collect()
   ▼
Vec [4950, 5720]
```

## Kenapa `|&&g|` dalam filter?

`iter()` beri `&u32`, dan `filter` pula beri **rujukan kepada item** itu → `&&u32`. Corak `|&&g|`
"buka" kedua-dua `&`. Cara lain yang sama maksud:

```rust
fn main() {
    let v = vec![1, 5, 10];
    let a: Vec<_> = v.iter().filter(|&&x| x > 3).collect();  // buka dalam corak
    let b: Vec<_> = v.iter().filter(|x| **x > 3).collect();  // buka dengan **
    println!("{:?} {:?}", a, b);                             // [5, 10] [5, 10]
}
```

> 📝 Jangan risau hafal — kalau salah, compiler akan cadang `*` di tempat yang betul.

## `collect()` Perlu Tahu Jenis Hasil

```rust
use std::collections::HashMap;

fn main() {
    let nama = vec!["Ali", "Siti", "Amin"];

    let v: Vec<String> = nama.iter().map(|n| n.to_uppercase()).collect();
    let teks: String = nama.iter().map(|n| n.chars().next().unwrap()).collect();
    let peta: HashMap<&str, usize> = nama.iter().map(|n| (*n, n.len())).collect();

    println!("{:?}", v);     // ["ALI", "SITI", "AMIN"]
    println!("{}", teks);    // ASA
    println!("{:?}", peta.get("Siti")); // Some(4)

    // Atau dengan "turbofish" ::<> bila tiada anotasi jenis:
    let jumlah_huruf = nama.iter().map(|n| n.len()).collect::<Vec<_>>();
    println!("{:?}", jumlah_huruf); // [3, 4, 4]
}
```

`collect` boleh menghasilkan banyak jenis koleksi, jadi tanpa anotasi compiler tidak tahu mana
satu (Ralat 4).

---

# BAB 5: Method Iterator yang Selalu Digunakan 🧰

```rust
fn main() {
    let markah = vec![78, 92, 45, 88, 61];

    let jumlah: i32 = markah.iter().sum();                     // array_sum
    let bil = markah.iter().count();                           // count
    let tertinggi = markah.iter().max();                       // max → Option
    let ada_gagal = markah.iter().any(|&m| m < 50);            // ada sekurang-kurangnya satu?
    let semua_lulus = markah.iter().all(|&m| m >= 40);         // semua?
    let pertama_a = markah.iter().find(|&&m| m >= 90);         // cari pertama → Option
    let kedudukan = markah.iter().position(|&m| m == 88);      // array_search → Option<usize>

    println!("jumlah={jumlah} bil={bil} max={:?}", tertinggi); // 364 5 Some(92)
    println!("{ada_gagal} {semua_lulus} {:?} {:?}", pertama_a, kedudukan);

    // enumerate — dapat indeks (foreach ($arr as $i => $v))
    for (i, m) in markah.iter().enumerate() {
        println!("#{} → {}", i + 1, m);
    }

    // take / skip — ambil/langkau n elemen
    let tiga_pertama: Vec<_> = markah.iter().take(3).collect();
    println!("{:?}", tiga_pertama);                            // [78, 92, 45]

    // zip — gabung dua senarai berpasangan
    let nama = ["Ali", "Siti", "Amin"];
    for (n, m) in nama.iter().zip(markah.iter()) {
        println!("{n}: {m}");
    }

    // fold — kumpul jadi satu nilai (array_reduce)
    let hasil_darab = [1, 2, 3, 4].iter().fold(1, |acc, x| acc * x);
    println!("{}", hasil_darab);                               // 24
}
```

| PHP | Rust |
|---|---|
| `array_map` | `.map()` |
| `array_filter` | `.filter()` |
| `array_reduce` | `.fold()` |
| `array_sum` | `.sum()` |
| `in_array` | `.any(..)` atau `.contains(&x)` (pada Vec/slice) |
| `array_search` | `.position()` |
| `array_slice` | `.skip(n).take(m)` |
| `array_keys` + nilai | `.enumerate()` |
| `array_combine` | `.zip()` |
| `usort` | `.sort_by(...)` / `.sort_by_key(...)` pada `Vec` (bukan iterator) |

---

# BAB 6: Iterator Itu Malas (Lazy) 😴

Iterator **tidak buat apa-apa** sehingga ada yang "menggunakannya" (`collect`, `sum`, `for`, dll.).
Baris ini tidak mencetak apa-apa:

```rust
fn main() {
    let v = vec![1, 2, 3];
    v.iter().map(|x| {
        println!("proses {}", x);
        x * 2
    });
}
```

Compiler memberi amaran (output sebenar):

```text
warning: unused `Map` that must be used
 --> src\bin\w1.rs:3:5
  |
3 | /     v.iter().map(|x| {
4 | |         println!("proses {}", x);
5 | |         x * 2
6 | |     });
  | |______^
  |
  = note: iterators are lazy and do nothing unless consumed
  = note: `#[warn(unused_must_use)]` (part of `#[warn(unused)]`) on by default
help: use `let _ = ...` to ignore the resulting value
```

⚠️ Kalau hasilnya diikat kepada pembolehubah, contohnya `let _malas = v.iter().map(...);`,
**tiada amaran langsung**, tetapi map tetap tidak berjalan. Pembolehubah berawalan `_` memberitahu
compiler "saya sengaja tidak menggunakannya".

Bila sesuatu di hujung menarik, elemen diproses **satu demi satu melalui seluruh rantai**, bukan
satu langkah demi satu langkah. Output sebenar:

```rust
fn main() {
    let v = vec![1, 2, 3, 4, 5];
    let hasil: Vec<i32> = v
        .iter()
        .map(|x| {
            println!("map {x}");
            x * 10
        })
        .filter(|x| {
            println!("  filter {x}");
            *x > 10
        })
        .take(2)
        .collect();
    println!("{:?}", hasil);
}
```

```text
map 1
  filter 10
map 2
  filter 20
map 3
  filter 30
[20, 30]
```

`map 4` dan `map 5` tidak pernah berjalan: `take(2)` sudah mendapat dua elemen dan berhenti
menarik. Rantai seperti ini juga tidak membina `Vec` sementara di setiap langkah.

---

## 🧠 Brain Teaser #2

Apakah output?

```rust
fn main() {
    let v = vec![1, 2, 3, 4, 5, 6];
    let x: i32 = v.iter()
        .filter(|&&n| n % 2 == 0)
        .map(|n| n * n)
        .sum();
    println!("{}", x);
}
```

<details>
<summary>👀 Jawapan</summary>

`56` — nombor genap 2, 4, 6 → kuasa dua 4, 16, 36 → jumlah 56.
</details>

---

# BAB 7: Loop `for` vs Iterator — Bila Guna Mana? ⚖️

**Kelajuan:** dalam build release, kedua-duanya selalunya dekat, tetapi jangan anggap sama.
Untuk rantai `filter`/`map`/`sum` seperti Bab 4, ukuran criterion dalam
[Benchmarking › loop atau iterator](benchmarking.md#siti-loop-for-atau-iterator) mendapati
iterator kira-kira 20–30% **lebih laju** dalam release, manakala dalam build debug loop yang
lebih laju. Kalau kelajuan penting, ukur. Kalau tidak, pilih yang lebih mudah dibaca:

| Situasi | Pilihan |
|---|---|
| Ubah/tapis koleksi jadi koleksi baru | Iterator (`map`/`filter`/`collect`) |
| Kira satu nilai (jumlah, max, ada/tiada) | Iterator (`sum`/`max`/`any`) |
| Banyak `if`, `break`, `continue`, `?` | Loop `for` |
| Kesan sampingan (print, tulis fail, simpan DB) | Loop `for` |

```rust
fn main() {
    let harga_sen: Vec<u32> = vec![1250, 3000, 725];

    // ✔ Iterator sesuai — transform + kumpul
    let dengan_cukai: Vec<u32> = harga_sen.iter().map(|h| h * 106 / 100).collect();

    // ✔ Loop sesuai — ada logik & kesan sampingan
    for (i, h) in dengan_cukai.iter().enumerate() {
        if *h > 3000 {
            println!("Item {} mahal: {} sen", i, h);
            continue;
        }
        println!("Item {}: {} sen", i, h);
    }
}
```

---

# BAB 8: Closure sebagai Parameter dan Nilai Pulangan 📨

Fungsi yang menerima "kelakuan" sebagai parameter (seperti `map` dan `filter` sendiri) meminta
salah satu trait closure. Peraturannya: **minta trait yang paling longgar** yang anda perlukan,
supaya pemanggil boleh memberi lebih banyak jenis closure.

| Fungsi anda memanggil closure itu | Minta | Pemanggil boleh beri |
|---|---|---|
| Sekali sahaja | `FnOnce` | Semua closure |
| Berkali-kali; closure boleh ubah keadaan | `FnMut` | Closure `Fn` dan `FnMut` |
| Berkali-kali melalui `&` (contohnya dikongsi, atau dari beberapa thread) | `Fn` | Closure `Fn` sahaja |

```rust
// Terima closure: minta trait yang PALING LONGGAR yang fungsi anda perlukan
fn ulang<F: FnMut()>(kali: usize, mut f: F) {
    for _ in 0..kali {
        f();
    }
}

fn guna_sekali<F: FnOnce() -> String>(f: F) -> String {
    f()
}

fn untuk_setiap(nombor: &[i32], f: impl Fn(i32) -> i32) -> Vec<i32> {
    nombor.iter().map(|&n| f(n)).collect()
}

// Pulangkan closure: `move` supaya `faktor` dibawa keluar bersama closure
fn pengganda(faktor: i32) -> impl Fn(i32) -> i32 {
    move |x| x * faktor
}

fn main() {
    let mut kiraan = 0;
    ulang(3, || kiraan += 1);
    println!("kiraan = {kiraan}");

    let nama = String::from("Aminah");
    println!("{}", guna_sekali(move || nama + " bt. Ali"));

    let kali_tiga = pengganda(3);
    println!("{:?}", untuk_setiap(&[1, 2, 3], &kali_tiga));
    println!("{:?}", untuk_setiap(&[1, 2, 3], |n| n + 100));

    // Closure yang berlainan dalam satu koleksi → Box<dyn Fn>
    let kadar_ahli = 90;
    let harga = 1_000;
    let peraturan: Vec<(&str, Box<dyn Fn(u32) -> u32>)> = vec![
        ("biasa", Box::new(|h| h)),
        ("ahli", Box::new(move |h| h * kadar_ahli / 100)),
        ("separuh", Box::new(|h| h / 2)),
    ];
    for (jenis, kira) in &peraturan {
        println!("{jenis:<8} {} sen", kira(harga));
    }

    // Closure biasa sebagai hujah method std: susun ikut kunci
    let mut pekerja = vec![("Siti", 4500), ("Ali", 3000), ("Amin", 5200)];
    pekerja.sort_by_key(|&(_, gaji)| std::cmp::Reverse(gaji));
    println!("{:?}", pekerja);
}
```

Output sebenar:

```text
kiraan = 3
Aminah bt. Ali
[3, 6, 9]
[101, 102, 103]
biasa    1000 sen
ahli     900 sen
separuh  500 sen
[("Amin", 5200), ("Siti", 4500), ("Ali", 3000)]
```

Tiga cara menulis jenis closure:

| Tulis | Bila | Kos |
|---|---|---|
| `F: Fn(i32) -> i32` (generic) atau `impl Fn(i32) -> i32` | Satu closure tertentu setiap panggilan | Tiada: compiler menjana versi khusus (*static dispatch*) |
| `-> impl Fn(i32) -> i32` | Pulangkan **satu** jenis closure | Tiada |
| `Box<dyn Fn(i32) -> i32>` / `&dyn Fn(...)` | Beberapa closure **berlainan** dalam satu koleksi atau satu pembolehubah | Satu alokasi (untuk `Box`) dan panggilan melalui *vtable* |

Static vs dynamic dispatch secara umum: [Trait System](trait_system.md).

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | Setiap closure menjadi **struct tanpa nama** yang medannya ialah tangkapan, dan compiler melaksanakan `FnOnce`/`FnMut`/`Fn` untuknya berdasarkan badan closure |
| **Masa compile** | Setiap closure mempunyai jenisnya **sendiri**, walaupun kodnya sama (Ralat 5) |
| **Masa compile** | Rantai iterator ialah struct bersarang: `Take<Filter<Map<Iter<i32>, ..>, ..>>`. Tiada kerja dibuat semasa membinanya |
| **Masa runtime** | Memanggil closure = memanggil method pada struct itu; biasanya di-*inline* sepenuhnya dalam release |
| **Masa runtime** | `collect`/`sum`/`for` memanggil `next()` berulang kali; setiap `next()` menarik satu elemen melalui seluruh rantai (Bab 6) |

Butiran yang patut anda tahu, semua diuji dengan rustc 1.100.1, edition 2024, sistem 64-bit:

1. **Saiz closure = saiz tangkapannya.** Output sebenar `std::mem::size_of_val`:

   ```text
   tiada tangkapan : 0 bait
   pinjam &u64     : 8 bait
   move String     : 24 bait
   ```

2. **`move` menentukan cara tangkap, bukan trait.** Closure `move || s.len()` memiliki `s`
   tetapi hanya membacanya, jadi ia `Fn`: memanggilnya dua kali memberi `3 3`.
3. **Hierarki trait:** setiap `Fn` juga `FnMut`, dan setiap `FnMut` juga `FnOnce`. Sebab itu
   fungsi yang meminta `FnOnce` menerima semua closure.
4. **Tangkapan medan berasingan (edition 2021 ke atas).** Closure `|| p.gaji += 500` hanya
   meminjam `p.gaji`, bukan seluruh `p`. Semasa closure itu hidup, `p.nama` masih boleh dibaca.
   Ujian sebenar mencetak `nama masih boleh dibaca: Aminah` sebelum memanggil closure itu.
5. **Closure tanpa tangkapan boleh menjadi penunjuk fungsi.** `let f: fn(u32) -> u32 = |x| x * 2;`
   sah. Sebab itu dua closure **tanpa** tangkapan dalam cabang `if`/`else` sebenarnya compile:
   kedua-duanya ditukar kepada jenis `fn` yang sama. Sebaik sahaja satu menangkap sesuatu, anda
   mendapat Ralat 5.
6. **Iterator untuk jenis sendiri:** laksanakan `Iterator` dengan satu method `next()`, dan anda
   mendapat semua method dalam Bab 5 secara percuma. Contoh:
   [Design Patterns › Iterator Pattern](design_patterns.md#bahagian-4-iterator-pattern-).

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output di bawah ialah output sebenar `cargo build` dengan rustc 1.100.1, edition 2024, pada
Windows. Setiap contoh ialah fail `src\bin\…` dalam projek ujian.

## Ralat 1: E0596 — memanggil closure `FnMut` tanpa `mut`

Lihat Brain Teaser #1. **Betulkan:** `let mut tambah = ...`. Ingat juga bahawa pembolehubah yang
ditangkap secara `&mut` tidak boleh dibaca di tempat lain selagi closure itu masih akan dipanggil
(E0502 dalam jawapan teaser itu).

## Ralat 2: E0382 — memanggil closure `FnOnce` dua kali

```rust,compile_fail,E0382
fn main() {
    let mesej = String::from("selamat tinggal");
    let buang = || mesej;
    let a = buang();
    let b = buang();
    println!("{a} {b}");
}
```

```text
error[E0382]: use of moved value: `buang`
 --> src\bin\e2.rs:5:13
  |
4 |     let a = buang();
  |             ------- `buang` moved due to this call
5 |     let b = buang();
  |             ^^^^^ value used here after move
  |
note: closure cannot be invoked more than once because it moves the variable `mesej` out of its environment
 --> src\bin\e2.rs:3:20
  |
3 |     let buang = || mesej;
  |                    ^^^^^
note: this value implements `FnOnce`, which causes it to be moved when called
 --> src\bin\e2.rs:4:13
  |
4 |     let a = buang();
  |             ^^^^^
```

**Kenapa:** badan closure memindahkan `mesej` keluar. Selepas panggilan pertama, closure itu
sudah tiada apa-apa untuk diberikan. **Betulkan:** kalau anda perlu hasil berkali-kali, pulangkan
salinan atau pinjaman, contohnya `let buang = || mesej.clone();` (kini `Fn`), atau
`|| mesej.as_str()`.

## Ralat 3: E0373 — closure untuk thread meminjam pembolehubah tempatan

```rust,compile_fail,E0373
use std::thread;

fn main() {
    let data = vec![1, 2, 3];
    let handle = thread::spawn(|| {
        println!("Dalam thread: {:?}", data);
    });
    handle.join().unwrap();
}
```

```text
error[E0373]: closure may outlive the current function, but it borrows `data`, which is owned by the current function
 --> src\bin\e3.rs:5:32
  |
5 |     let handle = thread::spawn(|| {
  |                                ^^ may outlive borrowed value `data`
6 |         println!("Dalam thread: {:?}", data);
  |                                        ---- `data` is borrowed here
  |
note: function requires argument type to outlive `'static`
 --> src\bin\e3.rs:5:18
  |
5 |       let handle = thread::spawn(|| {
  |  __________________^
6 | |         println!("Dalam thread: {:?}", data);
7 | |     });
  | |______^
help: to force the closure to take ownership of `data` (and any other referenced variables), use the `move` keyword
  |
5 |     let handle = thread::spawn(move || {
  |                                ++++
```

**Kenapa:** `thread::spawn` tidak tahu bila thread itu tamat, jadi closure mesti memiliki semua
yang digunakannya (`'static`). **Betulkan:** ikut cadangan, `move ||` (contoh dalam Bab 2). Untuk
thread yang pasti tamat sebelum fungsi pulang, `std::thread::scope` membenarkan pinjaman
([Multithreading](multithreading.md)).

## Ralat 4: E0283 — `collect()` tanpa jenis sasaran

```rust,compile_fail,E0283
fn main() {
    let nama = vec!["Ali", "Siti", "Amin"];
    let besar = nama.iter().map(|n| n.to_uppercase()).collect();
    println!("{:?}", besar);
}
```

Output (laluan ke sumber `std` dipendekkan kepada `…\library`):

```text
error[E0283]: type annotations needed
    --> src\bin\e4.rs:3:9
     |
   3 |     let besar = nama.iter().map(|n| n.to_uppercase()).collect();
     |         ^^^^^                                         ------- type must be known at this point
     |
     = note: multiple `impl`s satisfying `_: FromIterator<String>` found in the `alloc` crate:
             - impl FromIterator<String> for Box<str>;
             - impl FromIterator<String> for String;
note: required by a bound in `collect`
    --> …\library/core\src\iter\traits\iterator.rs:2073:19
...
help: consider giving `besar` an explicit type
     |
   3 |     let besar: Vec<_> = nama.iter().map(|n| n.to_uppercase()).collect();
     |              ++++++++
```

**Kenapa:** `String` yang dikumpul boleh menjadi `Vec<String>`, satu `String` panjang, `Box<str>`,
dan lain-lain. **Betulkan:** ikut cadangan (`let besar: Vec<_> = ...`) atau `.collect::<Vec<_>>()`.

## Ralat 5: E0308 — dua closure, dua jenis

```rust,compile_fail,E0308
fn main() {
    let kadar_diskaun = 90;
    let diskaun_ahli = true;
    let kira = if diskaun_ahli {
        |harga: u32| harga * kadar_diskaun / 100
    } else {
        |harga: u32| harga
    };
    println!("{}", kira(1000));
}
```

```text
error[E0308]: `if` and `else` have incompatible types
 --> src\bin\e5b.rs:7:9
  |
4 |       let kira = if diskaun_ahli {
  |  ________________-
5 | |         |harga: u32| harga * kadar_diskaun / 100
  | |         ----------------------------------------
  | |         |
  | |         the expected closure
  | |         expected because of this
6 | |     } else {
7 | |         |harga: u32| harga
  | |         ^^^^^^^^^^^^^^^^^^ expected closure, found a different closure
8 | |     };
  | |_____- `if` and `else` have incompatible types
  |
  = note: expected closure `{closure@src\bin\e5b.rs:5:9: 5:21}`
             found closure `{closure@src\bin\e5b.rs:7:9: 7:21}`
  = note: no two closures, even if identical, have the same type
  = help: consider boxing your closure and/or using it as a trait object
```

**Kenapa:** setiap closure ialah struct tanpa nama tersendiri. (Kalau **kedua-dua** closure tidak
menangkap apa-apa, kod ini compile kerana kedua-duanya boleh ditukar kepada penunjuk `fn`; lihat
Di Bawah Tabir, perkara 5.) **Betulkan:** ikut cadangan, bungkus kedua-duanya:

```rust
fn main() {
    let kadar_diskaun = 90;
    let diskaun_ahli = true;
    let kira: Box<dyn Fn(u32) -> u32> = if diskaun_ahli {
        Box::new(move |harga| harga * kadar_diskaun / 100)
    } else {
        Box::new(|harga| harga)
    };
    println!("{}", kira(1000)); // 900
}
```

Atau, selalunya lebih ringkas: satu closure dengan `if` di dalamnya.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …tulis `v.iter().map(...)` tanpa penamat | Amaran `unused Map`; tiada apa dijalankan | Tambah `collect`/`sum`/`for`; untuk kesan sampingan, guna loop `for` |
| …`let _x = v.iter().map(...)` | **Tiada amaran**, dan tetap tiada apa dijalankan | Sama seperti di atas |
| …baca pembolehubah yang ditangkap `&mut` semasa closure masih akan dipanggil | E0502 | Selesaikan semua panggilan closure dahulu, atau skop closure dalam blok `{}` |
| …guna `f64` untuk wang dalam `map` | `5720.000000000001` | Integer sen |
| …`into_iter()` bila masih perlukan koleksi | Koleksi dipindah; E0382 bila digunakan semula | `iter()` atau `for x in &v` |
| …minta `Fn` dalam fungsi yang hanya memanggil closure sekali | Pemanggil tidak boleh beri closure `FnOnce` | Minta `FnOnce` |
| …simpan beberapa closure berlainan dalam `Vec` tanpa `Box` | E0308 (jenis berbeza) | `Vec<Box<dyn Fn(..)>>` |
| …ubah elemen dalam `map` dengan kesan sampingan | Sukar dibaca; dan malas, jadi mungkin tidak berjalan | Loop `for` atau `iter_mut()` |

---

# 🏗️ Makmal: Laporan Jualan

> 🎯 **Objektif:** guna `filter_map` dengan closure `FnMut` (pengira baris rosak), `fold`,
> `sort_by_key`, kilang closure (`impl Fn`) dan senarai penapis (`Box<dyn Fn>`) untuk menjana
> laporan jualan. Hanya `std`; tiada crate.

Data (format `cawangan,produk,kuantiti,harga_sen`), dengan dua baris rosak:

```text
KB,beras,10,2600
KB,gula,5,320
PC,beras,4,2600
PC,minyak,6,1290
KB,minyak,x,1290
TM,beras,8,2600
TM,gula,20,320
PC,kopi,3,1550
baris rosak
KB,kopi,2,1550
```

**Kod permulaan.** Compile tanpa amaran; panic di Tugasan 1 sehingga setiap `todo!()` diganti.

```rust
use std::collections::BTreeMap;

#[derive(Debug, Clone, PartialEq)]
struct Jualan {
    cawangan: &'static str,
    produk: &'static str,
    kuantiti: u32,
    harga_sen: u64, // harga seunit, dalam sen
}

impl Jualan {
    fn jumlah_sen(&self) -> u64 {
        self.kuantiti as u64 * self.harga_sen
    }
}

fn rm(sen: u64) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

const DATA: &str = "\
KB,beras,10,2600
KB,gula,5,320
PC,beras,4,2600
PC,minyak,6,1290
KB,minyak,x,1290
TM,beras,8,2600
TM,gula,20,320
PC,kopi,3,1550
baris rosak
KB,kopi,2,1550";

/// Satu baris "cawangan,produk,kuantiti,harga_sen" → Some(Jualan), atau None kalau rosak.
fn parse_baris(baris: &'static str) -> Option<Jualan> {
    let mut medan = baris.split(',');
    let cawangan = medan.next()?;
    let produk = medan.next()?;
    let kuantiti = medan.next()?.trim().parse().ok()?;
    let harga_sen = medan.next()?.trim().parse().ok()?;
    Some(Jualan { cawangan, produk, kuantiti, harga_sen })
}

/// Tugasan 1: semua jualan yang sah, dan bilangan baris yang rosak.
fn parse(teks: &'static str) -> (Vec<Jualan>, usize) {
    // Tugasan 1: filter_map + parse_baris; kira baris rosak dengan closure FnMut
    let _ = (teks, parse_baris);
    todo!()
}

/// Tugasan 2: jumlah jualan (sen) setiap cawangan, tersusun ikut nama cawangan.
fn ikut_cawangan(jualan: &[Jualan]) -> BTreeMap<&'static str, u64> {
    // Tugasan 2: fold ke dalam BTreeMap
    let _ = jualan;
    todo!()
}

/// Tugasan 3: `n` produk dengan jualan tertinggi (seri: ikut nama).
fn produk_teratas(jualan: &[Jualan], n: usize) -> Vec<(&'static str, u64)> {
    // Tugasan 3: kumpul ikut produk (HashMap), susun dengan sort_by_key + std::cmp::Reverse
    let _ = (jualan, n);
    todo!()
}

/// Tugasan 4: kilang closure — pulangkan penapis "jumlah sekurang-kurangnya `min_sen`".
fn sekurang_kurangnya(min_sen: u64) -> impl Fn(&Jualan) -> bool {
    // Tugasan 4: pulangkan closure `move`
    move |_j: &Jualan| -> bool {
        let _ = min_sen;
        todo!()
    }
}

/// Tugasan 5: jualan yang lulus SEMUA penapis.
fn tapis_semua<'a>(jualan: &'a [Jualan], penapis: &[Box<dyn Fn(&Jualan) -> bool>]) -> Vec<&'a Jualan> {
    // Tugasan 5: filter + all
    let _ = (jualan, penapis);
    todo!()
}

fn main() {
    let (jualan, rosak) = parse(DATA);
    println!("Rekod sah: {}, rosak: {}", jualan.len(), rosak);

    println!("Jumlah ikut cawangan:");
    for (cawangan, sen) in ikut_cawangan(&jualan) {
        println!("  {cawangan}  {:>9}", rm(sen));
    }

    println!("Top 3 produk:");
    for (i, (produk, sen)) in produk_teratas(&jualan, 3).iter().enumerate() {
        println!("  {}. {:<7} {:>9}", i + 1, produk, rm(*sen));
    }

    let besar = sekurang_kurangnya(5_000);
    println!("Transaksi >= RM50.00: {}", jualan.iter().filter(|j| besar(j)).count());

    let penapis: Vec<Box<dyn Fn(&Jualan) -> bool>> = vec![
        Box::new(|j: &Jualan| j.cawangan != "PC"),
        Box::new(sekurang_kurangnya(2_000)),
    ];
    println!("Bukan PC dan >= RM20.00:");
    for j in tapis_semua(&jualan, &penapis) {
        println!("  {} {:<7} {:>9}", j.cawangan, j.produk, rm(j.jumlah_sen()));
    }
}
```

**Tugasan:**

1. `parse`: `teks.lines().filter_map(...)`. Di dalam closure, panggil `parse_baris`; kalau `None`,
   tambah pembolehubah `rosak` (closure ini `FnMut`). `collect` ke `Vec<Jualan>`.
2. `ikut_cawangan`: `fold(BTreeMap::new(), |mut peta, j| { ...; peta })`. `BTreeMap` memastikan
   output tersusun ikut nama cawangan.
3. `produk_teratas`: kumpul jumlah ikut produk dalam `HashMap`, tukar ke `Vec`, susun dengan
   `sort_by_key(|&(produk, sen)| (Reverse(sen), produk))`, kemudian `take(n)`.
4. `sekurang_kurangnya`: pulangkan `move |j| j.jumlah_sen() >= min_sen`.
5. `tapis_semua`: `jualan.iter().filter(|j| penapis.iter().all(|p| p(j))).collect()`.

**Output yang dijangka:**

```text
Rekod sah: 8, rosak: 2
Jumlah ikut cawangan:
  KB   RM307.00
  PC   RM227.90
  TM   RM272.00
Top 3 produk:
  1. beras    RM572.00
  2. gula      RM80.00
  3. kopi      RM77.50
Transaksi >= RM50.00: 5
Bukan PC dan >= RM20.00:
  KB beras    RM260.00
  TM beras    RM208.00
  TM gula      RM64.00
  KB kopi      RM31.00
```

<details>
<summary>💡 Petunjuk 1 — kenapa `move` dalam Tugasan 4?</summary>

Tanpa `move`, closure akan meminjam `min_sen`, iaitu parameter yang hilang sebaik sahaja
`sekurang_kurangnya` pulang. Compiler menolaknya. Dengan `move`, nilai `min_sen` (satu `u64`,
yang `Copy`) dibawa keluar di dalam closure.
</details>

<details>
<summary>💡 Petunjuk 2 — kopi atau minyak di tempat ketiga?</summary>

Kopi: 3 × 1 550 + 2 × 1 550 = 7 750 sen. Minyak: 6 × 1 290 = 7 740 sen (baris minyak KB rosak,
jadi tidak dikira). Beza 10 sen sahaja. Kalau minyak muncul di tempat ketiga, semak sama ada baris
rosak terlepas masuk.
</details>

<details>
<summary>✅ Penyelesaian — lima fungsi</summary>

Dua baris `use` ini menggantikan baris `use` dalam kod permulaan (jika kedua-duanya ada: E0252).

```rust,ignore
use std::cmp::Reverse;
use std::collections::{BTreeMap, HashMap};

fn parse(teks: &'static str) -> (Vec<Jualan>, usize) {
    let mut rosak = 0;
    let sah = teks
        .lines()
        .filter_map(|baris| {
            let hasil = parse_baris(baris);
            if hasil.is_none() {
                rosak += 1; // closure ini FnMut: ia mengubah `rosak`
            }
            hasil
        })
        .collect();
    (sah, rosak)
}

fn ikut_cawangan(jualan: &[Jualan]) -> BTreeMap<&'static str, u64> {
    jualan.iter().fold(BTreeMap::new(), |mut peta, j| {
        *peta.entry(j.cawangan).or_insert(0) += j.jumlah_sen();
        peta
    })
}

fn produk_teratas(jualan: &[Jualan], n: usize) -> Vec<(&'static str, u64)> {
    let mut peta: HashMap<&'static str, u64> = HashMap::new();
    for j in jualan {
        *peta.entry(j.produk).or_insert(0) += j.jumlah_sen();
    }
    let mut senarai: Vec<_> = peta.into_iter().collect();
    senarai.sort_by_key(|&(produk, sen)| (Reverse(sen), produk));
    senarai.into_iter().take(n).collect()
}

fn sekurang_kurangnya(min_sen: u64) -> impl Fn(&Jualan) -> bool {
    move |j| j.jumlah_sen() >= min_sen
}

fn tapis_semua<'a>(jualan: &'a [Jualan], penapis: &[Box<dyn Fn(&Jualan) -> bool>]) -> Vec<&'a Jualan> {
    jualan.iter().filter(|j| penapis.iter().all(|p| p(j))).collect()
}
```

Ganti baris `use` dan lima fungsi dalam kod permulaan; selebihnya tidak berubah.

Ujian (letak di hujung fail, jalankan dengan `cargo test`):

```rust,ignore
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn baris_rosak_dikira() {
        let (sah, rosak) = parse("KB,beras,1,100\nrosak\nKB,gula,x,1");
        assert_eq!(sah.len(), 1);
        assert_eq!(rosak, 2);
    }

    #[test]
    fn penapis_kilang() {
        let j = Jualan { cawangan: "KB", produk: "kopi", kuantiti: 2, harga_sen: 1550 };
        assert!(sekurang_kurangnya(3_100)(&j));
        assert!(!sekurang_kurangnya(3_101)(&j));
    }

    #[test]
    fn teratas_tersusun() {
        let (jualan, _) = parse(DATA);
        let top = produk_teratas(&jualan, 2);
        assert_eq!(top[0].0, "beras");
        assert!(top[0].1 >= top[1].1);
    }
}
```

**Kenapa begini:**

- `filter_map` menggabungkan "parse" dan "buang yang gagal"; closure yang sama mengira baris
  rosak kerana ia `FnMut` dan meminjam `rosak` secara `&mut`.
- `fold` dengan `BTreeMap` memberi output yang sentiasa tersusun. `HashMap` tidak menjamin susunan.
- Kunci susunan `(Reverse(sen), produk)` menyusun ikut jualan menurun, kemudian nama, jadi hasil
  tetap walaupun ada seri.
- `impl Fn` untuk satu jenis penapis; `Box<dyn Fn>` untuk senarai penapis yang berlainan jenis.
</details>

## 🏆 Cabaran

1. Diberi `vec!["3", "x", "10", "7"]`, guna `filter_map` + `parse` untuk dapat `Vec<i32>` = `[3, 10, 7]`.
2. Kira purata markah yang **lulus** (≥ 50) dari `vec![78, 92, 45, 88, 61, 30]` dalam satu rantaian
   (petunjuk: `filter` kemudian `fold` dengan pasangan `(jumlah, bilangan)`).
3. **Log berpusat.** Tulis `fn proses(jualan: &[Jualan], mut catat: impl FnMut(String))` yang
   memanggil `catat` untuk setiap transaksi di atas RM100. Dalam `main`, hantar closure yang menolak
   ke dalam `Vec<String>`, kemudian cetak bilangannya. Kenapa `FnMut`, bukan `Fn`?
4. **Penapis dari konfigurasi.** Bina `Vec<Box<dyn Fn(&Jualan) -> bool>>` daripada senarai teks
   seperti `["cawangan=KB", "min=5000"]`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust
fn main() {
    let teks = vec!["3", "x", "10", "7"];
    let nombor: Vec<i32> = teks.iter().filter_map(|s| s.parse().ok()).collect();
    assert_eq!(nombor, [3, 10, 7]);
}
```

`parse` memberi `Result`, `.ok()` menukarnya kepada `Option`, dan `filter_map` membuang `None`. Jenis `i32` datang daripada anotasi `Vec<i32>`.

`"x"` hilang tanpa jejak. Jika nilai yang rosak mesti menghentikan kerja itu, guna `map` dan kumpul ke `Result`: `teks.iter().map(|s| s.parse()).collect::<Result<Vec<i32>, _>>()`.

</details>

<details><summary>Jawapan 2</summary>

```rust
fn purata_lulus(markah: &[u32]) -> Option<f64> {
    let (jumlah, bilangan) = markah
        .iter()
        .filter(|&&m| m >= 50)
        .fold((0, 0), |(jumlah, bilangan), &m| (jumlah + m, bilangan + 1));
    (bilangan > 0).then(|| f64::from(jumlah) / f64::from(bilangan))
}

fn main() {
    assert_eq!(purata_lulus(&[78, 92, 45, 88, 61, 30]), Some(79.75));
    assert_eq!(purata_lulus(&[10, 20]), None); // tiada yang lulus
}
```

Purata memerlukan dua nombor, tetapi iterator hanya boleh dilalui sekali. `fold` dengan pasangan mengumpul kedua-duanya dalam satu laluan. Tanpa semakan `bilangan > 0`, kelas yang semuanya gagal mendapat purata `NaN` (0.0 / 0.0).

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
fn proses(jualan: &[Jualan], mut catat: impl FnMut(String)) {
    for j in jualan.iter().filter(|j| j.jumlah_sen() > 10_000) {
        catat(format!("{} {} {}", j.cawangan, j.produk, rm(j.jumlah_sen())));
    }
}
```

Dalam `main`:

```rust,ignore
    let mut log: Vec<String> = Vec::new();
    proses(&jualan, |baris| log.push(baris));
    println!("Transaksi > RM100.00: {}", log.len()); // 3
```

Closure itu mengubah `log`, jadi ia `FnMut`. Tukar `FnMut` kepada `Fn`, dan `log.push` ditolak:

```text
error[E0596]: cannot borrow `log` as mutable, as it is a captured variable in a `Fn` closure
```

`proses` meminta `FnMut` kerana itu yang paling longgar baginya: closure `Fn` seperti `|b| println!("{b}")` pun diterima. `FnOnce` tidak sesuai kerana `catat` dipanggil berkali-kali. `log` boleh dibaca semula selepas `proses` pulang, kerana closure yang meminjamnya sudah tamat. Lihat [Bab 8](#bab-8-closure-sebagai-parameter-dan-nilai-pulangan-).

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
type Penapis = Box<dyn Fn(&Jualan) -> bool>;

fn penapis(aturan: &str) -> Result<Penapis, String> {
    match aturan.split_once('=') {
        Some(("cawangan", nama)) => {
            let nama = nama.to_string();
            Ok(Box::new(move |j| j.cawangan == nama))
        }
        Some(("min", teks)) => {
            let min = teks.parse().map_err(|_| format!("min bukan nombor: {teks}"))?;
            Ok(Box::new(sekurang_kurangnya(min)))
        }
        _ => Err(format!("penapis tidak dikenali: {aturan}")),
    }
}

fn dari_tetapan(aturan: &[&str]) -> Result<Vec<Penapis>, String> {
    aturan.iter().map(|a| penapis(a)).collect()
}
```

```rust,ignore
    #[test]
    fn penapis_dari_tetapan() {
        let (jualan, _) = parse(DATA);
        let p = dari_tetapan(&["cawangan=KB", "min=5000"]).unwrap();
        let hasil = tapis_semua(&jualan, &p);
        assert_eq!(hasil.iter().map(|j| j.produk).collect::<Vec<_>>(), ["beras"]);
        assert_eq!(dari_tetapan(&["min=banyak"]).err().unwrap(), "min bukan nombor: banyak");
        assert_eq!(dari_tetapan(&["cawngan=KB"]).err().unwrap(), "penapis tidak dikenali: cawngan=KB");
    }
```

- **`nama.to_string()`**: `Box<dyn Fn…>` bermaksud `'static` secara lalai, jadi closure itu mesti memiliki datanya. Teks tetapan mungkin sudah hilang apabila penapis digunakan.
- **`parse` berada di luar closure.** Nombor yang salah ditemui sekali, semasa tetapan dibaca, bukan pada setiap jualan.
- **`Result`, bukan `filter_map`.** Penapis yang salah eja dan diabaikan bermaksud laporan yang lebih besar daripada yang diminta, tanpa sesiapa menyedarinya.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `let s = String::from("x"); let c = move || println!("{s}");` Trait apa
yang `c` laksanakan?

- A) `FnOnce` sahaja  B) `FnMut` dan `FnOnce` sahaja  C) `Fn` (dan dengan itu `FnMut` dan `FnOnce`)  D) Tiada

<details><summary>Jawapan</summary>

**C.** `move` hanya menentukan `s` dimiliki oleh closure. Badannya hanya membaca `s`, jadi ia `Fn`.
</details>

**2. Pilihan berganda.** Selepas `for x in v { ... }`, apa keadaan `v`?

- A) Tidak berubah  B) Kosong tetapi masih boleh digunakan  C) Sudah dipindah; tidak boleh digunakan  D) Bergantung pada jenis elemen

<details><summary>Jawapan</summary>

**C.** `for x in v` memanggil `v.into_iter()`, yang mengambil milik `v`. Guna `for x in &v` kalau
masih perlukan `v`.
</details>

**3. Ramal output.**

```rust
fn main() {
    let v = vec![1, 2, 3, 4, 5];
    let hasil: Vec<i32> = v
        .iter()
        .map(|x| {
            println!("map {x}");
            x * 10
        })
        .filter(|x| *x > 10)
        .take(1)
        .collect();
    println!("{:?}", hasil);
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
map 1
map 2
[20]
```

Elemen 1 menjadi 10, gagal penapis; elemen 2 menjadi 20, lulus; `take(1)` sudah cukup, jadi
elemen 3 hingga 5 tidak pernah ditarik.
</details>

**4. Cari bug.** Fungsi ini sepatutnya mengira berapa banyak baris yang mengandungi "ralat", tetapi
sentiasa memulangkan 0. Kenapa?

```rust
fn kira_ralat(log: &[&str]) -> usize {
    let mut bil = 0;
    let _semak = log.iter().map(|baris| {
        if baris.contains("ralat") {
            bil += 1;
        }
    });
    bil
}

fn main() {
    println!("{}", kira_ralat(&["ok", "ralat: DB", "ralat: Redis"]));
}
```

<details><summary>Jawapan</summary>

Iterator itu malas, dan diikat kepada `_semak`, jadi `map` tidak pernah dijalankan dan tiada amaran
diberi (Bab 6). Output: `0`. Betulkan dengan penamat yang memang menjawab soalan itu:

```rust
fn kira_ralat(log: &[&str]) -> usize {
    log.iter().filter(|baris| baris.contains("ralat")).count()
}

fn main() {
    println!("{}", kira_ralat(&["ok", "ralat: DB", "ralat: Redis"]));
}
```

Output: `2`. Jangan gunakan `map` untuk kesan sampingan.
</details>

**5. Terangkan ralat.** Kenapa `thread::spawn(|| println!("{:?}", data))` memberi E0373, sedangkan
`let c = || println!("{:?}", data); c();` dalam fungsi yang sama tiada masalah?

<details><summary>Jawapan</summary>

Closure biasa dipanggil dan selesai sebelum `data` hilang, jadi pinjaman selamat. `thread::spawn`
menyimpan closure untuk thread lain yang mungkin hidup lebih lama daripada fungsi itu, jadi ia
memerlukan closure `'static`, iaitu yang tidak meminjam pembolehubah tempatan. `move` memindahkan
`data` ke dalam closure, atau guna `std::thread::scope` kalau thread itu pasti tamat dalam fungsi.
</details>

**6. Senario.** Anda menulis fungsi `cuba_semula(kali: usize, operasi: ???)` yang memanggil
`operasi` sehingga ia berjaya, dan operasi itu mengemas kini kiraan cubaan di luar. Trait apa yang
patut diminta, dan kenapa bukan dua yang lain?

<details><summary>Jawapan</summary>

`FnMut`. Ia dipanggil **berkali-kali** (jadi bukan `FnOnce`), dan closure yang diberi pemanggil
**mengubah** keadaan (jadi `Fn` terlalu ketat: closure yang mengubah kiraan tidak melaksanakan
`Fn`). Parameter itu juga perlu `mut operasi: impl FnMut() -> Result<..>`.
</details>

---

# 📌 Intipati

- Closure = fungsi tanpa nama yang boleh **menangkap** pembolehubah sekelilingnya.
- **Cara tangkap** (pinjam `&`, pinjam `&mut`, milik) ditentukan oleh badan, kecuali `move` memaksa
  milik. **Trait** (`Fn`, `FnMut`, `FnOnce`) ditentukan oleh apa yang badan buat dengan tangkapan.
- Closure `FnMut` perlu `let mut`; closure `FnOnce` hanya boleh dipanggil sekali.
- `iter()` → `&T`, `iter_mut()` → `&mut T`, `into_iter()` → `T` (koleksi dipindah).
- Iterator **malas**: tiada kerja tanpa penamat, dan `let _x = ...` menyembunyikan amaran itu.
  Elemen mengalir satu demi satu melalui seluruh rantai.
- `collect` perlukan jenis sasaran.
- Minta trait closure yang **paling longgar**; `impl Fn` untuk satu jenis, `Box<dyn Fn>` untuk
  beberapa jenis.
- Iterator vs loop: ukur kalau kelajuan penting; selain itu, pilih yang lebih mudah dibaca.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Chaining & Idiomatic](chaining_idiomatic.md) | Gaya rantai panjang, bila memecahkan rantai |
| [Design Patterns](design_patterns.md#bahagian-4-iterator-pattern-) | Melaksanakan `Iterator` untuk jenis sendiri |
| [Trait System](trait_system.md) | `impl Trait`, `dyn Trait`, static vs dynamic dispatch |
| [Generics](generics.md) | Sempadan trait seperti `F: FnMut(..)` |
| [Multithreading](multithreading.md) | `move` closure, `thread::scope` |
| [Async/Await Asas](async.md) | `async move {}` |
| [Benchmarking & Profiling](benchmarking.md) | Mengukur iterator vs loop dengan betul |
| [Vector](vector.md) dan [HashMap](hashmap.md) | Koleksi yang paling kerap dilalui |

---

## 📋 Rujukan Pantas

```text
Closure:   |x| x + 1      |a, b| a * b      || println!("hai")      move || ...
Trait:     Fn (baca)  FnMut (ubah, perlu let mut)  FnOnce (pindah keluar, sekali sahaja)
           Fn ⊂ FnMut ⊂ FnOnce      move = cara tangkap, BUKAN trait
Parameter: fn f<F: FnMut()>(mut g: F)    fn f(g: impl Fn(i32) -> i32)
Pulang:    fn f() -> impl Fn(i32) -> i32 { move |x| ... }
Banyak:    Vec<Box<dyn Fn(u32) -> u32>>

Mula:      v.iter() (&T)   v.iter_mut() (&mut T)   v.into_iter() (T)
Ubah:      map  filter  filter_map  enumerate  zip  take  skip  rev  chain
Tamat:     collect  sum  count  max  min  any  all  find  position  fold  for_each
Ingat:     iterator MALAS — tiada apa berlaku tanpa "penamat"
           collect::<Vec<_>>()  atau  let v: Vec<_> = ...collect();
```

**Seterusnya:** [Smart Pointers](smart_pointers.md) · Lanjutan: [Chaining & Idiomatic](chaining_idiomatic.md)
