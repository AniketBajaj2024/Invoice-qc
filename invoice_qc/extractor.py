import pdfplumber
import re
from typing import Dict, Any, List, Tuple

def parse_float_variations(value: str) -> List[float]:
    """
    Robustly converts a string to possible float values.
    Handles spaces, German commas, and US dots.
    e.g. "16, 0000" -> [16.0]
    """
    if not value: return []
    
    # Remove all internal spaces (fixes "16, 0000")
    clean = value.replace(' ', '').strip()
    possibilities = []

    # Strategy 1: German (Dot=Thousands, Comma=Decimal) -> "1.234,56"
    try:
        val_ger = clean.replace('.', '').replace(',', '.')
        possibilities.append(float(val_ger))
    except: pass

    # Strategy 2: US/Scientific (Comma=Thousands, Dot=Decimal) -> "1,234.56"
    try:
        val_us = clean.replace(',', '')
        possibilities.append(float(val_us))
    except: pass

    # Strategy 3: Loose (Replace comma with dot, assume no thousands) -> "16,0000" -> 16.0
    try:
        val_loose = clean.replace(',', '.')
        possibilities.append(float(val_loose))
    except: pass
    
    return possibilities

def find_matching_totals(numbers: List[float]):
    if len(numbers) < 3:
        numbers.sort()
        return 0.0, 0.0, (numbers[-1] if numbers else 0.0)
    unique_nums = sorted(list(set(numbers)), reverse=True)
    gross = unique_nums[0]
    candidates = unique_nums[1:]
    for i in range(len(candidates)):
        for j in range(i + 1, len(candidates)):
            val1 = candidates[i]
            val2 = candidates[j]
            if abs((val1 + val2) - gross) < 0.05:
                return max(val1, val2), min(val1, val2), gross
    return unique_nums[1], unique_nums[2], unique_nums[0]

def clean_description(text: str) -> str:
    # Remove leading position numbers "4 Description"
    text = re.sub(r'^\d+\s+', '', text)
    # Remove artifacts like "=20 Stück" or "1 VE=20"
    text = re.sub(r'=?\s*\d+\s*(?:Stück|Stk|VE)', '', text)
    return text.strip()

def extract_line_details(text: str, line_total: float) -> Tuple[float, float]:
    """
    Finds Qty and Unit Price.
    Uses 'Target Price' (Total/Qty) to hunt for the unit price in the text.
    """
    quantity = 1.0
    unit_price = 0.0
    
    # 1. Find Quantity
    qty_match = re.search(r'(\d+)\s*(?:VE|Stück|Stk)', text)
    if qty_match:
        try:
            quantity = float(qty_match.group(1))
        except: pass

    # 2. Math-Guided Price Search
    # If we have a valid quantity > 0, we know what the price SHOULD be.
    if quantity > 0:
        target_price = line_total / quantity
    else:
        target_price = 0.0

    # Extract all "number-like" blobs from text
    raw_candidates = re.findall(r'[\d.,\s]+', text)
    
    found_price = False
    
    for raw in raw_candidates:
        if len(raw.strip()) < 1: continue
        
        # Parse this blob
        variations = parse_float_variations(raw)
        
        for val in variations:
            if val <= 0: continue
            
            # Check A: Does it match the Target Price? (Best case)
            if target_price > 0 and abs(val - target_price) < 0.05:
                unit_price = val
                found_price = True
                break
                
            # Check B: Does Price * Qty == Total? (General check)
            if abs((val * quantity) - line_total) < 0.1:
                unit_price = val
                found_price = True
                break
        
        if found_price: break

    # Fallback: If we didn't find the number explicitly, but we are confident in Qty & Total,
    # and the logic implies a unit price exists, we can use the calculated one.
    # (Optional: Uncomment below line to force-fill price even if text is unreadable)
    if unit_price == 0.0 and quantity > 0 and line_total > 0:
         unit_price = round(target_price, 2)

    return quantity, unit_price

