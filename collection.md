# 🧺 Collections: Pilih Bekas yang Betul

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md), [Struct & Enum](struct_enum.md)
>
> 🎯 **Anda akan boleh:**
> - pilih collection mengikut soalan yang ditanya, bukan mengikut yang "paling laju"
> - guna `BTreeMap` dan `BTreeSet` untuk susunan, julat, terkecil dan terbesar
> - elak kunci sama yang menimpa, teks yang tersusun sebagai teks, dan susunan `HashMap`
> - baca Big-O, dan tahu bila ia mengelirukan untuk data kecil
> - selaraskan dua collection dengan satu kebenaran dan satu fungsi
>
> ➡️ **Seterusnya:** [Vector](vector.md) · 🔗 **Berkaitan:** [Vector](vector.md), [HashMap](hashmap.md), [HashSet](hashsets.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi dua perkara: **cara memilih** collection, dan **`BTreeMap`/`BTreeSet`**. Collection lain muncul sekali sahaja di sini, dengan pautan ke
> babnya: [Vec](vector.md), [HashMap](hashmap.md), [HashSet](hashsets.md), [VecDeque](queue_operations.md), [BinaryHeap](binaryheap.md), [LinkedList](linkedlists.md), [Array](array.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. Ukuran masa: binaan release, satu komputer. Laluan fail dalam mesej ralat dipendekkan, dan
> beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Laporan yang Bertukar Sendiri

Kedai mahu jumlah jualan bagi setiap barang. `HashMap` ialah pilihan yang biasa:

```rust
use std::collections::HashMap;

fn main() {
    let jualan = [("Kopi", 250), ("Teh", 180), ("Roti", 320), ("Kopi", 250)];
    let mut jumlah = HashMap::new();
    for (nama, sen) in jualan {
        *jumlah.entry(nama).or_insert(0) += sen; // tiada lagi? mula dengan 0
    }
    for (nama, sen) in &jumlah {
        println!("{nama}: {sen}");
    }
}
```

Jumlahnya betul. Kemudian anda menjalankannya tiga kali, **tanpa mengubah apa-apa**. (Contoh; susunan anda akan berlainan.)

```text
kali 1          kali 2          kali 3
Kopi: 500       Roti: 320       Teh: 180
Teh: 180        Kopi: 500       Roti: 320
Roti: 320       Teh: 180        Kopi: 500
```

Bos bertanya kenapa laporan hari ini "berubah". Ujian yang membandingkan output lulus pagi tadi dan gagal petang ini. Tiada apa yang rosak: `HashMap` tidak pernah menjanjikan
susunan, dan Rust sengaja mengacaknya semula setiap kali program bermula.

Pembetulannya satu nama. Tukar `HashMap` kepada `BTreeMap`:

```rust
use std::collections::BTreeMap;

fn main() {
    let jualan = [("Kopi", 250), ("Teh", 180), ("Roti", 320), ("Kopi", 250)];
    let mut jumlah = BTreeMap::new();
    for (nama, sen) in jualan {
        *jumlah.entry(nama).or_insert(0) += sen;
    }
    for (nama, sen) in &jumlah {
        println!("{nama}: {sen}");
    }
}
```

```text
Kopi: 500
Roti: 320
Teh: 180
```

Sama setiap kali, mengikut abjad. Collection yang salah tidak semestinya gagal. Kadang-kadang ia **hampir** betul.

## 🤔 Fikir Dulu

1. Dalam PHP, `array` mengingati susunan anda memasukkan data. Collection Rust yang mana melakukannya?
2. Papan markah: `BTreeMap<Markah, Nama>`. Apa yang berlaku apabila dua orang mendapat 300?
3. Anda kerap membuang item **di tengah** senarai. `LinkedList` pasti lebih laju daripada `Vec`, bukan?

<details>
<summary>💡 Petunjuk</summary>

1. `Vec`. `HashMap` tiada susunan; `BTreeMap` ikut susunan **kunci**, bukan susunan masuk.
2. Seorang hilang. [Bab 4](#bab-4-btreemap-peta-yang-tersusun-).
3. Bukan. [Bab 7](#bab-7-kos-teori-dan-ukuran-).
</details>

## 🗺️ Visual: Tiga Keluarga, Satu Giliran

```text
 SENARAI (susunan saya)          PETA (kunci → nilai)            SET (ada atau tiada)
 ┌───┬───┬───┬───┐               "Kopi" ──► 500                  { "Kopi", "Teh" }
 │ 0 │ 1 │ 2 │ 3 │               "Teh"  ──► 180
 └───┴───┴───┴───┘
 Vec        hujung belakang      HashMap    tiada susunan        HashSet   tiada susunan
 VecDeque   dua-dua hujung       BTreeMap   tersusun             BTreeSet  tersusun

 GILIRAN KEUTAMAAN:  BinaryHeap, yang terbesar keluar dahulu
```

`HashMap` dan `HashSet` ialah sepasang; `BTreeMap` dan `BTreeSet` ialah sepasang. Belajar satu, dan anda sudah tahu pasangannya.

## 🧾 Analogi: Menyimpan Barang di Rumah

- **`Vec`** ialah rak buku. Ambil yang ke-3 dengan mudah; menyelit di tengah bermaksud menolak yang lain.
- **`HashMap`** ialah kaunter simpanan beg. Beri tiket, dapat beg. Jangan tanya "beg mana di sebelahnya".
- **`BTreeMap`** ialah kamus. Sedikit lebih lambat daripada tiket, tetapi anda boleh membuka dari "K" hingga "M".
- **`BinaryHeap`** ialah bilik kecemasan. Yang paling teruk dipanggil dahulu, bukan yang paling awal.

---

## Peta Pembelajaran

```text
Bab 1  → Empat soalan
Bab 2  → Senarai: Vec dan VecDeque
Bab 3  → HashMap: cari terus
Bab 4  → BTreeMap: peta yang tersusun
Bab 5  → Set: ada, atau tiada?
Bab 6  → Yang jarang: BinaryHeap dan LinkedList
Bab 7  → Kos: teori dan ukuran
Bab 8  → Dua collection, satu kebenaran
Bab 9  → Bertukar collection
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Stok Kedai
```

---

# BAB 1: Empat Soalan ❓

Jangan mula dengan "yang mana paling laju?". Mula dengan apa yang program anda **tanya** kepada data itu:

1. Adakah saya mencarinya mengikut **kedudukan**, **kunci**, atau hanya bertanya **"ada atau tiada"**?
2. Adakah **susunan** penting? Susunan masuk, atau susunan mengikut nilai?
3. Dari mana saya menambah dan membuang: **belakang**, **depan**, atau mana-mana sahaja?
4. Bolehkah ada dua yang **sama**?

## Carta Pilihan Pantas

```text
Cari ikut kunci?
  ├── susunan tidak penting ......................... HashMap
  └── mahu tersusun, atau "dari X hingga Y" .......... BTreeMap

Hanya "ada atau tiada", tanpa pendua?
  ├── susunan tidak penting ......................... HashSet
  └── mahu tersusun, atau yang terkecil/terbesar ..... BTreeSet

Sentiasa mahu yang terbesar (atau terkecil) dahulu?
  ├── tambah dan ambil sahaja ....................... BinaryHeap
  └── perlu juga membuang atau mengubah yang lain .... BTreeSet

Senarai biasa?
  ├── saiz tetap, diketahui semasa compile ........... [T; N]
  ├── ambil dari depan, tambah di belakang ........... VecDeque
  └── selebihnya, TERMASUK sisip di tengah ........... Vec
```

**Tidak pasti? `Vec`.** Ia paling mudah, paling padat, dan untuk data yang kecil selalunya paling laju juga.

---

# BAB 2: Senarai: Vec dan VecDeque 📦

`Vec` menyimpan item sebelah-menyebelah. Belakangnya murah; depannya mahal, kerana setiap item lain mesti berganjak:

```rust
use std::collections::VecDeque;

fn main() {
    let mut rak = vec!["A", "B", "C"];
    rak.push("D"); // belakang: murah
    let pertama = rak.remove(0); // depan: B, C dan D berganjak
    println!("{pertama} {rak:?}");

    let mut giliran = VecDeque::from(["A", "B", "C"]);
    giliran.push_back("D");
    let pertama = giliran.pop_front(); // depan: murah, dan tidak panic
    println!("{pertama:?} {giliran:?} {}", giliran[0]);
}
```

```text
A ["B", "C", "D"]
Some("A") ["B", "C", "D"] B
```

`VecDeque` ialah `Vec` yang boleh "berpusing", jadi kedua-dua hujungnya murah. Gunakannya untuk **giliran**: masuk belakang, keluar depan. Lagi: [Vec](vector.md),
[Queue](queue_operations.md).

---

# BAB 3: HashMap: Cari Terus 🎫

`HashMap` mengira kedudukan daripada kunci, jadi ia tidak perlu melihat item lain:

```rust
use std::collections::HashMap;

fn main() {
    let mut harga = HashMap::from([("Kopi", 250), ("Teh", 180)]);
    println!("{:?} {:?}", harga.get("Kopi"), harga.get("Roti"));

    let lama = harga.insert("Teh", 200); // kunci sudah ada: ganti
    println!("{lama:?} {}", harga["Teh"]);
}
```

```text
Some(250) None
Some(180) 200
```

- `insert` pada kunci yang sudah ada **menggantikan** nilainya, dan memulangkan yang lama. Jika anda mengabaikan pulangan itu, data boleh hilang tanpa bunyi.
- `harga["Roti"]` **panic**. Guna `.get(…)` apabila kunci mungkin tiada.
- Jangan mencetak atau menyimpan mengikut susunannya.

Lagi, termasuk `entry`: [HashMap](hashmap.md).

---

# BAB 4: BTreeMap: Peta yang Tersusun 🌲

`BTreeMap` mempunyai hampir semua kaedah `HashMap`, dan satu janji tambahan: **kuncinya sentiasa tersusun**. Janji itu membuka soalan yang `HashMap` tidak boleh jawab:

```rust
use std::collections::BTreeMap;

fn main() {
    // minit selepas tengah malam -> bas
    let mut jadual = BTreeMap::from([(540, "Ekspres"), (420, "Pagi"), (780, "Tengah hari"), (1020, "Petang")]);

    println!("{jadual:?}");
    println!("paling awal:   {:?}", jadual.first_key_value());
    println!("paling akhir:  {:?}", jadual.last_key_value());
    println!("antara 8 dan 14: {:?}", jadual.range(480..840).collect::<Vec<_>>());
    println!("seterusnya selepas 10: {:?}", jadual.range(600..).next());

    let petang = jadual.split_off(&720); // 720 dan ke atas dipindahkan
    println!("{} pagi, {} petang", jadual.len(), petang.len());
    println!("{:?}, tinggal {}", jadual.pop_first(), jadual.len());
}
```

```text
{420: "Pagi", 540: "Ekspres", 780: "Tengah hari", 1020: "Petang"}
paling awal:   Some((420, "Pagi"))
paling akhir:  Some((1020, "Petang"))
antara 8 dan 14: [(540, "Ekspres"), (780, "Tengah hari")]
seterusnya selepas 10: Some((780, "Tengah hari"))
2 pagi, 2 petang
Some((420, "Pagi")), tinggal 1
```

`range` tidak menyemak setiap item. Ia terus ke permulaan julat, dan berjalan dari situ.

**Kunci `String`?** Hadnya mesti `String` juga: `range(String::from("Be")..)`. `range("Be"..)` ditolak:

```text
error[E0277]: the trait bound `String: Borrow<&str>` is not satisfied
```

## Perangkap 1: Kunci Sama Menimpa

```rust
use std::collections::{BTreeMap, BTreeSet};

fn main() {
    let salah = BTreeMap::from([(300, "Ali"), (250, "Siti"), (300, "Amin")]);
    println!("{salah:?}");

    let betul = BTreeSet::from([(300, "Ali"), (250, "Siti"), (300, "Amin")]);
    println!("{betul:?}");
    println!("juara: {:?}", betul.last());
}
```

```text
{250: "Siti", 300: "Amin"}
{(250, "Siti"), (300, "Ali"), (300, "Amin")}
juara: Some((300, "Amin"))
```

Ali hilang. Satu peta memegang **satu** nilai bagi setiap kunci. Apabila nilai untuk disusun boleh berulang (markah, masa, harga), letak pasangan `(markah, nama)` dalam `BTreeSet`:
tuple dibandingkan dari kiri ke kanan, jadi nama memecahkan seri. (`BTreeMap<u32, Vec<…>>` juga boleh.)

Peraturan yang sama memberi julat. Dalam set `(stok, id)`, `range(..(5, 0))` bermaksud "semua stok di bawah 5": `(4, 9)` lebih kecil daripada `(5, 0)`, kerana 4 < 5 sudah
memutuskannya, sedangkan `(5, 1)` tidak.

## Perangkap 2: Teks Disusun sebagai Teks

```rust
use std::collections::BTreeSet;

fn main() {
    println!("{:?}", BTreeSet::from(["9", "10", "100"]));
    println!("{:?}", BTreeSet::from([9, 10, 100]));
    println!("{:?}", BTreeSet::from(["2026-12-10", "2026-2-1"]));
    println!("{:?}", BTreeSet::from(["2026-12-10", "2026-02-01"]));
    println!("{:?}", BTreeSet::from(["kopi", "Teh", "Ali"]));
}
```

```text
{"10", "100", "9"}
{9, 10, 100}
{"2026-12-10", "2026-2-1"}
{"2026-02-01", "2026-12-10"}
{"Ali", "Teh", "kopi"}
```

Nombor sebagai teks disusun aksara demi aksara. Simpan nombor sebagai nombor. Tarikh sebagai teks hanya selamat dalam bentuk `YYYY-MM-DD` yang **penuh dengan sifar**. Dan semua huruf
besar datang sebelum huruf kecil, jadi "mengikut abjad" hanya benar jika ejaannya seragam.

## Perangkap 3: Julat Terbalik Panic

`jadual.range(840..480)` tidak memberi hasil kosong. Ia **panic**:

```text
range start is greater than range end in BTreeMap
```

Jika permulaan dan penghujung datang daripada pengguna, semak dahulu. (Julat yang sama kedua-dua hujungnya, `480..480`, memang kosong.)

---

# BAB 5: Set: Ada, atau Tiada? 🔵

Set ialah peta tanpa nilai. `insert` memberitahu anda sama ada item itu **baru**:

```rust
use std::collections::{BTreeSet, HashSet};

fn main() {
    let mut hadir = HashSet::new();
    for nama in ["Ali", "Siti", "Ali"] {
        if !hadir.insert(nama) {
            println!("{nama} sudah direkodkan");
        }
    }
    println!("{} orang, Amin ada? {}", hadir.len(), hadir.contains("Amin"));

    let daftar = BTreeSet::from(["Siti", "Amin", "Ali"]);
    let datang = BTreeSet::from(["Ali", "Siti"]);
    println!("{daftar:?}");
    println!("tidak hadir: {:?}", daftar.difference(&datang).collect::<Vec<_>>());
}
```

```text
Ali sudah direkodkan
2 orang, Amin ada? false
{"Ali", "Amin", "Siti"}
tidak hadir: ["Amin"]
```

`BTreeSet` ada `first`, `last`, `pop_first`, `range` dan `split_off`, sama seperti `BTreeMap`. Lagi tentang operasi set: [HashSet](hashsets.md).

## 🧠 Brain Teaser #1

`BTreeSet` boleh menjawab: "Apakah nombor **pertama yang tidak kurang daripada** 8?" Bagaimana, dalam satu baris, jika set itu ialah `{3, 7, 9}`?

<details>
<summary>👀 Jawapan</summary>

```rust
use std::collections::BTreeSet;

fn main() {
    let set = BTreeSet::from([7, 3, 9]);
    println!("{:?}", set.range(8..).next());
}
```

```text
Some(9)
```

Dengan `HashSet`, anda terpaksa melihat setiap item.
</details>

---

# BAB 6: Yang Jarang: BinaryHeap dan LinkedList 🏔️

**`BinaryHeap`** sentiasa mengeluarkan yang **terbesar**. Bungkus dengan `Reverse` untuk yang terkecil:

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn main() {
    let mut kes = BinaryHeap::from([(2, "Laporan"), (5, "Server mati"), (1, "Mesyuarat")]);
    while let Some((tahap, nama)) = kes.pop() {
        println!("{tahap} {nama}");
    }

    let mut murah = BinaryHeap::from([Reverse(320), Reverse(180), Reverse(250)]);
    println!("{:?}", murah.pop());
}
```

```text
5 Server mati
2 Laporan
1 Mesyuarat
Some(Reverse(180))
```

Ia hanya tahu yang teratas. Anda tidak boleh membuang satu item tertentu dengan murah, dan mencetak heap **tidak** memberi susunan. Jika perlu, guna `BTreeSet`. Lagi:
[BinaryHeap](binaryheap.md).

**`LinkedList`** hampir tidak pernah menjadi jawapannya. Buku teks berkata "sisip di tengah murah", tetapi itu hanya benar jika anda **sudah berada** di tengah. API untuk berada di situ
(*cursor*) masih belum stabil dalam Rust 1.100:

```text
error[E0658]: use of unstable library feature `linked_list_cursors`
```

Tanpanya, anda mesti berjalan ke tengah setiap kali. [Bab 7](#bab-7-kos-teori-dan-ukuran-) mengukurnya. Kelebihannya yang sebenar: menggabungkan dua senarai dengan `append` tanpa
menyentuh item. Lagi: [Linked List](linkedlists.md).

---

# BAB 7: Kos: Teori dan Ukuran 📊

**Big-O** menerangkan bagaimana kos **membesar** apabila data membesar. O(1): tidak berubah. O(log n): naik sangat perlahan. O(n): data dua kali ganda, kos dua kali ganda.

| | Cari ikut kedudukan | Cari ikut nilai (peta: ikut **kunci**) | Tambah | Buang |
|---|---|---|---|---|
| `Vec` | O(1) | O(n); O(log n) jika tersusun | belakang O(1)\*, lain O(n) | belakang O(1), lain O(n) |
| `VecDeque` | O(1) | O(n) | dua hujung O(1)\*, tengah O(n) | dua hujung O(1), tengah O(n) |
| `LinkedList` | O(n) | O(n) | dua hujung O(1), tengah O(n) | dua hujung O(1), tengah O(n) |
| `HashMap`, `HashSet` | tiada | O(1)~ | O(1)~\* | O(1)~ |
| `BTreeMap`, `BTreeSet` | tiada | O(log n) | O(log n) | O(log n) |
| `BinaryHeap` | yang teratas sahaja: O(1) | O(n) | O(1)~\*, paling teruk O(log n)\* | yang teratas: O(log n) |

\* *amortized*: sekali-sekala mahal, apabila ruang perlu dibesarkan. ~ *expected*: secara purata. Mencari peta mengikut **nilainya** sentiasa O(n).

Sekarang ukuran sebenar. **Nombor anda akan berlainan**; perhatikan bentuknya.

**Mencari satu nombor** (nanosaat setiap carian):

| Bilangan item | `Vec::contains` | `Vec` tersusun, `binary_search` | `HashSet` | `BTreeSet` |
|---|---|---|---|---|
| 10 | **2** | 5 | 15 | 8 |
| 1,000 | 156 | 16 | **14** | 30 |
| 100,000 | 13,640 | 46 | **18** | 135 |

Pada 10 item, `Vec` yang "paling teruk" menang. Big-O tidak menyatakan siapa laju pada saiz **anda**.

**Mengosongkan giliran dari depan** (milisaat):

| Bilangan item | `Vec::remove(0)` | `VecDeque::pop_front` |
|---|---|---|
| 10,000 | 190 | 0.02 |
| 20,000 | 770 | 0.04 |
| 40,000 | 3,080 | 0.08 |

Data dua kali ganda: satu lajur naik **empat** kali, satu lagi dua kali. Itu O(n) yang diulang n kali, iaitu O(n²).

**Menyisip 20,000 item di tengah:** `Vec` 19 ms, `LinkedList` 644 ms. (`LinkedList` diuji dengan `split_off` dan `append`, cara yang ada tanpa cursor.) Kedua-duanya O(n) setiap kali, tetapi `Vec`
memindahkan satu blok ingatan, sedangkan `LinkedList` mengikut penunjuk satu demi satu.

Mahu mengukur sendiri dengan betul? [Benchmarking](benchmarking.md).

---

# BAB 8: Dua Collection, Satu Kebenaran 🪞

Kadang-kadang satu collection tidak cukup. Papan markah perlu menjawab "berapa markah Ali?" **dan** "siapa tiga teratas?". Jadi anda menyimpan dua:

```rust
use std::collections::{BTreeSet, HashMap};

#[derive(Default)]
struct Papan {
    markah: HashMap<String, u32>,      // kebenaran
    susunan: BTreeSet<(u32, String)>,  // indeks: boleh dibina semula daripada `markah`
}

impl Papan {
    /// Satu-satunya tempat yang mengubah mana-mana daripada dua collection itu.
    fn tetapkan(&mut self, nama: &str, baru: u32) {
        if let Some(lama) = self.markah.insert(nama.to_string(), baru) {
            self.susunan.remove(&(lama, nama.to_string())); // buang entri LAMA
        }
        self.susunan.insert((baru, nama.to_string()));
    }

    fn teratas(&self, n: usize) -> Vec<&(u32, String)> {
        self.susunan.iter().rev().take(n).collect()
    }
}

fn main() {
    let mut papan = Papan::default();
    papan.tetapkan("Ali", 300);
    papan.tetapkan("Siti", 250);
    papan.tetapkan("Ali", 100); // markah Ali dibetulkan
    println!("{:?} {:?}", papan.markah.get("Ali"), papan.teratas(3));
}
```

```text
Some(100) [(250, "Siti"), (100, "Ali")]
```

Tanpa baris `remove`, Ali muncul **dua kali**, dengan 300 dan 100. Tiga peraturan:

1. Pilih satu collection sebagai **kebenaran**. Yang lain ialah indeks, yang boleh dibuang dan dibina semula.
2. **Satu fungsi** sahaja mengubah semuanya. Bukan setiap pemanggil.
3. Jangan menambah indeks sebelum anda memerlukannya. Setiap satu ialah satu lagi benda yang boleh ketinggalan.

---

# BAB 9: Bertukar Collection 🔄

`collect()` membina apa sahaja yang anda **namakan**:

```rust
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet, VecDeque};

fn main() {
    let v = vec![3, 1, 4, 1, 5];

    let tersusun: BTreeSet<i32> = v.iter().copied().collect(); // pendua hilang
    let giliran: VecDeque<i32> = v.iter().copied().collect();
    println!("{tersusun:?} {giliran:?}");

    // Buang pendua TETAPI kekalkan susunan asal
    let mut nampak = HashSet::new();
    let mut unik = v.clone();
    unik.retain(|x| nampak.insert(*x));
    println!("{unik:?}");

    // HashMap untuk mengira, BTreeMap untuk mencetak
    let kiraan = HashMap::from([("Teh", 1), ("Kopi", 2)]);
    let cetak: BTreeMap<_, _> = kiraan.into_iter().collect();
    println!("{cetak:?}");
}
```

```text
{1, 3, 4, 5} [3, 1, 4, 1, 5]
[3, 1, 4, 5]
{"Kopi": 2, "Teh": 1}
```

`|x| …` ialah *closure*: fungsi kecil tanpa nama. `retain` memanggilnya bagi setiap `x`, dan mengekalkan item itu jika jawapannya `true`. `insert` menjawab `true` hanya pada kali pertama.
Lagi: [Closures & Iterators](closures_iterators.md).

---
# 🔬 Di Bawah Tabir

1. **`HashMap` mengacak dengan sengaja.** Setiap peta baru mendapat benih rawak. Tanpanya, orang luar boleh menghantar kunci yang semuanya jatuh di tempat yang sama, dan memperlahankan
   pelayan anda.
2. **B-tree menyimpan banyak kunci dalam satu nod**, bukan satu. Lebih sedikit lompatan dalam ingatan daripada pokok binari biasa.
3. **`Vec` menang kerana jiran.** CPU mengambil ingatan dalam blok, jadi item seterusnya selalunya sudah berada dalam cache. Menjumlahkan 100,000 nombor di komputer yang sama: `Vec` 16 µs,
   `LinkedList` 547 µs.
4. **Bekasnya kecil.** Pemboleh ubah `Vec`, `BTreeMap` dan `BinaryHeap` ialah 24 bait, dan `HashMap` 48 bait (64-bit, versi ini). Isinya berada di heap, jadi memindahkan pemilikan sentiasa murah.
5. **Tahu saiznya?** `Vec::with_capacity(n)` dan `HashMap::with_capacity(n)` mengelak pembesaran berulang kali. `BTreeMap` tidak mempunyainya; ia membesar satu nod demi satu nod.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: menulis melalui `[ ]`

```rust,compile_fail,E0594
use std::collections::HashMap;

fn main() {
    let mut stok = HashMap::from([("Kopi", 10)]);
    stok["Kopi"] = 9;
    println!("{stok:?}");
}
```

```text
error[E0594]: cannot assign to data in an index of `HashMap<&str, i32>`
 --> src/main.rs:5:5
  |
5 |     stok["Kopi"] = 9;
  |     ^^^^^^^^^^^^^^^^ cannot assign
  |
  = help: trait `IndexMut` is required to modify indexed content, but it is not implemented for `HashMap<&str, i32>`
help: use `.insert()` to insert a value into a `HashMap<&str, i32>`
```

**Kenapa:** `[ ]` pada peta hanya untuk membaca. **Betulkan:** `insert` untuk menetapkan, atau `get_mut`/`entry` untuk mengubah yang sedia ada.

## Ralat 2: kunci yang tidak boleh dibandingkan

```rust,compile_fail,E0277
use std::collections::HashMap;

#[derive(Debug)]
struct Kod {
    rak: char,
    nombor: u32,
}

fn main() {
    let mut lokasi = HashMap::new();
    lokasi.insert(Kod { rak: 'A', nombor: 1 }, "Kopi");
    println!("{lokasi:?}");
}
```

```text
error[E0277]: the trait bound `Kod: Eq` is not satisfied
error[E0277]: the trait bound `Kod: Hash` is not satisfied
```

**Kenapa:** peta mesti tahu bila dua kunci dikira sama. **Betulkan:** `#[derive(Debug, PartialEq, Eq, Hash)]`. Untuk `BTreeMap`: `PartialEq, Eq, PartialOrd, Ord`, dan susunannya mengikut
medan **dari atas ke bawah**. Lagi: [Derive](derive_guide.md).

## Ralat 3: `f64` sebagai kunci

```rust,compile_fail,E0277
use std::collections::BTreeMap;

fn main() {
    let mut ikut_harga = BTreeMap::new();
    ikut_harga.insert(2.50, "Kopi");
    println!("{ikut_harga:?}");
}
```

```text
error[E0277]: the trait bound `{float}: Ord` is not satisfied
```

**Kenapa:** `NaN` tidak sama dengan dirinya sendiri, jadi `f64` tidak mempunyai susunan penuh. **Betulkan:** untuk wang, simpan **sen** sebagai integer. Ia menyelesaikan dua masalah sekali gus.

## Ralat 4: membuang semasa membaca

```rust,compile_fail,E0502
use std::collections::HashMap;

fn main() {
    let mut stok = HashMap::from([("Kopi", 0), ("Teh", 5)]);
    for (nama, baki) in &stok {
        if *baki == 0 {
            stok.remove(nama);
        }
    }
    println!("{stok:?}");
}
```

```text
error[E0502]: cannot borrow `stok` as mutable because it is also borrowed as immutable
  = help: consider using an index-based loop instead, or collecting modifications into a separate collection
```

**Kenapa:** gelung itu masih membaca peta. Cadangan "index-based loop" tidak sesuai di sini: peta tiada kedudukan. **Betulkan:** `retain`, yang menyatakan apa yang **kekal**:

```rust
use std::collections::HashMap;

fn main() {
    let mut stok = HashMap::from([("Kopi", 0), ("Teh", 5)]);
    stok.retain(|_nama, baki| *baki > 0);
    println!("{stok:?}");
}
```

```text
{"Teh": 5}
```

## Ralat 5: `collect` ke mana?

```rust,compile_fail,E0283
fn main() {
    let unik = [3, 1, 3].into_iter().collect();
    println!("{unik:?}");
}
```

```text
error[E0283]: type annotations needed
help: consider giving `unik` an explicit type
     |
   2 |     let unik: Vec<_> = [3, 1, 3].into_iter().collect();
     |             ++++++++
```

⚠️ Cadangan itu compile, tetapi `unik` akan mengandungi `[3, 1, 3]`: **tidak** unik. Compiler tahu ia memerlukan satu jenis; ia tidak tahu niat anda. **Betulkan:** `let unik: BTreeSet<_> = …`.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …saya mahu peta yang mengingati susunan **masuk**, seperti `array` PHP? | Pustaka standard tiada. Simpan `Vec` pasangan jika kecil, atau guna crate `indexmap`. |
| …ujian saya kadang lulus, kadang gagal? | Cari `HashMap` atau `HashSet` yang dicetak, digabung menjadi teks, atau dijadikan `Vec`. Susun dahulu. |
| …`HashMap` terasa perlahan? | Ukur dahulu, dalam release. Kemudian lihat [HashMap › Performance](hashmap.md). |
| …data saya hanya 20 item? | `Vec` dan satu gelung. Betul-betul. |
| …beberapa thread menggunakannya serentak? | Semua collection di sini memerlukan `Mutex` atau `RwLock`: [Multithreading](multithreading.md). |
| …saya perlu cache dengan had saiz (LRU)? | Guna crate `lru`. Membinanya dengan `HashMap` + `LinkedList` tidak berkesan tanpa cursor; [makmal Linked List](linkedlists.md#-makmal-cache-lru) membinanya dengan `HashMap` + `Vec`. |

---

# 🏗️ Makmal: Stok Kedai

Kedai menyimpan produk, mencari mengikut nama, dan mahu amaran stok rendah. Satu collection memegang kebenaran, dan dua lagi ialah indeks. Kodnya kemas, tetapi indeks itu **ketinggalan**. Anda akan
membaikinya.

## Kod Permulaan

`cargo new kedai`, kemudian ganti `src/main.rs`. Ia compile tanpa amaran:

```rust
use std::collections::{BTreeMap, BTreeSet, HashMap};

struct Produk {
    nama: String,
    harga_sen: i64,
    stok: u32,
}

#[derive(Default)]
struct Kedai {
    produk: BTreeMap<u32, Produk>,   // kebenaran: id -> produk
    ikut_nama: HashMap<String, u32>, // indeks: nama -> id
    ikut_stok: BTreeSet<(u32, u32)>, // indeks: (stok, id)
}

impl Kedai {
    fn tambah(&mut self, nama: &str, harga_sen: i64, stok: u32) -> Result<u32, String> {
        let id = self.produk.len() as u32 + 1;
        self.ikut_nama.insert(nama.to_string(), id);
        self.ikut_stok.insert((stok, id));
        self.produk.insert(id, Produk { nama: nama.to_string(), harga_sen, stok });
        Ok(id)
    }

    fn cari(&self, nama: &str) -> Result<u32, String> {
        match self.ikut_nama.get(nama) {
            Some(id) => Ok(*id),
            None => Err(format!("{nama}: tiada")),
        }
    }

    /// Pulangkan jumlah harga dalam sen.
    fn jual(&mut self, nama: &str, kuantiti: u32) -> Result<i64, String> {
        let id = self.cari(nama)?;
        let Some(p) = self.produk.get_mut(&id) else {
            return Err(format!("{nama}: tiada"));
        };
        if p.stok < kuantiti {
            return Err(format!("{nama}: stok {}, diminta {kuantiti}", p.stok));
        }
        p.stok -= kuantiti;
        Ok(p.harga_sen * i64::from(kuantiti))
    }

    fn restok(&mut self, nama: &str, kuantiti: u32) -> Result<(), String> {
        let id = self.cari(nama)?;
        if let Some(p) = self.produk.get_mut(&id) {
            p.stok += kuantiti;
        }
        Ok(())
    }

    /// Produk dengan stok KURANG daripada `had`, yang paling rendah dahulu.
    fn stok_rendah(&self, had: u32) -> Vec<(&str, u32)> {
        let mut hasil = Vec::new();
        for (stok, id) in self.ikut_stok.range(..(had, 0)) {
            hasil.push((self.produk[id].nama.as_str(), *stok));
        }
        hasil
    }

    /// Semua nama, mengikut abjad.
    fn nama(&self) -> Vec<&str> {
        let mut hasil = Vec::new();
        for nama in self.ikut_nama.keys() {
            hasil.push(nama.as_str());
        }
        hasil
    }
}

fn main() {
    let mut k = Kedai::default();
    for (nama, sen, stok) in [("Sabun", 250, 6), ("Gula", 320, 0), ("Beras", 1290, 50), ("Gula", 990, 7)] {
        if let Err(sebab) = k.tambah(nama, sen, stok) {
            println!("ditolak: {sebab}");
        }
    }
    println!("rendah: {:?}", k.stok_rendah(5));

    for (nama, kuantiti) in [("Sabun", 4), ("Beras", 99), ("Rotan", 1)] {
        match k.jual(nama, kuantiti) {
            Ok(sen) => println!("jual {nama}: RM{}.{:02}", sen / 100, sen % 100),
            Err(sebab) => println!("ditolak: {sebab}"),
        }
    }
    if let Err(sebab) = k.restok("Gula", 2) {
        println!("ditolak: {sebab}");
    }
    println!("rendah: {:?}", k.stok_rendah(5));
    println!("nama: {:?}", k.nama());
}

#[cfg(test)]
mod tests {
    use super::*;

    fn kedai(isi: &[(&str, u32)]) -> Kedai {
        let mut k = Kedai::default();
        for (nama, stok) in isi {
            k.tambah(nama, 100, *stok).unwrap();
        }
        k
    }

    #[test]
    fn jual_mengira_harga() {
        assert_eq!(kedai(&[("Teh", 10)]).jual("Teh", 3), Ok(300));
    }

    #[test]
    fn jual_melebihi_stok_ditolak() {
        assert_eq!(kedai(&[("Teh", 2)]).jual("Teh", 3), Err("Teh: stok 2, diminta 3".to_string()));
    }

    #[test]
    fn stok_sama_kedua_duanya_muncul() {
        assert_eq!(kedai(&[("Teh", 2), ("Kopi", 2)]).stok_rendah(5), [("Teh", 2), ("Kopi", 2)]);
    }

    #[test]
    fn jualan_mengemas_kini_amaran() {
        let mut k = kedai(&[("Teh", 6)]);
        k.jual("Teh", 4).unwrap();
        assert_eq!(k.stok_rendah(5), [("Teh", 2)]);
    }

    #[test]
    fn restok_mengemas_kini_amaran() {
        let mut k = kedai(&[("Teh", 0), ("Kopi", 0)]);
        k.restok("Teh", 2).unwrap();
        k.restok("Kopi", 20).unwrap();
        assert_eq!(k.stok_rendah(5), [("Teh", 2)]);
    }

    #[test]
    fn nama_sama_ditolak_tanpa_kesan() {
        let mut k = kedai(&[("Gula", 0)]);
        assert_eq!(k.tambah("Gula", 990, 7), Err("Gula: sudah ada".to_string()));
        assert_eq!((k.produk.len(), k.ikut_stok.len()), (1, 1));
    }

    #[test]
    fn nama_ikut_abjad() {
        let k = kedai(&[("H", 1), ("B", 1), ("F", 1), ("A", 1), ("E", 1), ("C", 1), ("G", 1), ("D", 1)]);
        assert_eq!(k.nama(), ["A", "B", "C", "D", "E", "F", "G", "H"]);
    }
}
```

`cargo test` sekarang: 3 lulus, 4 gagal.

## Tugasan

1. **`nama()`** menjanjikan susunan abjad. Tukar **satu jenis medan** supaya janji itu benar.
2. **`tambah`** dengan nama yang sudah ada mesti ditolak, **sebelum** apa-apa berubah. (Sekarang, `Gula` yang pertama terus wujud dalam `produk`, tetapi tidak boleh dicari lagi.)
3. **Amaran stok** ketinggalan selepas `jual` dan `restok`. Tulis satu fungsi, `ubah_stok(&mut self, id, baru)`, yang mengemas kini `produk` **dan** `ikut_stok`. Gunakannya di kedua-dua tempat.

**Output yang dijangka:**

```text
ditolak: Gula: sudah ada
rendah: [("Gula", 0)]
jual Sabun: RM10.00
ditolak: Beras: stok 50, diminta 99
ditolak: Rotan: tiada
rendah: [("Sabun", 2), ("Gula", 2)]
nama: ["Beras", "Gula", "Sabun"]
```

<details>
<summary>💡 Petunjuk 1 — nama</summary>

`keys()` mengikut susunan peta itu. Peta mana yang tersusun mengikut kunci? `HashMap` tidak lagi digunakan selepas itu, jadi buang ia daripada `use`.
</details>

<details>
<summary>💡 Petunjuk 2 — tambah</summary>

`self.ikut_nama.contains_key(nama)` di baris pertama, dengan `return Err(…)`.
</details>

<details>
<summary>💡 Petunjuk 3 — ubah_stok</summary>

`fn ubah_stok(&mut self, id: u32, baru: u32)`. Pasangan **lama** `(p.stok, id)` mesti dibuang daripada `ikut_stok` sebelum `(baru, id)` dimasukkan. Dalam `jual`, baca `p` dengan
`let p = &self.produk[&id];`, kira jumlah harga dahulu, kemudian panggil `self.ubah_stok(…)`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

`ikut_nama: BTreeMap<String, u32>`, `use std::collections::{BTreeMap, BTreeSet};`, dan:

```rust,ignore
    fn tambah(&mut self, nama: &str, harga_sen: i64, stok: u32) -> Result<u32, String> {
        if self.ikut_nama.contains_key(nama) {
            return Err(format!("{nama}: sudah ada"));
        }
        let id = self.produk.len() as u32 + 1;
        self.ikut_nama.insert(nama.to_string(), id);
        self.ikut_stok.insert((stok, id));
        self.produk.insert(id, Produk { nama: nama.to_string(), harga_sen, stok });
        Ok(id)
    }

    /// Satu-satunya tempat yang mengubah stok selepas produk wujud.
    fn ubah_stok(&mut self, id: u32, baru: u32) {
        if let Some(p) = self.produk.get_mut(&id) {
            self.ikut_stok.remove(&(p.stok, id));
            self.ikut_stok.insert((baru, id));
            p.stok = baru;
        }
    }

    /// Pulangkan jumlah harga dalam sen.
    fn jual(&mut self, nama: &str, kuantiti: u32) -> Result<i64, String> {
        let id = self.cari(nama)?;
        let p = &self.produk[&id];
        if p.stok < kuantiti {
            return Err(format!("{nama}: stok {}, diminta {kuantiti}", p.stok));
        }
        let baru = p.stok - kuantiti;
        let jumlah = p.harga_sen * i64::from(kuantiti);
        self.ubah_stok(id, baru);
        Ok(jumlah)
    }

    fn restok(&mut self, nama: &str, kuantiti: u32) -> Result<(), String> {
        let id = self.cari(nama)?;
        let baru = self.produk[&id].stok + kuantiti;
        self.ubah_stok(id, baru);
        Ok(())
    }
```

`cargo test` → `7 passed`.

**Kenapa begini:**

- **Kenapa bukan `BinaryHeap`?** Ia pandai memberi stok yang paling rendah, tetapi tidak boleh membuang entri **lama** dengan murah apabila stok berubah. `BTreeSet` boleh.
- `id` dalam pasangan itu membenarkan dua produk mempunyai stok yang sama.
- `self.produk[&id]` boleh panic jika indeks menunjuk ke produk yang tiada. Di sini ia tidak boleh berlaku, **kerana** hanya `tambah` dan `ubah_stok` menyentuh collection itu.
</details>

## 🏆 Cabaran

1. Tambah `buang(nama)`. Tiga collection mesti berubah. Selepas itu, kenapa `len() + 1` tidak lagi selamat sebagai `id`?
2. Tulis ujian yang membina semula kedua-dua indeks daripada `produk`, dan membandingkannya dengan yang ada. Panggilnya selepas setiap operasi.
3. Tambah kategori: `BTreeMap<String, BTreeSet<u32>>`. Adakah anda benar-benar memerlukannya, atau cukup dengan menapis `produk` apabila diminta?
4. Cari semua nama yang bermula dengan "Be" menggunakan `range`, bukan dengan menyemak semua nama. (Mulakan pada `String::from("Be")`, dan
   berhenti pada nama pertama yang tidak `starts_with("Be")`.)

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
    fn buang(&mut self, nama: &str) -> Result<(), String> {
        let id = self.cari(nama)?;
        if let Some(p) = self.produk.remove(&id) {
            self.ikut_stok.remove(&(p.stok, id));
        }
        self.ikut_nama.remove(nama);
        Ok(())
    }
```

Dengan id 1, 2 dan 3, buang id 1. Kini `len() + 1` ialah 3, dan produk baru **menimpa** produk 3 yang masih dijual. Nama lama masih menunjuk ke id 3, jadi menjual Gula akan menolak stok Milo. Simpan nombor yang hanya naik, sebagai medan baru `id_terakhir: u32`, dan gunakannya dalam `tambah`:

```rust,ignore
        self.id_terakhir += 1;
        let id = self.id_terakhir;
```

```rust,ignore
    #[test]
    fn id_tidak_digunakan_semula() {
        let mut k = kedai(&[("Teh", 1), ("Kopi", 2), ("Gula", 3)]);
        k.buang("Teh").unwrap();
        assert_eq!(k.tambah("Milo", 100, 9), Ok(4));
        assert_eq!(k.stok_rendah(99), [("Kopi", 2), ("Gula", 3), ("Milo", 9)]);
        k.buang("Milo").unwrap();
        assert_eq!(k.tambah("Susu", 100, 5), Ok(5)); // bukan 4
    }
```

"Kunci terakhir tambah satu" juga nampak betul, tetapi Susu akan mendapat id 4. Resit lama yang menyebut produk 4 kini menunjuk ke barang yang lain. `AUTO_INCREMENT` dalam database ialah pembilang yang sama.

</details>

<details><summary>Jawapan 2</summary>

Dalam `mod tests`:

```rust,ignore
    /// Bina semula kedua-dua indeks daripada `produk`, dan bandingkan.
    fn semak(k: &Kedai) {
        let nama: BTreeMap<String, u32> = k.produk.iter().map(|(id, p)| (p.nama.clone(), *id)).collect();
        let stok: BTreeSet<(u32, u32)> = k.produk.iter().map(|(id, p)| (p.stok, *id)).collect();
        assert_eq!(k.ikut_nama, nama);
        assert_eq!(k.ikut_stok, stok);
        assert_eq!(nama.len(), k.produk.len(), "dua produk dengan nama yang sama");
    }

    #[test]
    fn indeks_sentiasa_sepadan() {
        let mut k = Kedai::default();
        for (nama, stok) in [("Teh", 5), ("Kopi", 0), ("Teh", 9)] {
            let _ = k.tambah(nama, 100, stok);
            semak(&k);
        }
        for kuantiti in [2, 99, 3] {
            let _ = k.jual("Teh", kuantiti);
            semak(&k);
        }
        k.restok("Kopi", 4).unwrap();
        semak(&k);
    }
```

Operasi yang **ditolak** pun disemak, kerana ia tidak boleh meninggalkan separuh perubahan. Uji ujian itu juga: letak semula `tambah`, `jual` atau `restok` daripada kod permulaan ke dalam penyelesaian, satu demi satu. Setiap satu menggagalkannya.

Baris `len` itu perlu. Dengan dua "Teh" dalam `produk`, peta yang dibina semula juga hanya menyimpan yang terakhir. Kedua-dua peta kelihatan sama, sedangkan satu produk sudah tidak boleh dicari.

</details>

<details><summary>Jawapan 3</summary>

Tapis dahulu. Tambah `kategori: String` pada `Produk`, dan:

```rust,ignore
    fn dalam_kategori(&self, kategori: &str) -> Vec<&str> {
        self.produk.values().filter(|p| p.kategori == kategori).map(|p| p.nama.as_str()).collect()
    }
```

Untuk 10,000 produk dalam 20 kategori, ia mengambil 36 µs di komputer kami (release). Tiada pelanggan yang akan menyedarinya. Indeks pula mesti dikemas kini dalam `tambah`, `buang` dan apa-apa yang menukar kategori, dan satu tempat yang terlupa sudah cukup untuk memberi jawapan yang salah.

Tambah indeks itu hanya jika anda **mengukur** masalahnya, contohnya beratus-ratus carian sesaat pada katalog yang besar. Ketika itu:

- `ikut_kategori` ialah indeks ketiga, bukan kebenaran. `kategori` dalam `Produk` kekal.
- Buang set yang menjadi kosong. Jika tidak, senarai kategori memaparkan kategori tanpa barang.
- Tambah satu baris perbandingan pada `semak` dalam jawapan 2.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
    /// Semua nama yang bermula dengan `awalan`, mengikut abjad.
    fn bermula_dengan(&self, awalan: &str) -> Vec<&str> {
        self.ikut_nama
            .range(awalan.to_string()..)
            .map(|(nama, _)| nama.as_str())
            .take_while(|nama| nama.starts_with(awalan))
            .collect()
    }
```

```rust,ignore
    #[test]
    fn cari_ikut_awalan() {
        let k = kedai(&[("Bihun", 1), ("Betik", 1), ("Bawang", 1), ("Beras", 1), ("beras", 1), ("Be", 1)]);
        assert_eq!(k.bermula_dengan("Be"), ["Be", "Beras", "Betik"]);
        assert_eq!(k.bermula_dengan("Z"), Vec::<&str>::new());
    }
```

Dalam susunan abjad, semua nama dengan awalan yang sama duduk bersebelahan, dan awalan itu sendiri ialah yang paling awal. Jadi `range` terus ke situ, dan `take_while` berhenti pada nama pertama yang tidak sepadan. `filter` memberi hasil yang sama, tetapi ia berjalan sehingga hujung peta.

`beras` tidak dijumpai: huruf besar dan kecil ialah kunci yang berbeza. Untuk carian pengguna, simpan nama dalam huruf kecil sebagai kunci indeks, dan nama asal dalam `Produk`.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Anda menerima 500,000 alamat e-mel dan mahu tahu, bagi setiap satu, sama ada ia pernah dilihat. Susunan tidak penting.

- A) `Vec`  B) `HashSet`  C) `BTreeMap`  D) `BinaryHeap`

