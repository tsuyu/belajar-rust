# 🚶 Queue: Giliran yang Tahu Berkata Tidak

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Vector](vector.md)
>
> 🎯 **Anda akan boleh:**
> - guna `VecDeque` sebagai giliran, dan faham kenapa ia tiada `sort` atau slice
> - pilih had, dan apa yang dibuat apabila giliran penuh: tolak, buang, atau tunggu
> - simpan N yang terkini, dan hadkan kadar dengan tetingkap bergerak
> - cari laluan dengan langkah paling sedikit (BFS)
> - hantar kerja antara thread dengan `sync_channel`, dan tamatkannya dengan betul
> - cuba semula kerja yang gagal tanpa menahan yang lain, dan tanpa kehilangannya
> - baca dan betulkan 5 ralat giliran yang biasa
>
> ➡️ **Seterusnya:** [Nombor Besar & Overflow](large_numbers.md) · 🔗 **Berkaitan:** [BinaryHeap](binaryheap.md), [Multithreading](multithreading.md), [Async/Await Asas](async.md), [Redis Integration](redis_integration.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi giliran: `VecDeque<T>`, had dan apa yang dibuat apabila penuh, tetingkap bergerak, BFS, serta cuba semula dan kerja mati.
> Yang paling **penting** dahulu → [BinaryHeap](binaryheap.md). Channel dan kumpulan pekerja secara mendalam → [Multithreading](multithreading.md). Channel Tokio → [Async](async.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. Laluan fail dalam mesej ralat dibuang, dan beberapa mesej hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Sistem yang Tidak Pernah Berkata Tidak

Kedai dalam talian. Tiga pesanan masuk setiap minit, dan dapur menyiapkan dua. Selebihnya beratur:

```rust
use std::collections::VecDeque;

fn main() {
    let mut giliran = VecDeque::new();
    for minit in 1..=600 {
        for _ in 0..3 {
            giliran.push_back(minit); // simpan minit ia masuk
        }
        let mut lama = 0;
        for _ in 0..2 {
            if let Some(masuk) = giliran.pop_front() {
                lama = minit - masuk;
            }
        }
        if minit % 200 == 0 {
            println!("minit {minit}: {} menunggu, yang baru siap menunggu {lama} minit", giliran.len());
        }
    }
}
```

```text
minit 200: 200 menunggu, yang baru siap menunggu 66 minit
minit 400: 400 menunggu, yang baru siap menunggu 133 minit
minit 600: 600 menunggu, yang baru siap menunggu 200 minit
```

Tiada panic. Tiada ralat. Dapur bekerja tanpa henti, dan setiap pesanan akhirnya siap. Tetapi pesanan yang siap pada minit 400 sudah menunggu lebih dua jam, dan setiap pesanan selepasnya menunggu lebih lama lagi.

Giliran itu tidak menyelesaikan masalah. Ia **menyembunyikannya**. Apabila kerja masuk lebih laju daripada kerja keluar, giliran yang lebih besar hanya bermaksud berita buruk yang lebih lambat. Bab ini tentang giliran yang tahu bila untuk berkata tidak.

## 🤔 Fikir Dulu

1. `VecDeque::with_capacity(10)`. Apa berlaku apabila item ke-11 masuk?
2. Satu kerja gagal. Anda letak semula di **depan** supaya ia dicuba segera. Apa yang mungkin berlaku kepada kerja lain?
3. Pekerja mengambil kerja, kemudian program mati. Di mana kerja itu sekarang?

<details>
<summary>💡 Petunjuk</summary>

1. Ia masuk. [Bab 3](#bab-3-apabila-penuh-).
2. Tiada apa-apa, selama-lamanya. [Bab 7](#bab-7-kerja-yang-gagal-).
3. Bergantung pada sama ada sesiapa mencatatnya. [Makmal](#-makmal-giliran-resit).
</details>

## 🗺️ Visual: Masuk Belakang, Keluar Depan

```text
              pop_front                         push_back
   layan  ◀──  [ Ali ][ Mei ][ Raj ][ Siti ]  ◀──  Zara
               depan                belakang

   3 masuk seminit, 2 keluar seminit  →  +1 seminit, setiap minit
```

## 🧾 Analogi: Gerai Nasi Lemak

Gerai yang baik menggantung papan "habis" apabila barisannya sudah sepanjang yang mampu dilayan. Pelanggan yang ditolak pada pukul 8 boleh pergi ke tempat lain. Pelanggan yang beratur sehingga pukul 10 dan **kemudian** diberitahu habis, tidak akan datang lagi.

---

## Peta Pembelajaran

```text
Bab 1  → VecDeque: dua hujung
Bab 2  → Bulatan di dalam Vec
Bab 3  → Apabila penuh (jawapan Senario)
Bab 4  → Tetingkap bergerak
Bab 5  → BFS: laluan paling sedikit langkah
Bab 6  → Antara thread
Bab 7  → Kerja yang gagal
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Giliran Resit
```

---

# BAB 1: Dua Hujung ↔️

```rust
use std::collections::VecDeque;

fn main() {
    let mut q = VecDeque::from(["Ali", "Mei", "Raj"]);
    q.push_back("Siti");

    println!("{:?} {:?}", q.front(), q.back()); // lihat, tanpa mengambil
    println!("{:?}", q.pop_front()); // siapa dahulu dia dapat

    q.push_front("Ambulans"); // hujung depan juga murah
    println!("{q:?}");
    println!("{} {:?}", q[1], q.get(9)); // index dikira dari depan

    while let Some(nama) = q.pop_front() {
        print!("{nama} ");
    }
    println!("| {:?}", q.pop_front()); // kosong: None, bukan panic
}
```

```text
Some("Ali") Some("Siti")
Some("Ali")
["Ambulans", "Mei", "Raj", "Siti"]
Mei None
Ambulans Mei Raj Siti | None
```

| Giliran (FIFO) | Stack (LIFO) |
|---|---|
| masuk `push_back`, keluar `pop_front` | masuk `push_back`, keluar `pop_back` |
| guna `VecDeque` | `Vec` sudah cukup: `push`, `pop` |

`Vec` sebagai giliran juga **berfungsi**, dengan `remove(0)`. Ia hanya menjadi sangat perlahan apabila giliran panjang: [Collections](collection.md#bab-7-kos-teori-dan-ukuran-) ada ukurannya.

Kebanyakan method `Vec` ada di sini juga: `retain`, `drain`, `extend`, `truncate`, `contains`, `iter`. Satu yang tiada ialah `sort`, dan sebabnya ada dalam bab seterusnya.

---

# BAB 2: Bulatan di Dalam Vec ⭕

Bagaimana `pop_front` boleh murah? Tiada item yang berganjak. Hanya tanda "depan" yang bergerak. Dan apabila belakang sampai ke hujung ruang, ia **berpusing** ke permulaan:

```rust
use std::collections::VecDeque;

fn main() {
    let mut q = VecDeque::with_capacity(4);
    q.extend([1, 2, 3, 4]);
    q.pop_front();
    q.pop_front();
    q.push_back(5);

    println!("{q:?}");
    println!("{:?}", q.as_slices()); // susunan sebenar dalam ingatan

    q.make_contiguous().sort_by(|a, b| b.cmp(a));
    println!("{q:?}");
    println!("{:?}", q.as_slices());
}
```

```text
[3, 4, 5]
([3, 4], [5])
[5, 4, 3]
([5, 4, 3], [])
```

```text
selepas 1, 2 keluar, dan 5 masuk:

   [ 5 | . | 3 | 4 ]
         ▲   ▲
         │   └─ depan
         └─ tempat kosong untuk yang seterusnya
```

Anda nampak `3, 4, 5`. Ingatan menyimpannya sebagai **dua kepingan**. Itulah sebabnya tiada `sort` dan tiada `&q[0..2]`: kedua-duanya memerlukan satu kepingan yang bersambung.

`make_contiguous()` menyusun semula ruang itu, dan memberi anda `&mut [T]` yang biasa. Ia O(n), jadi panggil sekali, bukan setiap pusingan. Untuk membaca sebahagian sahaja, `q.range(1..3)` tidak memindahkan apa-apa.

---

# BAB 3: Apabila Penuh 🛑

⚠️ **`with_capacity(n)` bukan had.** Ia hanya menempah ruang. Item seterusnya tetap masuk, dan ruangnya membesar. Jika anda mahu had, anda mesti menyemaknya sendiri, dengan nombor yang **anda** simpan.

Kemudian, jawab satu soalan perniagaan: apabila penuh, siapa yang rugi?

| Dasar | Siapa yang rugi | Sesuai untuk |
|---|---|---|
| **tolak** yang baru | pelanggan baru, serta-merta | pesanan, permintaan web (HTTP 503 atau 429) |
| **buang** yang paling lama | data lama | bacaan sensor, "10 yang terkini" |
| **tunggu** | penghantar; ia menjadi perlahan | saluran kerja dalaman, antara thread (Bab 6) |
| tiada had | semua orang, kemudian | giliran yang **pasti** kecil sahaja |

Dapur dalam Senario, kali ini dengan had 10 dan dasar **tolak**:

```rust
use std::collections::VecDeque;

struct Dapur {
    had: usize,
    giliran: VecDeque<u32>,
}

impl Dapur {
    /// Err(minit) jika penuh: pemanggil menerima semula pesanannya.
    fn terima(&mut self, minit: u32) -> Result<(), u32> {
        if self.giliran.len() >= self.had {
            return Err(minit);
        }
        self.giliran.push_back(minit);
        Ok(())
    }
}

fn main() {
    let mut dapur = Dapur { had: 10, giliran: VecDeque::new() };
    let (mut siap, mut ditolak, mut paling_lama) = (0, 0, 0);

    for minit in 1..=600 {
        for _ in 0..3 {
            if dapur.terima(minit).is_err() {
                ditolak += 1;
            }
        }
        for _ in 0..2 {
            if let Some(masuk) = dapur.giliran.pop_front() {
                siap += 1;
                paling_lama = paling_lama.max(minit - masuk);
            }
        }
    }
    println!("siap {siap}, ditolak {ditolak}, menunggu paling lama {paling_lama} minit");
}
```

```text
siap 1200, ditolak 592, menunggu paling lama 4 minit
```

Dapur menyiapkan 1,200 pesanan, **sama** seperti tanpa had. Tiada kapasiti yang hilang. Bezanya, setiap pesanan yang diterima siap dalam beberapa minit, dan yang ditolak tahu segera.

**Berapa hadnya?** Mula dengan masa menunggu yang boleh diterima, bukan dengan memori: kelajuan × masa. Dua seminit, dan pelanggan sabar 5 minit: had 10.

💡 `Result` di sini lebih baik daripada `bool`. Compiler memberi amaran jika anda mengabaikan `Result`, dan pesanan yang ditolak secara senyap ialah pesanan yang hilang.

---

# BAB 4: Tetingkap Bergerak 🪟

Dasar "buang yang paling lama" memberi anda **N yang terkini**:

```rust
use std::collections::VecDeque;

struct Terkini {
    had: usize,
    bacaan: VecDeque<i32>,
}

impl Terkini {
    fn tambah(&mut self, x: i32) {
        self.bacaan.push_back(x);
        if self.bacaan.len() > self.had {
            self.bacaan.pop_front();
        }
    }

    fn purata(&self) -> Option<f64> {
        if self.bacaan.is_empty() {
            return None;
        }
        Some(self.bacaan.iter().sum::<i32>() as f64 / self.bacaan.len() as f64)
    }
}

fn main() {
    let mut suhu = Terkini { had: 3, bacaan: VecDeque::new() };
    println!("{:?}", suhu.purata());
    for x in [30, 32, 34, 60] {
        suhu.tambah(x);
        println!("{:?} {:?}", suhu.bacaan, suhu.purata());
    }
}
```

```text
None
[30] Some(30.0)
[30, 32] Some(31.0)
[30, 32, 34] Some(32.0)
[32, 34, 60] Some(42.0)
```

Masukkan dahulu, kemudian buang. Jika terbalik, dengan `==`, had 0 tidak pernah dikesan dan tetingkap itu membesar tanpa henti.

Tetingkap itu juga boleh diukur dengan **masa**. "Paling banyak 3 cubaan setiap 10 saat": simpan masa setiap cubaan, dan buang yang sudah tamat tempoh dari depan.

```rust
use std::collections::VecDeque;

struct Tetingkap {
    had: usize,
    tempoh: u64,
    masa: VecDeque<u64>,
}

impl Tetingkap {
    /// `sekarang` dalam saat, dan tidak pernah berundur.
    fn benarkan(&mut self, sekarang: u64) -> bool {
        while self.masa.front().is_some_and(|&m| sekarang - m >= self.tempoh) {
            self.masa.pop_front();
        }
        if self.masa.len() >= self.had {
            return false;
        }
        self.masa.push_back(sekarang);
        true
    }
}

fn main() {
    let mut t = Tetingkap { had: 3, tempoh: 10, masa: VecDeque::new() };
    for saat in [0, 8, 9, 9, 10, 11, 18] {
        println!("saat {saat:>2}: {}", t.benarkan(saat));
    }
}
```

```text
saat  0: true
saat  8: true
saat  9: true
saat  9: false
saat 10: true
saat 11: false
saat 18: true
```

Masa masuk mengikut susunan, jadi yang paling lama **sentiasa** di depan. Itulah sebabnya kita hanya perlu melihat hujungnya.

`benarkan` menerima `sekarang` sebagai parameter, bukan membaca jam sendiri. Ujian anda tidak perlu `sleep`. Dalam program sebenar, kira ia daripada `Instant::elapsed()`, yang tidak pernah berundur; jam dinding boleh.

Untuk mengehadkan pengguna di server web, guna crate yang sudah diuji: [Web Security](web_security.md#bahagian-8-rate-limiting--brute-force-).

---

# BAB 5: BFS: Laluan Paling Sedikit Langkah 🌊

Baling batu ke dalam kolam. Gelombangnya sampai ke semua tempat yang jaraknya 1, kemudian 2, kemudian 3. Itulah *breadth-first search*, dan gilirannya yang menjaga susunan itu:

```rust
use std::collections::VecDeque;

/// Laluan dengan langkah paling sedikit. jiran[a] = tempat yang boleh dituju dari a.
fn laluan(jiran: &[Vec<usize>], mula: usize, tamat: usize) -> Option<Vec<usize>> {
    let mut dari = vec![None; jiran.len()]; // kita sampai ke sini daripada mana?
    dari[mula] = Some(mula);
    let mut giliran = VecDeque::from([mula]);

    while let Some(di_sini) = giliran.pop_front() {
        if di_sini == tamat {
            let mut v = vec![tamat];
            let mut kini = tamat;
            while kini != mula {
                kini = dari[kini]?;
                v.push(kini);
            }
            v.reverse();
            return Some(v);
        }
        for &j in &jiran[di_sini] {
            if dari[j].is_none() {
                dari[j] = Some(di_sini); // tanda semasa MASUK giliran
                giliran.push_back(j);
            }
        }
    }
    None
}

fn main() {
    // 0 → 1 → 2 → 3 → 4, dengan jalan pintas 0 → 5 → 4. Tiada jalan ke 6.
    let jiran = vec![vec![5, 1], vec![2], vec![3], vec![4], vec![], vec![4], vec![0]];
    println!("{:?}", laluan(&jiran, 0, 4));
    println!("{:?}", laluan(&jiran, 0, 0));
    println!("{:?}", laluan(&jiran, 0, 6));
}
```

```text
Some([0, 5, 4])
Some([0])
None
```

- **Tanda semasa masuk, bukan semasa keluar.** Jika tidak, tempat yang sama boleh beratur berkali-kali sebelum gilirannya sampai.
- **Simpan "daripada mana", bukan seluruh laluan.** Satu nombor bagi setiap tempat, dan laluan dibina sekali sahaja, di hujung.
- **Tukar `pop_front` kepada `pop_back`** dan ia menjadi DFS. Cuba: anda mendapat `[0, 1, 2, 3, 4]`. Itu *satu* laluan, tetapi bukan yang terpendek.

Setiap langkah di sini sama kosnya. Jika jalan ada jarak yang berlainan, anda perlukan Dijkstra: [BinaryHeap](binaryheap.md#bab-6-laluan-terpendek-).

---

# BAB 6: Antara Thread 🧵

`VecDeque` milik satu tempat. Untuk menghantar kerja dari satu thread ke thread lain, std ada giliran yang siap: **channel**. `tx` menghantar, `rx` menerima.

`mpsc::channel()` tiada had. Itulah Senario sekali lagi. `mpsc::sync_channel(n)` ada had `n`, dan anda memilih dasarnya pada setiap penghantaran:

```rust
use std::sync::mpsc;

fn main() {
    let (tx, rx) = mpsc::sync_channel(2);
    println!("{:?}", tx.try_send("A"));
    println!("{:?}", tx.try_send("B"));
    println!("{:?}", tx.try_send("C")); // penuh: tolak

    println!("{:?}", rx.recv());
    println!("{:?}", tx.try_send("C")); // ada ruang semula

    drop(tx); // tiada lagi penghantar
    println!("{:?} {:?} {:?}", rx.recv(), rx.recv(), rx.recv());
}
```

```text
Ok(())
Ok(())
Err(TrySendError::Full(..))
Ok("A")
Ok(())
Ok("B") Ok("C") Err(RecvError)
```

Baris terakhir penting: selepas `tx` tiada, penerima masih mendapat **semua** yang sudah beratur, dan barulah `Err`. Itulah cara biasa untuk berkata "tiada lagi kerja".

`send` pula ialah dasar **tunggu**. Penghantar yang laju diperlahankan supaya sepadan dengan penerima. Ini dipanggil *backpressure*. (`thread::spawn` memulakan kerja yang berjalan serentak dengan `main`; `join()` menunggunya tamat dan memberi hasilnya.)

```rust
use std::sync::mpsc;
use std::thread;

fn main() {
    let (tx, rx) = mpsc::sync_channel::<u32>(2);
    let pekerja = thread::spawn(move || rx.iter().sum::<u32>());

    for n in 1..=100 {
        tx.send(n).unwrap(); // menunggu jika 2 sudah beratur
    }
    drop(tx); // tanpa ini, pekerja menunggu selama-lamanya
    println!("{}", pekerja.join().unwrap());
}
```

```text
5050
```

| Terima | Jika kosong |
|---|---|
| `rx.recv()` | tunggu; `Err` apabila semua `tx` sudah tiada |
| `rx.try_recv()` | terus kembali: `Empty` atau `Disconnected` |
| `rx.recv_timeout(d)` | tunggu paling lama `d` |
| `for x in rx` | berhenti apabila semua `tx` sudah tiada |

⚠️ Dua cara untuk tersekat, dan kedua-duanya compile:

- **Satu `tx` terlupa.** `for x in rx` berhenti hanya apabila **setiap** `tx`, termasuk yang asal, sudah dibuang. Klon untuk setiap pekerja, kemudian `drop(tx)`.
- **`send` ke giliran penuh dalam thread yang sama** dengan penerimanya. Penerima tidak akan pernah sampai ke barisnya.

`Ok` daripada `send` bermaksud "sudah beratur", bukan "sudah diproses". Penerima boleh mati seminit kemudian.

**Dalam kod async,** `recv()` std menyekat seluruh thread, bersama task lain di atasnya. Guna `tokio::sync::mpsc`, dengan `.await`: [Async](async.md#bab-5-channels--komunikasi-antara-tasks-). Thread biasa masih boleh menyertainya, melalui `blocking_send` dan `blocking_recv`.

**Beberapa pekerja, satu giliran?** `Receiver` tidak boleh diklon. [Multithreading](multithreading.md#channel-untuk-work-distribution) menunjukkan cara mengongsinya.

---

# BAB 7: Kerja yang Gagal 🔁

E-mel tidak dihantar, server lain tidak menjawab. Kerja yang gagal perlukan tempat untuk pergi:

```text
            ambil               siap
 menunggu ─────────▶ sedang ─────────▶ selesai
    ▲                  │
    │   masih ada      │ gagal, atau pekerja terputus
    └──── cubaan ◀─────┤
                       │ cubaan habis
                       └────────────▶ mati  (untuk dilihat manusia)
```

Empat keputusan, dan setiap satu mudah tersilap:

1. **Cuba semula di belakang, bukan di depan.** Kerja yang rosak di depan menahan semua orang.
2. **Had cubaan.** Alamat e-mel yang salah tetap salah pada kali ke-1,000. Selepas had, pindahkan ke senarai "mati" (*dead letter*), jangan buang. Di situlah anda menemui bug.
3. **Jangan lupakan yang sedang dibuat.** Jika `ambil` hanya `pop_front`, pekerja yang mati membawa kerja itu bersamanya. Simpan dalam `sedang` sehingga dilaporkan.
4. **Kerja mungkin dibuat dua kali.** Pekerja menghantar e-mel, kemudian mati **sebelum** melapor. Giliran tidak tahu, dan memberikannya kepada orang lain. Jadi kerja itu sendiri mesti selamat diulang (*idempotent*): semak "resit 17 sudah dihantar?" sebelum menghantar.

Kegagalan sementara biasanya perlukan **jarak masa** antara cubaan. Simpan `Reverse((masa_cuba_semula, id))` dalam [BinaryHeap](binaryheap.md): yang paling awal keluar dahulu.

⚠️ **Giliran dalam ingatan hilang apabila program dimulakan semula.** Untuk kerja yang tidak boleh hilang, giliran mesti tinggal di luar program: jadual database, atau [Redis](redis_integration.md).

## Dari PHP

| PHP / Laravel | Dalam bab ini |
|---|---|
| `array_shift($q)` | `pop_front()`; `array_shift` juga menomborkan semula kunci |
| `SplQueue` | `VecDeque` |
| `$tries` pada job | `maks` |
| jadual `failed_jobs`, `queue:retry` | `mati` |
| `retry_after` | cabaran 2 dalam makmal |
| `queue:work` sebagai proses berasingan | thread atau task **di dalam** program anda, jadi ia mati bersama program |

---

# 🔬 Di Bawah Tabir

- **`VecDeque` ialah satu blok ingatan** dengan dua nombor: di mana depannya, dan berapa panjangnya. Item ke-`i` berada di `(depan + i)`, ditolak dengan saiz ruang jika terlepas hujung. Sebab itu `q[i]` masih O(1).
- **Apabila penuh, ia membesar** seperti `Vec`: blok baru, dan item dipindahkan. Kos itu dibahagi antara banyak `push`, jadi secara purata ia kecil.
- **Ia tidak mengecut sendiri.** Giliran yang pernah mencecah sejuta masih memegang ruang untuk sejuta. `shrink_to_fit()` melepaskannya.
- **`Vec::from(q)`** menggunakan semula blok yang sama. Jika isinya berpusing, ia diluruskan dahulu.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: mengambil sambil berjalan

```rust,compile_fail,E0502
use std::collections::VecDeque;

fn main() {
    let mut q = VecDeque::from([1, 2, 3]);
    for kerja in &q {
        println!("{kerja}");
        q.pop_front();
    }
}
```

```text
error[E0502]: cannot borrow `q` as mutable because it is also borrowed as immutable
5 |       for kerja in &q {
  |       |            immutable borrow occurs here
  |  _____|            immutable borrow later used here
7 | |         q.pop_front();
  | |         ^^^^^^^^^^^^^ mutable borrow occurs here
  = help: consider using an index-based loop instead, or collecting modifications into a separate collection
```

**Kenapa:** gelung itu meminjam giliran, dan `pop_front` mengubahnya. **Betulkan:** `while let Some(kerja) = q.pop_front()`.

⚠️ **Jangan ikut cadangan index di sini.** `for i in 0..q.len()` dengan `q[i]` dan `pop_front()` compile, mencetak 1 dan 3, kemudian panic dengan `out of bounds access`. Setiap `pop_front` menggerakkan semua nombor index.

## Ralat 2: slice daripada `VecDeque`

```rust,compile_fail,E0308
use std::collections::VecDeque;

fn main() {
    let q = VecDeque::from([3, 1, 2]);
    println!("{:?}", &q[0..2]);
}
```

```text
error[E0308]: mismatched types
5 |     println!("{:?}", &q[0..2]);
  |                         ^^^^ expected `usize`, found `Range<{integer}>`
```

**Kenapa:** item itu mungkin berada dalam dua kepingan ([Bab 2](#bab-2-bulatan-di-dalam-vec-)), jadi tiada satu slice untuk diberikan. **Betulkan:** `q.range(0..2)` untuk membaca, atau `&q.make_contiguous()[0..2]`.

## Ralat 3: `sort`

```rust,compile_fail,E0599
use std::collections::VecDeque;

fn main() {
    let mut q = VecDeque::from([3, 1, 2]);
    q.sort();
    println!("{q:?}");
}
```

```text
error[E0599]: no method named `sort` found for struct `VecDeque<T, A>` in the current scope
5 |     q.sort();
  |       ^^^^ method not found in `VecDeque<{integer}>`
```

**Kenapa:** sebab yang sama. **Betulkan:** `q.make_contiguous().sort()`. Jika anda menyusun giliran **setiap kali** item masuk, anda sebenarnya mahukan [BinaryHeap](binaryheap.md).

## Ralat 4: menggunakan kerja selepas menghantarnya

```rust,compile_fail,E0382
use std::sync::mpsc;

fn main() {
    let (tx, rx) = mpsc::channel();
    let kerja = String::from("resit 17");
    tx.send(kerja).unwrap();
    println!("dihantar: {kerja}");
    println!("{}", rx.recv().unwrap());
}
```

```text
error[E0382]: borrow of moved value: `kerja`
5 |     let kerja = String::from("resit 17");
  |         ----- move occurs because `kerja` has type `String`, which does not implement the `Copy` trait
6 |     tx.send(kerja).unwrap();
  |             ----- value moved here
7 |     println!("dihantar: {kerja}");
  |                          ^^^^^ value borrowed here after move
```

**Kenapa:** kerja itu kini milik penerima. Inilah yang menjadikan channel selamat: dua thread tidak boleh memegang data yang sama. **Betulkan:** cetak **sebelum** menghantar, atau simpan `id` sahaja. `clone()` betul, tetapi jarang perlu.

## Ralat 5: dua penerima

```rust,compile_fail,E0599
use std::sync::mpsc;

fn main() {
    let (tx, rx) = mpsc::channel::<u32>();
    let rx2 = rx.clone();
    tx.send(1).unwrap();
    println!("{:?} {:?}", rx.recv(), rx2.recv());
}
```

```text
error[E0599]: no method named `clone` found for struct `std::sync::mpsc::Receiver<T>` in the current scope
5 |     let rx2 = rx.clone();
  |                  ^^^^^ method not found in `std::sync::mpsc::Receiver<u32>`
```

**Kenapa:** mpsc = *multi-producer, **single**-consumer*. `tx` boleh diklon, `rx` tidak. **Betulkan:** satu channel bagi setiap pekerja, atau kongsi `rx` melalui `Arc<Mutex<_>>`: [Multithreading](multithreading.md#channel-untuk-work-distribution).

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …saya kongsi `rx` dengan `Arc` sahaja? | `E0277`: `Receiver` tidak `Sync`. Perlu `Mutex` juga. |
| …`sync_channel(0)`? | Tiada ruang menunggu. `send` menunggu sehingga penerima **sedang** mengambil. |
| …semua penerima sudah tiada? | `send` memulangkan `Err`, dan kerja itu ada di dalamnya: `e.0`. |
| …kerja **panic** di dalam pekerja? | Thread itu mati, dan yang lain terus. Satu demi satu, sehingga tiada pekerja. Kes yang dijangka patut memulangkan `Result`, bukan panic. |
| …saya mahu yang penting dahulu? | Bukan giliran biasa: [BinaryHeap](binaryheap.md). |
| …`q.remove(i)` di tengah? | Ada, memulangkan `Option`, dan O(n). Untuk satu item sekali-sekala, tidak mengapa. |

---

# 🏗️ Makmal: Giliran Resit

Kedai menghantar resit melalui e-mel. Pagi tadi pekerja yang menghantar terputus, dan pelanggan nombor 20 tidak pernah menerima resitnya. Tiada ralat dalam log. Resit 18 pula, yang alamatnya salah, dicuba berulang kali sementara resit 19 menunggu di belakangnya.

`Giliran` ini mengikut gambar rajah dalam [Bab 7](#bab-7-kerja-yang-gagal-).

## Kod Permulaan

`cargo new resit`, kemudian ganti `src/main.rs`:

```rust
use std::collections::VecDeque;

#[derive(Debug)]
struct Kerja {
    id: u32,
    cuba: u32, // berapa kali sudah diambil
}

#[derive(Debug, PartialEq)]
enum Tolak {
    Penuh,
    SudahAda,
}

/// Kerja bergerak: menunggu → sedang → siap, atau kembali menunggu, atau mati.
struct Giliran {
    had: usize, // kerja yang belum selesai: menunggu + sedang
    maks: u32,  // cubaan paling banyak bagi satu kerja
    menunggu: VecDeque<Kerja>,
    sedang: Vec<Kerja>,
    mati: Vec<Kerja>, // sudah cukup dicuba; perlu dilihat oleh manusia
}

impl Giliran {
    fn baru(had: usize, maks: u32) -> Giliran {
        Giliran { had, maks, menunggu: VecDeque::new(), sedang: Vec::new(), mati: Vec::new() }
    }

    /// Terima kerja baru, atau tolak dengan sebab.
    fn masuk(&mut self, id: u32) -> Result<(), Tolak> {
        if self.menunggu.iter().any(|k| k.id == id) {
            return Err(Tolak::SudahAda);
        }
        if self.menunggu.len() >= self.had {
            return Err(Tolak::Penuh);
        }
        self.menunggu.push_back(Kerja { id, cuba: 0 });
        Ok(())
    }

    /// Pekerja mengambil kerja seterusnya. Ia kekal dalam `sedang` sehingga dilaporkan.
    fn ambil(&mut self) -> Option<u32> {
        let mut kerja = self.menunggu.pop_front()?;
        kerja.cuba += 1;
        let id = kerja.id;
        self.sedang.push(kerja);
        Some(id)
    }

    /// Pekerja melapor: berjaya. false jika kerja itu tidak sedang dibuat.
    fn siap(&mut self, id: u32) -> bool {
        self.keluarkan(id).is_some()
    }

    /// Pekerja melapor: gagal. Cuba lagi kemudian, atau hantar ke `mati`.
    fn gagal(&mut self, id: u32) -> bool {
        let Some(kerja) = self.keluarkan(id) else {
            return false;
        };
        if kerja.cuba > self.maks {
            self.mati.push(kerja);
        } else {
            self.menunggu.push_front(kerja);
        }
        true
    }

    /// Semua pekerja terputus tanpa melapor. Selamatkan kerja yang mereka pegang.
    fn pulih(&mut self) {
        self.sedang.clear();
    }

    fn keluarkan(&mut self, id: u32) -> Option<Kerja> {
        let i = self.sedang.iter().position(|k| k.id == id)?;
        Some(self.sedang.remove(i))
    }

    /// Nombor yang menunggu, dari depan.
    fn senarai(&self) -> Vec<u32> {
        self.menunggu.iter().map(|k| k.id).collect()
    }
}

/// Pura-pura menghantar e-mel. Alamat resit 18 salah.
fn hantar(id: u32) -> bool {
    id != 18
}

fn main() {
    let mut g = Giliran::baru(4, 3);
    for id in [17, 18, 19] {
        println!("masuk {id}: {:?}", g.masuk(id));
    }
    while let Some(id) = g.ambil() {
        if hantar(id) {
            g.siap(id);
            println!("resit {id}: dihantar");
        } else {
            g.gagal(id);
            println!("resit {id}: gagal");
        }
    }
    println!("perlu dilihat: {:?}", g.mati);

    for id in [20, 21] {
        println!("masuk {id}: {:?}", g.masuk(id));
    }
    println!("ambil {:?}, kemudian semua pekerja terputus", g.ambil());
    g.pulih();
    println!("menunggu: {:?}", g.senarai());
}

#[cfg(test)]
mod tests {
    use super::*;

    fn dengan(had: usize, maks: u32, id: &[u32]) -> Giliran {
        let mut g = Giliran::baru(had, maks);
        for &i in id {
            assert_eq!(g.masuk(i), Ok(()));
        }
        g
    }

    #[test]
    fn siapa_dahulu_dia_dapat() {
        let mut g = dengan(5, 3, &[1, 2, 3]);
        assert_eq!(g.masuk(2), Err(Tolak::SudahAda));
        assert_eq!((g.ambil(), g.ambil(), g.ambil(), g.ambil()), (Some(1), Some(2), Some(3), None));
    }

    #[test]
    fn siap_memberi_ruang() {
        let mut g = dengan(1, 3, &[1]);
        assert_eq!(g.masuk(2), Err(Tolak::Penuh));
        g.ambil();
        assert!(g.siap(1));
        assert_eq!(g.masuk(2), Ok(()));
        assert_eq!(g.masuk(1), Err(Tolak::Penuh));
    }

    #[test]
    fn laporan_untuk_kerja_yang_tidak_diambil() {
        let mut g = dengan(5, 3, &[1]);
        assert!(!g.siap(1));
        assert!(!g.gagal(9));
        assert_eq!(g.senarai(), [1]);
    }

    #[test]
    fn yang_sedang_dibuat_masih_ada() {
        let mut g = dengan(5, 3, &[1]);
        g.ambil();
        assert_eq!(g.masuk(1), Err(Tolak::SudahAda));
        g.siap(1);
        assert_eq!(g.masuk(1), Ok(()));
    }

    #[test]
    fn had_mengira_yang_sedang_dibuat() {
        let mut g = dengan(2, 3, &[1, 2]);
        g.ambil();
        assert_eq!(g.masuk(3), Err(Tolak::Penuh));
    }

    #[test]
    fn yang_gagal_tidak_menahan_orang_lain() {
        let mut g = dengan(5, 3, &[1, 2]);
        g.ambil();
        assert!(g.gagal(1));
        assert_eq!(g.senarai(), [2, 1]);
    }

    #[test]
    fn berhenti_selepas_cubaan_maksimum() {
        let mut g = dengan(5, 3, &[1]);
        let mut cubaan = 0;
        while let Some(id) = g.ambil() {
            cubaan += 1;
            assert!(cubaan <= 10, "kerja ini tidak pernah berhenti");
            g.gagal(id);
        }
        assert_eq!(cubaan, 3);
        assert_eq!(g.mati.len(), 1);
    }

    #[test]
    fn semua_pekerja_terputus() {
        let mut g = dengan(5, 2, &[1, 2, 3]);
        g.ambil();
        g.ambil();
        g.pulih();
        assert_eq!(g.senarai(), [1, 2, 3]); // kembali ke tempat asal
        g.ambil();
        g.pulih(); // kerja 1 diambil kali kedua, dan terputus lagi
        assert_eq!(g.senarai(), [2, 3]);
        assert_eq!(g.mati[0].id, 1);
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal.

Jalankan `cargo run` juga. Baris terakhir sepatutnya ada 20.

## Tugasan

1. **`masuk`**, pendua: kerja yang **sedang dibuat** juga masih ada. Ia tidak boleh masuk sekali lagi.
2. **`masuk`**, had: `had` mengira kerja yang belum selesai, iaitu yang menunggu **dan** yang sedang dibuat.
3. **`gagal`**, tempat: kerja yang gagal tidak boleh menahan orang lain.
4. **`gagal`**, had cubaan: `maks` 3 bermaksud dicuba 3 kali, bukan 4.
5. **`pulih`**: semua yang sedang dibuat kembali ke **depan**, mengikut susunan asal. Yang cubaannya sudah habis pergi ke `mati`.

**Output yang dijangka:**

```text
masuk 17: Ok(())
masuk 18: Ok(())
masuk 19: Ok(())
resit 17: dihantar
resit 18: gagal
resit 19: dihantar
resit 18: gagal
resit 18: gagal
perlu dilihat: [Kerja { id: 18, cuba: 3 }]
masuk 20: Ok(())
masuk 21: Ok(())
ambil Some(20), kemudian semua pekerja terputus
menunggu: [20, 21]
```

<details>
<summary>💡 Petunjuk 1 — pendua</summary>

`.iter().chain(&self.sedang)` berjalan melalui kedua-dua senarai.
</details>

<details>
<summary>💡 Petunjuk 2 — had</summary>

Dua `len()`.
</details>

<details>
<summary>💡 Petunjuk 3 dan 4 — gagal</summary>

Satu perkataan, dan satu aksara. Jangan panggil `masuk` untuk memasukkannya semula: `cuba` akan kembali kepada 0, dan kerja itu tidak akan pernah berhenti.
</details>

<details>
<summary>💡 Petunjuk 5 — pulih</summary>

`push_front` satu demi satu **membalikkan** susunan. Jadi, mula dari belakang `sedang`. `pop()` memberi anda yang terakhir.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Fungsi lain dan `main` tidak berubah.

```rust,ignore
// dalam impl Giliran:
    /// Terima kerja baru, atau tolak dengan sebab.
    fn masuk(&mut self, id: u32) -> Result<(), Tolak> {
        if self.menunggu.iter().chain(&self.sedang).any(|k| k.id == id) {
            return Err(Tolak::SudahAda);
        }
        if self.menunggu.len() + self.sedang.len() >= self.had {
            return Err(Tolak::Penuh);
        }
        self.menunggu.push_back(Kerja { id, cuba: 0 });
        Ok(())
    }

    /// Pekerja melapor: gagal. Cuba lagi kemudian, atau hantar ke `mati`.
    fn gagal(&mut self, id: u32) -> bool {
        let Some(kerja) = self.keluarkan(id) else {
            return false;
        };
        if kerja.cuba >= self.maks {
            self.mati.push(kerja);
        } else {
            self.menunggu.push_back(kerja);
        }
        true
    }

    /// Semua pekerja terputus tanpa melapor. Selamatkan kerja yang mereka pegang.
    fn pulih(&mut self) {
        // Dari belakang, supaya yang paling awal diambil berakhir di depan sekali
        while let Some(kerja) = self.sedang.pop() {
            if kerja.cuba >= self.maks {
                self.mati.push(kerja);
            } else {
                self.menunggu.push_front(kerja);
            }
        }
    }
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **Had mengira yang sedang dibuat,** supaya kerja yang gagal sentiasa ada tempat untuk kembali. Jika had hanya mengira yang menunggu, kerja baru mengisi tempat itu, dan `gagal` terpaksa melebihi had atau membuang kerja.
- **`pulih` juga menyemak `maks`.** Ada kerja yang **mematikan** pekerjanya setiap kali. Tanpa semakan ini, ia dipulihkan, mematikan pekerja, dipulihkan lagi, tanpa henti.
- **`cuba` naik semasa `ambil`,** bukan semasa `gagal`. Pekerja yang mati tidak sempat melapor apa-apa.
- **Nombor dalam `mati` boleh masuk semula.** Seseorang membetulkan alamat itu, dan `masuk(18)` memulakannya dengan `cuba: 0`.
- **`siap` boleh memulangkan `false`.** Pekerja yang disangka terputus mungkin hanya lambat. Laporannya tiba selepas kerja itu dipulihkan, dan orang lain akan membuatnya semula. Resit mungkin dihantar **dua kali**, jadi penghantaran itu sendiri mesti selamat diulang. Jika orang lain **sudah** mengambilnya semula, laporan yang lewat itu pula dikira sebagai laporan orang itu, dan `siap` memulangkan `true`. Menghantar nombor `cuba` bersama laporan membezakan kedua-duanya.
- **Ia masih dalam ingatan.** `pulih` menyelamatkan kerja apabila **pekerja** mati, bukan apabila **program** mati. Untuk itu, simpan senarai yang sama dalam database atau [Redis](redis_integration.md).
</details>

## 🏆 Cabaran

1. **Cuba kemudian.** Kerja yang gagal menunggu 1, 2, kemudian 4 minit. `ambil(sekarang: u64)` memindahkan yang sudah tiba masanya ke `menunggu`. Guna `BinaryHeap<Reverse<(u64, u32)>>`.
2. **Satu pekerja sahaja yang mati.** `pulih` mengambil semuanya, termasuk milik pekerja yang masih hidup. Simpan bila setiap kerja diambil, dan tulis `pulih_yang_lama(sekarang, tempoh)`.
3. **Adil.** Seorang pelanggan memasukkan 1,000 kerja, dan orang lain menunggu di belakangnya. Simpan satu `VecDeque` bagi setiap pelanggan, dan layan bergilir-gilir.
4. **Token bucket.** 5 sesaat, baldi 10. `benarkan(sekarang_ms: u64)`. Uji begini: setiap 390 ms, panggil `benarkan` sehingga ia menolak. Selepas baldi awal habis, kadarnya mesti kira-kira 5 sesaat. Hati-hati dengan baki pecahan apabila anda membundarkan ke bawah.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Heap itu menyimpan `(masa, id)` sahaja, jadi `Kerja` dan kiraan `cuba` memerlukan tempat sendiri. Dua medan baru, `tangguh: BinaryHeap<Reverse<(u64, u32)>>` dan `rehat: HashMap<u32, Kerja>`, dengan `BinaryHeap`, `HashMap` dan `std::cmp::Reverse` dalam `use`. Masa dikira dalam saat:

```rust,ignore
    /// Pekerja mengambil kerja seterusnya. None: tiada yang boleh dibuat SEKARANG.
    fn ambil(&mut self, sekarang: u64) -> Option<u32> {
        while let Some(&Reverse((masa, id))) = self.tangguh.peek()
            && masa <= sekarang
        {
            self.tangguh.pop();
            self.menunggu.extend(self.rehat.remove(&id));
        }
        let mut kerja = self.menunggu.pop_front()?;
        kerja.cuba += 1;
        let id = kerja.id;
        self.sedang.push(kerja);
        Some(id)
    }

    /// Pekerja melapor: gagal. Cuba lagi selepas 1, 2, 4 ... minit, atau hantar ke `mati`.
    fn gagal(&mut self, id: u32, sekarang: u64) -> bool {
        let Some(kerja) = self.keluarkan(id) else {
            return false;
        };
        if kerja.cuba >= self.maks {
            self.mati.push(kerja);
        } else {
            let minit = 2u64.pow((kerja.cuba - 1).min(10)); // had: kira-kira 17 jam
            self.tangguh.push(Reverse((sekarang + 60 * minit, id)));
            self.rehat.insert(id, kerja);
        }
        true
    }
```

Kerja yang berehat masih **belum selesai**, jadi `masuk` mesti mengiranya dalam kedua-dua semakan:

```rust,ignore
        if self.menunggu.iter().chain(&self.sedang).any(|k| k.id == id) || self.rehat.contains_key(&id) {
            return Err(Tolak::SudahAda);
        }
        if self.menunggu.len() + self.sedang.len() + self.rehat.len() >= self.had {
            return Err(Tolak::Penuh);
        }
```

```rust,ignore
    #[test]
    fn menunggu_1_2_4_minit() {
        let mut g = dengan(1, 4, &[1]);
        let mut diambil = Vec::new();
        for saat in 0..1000 {
            if let Some(id) = g.ambil(saat) {
                diambil.push(saat);
                g.gagal(id, saat);
            } else if g.mati.is_empty() {
                assert_eq!(g.masuk(1), Err(Tolak::SudahAda));
                assert_eq!(g.masuk(2), Err(Tolak::Penuh));
            }
        }
        assert_eq!(diambil, [0, 60, 180, 420]);
        assert_eq!(g.mati[0].cuba, 4);
    }
```

- Dua ujian makmal berubah maksudnya. Dalam `yang_gagal_tidak_menahan_orang_lain`, `senarai()` kini `[2]`, kerana kerja 1 sedang berehat. `berhenti_selepas_cubaan_maksimum` mesti memajukan masa sebelum setiap `ambil`.
- Penantian 4 minit memerlukan `maks` sekurang-kurangnya 4. Dengan `maks` 3, cubaan ketiga ialah yang terakhir.
- `None` tidak lagi bermaksud semuanya selesai. `while let` dalam `main` akan berhenti sementara resit 18 masih berehat. Pekerja sebenar tidur sehingga masa di atas `tangguh`, kemudian mencuba lagi.
- `sekarang` ialah parameter, jadi ujian ini tidak menunggu 7 minit.

</details>

<details><summary>Jawapan 2</summary>

Simpan masa di sebelah kerja: `sedang: Vec<(u64, Kerja)>`. `ambil(sekarang: u64)` menolak `(sekarang, kerja)` ke dalamnya, dan `masuk` serta `keluarkan` membaca bahagian kedua pasangan itu.

```rust,ignore
    /// Selamatkan kerja yang diambil `tempoh` saat yang lalu atau lebih lama.
    fn pulih_yang_lama(&mut self, sekarang: u64, tempoh: u64) {
        let lama: Vec<(u64, Kerja)> =
            self.sedang.extract_if(.., |(bila, _)| sekarang.saturating_sub(*bila) >= tempoh).collect();
        for (_, kerja) in lama.into_iter().rev() {
            if kerja.cuba >= self.maks {
                self.mati.push(kerja);
            } else {
                self.menunggu.push_front(kerja);
            }
        }
    }

    /// Semua pekerja terputus tanpa melapor. Selamatkan kerja yang mereka pegang.
    fn pulih(&mut self) {
        self.pulih_yang_lama(0, 0);
    }
```

```rust,ignore
    #[test]
    fn hanya_yang_lama_dipulihkan() {
        let mut g = dengan(5, 2, &[1, 2, 3, 4]);
        g.ambil(0);
        g.ambil(10);
        g.ambil(95);
        g.pulih_yang_lama(100, 60);
        assert_eq!(g.senarai(), [1, 2, 4]); // susunan asal
        assert!(g.siap(3)); // pekerja yang masih hidup tidak diganggu
        assert!(!g.siap(1)); // laporan yang lewat
    }
```

Giliran tidak tahu sama ada pekerja itu mati atau hanya lambat. Ia hanya tahu masa. Jadi `tempoh` mesti **lebih panjang** daripada kerja yang paling lama. Jika kerja biasa mengambil 50 saat dan `tempoh` ialah 60, satu hari yang sibuk sudah cukup untuk menghantar resit dua kali. `retry_after` dalam Laravel mempunyai syarat yang sama.

</details>

<details><summary>Jawapan 3</summary>

```rust
use std::collections::{HashMap, VecDeque};

#[derive(Default)]
struct Adil {
    kerja: HashMap<String, VecDeque<u32>>, // pelanggan → kerjanya; tiada yang kosong
    pusingan: VecDeque<String>,            // pelanggan yang ada kerja, setiap satu sekali
}

impl Adil {
    fn masuk(&mut self, pelanggan: &str, id: u32) {
        let q = self.kerja.entry(pelanggan.to_string()).or_default();
        if q.is_empty() {
            self.pusingan.push_back(pelanggan.to_string());
        }
        q.push_back(id);
    }

    fn ambil(&mut self) -> Option<(String, u32)> {
        let nama = self.pusingan.pop_front()?;
        let q = self.kerja.get_mut(&nama)?;
        let id = q.pop_front()?;
        if q.is_empty() {
            self.kerja.remove(&nama);
        } else {
            self.pusingan.push_back(nama.clone()); // ke belakang, tunggu giliran lagi
        }
        Some((nama, id))
    }
}

fn main() {
    let mut g = Adil::default();
    for id in 1..=1000 {
        g.masuk("Ali", id);
    }
    g.masuk("Siti", 2001);
    g.masuk("Mei", 3001);

    let mut dapat = Vec::new();
    while let Some((_, id)) = g.ambil() {
        dapat.push(id);
    }
    assert_eq!(dapat[..5], [1, 2001, 3001, 2, 3]); // Siti menunggu satu kerja, bukan 1,000
    assert_eq!(dapat.len(), 1002);
    assert!(g.kerja.is_empty());
}
```

Pelanggan masuk ke `pusingan` hanya apabila gilirannya **kosong** sebelum itu. Jika ia ditambah pada setiap `masuk`, Ali ada 1,000 tempat dalam pusingan, dan kita kembali kepada masalah asal. Giliran yang habis dibuang daripada peta, supaya peta tidak menyimpan setiap pelanggan yang pernah datang.

Had juga patut dikira bagi setiap pelanggan. Dengan satu `had` untuk semua, 1,000 kerja Ali memenuhkannya, dan Siti ditolak di pintu sebelum pusingan sempat membantunya.

</details>

<details><summary>Jawapan 4</summary>

```rust
/// 5 token sesaat, paling banyak 10. Dikira dalam SEPERSERIBU token.
struct Baldi {
    baki: u64,
    terakhir: u64,
}

impl Baldi {
    fn penuh(sekarang_ms: u64) -> Baldi {
        Baldi { baki: 10_000, terakhir: sekarang_ms }
    }

    fn benarkan(&mut self, sekarang_ms: u64) -> bool {
        let berlalu = sekarang_ms.saturating_sub(self.terakhir);
        self.terakhir += berlalu;
        // 5 token sesaat = 5 perseribu token setiap ms, tanpa bahagi
        self.baki = self.baki.saturating_add(berlalu.saturating_mul(5)).min(10_000);
        if self.baki < 1_000 {
            return false;
        }
        self.baki -= 1_000;
        true
    }
}

fn main() {
    let mut b = Baldi::penuh(0);
    let mut kira = |masa: u64| {
        let mut n = 0;
        while b.benarkan(masa) {
            n += 1;
        }
        n
    };
    assert_eq!(kira(0), 10); // baldi awal
    let jumlah: u32 = (1..=100).map(|i| kira(i * 390)).sum();
    assert_eq!(jumlah, 195); // 39 saat × 5
    assert_eq!(kira(1_000_000), 10); // lama tidak digunakan: tidak melebihi baldi
}
```

Dalam 390 ms, 1.95 token masuk. Kod yang mengira token penuh, `berlalu * 5 / 1000`, mendapat 1, kemudian menetapkan `terakhir = sekarang` dan membuang 0.95 itu setiap kali. Dalam ujian yang sama ia membenarkan **100**, bukan 195: hampir separuh kadarnya hilang, tanpa ralat.

Unit yang lebih kecil menyelesaikannya kerana tiada pembahagian langsung. `f64` juga hampir betul di sini, tetapi integer memberi jawapan yang tepat dan mudah diuji.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Sensor menghantar 100 bacaan sesaat, dan skrin melukis 10 kali sesaat. Skrin hanya perlu yang terkini. Dasar apabila penuh?

- A) tolak yang baru  B) buang yang paling lama  C) tunggu  D) tiada had

<details><summary>Jawapan</summary>

**B.** Bacaan lama tidak bernilai lagi. A menyimpan data yang basi dan menolak yang segar. C memperlahankan sensor. D ialah Senario.
</details>

**2. Ramal output.**

```rust
use std::collections::VecDeque;

fn main() {
    let mut q = VecDeque::from([1, 2, 3]);
    q.push_front(0);
    if let Some(x) = q.pop_front() {
        q.push_back(x);
    }
    q.pop_back();
    println!("{q:?} {}", q[0]);
}
```

<details><summary>Jawapan</summary>

`[1, 2, 3] 1`. 0 masuk di depan, dipindahkan ke belakang, kemudian dibuang dari belakang.
</details>

**3. Cari bug.** Had 100, menurut penulisnya.

```rust,ignore
let mut q = VecDeque::with_capacity(100);
// …
if q.len() < q.capacity() {
    q.push_back(kerja);
}
```

<details><summary>Jawapan</summary>

`capacity()` ialah ruang yang **ada**, bukan had yang anda pilih. Dokumentasi hanya menjanjikan "sekurang-kurangnya" 100, dan jika bahagian lain program menggunakan `extend` atau `reserve`, nombor itu membesar dan "had" anda turut membesar. Simpan `had` sebagai medan sendiri.
</details>

**4. Betulkan.** Program ini mencetak semua hasil, dan tidak pernah tamat.

```rust,ignore
let (tx, rx) = mpsc::channel();
for id in 0..3 {
    let tx = tx.clone();
    thread::spawn(move || tx.send(id * 10).unwrap());
}
for hasil in rx {
    println!("{hasil}");
}
```

<details><summary>Jawapan</summary>

Tiga klon dibuang apabila thread tamat, tetapi `tx` yang **asal** masih hidup dalam `main`. `for` menunggu kerja yang mungkin datang daripadanya. Tambah `drop(tx);` sebelum gelung kedua.
</details>

**5. Terangkan.** Pengurus berkata: "Giliran sentiasa penuh, jadi naikkan had daripada 1,000 kepada 100,000." Kenapa itu mungkin tidak membantu?

<details><summary>Jawapan</summary>

Jika kerja masuk lebih laju daripada kerja keluar **secara purata**, mana-mana had akan penuh. Had yang lebih besar hanya menjadikan setiap kerja menunggu lebih lama. Giliran menyerap **lonjakan** sementara. Untuk beban yang tetap, tambah pekerja, percepatkan kerja, atau kurangkan yang masuk.
</details>

**6. Senario.** Giliran anda menghantar kerja gagal ke belakang, dan `maks` ialah 5. Panggilan ke bank gagal kerana rangkaian terputus **selepas** wang dipotong. Apa yang berlaku?

<details><summary>Jawapan</summary>

Pelanggan mungkin dicaj sehingga 5 kali. "Gagal" di sini bermaksud "saya tidak tahu". Hantar kunci unik bagi setiap bayaran (*idempotency key*) supaya bank mengenali ulangan, atau tanya status bayaran itu sebelum mencuba semula.
</details>

---

# 📌 Intipati

- Giliran: `VecDeque`, `push_back`, `pop_front`. Stack: `Vec`.
- Giliran tanpa had menyembunyikan masalah. Pilih had daripada masa menunggu, dan pilih siapa yang rugi: tolak, buang, atau tunggu.
- `with_capacity` bukan had.
- Isinya mungkin dua kepingan. `make_contiguous()` sebelum `sort` atau slice.
- Antara thread: `sync_channel(n)`, dan `drop(tx)`.
- Cuba semula di **belakang**, dengan had, dan simpan yang mati. Kerja mesti selamat diulang.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Nombor Besar & Overflow](large_numbers.md) | **Seterusnya:** apabila nombor tidak muat |
| [BinaryHeap](binaryheap.md) | Yang paling penting dahulu, dan cuba semula mengikut masa |
| [Multithreading](multithreading.md) | Channel, kumpulan pekerja, `Arc<Mutex<_>>` |
| [Async](async.md) | Channel Tokio, dan mengehadkan kerja serentak |
| [Redis](redis_integration.md) | Data yang hidup lebih lama daripada program |

---

# 📋 Rujukan Pantas: Queue

| Mahu | Tulis | Hasil |
|---|---|---|
| masuk belakang | `q.push_back(x)` | |
| keluar depan | `q.pop_front()` | `Option<T>` |
| lihat hujung | `q.front()`, `q.back()` | `Option<&T>` |
| item ke-i | `q.get(i)`; `q[i]` panic jika tiada | `Option<&T>` |
| proses semua | `while let Some(x) = q.pop_front()` | |
| sebahagian | `q.range(1..3)` | iterator |
| susun | `q.make_contiguous().sort()` | |
| N terkini | `q.push_back(x); if q.len() > n { q.pop_front(); }` | |
| jadi `Vec` | `Vec::from(q)` | `Vec<T>` |
| channel berhad | `mpsc::sync_channel(n)` | `(SyncSender, Receiver)` |
| hantar, tunggu ruang | `tx.send(x)` | `Err` jika penerima tiada |
| hantar, jangan tunggu | `tx.try_send(x)` | `Full` atau `Disconnected` |

---

*Giliran yang baik bukan yang paling panjang. Ia yang berani menggantung papan "habis".* 🦀
