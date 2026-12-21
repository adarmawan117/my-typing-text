# My Typing Text

Aplikasi Windows yang mengganti **Ctrl+V** dengan pengetikan bertahap di posisi kursor. Klik **Start** untuk mengaktifkannya. Saat aplikasi baru dibuka, paste biasa tetap berfungsi.

## Cara menggunakan

1. Buka aplikasi dan klik **Start**. Pastikan panel menampilkan **Listening...**.
2. Salin teks, buka editor multibaris seperti Notepad, lalu tempatkan kursor di posisi tujuan.
3. Tekan dan lepaskan **Ctrl+V**. Panel menampilkan **Typing...** dan jumlah karakter yang sudah dikirim. Jangan berpindah jendela selama proses berlangsung.
4. Setelah kembali ke **Listening...**, Anda bisa mengetikkan teks berikutnya tanpa menekan Start lagi.

| Kontrol | Efek |
| --- | --- |
| Tahan Esc sampai proses batal | Hentikan teks saat ini, tetap dengarkan Ctrl+V |
| STOP | Batalkan pengetikan dan kembalikan Ctrl+V ke aplikasi tujuan |
| Minimize | Sembunyikan panel tanpa menonaktifkan pintasan |
| × | Tutup aplikasi |

**Privasi dan batasan:** saat aktif, pintasan berlaku di seluruh desktop. Aplikasi membaca teks polos saat pintasan diterima, bukan riwayat clipboard. Teks tidak disimpan ke berkas oleh aplikasi. Hindari kata sandi, terminal, dan formulir yang dapat terkirim saat Shift+Enter ditekan. Untuk menempel gambar, berkas, atau teks berformat, gunakan STOP dahulu.

## Menjalankan dari kode sumber

