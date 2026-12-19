# 🔁 Closures & Iterators — Asas untuk Pemula

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±1.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md), [Vector](vector.md)
>
> 🎯 **Anda akan boleh:**
> - tulis closure dan faham cara ia menangkap pembolehubah
> - guna `map`, `filter`, `collect` dan iterator malas (lazy)
>
> ➡️ **Seterusnya:** [Smart Pointers](smart_pointers.md) · 🔗 **Berkaitan:** [Chaining & Idiomatic](chaining_idiomatic.md), [Vector](vector.md)
<!-- meta:end -->

> Bab ini terangkan dua benda yang muncul di **hampir setiap** contoh kod Rust:
> `|x| x * 2` (closure) dan `.iter().map(..).collect()` (iterator).
> Prasyarat: [Ownership](ownership.md), [Vector](vector.md) Bab 1.
> Untuk gaya lanjutan, sambung ke [Chaining & Idiomatic](chaining_idiomatic.md).

---

## Peta Pembelajaran

```
Bab 1 → Closure: fungsi tanpa nama
Bab 2 → Closure "menangkap" variable (Fn, FnMut, FnOnce)
Bab 3 → Iterator: iter() vs iter_mut() vs into_iter()
Bab 4 → map, filter, collect — trio paling penting
Bab 5 → Method iterator yang selalu digunakan
Bab 6 → Iterator itu MALAS (lazy)
Bab 7 → Loop for vs iterator — bila guna mana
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

```
Anatomi closure:

   |x: i32|  x * 2
   ───┬───   ──┬──
      │        └── badan (body) — ungkapan yang dipulangkan
      └── parameter dalam | |  (jenis boleh diteka oleh compiler)
```

> 📝 Jenis parameter biasanya **boleh ditinggalkan** — compiler teka dari cara closure digunakan: `let ganda = |x| x * 2;`

---

# BAB 2: Closure Menangkap Variable 🪤

Beza besar dengan fungsi biasa: closure boleh **guna variable di luar** dirinya.

```rust
fn main() {
    let kadar_cukai = 0.08;

    // Closure "menangkap" kadar_cukai dari luar
    let kira_cukai = |harga: f64| harga * kadar_cukai;
    println!("{:.2}", kira_cukai(100.0)); // 8.00

    // fn biasa TIDAK boleh buat begini:
    // fn kira(harga: f64) -> f64 { harga * kadar_cukai } // ❌ can't capture
}
```

PHP perlu `use` untuk ini (`function($h) use ($kadarCukai) {..}`). Rust buat secara automatik — dan pilih cara tangkapan paling ringan:

| Closure buat apa pada variable luar | Cara tangkap | Trait | Boleh dipanggil |
|---|---|---|---|
| Baca sahaja | Pinjam `&` | `Fn` | Berkali-kali |
| Ubah | Pinjam `&mut` | `FnMut` | Berkali-kali (closure mesti `mut`) |
| Ambil pemilikan (contoh: drop/pindah) | Move | `FnOnce` | Sekali sahaja |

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
    let buang = || mesej;              // pulangkan mesej → move
    let dapat = buang();
    // buang();                        // ❌ sudah digunakan
    println!("{}", dapat);
}
```

## `move` — Paksa Ambil Pemilikan

Bila closure perlu hidup **lebih lama** daripada variable asal (contoh: dihantar ke thread), guna `move`:

```rust
use std::thread;

fn main() {
    let data = vec![1, 2, 3];

    // Tanpa `move`: error — thread mungkin hidup lebih lama daripada `data`
    let handle = thread::spawn(move || {
        println!("Dalam thread: {:?}", data);
    });

    handle.join().unwrap();
    // println!("{:?}", data); // ❌ data sudah dipindah ke thread
}
```

> 💡 Anda akan jumpa `move ||` banyak kali dalam [Multithreading](multithreading.md) dan `async move {}` dalam [Async](async.md).

---

## 🧠 Brain Teaser #1

Kenapa kod ini tak compile, dan apa pembetulan paling kecil?

```rust,ignore
fn main() {
    let mut jumlah = 0;
    let tambah = |n: i32| jumlah += n;
    tambah(5);
    println!("{}", jumlah);
}
```

<details>
<summary>👀 Jawapan</summary>

Closure itu **mengubah** `jumlah`, jadi ia `FnMut`, dan memanggil `FnMut` perlukan closure itu `mut`:

```text
error[E0596]: cannot borrow `tambah` as mutable, as it is not declared as mutable
```

Betulkan: `let mut tambah = |n: i32| jumlah += n;`

Perhatikan juga: `println!("{}", jumlah)` hanya OK selepas closure **tidak digunakan lagi** — sebelum itu `jumlah` sedang dipinjam `&mut` oleh closure.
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

> 💡 **Petua pemula:** Mula dengan `for x in &v`. Tukar ke `&mut v` kalau perlu ubah. Guna `for x in v` hanya bila anda tak perlukan `v` lagi.

