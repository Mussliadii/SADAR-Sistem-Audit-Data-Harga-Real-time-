"""
Procurement Markup Detection Dashboard
Upload-first flow: User uploads nota → extract → compare → analyze
Run: streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.extractor import extract_items_from_text, extract_items_manual
from core.marketplace import lookup_items
from core.analyzer import analyze_items_rule_based, analyze_with_llm, generate_summary

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="Deteksi Markup Pengadaan",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.hero {
    background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
    padding: 2.5rem;
    border-radius: 16px;
    margin-bottom: 2rem;
    text-align: center;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}
.hero h1 {
    font-size: 2.2rem;
    font-weight: 800;
    background: linear-gradient(90deg, #f8cdda, #a8edea);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
}
.hero p { color: #b8b8d0; margin: 0.5rem 0 0 0; }

.step-header {
    background: linear-gradient(135deg, #1a1a2e, #16213e);
    padding: 1rem 1.5rem;
    border-radius: 12px;
    margin: 1.5rem 0 1rem 0;
    border-left: 4px solid #7c4dff;
}
.step-header h3 { margin: 0; color: #e0e0e0; }
.step-header p { margin: 0.3rem 0 0 0; color: #888; font-size: 0.9rem; }

.result-card {
    border-radius: 12px;
    padding: 1.2rem;
    margin-bottom: 0.8rem;
    border-left: 5px solid;
}
.result-card.high {
    background: linear-gradient(135deg, #2d1117, #1a1a2e);
    border-left-color: #ff4757;
}
.result-card.medium {
    background: linear-gradient(135deg, #2d2517, #1a1a2e);
    border-left-color: #ffa502;
}
.result-card.low {
    background: linear-gradient(135deg, #112d17, #1a1a2e);
    border-left-color: #2ed573;
}

.metric-box {
    background: linear-gradient(135deg, #1a1a2e, #16213e);
    padding: 1.2rem;
    border-radius: 14px;
    text-align: center;
    border: 1px solid rgba(255,255,255,0.05);
}
.metric-box .val { font-size: 1.8rem; font-weight: 800; }
.metric-box .lbl { color: #888; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 1px; }
</style>
""", unsafe_allow_html=True)


# ============================================================
# HEADER
# ============================================================
st.markdown("""
<div class="hero">
    <h1>🔍 Sistem Deteksi Markup Pengadaan</h1>
    <p>Upload nota pengadaan → Ekstrak item → Bandingkan harga pasar → Analisis markup</p>
</div>
""", unsafe_allow_html=True)


# ============================================================
# STEP 1: INPUT DOCUMENT
# ============================================================
st.markdown("""
<div class="step-header">
    <h3>📤 Step 1: Upload Dokumen Pengadaan</h3>
    <p>Upload nota, invoice, atau bon belanja pengadaan barang</p>
</div>
""", unsafe_allow_html=True)

input_method = st.radio(
    "Metode input:",
    ["📷 Upload Gambar (OCR)", "📝 Input Manual", "📄 Contoh Demo"],
    horizontal=True,
    label_visibility="collapsed"
)

extracted_items = []

if input_method == "📷 Upload Gambar (OCR)":
    uploaded = st.file_uploader(
        "Upload nota/invoice (PNG, JPG)",
        type=['png', 'jpg', 'jpeg'],
        accept_multiple_files=True
    )
    
    if uploaded:
        cols = st.columns(min(len(uploaded), 3))
        for i, f in enumerate(uploaded):
            with cols[i % 3]:
                st.image(f, caption=f.name, use_column_width=True)
        
        try:
            import pytesseract
            from PIL import Image
            import io
            
            all_text = ""
            for f in uploaded:
                img = Image.open(io.BytesIO(f.read()))
                text = pytesseract.image_to_string(img, lang='ind+eng')
                all_text += text + "\n"
                f.seek(0)
            
            if all_text.strip():
                with st.expander("📄 Hasil OCR (raw text)", expanded=False):
                    st.code(all_text)
                extracted_items = extract_items_from_text(all_text)
            
            if not extracted_items:
                st.warning("OCR tidak menemukan item. Silakan gunakan input manual atau periksa kualitas gambar.")
                
        except ImportError:
            st.warning("⚠️ Tesseract OCR belum terinstall. Gunakan input manual atau contoh demo.")
        except Exception as e:
            st.error(f"Error OCR: {e}")