<details><summary>Jawapan</summary>

**B.** "Ada atau tiada", tanpa susunan. `Vec` akan menyemak purata ratusan ribu item bagi setiap alamat.
</details>

**2. Ramal output.**

```rust
use std::collections::BTreeMap;

fn main() {
    let mut m = BTreeMap::new();
    m.insert("b", 1);
    m.insert("a", 2);
    m.insert("b", 3);
    println!("{m:?}");
}
```

<details><summary>Jawapan</summary>

`{"a": 2, "b": 3}`. Tersusun mengikut kunci, dan `"b"` yang kedua menggantikan yang pertama.
</details>

**3. Cari bug.** Jadual penerbangan disimpan dalam `BTreeMap<Masa, Penerbangan>`. Pada hari sibuk, beberapa penerbangan hilang.

<details><summary>Jawapan</summary>

Dua penerbangan pada minit yang sama mempunyai kunci yang sama, jadi yang kedua menimpa yang pertama. Guna kunci `(masa, nombor_penerbangan)`, atau nilai `Vec<Penerbangan>`.
</details>

**4. Betulkan.** `for x in &v { if *x < 0 { v.remove(…); } }` ditolak compiler.

<details><summary>Jawapan</summary>

`v.retain(|x| *x >= 0);`. Ia berfungsi untuk `Vec`, `VecDeque`, peta dan set.
</details>

