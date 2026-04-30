# 🔍 Sistem Deteksi Markup Pengadaan Barang/Jasa Pemerintah

> **AI Impact Challenge 2026** — Microsoft Elevate Training Center × Dicoding

Sistem berbasis AI untuk mendeteksi indikasi markup harga pada pengadaan barang/jasa pemerintah (APBN/APBD) dengan membandingkan harga pengadaan terhadap harga pasar marketplace.

---

## 📌 Konsep

Pengadaan barang/jasa pemerintah seringkali rentan terhadap markup harga yang tidak wajar. Sistem ini membantu transparansi dengan alur:

1. **Upload** dokumen pengadaan (nota/invoice/bon)
2. **Ekstrak** informasi barang secara otomatis (OCR)
3. **Bandingkan** harga dengan marketplace (Tokopedia)
4. **Analisis** apakah terindikasi markup menggunakan AI/LLM
5. **Visualisasikan** hasil dalam dashboard interaktif

![Alur Sistem](https://img.shields.io/badge/Flow-Upload→Extract→Compare→Analyze→Visualize-blue?style=for-the-badge)

## 🏗️ Arsitektur

```
User Upload Nota
       ↓
┌─────────────────┐
│  OCR Extraction  │ ← Azure Document Intelligence (planned)
│  (Pytesseract)   │
└───────┬─────────┘
        ↓
┌─────────────────┐
│  Marketplace     │ ← Tokopedia Reference DB
│  Price Lookup    │   (Production: live API/scraping)
└───────┬─────────┘
        ↓
┌─────────────────┐
│  Markup Analysis │ ← Rule-based + LLM (Azure OpenAI)
│  & Risk Flagging │
└───────┬─────────┘
        ↓
┌─────────────────┐
│  Interactive     │ ← Streamlit + Plotly
│  Dashboard       │
└─────────────────┘
```

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/YOUR_USERNAME/datathon-procurement.git
cd datathon-procurement
pip install -r requirements.txt
```

### 2. Jalankan Dashboard

```bash
streamlit run dashboard.py
```

### 3. Gunakan

- Pilih metode input (Upload Gambar / Input Manual / Contoh Demo)
- Klik **"Cari Harga di Marketplace & Analisis Markup"**
- Lihat hasil analisis per item, visualisasi, dan rekomendasi

## 📁 Struktur Folder

```
datathon-procurement/
├── dashboard.py            # Dashboard utama (Streamlit)
├── run_pipeline.py         # Pipeline batch processing
├── requirements.txt        # Dependencies Python
├── .gitignore
├── core/                   # Core modules
│   ├── extractor.py        # Ekstraksi item dari dokumen (OCR/manual)
│   ├── marketplace.py      # Lookup harga marketplace
│   └── analyzer.py         # Analisis markup (LLM + rule-based)
├── utils/                  # Utility modules
│   ├── document_parser.py  # OCR parser (Pytesseract)
│   ├── tokopedia_scraper.py# Web scraper Tokopedia
│   ├── price_matcher.py    # Fuzzy matching
│   └── anomaly_detector.py # Deteksi anomali statistik
├── azure/                  # Azure integration
│   └── azure_integration.py
├── notebooks/              # Jupyter notebooks (EDA & analysis)
│   ├── 01_Document_Parsing.ipynb
│   ├── 02_Tokopedia_Scraping.ipynb
│   └── 03_Price_Analysis.ipynb
├── data/
│   ├── raw/                # Dokumen mentah
│   ├── processed/          # Data hasil processing
│   └── marketplace_prices/ # Data harga marketplace
└── models/                 # Saved models (future)
```

## 🛠️ Tech Stack

| Komponen | Teknologi |
|----------|-----------|
| Frontend/Dashboard | Streamlit + Plotly |
| OCR | Pytesseract (prototype), Azure Document Intelligence (planned) |
| Marketplace Data | Tokopedia Reference DB (prototype), Live Scraping (planned) |
| Analisis Markup | Rule-based + Z-score (prototype), Azure OpenAI LLM (planned) |
| Fuzzy Matching | fuzzywuzzy + python-Levenshtein |
| Data Processing | Pandas, NumPy, SciPy |

## 📊 Fitur Dashboard

- **3 metode input**: Upload gambar (OCR), input manual, contoh demo
- **Tabel editable**: User bisa koreksi hasil ekstraksi sebelum analisis
- **Perbandingan harga**: Side-by-side pengadaan vs pasar per item
- **Risk flagging**: 🔴 HIGH (>50%) / 🟡 MEDIUM (30-50%) / 🟢 LOW (<30%)
- **Penjelasan per item**: Analisis natural language untuk setiap item
- **Visualisasi**: Bar chart, pie chart, scatter plot
- **Export CSV**: Download hasil analisis

## 🗺️ Roadmap

- [x] Pipeline end-to-end (OCR → Compare → Analyze)
- [x] Interactive dashboard (Streamlit)
- [x] Rule-based markup detection
- [ ] Azure Document Intelligence untuk OCR
- [ ] Azure OpenAI untuk analisis LLM
- [ ] Live Tokopedia API/scraping
- [ ] Multi-marketplace support (Bukalapak, Shopee)
- [ ] Database historis harga
- [ ] PDF report generation

## 📜 Lisensi

MIT License — Lihat [LICENSE](LICENSE)

## 👥 Tim

- [Nama kamu / Tim kamu]

---

<p align="center">
  <em>Dibuat untuk AI Impact Challenge 2026 — Microsoft Elevate Training Center × Dicoding</em>
</p>