---

# BAB 4: map, filter, collect — Trio Paling Penting 🧪

PHP:

```php
$gaji = [3000, 4500, 2800, 5200];
$tinggi = array_filter($gaji, fn($g) => $g > 3000);
$naik   = array_map(fn($g) => $g * 1.1, $tinggi);
```

Rust:

```rust
fn main() {
    let gaji = vec![3000.0, 4500.0, 2800.0, 5200.0];

    let naik: Vec<f64> = gaji
        .iter()                    // 1. mula iterator (pinjam)
        .filter(|&&g| g > 3000.0)  // 2. tapis — simpan yang true
        .map(|g| g * 1.1)          // 3. ubah setiap elemen
        .collect();                // 4. kumpul jadi koleksi baru

    println!("{:?}", naik);        // [4950.0, 5720.0] (lebih kurang)
}
```

```
Aliran data:

[3000, 4500, 2800, 5200]
   │ .iter()
   ▼
 &3000  &4500  &2800  &5200
   │ .filter(> 3000)
   ▼
        &4500         &5200
   │ .map(* 1.1)
   ▼
        4950.0        5720.0
   │ .collect()
   ▼
Vec [4950.0, 5720.0]
```

## Kenapa `|&&g|` dalam filter?

`iter()` beri `&f64`, dan `filter` pula beri **rujukan kepada item** itu → `&&f64`. Corak `|&&g|` "buka" kedua-dua `&`. Cara lain yang sama maksud:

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

---

# BAB 6: Iterator Itu Malas (Lazy) 😴

Iterator **tidak buat apa-apa** sehingga ada yang "menggunakannya" (`collect`, `sum`, `for`, dll.):

```rust
fn main() {
    let v = vec![1, 2, 3];

    // ⚠️ Tiada apa dicetak! map belum dijalankan.
    let _malas = v.iter().map(|x| {
        println!("proses {}", x);
        x * 2
    });

    // ✔ Sekarang baru dijalankan — collect() "menarik" setiap nilai
    let hasil: Vec<i32> = v.iter().map(|x| {
        println!("proses {}", x);
        x * 2
    }).collect();
    println!("{:?}", hasil);
}
```

Compiler akan beri amaran untuk kes pertama:

```text
warning: unused `Map` that must be used
  = note: iterators are lazy and do nothing unless consumed
```

> 💡 Sebab malas, rantaian panjang `.filter().map().take(3)` **tidak** buat Vec sementara di setiap langkah — ia proses satu elemen demi satu elemen. Laju dan jimat memori.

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

Kedua-duanya **sama laju** (compiler optimumkan iterator jadi loop biasa). Pilih yang lebih mudah dibaca:

| Situasi | Pilihan |
|---|---|
| Ubah/tapis koleksi jadi koleksi baru | Iterator (`map`/`filter`/`collect`) |
| Kira satu nilai (jumlah, max, ada/tiada) | Iterator (`sum`/`max`/`any`) |
| Banyak `if`, `break`, `continue`, `?` | Loop `for` |
| Kesan sampingan (print, tulis fail, simpan DB) | Loop `for` |

```rust
fn main() {
    let harga = vec![12.5, 30.0, 7.25];

    // ✔ Iterator sesuai — transform + kumpul
    let dengan_cukai: Vec<f64> = harga.iter().map(|h| h * 1.06).collect();

    // ✔ Loop sesuai — ada logik & kesan sampingan
    for (i, h) in dengan_cukai.iter().enumerate() {
        if *h > 30.0 {
            println!("Item {} mahal: RM{:.2}", i, h);
            continue;
        }
        println!("Item {}: RM{:.2}", i, h);
    }
}
```

---

## 📋 Rujukan Pantas

```
Closure:   |x| x + 1      |a, b| a * b      || println!("hai")      move || ...
Trait:     Fn (baca)  FnMut (ubah)  FnOnce (ambil, sekali sahaja)

Mula:      v.iter() (&T)   v.iter_mut() (&mut T)   v.into_iter() (T)
Ubah:      map  filter  filter_map  enumerate  zip  take  skip  rev  chain
Tamat:     collect  sum  count  max  min  any  all  find  position  fold  for_each
Ingat:     iterator MALAS — tiada apa berlaku tanpa "penamat"
```

## 🏆 Cabaran

1. Diberi `vec!["3", "x", "10", "7"]`, guna `filter_map` + `parse` untuk dapat `Vec<i32>` = `[3, 10, 7]`.
2. Kira purata markah yang **lulus** (≥ 50) dari `vec![78, 92, 45, 88, 61, 30]` dalam satu rantaian.
3. Tulis `fn buat_pengganda(n: i32) -> impl Fn(i32) -> i32` yang pulangkan closure pendarab. (Petunjuk: `move`.)

**Seterusnya:** [Generics](generics.md) · Lanjutan: [Chaining & Idiomatic](chaining_idiomatic.md)
