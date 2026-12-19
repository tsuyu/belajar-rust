Penyelenggaraan buku (maintainer tools)
=======================================

Semua skrip dijalankan dari akar repo. Tiada fail .md di sini kerana mdBook
(src = ".") menerbitkan fail bukan-.md sahaja dari folder ini.

  mdbook build -d <folder DI LUAR repo>      cth. mdbook build -d ../belajar-rust-book
      JANGAN bina ke book/ di dalam repo. Kerana src = ".", mdBook menyalin SEMUA fail
      bukan-.md, termasuk .git/ dan .github/, ke folder output. Salinan .git itu menjadi
      repo bersarang yang dikesan oleh VS Code; commit di situ memadam semua .md sumber
      (berlaku 2026-12-19). Kalau terpaksa bina ke book/, padam book/.git dan
      book/.github selepas itu. Semak pautan: python tools/check_links.py . <folder output>

  python tools/chapter_meta.py
      Jana semula kad maklumat di atas setiap bab (blok <!-- meta:start --> ...
      <!-- meta:end -->). Edit data D dalam skrip ini, bukan blok dalam bab.

  python tools/gen_index_pages.py
      Jana semula topic-index.md dan projects.md. Gagal jika heading yang
      dirujuk sudah ditukar nama: betulkan data, kemudian jalankan semula.

  mdbook build -d <scratch>/book
  python tools/check_links.py . <scratch>/book
      Semak semua pautan dalaman dan anchor (#seksyen), dan pastikan setiap
      bab tersenarai dalam SUMMARY.md.

  python tools/check_examples.py --work <scratch> [--fragments a.md b.md]
      Compile-check blok kod: ```rust yang ada fn main mesti compile,
      ```rust,compile_fail mesti GAGAL (dan dengan kod ralat yang disebut,
      contoh ```rust,compile_fail,E0382). <scratch> mesti di luar repo.
      Versi crate: tools/harness-Cargo.toml (edition 2024).

Konvensyen blok kod:
  ```rust                 lengkap dengan fn main -> mesti compile
  ```rust,compile_fail    demo ralat yang disengajakan
  ```rust,should_panic    mesti compile; panic disahkan dengan tangan (checker hanya compile)
                          Nota: checker guna `cargo check`, jadi ralat yang hanya muncul semasa
                          `cargo build` (cth. lint unconditional_panic) tidak boleh compile_fail.
  ```rust,ignore          serpihan / projek berbilang fail / perbandingan
  ```text                 bukan kod Rust (senarai jenis, output, rajah)
