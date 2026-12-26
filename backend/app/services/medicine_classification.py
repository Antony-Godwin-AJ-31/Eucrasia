"""
Eucrasia Medicine Classification Engine
Deterministic classification of medicines based on Indian drug regulatory framework.
AI MUST NOT be the sole authority for classification - this engine is authoritative.
"""
import json
from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func
from app.models.medicine import (
    Medicine, RegulatoryClassification, ScheduleCategory, MedicineStatus
)

# ─────────────────────────────────────────────────────
# Indian Medicine Database - Authoritative Seed Data
# ─────────────────────────────────────────────────────

MEDICINE_DATABASE = [
    # ═══════════ OTC / NON-PRESCRIPTION ELIGIBLE ═══════════
    {"brand_name": "Crocin 500", "generic_name": "Paracetamol", "active_ingredients": "Paracetamol 500mg", "strength": "500 mg", "dosage_form": "Tablet", "manufacturer": "GSK", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["crocin", "paracetamol", "acetaminophen", "paracetemol", "parcetamol"], "source": "Indian OTC Drug List"},
    {"brand_name": "Dolo 650", "generic_name": "Paracetamol", "active_ingredients": "Paracetamol 650mg", "strength": "650 mg", "dosage_form": "Tablet", "manufacturer": "Micro Labs", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["dolo", "dolo650"], "source": "Indian OTC Drug List"},
    {"brand_name": "Calpol 500", "generic_name": "Paracetamol", "active_ingredients": "Paracetamol 500mg", "strength": "500 mg", "dosage_form": "Tablet", "manufacturer": "GSK", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["calpol"], "source": "Indian OTC Drug List"},
    {"brand_name": "Brufen 400", "generic_name": "Ibuprofen", "active_ingredients": "Ibuprofen 400mg", "strength": "400 mg", "dosage_form": "Tablet", "manufacturer": "Abbott", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["brufen", "ibuprofen", "ibuprofin"], "source": "Indian OTC Drug List"},
    {"brand_name": "Disprin", "generic_name": "Aspirin", "active_ingredients": "Aspirin 350mg", "strength": "350 mg", "dosage_form": "Tablet", "manufacturer": "Reckitt", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["disprin", "aspirin", "ecosprin"], "source": "Indian OTC Drug List"},
    {"brand_name": "Zyrtec", "generic_name": "Cetirizine", "active_ingredients": "Cetirizine Hydrochloride 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "UCB", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["zyrtec", "cetirizine", "cetzine", "alerid", "cetrizine"], "source": "Indian OTC Drug List"},
    {"brand_name": "Cetzine", "generic_name": "Cetirizine", "active_ingredients": "Cetirizine Hydrochloride 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "UniChem", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["cetzine"], "source": "Indian OTC Drug List"},
    {"brand_name": "Alerid", "generic_name": "Cetirizine", "active_ingredients": "Cetirizine Hydrochloride 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Cipla", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["alerid"], "source": "Indian OTC Drug List"},
    {"brand_name": "Imodium", "generic_name": "Loperamide", "active_ingredients": "Loperamide 2mg", "strength": "2 mg", "dosage_form": "Capsule", "manufacturer": "Johnson & Johnson", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["imodium", "loperamide", "eldoper"], "source": "Indian OTC Drug List"},
    {"brand_name": "Digene", "generic_name": "Antacid", "active_ingredients": "Aluminium Hydroxide, Magnesium Hydroxide, Simethicone", "strength": "Combination", "dosage_form": "Gel/Tablet", "manufacturer": "Abbott", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["digene", "antacid"], "source": "Indian OTC Drug List"},
    {"brand_name": "Gelusil MPS", "generic_name": "Antacid", "active_ingredients": "Magnesium Hydroxide, Aluminium Hydroxide, Simethicone", "strength": "Combination", "dosage_form": "Tablet", "manufacturer": "Pfizer", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["gelusil"], "source": "Indian OTC Drug List"},
    {"brand_name": "ENO", "generic_name": "Antacid", "active_ingredients": "Sodium Bicarbonate, Citric Acid", "strength": "Combination", "dosage_form": "Powder", "manufacturer": "GSK", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["eno"], "source": "Indian OTC Drug List"},
    {"brand_name": "Electral ORS", "generic_name": "Oral Rehydration Salts", "active_ingredients": "Sodium Chloride, Potassium Chloride, Sodium Citrate, Dextrose", "strength": "Standard WHO", "dosage_form": "Powder", "manufacturer": "FDC", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["electral", "ors", "oral rehydration"], "source": "Indian OTC Drug List"},
    {"brand_name": "Celin 500", "generic_name": "Vitamin C", "active_ingredients": "Ascorbic Acid 500mg", "strength": "500 mg", "dosage_form": "Chewable Tablet", "manufacturer": "GSK", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["celin", "vitamin c", "ascorbic acid"], "source": "Indian OTC Drug List"},
    {"brand_name": "Limcee", "generic_name": "Vitamin C", "active_ingredients": "Ascorbic Acid 500mg", "strength": "500 mg", "dosage_form": "Chewable Tablet", "manufacturer": "Abbott", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["limcee"], "source": "Indian OTC Drug List"},
    {"brand_name": "Revital H", "generic_name": "Multivitamin", "active_ingredients": "Multivitamins, Minerals, Ginseng", "strength": "Combination", "dosage_form": "Capsule", "manufacturer": "Sun Pharma", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["revital", "multivitamin"], "source": "Indian OTC Drug List"},
    {"brand_name": "Supradyn", "generic_name": "Multivitamin", "active_ingredients": "Multivitamins, Minerals", "strength": "Combination", "dosage_form": "Tablet", "manufacturer": "Bayer", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["supradyn"], "source": "Indian OTC Drug List"},
    {"brand_name": "Becosules", "generic_name": "B-Complex + Vitamin C", "active_ingredients": "B-Complex Vitamins, Ascorbic Acid", "strength": "Combination", "dosage_form": "Capsule", "manufacturer": "Pfizer", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["becosules", "b complex", "bcomplex"], "source": "Indian OTC Drug List"},
    {"brand_name": "Betadine", "generic_name": "Povidone-Iodine", "active_ingredients": "Povidone-Iodine 5%", "strength": "5%", "dosage_form": "Solution", "manufacturer": "Win-Medicare", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["betadine", "povidone iodine"], "source": "Indian OTC Drug List"},
    {"brand_name": "Voveran Emulgel", "generic_name": "Diclofenac Topical", "active_ingredients": "Diclofenac Diethylamine 1.16%", "strength": "1.16%", "dosage_form": "Gel", "manufacturer": "Novartis", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["voveran gel", "diclofenac gel", "volini"], "source": "Indian OTC Drug List"},
    {"brand_name": "Candid Cream", "generic_name": "Clotrimazole", "active_ingredients": "Clotrimazole 1%", "strength": "1%", "dosage_form": "Cream", "manufacturer": "Glenmark", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["candid", "clotrimazole cream", "candid cream"], "source": "Indian OTC Drug List"},
    {"brand_name": "Calamine Lotion", "generic_name": "Calamine", "active_ingredients": "Calamine, Zinc Oxide", "strength": "Standard", "dosage_form": "Lotion", "manufacturer": "Various", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["calamine", "lacto calamine"], "source": "Indian OTC Drug List"},
    {"brand_name": "Strepsils", "generic_name": "Throat Lozenge", "active_ingredients": "Amylmetacresol, Dichlorobenzyl Alcohol", "strength": "Standard", "dosage_form": "Lozenge", "manufacturer": "Reckitt", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["strepsils", "throat lozenge"], "source": "Indian OTC Drug List"},
    {"brand_name": "Vicks VapoRub", "generic_name": "Menthol/Camphor", "active_ingredients": "Menthol, Camphor, Eucalyptus Oil", "strength": "Standard", "dosage_form": "Ointment", "manufacturer": "P&G", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["vicks", "vaporub", "vapour rub"], "source": "Indian OTC Drug List"},
    {"brand_name": "Nasivion", "generic_name": "Oxymetazoline", "active_ingredients": "Oxymetazoline 0.05%", "strength": "0.05%", "dosage_form": "Nasal Drops", "manufacturer": "Merck", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["nasivion", "oxymetazoline", "nasal drops"], "source": "Indian OTC Drug List"},
    {"brand_name": "Otrivin", "generic_name": "Xylometazoline", "active_ingredients": "Xylometazoline 0.1%", "strength": "0.1%", "dosage_form": "Nasal Spray", "manufacturer": "Novartis", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["otrivin", "xylometazoline"], "source": "Indian OTC Drug List"},
    {"brand_name": "Refresh Tears", "generic_name": "Carboxymethylcellulose", "active_ingredients": "Carboxymethylcellulose Sodium 0.5%", "strength": "0.5%", "dosage_form": "Eye Drops", "manufacturer": "Allergan", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["refresh tears", "artificial tears", "eye drops"], "source": "Indian OTC Drug List"},
    {"brand_name": "Shelcal 500", "generic_name": "Calcium + Vitamin D3", "active_ingredients": "Calcium Carbonate 1250mg, Vitamin D3 250IU", "strength": "500 mg elemental Calcium", "dosage_form": "Tablet", "manufacturer": "Torrent", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["shelcal", "calcium", "calcium tablet"], "source": "Indian OTC Drug List"},
    {"brand_name": "Autrin", "generic_name": "Iron + Folic Acid", "active_ingredients": "Ferrous Fumarate, Folic Acid, B12", "strength": "Combination", "dosage_form": "Capsule", "manufacturer": "GSK", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["autrin", "iron supplement", "iron tablet"], "source": "Indian OTC Drug List"},
    {"brand_name": "Zandu Balm", "generic_name": "Camphor/Menthol Balm", "active_ingredients": "Camphor, Menthol, Methyl Salicylate", "strength": "Standard", "dosage_form": "Balm", "manufacturer": "Emami", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["zandu balm", "pain balm"], "source": "Indian OTC Drug List"},
    {"brand_name": "Moov", "generic_name": "Diclofenac Topical", "active_ingredients": "Diclofenac, Methyl Salicylate, Menthol", "strength": "Standard", "dosage_form": "Spray/Cream", "manufacturer": "Reckitt", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["moov", "moov spray"], "source": "Indian OTC Drug List"},
    {"brand_name": "Sat Isabgol", "generic_name": "Psyllium Husk", "active_ingredients": "Isabgol (Psyllium Husk)", "strength": "Standard", "dosage_form": "Powder", "manufacturer": "Various", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["isabgol", "psyllium", "sat isabgol"], "source": "Indian OTC Drug List"},
    {"brand_name": "Duphalac", "generic_name": "Lactulose", "active_ingredients": "Lactulose 10g/15ml", "strength": "10g/15ml", "dosage_form": "Syrup", "manufacturer": "Abbott", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["duphalac", "lactulose"], "source": "Indian OTC Drug List"},
    {"brand_name": "Glucon-D", "generic_name": "Glucose", "active_ingredients": "Glucose, Minerals", "strength": "Standard", "dosage_form": "Powder", "manufacturer": "Heinz", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["glucon d", "glucose", "glucose powder"], "source": "Indian OTC Drug List"},
    {"brand_name": "Savlon", "generic_name": "Cetrimide + Chlorhexidine", "active_ingredients": "Cetrimide 1.5%, Chlorhexidine 0.3%", "strength": "Standard", "dosage_form": "Liquid/Cream", "manufacturer": "ITC", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["savlon", "cetrimide"], "source": "Indian OTC Drug List"},
    {"brand_name": "Burnol", "generic_name": "Aminacrine HCl + Cetrimide", "active_ingredients": "Aminacrine Hydrochloride, Cetrimide", "strength": "Standard", "dosage_form": "Cream", "manufacturer": "Dr. Morepen", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["burnol", "burn cream"], "source": "Indian OTC Drug List"},
    {"brand_name": "Rantac 150", "generic_name": "Ranitidine", "active_ingredients": "Ranitidine 150mg", "strength": "150 mg", "dosage_form": "Tablet", "manufacturer": "JB Chemicals", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["rantac", "ranitidine", "zinetac"], "source": "Indian OTC Drug List"},
    {"brand_name": "Pan 20 (OTC)", "generic_name": "Pantoprazole", "active_ingredients": "Pantoprazole 20mg", "strength": "20 mg", "dosage_form": "Tablet", "manufacturer": "Alkem", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["pan 20", "pantoprazole otc"], "source": "Indian OTC Drug List"},
    {"brand_name": "Combiflam", "generic_name": "Ibuprofen + Paracetamol", "active_ingredients": "Ibuprofen 400mg, Paracetamol 325mg", "strength": "400/325 mg", "dosage_form": "Tablet", "manufacturer": "Sanofi", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["combiflam", "ibuprofen paracetamol"], "source": "Indian OTC Drug List"},
    {"brand_name": "Sinarest", "generic_name": "Paracetamol + Phenylephrine + CPM", "active_ingredients": "Paracetamol, Phenylephrine, Chlorpheniramine", "strength": "Combination", "dosage_form": "Tablet", "manufacturer": "Centaur", "classification": "non_prescription_eligible", "schedule": "none", "aliases": ["sinarest", "cold tablet", "cold medicine"], "source": "Indian OTC Drug List"},

    # SCHEDULE H - PRESCRIPTION REQUIRED
    {"brand_name": "Amoxicillin 500", "generic_name": "Amoxicillin", "active_ingredients": "Amoxicillin 500mg", "strength": "500 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["amoxicillin", "amoxicilin", "amoxycillin", "mox"], "source": "CDSCO Schedule H"},
    {"brand_name": "Azithral 500", "generic_name": "Azithromycin", "active_ingredients": "Azithromycin 500mg", "strength": "500 mg", "dosage_form": "Tablet", "manufacturer": "Alembic", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["azithral", "azithromycin", "azithromicin", "zithromax", "azee"], "source": "CDSCO Schedule H"},
    {"brand_name": "Cipro 500", "generic_name": "Ciprofloxacin", "active_ingredients": "Ciprofloxacin 500mg", "strength": "500 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["cipro", "ciprofloxacin", "ciplox"], "source": "CDSCO Schedule H"},
    {"brand_name": "Glycomet 500", "generic_name": "Metformin", "active_ingredients": "Metformin Hydrochloride 500mg", "strength": "500 mg", "dosage_form": "Tablet", "manufacturer": "USV", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["glycomet", "metformin", "glucophage"], "source": "CDSCO Schedule H"},
    {"brand_name": "Atorva 10", "generic_name": "Atorvastatin", "active_ingredients": "Atorvastatin 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Zydus", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["atorva", "atorvastatin", "lipitor"], "source": "CDSCO Schedule H"},
    {"brand_name": "Amlong 5", "generic_name": "Amlodipine", "active_ingredients": "Amlodipine 5mg", "strength": "5 mg", "dosage_form": "Tablet", "manufacturer": "Micro Labs", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["amlong", "amlodipine", "stamlo", "amlodip"], "source": "CDSCO Schedule H"},
    {"brand_name": "Losartan 50", "generic_name": "Losartan", "active_ingredients": "Losartan Potassium 50mg", "strength": "50 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["losartan", "losar", "repace"], "source": "CDSCO Schedule H"},
    {"brand_name": "Telmisartan 40", "generic_name": "Telmisartan", "active_ingredients": "Telmisartan 40mg", "strength": "40 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["telmisartan", "telma", "telmikind"], "source": "CDSCO Schedule H"},
    {"brand_name": "Betaloc 50", "generic_name": "Metoprolol", "active_ingredients": "Metoprolol Succinate 50mg", "strength": "50 mg", "dosage_form": "Tablet", "manufacturer": "AstraZeneca", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["betaloc", "metoprolol", "seloken"], "source": "CDSCO Schedule H"},
    {"brand_name": "Atenolol 50", "generic_name": "Atenolol", "active_ingredients": "Atenolol 50mg", "strength": "50 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["atenolol", "aten", "tenormin"], "source": "CDSCO Schedule H"},
    {"brand_name": "Montair 10", "generic_name": "Montelukast", "active_ingredients": "Montelukast 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Cipla", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["montair", "montelukast", "singulair"], "source": "CDSCO Schedule H"},
    {"brand_name": "Thyronorm 50", "generic_name": "Levothyroxine", "active_ingredients": "Levothyroxine Sodium 50mcg", "strength": "50 mcg", "dosage_form": "Tablet", "manufacturer": "Abbott", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["thyronorm", "levothyroxine", "eltroxin", "thyroxine"], "source": "CDSCO Schedule H"},
    {"brand_name": "Wysolone 5", "generic_name": "Prednisolone", "active_ingredients": "Prednisolone 5mg", "strength": "5 mg", "dosage_form": "Tablet", "manufacturer": "Pfizer", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["wysolone", "prednisolone", "prednisone"], "source": "CDSCO Schedule H"},
    {"brand_name": "Dexona", "generic_name": "Dexamethasone", "active_ingredients": "Dexamethasone 0.5mg", "strength": "0.5 mg", "dosage_form": "Tablet", "manufacturer": "Zydus", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["dexona", "dexamethasone", "decadron"], "source": "CDSCO Schedule H"},
    {"brand_name": "Clopilet 75", "generic_name": "Clopidogrel", "active_ingredients": "Clopidogrel 75mg", "strength": "75 mg", "dosage_form": "Tablet", "manufacturer": "Sun Pharma", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["clopilet", "clopidogrel", "plavix"], "source": "CDSCO Schedule H"},
    {"brand_name": "Warf 5", "generic_name": "Warfarin", "active_ingredients": "Warfarin Sodium 5mg", "strength": "5 mg", "dosage_form": "Tablet", "manufacturer": "Cipla", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["warf", "warfarin", "coumadin"], "source": "CDSCO Schedule H"},
    {"brand_name": "Enalapril 5", "generic_name": "Enalapril", "active_ingredients": "Enalapril Maleate 5mg", "strength": "5 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["enalapril", "envas"], "source": "CDSCO Schedule H"},
    {"brand_name": "Ramipril 5", "generic_name": "Ramipril", "active_ingredients": "Ramipril 5mg", "strength": "5 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["ramipril", "cardace"], "source": "CDSCO Schedule H"},
    {"brand_name": "Glimepiride 2", "generic_name": "Glimepiride", "active_ingredients": "Glimepiride 2mg", "strength": "2 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["glimepiride", "amaryl", "glimpid"], "source": "CDSCO Schedule H"},
    {"brand_name": "Januvia 100", "generic_name": "Sitagliptin", "active_ingredients": "Sitagliptin 100mg", "strength": "100 mg", "dosage_form": "Tablet", "manufacturer": "MSD", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["januvia", "sitagliptin"], "source": "CDSCO Schedule H"},
    {"brand_name": "Flagyl 400", "generic_name": "Metronidazole", "active_ingredients": "Metronidazole 400mg", "strength": "400 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["flagyl", "metronidazole", "metro"], "source": "CDSCO Schedule H"},
    {"brand_name": "Doxycycline 100", "generic_name": "Doxycycline", "active_ingredients": "Doxycycline 100mg", "strength": "100 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["doxycycline", "doxt", "doxy"], "source": "CDSCO Schedule H"},
    {"brand_name": "Cephalexin 500", "generic_name": "Cephalexin", "active_ingredients": "Cephalexin 500mg", "strength": "500 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["cephalexin", "cefalexin", "sporidex", "keflex"], "source": "CDSCO Schedule H"},
    {"brand_name": "Taxim-O 200", "generic_name": "Cefixime", "active_ingredients": "Cefixime 200mg", "strength": "200 mg", "dosage_form": "Tablet", "manufacturer": "Alkem", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["taxim", "cefixime", "taxim-o"], "source": "CDSCO Schedule H"},
    {"brand_name": "Acyclovir 400", "generic_name": "Acyclovir", "active_ingredients": "Acyclovir 400mg", "strength": "400 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["acyclovir", "acivir", "zovirax"], "source": "CDSCO Schedule H"},
    {"brand_name": "Tamsulosin 0.4", "generic_name": "Tamsulosin", "active_ingredients": "Tamsulosin 0.4mg", "strength": "0.4 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["tamsulosin", "urimax", "flomax"], "source": "CDSCO Schedule H"},
    {"brand_name": "Finasteride 5", "generic_name": "Finasteride", "active_ingredients": "Finasteride 5mg", "strength": "5 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["finasteride", "finpecia", "propecia", "fincar"], "source": "CDSCO Schedule H"},
    {"brand_name": "Domstal 10", "generic_name": "Domperidone", "active_ingredients": "Domperidone 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Torrent", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["domstal", "domperidone", "motilium"], "source": "CDSCO Schedule H"},
    {"brand_name": "Emeset 4", "generic_name": "Ondansetron", "active_ingredients": "Ondansetron 4mg", "strength": "4 mg", "dosage_form": "Tablet", "manufacturer": "Cipla", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["emeset", "ondansetron", "zofran"], "source": "CDSCO Schedule H"},
    {"brand_name": "Pantoprazole 40", "generic_name": "Pantoprazole", "active_ingredients": "Pantoprazole 40mg", "strength": "40 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["pantoprazole 40", "pan 40", "pantop"], "source": "CDSCO Schedule H"},
    {"brand_name": "Omeprazole 20", "generic_name": "Omeprazole", "active_ingredients": "Omeprazole 20mg", "strength": "20 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["omeprazole", "omez", "prilosec"], "source": "CDSCO Schedule H"},
    {"brand_name": "Serlift 50", "generic_name": "Sertraline", "active_ingredients": "Sertraline 50mg", "strength": "50 mg", "dosage_form": "Tablet", "manufacturer": "Torrent", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["serlift", "sertraline", "zoloft"], "source": "CDSCO Schedule H"},
    {"brand_name": "Nexito 10", "generic_name": "Escitalopram", "active_ingredients": "Escitalopram 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Sun Pharma", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["nexito", "escitalopram", "lexapro", "cipralex"], "source": "CDSCO Schedule H"},
    {"brand_name": "Fluoxetine 20", "generic_name": "Fluoxetine", "active_ingredients": "Fluoxetine 20mg", "strength": "20 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["fluoxetine", "fludac", "prozac"], "source": "CDSCO Schedule H"},
    {"brand_name": "Duloxetine 30", "generic_name": "Duloxetine", "active_ingredients": "Duloxetine 30mg", "strength": "30 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["duloxetine", "cymbalta", "duzela"], "source": "CDSCO Schedule H"},
    {"brand_name": "Pregalin 75", "generic_name": "Pregabalin", "active_ingredients": "Pregabalin 75mg", "strength": "75 mg", "dosage_form": "Capsule", "manufacturer": "Torrent", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["pregalin", "pregabalin", "lyrica"], "source": "CDSCO Schedule H"},
    {"brand_name": "Gabapentin 300", "generic_name": "Gabapentin", "active_ingredients": "Gabapentin 300mg", "strength": "300 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["gabapentin", "gabapin", "neurontin"], "source": "CDSCO Schedule H"},
    {"brand_name": "Sildenafil 50", "generic_name": "Sildenafil", "active_ingredients": "Sildenafil Citrate 50mg", "strength": "50 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["sildenafil", "viagra", "penegra", "manforce"], "source": "CDSCO Schedule H"},
    {"brand_name": "Tadalafil 10", "generic_name": "Tadalafil", "active_ingredients": "Tadalafil 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["tadalafil", "cialis", "megalis"], "source": "CDSCO Schedule H"},
    {"brand_name": "Insulin Glargine", "generic_name": "Insulin Glargine", "active_ingredients": "Insulin Glargine 100IU/ml", "strength": "100 IU/ml", "dosage_form": "Injection", "manufacturer": "Sanofi", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["insulin", "lantus", "basalog", "insulin glargine"], "source": "CDSCO Schedule H"},
    {"brand_name": "Tramadol 50", "generic_name": "Tramadol", "active_ingredients": "Tramadol 50mg", "strength": "50 mg", "dosage_form": "Capsule", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h", "aliases": ["tramadol", "ultram", "contramal"], "source": "CDSCO Schedule H"},

    # SCHEDULE H1 - STRICT PRESCRIPTION
    {"brand_name": "Alprax 0.5", "generic_name": "Alprazolam", "active_ingredients": "Alprazolam 0.5mg", "strength": "0.5 mg", "dosage_form": "Tablet", "manufacturer": "Torrent", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["alprax", "alprazolam", "xanax", "trika"], "source": "CDSCO Schedule H1"},
    {"brand_name": "Clonotril 0.5", "generic_name": "Clonazepam", "active_ingredients": "Clonazepam 0.5mg", "strength": "0.5 mg", "dosage_form": "Tablet", "manufacturer": "Torrent", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["clonotril", "clonazepam", "rivotril", "klonopin"], "source": "CDSCO Schedule H1"},
    {"brand_name": "Ativan 2", "generic_name": "Lorazepam", "active_ingredients": "Lorazepam 2mg", "strength": "2 mg", "dosage_form": "Tablet", "manufacturer": "Pfizer", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["ativan", "lorazepam", "trapex"], "source": "CDSCO Schedule H1"},
    {"brand_name": "Calmpose 5", "generic_name": "Diazepam", "active_ingredients": "Diazepam 5mg", "strength": "5 mg", "dosage_form": "Tablet", "manufacturer": "Ranbaxy", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["calmpose", "diazepam", "valium"], "source": "CDSCO Schedule H1"},
    {"brand_name": "Zolfresh 10", "generic_name": "Zolpidem", "active_ingredients": "Zolpidem 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Sun Pharma", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["zolfresh", "zolpidem", "ambien", "stilnoct"], "source": "CDSCO Schedule H1"},
    {"brand_name": "Modalert 200", "generic_name": "Modafinil", "active_ingredients": "Modafinil 200mg", "strength": "200 mg", "dosage_form": "Tablet", "manufacturer": "Sun Pharma", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["modalert", "modafinil", "provigil"], "source": "CDSCO Schedule H1"},
    {"brand_name": "Codeine Phosphate 30", "generic_name": "Codeine", "active_ingredients": "Codeine Phosphate 30mg", "strength": "30 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["codeine", "codeine phosphate"], "source": "CDSCO Schedule H1"},
    {"brand_name": "Nitrazepam 5", "generic_name": "Nitrazepam", "active_ingredients": "Nitrazepam 5mg", "strength": "5 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["nitrazepam", "nitravet", "mogadon"], "source": "CDSCO Schedule H1"},
    {"brand_name": "Midazolam 7.5", "generic_name": "Midazolam", "active_ingredients": "Midazolam 7.5mg", "strength": "7.5 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["midazolam", "dormicum", "versed"], "source": "CDSCO Schedule H1"},
    {"brand_name": "Phenobarbital 30", "generic_name": "Phenobarbital", "active_ingredients": "Phenobarbital 30mg", "strength": "30 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "prescription_required", "schedule": "schedule_h1", "aliases": ["phenobarbital", "phenobarbitone", "luminal", "gardenal"], "source": "CDSCO Schedule H1"},

    # SCHEDULE X - RESTRICTED
    {"brand_name": "Morphine Sulphate 10", "generic_name": "Morphine", "active_ingredients": "Morphine Sulphate 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "restricted", "schedule": "schedule_x", "aliases": ["morphine", "morphine sulphate"], "source": "CDSCO Schedule X / NDPS Act"},
    {"brand_name": "Fentanyl Patch", "generic_name": "Fentanyl", "active_ingredients": "Fentanyl 25mcg/hr", "strength": "25 mcg/hr", "dosage_form": "Transdermal Patch", "manufacturer": "Various", "classification": "restricted", "schedule": "schedule_x", "aliases": ["fentanyl", "fentanyl patch", "durogesic"], "source": "CDSCO Schedule X / NDPS Act"},
    {"brand_name": "Oxycodone 10", "generic_name": "Oxycodone", "active_ingredients": "Oxycodone 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "restricted", "schedule": "schedule_x", "aliases": ["oxycodone", "oxycontin"], "source": "CDSCO Schedule X / NDPS Act"},
    {"brand_name": "Amphetamine", "generic_name": "Amphetamine", "active_ingredients": "Amphetamine", "strength": "Various", "dosage_form": "Tablet", "manufacturer": "N/A", "classification": "restricted", "schedule": "schedule_x", "aliases": ["amphetamine", "adderall"], "source": "CDSCO Schedule X / NDPS Act"},
    {"brand_name": "Ritalin 10", "generic_name": "Methylphenidate", "active_ingredients": "Methylphenidate 10mg", "strength": "10 mg", "dosage_form": "Tablet", "manufacturer": "Novartis", "classification": "restricted", "schedule": "schedule_x", "aliases": ["ritalin", "methylphenidate", "concerta"], "source": "CDSCO Schedule X / NDPS Act"},
    {"brand_name": "Ketamine", "generic_name": "Ketamine", "active_ingredients": "Ketamine Hydrochloride", "strength": "Various", "dosage_form": "Injection", "manufacturer": "Various", "classification": "restricted", "schedule": "schedule_x", "aliases": ["ketamine", "ketalar"], "source": "CDSCO Schedule X / NDPS Act"},
    {"brand_name": "Pentazocine", "generic_name": "Pentazocine", "active_ingredients": "Pentazocine 25mg", "strength": "25 mg", "dosage_form": "Tablet", "manufacturer": "Various", "classification": "restricted", "schedule": "schedule_x", "aliases": ["pentazocine", "fortwin"], "source": "CDSCO Schedule X / NDPS Act"},
    {"brand_name": "Pethidine", "generic_name": "Pethidine", "active_ingredients": "Pethidine Hydrochloride 50mg", "strength": "50 mg", "dosage_form": "Injection", "manufacturer": "Various", "classification": "restricted", "schedule": "schedule_x", "aliases": ["pethidine", "meperidine", "demerol"], "source": "CDSCO Schedule X / NDPS Act"},
    {"brand_name": "Buprenorphine", "generic_name": "Buprenorphine", "active_ingredients": "Buprenorphine 0.3mg", "strength": "0.3 mg", "dosage_form": "Injection/Sublingual", "manufacturer": "Various", "classification": "restricted", "schedule": "schedule_x", "aliases": ["buprenorphine", "suboxone", "subutex", "temgesic"], "source": "CDSCO Schedule X / NDPS Act"},
    {"brand_name": "Thiopentone", "generic_name": "Thiopentone", "active_ingredients": "Thiopentone Sodium 500mg", "strength": "500 mg", "dosage_form": "Injection", "manufacturer": "Various", "classification": "restricted", "schedule": "schedule_x", "aliases": ["thiopentone", "pentothal", "thiopental"], "source": "CDSCO Schedule X / NDPS Act"},
]


def _normalize(text: str) -> str:
    """Normalize search text: lowercase, strip, remove extra spaces."""
    return " ".join(text.lower().strip().split())


def _similarity_score(query: str, target: str) -> float:
    """Simple similarity score: substring match + character overlap."""
    q = _normalize(query)
    t = _normalize(target)
    if not q or not t:
        return 0.0
    if q == t:
        return 1.0
    if q in t or t in q:
        return 0.9
    # Character overlap ratio
    q_chars = set(q.replace(" ", ""))
    t_chars = set(t.replace(" ", ""))
    if not q_chars:
        return 0.0
    overlap = len(q_chars & t_chars) / max(len(q_chars), len(t_chars))
    return overlap * 0.7


async def search_medicines(query: str, db: AsyncSession, limit: int = 20) -> list:
    """Fast FTS5 search across 246k+ Indian medicines with clean prefix fallback."""
    from sqlalchemy import text

    q = _normalize(query)
    if not q:
        return []

    tokens = [t for t in "".join(c if c.isalnum() else " " for c in q).split() if t]
    if tokens:
        fts_query = " ".join(f"{tok}*" for tok in tokens)
        sql = text("""
            SELECT m.id
            FROM medicines_fts f
            JOIN medicines m ON m.id = f.medicine_id
            WHERE f.medicines_fts MATCH :fts_query AND m.status = 'ACTIVE'
            ORDER BY bm25(medicines_fts), m.brand_name ASC
            LIMIT :limit
        """)
        id_rows = [r[0] for r in (await db.execute(sql, {"fts_query": fts_query, "limit": limit})).fetchall()]
        if id_rows:
            meds_res = await db.execute(select(Medicine).where(Medicine.id.in_(id_rows)))
            med_by_id = {m.id: m for m in meds_res.scalars().all()}
            return [med_by_id[mid] for mid in id_rows if mid in med_by_id]

    stmt = (
        select(Medicine)
        .where(
            Medicine.status == MedicineStatus.ACTIVE,
            or_(
                func.lower(Medicine.brand_name).contains(q),
                func.lower(Medicine.generic_name).contains(q),
                func.lower(Medicine.active_ingredients).contains(q),
            ),
        )
        .limit(limit)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def seed_medicines(db: AsyncSession) -> int:
    """Populate the medicines table from the authoritative seed database."""
    existing = await db.execute(select(func.count()).select_from(Medicine))
    count = existing.scalar() or 0
    if count > 0:
        return count  # Already seeded

    for entry in MEDICINE_DATABASE:
        med = Medicine(
            brand_name=entry["brand_name"],
            generic_name=entry["generic_name"],
            active_ingredients=entry["active_ingredients"],
            strength=entry["strength"],
            dosage_form=entry["dosage_form"],
            manufacturer=entry.get("manufacturer"),
            regulatory_classification=RegulatoryClassification(entry["classification"]),
            schedule_category=ScheduleCategory(entry["schedule"]),
            requires_prescription=entry["classification"] in ("prescription_required", "restricted"),
            is_restricted=entry["classification"] == "restricted",
            search_aliases=json.dumps(entry.get("aliases", [])),
            status=MedicineStatus.ACTIVE,
            classification_source=entry.get("source"),
            last_verified_at=datetime.now(timezone.utc),
        )
        db.add(med)

    await db.commit()
    return len(MEDICINE_DATABASE)