def extract_invoice_data(pdf_path: str) -> Dict[str, Any]:
    data = {
        "invoice_number": None,
        "invoice_date": None,
        "seller_name": None,
        "buyer_name": None,
        "currency": "EUR",
        "total_net_amount": 0.0,
        "total_tax_amount": 0.0,
        "total_gross_amount": 0.0,
        "line_items": [] 
    }

    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[0]
        text = page.extract_text()

        # --- Header ---
        inv_num_match = re.search(r"Bestellung\s+(AUFNR\d+)", text)
        if inv_num_match: data["invoice_number"] = inv_num_match.group(1)

        date_match = re.search(r"vom\s+(\d{2}\.\d{2}\.\d{4})", text)
        if date_match:
            d_str = date_match.group(1)
            day, month, year = d_str.split('.')
            data["invoice_date"] = f"{year}-{month}-{day}"

        lines = text.split('\n')
        if len(lines) > 2: data["seller_name"] = lines[1].strip()

        if "Kundenanschrift" in text:
            parts = text.split("Kundenanschrift")
            if len(parts) > 1:
                address_block = parts[1].strip().split('\n')
                for line in address_block:
                    if line.strip(): data["buyer_name"] = line.strip(); break

        # --- Table Extraction ---
        tables = page.extract_tables()
        
        for table in tables:
            if not table: continue
            
            header_index = -1
            keywords = ["pos", "artikel", "bezeichnung", "menge", "preis", "description"]
            for i, row in enumerate(table):
                row_str = "".join([str(c).lower() for c in row if c])
                if any(k in row_str for k in keywords):
                    header_index = i
                    break
            
            if header_index != -1:
                for row in table[header_index + 1:]:
                    clean_row = [r.replace('\n', ' ').strip() if r else "" for r in row]
                    row_str = "".join(clean_row).lower()
                    if "mwst" in row_str or "gesamtwert" in row_str or "eur" in clean_row[0].lower(): continue

                    try: last_col_val = parse_float_variations(clean_row[-1])[0]
                    except: last_col_val = 0.0

                    if last_col_val > 0:
                        full_row_text = " ".join(clean_row)
                        qty, price = extract_line_details(full_row_text, last_col_val)
                        
                        desc = clean_row[1] if len(clean_row) > 1 and len(clean_row[0]) < 5 else clean_row[0]
                        
                        data["line_items"].append({
                            "description": clean_description(desc)[:150],
                            "quantity": qty, 
                            "unit_price": price,
                            "line_total": last_col_val
                        })

        # --- Text Fallback ---
        if not data["line_items"]:
            raw_lines = text.split('\n')
            for line in raw_lines:
                if any(x in line for x in ["Gesamtwert", "MwSt", "EUR", "Bestellung", "Kundenanschrift"]): continue
                
                price_match = re.search(r'(\d{1,3}(?:\.\d{3})*,\d{2})\s*$', line.strip())
                if price_match:
                    try: amount = parse_float_variations(price_match.group(1))[0]
                    except: amount = 0.0
                    
                    if amount in [data["total_net_amount"], data["total_tax_amount"], data["total_gross_amount"]]: continue
                        
                    if amount > 0:
                        qty, price = extract_line_details(line, amount)
                        raw_desc = line.replace(price_match.group(0), "").strip()
                        raw_desc = re.sub(r'\d+,\d{4}', '', raw_desc)
                        raw_desc = re.sub(r'\d+\s*VE', '', raw_desc)
                        
                        if len(raw_desc) > 5:
                            data["line_items"].append({
                                "description": clean_description(raw_desc),
                                "quantity": qty,
                                "unit_price": price,
                                "line_total": amount
                            })

        # --- Totals ---
        money_pattern = r"(\d{1,3}(?:\.\d{3})*,\d{2})"
        matches = re.findall(money_pattern, text)
        found_floats = []
        for m in matches: found_floats.extend(parse_float_variations(m))
            
        net, tax, gross = find_matching_totals(found_floats)
        
        if data["total_gross_amount"] == 0:
            data["total_net_amount"] = net
            data["total_tax_amount"] = tax
            data["total_gross_amount"] = gross

    return data