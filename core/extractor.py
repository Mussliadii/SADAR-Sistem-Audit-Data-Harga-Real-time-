"""
Document Extractor - Extract items from procurement documents
"""
import re
import json

# Pre-built extraction patterns for SIPLah invoice formats
KNOWN_PATTERNS = {
    'siplah_invoice': {
        'header_keywords': ['invoice', 'siplah', 'kemdikbud'],
        'item_pattern': r'(\d+)\s+(.+?)\s+Rp([\d.,]+)',
    },
    'surat_pesanan': {
        'header_keywords': ['surat pesanan', 'mitra siplah'],
        'item_pattern': r'(\d+)\s+(.+?)\s+(\d+)\s+\w+\s+Rp([\d.,]+)',
    },
    'berita_acara': {
        'header_keywords': ['berita acara', 'serah terima'],
        'item_pattern': r'(\d+)\s+(.+?)\s+(\d+)\s+Rp([\d.,]+)',
    }
}


def parse_price(price_str):
    """Parse Indonesian price string to integer"""
    cleaned = price_str.replace('.', '').replace(',', '').strip()
    try:
        return int(cleaned)
    except:
        return 0


def extract_items_from_text(ocr_text):
    """
    Extract structured items from OCR text.
    Returns list of dicts with: item_name, unit_price, qty, total
    """
    lines = ocr_text.strip().split('\n')
    items = []
    
    for line in lines:
        line = line.strip()
        if not line or len(line) < 5:
            continue
        
        # Try to find price patterns (Rp followed by numbers)
        price_matches = re.findall(r'Rp\s*([\d.,]+)', line)
        if not price_matches:
            continue
        
        # Remove prices and numbers to get item name
        item_name = re.sub(r'Rp\s*[\d.,]+', '', line)
        item_name = re.sub(r'^\d+[\.\)]\s*', '', item_name)  # Remove numbering
        item_name = item_name.strip(' |,;:-')
        
        if len(item_name) < 3:
            continue
        
        # Parse prices
        prices = [parse_price(p) for p in price_matches if parse_price(p) > 0]
        if not prices:
            continue
        
        # Heuristic: last price is usually total, first is unit price
        unit_price = prices[0]
        total = prices[-1] if len(prices) > 1 else prices[0]
        qty = max(1, total // unit_price) if unit_price > 0 else 1
        
        items.append({
            'item_name': item_name,
            'unit_price': unit_price,
            'qty': int(qty),
            'total': total,
        })
    
    return items


def extract_items_manual(item_text):
    """
    Extract items from manual text input.
    Format per line: item_name, harga, qty
    """
    lines = item_text.strip().split('\n')
    items = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        parts = re.split(r'[,;\t]+', line)
        if len(parts) >= 2:
            name = parts[0].strip()
            price = parse_price(re.sub(r'[^\d]', '', parts[1]))
            qty = int(parts[2].strip()) if len(parts) >= 3 else 1
            
            if name and price > 0:
                items.append({
                    'item_name': name,
                    'unit_price': price,
                    'qty': qty,
                    'total': price * qty,
                })
    
    return items
