# Riset sumber untuk dataset iklan judi

Dicek pada 11 Desember 2026. Lisensi dibaca dari berkas LICENSE atau halaman resmi pada versi saat itu.
Isi, lisensi dan status sumber bisa berubah; cek lagi sebelum memperbarui `dataset/sources.json`.

Ringkasan: daftar filter dan DNS blocklist hanya memberi **kandidat** hostname. Tidak ada satu pun
yang memuat materi iklan berlabel. Label `gambling_ad` tetap harus datang dari tinjauan isi materi.

## Daftar filter dan label kandidat

| Sumber | Isi | Kategori judi? | Lisensi | Dipakai di repo |
|---|---|---|---|---|
| EasyList (`easylist/easylist`) | Aturan Adblock Plus: server iklan, elemen kosmetik, aturan per situs | Tidak ada kategori judi; aturan umum semua topik | GPL-3.0-or-later **atau** CC BY-SA 3.0+ (dual, menurut easylist.to/pages/licence.html) | `easylist_adservers.txt` sebagai kandidat server iklan (48.397 host), commit `41a00793` |
| AdGuard Filters (`AdguardTeam/AdguardFilters`) | Aturan iklan, pelacak, gangguan, per bahasa | Tidak ada daftar khusus judi | GPL-3.0 | Belum; parser sudah mendukung sintaks `||host^` bila nanti dipakai |
| uBlock Origin uAssets (`uBlockOrigin/uAssets`) | Aturan filter dan resource uBO | Tidak ada daftar khusus judi | GPL-3.0 | Belum |
| HaGeZi DNS Blocklists (`hagezi/dns-blocklists`) | DNS blocklist berkategori | **Ya**: Gambling full (704.242 domain), medium (111.645), mini (73.493) | GPL-3.0; README mengingatkan data upstream punya ketentuan sendiri | `gambling-onlydomains.txt` dan `gambling.mini-onlydomains.txt`, commit `f926561c` |
| The Block List Project | Daftar domain berkategori | **Ya**: `gambling.txt` (278.856 domain unik di versi domain-only) | Unlicense (domain publik) | `alt-version/gambling-nl.txt`, commit `ee3bdbad` |
| ABPindo (`ABPindo/indonesianadblockrules`) | Filter tambahan EasyList untuk iklan berbahasa Indonesia dan Malaysia | **Sebagian**: `src/adult/` mencampur judi dan dewasa, tidak dipisah di upstream | GPL-3.0-or-later **atau** CC BY-SA 3.0+ (dual, menurut berkas LICENSE; atribusi "The ABPindo authors" bila diperlukan) | `src/adult/adult_thirdparty.txt` (291 host), `src/advert/adservers.txt` (103) dan `src/advert/thirdparty.txt` (30), commit `c1efc29c` |

Catatan: repositori The Block List Project sekarang ada di `blocklistproject/Lists`; nama lama di panduan
(`The-Block-List-Project/Lists`) tidak lagi bisa dibaca langsung.

Hasil impor kandidat (11 Des 2026, semua lolos validator, semua `label=null`, `gambling_ad=null`):

- HaGeZi full dan Block List Project berbagi 246.620 domain; 457.622 hanya ada di HaGeZi, 32.236 hanya di BLP.
- Pada commit yang sama, HaGeZi mini hampir seluruhnya subset dari full (hanya 1 domain yang tidak ada di full), jadi kandidat full sudah mencakup mini.
- 56 domain muncul di daftar judi **dan** di EasyList adservers. Ini kandidat terbaik untuk ditinjau sebagai server iklan judi, tetap bukan label.
- Domain `.id`: 471 di HaGeZi full, 326 di BLP. TLD terbanyak di HaGeZi: `.com`, `.top`, `.casino`, `.net`, `.buzz`, `.xyz`.

### Khusus Indonesia (11 Des 2026)

- Belum ada dataset publik berlabel untuk iklan judi Indonesia. Paper yang ada (Sentana dkk. 2025,
  Muzakir dkk. 2025) tidak merilis datanya. Isi folder ini tetap kandidat dan fixture sintetis.
- ABPindo `adult_thirdparty.txt`: 291 host, 167 di antaranya juga ada di daftar judi HaGeZi atau BLP,
  184 namanya memuat kata seperti togel, poker, slot, bet, qq atau judi, dan 30 dari 184 itu tidak ada di
  daftar judi mana pun. Sisanya kemungkinan host iklan dewasa atau popunder. Karena upstream mencampur judi
  dan dewasa, semua host ini hanya kandidat dan tidak boleh dianggap label judi.
- ABPindo `adservers.txt` dan `thirdparty.txt`: 133 host server iklan Indonesia, hanya 1 yang ada di daftar
  judi dan 2 di EasyList adservers. Berguna sebagai kandidat iklan umum Indonesia.
- Aturan kosmetik ABPindo (mis. `##.togel`, `##[href$="/LinkGacor"]`) tidak diimpor karena bukan host. Isinya
  bisa jadi petunjuk kata kunci untuk peninjau, bukan label.
- Subset `.id` (opsi `--tld id`): 553 host unik dari HaGeZi full, BLP dan ABPindo. Rinciannya 511 langsung
  di bawah `.id`, 20 `.my.id`, 13 `.co.id`, 3 `.web.id`, 3 `.or.id`, 2 `.biz.id` dan 1 `.ac.id`.
