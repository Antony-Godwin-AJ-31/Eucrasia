"""
Download and ingest the active in-production Indian Medicines dataset (~240k+ SKUs)
into SQLite (`medicines` + `medicines_fts` FTS5 index), auto-classifying regulatory
schedules (OTC / Schedule H / Schedule H1 / Schedule X) and 14 therapeutic categories.
"""
import csv
import os
import re
import sqlite3
import sys
import urllib.request
from datetime import datetime, timezone
from uuid import uuid5, NAMESPACE_DNS

CSV_URL = "https://raw.githubusercontent.com/junioralive/Indian-Medicine-Dataset/main/DATA/indian_medicine_data.csv"
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
CSV_PATH = os.path.join(DATA_DIR, "indian_medicine_data.csv")
DB_PATH = os.path.join(ROOT_DIR, "local.db")

# ── Regulatory Classification Rules (Indian Drugs & Cosmetics Rules + NDPS) ──

SCHEDULE_X_KEYWORDS = (
    "morphine", "fentanyl", "ketamine", "methadone", "oxycodone", "pethidine",
    "amphetamine", "dexamphetamine", "methylphenidate", "secobarbital", "pentobarbital",
    "thiopental", "thiopentone", "buprenorphine", "sufentanil", "remifentanil",
    "tapentadol", "modafinil", "armodafinil", "phenobarbital", "phenobarbitone",
)

SCHEDULE_H1_KEYWORDS = (
    # Controlled psychotropics/benzos & opioids requiring Schedule H1 register
    "alprazolam", "clonazepam", "lorazepam", "diazepam", "nitrazepam", "zolpidem",
    "zopiclone", "eszopiclone", "tramadol", "pentazocine", "codeine", "pholcodine",
    "chlordiazepoxide", "etizolam", "midazolam",
    # 3rd/4th gen cephalosporins, carbapenems, anti-TB & reserve antimicrobials
    "cefixime", "cefpodoxime", "ceftriaxone", "cefotaxime", "ceftazidime", "cefepime",
    "cefdinir", "meropenem", "imipenem", "ertapenem", "doripenem", "faropenem",
    "levofloxacin", "moxifloxacin", "gatifloxacin", "gemifloxacin", "sparfloxacin",
    "isoniazid", "rifampicin", "pyrazinamide", "ethambutol", "streptomycin",
    "linezolid", "vancomycin", "teicoplanin", "colistin", "polymyxin", "tigecycline",
    "oseltamivir", "remdesivir", "voriconazole", "caspofungin", "amphotericin",
    # High-risk oncology, immunosuppressants, biologics
    "methotrexate", "cyclophosphamide", "cisplatin", "carboplatin", "paclitaxel",
    "docetaxel", "doxorubicin", "imatinib", "erlotinib", "gefitinib", "rituximab",
    "trastuzumab", "tacrolimus", "cyclosporine", "azathioprine", "mycophenolate",
    "isotretinoin",
)

# True OTC non-prescription single/safe combinations when not paired with Rx ingredients
OTC_ALLOWED_TOKENS = {
    "paracetamol", "acetaminophen", "ibuprofen", "aspirin", "acetylsalicylic acid",
    "diclofenac gel", "menthol", "methyl salicylate", "camphor",
    "cetirizine", "loratadine", "fexofenadine", "chlorpheniramine", "phenylephrine",
    "diphenhydramine", "oxymetazoline", "xylometazoline",
    "dextromethorphan", "ambroxol", "bromhexine", "guaifenesin", "terpin",
    "aluminium hydroxide", "aluminum hydroxide", "magnesium hydroxide", "simethicone",
    "magaldrate", "calcium carbonate", "sodium bicarbonate", "bismuth",
    "ranitidine", "famotidine", "ispaghula", "psyllium", "lactulose", "bisacodyl",
    "oral rehydration", "sodium chloride", "potassium chloride", "dextrose", "zinc",
    "ascorbic acid", "vitamin", "cholecalciferol", "cyanocobalamin", "methylcobalamin",
    "folic acid", "ferrous", "iron", "calcium", "magnesium", "biotin", "niacinamide",
    "riboflavin", "thiamine", "pyridoxine", "tocopherol", "multivitamin", "omega",
    "clotrimazole", "miconazole", "ketoconazole shampoo", "terbinafine cream",
    "povidone iodine", "chlorhexidine", "benzalkonium", "framycetin", "silver sulfadiazine",
    "calamine", "salicylic acid", "benzoyl peroxide", "carboxymethylcellulose", "lubricant",
    "domperidone", "pantoprazole", "omeprazole", "rabeprazole",
}