Gunakan Windows x64 dan Python 3.13. Unduh dan ekstrak ZIP dari menu **Code** di GitHub atau gunakan Git. Jalankan perintah berikut dari root proyek di PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.main
```

Untuk membuka aplikasi tanpa konsol, jalankan `.\.venv\Scripts\pythonw.exe -m src.main`. Jika sudah memiliki EXE portabel, cukup jalankan EXE tanpa menginstal Python.

## Pemecahan masalah

| Gejala | Tindakan |
| --- | --- |
| Ctrl+V tidak tersedia | Tutup instance lain atau aplikasi yang memakai pintasan sama, lalu klik Start lagi. |
| Tidak ada teks yang diketik | Pastikan clipboard berisi teks, fokus berada di editor lain, dan tombol Ctrl serta V sudah dilepas. |
| Windows menolak input | Uji di Notepad biasa. Windows dapat membatasi input ke aplikasi dengan hak akses lebih tinggi. |
| Baris baru atau indentasi berubah | Editor tujuan mengatur perilaku tombol. Coba editor teks polos tanpa auto-indent. |
| STOP gagal melepas pintasan | Klik STOP lagi atau tutup aplikasi sebelum memakai paste biasa. |

## Struktur proyek

- [Panel dan pengatur waktu](src/main.py) — antarmuka PyQt5, pintasan, status, dan penjadwalan karakter.
- [Input Windows](src/win_input.py) — deteksi fokus serta pengiriman tombol dan Unicode melalui Win32.
- [Tes](tests/) — unit test dan pemeriksaan desktop terpisah.
- [Skrip build](build_exe.cmd) — pembuatan EXE portabel secara manual. Hasil build dan lingkungan virtual tidak disertakan dalam repositori.

## Referensi penelitian

Model ritme pengetikan menggunakan dua referensi penelitian:

1. [Observations on Typing from 136 Million Keystrokes](https://doi.org/10.1145/3173574.3174220) — Dhakal et al. (2018). Penelitian ini mengamati kecepatan dan pola pengetikan sekitar 168.000 partisipan.
2. [Keystroke Analysis: Reflections on Procedures and Measures](https://doi.org/10.1177/0741088312451108) — Baaijen et al. (2012). Penelitian ini membahas distribusi waktu antarketukan dan jeda selama proses mengetik.

## Catatan pemeliharaan untuk AI

- `src/main.py`: Panel PyQt5, idle → Start/RegisterHotKey → Listening → WM_HOTKEY/begin → tick → finish → Listening. stop/close melepas registrasi. Jangan tambahkan loop blocking atau log clipboard. Tombol pintas kedua diabaikan selama proses.
- `src/win_input.py`: ctypes Win32, identitas HWND foreground + kontrol fokus, SendInput Unicode UTF-16. CRLF/CR dinormalisasi menjadi LF. Setiap baris baru dikirim sebagai **Shift+Enter**. Setiap Tab diganti **empat spasi** sebelum pengetikan, tanpa mengubah clipboard. Perilaku Shift+Enter dan auto-indent bergantung pada aplikasi tujuan. Tidak ada penyimpanan teks ke disk oleh aplikasi.
- [Ritme pengetikan](src/rhythm.py): setiap Ctrl+V memulai tempo baru. Interval dasar 185 ms mengikuti variasi lognormal dengan tempo yang berubah bertahap. Batas total 65–850 ms per interval. Jeda ekstra berlaku di awal kata, setelah tanda baca sebelum spasi, dan setelah Shift+Enter. Angka ini pilihan desain, bukan hasil pengukuran pengguna.
- QTimer single-shot menunggu modifier dilepas. Esc atau klik harus terdeteksi pada tick; tahan Esc sampai batal. Perpindahan dalam kontrol native yang sama (misalnya dua bidang web) belum tentu terdeteksi. Pemeriksaan fokus dan pengiriman tidak atomik.
- Uji otomatis: `.\.venv\Scripts\python.exe -m unittest discover -v`. Uji manual di Notepad: cek Ctrl+V biasa sebelum Start, teks multiline dan emoji saat aktif, tahan Ctrl, ganti jendela saat mengetik, STOP di tengah, lalu pastikan paste normal setelah STOP dan ×. Uji konflik dengan menjalankan dua instance.

## Standar regresi

Sebelum dan sesudah perubahan, jalankan `.\.venv\Scripts\python.exe -m unittest discover -v` dari root (Windows, Python 3.11+). Semua kasus wajib lulus. Kasus negatif memeriksa respons yang benar terhadap kegagalan, bukan tes yang sengaja dibiarkan merah.

- `tests/test_panel.py`: simulasi WM_HOTKEY, clipboard, fokus, tombol, pembatalan, konflik, kegagalan input, dan jeda tanpa sleep.
- `tests/test_win_input.py`: periksa pasangan event UTF-16, status tombol dan hasil pengiriman parsial. API desktop dimock; tetap lakukan uji manual di atas untuk integrasi nyata.
- Untuk setiap bug, tambahkan kasus yang mereproduksinya sebelum memperbaiki kode. Sesuaikan tes jeda jika spesifikasi kecepatan berubah.

## EXE portabel Windows x64

Jalankan `.\build_exe.cmd` dari root dengan Python 3.13 x64. Skrip menyiapkan .venv, memasang requirements-build.txt, menjalankan tes, dan membuat `dist\My Typing Text.exe` dengan PyInstaller --onefile tanpa konsol. Salin hanya EXE tersebut. Tidak perlu instalasi Python atau Inno Setup di komputer tujuan.

Ikon `src/assets/icon.ico` disematkan sebagai ikon Windows dan disertakan di `assets/` relatif terhadap entry point PyInstaller. Saat dijalankan, EXE mengekstrak dependensi ke folder sementara.

## Verifikasi intersepsi Ctrl+V

Saat Start aktif, Windows mengalihkan Ctrl+V ke panel melalui RegisterHotKey sehingga aplikasi tujuan tidak menerima paste bawaan. Panel membaca teks sekali dan mengirim karakter bertahap. STOP melepas registrasi. Ini tidak mengubah paste dari menu konteks atau Shift+Insert.

Uji khusus desktop Windows: `.\.venv\Scripts\python.exe -m tests.check_paste -v`. Tutup instance aplikasi lain dahulu. Jangan pindahkan fokus selama tes. Tes mengirim Ctrl+V melalui SendInput ke editor uji, menyimulasikan isi clipboard, memeriksa perubahan bertahap tanpa paste ganda, lalu memeriksa penerimaan Ctrl+V setelah STOP.