- Host `.ac.id`, `.or.id` dan sebagian `.co.id` di daftar judi kemungkinan situs sah yang disusupi halaman
  judi. Memblokir seluruh host seperti ini bisa memblokir situs kampus atau organisasi, jadi perlakukan
  sebagai kandidat yang perlu ditinjau per halaman, bukan per domain.
- Banyak situs judi Indonesia memakai `.com`, `.xyz`, `.top` dan TLD murah lain, jadi subset `.id` hanya
  sebagian kecil dari kandidat yang relevan untuk Indonesia.

## Dataset dan pengumpulan web

| Sumber | Temuan | Lisensi / ketentuan | Catatan pakai |
|---|---|---|---|
| Common Crawl | Arsip crawl web (WARC/WAT/WET) | Terms of Use (7 Mar 2024): konten tetap milik pemiliknya, pengguna wajib menghormati hak cipta pihak ketiga, dilarang mengumpulkan data pribadi, pengguna menanggung klaim terkait pemakaian untuk AI/ML | Cocok untuk negatif berupa teks berita/edukasi bila lisensi tiap situs jelas; jangan simpan aset iklan dari arsip tanpa izin |
| Common Crawl Index | Pencarian URL di indeks crawl | Sama dengan di atas | Hanya untuk mencari, bukan mengambil iklan dari situs judi |
| Tranco | Ranking domain populer, ID list permanen bisa disitasi | Situsnya tidak menyebut lisensi untuk list Tranco sendiri; sumber upstream berbeda-beda (Majestic CC BY 3.0, CrUX CC BY-SA 4.0, Cloudflare Radar CC BY-NC 4.0) | Untuk sampling domain umum sebagai negatif; ranking bukan label konten |
| OpenWPM | Platform crawl pengukuran privasi | GPL-3.0 | Hanya untuk crawl terkontrol di VM sekali pakai, situs yang diizinkan |
| Playwright | Otomasi browser | Apache-2.0 | Untuk menjalankan fixture lokal |
| WARC spec / pywb | Format arsip dan pemutar arsip | pywb GPL-3.0 | Untuk menyimpan respons secara terstruktur bila crawl terkontrol dilakukan |
| Label Studio | Alat anotasi | Apache-2.0 | Ekspor anotasi bisa diubah ke rekaman dengan `agreement.apply_annotations` |
| Tesseract OCR | OCR | Apache-2.0 | Hasil OCR = `label_evidence: ocr`, bukan label |
| PaddleOCR | OCR | Apache-2.0 | Sama |

## Nama yang belum terverifikasi di draf awal

- **BetXplain Dataset: ada.** Paper "BetXplain: An Explanation-Annotated Dataset for Detecting Manipulative
  Betting Advertisements on Social Media" (Sathvik dkk., arXiv 2606.27274). Teks iklan taruhan dari
  Instagram dan Reddit, 3.779 iklan setelah deduplikasi, label manipulative / deceptive / responsible plus
  penjelasan tertulis. Datanya disebut "akan dirilis setelah diterima"; tautan dataset belum ada, dan lisensi
  CC BY-NC-ND di repositori universitas berlaku untuk paper, belum tentu untuk data. Semua sampelnya iklan judi,
  jadi berguna untuk sub-klasifikasi teks, bukan untuk negatif.
- **"Multimodal Detection of Covert Online Gambling Advertisements": judul persis tidak ditemukan.** Yang paling
  dekat: "Dataset Construction for Multimodal Detection of Online Gambling Advertisements" (Sentana dkk.,
  iCAST-ES 2025, DOI 10.2991/978-94-6463-926-1_6). 600 sampel gambar+teks dari halaman web Indonesia yang
  disusupi iklan judi (300 positif, 300 negatif). Tidak disebut ada rilis dataset; CC BY-NC 4.0 hanya untuk artikelnya.
- **"DW Data Betting Ads CV": tidak ditemukan.** Yang paling dekat: proyek Roboflow Universe "Ad classification -
  bet, not bet" (3.326 gambar, kelas bet / not-bet / false-positive / unsure, CC BY 4.0). Unduhan perlu akun
  Roboflow, jadi belum diambil. Isi gambar perlu dicek manual sebelum dipakai.

Riset lain yang relevan untuk Indonesia:

- Muzakir, Ependi dan Suyanto, "A Deep Learning and AutoML-Based Multimodal Text Extraction Framework for
  Detecting Online Gambling Advertisements in Indonesian Social Media", IJSSE vol. 15 no. 9 (2025):
  15.286 entri teks+OCR+ASR dari media sosial, positif 55,6%. Dataset tidak dinyatakan publik.
- Zagi, Digdo dan Shalannanda, "Just Dork and Crawl: Measuring Illegal Online Gambling Defacement in
  Indonesian Websites" (arXiv 2508.19368): 346 halaman terverifikasi disusupi. Kata "gacor", "maxwin" dan
  "togel" tanpa false positive teramati; "bet" banyak false positive karena cocok dengan "between".
  Promosi sering disembunyikan dengan `display:none` (51,7%) atau posisi di luar layar (22,8%). Kode dan
  data dijanjikan dirilis setelah diterima.

Pelajaran yang diterapkan di repo: baseline kata kunci memakai batas kata (bukan substring) dan butuh
ajakan promosi; fitur DOM tersembunyi layak jadi sinyal di model DOM berikutnya.