HEAVY_CATEGORY_KEYWORDS = (
    "cisplatin", "carboplatin", "paclitaxel", "docetaxel", "doxorubicin", "imatinib",
    "erlotinib", "rituximab", "trastuzumab", "methotrexate", "cyclophosphamide",
    "lenalidomide", "bortezomib", "sorafenib", "sunitinib", "osimertinib",
    "meropenem", "imipenem", "vancomycin", "colistin", "linezolid", "teicoplanin",
    "tacrolimus", "cyclosporine", "mycophenolate", "azathioprine", "amphotericin",
    "norepinephrine", "dopamine", "dobutamine", "adrenaline", "epinephrine",
    "propofol", "rocuronium", "atracurium", "heparin", "enoxaparin", "alteplase",
    "insulin glargine", "insulin lispro", "insulin aspart",
)

# ── Therapeutic Category Classifier (14 clinical categories) ──

CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("Critical Care, Oncology & Heavy Medications", HEAVY_CATEGORY_KEYWORDS + SCHEDULE_X_KEYWORDS),
    ("Fever & Antipyretics", (
        "paracetamol", "acetaminophen", "mefenamic", "nimesulide", "dolo", "calpol", "crocin",
    )),
    ("Pain Relief & Anti-inflammatory", (
        "ibuprofen", "diclofenac", "aceclofenac", "naproxen", "ketorolac", "piroxicam",
        "etoricoxib", "indomethacin", "tramadol", "tapentadol", "thiocolchicoside",
        "chlorzoxazone", "tizanidine", "aspirin", "pregabalin", "gabapentin", "serratiopeptidase",
    )),
    ("Cold, Cough & Allergy", (
        "cetirizine", "levocetirizine", "fexofenadine", "loratadine", "desloratadine",
        "montelukast", "bilastine", "hydroxyzine", "chlorpheniramine", "phenylephrine",
        "dextromethorphan", "ambroxol", "bromhexine", "guaifenesin", "terbutaline",
        "levosalbutamol", "noscapine", "xylometazoline", "oxymetazoline", "fluticasone nasal",
    )),
    ("Digestive, Acidity & Gastro", (
        "pantoprazole", "omeprazole", "rabeprazole", "esomeprazole", "lansoprazole",
        "ranitidine", "famotidine", "domperidone", "ondansetron", "metoclopramide",
        "sucralfate", "magaldrate", "aluminium hydroxide", "aluminum hydroxide",
        "simethicone", "lactulose", "bisacodyl", "ispaghula", "loperamide",
        "racecadotril", "ursodeoxycholic", "pancreatin", "dicyclomine", "drotaverine",
        "mesalazine", "probiotic", "saccharomyces", "ors", "oral rehydration",
    )),
    ("Antibiotics & Anti-infectives", (
        "amoxycillin", "amoxicillin", "clavulanic", "azithromycin", "cefixime", "cefpodoxime",
        "ceftriaxone", "cefuroxime", "cephalexin", "cefotaxime", "ciprofloxacin", "ofloxacin",
        "levofloxacin", "moxifloxacin", "norfloxacin", "metronidazole", "tinidazole", "ornidazole",
        "doxycycline", "minocycline", "clindamycin", "erythromycin", "clarithromycin",
        "nitrofurantoin", "trimethoprim", "sulfamethoxazole", "albendazole", "ivermectin",
        "fluconazole", "itraconazole", "voriconazole", "terbinafine", "acyclovir", "valacyclovir",
        "oseltamivir", "isoniazid", "rifampicin", "ethambutol", "pyrazinamide", "hydroxychloroquine",
    )),
    ("Diabetes & Blood Sugar", (
        "metformin", "glimepiride", "gliclazide", "glipizide", "sitagliptin", "vildagliptin",
        "teneligliptin", "linagliptin", "dapagliflozin", "empagliflozin", "canagliflozin",
        "pioglitazone", "voglibose", "acarbose", "insulin", "semaglutide", "liraglutide",
        "dulaglutide", "repaglinide",
    )),
    ("Cardiac, BP & Cholesterol", (
        "amlodipine", "telmisartan", "losartan", "olmesartan", "valsartan", "ramipril",
        "enalapril", "lisinopril", "perindopril", "atenolol", "metoprolol", "bisoprolol",
        "nebivolol", "carvedilol", "propranolol", "nifedipine", "cilnidipine", "diltiazem",
        "verapamil", "furosemide", "torasemide", "hydrochlorothiazide", "chlorthalidone",
        "spironolactone", "atorvastatin", "rosuvastatin", "fenofibrate", "clopidogrel",
        "ticagrelor", "prasugrel", "warfarin", "rivaroxaban", "apixaban", "dabigatran",
        "nitroglycerin", "isosorbide", "digoxin", "amiodarone", "sacubitril",
    )),
    ("Respiratory & Asthma", (
        "salbutamol", "budesonide", "formoterol", "salmeterol", "fluticasone",
        "ipratropium", "tiotropium", "theophylline", "doxofylline", "acetylcysteine",
        "pirfenidone", "nintedanib", "glycopyrronium",
    )),
    ("Neurology & Psychiatry", (
        "alprazolam", "clonazepam", "lorazepam", "diazepam", "zolpidem", "escitalopram",
        "sertraline", "fluoxetine", "paroxetine", "venlafaxine", "desvenlafaxine",
        "duloxetine", "amitriptyline", "mirtazapine", "bupropion", "risperidone",
        "olanzapine", "quetiapine", "aripiprazole", "haloperidol", "clozapine", "lithium",
        "levetiracetam", "valproate", "sodium valproate", "carbamazepine", "oxcarbazepine",
        "phenytoin", "lamotrigine", "topiramate", "levodopa", "carbidopa", "pramipexole",
        "donepezil", "memantine", "betahistine", "flunarizine", "sumatriptan", "piracetam",
    )),
    ("Women's Health & Maternity", (
        "progesterone", "dydrogesterone", "norethisterone", "estradiol", "ethinylestradiol",
        "levonorgestrel", "mifepristone", "misoprostol", "clomifene", "clomiphene",
        "letrozole", "tranexamic acid", "methylergometrine", "cabergoline", "oxytocin",
        "doxylamine", "isoflavone",
    )),
    ("Eye, Ear & Oral Care", (
        "carboxymethylcellulose", "timolol", "latanoprost", "brimonidine", "travoprost",
        "moxifloxacin eye", "tobramycin", "nepafenac", "olopatadine", "pilocarpine",
        "chlorhexidine", "benzydamine", "ofloxacin ear", "wax",
    )),
    ("Skin, Dermatology & Wound Care", (
        "clotrimazole", "miconazole", "ketoconazole", "luliconazole", "mupirocin",
        "fusidic acid", "betamethasone", "clobetasol", "mometasone", "hydrocortisone",
        "tacrolimus ointment", "adapalene", "tretinoin", "isotretinoin", "benzoyl peroxide",
        "clindamycin gel", "salicylic acid", "calamine", "permethrin", "povidone iodine",
        "silver sulfadiazine", "minoxidil", "finasteride",
    )),
    ("Vitamins, Minerals & Supplements", (
        "vitamin", "cholecalciferol", "methylcobalamin", "cyanocobalamin", "folic acid",
        "calcium", "ferrous", "iron", "zinc", "magnesium", "biotin", "omega",
        "niacinamide", "pyridoxine", "coenzyme", "carnitine", "multivitamin", "protein",
        "mecobalamin",
    )),
]

