"""
Markup Analyzer - Determines if procurement items are marked up.
Uses LLM (Azure OpenAI / OpenAI) with rule-based fallback.
"""


def classify_risk(markup_pct):
    """Classify risk level based on markup percentage."""
    if markup_pct > 50:
        return 'HIGH'
    elif markup_pct > 30:
        return 'MEDIUM'
    else:
        return 'LOW'


def analyze_items_rule_based(comparison_results):
    """
    Rule-based analysis as fallback when no LLM API is available.
    Generates human-readable analysis for each item.
    """
    analyzed = []
    
    for item in comparison_results:
        if not item.get('market_found'):
            item['risk_level'] = 'UNKNOWN'
            item['verdict'] = 'Tidak dapat dianalisis - harga pasar tidak ditemukan'
            item['explanation'] = f"Item '{item['item_name']}' tidak ditemukan padanannya di marketplace. Diperlukan pengecekan manual."
            analyzed.append(item)
            continue
        
        markup = item.get('markup_pct', 0)
        risk = classify_risk(markup)
        item['risk_level'] = risk
        
        if risk == 'HIGH':
            item['verdict'] = f"⚠️ TERINDIKASI MARKUP TINGGI (+{markup:.0f}%)"
            item['explanation'] = (
                f"Harga pengadaan {item['item_name']} sebesar Rp {item['unit_price']:,.0f} "
                f"secara signifikan lebih tinggi dari harga pasar rata-rata Rp {item['avg_price']:,.0f} "
                f"(range Rp {item['min_price']:,.0f} - Rp {item['max_price']:,.0f}). "
                f"Selisih harga mencapai Rp {item['selisih']:,.0f} per unit ({markup:.1f}%). "
                f"Perlu investigasi lebih lanjut dan justifikasi dari penyedia."
            )
        elif risk == 'MEDIUM':
            item['verdict'] = f"⚡ PERLU PERHATIAN (+{markup:.0f}%)"
            item['explanation'] = (
                f"Harga pengadaan {item['item_name']} sebesar Rp {item['unit_price']:,.0f} "
                f"lebih tinggi dari harga pasar Rp {item['avg_price']:,.0f} "
                f"dengan markup {markup:.1f}%. Masih dalam batas toleransi namun "
                f"disarankan untuk meminta perbandingan harga dari supplier lain."
            )
        else:
            item['verdict'] = f"✅ WAJAR (+{markup:.0f}%)"
            item['explanation'] = (
                f"Harga pengadaan {item['item_name']} sebesar Rp {item['unit_price']:,.0f} "
                f"berada dalam rentang wajar dibandingkan harga pasar Rp {item['avg_price']:,.0f}. "
                f"Markup {markup:.1f}% masih dapat diterima."
            )
        
        analyzed.append(item)
    
    return analyzed


def generate_summary(analyzed_items):
    """Generate overall summary of the analysis."""
    matched = [i for i in analyzed_items if i.get('market_found')]
    if not matched:
        return {"total": len(analyzed_items), "matched": 0, "summary_text": "Tidak ada item yang dapat dibandingkan."}
    
    high = [i for i in matched if i['risk_level'] == 'HIGH']
    medium = [i for i in matched if i['risk_level'] == 'MEDIUM']
    low = [i for i in matched if i['risk_level'] == 'LOW']
    
    total_procurement = sum(i['unit_price'] * i['qty'] for i in matched)
    total_market = sum(i['avg_price'] * i['qty'] for i in matched)
    total_savings = sum(max(0, i['selisih']) * i['qty'] for i in matched)
    avg_markup = sum(i['markup_pct'] for i in matched) / len(matched)
    
    summary_text = (
        f"Dari {len(matched)} item yang berhasil dibandingkan:\n\n"
        f"• 🔴 {len(high)} item terindikasi markup tinggi (>50%)\n"
        f"• 🟡 {len(medium)} item perlu perhatian (30-50%)\n"
        f"• 🟢 {len(low)} item dengan harga wajar (<30%)\n\n"
        f"Total nilai pengadaan: Rp {total_procurement:,.0f}\n"
        f"Total nilai pasar: Rp {total_market:,.0f}\n"
        f"Potensi penghematan: Rp {total_savings:,.0f}\n"
        f"Rata-rata markup: {avg_markup:.1f}%"
    )
    
    return {
        "total": len(analyzed_items),
        "matched": len(matched),
        "high_risk": len(high),
        "medium_risk": len(medium),
        "low_risk": len(low),
        "total_procurement": total_procurement,
        "total_market": total_market,
        "total_savings": total_savings,
        "avg_markup": round(avg_markup, 1),
        "summary_text": summary_text,
    }


def analyze_with_llm(comparison_results, api_key=None, endpoint=None):
    """
    Analyze using Azure OpenAI / OpenAI API.
    Falls back to rule-based if no API key provided.
    """
    if not api_key:
        return analyze_items_rule_based(comparison_results)
    
    # TODO: Integrate Azure OpenAI for production
    # For now, use rule-based as the prototype
    try:
        import openai
        
        items_text = ""
        for item in comparison_results:
            if item.get('market_found'):
                items_text += (
                    f"- {item['item_name']}: Harga pengadaan Rp{item['unit_price']:,}, "
                    f"Harga pasar Rp{item['avg_price']:,} (markup {item['markup_pct']:.1f}%)\n"
                )
        
        prompt = f"""Kamu adalah auditor pengadaan pemerintah. Analisis data perbandingan harga berikut 
dan tentukan apakah ada indikasi markup harga yang tidak wajar:

{items_text}

Berikan analisis untuk setiap item: apakah terindikasi markup, alasan, dan rekomendasi.
Format JSON array dengan keys: item_name, risk_level (HIGH/MEDIUM/LOW), verdict, explanation."""

        client = openai.OpenAI(api_key=api_key)
        if endpoint:
            client = openai.AzureOpenAI(api_key=api_key, azure_endpoint=endpoint, api_version="2024-02-15-preview")
        
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        
        import json
        llm_results = json.loads(response.choices[0].message.content)
        
        # Merge LLM results back
        for item in comparison_results:
            for llm_item in llm_results:
                if item['item_name'] in llm_item.get('item_name', ''):
                    item['risk_level'] = llm_item['risk_level']
                    item['verdict'] = llm_item['verdict']
                    item['explanation'] = llm_item['explanation']
                    break
            else:
                # Fallback for unmatched
                rb = analyze_items_rule_based([item])
                item.update(rb[0])
        
        return comparison_results
        
    except Exception as e:
        print(f"LLM analysis failed: {e}, falling back to rule-based")
        return analyze_items_rule_based(comparison_results)