elif input_method == "📝 Input Manual":
    st.markdown("Masukkan data item pengadaan (satu baris per item):")
    st.caption("Format: `nama_barang, harga_satuan, jumlah`")
    
    manual_text = st.text_area(
        "Data item:",
        placeholder="Contoh:\nBuku Pelajaran Matematika, 85000, 100\nWebcam USB HD 1080p, 1950000, 5\nPrinter Canon Pixma G3010, 3500000, 2",
        height=200,
        label_visibility="collapsed"
    )
    
    if manual_text.strip():
        extracted_items = extract_items_manual(manual_text)

elif input_method == "📄 Contoh Demo":
    st.info("🎯 Menggunakan data contoh dari dokumen SIPLah Kemdikbud untuk demo")
    
    extracted_items = [
        {'item_name': 'Buku Pelajaran Matematika', 'unit_price': 100000, 'qty': 10, 'total': 1000000},
        {'item_name': 'Alat Peraga IPA', 'unit_price': 9000000, 'qty': 1, 'total': 9000000},
        {'item_name': 'Webcam USB HD 1080p', 'unit_price': 1950000, 'qty': 1, 'total': 1950000},
        {'item_name': 'Printer Canon Pixma G3010', 'unit_price': 3500000, 'qty': 2, 'total': 7000000},
        {'item_name': 'Kertas HVS A4 75gsm', 'unit_price': 65000, 'qty': 50, 'total': 3250000},
        {'item_name': 'Monitor LED 24 inch', 'unit_price': 2800000, 'qty': 3, 'total': 8400000},
        {'item_name': 'Keyboard Logitech K120', 'unit_price': 250000, 'qty': 10, 'total': 2500000},
        {'item_name': 'Meja Siswa Kayu Jati', 'unit_price': 850000, 'qty': 30, 'total': 25500000},
        {'item_name': 'Kursi Siswa Kayu', 'unit_price': 450000, 'qty': 30, 'total': 13500000},
        {'item_name': 'Toner Printer Kompatibel', 'unit_price': 450000, 'qty': 10, 'total': 4500000},
    ]


