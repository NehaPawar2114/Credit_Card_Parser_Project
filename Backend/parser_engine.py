import pdfplumber
import re
from typing import Dict, Any, Optional

def clean_amount(amount_str: str) -> str:
    if not amount_str:
        return "Not found"
    
    # 1. Strip whitespace
    cleaned = amount_str.strip()
    
    # 2. Remove all commas, currency symbols (₹, Rs, R), and extra whitespace
    cleaned = re.sub(r'[₹,R\s]', '', cleaned, flags=re.IGNORECASE)
    
    # 3. Remove 'DR' or 'CR' if stuck to the number
    cleaned = re.sub(r'(dr|cr)$', '', cleaned, flags=re.IGNORECASE)
    
    return cleaned.strip()

def extract_total_due(text: str) -> str:
    # 1. Direct label search (General, ICICI, HDFC - most common)
    total_due_pattern_1 = re.compile(
        # Label (Total Amount Due, Total Dues, Your Total Amount Due, etc.)
        r"(?:Total Amount Due|Total Due|Total Dues|Your Total Amount Due|Total Outstanding|Current Dues)[\s:\n\r]*" 
        r"(?:₹|Rs)?\s*([\d,]+(?:\.\d{2})?)\s*(?:DR)?",                                                                         # Capture number
        re.IGNORECASE | re.DOTALL
    )
    match = total_due_pattern_1.search(text)
    if match:
        return clean_amount(match.group(1))

    # 5. IDFC Fix: Looks for "Total Amount Due" and captures the amount on the next line or separated by a colon/space.
    total_due_pattern_5 = re.compile(
        r"Total Amount Due[\s\n\r]*(?:₹|Rs)?\s*([\d,]+(?:\.\d{2})?)\s*(?:DR|CR)?", 
        re.IGNORECASE | re.DOTALL
    )
    match = total_due_pattern_5.search(text)
    if match:
        return clean_amount(match.group(1))

    # 2. HDFC Table Structure Fix: Looks for 'Total Dues' followed by any characters (including column separators) and captures the first number.
    total_due_pattern_2 = re.compile(
        r"Total Dues[\s\n\r]*([\d,]+(?:\.\d{2})?)",
        re.IGNORECASE | re.DOTALL
    )
    match = total_due_pattern_2.search(text)
    if match:
        return clean_amount(match.group(1))

    # 3. ICICI Fix: Capture the amount right before "Your Total Amount Due"
    total_due_pattern_3 = re.compile(
        r"([\d,]+(?:\.\d{2})?)\s*Your Total Amount Due",
        re.IGNORECASE
    )
    match = total_due_pattern_3.search(text)
    if match:
        return clean_amount(match.group(1))
        
    # 4. IndusInd Fix: Find 'Total Amount Due' which is often followed immediately by the amount in a new line.
    total_due_pattern_4 = re.compile(
        r"Total Amount Due\n\s*([\d,]+(?:\.\d{2})?)",
        re.IGNORECASE
    )
    match = total_due_pattern_4.search(text)
    if match:
        return clean_amount(match.group(1))

    return "Not found"

def extract_credit_limit(text: str) -> str:
    # Pattern 1: Look for "Credit Limit" followed by an amount, allowing for any non-numeric/non-date characters in between.
    credit_limit_pattern = re.compile(
        r"(?:Credit Limit)(.*?)(?:₹|Rs)?\s*([\d,]+(?:\.\d{2})?)", 
        re.IGNORECASE | re.DOTALL
    )
    match = credit_limit_pattern.search(text)
    if match:
        # Capture group 2 contains the number
        return clean_amount(match.group(2))
    
    # 2. Backup Pattern (simpler structure for HDFC/IndusInd headers)
    credit_limit_simple = re.compile(
        r"Credit Limit\s*([\d,]+)", 
        re.IGNORECASE | re.DOTALL
    )
    match = credit_limit_simple.search(text)
    if match:
        return clean_amount(match.group(1))
    
    # Pattern 3: ICICI specific, sometimes the label is part of the table header "Credit Limit" and value is on the "Summary" line
    credit_limit_pattern_icici = re.compile(
        r"Credit Limit.*?(\d[\d,]+(?:\.\d{2})?)",
        re.IGNORECASE | re.DOTALL
    )
    match = credit_limit_pattern_icici.search(text)
    if match:
        return clean_amount(match.group(1))

    return "Not found"