**5. Terangkan.** Kenapa `Vec::contains` mengalahkan `HashSet::contains` pada 10 item, sedangkan O(n) "lebih teruk" daripada O(1)?

<details><summary>Jawapan</summary>

Big-O mengabaikan kos tetap. `HashSet` mesti mengira hash setiap kali, walaupun untuk satu item. Membandingkan 10 nombor yang bersebelahan lebih murah daripada satu hash.
</details>

**6. Senario.** Rakan anda menambah medan `jumlah_stok: u32` ke dalam `Kedai` "supaya tidak perlu mengira semula". Apa yang anda tanya?

<details><summary>Jawapan</summary>

Siapa yang mengemas kininya, dan adakah pengiraan semula benar-benar perlahan? Ia indeks baru yang boleh ketinggalan. Jika perlu, kemas kininya di dalam `ubah_stok` dan `tambah` sahaja; jika tidak, kira
apabila diminta.
</details>

---

# 📌 Intipati

- Pilih mengikut **soalan** yang ditanya, bukan mengikut "yang paling laju".
- Tidak pasti: `Vec`. Kunci: `HashMap`. Tersusun atau julat: `BTreeMap`. Giliran: `VecDeque`.
- `HashMap` dan `HashSet` tiada susunan. Jangan mencetaknya terus.
- Kunci yang sama **menimpa**. Untuk nilai yang boleh seri, guna `BTreeSet` pasangan.
- Big-O menerangkan pertumbuhan. Untuk data kecil, ukur.
- Dua collection: satu kebenaran, dan satu fungsi yang mengubah kedua-duanya.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Vec](vector.md) | **Seterusnya:** `len`, `capacity`, slice, sort |
| [HashMap](hashmap.md) | `entry`, pengumpulan, kunci sendiri |
| [HashSet](hashsets.md) | Kesatuan, persilangan, pendua |
| [Queue Operations](queue_operations.md) | `VecDeque` dan channel |
| [BinaryHeap](binaryheap.md) | Keutamaan dengan `struct` sendiri |
| [Benchmarking](benchmarking.md) | Mengukur dengan betul |
| [Closures & Iterators](closures_iterators.md) | `collect`, `filter`, `retain` |

---

# 📋 Rujukan Pantas: BTreeMap dan BTreeSet

| Mahu | `BTreeMap` | `BTreeSet` |
|---|---|---|
| terkecil, terbesar | `first_key_value()`, `last_key_value()` | `first()`, `last()` |
| ambil terkecil, terbesar | `pop_first()`, `pop_last()` | `pop_first()`, `pop_last()` |
| dari X hingga sebelum Y | `range(x..y)` | `range(x..y)` |
| pertama pada atau selepas X | `range(x..).next()` | `range(x..).next()` |
| pecah pada X | `split_off(&x)` | `split_off(&x)` |
| dari terbesar ke terkecil | `iter().rev()` | `iter().rev()` |
| kekalkan sebahagian | `retain(\|k, v\| …)` | `retain(\|x\| …)` |

---

*Struktur data yang betul membuatkan kodnya membosankan. Itu pujian.* 🦀
