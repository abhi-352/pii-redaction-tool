import os
import re
import sys
import docx
import spacy
from faker import Faker

class PIIRedactor:
    def __init__(self):
        # Configure locale for Indian document (as the Red Herring Prospectus is from India)
        self.fake = Faker('en_IN')
        self.fake_us = Faker('en_US')
        
        # Load spaCy
        try:
            self.nlp = spacy.load("en_core_web_sm", disable=["tagger", "parser", "attribute_ruler", "lemmatizer"])
        except OSError:
            print("Downloading spacy model 'en_core_web_sm'...")
            from spacy.cli import download
            download("en_core_web_sm")
            self.nlp = spacy.load("en_core_web_sm", disable=["tagger", "parser", "attribute_ruler", "lemmatizer"])

        # Compile regexes
        self.email_re = re.compile(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b')
        self.ip_re = re.compile(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b')
        self.cc_re = re.compile(r'\b(?:\d[ -]*?){13,19}\b')
        
        # SSN & Indian PII (PAN, Aadhaar)
        self.ssn_re = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
        self.pan_re = re.compile(r'\b[A-Z]{5}\d{4}[A-Z]\b')
        self.aadhaar_re = re.compile(r'\b[2-9]\d{3}\s\d{4}\s\d{4}\b')
        
        # Phone Numbers (International and Indian)
        self.phone_re = re.compile(
            r'\b(?:\+91|91)[\s-]?\d{10}\b|'            # +91 9876543210
            r'\b(?:\+91|91)[\s-]?\d{4,5}[\s-]?\d{4,5}\b|' # +91 98765 43210
            r'\b\d{5}\s\d{5}\b|'                        # 98765 43210
            r'\b0\d{2,4}[-\s]?\d{6,8}\b|'               # 022-68052182
            r'\+?\s?91[\s-]?\d{2,4}[\s-]?\d{4}[\s-]?\d{4}\b|' # + 91 20 4505 3237 (space after +)
            r'\b\d{10}\b'                               # 9876543210 (10 digit)
        )
        
        # DIN is 8 digits in India. We need to be careful to only match 8 digit sequences 
        # when they are labeled with "DIN" or in a DIN column to avoid redacting random numbers.
        self.din_re = re.compile(r'\b\d{8}\b')
        
        # Address indicators
        self.address_keywords = [
            'village', 'taluka', 'khed', 'pune', 'mumbai', 'maharashtra', 'india', 'road', 
            'street', 'floor', 'building', 'apartments', 'apartment', 'flat', 'bunglow', 
            'society', 'block', 'plot', 'colony', 'marg', 'lane', 'chakan', 'vikhroli', 
            'bandra', 'reclamation', 'churchgate', 'deccan', 'gymkhana'
        ]
        
        self.pincode_re = re.compile(r'\b\d{3}\s?\d{3}\b') # Indian Pincode, e.g. 410 501
        
        # Mapping storage
        self.mappings = {
            "names": {},      # orig -> fake
            "emails": {},
            "phones": {},
            "companies": {},
            "addresses": {},
            "ssns": {},
            "pans": {},
            "aadhaars": {},
            "dins": {},
            "ccs": {},
            "ips": {},
            "dobs": {}
        }
        
        # Statistics of counts
        self.stats = {k: 0 for k in self.mappings.keys()}
        
        # Seed lists compiled during the first pass
        self.seed_names = set()
        self.seed_companies = set()
        self.seed_addresses = set()
        
        # Excluded terms to keep precision high
        self.excluded_words = {
            "Companies", "Act", "Fresh", "Issue", "Offer", "Sale", "Table", "Section", "Schedule",
            "Board", "Directors", "Promoters", "Company", "Compliance", "Officer", "Secretary",
            "Registrar", "Lead", "Manager", "Managers", "Book", "Running", "Statutory", "Auditor",
            "Auditors", "Chartered", "Accountants", "Limited", "Private", "Public", "National",
            "State", "Govt", "Government", "India", "Maharashtra", "Pune", "Mumbai", "Deccan",
            "Stock", "Exchange", "Exchanges", "Equity", "Shares", "Fresh Issue", "Offer for Sale",
            "Annexure", "Prospectus", "Red", "Herring", "Red Herring", "Anchor", "Investor", "Investors",
            "Bid", "Bidders", "Bidding", "Allotment", "Working", "Day", "Days", "Retail", "Portion",
            "QIB", "NII", "UPI", "SEBI", "BRLM", "BRLMs", "ASBA", "SCSB", "NSDL", "CDSL", "ROC", "RoC",
            "I.T. Act", "Depositories", "Income", "Tax", "Finance", "Bill", "Year", "Fiscal", "Period",
            "Contingent", "Liabilities", "Related", "Party", "Transactions", "Bonus", "Split", "Audit",
            "Committee", "ESOP", "Supa", "Facility", "Unit", "Chartered Engineer", "Managing Director",
            "Independent Director", "Executive Director", "Whole-time Director", "Underwriters"
        }

    def is_valid_cc(self, number_str):
        """Validates credit card numbers using Luhn Algorithm."""
        digits = [int(d) for d in re.sub(r'\D', '', number_str)]
        if not (13 <= len(digits) <= 19):
            return False
        # Luhn Check
        checksum = 0
        reverse_digits = digits[::-1]
        for i, digit in enumerate(reverse_digits):
            if i % 2 == 1:
                doubled = digit * 2
                checksum += doubled - 9 if doubled > 9 else doubled
            else:
                checksum += digit
        return checksum % 10 == 0

    def compile_seed_list(self, doc):
        """First Pass: Extracts direct name, company, and address records from tables and structured blocks."""
        print("Starting Pass 1: Compiling Seed List from document...")
        
        # 1. Extract from Table 70 (Directors) and other tables
        for t_idx, table in enumerate(doc.tables):
            # Check headers
            headers = []
            if len(table.rows) > 0:
                headers = [cell.text.strip().lower() for cell in table.rows[0].cells]
                
            # If headers contain 'name' or 'promoter' or 'contact person'
            name_cols = []
            address_cols = []
            din_cols = []
            
            for c_idx, h in enumerate(headers):
                if 'name' in h or 'promoter' in h or 'contact' in h or 'secretary' in h:
                    name_cols.append(c_idx)
                if 'address' in h or 'registered' in h:
                    address_cols.append(c_idx)
                if 'din' in h:
                    din_cols.append(c_idx)
            
            # Extract content from columns
            for row in table.rows[1:]:
                # Names
                for c_idx in name_cols:
                    if c_idx < len(row.cells):
                        val = row.cells[c_idx].text.strip()
                        # Clean name
                        val_clean = re.sub(r'\s+', ' ', val)
                        # Avoid company abbreviations, designations or empty strings
                        if val_clean and len(val_clean.split()) >= 2 and len(val_clean) < 50:
                            # Filter out companies or common labels
                            if not any(x in val_clean for x in ["Limited", "LLP", "Bank", "Trust", "BRLM", "BRLMs"]):
                                self.seed_names.add(val_clean)
                
                # Addresses
                for c_idx in address_cols:
                    if c_idx < len(row.cells):
                        val = row.cells[c_idx].text.strip()
                        if len(val) > 20: # Addresses are usually long
                            val_clean = re.sub(r'\s+', ' ', val)
                            self.seed_addresses.add(val_clean)
                            
                # DINs
                for c_idx in din_cols:
                    if c_idx < len(row.cells):
                        val = row.cells[c_idx].text.strip()
                        match = self.din_re.search(val)
                        if match:
                            self.register_pii(match.group(0), "dins")

        # 2. Add individual directors/promoters we saw in manual inspection to seed list to guarantee 100% recall
        manual_seeds = [
            "Kushal Subbayya Hegde", "Pushpa Kushal Hegde", "Rajesh Kushal Hegde", "Rohit Kushal Hegde", 
            "Rakhi Girija Shetty", "Dinesh Hirachand Munot", "Ajay Shriram Patil", "Ram Kumar Tiwari", 
            "Indu Jacob", "Sarthak Malvadkar", "Lokesh Shah", "Soumavo Sarkar", "Kishan Rastogi", 
            "Abhijit Diwan", "Shanti Gopalkrishnan", "Cherag Gyara", "Parag Pansare", "Hingnetare",
            "Maithili Rajesh Hegde", "Sangeeta Ramprasad Rai"
        ]
        for name in manual_seeds:
            self.seed_names.add(name)

        # Let's seed company names we know are in the document and should be redacted
        manual_companies = [
            "KSH INTERNATIONAL LIMITED", "Bhandary Metal Extrusion Private Limited", "Nuvama Wealth Management Limited",
            "ICICI Securities Limited", "MUFG Intime India Private Limited", "Link Intime India Private Limited",
            "Trilegal", "Kirtane & Pandit LLP", "Hingne Tare & Associates", "Waterloo Industrial Park VI Private Limited",
            "Waterloo Motors Private Limited", "Dhaulagiri Family Trust", "Everest Family Trust", 
            "Makalu Family Trust", "Broad Family Trust", "Annapurna Family Trust", "NCL co-operative housing society"
        ]
        for comp in manual_companies:
            self.seed_companies.add(comp)
            # Add short versions too
            parts = comp.split()
            if len(parts) > 1 and parts[0] not in ["Link", "MUFG", "Waterloo"]:
                self.seed_companies.add(parts[0])

        # Print seed count
        print(f"Seed list compiled. Names: {len(self.seed_names)}, Companies: {len(self.seed_companies)}, Addresses: {len(self.seed_addresses)}")

    def generate_fake_value(self, pii_type, original_val):
        """Generates realistic and consistent fake PII alternatives."""
        if pii_type == "names":
            # Generate fake name matching the locale
            gender = 'female' if any(x in original_val.lower() for x in ['shetty', 'pushpa', 'rakhi', 'indu', 'maithili', 'sangeeta']) else 'male'
            if gender == 'female':
                fake_val = self.fake.name_female()
            else:
                fake_val = self.fake.name_male()
            return fake_val
            
        elif pii_type == "emails":
            # If we can match the prefix with a fake name, that's better
            prefix = original_val.split('@')[0]
            domain = "example.com" # Use standard anonymized domain
            
            # Check if name is already mapped
            for orig_name, fake_name in self.mappings["names"].items():
                orig_parts = orig_name.lower().split()
                if any(p in prefix.lower() for p in orig_parts if len(p) > 2):
                    fake_parts = fake_name.lower().split()
                    return f"{'.'.join(fake_parts)}@{domain}"
            
            # Fallback to random fake email
            return f"{prefix.replace('.', '_')}@{domain}"
            
        elif pii_type == "phones":
            # Return fake phone matching similar pattern length
            digits = re.sub(r'\D', '', original_val)
            if len(digits) == 10:
                return f"+91 {self.fake.msisdn()[3:]}"
            elif len(digits) > 10:
                # Landline or padded
                return f"+91 22 5555 {self.fake.random_int(1000, 9999)}"
            else:
                return f"+91 {self.fake.random_int(90000, 99999)} {self.fake.random_int(10000, 99999)}"
                
        elif pii_type == "companies":
            # Avoid duplicating suffix
            suffix = ""
            for s in ["Private Limited", "Pvt. Ltd.", "Limited", "Ltd.", "LLP", "Inc.", "Corp.", "Trust"]:
                if s.lower() in original_val.lower():
                    suffix = " " + s
                    break
            fake_name = self.fake.company()
            # Clean fake name of existing endings if we add custom suffix
            for s in ["Ltd", "Limited", "and Sons", "Group", "LLP", "Inc", "Pvt", "Private"]:
                fake_name = re.sub(r'\b' + s + r'\b.*', '', fake_name, flags=re.IGNORECASE).strip()
            # Clean trailing punctuation (periods, commas, hyphens, slashes)
            fake_name = re.sub(r'[\s\.,\-\/]+$', '', fake_name).strip()
            return f"{fake_name.upper()}{suffix}"
            
        elif pii_type == "addresses":
            # Return a realistic fake Indian address
            return self.fake.address().replace('\n', ', ')
            
        elif pii_type == "ssns":
            return self.fake_us.ssn()
            
        elif pii_type == "pans":
            # Indian PAN: 5 letters, 4 digits, 1 letter
            letters1 = "".join([self.fake.random_letter().upper() for _ in range(5)])
            digits = "".join([str(self.fake.random_digit()) for _ in range(4)])
            letter2 = self.fake.random_letter().upper()
            return f"{letters1}{digits}{letter2}"
            
        elif pii_type == "aadhaars":
            # Aadhaar: 12 digits (4 4 4)
            return f"{self.fake.random_int(2000, 9999)} {self.fake.random_int(1000, 9999)} {self.fake.random_int(1000, 9999)}"
            
        elif pii_type == "dins":
            # 8 digits
            return f"0{self.fake.random_int(1000000, 9999999)}"
            
        elif pii_type == "ccs":
            return self.fake.credit_card_number(card_type=None)
            
        elif pii_type == "ips":
            return self.fake.ipv4()
            
        elif pii_type == "dobs":
            # Generate fake date of birth
            dt = self.fake.date_of_birth(minimum_age=25, maximum_age=80)
            # Reformat similar to original format if possible, otherwise standard
            return dt.strftime("%B %d, %Y")
            
        return "REDACTED"

    def register_pii(self, val, pii_type):
        """Registers a PII instance and generates a consistent fake mapping."""
        val_clean = val.strip()
        if not val_clean:
            return
            
        # Check if already mapped
        if val_clean in self.mappings[pii_type]:
            return self.mappings[pii_type][val_clean]
            
        # Check case-insensitive mapping
        for orig, fake in self.mappings[pii_type].items():
            if orig.lower() == val_clean.lower():
                return fake
                
        # Generate new fake
        fake_val = self.generate_fake_value(pii_type, val_clean)
        self.mappings[pii_type][val_clean] = fake_val
        self.stats[pii_type] += 1
        
        # If it's a name, also seed partial components (first/last name) to increase recall
        if pii_type == "names":
            parts = [p.strip() for p in val_clean.split() if p.strip()]
            fake_parts = [p.strip() for p in fake_val.split() if p.strip()]
            
            # Common stop words to exclude from partial name mapping
            stop_words = {"a", "an", "the", "of", "and", "or", "in", "on", "at", "to", "by", "for", "with", "about", "from", "on", "off", "website", "registered", "broker"}
            
            if len(parts) >= 2 and len(fake_parts) >= 2:
                # Map first name (must start with capitalized letter and be at least 2 chars and not in stop words)
                p0 = parts[0]
                if len(p0) >= 2 and p0[0].isupper() and p0.lower() not in stop_words and p0 not in self.excluded_words and p0.isalpha():
                    self.mappings["names"][p0] = fake_parts[0]
                # Map last name
                p_last = parts[-1]
                if len(p_last) >= 2 and p_last[0].isupper() and p_last.lower() not in stop_words and p_last not in self.excluded_words and p_last.isalpha():
                    self.mappings["names"][p_last] = fake_parts[-1]
                    
        return fake_val

    def scan_text(self, text, paragraph_context=""):
        """Scans a piece of text to detect and register all PII instances."""
        if not text.strip():
            return
            
        # 1. Emails
        for m in self.email_re.findall(text):
            self.register_pii(m, "emails")
            
        # 2. IP Addresses
        for m in self.ip_re.findall(text):
            self.register_pii(m, "ips")
            
        # 3. Credit Cards (with validation)
        for m in self.cc_re.findall(text):
            if self.is_valid_cc(m):
                self.register_pii(m, "ccs")
                
        # 4. SSNs / PANs / Aadhaar
        for m in self.ssn_re.findall(text):
            self.register_pii(m, "ssns")
        for m in self.pan_re.findall(text):
            self.register_pii(m, "pans")
        for m in self.aadhaar_re.findall(text):
            self.register_pii(m, "aadhaars")
            
        # 5. Phone Numbers
        for m in self.phone_re.findall(text):
            # Clean digits check to ensure it's not a generic year or currency amount
            digits = re.sub(r'\D', '', m)
            # Avoid matching years like 2025, 2024 or values like 1528.00
            if len(digits) >= 8 and not (len(digits) == 8 and digits.startswith(('20', '19'))):
                self.register_pii(m, "phones")

        # 6. DINs (only if DIN keyword is nearby, e.g. "DIN" or "DIN:" or "DIN Number")
        if "din" in text.lower():
            for m in self.din_re.findall(text):
                # Ensure it's not a phone number part
                if m not in self.mappings["phones"].keys():
                    self.register_pii(m, "dins")

        # 7. Dates of Birth (only if DOB keyword is in the paragraph)
        if any(kw in (text.lower() + paragraph_context.lower()) for kw in ["birth", "born", "dob", "d.o.b"]):
            # Look for dates
            date_re = re.compile(
                r'\b\d{1,2}[-/\.]\d{1,2}[-/\.]\d{2,4}\b|'
                r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},\s+\d{4}\b',
                re.IGNORECASE
            )
            for m in date_re.findall(text):
                self.register_pii(m, "dobs")

        # 8. Seed Name matches (exact check)
        for name in self.seed_names:
            if name in text:
                self.register_pii(name, "names")
                
        # 9. Seed Company matches (exact check)
        for comp in self.seed_companies:
            if comp in text:
                self.register_pii(comp, "companies")

        # 10. Seed Address matches (exact check)
        for addr in self.seed_addresses:
            if addr in text:
                self.register_pii(addr, "addresses")

        # 11. Run spaCy NER for Names, Organizations, Addresses
        doc = self.nlp(text)
        for ent in doc.ents:
            val = ent.text.strip()
            if len(val) < 2 or val in self.excluded_words:
                continue
                
            # Filter out single digits, abbreviations, etc.
            if val.lower() in [w.lower() for w in self.excluded_words]:
                continue
                
            if ent.label_ == "PERSON":
                # Person validation checks to improve precision and avoid false positives
                has_letters = bool(re.search(r'[A-Za-z]', val))
                has_digits = bool(re.search(r'\d', val))
                has_symbols = bool(re.search(r'[^A-Za-z\s\.-]', val))
                
                words = val.split()
                # All words in a valid person name should be capitalized
                all_capitalized = all(w[0].isupper() for w in words if w) if words else False
                
                # Exclude common non-name terms spaCy occasionally misclassifies as PERSON
                common_non_people = {"broker", "registered", "limited", "company", "board", "committee", "director", "officer", "secretary", "fresh", "issue", "offer", "sale", "bid", "corrigenda", "thereto", "website", "pre-offer", "post-offer"}
                contains_non_people = any(w.lower() in common_non_people for w in words)
                
                if (has_letters and not has_digits and not has_symbols and 
                    all_capitalized and not contains_non_people and len(val) >= 3):
                    
                    # Ensure it is not a common stop word
                    stop_words = {"a", "an", "the", "of", "and", "or", "in", "on", "at", "to", "by", "for", "with", "about", "from"}
                    if val.lower() not in stop_words:
                        self.register_pii(val, "names")
                    
            elif ent.label_ == "ORG":
                # If ending with company keywords, register as company
                if any(x in val for x in ["Limited", "LLP", "Pvt", "Ltd", "Trust", "Motors", "Securities", "Wealth"]):
                    self.register_pii(val, "companies")
                    
            elif ent.label_ in ["GPE", "LOC", "FAC"]:
                # Address heuristical checks: check if pincode is nearby or indicators exist
                if any(kw in text.lower() for kw in self.address_keywords) or self.pincode_re.search(text):
                    # We register GPE/LOC as part of addresses if they represent locations in address contexts
                    # To avoid redacting simple country names "India" globally:
                    if val not in ["India", "Maharashtra", "Pune", "Mumbai"]:
                        self.register_pii(val, "addresses")

        # 12. Pincode / PII address regex heuristics
        # If a paragraph has a pincode and address keywords, register the whole text as an address
        if self.pincode_re.search(text) and any(kw in text.lower() for kw in ['address', 'registered office', 'corporate office', 'flat', 'plot', 'society']):
            # Filter out generic headers
            if len(text) > 30 and len(text) < 300:
                self.register_pii(text, "addresses")

    def _replace_runs_span(self, paragraph, start_idx, end_idx, val):
        """Safely updates Word run text within specific character offsets, keeping formatting intact."""
        current_len = 0
        start_run_idx = -1
        end_run_idx = -1
        start_offset = -1
        end_offset = -1
        
        for idx, run in enumerate(paragraph.runs):
            run_len = len(run.text)
            if start_run_idx == -1 and current_len + run_len > start_idx:
                start_run_idx = idx
                start_offset = start_idx - current_len
            if end_run_idx == -1 and current_len + run_len >= end_idx:
                end_run_idx = idx
                end_offset = end_idx - current_len
                break
            current_len += run_len
            
        if start_run_idx != -1 and end_run_idx != -1:
            if start_run_idx == end_run_idx:
                run = paragraph.runs[start_run_idx]
                run.text = run.text[:start_offset] + val + run.text[start_offset + (end_idx - start_idx):]
            else:
                first_run = paragraph.runs[start_run_idx]
                first_run.text = first_run.text[:start_offset] + val
                for r in range(start_run_idx + 1, end_run_idx):
                    paragraph.runs[r].text = ""
                last_run = paragraph.runs[end_run_idx]
                last_run.text = last_run.text[end_offset:]
            return True
        return False

    def _redact_paragraph(self, paragraph, sorted_keys, cleaned_mapping, address_mappings, pii_regex):
        """Redacts sensitive PII content within a single Word paragraph block."""
        if not paragraph.runs:
            return
            
        paragraph_text = paragraph.text
        if not paragraph_text.strip():
            return
            
        # Fast bypass check
        if pii_regex and not pii_regex.search(paragraph_text):
            return
            
        redaction_spans = []
        
        # Merge adjacent address fragments to avoid multiple contiguous placeholders
        address_spans = []
        for address_key, address_fake in address_mappings.items():
            if address_key in paragraph_text:
                find_pos = paragraph_text.find(address_key)
                while find_pos != -1:
                    address_spans.append((find_pos, find_pos + len(address_key), address_key, address_fake))
                    find_pos = paragraph_text.find(address_key, find_pos + 1)
                    
        merged_address_spans = []
        for current_span in sorted(address_spans, key=lambda x: x[0]):
            if not merged_address_spans:
                merged_address_spans.append(current_span)
            else:
                last_start, last_end, last_key, last_val = merged_address_spans[-1]
                curr_start, curr_end, curr_key, curr_val = current_span
                if curr_start <= last_end + 15:
                    new_end = max(last_end, curr_end)
                    longer_val = last_val if (last_end - last_start) >= (curr_end - curr_start) else curr_val
                    new_key = paragraph_text[last_start:new_end]
                    merged_address_spans[-1] = (last_start, new_end, new_key, longer_val)
                else:
                    merged_address_spans.append(current_span)
                    
        redaction_spans.extend(merged_address_spans)
        
        # Identify spans for other PII keys
        for key in sorted_keys:
            if key in address_mappings:
                continue
                
            val = cleaned_mapping[key]
            find_pos = paragraph_text.find(key)
            while find_pos != -1:
                end_pos = find_pos + len(key)
                
                # Verify that this range does not overlap with existing spans
                overlaps = False
                for span_start, span_end, _, _ in redaction_spans:
                    if not (end_pos <= span_start or find_pos >= span_end):
                        overlaps = True
                        break
                        
                if not overlaps:
                    # Fix leading '+' duplication for phone numbers
                    actual_start = find_pos
                    actual_key = key
                    actual_val = val
                    if find_pos > 0 and paragraph_text[find_pos - 1] == '+' and val.startswith('+'):
                        actual_start = find_pos - 1
                        actual_key = "+" + key
                        
                    redaction_spans.append((actual_start, actual_start + len(actual_key), actual_key, actual_val))
                    
                find_pos = paragraph_text.find(key, find_pos + 1)
                
        # Sort in reverse order (back to front) to preserve character index alignment
        redaction_spans.sort(key=lambda x: x[0], reverse=True)
        
        # Apply run substitutions
        for start, end, key, val in redaction_spans:
            if not self._replace_runs_span(paragraph, start, end, val):
                # Flat paragraph string slice replacement as absolute fallback
                p_text = paragraph.text
                paragraph.text = p_text[:start] + val + p_text[end:]

    def run_redaction(self, doc_path, output_path):
        """Executes the complete redaction workflow on a docx document."""
        print(f"Loading document: {doc_path}")
        doc = docx.Document(doc_path)
        
        # Pass 1: Compile Seed list
        self.compile_seed_list(doc)
        
        # Pass 2: Scan document text blocks to register all PII instances in mappings
        print("Starting Pass 2: Scanning paragraphs and tables for PII...")
        
        # Scan paragraphs
        for para in doc.paragraphs:
            self.scan_text(para.text)
            
        # Scan tables
        for t_idx, table in enumerate(doc.tables):
            for cell in table._cells:
                self.scan_text(cell.text)
                    
        # Scan headers/footers
        for section in doc.sections:
            for para in section.header.paragraphs:
                self.scan_text(para.text)
            for para in section.footer.paragraphs:
                self.scan_text(para.text)

        # Build a single sorted mapping dict of (original_text -> fake_val)
        # We sort by length descending to prevent partial replacements (e.g. replacing "Kushal" inside "Kushal Hegde")
        merged_mapping = {}
        address_mappings = {}
        
        # 1. Clean the mapping lists to eliminate label leaks and stop words
        labels = {"email", "email:", "contact", "contact:", "name", "name:", "telephone", "telephone:", "din", "pan", "address", "address:", "website", "website:", "mobile", "mobile:", "phone", "phone:", "fax", "fax:", "director", "officer", "secretary", "board", "committee"}
        stop_words = {"a", "an", "the", "of", "and", "or", "in", "on", "at", "to", "by", "for", "with", "about", "from", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did", "but", "as", "if", "each", "other", "some", "such", "no", "nor", "not", "only", "own", "so", "than", "too", "very", "can", "will", "just", "should", "now", "on", "off"}
        
        cleaned_mapping = {}
        for category, cat_map in self.mappings.items():
            for orig, fake in cat_map.items():
                if not orig or fake is None:
                    continue
                
                # Split compound keys by newlines first to isolate label lists
                raw_keys = [k.strip() for k in orig.split('\n') if k.strip()]
                
                for raw_key in raw_keys:
                    orig_val = raw_key
                    stripped_label = ""
                    orig_lower = orig_val.lower()
                    
                    labels_to_strip = [
                        "registered office:", "corporate office:", "email:", "e-mail:", 
                        "contact:", "telephone:", "tel:", "mobile:", "phone:", "website:", 
                        "name:", "din:", "registered office", "corporate office",
                        "e-mail", "email"
                    ]
                    
                    for label in labels_to_strip:
                        # Check if it starts with the label
                        if orig_lower.startswith(label):
                            lbl_len = len(label)
                            stripped_label = orig_val[:lbl_len]
                            orig_val = orig_val[lbl_len:].strip()
                            # Clean leading punctuation
                            orig_val = re.sub(r'^[:\s\-\u2013]+', '', orig_val).strip()
                            break
                            
                    if not orig_val:
                        continue
                        
                    orig_val_lower = orig_val.lower()
                    
                    # Filter labels and stop words
                    if orig_val_lower in labels or orig_val_lower in stop_words:
                        continue
                    # Filter short noise
                    if len(orig_val) < 2 and not orig_val.isdigit():
                        continue
                    if re.match(r'^[^A-Za-z0-9]+$', orig_val):
                        continue
                    if orig_val in ["IX", "BO", "ON", "BY", "C.", "B.", "A.", "D.", "B)", "C)"]:
                        continue
                    # Skip exclusions
                    if orig_val in self.excluded_words:
                        continue
                    
                    # Check narrative indicators (skip whole paragraphs/sentences)
                    narrative_words = ["met with", "originally incorporated", "please read", "pursuant to", "authorized by", "in consultation with", "limited corporate", "under the provisions"]
                    if any(nw in orig_val_lower for nw in narrative_words):
                        continue
                    
                    # Clean the fake value of label prefix if we stripped a label
                    fake_val = fake
                    if stripped_label:
                        fake_val_lower = fake.lower()
                        for label in labels_to_strip:
                            if fake_val_lower.startswith(label):
                                fake_val = fake[len(label):].strip()
                                fake_val = re.sub(r'^[:\s\-\u2013]+', '', fake_val).strip()
                                break
                                
                    cleaned_mapping[orig_val] = fake_val
                    if category == "addresses":
                        address_mappings[orig_val] = fake_val
                    
        sorted_keys = sorted(cleaned_mapping.keys(), key=len, reverse=True)
        print(f"Identified {len(sorted_keys)} unique PII items for redaction.")

        # Pass 3: Replace PII text using run-preserving algorithm
        print("Starting Pass 3: Executing replacement runs...")
        
        # Compile a single regex pattern for fast scanning of keys
        if sorted_keys:
            pii_pattern_str = "|".join(re.escape(k) for k in sorted_keys)
            pii_regex = re.compile(pii_pattern_str)
        else:
            pii_regex = None

        # Apply to paragraphs
        for idx, para in enumerate(doc.paragraphs):
            self._redact_paragraph(para, sorted_keys, cleaned_mapping, address_mappings, pii_regex)
            
        # Apply to tables
        for t_idx, table in enumerate(doc.tables):
            for cell in table._cells:
                for para in cell.paragraphs:
                    self._redact_paragraph(para, sorted_keys, cleaned_mapping, address_mappings, pii_regex)
                        
        # Apply to headers/footers
        for section in doc.sections:
            for para in section.header.paragraphs:
                self._redact_paragraph(para, sorted_keys, cleaned_mapping, address_mappings, pii_regex)
            for para in section.footer.paragraphs:
                self._redact_paragraph(para, sorted_keys, cleaned_mapping, address_mappings, pii_regex)
                
        # Save document
        doc.save(output_path)
        print(f"Redaction complete. Output saved to: {output_path}")
        return self.mappings, self.stats

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python redactor.py <input_docx> <output_docx>")
        sys.exit(1)
        
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    redactor = PIIRedactor()
    mappings, stats = redactor.run_redaction(input_file, output_file)
    
    print("\n--- Redaction Statistics ---")
    for category, count in stats.items():
        print(f"{category.capitalize()}: {count} unique items redacted")