# ============================================================
# STEP 2: SHOW EXTRACTED ITEMS + MARKETPLACE LOOKUP
# ============================================================
if extracted_items:
    st.markdown("""
    <div class="step-header">
        <h3>📋 Step 2: Item Terdeteksi & Harga Pasar</h3>
        <p>Item yang diekstrak dari dokumen dan perbandingan harga marketplace</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.success(f"✅ Ditemukan **{len(extracted_items)} item** dari dokumen pengadaan")
    
    # Allow editing
    edit_df = pd.DataFrame(extracted_items)
    edited = st.data_editor(
        edit_df,
        column_config={
            "item_name": st.column_config.TextColumn("Nama Barang", width="large"),
            "unit_price": st.column_config.NumberColumn("Harga Satuan (Rp)", format="Rp %d"),
            "qty": st.column_config.NumberColumn("Qty", width="small"),
            "total": st.column_config.NumberColumn("Total (Rp)", format="Rp %d"),
        },
        num_rows="dynamic",
        use_container_width=True,
    )
    
    # Convert back to list of dicts
    items_to_analyze = edited.to_dict('records')
    
    # Marketplace lookup
    st.markdown("---")
    
    if st.button("🔍 Cari Harga di Marketplace & Analisis Markup", type="primary", use_container_width=True):
        
        with st.spinner("🛒 Mencari harga di Tokopedia..."):
            import time
            time.sleep(1)  # Simulate search delay
            comparison = lookup_items(items_to_analyze)
        
        with st.spinner("🤖 Menganalisis indikasi markup..."):
            time.sleep(0.5)
            analyzed = analyze_items_rule_based(comparison)
            summary = generate_summary(analyzed)
        
        # Store in session state
        st.session_state['analyzed'] = analyzed
        st.session_state['summary'] = summary
    
    
    # ============================================================
    # STEP 3: RESULTS
    # ============================================================
    if 'analyzed' in st.session_state:
        analyzed = st.session_state['analyzed']
        summary = st.session_state['summary']
        
        st.markdown("""
        <div class="step-header">
            <h3>📊 Step 3: Hasil Analisis Markup</h3>
            <p>Perbandingan harga pengadaan vs harga pasar dan indikasi markup</p>
        </div>
        """, unsafe_allow_html=True)
        
        # KPI Metrics
        matched = [i for i in analyzed if i.get('market_found')]
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            st.metric("Total Item", summary['matched'])
        with c2:
            st.metric("🔴 High Risk", summary.get('high_risk', 0))
        with c3:
            st.metric("🟡 Medium", summary.get('medium_risk', 0))
        with c4:
            st.metric("🟢 Wajar", summary.get('low_risk', 0))
        with c5:
            savings = summary.get('total_savings', 0)
            st.metric("💰 Potensi Hemat", f"Rp {savings/1_000_000:.1f} Jt")
        
        st.markdown("")
        
        # Tabs for different views
        tab1, tab2, tab3 = st.tabs(["📋 Detail per Item", "📊 Visualisasi", "📝 Ringkasan"])
        
        # --- TAB 1: Detail ---
        with tab1:
            for item in sorted(analyzed, key=lambda x: x.get('markup_pct', 0), reverse=True):
                if not item.get('market_found'):
                    continue
                
                risk = item.get('risk_level', 'LOW').lower()
                markup = item.get('markup_pct', 0)
                
                risk_emoji = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}.get(risk, '⚪')
                
                st.markdown(f"""
                <div class="result-card {risk}">
                    <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                        <div>
                            <strong style="font-size:1.1rem;">{item['item_name']}</strong>
                            <div style="margin-top:0.5rem; display:flex; gap:2rem; flex-wrap:wrap;">
                                <span>Pengadaan: <strong>Rp {item['unit_price']:,.0f}</strong></span>
                                <span>Pasar: <strong style="color:#2ed573;">Rp {item['avg_price']:,.0f}</strong></span>
                                <span>Qty: {item['qty']}</span>
                                <span>Selisih/unit: <strong>Rp {item['selisih']:,.0f}</strong></span>
                            </div>
                        </div>
                        <div style="text-align:right; min-width:120px;">
                            <span style="font-size:1.5rem; font-weight:800;">{risk_emoji} {'+' if markup > 0 else ''}{markup:.0f}%</span><br/>
                            <span style="font-size:0.85rem;">{item['risk_level']}</span>
                        </div>
                    </div>
                    <div style="margin-top:0.7rem; padding:0.7rem; background:rgba(0,0,0,0.2); border-radius:8px; font-size:0.9rem; color:#ccc;">
                        💬 {item.get('explanation', '')}
                    </div>
                </div>
                """, unsafe_allow_html=True)
        
        # --- TAB 2: Visualization ---
        with tab2:
            chart_items = [i for i in analyzed if i.get('market_found')]
            if chart_items:
                df_chart = pd.DataFrame(chart_items)
                
                col_a, col_b = st.columns(2)
                
                with col_a:
                    st.markdown("**Perbandingan Harga per Item**")
                    fig = go.Figure()
                    df_sorted = df_chart.sort_values('markup_pct', ascending=True)
                    
                    fig.add_trace(go.Bar(
                        name='Harga Pasar',
                        y=df_sorted['item_name'],
                        x=df_sorted['avg_price'],
                        orientation='h',
                        marker_color='#2ed573',
                    ))
                    fig.add_trace(go.Bar(
                        name='Harga Pengadaan',
                        y=df_sorted['item_name'],
                        x=df_sorted['unit_price'],
                        orientation='h',
                        marker_color=df_sorted['risk_level'].map(
                            {'HIGH': '#ff4757', 'MEDIUM': '#ffa502', 'LOW': '#70a1ff'}
                        ),
                    ))
                    fig.update_layout(
                        barmode='group',
                        height=max(350, len(chart_items) * 50),
                        template='plotly_dark',
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        legend=dict(orientation="h", y=1.05),
                        margin=dict(l=10, r=10, t=30, b=10),
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                with col_b:
                    st.markdown("**Distribusi Risiko**")
                    risk_counts = df_chart['risk_level'].value_counts()
                    color_map = {'HIGH': '#ff4757', 'MEDIUM': '#ffa502', 'LOW': '#2ed573'}
                    
                    fig_pie = go.Figure(data=[go.Pie(
                        labels=risk_counts.index,
                        values=risk_counts.values,
                        hole=0.6,
                        marker_colors=[color_map.get(r, '#666') for r in risk_counts.index],
                    )])
                    fig_pie.update_layout(
                        template='plotly_dark',
                        paper_bgcolor='rgba(0,0,0,0)',
                        height=350,
                        margin=dict(l=10, r=10, t=10, b=10),
                    )
                    st.plotly_chart(fig_pie, use_container_width=True)
                    
                    st.markdown("**Scatter: Pengadaan vs Pasar**")
                    fig_sc = px.scatter(
                        df_chart, x='avg_price', y='unit_price',
                        color='risk_level',
                        color_discrete_map=color_map,
                        hover_data=['item_name', 'markup_pct'],
                        size=[max(10, abs(m)) for m in df_chart['markup_pct']],
                    )
                    max_v = max(df_chart['unit_price'].max(), df_chart['avg_price'].max())
                    fig_sc.add_trace(go.Scatter(x=[0, max_v], y=[0, max_v], mode='lines',
                        line=dict(dash='dash', color='white', width=1), name='Harga Sama'))
                    fig_sc.update_layout(
                        template='plotly_dark',
                        paper_bgcolor='rgba(0,0,0,0)',
                        height=350,
                        xaxis_title="Harga Pasar (Rp)",
                        yaxis_title="Harga Pengadaan (Rp)",
                    )
                    st.plotly_chart(fig_sc, use_container_width=True)
        
        # --- TAB 3: Summary ---
        with tab3:
            st.markdown("### 📝 Ringkasan Analisis")
            st.markdown(summary['summary_text'])
            
            st.markdown("---")
            st.markdown("### 💡 Rekomendasi")
            
            high_items = [i for i in analyzed if i.get('risk_level') == 'HIGH' and i.get('market_found')]
            if high_items:
                st.error(f"**{len(high_items)} item terindikasi markup tinggi** dan memerlukan investigasi:")
                for item in high_items:
                    st.markdown(f"- **{item['item_name']}**: markup {item['markup_pct']:.0f}% (selisih Rp {item['selisih']:,.0f}/unit)")
                
                st.markdown("""
                **Langkah yang disarankan:**
                1. Minta justifikasi tertulis dari penyedia untuk setiap item berisiko tinggi
                2. Lakukan perbandingan harga minimal 3 supplier/marketplace berbeda
                3. Periksa apakah spesifikasi barang sesuai dengan harga yang diajukan
                4. Laporkan temuan kepada Inspektorat/pengawas internal
                """)
            else:
                st.success("Tidak ditemukan item dengan indikasi markup tinggi.")
            
            # Export
            st.markdown("---")
            export_df = pd.DataFrame(analyzed)
            csv = export_df.to_csv(index=False).encode('utf-8-sig')
            st.download_button(
                "📥 Download Hasil Analisis (CSV)",
                csv,
                "hasil_analisis_markup.csv",
                "text/csv",
                use_container_width=True,
            )


# ============================================================
# FOOTER
# ============================================================
st.markdown("---")
st.markdown("""
<div style="text-align:center; padding:1rem; color:#555; font-size:0.8rem;">
    <p>🔍 Sistem Deteksi Markup Pengadaan — Prototype v1.0</p>
    <p>AI Impact Challenge 2026 | Microsoft Elevate × Dicoding</p>
</div>
""", unsafe_allow_html=True)