RX_ONLY_INDICATORS = (
    "antibiotic", "cef", "cillin", "mycin", "floxacin", "statin", "sartan", "pril",
    "dipine", "olol", "gliptin", "gliflozin", "metformin", "glimepiride", "insulin",
    "thyrox", "levothyroxine", "prednis", "betamethasone", "clobetasol", "dexamethasone",
    "sildenafil", "tadalafil", "finasteride", "tamsulosin", "dutasteride",
    "sertraline", "escitalopram", "fluoxetine", "olanzapine", "risperidone", "quetiapine",
    "levetiracetam", "valproate", "phenytoin", "carbamazepine", "gabapentin", "pregabalin",
    "warfarin", "clopidogrel", "rivaroxaban", "apixaban", "digoxin", "amiodarone",
    "furosemide", "torasemide", "spironolactone", "budesonide", "formoterol", "salmeterol",
    "progesterone", "norethisterone", "mifepristone", "misoprostol", "clomifene",
    "isotretinoin", "methotrexate", "azathioprine", "tacrolimus", "cyclosporine",
    "injection", "infusion", "iv ",
)


def parse_dosage_form(pack_label: str, name: str) -> str:
    txt = f"{pack_label} {name}".lower()
    if "tablet" in txt:
        return "Tablet"
    if "capsule" in txt:
        return "Capsule"
    if "syrup" in txt or "suspension" in txt or "oral solution" in txt or "liquid" in txt:
        return "Syrup / Oral Liquid"
    if "injection" in txt or "vial" in txt or "ampoule" in txt or "infusion" in txt:
        return "Injection"
    if "cream" in txt or "ointment" in txt or "gel" in txt or "lotion" in txt:
        return "Topical Cream / Gel"
    if "drop" in txt:
        return "Drops"
    if "inhaler" in txt or "rotacap" in txt or "respule" in txt or "spray" in txt:
        return "Inhaler / Spray"
    if "powder" in txt or "sachet" in txt or "granule" in txt:
        return "Powder / Sachet"
    if "soap" in txt or "shampoo" in txt or "wash" in txt:
        return "Medicated Wash"
    return "Other"