def extract_due_date(text: str) -> str:
    # Pattern 1: Look for 'Payment Due Date' or 'Due Date' followed by the date, allowing for many spaces/newlines.
    # Date format allows for DD/MM/YYYY, DD-Mon-YYYY, etc.
    due_date_pattern = re.compile(
        r"(?:Payment Due Date|Due Date)[\s:\n\r]+([\d]{1,2}[/-](?:[A-Za-z]{3,9}|[\d]{1,2})[/-][\d]{2,4})",
        re.IGNORECASE | re.DOTALL
    )
    
    match = due_date_pattern.search(text)
    if match:
        return match.group(1).strip()
    
    # Pattern 2: HDFC / IDFC table structure: looks for header, non-greedily skips, then captures the date.
    due_date_table_pattern = re.compile(
        r"(?:Payment Due Date|Due Date).*?([\d]{1,2}[/-](?:[A-Za-z]{3,9}|[\d]{1,2})[/-][\d]{2,4})",
        re.IGNORECASE | re.DOTALL
    )
    match = due_date_table_pattern.search(text)
    if match:
        return match.group(1).strip()

    return "Not found"

def extract_statement_date(text: str) -> str:
    # 1. Statement Date (most reliable single date)
    # Allows for DD/MM/YYYY or DD/Mon/YYYY (ICICI/HDFC/IndusInd)
    single_date = re.search(
        r"Statement Date[\s:\n\r]+([\d]{1,2}[/-](?:[A-Za-z]{3,9}|[\d]{1,2})[/-]?[\d]{2,4})",
        text,
        re.IGNORECASE | re.DOTALL
    )
    if single_date:
        return single_date.group(1).strip()
    
    # 2. Extract end date from a range if present (e.g., 21/Jun/2025-20/Jul/2025)
    period_full = re.search(
        r"(\d{1,2}[/-][A-Za-z]{3,9}[/-]?\d{2,4})\s*(?:-|–|to|TO| \- |\s-\s)\s*(\d{1,2}[/-][A-Za-z]{3,9}[/-]?\d{2,4})",
        text,
        re.IGNORECASE | re.DOTALL
    )
    if period_full:
        return period_full.group(2).strip()

    return "Not found"

def extract_card_last4(text: str) -> str:
    # 1. Look for Card/Account number label followed by a masked number ending in 4 digits
    card_label_patterns = re.compile(
        r"(?:Card No|Card Account No|Card Number)[\s:\n\r]*(?:[X\d\s\-]{4,20})?(\d{4})",
        re.IGNORECASE
    )
    match = card_label_patterns.search(text)
    if match:
        return match.group(1).strip()
    
    # 2. Look for the last 4 digits in a long masked string, often found in the transactions section
    masked_card_pattern = re.compile(
        r"(?:\d|X|\*){8,20}(\d{4})(?!\d)", # Find 4 digits preceded by many digits/X/stars, not followed by digit
        re.IGNORECASE
    )
    matches = masked_card_pattern.findall(text)
    if matches:
        # Return the last (and usually most relevant) 4-digit sequence found
        return matches[-1].strip()

    return "Not found"

def detect_issuer_and_parse(pdf_path: str) -> Dict[str, Any]:
    try:
        text = ""
        with pdfplumber.open(pdf_path) as pdf:
            # Extract text from all pages
            for page in pdf.pages:
                text += page.extract_text() or ""
    except Exception as e:
        raise e 

    text_lower = text.lower()

    # --- 1. Detect issuer ---
    if "idfc first bank" in text_lower or "@idfcbank" in text_lower:
        issuer = "IDFC FIRST Bank"
    elif "hdfc bank" in text_lower:
        issuer = "HDFC Bank"
    elif "icici bank" in text_lower:
        issuer = "ICICI Bank"
    elif "axis bank" in text_lower:
        issuer = "Axis Bank"
    elif "sbi card" in text_lower or "state bank" in text_lower:
        issuer = "SBI Card"
    elif "kotak" in text_lower:
        issuer = "Kotak Mahindra"
    elif "indusind" in text_lower:
        issuer = "IndusInd Bank" 
    else:
        issuer = "Unknown"
    
    # 2. Card Last 4 Digits
    card_last4 = extract_card_last4(text)

    # 3. Payment Due Date
    due_date = extract_due_date(text)

    # 4. Statement Date (End Date Anchor)
    statement_date = extract_statement_date(text)

    # 5. Credit Limit
    credit_limit = extract_credit_limit(text)


    # --- Build response ---
    data = {
        "issuer": issuer,
        "card_last4": card_last4,
        "due_date": due_date,
        "statement_date": statement_date,
        "credit_limit": credit_limit,
    }

    return data