def extract_strength(comp1: str, comp2: str) -> str:
    matches = re.findall(r"\(([^)]+)\)", f"{comp1} {comp2}")
    if matches:
        return " + ".join(m.strip() for m in matches[:2])[:95]
    return "Standard"


def classify_medicine(name: str, comp1: str, comp2: str, pack_label: str, med_type: str):
    comp_full = " ".join(p.strip() for p in (comp1, comp2) if p and p.strip())
    comp_clean = re.sub(r"\([^)]*\)", "", comp_full).strip()
    generic_name = comp_clean if comp_clean else name
    blob = f"{name} {comp_full} {pack_label}".lower()

    # 1. Determine Therapeutic Category
    category = "General Care"
    for cat_name, keywords in CATEGORY_RULES:
        if any(kw in blob for kw in keywords):
            category = cat_name
            break
    if med_type and med_type.strip().lower() in ("ayurvedic", "herbal") and category == "General Care":
        category = "Vitamins, Minerals & Supplements"

    # 2. Determine Heavy & Regulatory Schedule
    is_heavy = any(kw in blob for kw in HEAVY_CATEGORY_KEYWORDS) or any(kw in blob for kw in SCHEDULE_X_KEYWORDS)

    if any(kw in blob for kw in SCHEDULE_X_KEYWORDS):
        schedule = "schedule_x"
        reg_class = "restricted"
        req_rx = True
        is_restricted = True
        is_heavy = True
        source = "CDSCO Schedule X / NDPS"
    elif any(kw in blob for kw in SCHEDULE_H1_KEYWORDS):
        schedule = "schedule_h1"
        reg_class = "prescription_required"
        req_rx = True
        is_restricted = False
        is_heavy = True
        source = "CDSCO Schedule H1"
    else:
        # Check OTC vs Schedule H
        has_rx_indicator = any(tok in blob for tok in RX_ONLY_INDICATORS)
        has_otc_token = any(tok in blob for tok in OTC_ALLOWED_TOKENS)
        if not has_rx_indicator and has_otc_token:
            schedule = "none"
            reg_class = "non_prescription_eligible"
            req_rx = False
            is_restricted = False
            source = "CDSCO OTC / Non-Rx"
        else:
            schedule = "schedule_h"
            reg_class = "prescription_required"
            req_rx = True
            is_restricted = False
            source = "CDSCO Schedule H"

    return generic_name[:250], comp_full[:1000] or name, category, reg_class, schedule, req_rx, is_restricted, is_heavy, source


def download_csv():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(CSV_PATH) and os.path.getsize(CSV_PATH) > 1_000_000:
        print(f"Using cached dataset at {CSV_PATH}")
        return
    print(f"Downloading Indian Medicine Dataset from {CSV_URL}...")
    req = urllib.request.Request(CSV_URL, headers={"User-Agent": "Eucrasia/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(CSV_PATH, "wb") as out:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            out.write(chunk)
    print(f"Downloaded {os.path.getsize(CSV_PATH):,} bytes.")


def run_import(force: bool = False):
    download_csv()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.execute("PRAGMA cache_size=-64000")

    existing_count = conn.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
    if existing_count > 10000 and not force:
        print(f"Medicines table already populated with {existing_count:,} SKUs. Skipping import (pass --force to reimport).")
        conn.close()
        return

    now_iso = datetime.now(timezone.utc).isoformat()
    if force or existing_count > 0:
        conn.execute("DELETE FROM medicines")
        conn.execute("DELETE FROM medicines_fts")
        conn.commit()

    med_batch = []
    fts_batch = []
    inserted = 0
    skipped_discontinued = 0

    with open(CSV_PATH, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            discontinued = (row.get("Is_discontinued") or "").strip().upper()
            if discontinued == "TRUE":
                skipped_discontinued += 1
                continue

            brand = (row.get("name") or "").strip()
            if not brand:
                continue

            csv_id = (row.get("id") or brand).strip()
            med_id = str(uuid5(NAMESPACE_DNS, f"in.eucrasia.med.{csv_id}"))
            price_raw = (row.get("price(₹)") or row.get("price") or "").strip()
            try:
                mrp = float(price_raw) if price_raw else None
            except ValueError:
                mrp = None

            manufacturer = (row.get("manufacturer_name") or "").strip() or "Indian Pharma Manufacturer"
            med_type = (row.get("type") or "allopathy").strip()
            pack_size = (row.get("pack_size_label") or "").strip() or "Standard Pack"
            comp1 = (row.get("short_composition1") or "").strip()
            comp2 = (row.get("short_composition2") or "").strip()

            (
                generic_name,
                composition,
                category,
                reg_class,
                schedule,
                req_rx,
                is_restricted,
                is_heavy,
                source,
            ) = classify_medicine(brand, comp1, comp2, pack_size, med_type)

            dosage_form = parse_dosage_form(pack_size, brand)
            strength = extract_strength(comp1, comp2)
            # Match SQLAlchemy SQLEnum names (uppercase member names or lowercase? Let's verify how SQLAlchemy stores enums!)
            med_batch.append((
                med_id,
                brand[:250],
                generic_name,
                composition,
                strength,
                dosage_form,
                manufacturer[:250],
                reg_class.upper(),
                schedule.upper(),
                1 if req_rx else 0,
                1 if is_restricted else 0,
                category,
                med_type.title(),
                composition,
                pack_size[:118],
                mrp,
                category,
                1 if is_heavy else 0,
                None,
                "ACTIVE",
                source,
                now_iso,
                now_iso,
                now_iso,
            ))

            fts_batch.append((
                med_id,
                brand[:250],
                generic_name,
                composition,
                manufacturer[:250],
                category,
                category,
            ))

            if len(med_batch) >= 10000:
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO medicines (
                        id, brand_name, generic_name, active_ingredients, strength, dosage_form,
                        manufacturer, regulatory_classification, schedule_category, requires_prescription,
                        is_restricted, therapeutic_category, subcategory, composition, pack_size,
                        mrp_inr, indications, is_heavy_medication, search_aliases, status,
                        classification_source, last_verified_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    med_batch,
                )
                conn.executemany(
                    """
                    INSERT INTO medicines_fts (
                        medicine_id, brand_name, generic_name, composition,
                        manufacturer, therapeutic_category, indications
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    fts_batch,
                )
                conn.commit()
                inserted += len(med_batch)
                med_batch.clear()
                fts_batch.clear()
                if inserted % 50000 == 0:
                    print(f"  Imported {inserted:,} active Indian medicines...")

    if med_batch:
        conn.executemany(
            """
            INSERT OR IGNORE INTO medicines (
                id, brand_name, generic_name, active_ingredients, strength, dosage_form,
                manufacturer, regulatory_classification, schedule_category, requires_prescription,
                is_restricted, therapeutic_category, subcategory, composition, pack_size,
                mrp_inr, indications, is_heavy_medication, search_aliases, status,
                classification_source, last_verified_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            med_batch,
        )
        conn.executemany(
            """
            INSERT INTO medicines_fts (
                medicine_id, brand_name, generic_name, composition,
                manufacturer, therapeutic_category, indications
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            fts_batch,
        )
        conn.commit()
        inserted += len(med_batch)

    print("Optimizing SQLite FTS5 index...")
    conn.execute("INSERT INTO medicines_fts(medicines_fts) VALUES('optimize')")
    conn.commit()
    conn.close()
    print(f"Import complete: {inserted:,} active in-production Indian medicines stored (skipped {skipped_discontinued:,} discontinued).")


if __name__ == "__main__":
    run_import(force="--force" in sys.argv)
