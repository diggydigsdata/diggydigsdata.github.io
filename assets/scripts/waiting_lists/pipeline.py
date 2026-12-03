# --------- DATA CLEANING PIPELINE -------- #

# ---------------------------------- IMPORTS ----------------------------------
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

# ----------------------- ANALYSIS WINDOWS ------------------------- #

PRE_TRANSITION_START = pd.Timestamp("2018-09-30")
PRE_TRANSITION_END = pd.Timestamp("2023-09-30")
TRANSITION_START = pd.Timestamp("2023-12-31")
TRANSITION_END = pd.Timestamp("2025-06-30")
ENCOMPASS_START = pd.Timestamp("2025-09-30")

# Define standard trusts and required bands for cross-period comparisons
STANDARD_TRUSTS = ["Belfast", "Northern", "South Eastern", "Southern", "Western"]

REQUIRED_BANDS_BY_DOMAIN = {
    "diagnostic": ["0-6", "6-13", "13-26", "26-52", "52-78", "78+"],
    "inpatients_day": [
        "0-6",
        "6-13",
        "13-26",
        "26-52",
        "52-65",
        "65-78",
        "78-91",
        "91-104",
        "104+",
    ],
    "outpatients": [
        "0-6",
        "6-13",
        "13-26",
        "26-52",
        "52-65",
        "65-78",
        "78-91",
        "91-104",
        "104+",
    ],
}

WAIT_BAND_TABLES = [
    "diagnostic_pre_encompass",
    "diagnostic_encompass",
    "inpatients_day_pre_encompass",
    "inpatients_day_encompass",
    "outpatients_pre_encompass",
    "outpatients_encompass",
]

SUMMARY_TABLES = [
    "inpatients_day_summary",
    "inpatients_day_spec_summary",
    "outpatients_summary",
    "outpatients_spec_summary",
]

EXPORT_DOMAIN_FACT_TABLES = True

TARGETS_COLUMN_NAME = "targets_column"
GROUPED_WAIT_BAND_SORT_COLUMN = "grouped_wait_band_sort"
WAIT_BAND_KEY_COLUMN = "wait_band_key"

TRUST_GEO_LOOKUP = {
    "Belfast": {
        "trust_geo_code": "BHSCT",
        "trust_geo_name": "Belfast Health and Social Care Trust",
    },
    "Northern": {
        "trust_geo_code": "NHSCT",
        "trust_geo_name": "Northern Health and Social Care Trust",
    },
    "South Eastern": {
        "trust_geo_code": "SEHSCT",
        "trust_geo_name": "South Eastern Health and Social Care Trust",
    },
    "Southern": {
        "trust_geo_code": "SHSCT",
        "trust_geo_name": "Southern Health and Social Care Trust",
    },
    "Western": {
        "trust_geo_code": "WHSCT",
        "trust_geo_name": "Western Health and Social Care Trust",
    },
}


# ---------------------------------- #
#           GLOBAL PARAMETERS        #
# ---------------------------------- #

GRAIN_COLS_DIAGNOSTIC = [
    "quarter_ending",
    "hsc_trust",
    "diagnostic_service",
    "category",
]

GRAIN_COLS_INPATIENT = [
    "management",
    "quarter_ending",
    "hsc_trust",
    "specialty",
    "programme_of_care",
]

GRAIN_COLS_OUTPATIENT = [
    "quarter_ending",
    "hsc_trust",
    "specialty",
    "programme_of_care",
]

GRAIN_COLS_INPATIENT_SUMMARY = ["quarter_ending"]

GRAIN_COLS_INPATIENT_SPEC_SUMMARY = ["quarter_ending", "hsc_trust", "specialty"]

GRAIN_COLS_OUTPATIENT_SUMMARY = ["quarter_ending"]

GRAIN_COLS_OUTPATIENT_SPEC_SUMMARY = ["quarter_ending", "hsc_trust", "specialty"]

GRAIN_COLS = {
    "diagnostic_pre_encompass": GRAIN_COLS_DIAGNOSTIC,
    "diagnostic_encompass": GRAIN_COLS_DIAGNOSTIC,
    "inpatients_day_pre_encompass": GRAIN_COLS_INPATIENT,
    "inpatients_day_encompass": GRAIN_COLS_INPATIENT,
    "outpatients_pre_encompass": GRAIN_COLS_OUTPATIENT,
    "outpatients_encompass": GRAIN_COLS_OUTPATIENT,
    "inpatients_day_summary": GRAIN_COLS_INPATIENT_SUMMARY,
    "inpatients_day_spec_summary": GRAIN_COLS_INPATIENT_SPEC_SUMMARY,
    "outpatients_summary": GRAIN_COLS_OUTPATIENT_SUMMARY,
    "outpatients_spec_summary": GRAIN_COLS_OUTPATIENT_SPEC_SUMMARY,
}

REDUNDANT_BY_TABLE = {
    "diagnostic_pre_encompass": ["Total", "> 26 weeks (Pre 01/09/2018)"],
    "diagnostic_encompass": ["Total"],
    "inpatients_day_pre_encompass": [
        "Total",
        "> 26 weeks",
        "> 26-30 weeks",
        "> 30 weeks",
        "> 30-36 weeks",
        "> 26 - 36 weeks",
        "> 36 weeks",
    ],
    "inpatients_day_encompass": ["Total"],
    "inpatients_day_summary": ["Data Source"],
    "inpatients_day_spec_summary": ["Data Source"],
    "outpatients_pre_encompass": [
        "Total Waiting",
        ">9 - 13 Wks",
        ">13 - 26 Wks",
        ">18 Wks",
        ">26 Wks",
    ],
    "outpatients_encompass": [
        "Total Waiting",
        ">9 - 13 Wks",
        ">13 - 26 Wks",
        ">18 Wks",
        ">26 Wks",
    ],
}

STRING_COLUMNS = [
    "hsc_trust",
    "specialty",
    "diagnostic_service",
    "category",
    "management",
    "programme_of_care",
]

# ------------------------------------- #
#               MAPPINGS                #
# ------------------------------------- #

WAIT_BANDS_RENAME_MAP = {
    # common across inpatients & diagnostics
    "0 - 6 weeks": "w_0_6",
    "> 6 - 9 weeks": "w_6_9",
    "> 9 - 13 weeks": "w_9_13",
    "> 13 - 21 weeks": "w_13_21",
    "> 21 - 26 weeks": "w_21_26",
    "> 26 - 36 weeks": "w_26_36",
    "> 36 - 52 weeks": "w_36_52",
    "> 52 - 65 weeks": "w_52_65",
    "> 65 - 78 weeks": "w_65_78",
    "> 78 weeks": "w_78_plus",
    # inpatients only
    "> 6 - 13 weeks": "w_6_13",
    "> 26-52 weeks": "w_26_52",
    "> 78 - 91 weeks": "w_78_91",
    "> 91 - 104 weeks": "w_91_104",
    "> 104 weeks": "w_104_plus",
    # outpatients only
    "0 - 6 Wks": "w_0_6",
    ">6 - 9 Wks": "w_6_9",
    ">9 - 12 Wks": "w_9_12",
    ">12 - 15 Wks": "w_12_15",
    ">15 - 18 Wks": "w_15_18",
    ">18 - 26 Wks": "w_18_26",
    ">26 - 39 Wks": "w_26_39",
    ">39 - 52 Wks": "w_39_52",
    ">52 - 65 Wks": "w_52_65",
    ">65 - 78 Wks": "w_65_78",
    ">78 - 91 Wks": "w_78_91",
    ">91 - 104 Wks": "w_91_104",
    ">104 Wks": "w_104_plus",
}

# I won't use these groupings until AFTER MELTING
GROUPED_WAIT_BAND_MAP = {
    "w_0_6": "0-6",
    "w_6_9": "6-13",
    "w_9_13": "6-13",
    "w_6_13": "6-13",
    "w_9_12": "6-13",
    "w_12_15": "13-26",
    "w_15_18": "13-26",
    "w_13_21": "13-26",
    "w_21_26": "13-26",
    "w_18_26": "13-26",
    "w_26_36": "26-52",
    "w_36_52": "26-52",
    "w_26_39": "26-52",
    "w_39_52": "26-52",
    "w_26_52": "26-52",
    "w_52_65": "52-65",
    "w_65_78": "65-78",
    "w_78_91": "78-91",
    "w_91_104": "91-104",
    "w_104_plus": "104+",
    "w_78_plus": "78+",
}

DIAGNOSTIC_BAND_SPECS = [  # needed for interpolated median
    ("w_0_6", 0.0, 6.0),
    ("w_6_9", 6.0, 9.0),
    ("w_9_13", 9.0, 13.0),
    ("w_13_21", 13.0, 21.0),
    ("w_21_26", 21.0, 26.0),
    ("w_26_36", 26.0, 36.0),
    ("w_36_52", 36.0, 52.0),
    ("w_52_65", 52.0, 65.0),
    ("w_65_78", 65.0, 78.0),
    ("w_78_plus", 78.0, None),  # open-ended
]

INPATIENT_BAND_SPECS = [
    ("w_0_6", 0.0, 6.0),
    ("w_6_9", 6.0, 9.0),
    ("w_9_13", 9.0, 13.0),
    ("w_6_13", 6.0, 13.0),
    ("w_13_21", 13.0, 21.0),
    ("w_21_26", 21.0, 26.0),
    ("w_26_36", 26.0, 36.0),
    ("w_36_52", 36.0, 52.0),
    ("w_26_52", 26.0, 52.0),
    ("w_52_65", 52.0, 65.0),
    ("w_65_78", 65.0, 78.0),
    ("w_78_91", 78.0, 91.0),
    ("w_91_104", 91.0, 104.0),
    ("w_104_plus", 104.0, None),
    ("w_78_plus", 78.0, None),
]

OUTPATIENT_BAND_SPECS = [
    ("w_0_6", 0.0, 6.0),
    ("w_6_9", 6.0, 9.0),
    ("w_9_12", 9.0, 12.0),
    ("w_12_15", 12.0, 15.0),
    ("w_15_18", 15.0, 18.0),
    ("w_18_26", 18.0, 26.0),
    ("w_26_39", 26.0, 39.0),
    ("w_39_52", 39.0, 52.0),
    ("w_52_65", 52.0, 65.0),
    ("w_65_78", 65.0, 78.0),
    ("w_78_91", 78.0, 91.0),
    ("w_91_104", 91.0, 104.0),
    ("w_104_plus", 104.0, None),
]

SUMMARY_COLUMN_RENAME_MAP = {
    "no_of_patients_waiting": "unseen_patients",
    "median_weeks": "median_weeks",
    "95th_percentile_weeks": "p95_weeks",
    "95th_percentile": "p95_weeks",
}

ACRONYMS = {
    # common medical/diagnostic acronyms seen in these datasets
    "EEG",
    "ENT",
    "CT",
    "MRI",
    "PET",
    "ECG",
    "BP",
    "GP",
    "ERCP",
    "TTE",
    "TOE",
    "PDI",
    "SNIP",
    "SNIFF",
    "VEP",
    "VEPS",
    "SEP",
    "SEPS",
    "MSLT",
    "FEV",
    "FENO",
    "PEF",
    "XRAY",
    "XRAYS",
    "X-RAY",
    "X-RAYS",
}

ACRONYM_RESTORE_PATTERN = re.compile(
    r"\b("
    + "|".join(sorted((re.escape(a.title()) for a in ACRONYMS), key=len, reverse=True))
    + r")\b"
)

# Category canonicalisation
CATEGORY_MAP = {
    "Physiological Measurements": "Physiological Measurement",
    "Physiological Measurement": "Physiological Measurement",
    "Imaging": "Imaging",
    "Endoscopy": "Endoscopy",
}

# Programme of care canonicalisation
PROGRAMME_MAP = {
    "(Blank)": np.nan,
    "Blank": np.nan,
    "Unassigned": np.nan,
    "None": np.nan,
    "Nan": np.nan,
}

# Management canonicalisation
MANAGEMENT_MAP = {
    "Day Admit": "Day Case",
    "Daycase": "Day Case",
}

DIAGNOSTIC_SERVICE_MAP = {
    # X-ray variants
    "Plain Film Xrays": "Plain Film X-Rays",
    "Plain Film X-Rays": "Plain Film X-Rays",
    "Plain Film xrays": "Plain Film X-Rays",
    # ERCP dash spacing variants
    "Endoscopic Retrograde Cholangio - Pancreatography (Ercp)": "Endoscopic Retrograde Cholangio-Pancreatography (ERCP)",
    "Endoscopic Retrograde Cholangio-Pancreatography (Ercp)": "Endoscopic Retrograde Cholangio-Pancreatography (ERCP)",
    "Endoscopic Retrograde Cholangio-Pancreatography (ERCP)": "Endoscopic Retrograde Cholangio-Pancreatography (ERCP)",
    # CT variants
    "Cardiac Ct": "Computerised Tomography - Cardiac",
    "Ct Colonoscopy": "Computerised Tomography - Colonoscopy",
    # Inc.Flow vs Inc. Flow variants
    "Spirometry Inc.Flow Volume Curves": "Spirometry Inc. Flow Volume Curves",
    "Spirometry Inc. Flow Volume Curves": "Spirometry Inc. Flow Volume Curves",
    # Fix common typo if it appears
    "Fluroscopy": "Fluoroscopy",
}

INPATIENTS_SPECIALTY_SIMPLIFICATION_MAP = {
    "Orthopaedics": "Trauma & Orthopaedics",
    "Fractures": "Trauma & Orthopaedics",
    "Trauma Surgery": "Trauma & Orthopaedics",
    "Paediatric Orthopaedic Surgery": "Trauma & Orthopaedics",
    "Ear,Nose,&Throat (ENT)": "ENT & Audiology",
    "Paediatric Ear,Nose,&Throat (ENT)": "ENT & Audiology",
    "Ophthalmology": "Ophthalmology",
    "Ophthalmology - Macular": "Ophthalmology",
    "Ophthalmology - Cataracts": "Ophthalmology",
    "General Surgery": "General Surgery",
    "Breast Surgery": "General Surgery",
    "Vascular Surgery": "General Surgery",
    "Colorectal Surgery": "General Surgery",
    "Upper Gastrointestinal Surgery": "General Surgery",
    "Hepatobiliary and Pancreatic Surgery": "General Surgery",
    "Endocrine Surgery": "General Surgery",
    "Thoracic Surgery": "General Surgery",
    "Plastic Surgery": "General Surgery",
    "Transplant & Nephrology Surgery": "General Surgery",
    "Cardiology": "Cardiac & Respiratory",
    "Cardiac Surgery": "Cardiac & Respiratory",
    "Respiratory": "Cardiac & Respiratory",
    "Sleep Medicine": "Cardiac & Respiratory",
    "Cardiac Rehabilitation": "Cardiac & Respiratory",
    "Neurology": "Neurology & Neuro",
    "Neurosurgery": "Neurology & Neuro",
    "Clinical Neurophysiology": "Neurology & Neuro",
    "Paediatric Neurosurgery": "Neurology & Neuro",
    "Paediatric Neurology": "Neurology & Neuro",
    "Stroke Medicine": "Neurology & Neuro",
    "Urology": "Urology",
    "Genito-Urinary": "Urology",
    "Community Urology": "Urology",
    "Paediatric Urology": "Urology",
    "Paediatric Surgery": "Paediatrics",
    "Paediatric Medicine": "Paediatrics",
    "Paediatric Allergy and Immunology": "Paediatrics",
    "Paediatric Plastic Surgery": "Paediatrics",
    "Paediatric Medical Oncology": "Paediatrics",
    "Paediatric Haematology": "Paediatrics",
    "Paediatric Rheumatology": "Paediatrics",
    "Paediatric Cardiology": "Paediatrics",
    "Paediatric Gastroenterology": "Paediatrics",
    "Children's Health Care Services": "Paediatrics",
    "Paediatric Respiratory": "Paediatrics",
    "Paediatric Nephrology": "Paediatrics",
    "Paediatric Clinical Oncology": "Paediatrics",
    "Paediatric Infectious Disease": "Paediatrics",
    "Paediatric Hepatology": "Paediatrics",
    "Gastroenterology": "Internal Medicine",
    "General Medicine": "Internal Medicine",
    "Care of the Elderly": "Internal Medicine",
    "Hepatology": "Internal Medicine",
    "Dialysis": "Internal Medicine",
    "Immunology": "Internal Medicine",
    "Nephrology": "Internal Medicine",
    "Infectious Diseases": "Internal Medicine",
    "Endocrinology": "Internal Medicine",
    "Acute Medicine": "Internal Medicine",
    "Diabetes": "Internal Medicine",
    "Inclusion Health": "Internal Medicine",
    "Rheumatology": "Internal Medicine",
    "Dermatology": "Internal Medicine",
    "Clinical Oncology": "Oncology & Haematology",
    "Medical Oncology": "Oncology & Haematology",
    "Haematology": "Oncology & Haematology",
    "Haematology - Haemophilia/Thrombosis": "Oncology & Haematology",
    "Gynaecological Oncology": "Oncology & Haematology",
    "Dentistry": "Dental & Oral",
    "Oral Surgery": "Dental & Oral",
    "Oral and Maxillofacial Surgery": "Dental & Oral",
    "Paediatric Dentistry": "Dental & Oral",
    "Gynaecology": "Womens & Maternity",
    "Pain Management": "Specialist Support",
    "Palliative Medicine": "Specialist Support",
    "Radiology": "Specialist Support",
    "Interventional Radiology": "Specialist Support",
    "Pre-op Assessment": "Specialist Support",
    "Anaesthetics": "Specialist Support",
    "Day Services": "Specialist Support",
    "Covid-19": "Specialist Support",
    "Emergency Medicine": "Specialist Support",
    "MDT Diabetic Foot - Vascular": "Specialist Support",
    "Community Bedded": "Specialist Support",
}

OUTPATIENTS_SPECIALTY_SIMPLIFICATION_MAP = {
    "Orthopaedics": "Trauma & Orthopaedics",
    "Fractures": "Trauma & Orthopaedics",
    "Paediatric Orthopaedic Surgery": "Trauma & Orthopaedics",
    "ENT": "ENT & Audiology",
    "Audiology (ENT)": "ENT & Audiology",
    "Paediatric Ear,Nose,&Throat (ENT)": "ENT & Audiology",
    "Paediatric Audiological Medicine": "ENT & Audiology",
    "Ophthalmology": "Ophthalmology",
    "Ophthalmology - Macular": "Ophthalmology",
    "Paediatric Ophthalmology": "Ophthalmology",
    "General Surgery": "General Surgery",
    "Breast Surgery": "General Surgery",
    "Colorectal Surgery": "General Surgery",
    "Vascular Surgery": "General Surgery",
    "Oral and Maxillofacial Surgery": "General Surgery",
    "Oral Surgery": "General Surgery",
    "Plastic Surgery": "General Surgery",
    "Hepatobiliary and Pancreatic Surgery": "General Surgery",
    "Gynaecological Oncology": "General Surgery",
    "Cardiology": "Cardiac & Respiratory",
    "Cardiac Surgery": "Cardiac & Respiratory",
    "Cardiac Rehabilitation": "Cardiac & Respiratory",
    "Respiratory": "Cardiac & Respiratory",
    "Thoracic Surgery": "Cardiac & Respiratory",
    "Paediatric Cardiology": "Cardiac & Respiratory",
    "Paediatric Respiratory": "Cardiac & Respiratory",
    "Neurology": "Neurology & Neuro",
    "Neurosurgery": "Neurology & Neuro",
    "Paediatric Neurology": "Neurology & Neuro",
    "Paediatric Neurosurgery": "Neurology & Neuro",
    "Stroke Medicine": "Neurology & Neuro",
    "Paediatric Neurodisability": "Neurology & Neuro",
    "Urology": "Urology",
    "Paediatric Urology": "Urology",
    "Paediatrics": "Paediatrics",
    "Community Paediatrics": "Paediatrics",
    "Paediatric Medicine": "Paediatrics",
    "Paediatric Surgery": "Paediatrics",
    "Paediatric Allergy and Immunology": "Paediatrics",
    "Paediatric Cystic Fibrosis": "Paediatrics",
    "Paediatric Diabetes": "Paediatrics",
    "Paediatric Dermatology": "Paediatrics",
    "Paediatric Endocrinology": "Paediatrics",
    "Paediatric Epilepsy": "Paediatrics",
    "Paediatric Gastroenterology": "Paediatrics",
    "Paediatric Haematology": "Paediatrics",
    "Paediatric Infectious Disease": "Paediatrics",
    "Paediatric Inherited Metabolic Medicine": "Paediatrics",
    "Paediatric Medical Oncology": "Paediatrics",
    "Paediatric Nephrology": "Paediatrics",
    "Paediatric Plastic Surgery": "Paediatrics",
    "Paediatric Rheumatology": "Paediatrics",
    "General Medicine": "Internal Medicine",
    "Acute Medicine": "Internal Medicine",
    "Care of the Elderly": "Internal Medicine",
    "Gastroenterology": "Internal Medicine",
    "Hepatology": "Internal Medicine",
    "Endocrinology": "Internal Medicine",
    "Dermatology": "Internal Medicine",
    "Diabetes": "Internal Medicine",
    "Nephrology": "Internal Medicine",
    "Rheumatology": "Internal Medicine",
    "Immunology": "Internal Medicine",
    "Infectious Diseases": "Internal Medicine",
    "Genetics": "Internal Medicine",
    "Learning Disability": "Internal Medicine",
    "Rehabilitation Medicine": "Internal Medicine",
    "Adult Cystic Fibrosis": "Internal Medicine",
    "Allergy": "Internal Medicine",
    "Anticoagulation": "Internal Medicine",
    "Neonatology": "Internal Medicine",
    "Clinical Oncology": "Oncology & Haematology",
    "Medical Oncology": "Oncology & Haematology",
    "Haematology": "Oncology & Haematology",
    "Haematology - Haemophilia/Thrombosis": "Oncology & Haematology",
    "Dentistry": "Dental & Oral",
    "Orthodontics": "Dental & Oral",
    "Restorative Dentistry": "Dental & Oral",
    "Special Care Dentistry": "Dental & Oral",
    "Paediatric Dentistry": "Dental & Oral",
    "Oral Medicine": "Dental & Oral",
    "Gynaecology": "Womens & Maternity",
    "Reproductive Medicine": "Womens & Maternity",
    "Pain Management": "Specialist Support",
    "Palliative Medicine": "Specialist Support",
    "Pathology": "Specialist Support",
    "Radiology": "Specialist Support",
    "Anaesthetics": "Specialist Support",
}

CANONICAL_SPECIALTY_GROUPS = [
    "Cardiac & Respiratory",
    "Dental & Oral",
    "ENT & Audiology",
    "General Surgery",
    "Internal Medicine",
    "Mental Health, Learning Disability & Psychiatry",
    "Neurology & Neuro",
    "Oncology & Haematology",
    "Ophthalmology",
    "Paediatrics",
    "Specialist Support",
    "Trauma & Orthopaedics",
    "Urology",
    "Women's Health & Maternity",
]

SPECIALTY_CANONICAL_RENAME_MAP = {
    "Womens & Maternity": "Women's Health & Maternity",
    "Womens Health & Maternity": "Women's Health & Maternity",
    "Women'S Health & Maternity": "Women's Health & Maternity",
    "Geriatric Medicine": "Internal Medicine",
    "Genito-Urinary": "Urology",
    "Genito-Urinary Medicine": "Urology",
    "Audiological": "ENT & Audiology",
    "Audiological Medicine": "ENT & Audiology",
    "ENT": "ENT & Audiology",
    "T & O Surgery": "Trauma & Orthopaedics",
    "Thoracic Medicine": "Cardiac & Respiratory",
    "Haematology (Clinical)": "Oncology & Haematology",
    "Old Age Psychiatry": "Mental Health, Learning Disability & Psychiatry",
    "Child & Adolescent Psychiatry": "Mental Health, Learning Disability & Psychiatry",
    "Learning Disability": "Mental Health, Learning Disability & Psychiatry",
    "Mental Health": "Mental Health, Learning Disability & Psychiatry",
    "Dementia": "Mental Health, Learning Disability & Psychiatry",
    "Obstetrics": "Women's Health & Maternity",
    "Reproductive Medicine": "Women's Health & Maternity",
    "Clinical Genetics": "Specialist Support",
    "Chemical Pathology": "Specialist Support",
    "Joint Consultant Clinics": "Specialist Support",
    "GP Other": "Specialist Support",
    "Other": "Specialist Support",
    "Accident & Emergency": "Specialist Support",
    "Rehabilitation": "Trauma & Orthopaedics",
    "Clinical Neuro-Physiology": "Neurology & Neuro",
    "Dental Medicine Specialties": "Dental & Oral",
}

SPECIALTY_MISSING_TOKENS = {
    "(blank)",
    "blank",
    "none",
    "nan",
    "nat",
    "n/a",
    "na",
}

# =========================================================
#                   FUNCTIONS:
# Contents:
#     1. DECISION LOG
#     2. CLEANING
#     3. NORMALISATION
#     4. TRANSFORMATION
# 5.
# =========================================================

# ============================
#         1. DECISION LOG
# ============================
decision_log = []  # note that unlike the parameters above, decision_log is mutable so that's why I have not made it all caps


def log_decision(
    step,
    dataset,
    decision,
    rationale,
    rule=None,
    before_rows=None,
    after_rows=None,
    rows_removed=None,
    columns_removed=None,
    evidence=None,
):
    decision_log.append(
        {
            "logged_at_utc": pd.Timestamp.now(tz="UTC"),
            "step": step,
            "dataset": dataset,
            "decision": decision,
            "rationale": rationale,
            "rule": rule,
            "before_rows": before_rows,
            "after_rows": after_rows,
            "rows_removed": rows_removed,
            "columns_removed": columns_removed,
            "evidence": evidence,
        }
    )


def get_decision_log():
    return pd.DataFrame(decision_log)


# ----------------------------- #
# 2. CLEANING AND NORMALISATION
# ----------------------------- #
def verify_redundant_by_table(
    raw_tables: dict[str, pd.DataFrame], redundant_by_table: dict[str, list[str]]
) -> pd.DataFrame:
    """
    Verify that all redundant columns are actually present in the given dataframes.

    Parameters
    ----------
    raw_tables : dict
        A dictionary where the keys are the table names and the values are the pandas DataFrames.
    redundant_by_table : dict
        A dictionary where the keys are the table names and the values are the lists of redundant columns.

    Returns
    -------
    pd.DataFrame
        A pandas DataFrame with the following columns:
        - table: the name of the table (str)
        - n_rows: the number of rows in the table (int)
        - n_cols: the number of columns in the table (int)
        - drop_expected: the list of columns that are expected to be dropped (list[str])
        - drop_present: the list of columns that are present in the table (list[str])
        - drop_missing: the list of columns that are expected to be dropped but are not present in the table (list[str])
        - wait_cols_kept: the list of wait columns that are kept in the table (list[str])
    """
    report = []

    for name, df in raw_tables.items():
        expected_drop = redundant_by_table.get(name, [])
        present_drop = [c for c in expected_drop if c in df.columns]
        missing_drop = [c for c in expected_drop if c not in df.columns]

        # wait columns are columns that have "week" or "wks" in their names
        wait_cols = [
            c
            for c in df.columns
            if ("week" in str(c).lower() or "wks" in str(c).lower())
        ]
        keep_wait_cols = [c for c in wait_cols if c not in present_drop]

        report.append(
            {
                "table": name,
                "n_rows": len(df),
                "n_cols": df.shape[1],
                "drop_expected": expected_drop,
                "drop_present": present_drop,
                "drop_missing": missing_drop,
                "wait_cols_kept": keep_wait_cols,
            }
        )

    return pd.DataFrame(report)


# drop redundant columns
def drop_redundant_columns(df: pd.DataFrame, df_name: str) -> pd.DataFrame:
    """
    Drop redundant columns from a given DataFrame based on the rules defined in REDUNDANT_BY_TABLE.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to drop columns from.
    df_name : str
        The name of the DataFrame.

    Returns
    -------
    pd.DataFrame
        The DataFrame with redundant columns dropped.

    Notes
    -----
    The rules for dropping columns are defined in REDUNDANT_BY_TABLE.
    This function removes derived columns and cumulative columns (e.g. > 26 rather than 13 - 26) to prevent double-counting before melt.
    """
    out = df.copy()
    cols_to_drop = [c for c in REDUNDANT_BY_TABLE.get(df_name, []) if c in out.columns]
    out = out.drop(columns=cols_to_drop, errors="ignore")
    log_decision(
        step="drop_redundant_columns",
        dataset=df_name,
        decision="Dropped redundant columns",
        rationale="Removing derived columns and cumulative columns (e.g. > 26 rather than 13 - 26) to prevent double-counting before melt",
        rule="REDUNDANT_BY_TABLE",
        columns_removed=" | ".join(cols_to_drop) if cols_to_drop else None,
    )
    return out


# standardise column names. i am excluding the wait bands, which i will be melting into long format and which are going to be a pain to standardise with regex because of the wide variety of formats they are in. i will just make a mapping for them as i want to group some of them anyway.


def clean_colnames(s: str) -> str:
    """
    Clean a column name string by stripping, lowercasing, replacing whitespace with underscores, and dropping punctuation except underscores.

    Parameters
    ----------
    s : str
        The column name string to clean.

    Returns
    -------
    str
        The cleaned column name string.
    """
    # strip leading and trailing whitespace
    s = str(s).strip()
    # lowercase
    s = s.lower()
    # replace whitespace with underscore
    s = re.sub(r"\s+", "_", s)
    # drop punctuation except underscore
    s = re.sub(r"[^\w_]", "", s)
    return s


def standardise_column_names(df: pd.DataFrame, df_name: str) -> pd.DataFrame:
    """
    Standardise the column names in a given DataFrame based on the rules defined in GRAIN_COLS.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to standardise column names in.
    df_name : str
        The name of the DataFrame.

    Returns
    -------
    pd.DataFrame
        The DataFrame with standardised column names.

    Raises
    ------
    ValueError
        If any of the expected grain columns are missing after renaming.

    Notes
    ----
    The rules for standardising column names are defined in GRAIN_COLS.
    This function standardises the column names by stripping, lowercasing, replacing whitespace with underscores, and dropping punctuation except underscores.
    The function also checks for any missing expected grain columns after renaming and raises a ValueError if any are found.
    """
    out = df.copy()
    expected_grain = GRAIN_COLS.get(df_name, [])
    expected_set = set(expected_grain)

    rename_map = {}
    for col in out.columns:
        cleaned = clean_colnames(col)
        if cleaned in expected_set:
            rename_map[col] = cleaned

    out = out.rename(columns=rename_map)

    if expected_grain:
        missing = expected_set - set(out.columns)
        if missing:
            raise ValueError(
                f"{df_name}: Missing expected grain columns after renaming: {missing}"
            )

    return out


# ------------------- FIX DATES ---------------------- #
def date_fixer(df: pd.DataFrame, df_name: str) -> pd.DataFrame:
    """
    Fixes date format in quarter_ending column.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to fix dates in.
    df_name : str
        The name of the DataFrame.

    Returns
    -------
    pd.DataFrame
        The DataFrame with fixed dates.

    Raises
    ------
    ValueError
        If any of the expected grain columns are missing after renaming.

    Notes
    ----
    The function first strips any whitespace and punctuation from the date strings, then converts them to datetime objects using pandas' built-in parser. Finally, it converts the datetime objects back to period objects, which are the desired format for the quarter_ending column.

    If any invalid dates are found, a warning is printed.
    """
    out = df.copy()
    if "quarter_ending" not in out.columns:
        return out
    else:
        out["quarter_ending"] = (
            out["quarter_ending"]
            .astype("string")
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

        out["quarter_ending"] = pd.to_datetime(
            out["quarter_ending"], dayfirst=True, errors="coerce"
        )  # first try to parse with pandas' built-in parser, which can handle a wide variety of formats. any values that can't be parsed will be set to NaT (pandas' equivalent of NaN for datetime)

        # Normalize to quarter-end date at midnight so equality filters
        # match constants like ENCOMPASS_START = 2025-09-30.
        out["quarter_ending"] = (
            out["quarter_ending"]
            .dt.to_period("Q")
            .dt.to_timestamp(how="end")
            .dt.normalize()
        )

    bad_dates = int(out["quarter_ending"].isna().sum())

    if bad_dates > 0:
        log_decision(
            step="date_fixer",
            dataset=df_name,
            decision="Invalid dates coerced to NaT",
            rationale="Date parsing with dayfirst=True",
            evidence=f"bad_dates={bad_dates}",
        )
    return out


def drop_legacy_diagnostics(df: pd.DataFrame, df_name: str) -> pd.DataFrame:
    """
    Drops rows from the given DataFrame that have a quarter_ending date
    earlier than the given cutoff date (2018-09-30). Therefore, this excludes rows that used the legacy metric of > 26 weeks

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to drop rows from.
    df_name : str
        The name of the DataFrame.

    Returns
    -------
    pd.DataFrame
        The DataFrame with dropped rows.

    Raises
    ------
    ValueError
        If any of the expected grain columns are missing after renaming.

    Notes
    ----
    The function logs a decision in the audit log, including the
    number of rows dropped and the resulting number of rows in the
    DataFrame.
    """
    out = df.copy()
    cutoff = pd.Timestamp("2018-09-30")
    before_rows = len(out)
    out = out[out["quarter_ending"] >= cutoff]
    after_rows = len(out)
    log_decision(
        step="drop_legacy_diagnostics",
        dataset=df_name,
        decision="Dropped pre-cutoff rows",
        rationale="Remove legacy diagnostic period to improve comparability",
        rule="quarter_ending >= 2018-09-30",
        before_rows=before_rows,
        after_rows=after_rows,
        rows_removed=before_rows - after_rows,
    )
    return out


# Remove any rows and columns where all values are NaN
def clean_dupes_and_nans(df: pd.DataFrame, df_name: str) -> pd.DataFrame:
    """
    Drops empty rows and columns, and duplicates from a DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to clean.
    df_name : str
        The name of the DataFrame.

    Returns
    -------
    pd.DataFrame
        The cleaned DataFrame.

    Raises
    ------
    ValueError
        If any of the expected grain columns are missing after renaming.

    Notes
    ----
    The function logs a decision in the audit log, including the number of duplicates removed and the resulting number of rows in the DataFrame. It is important to do this before dropping duplicates - makes the duplicates cleaner as they won't be duplicated empty rows. note that I could use inplace=True throughout this and omit the reassignment and the return statement, but I prefer to be explicit about the fact that the dataframe is being modified in place and returned for chaining.
    """
    out = df.copy()
    out = out.dropna(how="all", axis=0)
    # Preserve the source schema: an entirely blank count column is unknown,
    # not an interval absent from this workbook layout.
    empty_columns = out.columns[out.isna().all()]
    out = out.drop(columns=[c for c in empty_columns if not c.startswith("w_")])
    before_dupes = int(out.duplicated().sum())
    out = out.drop_duplicates()
    after_dupes = int(out.duplicated().sum())
    log_decision(
        step="clean_dupes_and_nans",
        dataset=df_name,
        decision="Dropped empty rows/cols and duplicates",
        rationale="Standard data hygiene",
        evidence=f"dupes_before={before_dupes}; dupes_after={after_dupes}",
    )
    return out


def normalise_xray_spellings(s: pd.Series) -> pd.Series:
    """
    Replace legacy spellings of "X-Rays" and "X-Ray" in a pandas Series with the standardised spellings.

    Parameters
    ----------
    s : pd.Series[str]
        The pandas Series to replace the spellings in.
        The series must contain strings.

    Returns
    -------
    pd.Series[str]
        The pandas Series with the replaced spellings.
        The series contains strings.
    """
    return s.str.replace(r"(?i)\bx[\s-]?rays\b", "X-Rays", regex=True).str.replace(
        r"(?i)\bx[\s-]?ray\b", "X-Ray", regex=True
    )


def restore_acronyms(df: pd.DataFrame) -> pd.DataFrame:
    """
    Restore acronyms in a pandas DataFrame that have been converted to title case by the normalise_dataset function.

    Parameters
    ----------
    df : pd.DataFrame
        The pandas DataFrame to restore acronyms in.

    Returns
    -------
    pd.DataFrame
        The pandas DataFrame with the acronyms restored.

    """
    out = df.copy()
    cols = [c for c in STRING_COLUMNS if c in out.columns]
    for col in cols:
        restored = out[col].astype("string")
        # One vectorized regex pass per column instead of one pass per acronym.
        out[col] = restored.str.replace(
            ACRONYM_RESTORE_PATTERN, lambda m: m.group(0).upper(), regex=True
        )
    return out


def normalise_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalises the string columns in a pandas DataFrame by replacing all whitespace with a single space, stripping any leading or trailing whitespace, and converting to title case (unless the column is 'quarter_ending').

    Parameters
    ----------
    df : pd.DataFrame
        The pandas DataFrame to normalise.

    Returns
    -------
    pd.DataFrame
        The normalised DataFrame.
    """
    out = df.copy()
    # this list comprehension checks which of the columns in cols_to_clean are actually present in the dataframe, and creates a new list of only those columns to clean. this is necessary because the diagnostic dataframes don't have the management, specialty and programme_of_care columns, so I need to make sure I only try to clean the columns that are actually present in each dataframe.
    cols_to_normalise = [col for col in STRING_COLUMNS if col in out.columns]

    for col in cols_to_normalise:
        normalised = (
            out[col]
            .astype(
                "string"
            )  # use pandas string dtype to preserve NaN values, which are converted to "nan" when using astype(str)
            .str.replace(
                r"\s+", " ", regex=True
            )  # this catches all whitespace, including tabs and newlines, and replaces it with a single space
            .str.strip()
        )

        if col != "quarter_ending":
            normalised = normalised.str.title()
        out[col] = normalised
    for col in cols_to_normalise:
        out[col] = out[col].replace(
            [
                "Nan",
                "nan",
                "NAN",
                "None",
                "none",
                "NONE",
                "Nat",
                "NAT",
                "nat",
                "Blank",
                "blank",
            ],
            np.nan,
        )  # TODO note to self: research difference between pd.nan and np.nan
    out = restore_acronyms(out)
    return out


def apply_dim_maps(df: pd.DataFrame) -> pd.DataFrame:
    """
    Applies dimension maps to a pandas DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        The pandas DataFrame to apply the dimension maps to.

    Returns
    -------
    pd.DataFrame
        The pandas DataFrame with the dimension maps applied.

    Notes
    ----
    The function applies the dimension maps in the following order: category, programme_of_care, management, diagnostic_service. If a column is not present in the DataFrame, the function will not attempt to apply the dimension map for that column.
    """
    out = df.copy()
    if "category" in out.columns:
        out["category"] = out["category"].replace(CATEGORY_MAP)
    if "programme_of_care" in out.columns:
        out["programme_of_care"] = out["programme_of_care"].replace(PROGRAMME_MAP)
    if "management" in out.columns:
        out["management"] = out["management"].replace(MANAGEMENT_MAP)
    if "diagnostic_service" in out.columns:
        out["diagnostic_service"] = out["diagnostic_service"].replace(
            DIAGNOSTIC_SERVICE_MAP
        )
    return out


def get_wait_band_cols(df: pd.DataFrame) -> list[str]:
    """
    Returns a list of column names in the given DataFrame that start with "w_". These are the wait band columns.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to search for wait band columns.

    Returns
    -------
    List[str]
        A list of column names that start with "w_".
    """
    return [c for c in df.columns if c.startswith("w_")]


def cast_count_cols(df: pd.DataFrame) -> pd.DataFrame:
    """
    Casts all wait band columns to Int64 type.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to cast the wait band columns of.

    Returns
    -------
    pd.DataFrame
        The DataFrame with the wait band columns cast to Int64 type.
    """
    out = df.copy()

    count_cols = get_wait_band_cols(out)

    for c in count_cols:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce").astype("Int64")

    return out


def sum_complete_counts(counts: pd.Series):
    """A total is unknown if any contributing count is unknown."""
    return counts.sum(skipna=False)


def concat_wait_band_tables(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Align alternative source intervals without filling blanks in source columns."""
    count_cols = {column for frame in frames for column in get_wait_band_cols(frame)}
    aligned = []
    for frame in frames:
        # An absent interval has no contribution from this source schema. A
        # present-but-unknown count must remain NA throughout aggregation.
        absent = count_cols - set(frame.columns)
        aligned.append(frame.assign(**{column: 0 for column in sorted(absent)}))
    return pd.concat(aligned, ignore_index=True, sort=False)


def cast_dim_cols(df: pd.DataFrame) -> pd.DataFrame:
    """
    Casts all dimension columns to string type.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to cast the dimension columns of.

    Returns
    -------
    pd.DataFrame
        The DataFrame with the dimension columns cast to string type.
    """

    out = df.copy()
    dim_cols = [
        "hsc_trust",
        "specialty",
        "diagnostic_service",
        "category",
        "management",
        "programme_of_care",
    ]
    for c in dim_cols:
        if c in out.columns:
            out[c] = out[c].astype("string")
    return out


def add_source_system(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """
    Adds a column "source_system" to the dataframe, with either "pre_encompass", "encompass", or "source_unknown" depending on the value of the name parameter.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to add the "source_system" column to.
    name : str
        The name of the dataframe, used to determine the value of the "source_system" column.

    Returns
    -------
    pd.DataFrame
        The DataFrame with the "source_system" column added.
    """
    out = df.copy()
    if "pre_encompass" in name:
        label = "pre_encompass"
    elif "encompass" in name:
        label = "encompass"
    else:
        label = "source_unknown"
    out["source_system"] = pd.Series(
        label, index=out.index, dtype="string"
    )  # this ensures that we use pandas string type, which preserves NaN values rather than converting them to "nan". To use pandas string type, we need to operate on a series, dataframe, or numpy array rather than a python string.
    return out


def get_domain_from_table_name(df_name: str) -> str:
    if df_name.startswith("diagnostic"):
        return "diagnostic"
    if df_name.startswith("inpatients_day"):
        return "inpatients_day"
    if df_name.startswith("outpatients"):
        return "outpatients"
    return "unknown"


def get_required_bands_for_table(df_name: str) -> list[str]:
    domain = get_domain_from_table_name(df_name)
    return REQUIRED_BANDS_BY_DOMAIN.get(domain, [])


def get_wait_band_sort_lookup() -> dict[tuple[str, str], int]:
    sort_lookup: dict[tuple[str, str], int] = {}
    for domain, ordered_bands in REQUIRED_BANDS_BY_DOMAIN.items():
        for idx, band in enumerate(ordered_bands, start=1):
            sort_lookup[(domain, band)] = idx
    return sort_lookup


WAIT_BAND_SORT_LOOKUP = get_wait_band_sort_lookup()
GLOBAL_WAIT_BAND_ORDER = [
    "0-6",
    "6-13",
    "13-26",
    "26-52",
    "52-65",
    "52-78",
    "65-78",
    "78-91",
    "91-104",
    "78+",
    "104+",
]
GLOBAL_WAIT_BAND_SORT_LOOKUP = {
    band: idx for idx, band in enumerate(GLOBAL_WAIT_BAND_ORDER, start=1)
}


def add_wait_band_sort_column(df: pd.DataFrame, df_name: str = "") -> pd.DataFrame:
    out = df.copy()
    if "grouped_wait_band" not in out.columns:
        return out

    if "domain" in out.columns:
        domain_values = out["domain"].astype("string").fillna("").to_numpy()
    else:
        domain_label = get_domain_from_table_name(df_name)
        domain_values = pd.Series(
            domain_label, index=out.index, dtype="string"
        ).to_numpy()

    band_values = out["grouped_wait_band"].astype("string").fillna("").to_numpy()
    band_keys = pd.Series(
        list(zip(domain_values, band_values)), index=out.index, dtype="object"
    )

    out[GROUPED_WAIT_BAND_SORT_COLUMN] = band_keys.map(WAIT_BAND_SORT_LOOKUP)
    missing_sort = out[GROUPED_WAIT_BAND_SORT_COLUMN].isna()
    if missing_sort.any():
        # Fallback to global ordering for any legacy/edge band labels.
        fallback_sort = (
            out.loc[missing_sort, "grouped_wait_band"]
            .astype("string")
            .map(GLOBAL_WAIT_BAND_SORT_LOOKUP)
        )
        out.loc[missing_sort, GROUPED_WAIT_BAND_SORT_COLUMN] = fallback_sort

    out[GROUPED_WAIT_BAND_SORT_COLUMN] = out[GROUPED_WAIT_BAND_SORT_COLUMN].astype(
        "Int64"
    )
    return out


def add_wait_band_key(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if not {"domain", "grouped_wait_band"}.issubset(out.columns):
        return out

    domain = out["domain"].astype("string")
    band = out["grouped_wait_band"].astype("string")
    key = domain.str.cat(band, sep="|")
    out[WAIT_BAND_KEY_COLUMN] = key.where(domain.notna() & band.notna(), pd.NA).astype(
        "string"
    )
    return out


def sort_wait_band_rows(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "grouped_wait_band" not in out.columns:
        return out

    if GROUPED_WAIT_BAND_SORT_COLUMN not in out.columns:
        out = add_wait_band_sort_column(out)

    sort_cols = [
        c
        for c in [
            "quarter_ending",
            "domain",
            "source_system",
            "hsc_trust_reporting",
            "hsc_trust",
            "diagnostic_service",
            "category",
            "management",
            "programme_of_care",
            "specialty_simplified",
            "specialty",
            GROUPED_WAIT_BAND_SORT_COLUMN,
            "grouped_wait_band",
        ]
        if c in out.columns
    ]
    if len(sort_cols) == 0:
        return out

    return out.sort_values(sort_cols, kind="stable").reset_index(drop=True)


def get_band_specs_for_domain(domain: str) -> list[tuple[str, float, float | None]]:
    if domain == "diagnostic":
        return DIAGNOSTIC_BAND_SPECS
    if domain == "inpatients_day":
        return INPATIENT_BAND_SPECS
    if domain == "outpatients":
        return OUTPATIENT_BAND_SPECS
    return []


def add_interpolated_quantiles_from_band_specs(
    df: pd.DataFrame,
    band_specs: list[tuple[str, float, float | None]],
    *,
    total_col: str,
    median_col: str,
    p95_col: str,
    skip_transition_period: bool = False,
) -> pd.DataFrame:
    out = df.copy()
    bands = [(c, lo, hi) for c, lo, hi in band_specs if c in out.columns]

    out[total_col] = pd.Series(pd.NA, index=out.index, dtype="Int64")
    out[median_col] = pd.Series(pd.NA, index=out.index, dtype="Float64")
    out[p95_col] = pd.Series(pd.NA, index=out.index, dtype="Float64")

    if not bands:
        return out

    cols = [c for c, _, _ in bands]
    out[cols] = out.reindex(columns=cols).apply(pd.to_numeric, errors="coerce").astype("Int64")
    out[total_col] = out[cols].sum(axis=1, skipna=False).astype("Int64")

    transition_mask = pd.Series(False, index=out.index)
    if skip_transition_period and "quarter_ending" in out.columns:
        quarter = pd.to_datetime(out["quarter_ending"], errors="coerce")
        transition_mask = quarter.between(TRANSITION_START, TRANSITION_END)

    def _band_quantile_value(row: pd.Series, q: float):
        n = row[total_col]
        if pd.isna(n) or n <= 0:
            return pd.NA
        n = float(n)

        threshold = q * n
        cum = 0.0
        for c, lo, hi in bands:
            f = float(row[c])
            prev = cum
            cum += f
            if cum >= threshold:
                if hi is None:
                    return float(lo)
                if f <= 0:
                    return pd.NA
                return float(lo + ((threshold - prev) / f) * (hi - lo))
        return pd.NA

    for idx, row in out.iterrows():
        if bool(transition_mask.loc[idx]):
            continue
        out.at[idx, median_col] = _band_quantile_value(row, 0.50)
        out.at[idx, p95_col] = _band_quantile_value(row, 0.95)

    out[median_col] = pd.to_numeric(out[median_col], errors="coerce").astype("Float64")
    out[p95_col] = pd.to_numeric(out[p95_col], errors="coerce").astype("Float64")
    return out


def add_diagnostic_interpolated_median(df: pd.DataFrame, df_name: str) -> pd.DataFrame:
    if not df_name.startswith("diagnostic"):
        return df

    out = df.copy()
    bands = list(DIAGNOSTIC_BAND_SPECS)

    cols = [c for c, _, _ in bands]
    out[cols] = out.reindex(columns=cols).apply(pd.to_numeric, errors="coerce").astype("Int64")
    out["diag_total"] = out[cols].sum(axis=1, skipna=False).astype("Int64")
    out["diag_median_weeks"] = pd.Series(pd.NA, index=out.index, dtype="Float64")
    out["diag_p95_weeks"] = pd.Series(pd.NA, index=out.index, dtype="Float64")
    transition_mask = pd.Series(False, index=out.index)
    if "quarter_ending" in out.columns:
        quarter = pd.to_datetime(out["quarter_ending"], errors="coerce")
        transition_mask = quarter.between(TRANSITION_START, TRANSITION_END)

    def _band_quantile_value(row: pd.Series, q: float):
        n = row["diag_total"]
        if pd.isna(n) or n <= 0:
            return pd.NA
        n = float(n)

        threshold = q * n
        cum = 0.0

        for c, lo, hi in bands:
            f = float(row[c])
            prev = cum
            cum += f

            if cum >= threshold:
                if hi is None:
                    # Open-ended top band has no upper bound; use 78.0 so BI visuals
                    # can plot a numeric value without mixing strings and numbers.
                    return 78.0
                if f <= 0:
                    return pd.NA
                est = lo + ((threshold - prev) / f) * (hi - lo)
                return float(est)

        return pd.NA

    for i, row in out.iterrows():
        # Transition period is observational only: do not calculate quantiles.
        if bool(transition_mask.loc[i]):
            continue
        out.at[i, "diag_median_weeks"] = _band_quantile_value(row, 0.50)
        out.at[i, "diag_p95_weeks"] = _band_quantile_value(row, 0.95)

    out["diag_median_weeks"] = pd.to_numeric(
        out["diag_median_weeks"], errors="coerce"
    ).astype("Float64")
    out["diag_p95_weeks"] = pd.to_numeric(
        out["diag_p95_weeks"], errors="coerce"
    ).astype("Float64")

    return out


def build_diagnostic_quantiles_table(
    df: pd.DataFrame, group_cols: list[str], grain_label: str
) -> pd.DataFrame:
    out = df.copy()
    band_cols = [c for c, _, _ in DIAGNOSTIC_BAND_SPECS if c in out.columns]
    if len(band_cols) == 0:
        return pd.DataFrame()

    keys = [c for c in group_cols if c in out.columns]
    if "source_system" in out.columns and "source_system" not in keys:
        keys.append("source_system")

    if len(keys) == 0:
        return pd.DataFrame()

    grouped = out.groupby(keys, as_index=False, observed=True, dropna=False)[
        band_cols
    ].agg(sum_complete_counts)
    grouped = add_diagnostic_interpolated_median(grouped, "diagnostic_aggregated")
    grouped["quantile_grain"] = grain_label
    grouped["domain"] = "diagnostic"

    keep_cols = keys + [
        "diag_total",
        "diag_median_weeks",
        "diag_p95_weeks",
        "quantile_grain",
        "domain",
    ]
    return grouped[keep_cols].copy()


def build_interpolated_summary_tables(
    cleaned_wait_tables: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    date_cols = [
        "quarter_ending",
        "domain",
        "hsc_trust_reporting",
        "interp_unseen_patients",
        "interp_median_weeks",
        "interp_p95_weeks",
        "interpolated_dataset",
    ]
    specialty_cols = [
        "quarter_ending",
        "domain",
        "hsc_trust_reporting",
        "specialty",
        "specialty_simplified",
        "interp_unseen_patients",
        "interp_median_weeks",
        "interp_p95_weeks",
        "interpolated_dataset",
    ]

    date_parts = []
    specialty_parts = []

    for domain in ["inpatients_day", "outpatients"]:
        domain_frames = []
        for name, df in cleaned_wait_tables.items():
            if get_domain_from_table_name(name) != domain:
                continue
            if "quarter_ending" not in df.columns or "hsc_trust" not in df.columns:
                continue

            x = df.copy()
            x["domain"] = domain
            x = add_trust_mapping_columns(x)
            if "specialty" in x.columns:
                x = add_specialty_simplified_column(x, name)
            domain_frames.append(x)

        if len(domain_frames) == 0:
            continue

        domain_df = concat_wait_band_tables(domain_frames)
        band_specs = get_band_specs_for_domain(domain)
        band_cols = [c for c, _, _ in band_specs if c in domain_df.columns]
        if len(band_cols) == 0:
            continue

        # Aggregate all source tables to one row per trust-date-domain, then interpolate once.
        date_group_cols = ["quarter_ending", "domain", "hsc_trust_reporting"]
        date_grouped = domain_df.groupby(
            date_group_cols, as_index=False, observed=True, dropna=False
        )[band_cols].agg(sum_complete_counts)
        date_grouped = add_interpolated_quantiles_from_band_specs(
            date_grouped,
            band_specs,
            total_col="interp_unseen_patients",
            median_col="interp_median_weeks",
            p95_col="interp_p95_weeks",
        )
        date_grouped["interpolated_dataset"] = pd.Series(
            f"{domain}_interpolated_from_wait_bands",
            index=date_grouped.index,
            dtype="string",
        )
        date_parts.append(date_grouped[date_cols].copy())

        if not {"specialty", "specialty_simplified"}.issubset(domain_df.columns):
            continue
        specialty_base = domain_df[
            domain_df["specialty"].notna() & domain_df["specialty_simplified"].notna()
        ].copy()
        if len(specialty_base) == 0:
            continue

        specialty_group_cols = [
            "quarter_ending",
            "domain",
            "hsc_trust_reporting",
            "specialty",
            "specialty_simplified",
        ]
        specialty_grouped = specialty_base.groupby(
            specialty_group_cols, as_index=False, observed=True, dropna=False
        )[band_cols].agg(sum_complete_counts)
        specialty_grouped = add_interpolated_quantiles_from_band_specs(
            specialty_grouped,
            band_specs,
            total_col="interp_unseen_patients",
            median_col="interp_median_weeks",
            p95_col="interp_p95_weeks",
        )
        specialty_grouped["interpolated_dataset"] = pd.Series(
            f"{domain}_interpolated_from_wait_bands",
            index=specialty_grouped.index,
            dtype="string",
        )
        specialty_parts.append(specialty_grouped[specialty_cols].copy())

    interpolated_summary_by_date = (
        pd.concat(date_parts, ignore_index=True)
        if len(date_parts) > 0
        else pd.DataFrame(columns=date_cols)
    )
    interpolated_summary_by_specialty = (
        pd.concat(specialty_parts, ignore_index=True)
        if len(specialty_parts) > 0
        else pd.DataFrame(columns=specialty_cols)
    )

    if "interp_unseen_patients" in interpolated_summary_by_date.columns:
        interpolated_summary_by_date["interp_unseen_patients"] = pd.to_numeric(
            interpolated_summary_by_date["interp_unseen_patients"], errors="coerce"
        ).astype("Int64")
    if "interp_median_weeks" in interpolated_summary_by_date.columns:
        interpolated_summary_by_date["interp_median_weeks"] = pd.to_numeric(
            interpolated_summary_by_date["interp_median_weeks"], errors="coerce"
        ).astype("Float64")
    if "interp_p95_weeks" in interpolated_summary_by_date.columns:
        interpolated_summary_by_date["interp_p95_weeks"] = pd.to_numeric(
            interpolated_summary_by_date["interp_p95_weeks"], errors="coerce"
        ).astype("Float64")

    if "interp_unseen_patients" in interpolated_summary_by_specialty.columns:
        interpolated_summary_by_specialty["interp_unseen_patients"] = pd.to_numeric(
            interpolated_summary_by_specialty["interp_unseen_patients"], errors="coerce"
        ).astype("Int64")
    if "interp_median_weeks" in interpolated_summary_by_specialty.columns:
        interpolated_summary_by_specialty["interp_median_weeks"] = pd.to_numeric(
            interpolated_summary_by_specialty["interp_median_weeks"], errors="coerce"
        ).astype("Float64")
    if "interp_p95_weeks" in interpolated_summary_by_specialty.columns:
        interpolated_summary_by_specialty["interp_p95_weeks"] = pd.to_numeric(
            interpolated_summary_by_specialty["interp_p95_weeks"], errors="coerce"
        ).astype("Float64")

    return interpolated_summary_by_date, interpolated_summary_by_specialty


def build_interpolated_quantiles_unified(
    cleaned_wait_tables: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    cols = [
        "quarter_ending",
        "domain",
        "source_system",
        "hsc_trust_reporting",
        "interp_unseen_patients",
        "interp_median_weeks",
        "interp_p95_weeks",
        "quantile_method",
    ]

    parts = []
    for domain in ["diagnostic", "inpatients_day", "outpatients"]:
        domain_frames = []
        for name, df in cleaned_wait_tables.items():
            if get_domain_from_table_name(name) != domain:
                continue
            if not {"quarter_ending", "hsc_trust", "source_system"}.issubset(
                df.columns
            ):
                continue

            x = df.copy()
            x["domain"] = domain
            x = add_trust_mapping_columns(x)
            domain_frames.append(x)

        if len(domain_frames) == 0:
            continue

        domain_df = concat_wait_band_tables(domain_frames)
        band_specs = get_band_specs_for_domain(domain)
        band_cols = [c for c, _, _ in band_specs if c in domain_df.columns]
        if len(band_cols) == 0:
            continue

        grouped = domain_df.groupby(
            ["quarter_ending", "domain", "source_system", "hsc_trust_reporting"],
            as_index=False,
            observed=True,
            dropna=False,
        )[band_cols].agg(sum_complete_counts)
        grouped = add_interpolated_quantiles_from_band_specs(
            grouped,
            band_specs,
            total_col="interp_unseen_patients",
            median_col="interp_median_weeks",
            p95_col="interp_p95_weeks",
            skip_transition_period=(domain == "diagnostic"),
        )
        grouped["quantile_method"] = pd.Series(
            "interpolated_from_wait_bands",
            index=grouped.index,
            dtype="string",
        )
        parts.append(grouped[cols].copy())

    out = (
        pd.concat(parts, ignore_index=True)
        if len(parts) > 0
        else pd.DataFrame(columns=cols)
    )
    if "interp_unseen_patients" in out.columns:
        out["interp_unseen_patients"] = pd.to_numeric(
            out["interp_unseen_patients"], errors="coerce"
        ).astype("Int64")
    if "interp_median_weeks" in out.columns:
        out["interp_median_weeks"] = pd.to_numeric(
            out["interp_median_weeks"], errors="coerce"
        ).astype("Float64")
    if "interp_p95_weeks" in out.columns:
        out["interp_p95_weeks"] = pd.to_numeric(
            out["interp_p95_weeks"], errors="coerce"
        ).astype("Float64")
    return out


def get_specialty_map_for_table(df_name: str) -> dict[str, str]:
    def _normalise_key(text: str) -> str:
        return re.sub(r"\s+", " ", str(text)).strip().lower()

    if df_name.startswith("inpatients_day"):
        return {
            _normalise_key(k): v
            for k, v in INPATIENTS_SPECIALTY_SIMPLIFICATION_MAP.items()
        }
    if df_name.startswith("outpatients"):
        return {
            _normalise_key(k): v
            for k, v in OUTPATIENTS_SPECIALTY_SIMPLIFICATION_MAP.items()
        }
    return {}


def add_specialty_simplified_column(df: pd.DataFrame, df_name: str) -> pd.DataFrame:
    out = df.copy()
    if "specialty" not in out.columns:
        return out

    specialty_map = get_specialty_map_for_table(df_name)
    raw_specialty = out["specialty"].astype("string").str.strip()
    lookup_key = raw_specialty.str.replace(r"\s+", " ", regex=True).str.lower()
    mapped = lookup_key.map(specialty_map)

    is_missing = (
        raw_specialty.isna()
        | raw_specialty.eq("")
        | lookup_key.isin(SPECIALTY_MISSING_TOKENS)
    )

    out["specialty"] = raw_specialty
    simplified = mapped.fillna(raw_specialty).replace(SPECIALTY_CANONICAL_RENAME_MAP)
    simplified = simplified.astype("string")

    canonical_lookup = {
        re.sub(r"\s+", " ", str(label)).strip().lower()
        for label in CANONICAL_SPECIALTY_GROUPS
    }
    simplified_key = (
        simplified.str.replace(r"\s+", " ", regex=True).str.strip().str.lower()
    )
    needs_fallback = (~is_missing) & (~simplified_key.isin(canonical_lookup))
    simplified.loc[needs_fallback] = "Specialist Support"
    simplified.loc[is_missing] = pd.NA

    out["specialty_simplified"] = simplified.astype("string")
    mapping_status = pd.Series("mapped", index=out.index, dtype="string")
    mapping_status.loc[is_missing] = "missing"
    mapping_status.loc[needs_fallback] = "fallback_specialist_support"
    out["specialty_mapping_status"] = mapping_status
    return out


def add_targets_column(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "domain" not in out.columns or "grouped_wait_band" not in out.columns:
        return out

    domain = out["domain"].astype("string")
    band = out["grouped_wait_band"].astype("string")

    is_diag = domain.eq("diagnostic")
    is_non_diag = domain.isin(["inpatients_day", "outpatients"])

    under_target = (is_diag & band.isin(["0-6", "6-13", "13-26"])) | (
        is_non_diag & band.isin(["0-6", "6-13", "13-26", "26-52"])
    )
    target_breached = (is_diag & band.isin(["26-52"])) | (
        is_non_diag & band.isin(["52-65", "65-78", "78-91", "91-104"])
    )
    red_alert = (is_diag & band.isin(["52-78", "78+"])) | (
        is_non_diag & band.isin(["104+"])
    )

    target_status = pd.Series(pd.NA, index=out.index, dtype="string")
    target_status.loc[under_target] = "under_target"
    target_status.loc[target_breached] = "target_breached"
    target_status.loc[red_alert] = "red_alert"
    out[TARGETS_COLUMN_NAME] = target_status
    return out


def _assign_surrogate_ids(df: pd.DataFrame, id_col: str) -> pd.DataFrame:
    out = df.reset_index(drop=True).copy()
    out[id_col] = pd.Series(
        np.arange(1, len(out) + 1, dtype="int64"), index=out.index, dtype="Int64"
    )
    return out


def build_dim_trust(
    reporting_stack: pd.DataFrame, reporting_stack_detail: pd.DataFrame
) -> pd.DataFrame:
    cols = [
        "trust_id",
        "hsc_trust_reporting",
        "trust_geo_code",
        "trust_geo_name",
        "trust_geo_match_status",
        "trust_mapping_status",
        "trust_is_mapped",
    ]
    if "hsc_trust_reporting" not in reporting_stack.columns:
        return pd.DataFrame(columns=cols)

    dim = (
        reporting_stack[["hsc_trust_reporting"]]
        .dropna(subset=["hsc_trust_reporting"])
        .drop_duplicates()
    )
    dim["hsc_trust_reporting"] = dim["hsc_trust_reporting"].astype("string")

    if {
        "hsc_trust_reporting",
        "trust_mapping_status",
        "trust_is_mapped",
    }.issubset(reporting_stack_detail.columns):
        meta = reporting_stack_detail[
            ["hsc_trust_reporting", "trust_mapping_status", "trust_is_mapped"]
        ].dropna(subset=["hsc_trust_reporting"])
        meta["hsc_trust_reporting"] = meta["hsc_trust_reporting"].astype("string")
        meta = meta.groupby("hsc_trust_reporting", as_index=False, dropna=False).agg(
            trust_mapping_status=(
                "trust_mapping_status",
                lambda s: " | ".join(sorted(set(s.dropna().astype(str)))),
            ),
            trust_is_mapped=("trust_is_mapped", "max"),
        )
        dim = dim.merge(meta, on="hsc_trust_reporting", how="left")
    else:
        dim["trust_mapping_status"] = pd.Series(
            "exact_trust", index=dim.index, dtype="string"
        )
        dim["trust_is_mapped"] = pd.Series(False, index=dim.index, dtype="boolean")

    dim["trust_mapping_status"] = (
        dim["trust_mapping_status"].astype("string").fillna("exact_trust")
    )
    dim["trust_is_mapped"] = dim["trust_is_mapped"].fillna(False).astype("boolean")
    geo_code_map = pd.Series(
        {k: v["trust_geo_code"] for k, v in TRUST_GEO_LOOKUP.items()}, dtype="string"
    )
    geo_name_map = pd.Series(
        {k: v["trust_geo_name"] for k, v in TRUST_GEO_LOOKUP.items()}, dtype="string"
    )
    dim["trust_geo_code"] = (
        dim["hsc_trust_reporting"].map(geo_code_map).astype("string")
    )
    dim["trust_geo_name"] = (
        dim["hsc_trust_reporting"].map(geo_name_map).astype("string")
    )
    dim["trust_geo_match_status"] = pd.Series(
        np.where(dim["trust_geo_name"].notna(), "matched", "no_geo_match"),
        index=dim.index,
        dtype="string",
    )

    dim = dim.sort_values("hsc_trust_reporting", kind="stable").reset_index(drop=True)
    dim = _assign_surrogate_ids(dim, "trust_id")

    return dim[cols]


def build_dim_specialty(reporting_stack: pd.DataFrame) -> pd.DataFrame:
    cols = ["specialty_id", "domain", "specialty_simplified"]
    if not {"domain", "specialty_simplified"}.issubset(reporting_stack.columns):
        return pd.DataFrame(columns=cols)

    dim = reporting_stack[["domain", "specialty_simplified"]].copy()
    dim = dim[dim["specialty_simplified"].notna()].drop_duplicates()
    dim["domain"] = dim["domain"].astype("string")
    dim["specialty_simplified"] = dim["specialty_simplified"].astype("string")
    dim = dim.sort_values(
        ["domain", "specialty_simplified"], kind="stable"
    ).reset_index(drop=True)
    dim = _assign_surrogate_ids(dim, "specialty_id")

    return dim[["specialty_id", "domain", "specialty_simplified"]]


def build_dim_date(reporting_stack: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "date_id",
        "quarter_ending",
        "calendar_year",
        "calendar_quarter",
        "year_quarter_label",
        "fiscal_year_start",
        "fiscal_year_label",
        "is_encompass_snapshot",
    ]
    if "quarter_ending" not in reporting_stack.columns:
        return pd.DataFrame(columns=cols)

    dim = (
        reporting_stack[["quarter_ending"]]
        .dropna(subset=["quarter_ending"])
        .drop_duplicates()
        .sort_values("quarter_ending", kind="stable")
        .reset_index(drop=True)
    )
    quarter = pd.to_datetime(dim["quarter_ending"], errors="coerce")
    dim["calendar_year"] = quarter.dt.year.astype("Int64")
    dim["calendar_quarter"] = quarter.dt.quarter.astype("Int64")
    dim["year_quarter_label"] = (
        dim["calendar_year"].astype("string")
        + "-Q"
        + dim["calendar_quarter"].astype("string")
    )

    fiscal_year_start = np.where(
        quarter.dt.month >= 4, quarter.dt.year, quarter.dt.year - 1
    )
    dim["fiscal_year_start"] = pd.Series(fiscal_year_start, index=dim.index).astype(
        "Int64"
    )
    fy_end = (dim["fiscal_year_start"] + 1).astype("Int64")
    dim["fiscal_year_label"] = pd.Series(pd.NA, index=dim.index, dtype="string")
    valid_fy = dim["fiscal_year_start"].notna() & fy_end.notna()
    dim.loc[valid_fy, "fiscal_year_label"] = (
        dim.loc[valid_fy, "fiscal_year_start"].astype("int64").astype("string")
        + "/"
        + (fy_end.loc[valid_fy] % 100).astype("int64").astype("string").str.zfill(2)
    )
    dim["is_encompass_snapshot"] = (
        dim["quarter_ending"].eq(ENCOMPASS_START).astype("boolean")
    )

    dim = _assign_surrogate_ids(dim, "date_id")

    return dim[
        [
            "date_id",
            "quarter_ending",
            "calendar_year",
            "calendar_quarter",
            "year_quarter_label",
            "fiscal_year_start",
            "fiscal_year_label",
            "is_encompass_snapshot",
        ]
    ]


def build_dim_wait_band(reporting_stack: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "wait_band_id",
        "domain",
        "grouped_wait_band",
        WAIT_BAND_KEY_COLUMN,
        GROUPED_WAIT_BAND_SORT_COLUMN,
        "lower_weeks",
        "upper_weeks",
        "is_open_ended",
    ]
    if not {"domain", "grouped_wait_band"}.issubset(reporting_stack.columns):
        return pd.DataFrame(columns=cols)

    source_cols = ["domain", "grouped_wait_band"]
    if GROUPED_WAIT_BAND_SORT_COLUMN in reporting_stack.columns:
        source_cols.append(GROUPED_WAIT_BAND_SORT_COLUMN)
    dim = reporting_stack[source_cols].copy()
    dim = dim.dropna(subset=["domain", "grouped_wait_band"]).drop_duplicates()

    if GROUPED_WAIT_BAND_SORT_COLUMN not in dim.columns:
        dim = add_wait_band_sort_column(dim)

    band = dim["grouped_wait_band"].astype("string")
    range_match = band.str.extract(r"^(?P<lower>\d+)-(?P<upper>\d+)$")
    plus_match = band.str.extract(r"^(?P<lower>\d+)\+$")
    dim["lower_weeks"] = pd.to_numeric(
        range_match["lower"].fillna(plus_match["lower"]), errors="coerce"
    ).astype("Int64")
    dim["upper_weeks"] = pd.to_numeric(range_match["upper"], errors="coerce").astype(
        "Int64"
    )
    dim["is_open_ended"] = plus_match["lower"].notna().astype("boolean")

    dim["domain"] = dim["domain"].astype("string")
    dim["grouped_wait_band"] = dim["grouped_wait_band"].astype("string")
    dim = add_wait_band_key(dim)
    dim = dim.sort_values(
        ["domain", GROUPED_WAIT_BAND_SORT_COLUMN, "grouped_wait_band"], kind="stable"
    ).reset_index(drop=True)
    dim = _assign_surrogate_ids(dim, "wait_band_id")

    return dim[
        [
            "wait_band_id",
            "domain",
            "grouped_wait_band",
            WAIT_BAND_KEY_COLUMN,
            GROUPED_WAIT_BAND_SORT_COLUMN,
            "lower_weeks",
            "upper_weeks",
            "is_open_ended",
        ]
    ]


def build_dim_target_status(reporting_stack: pd.DataFrame) -> pd.DataFrame:
    cols = ["target_status_id", TARGETS_COLUMN_NAME, "display_label", "severity_rank"]
    if TARGETS_COLUMN_NAME not in reporting_stack.columns:
        return pd.DataFrame(columns=cols)

    severity_rank_map = {
        "under_target": 1,
        "target_breached": 2,
        "red_alert": 3,
    }
    display_label_map = {
        "under_target": "Under Target",
        "target_breached": "Target Breached",
        "red_alert": "Red Alert",
    }

    dim = reporting_stack[[TARGETS_COLUMN_NAME]].copy()
    dim = dim[dim[TARGETS_COLUMN_NAME].notna()].drop_duplicates()
    dim[TARGETS_COLUMN_NAME] = dim[TARGETS_COLUMN_NAME].astype("string")
    dim = dim[dim[TARGETS_COLUMN_NAME].isin(severity_rank_map.keys())].copy()
    dim["severity_rank"] = (
        dim[TARGETS_COLUMN_NAME].map(severity_rank_map).astype("Int64")
    )
    dim["display_label"] = (
        dim[TARGETS_COLUMN_NAME].map(display_label_map).fillna(dim[TARGETS_COLUMN_NAME])
    ).astype("string")
    dim = dim.sort_values(
        ["severity_rank", TARGETS_COLUMN_NAME], kind="stable"
    ).reset_index(drop=True)
    dim = _assign_surrogate_ids(dim, "target_status_id")

    return dim[
        ["target_status_id", TARGETS_COLUMN_NAME, "display_label", "severity_rank"]
    ]


def build_summary_by_specialty_targets(reporting_stack: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "quarter_ending",
        "domain",
        "hsc_trust_reporting",
        "specialty_simplified",
        TARGETS_COLUMN_NAME,
        "unseen_patients",
        "specialty_total_unseen",
        "target_share_within_specialty",
    ]
    required_cols = {
        "quarter_ending",
        "domain",
        "specialty_simplified",
        TARGETS_COLUMN_NAME,
        "unseen_patients",
    }
    if not required_cols.issubset(reporting_stack.columns):
        return pd.DataFrame(columns=cols)

    out = reporting_stack.copy()
    out = out[out["specialty_simplified"].notna() & out[TARGETS_COLUMN_NAME].notna()]
    if len(out) == 0:
        return pd.DataFrame(columns=cols)

    if "hsc_trust_reporting" not in out.columns:
        if "hsc_trust" in out.columns:
            out["hsc_trust_reporting"] = out["hsc_trust"].astype("string")
        else:
            out["hsc_trust_reporting"] = pd.Series(
                pd.NA, index=out.index, dtype="string"
            )

    group_cols = [
        "quarter_ending",
        "domain",
        "hsc_trust_reporting",
        "specialty_simplified",
        TARGETS_COLUMN_NAME,
    ]
    fact = out.groupby(group_cols, as_index=False, observed=True, dropna=False)[
        "unseen_patients"
    ].agg(sum_complete_counts)

    denom_cols = [c for c in group_cols if c != TARGETS_COLUMN_NAME]
    fact["specialty_total_unseen"] = (
        fact.groupby(denom_cols, observed=True, dropna=False)["unseen_patients"]
        .transform(sum_complete_counts)
        .astype("Int64")
    )
    fact["target_share_within_specialty"] = (
        fact["unseen_patients"] / fact["specialty_total_unseen"]
    ).where(fact["specialty_total_unseen"] > 0).astype("Float64")
    return fact[cols].copy()


def build_summary_by_specialty_targets_raw(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build specialty target distribution at raw specialty grain.

    Grain:
    quarter_ending x domain x hsc_trust_reporting x specialty x target status
    """
    cols = [
        "quarter_ending",
        "domain",
        "hsc_trust_reporting",
        "source_system",
        "specialty",
        "specialty_simplified",
        TARGETS_COLUMN_NAME,
        "unseen_patients",
        "specialty_total_unseen",
        "target_share_within_specialty",
    ]
    required_cols = {
        "quarter_ending",
        "domain",
        "specialty",
        TARGETS_COLUMN_NAME,
        "unseen_patients",
    }
    if not required_cols.issubset(df.columns):
        return pd.DataFrame(columns=cols)

    out = df.copy()
    out = out[
        out["domain"].isin(["inpatients_day", "outpatients"])
        & out["specialty"].notna()
        & out[TARGETS_COLUMN_NAME].notna()
    ].copy()
    if len(out) == 0:
        return pd.DataFrame(columns=cols)

    if "hsc_trust_reporting" not in out.columns:
        if "hsc_trust" in out.columns:
            out["hsc_trust_reporting"] = out["hsc_trust"].astype("string")
        else:
            out["hsc_trust_reporting"] = pd.Series(
                pd.NA, index=out.index, dtype="string"
            )
    if "source_system" not in out.columns:
        out["source_system"] = pd.Series(pd.NA, index=out.index, dtype="string")
    if "specialty_simplified" not in out.columns:
        out["specialty_simplified"] = out["specialty"].astype("string")

    group_cols = [
        "quarter_ending",
        "domain",
        "hsc_trust_reporting",
        "source_system",
        "specialty",
        "specialty_simplified",
        TARGETS_COLUMN_NAME,
    ]
    fact = out.groupby(group_cols, as_index=False, observed=True, dropna=False)[
        "unseen_patients"
    ].agg(sum_complete_counts)

    denom_cols = [c for c in group_cols if c != TARGETS_COLUMN_NAME]
    fact["specialty_total_unseen"] = (
        fact.groupby(denom_cols, observed=True, dropna=False)["unseen_patients"]
        .transform(sum_complete_counts)
        .astype("Int64")
    )
    fact["target_share_within_specialty"] = (
        fact["unseen_patients"] / fact["specialty_total_unseen"]
    ).where(fact["specialty_total_unseen"] > 0).astype("Float64")
    return fact[cols].copy()


def build_dim_source_system(reporting_stack: pd.DataFrame) -> pd.DataFrame:
    cols = ["source_system_id", "source_system", "source_system_sort"]
    if "source_system" not in reporting_stack.columns:
        return pd.DataFrame(columns=cols)

    source_sort_map = {"pre_encompass": 1, "encompass": 2, "source_unknown": 99}
    dim = reporting_stack[["source_system"]].dropna().drop_duplicates().copy()
    dim["source_system"] = dim["source_system"].astype("string")
    dim["source_system_sort"] = (
        dim["source_system"].map(source_sort_map).astype("Int64")
    )
    dim = dim.sort_values(
        ["source_system_sort", "source_system"], kind="stable"
    ).reset_index(drop=True)
    dim = _assign_surrogate_ids(dim, "source_system_id")
    return dim[["source_system_id", "source_system", "source_system_sort"]]


def build_dim_domain(reporting_stack: pd.DataFrame) -> pd.DataFrame:
    cols = ["domain_id", "domain", "domain_label", "domain_sort"]
    if "domain" not in reporting_stack.columns:
        return pd.DataFrame(columns=cols)

    domain_sort_map = {"diagnostic": 1, "inpatients_day": 2, "outpatients": 3}
    domain_label_map = {
        "diagnostic": "Diagnostic",
        "inpatients_day": "Inpatients & Day Case",
        "outpatients": "Outpatients",
    }
    dim = reporting_stack[["domain"]].dropna().drop_duplicates().copy()
    dim["domain"] = dim["domain"].astype("string")
    dim["domain_sort"] = dim["domain"].map(domain_sort_map).fillna(99).astype("Int64")
    dim["domain_label"] = (
        dim["domain"].map(domain_label_map).fillna(dim["domain"]).astype("string")
    )
    dim = dim.sort_values(["domain_sort", "domain"], kind="stable").reset_index(
        drop=True
    )
    dim = _assign_surrogate_ids(dim, "domain_id")
    return dim[["domain_id", "domain", "domain_label", "domain_sort"]]


def build_dim_comparability_window(analysis_windows: pd.DataFrame) -> pd.DataFrame:
    cols = ["comparability_window_id", "comparability_flag", "start", "end", "purpose"]
    if "window" not in analysis_windows.columns:
        return pd.DataFrame(columns=cols)

    dim = analysis_windows.rename(columns={"window": "comparability_flag"}).copy()
    if "comparability_flag" in dim.columns:
        dim["comparability_flag"] = dim["comparability_flag"].astype("string")
    if "out_of_scope" not in set(dim["comparability_flag"].dropna()):
        dim = pd.concat(
            [
                dim,
                pd.DataFrame(
                    [
                        {
                            "comparability_flag": "out_of_scope",
                            "start": pd.NaT,
                            "end": pd.NaT,
                            "purpose": "Outside benchmark and encompass comparable windows",
                        }
                    ]
                ),
            ],
            ignore_index=True,
        )

    order_map = {
        "pre_benchmark_window": 1,
        "transition_caveat": 2,
        "encompass_comparable": 3,
        "out_of_scope": 99,
    }
    dim["_order"] = dim["comparability_flag"].map(order_map).fillna(100).astype("Int64")
    dim = dim.sort_values(["_order", "comparability_flag"], kind="stable").reset_index(
        drop=True
    )
    dim = dim.drop(columns=["_order"])
    dim = _assign_surrogate_ids(dim, "comparability_window_id")
    return dim[
        ["comparability_window_id", "comparability_flag", "start", "end", "purpose"]
    ]


def extend_dim_trust_with_labels(
    dim_trust: pd.DataFrame, trust_labels: pd.Series
) -> pd.DataFrame:
    """
    Extend dim_trust with any additional trust labels needed by downstream facts.

    This is used to accommodate aggregate labels like 'All' in summary facts.
    """
    out = dim_trust.copy()
    if "hsc_trust_reporting" not in out.columns:
        return out

    labels = (
        trust_labels.astype("string")
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .dropna()
    )
    labels = labels[labels.ne("")]
    if len(labels) == 0:
        return out

    existing = set(out["hsc_trust_reporting"].astype("string").dropna())
    missing = sorted(set(labels) - existing)
    if len(missing) == 0:
        return out

    extras = pd.DataFrame(
        {
            "hsc_trust_reporting": pd.Series(missing, dtype="string"),
            "trust_geo_code": pd.Series(
                pd.NA, index=range(len(missing)), dtype="string"
            ),
            "trust_geo_name": pd.Series(
                pd.NA, index=range(len(missing)), dtype="string"
            ),
            "trust_geo_match_status": pd.Series(
                "no_geo_match", index=range(len(missing)), dtype="string"
            ),
            "trust_mapping_status": pd.Series(
                "aggregate_or_external", index=range(len(missing)), dtype="string"
            ),
            "trust_is_mapped": pd.Series(
                False, index=range(len(missing)), dtype="boolean"
            ),
        }
    )
    extras = _assign_surrogate_ids(extras, "trust_id")
    if "trust_id" in out.columns and out["trust_id"].notna().any():
        start = int(out["trust_id"].max()) + 1
        extras["trust_id"] = pd.Series(
            np.arange(start, start + len(extras), dtype="int64"),
            index=extras.index,
            dtype="Int64",
        )
    out = pd.concat([out, extras[out.columns]], ignore_index=True)
    return out


def map_id_from_dim(
    df: pd.DataFrame,
    dim_df: pd.DataFrame,
    id_col: str,
    fact_key_col: str,
    dim_key_col: str,
) -> pd.DataFrame:
    """
    Left-map a surrogate key from a dimension to a fact.
    """
    out = df.copy()
    if (
        id_col not in dim_df.columns
        or dim_key_col not in dim_df.columns
        or fact_key_col not in out.columns
    ):
        out[id_col] = pd.Series(pd.NA, index=out.index, dtype="Int64")
        return out

    lookup = dim_df[[id_col, dim_key_col]].drop_duplicates()
    if fact_key_col == dim_key_col:
        out = out.merge(lookup, on=fact_key_col, how="left")
    else:
        out = out.merge(lookup, left_on=fact_key_col, right_on=dim_key_col, how="left")
        out = out.drop(columns=[dim_key_col], errors="ignore")
    out[id_col] = out[id_col].astype("Int64")
    return out


def clean_summary_table(df: pd.DataFrame, df_name: str) -> pd.DataFrame:
    out = df.copy()

    # For summary sheets, normalise all column names before targeted renames.
    out = out.rename(columns={c: clean_colnames(c) for c in out.columns})
    out = out.rename(columns=SUMMARY_COLUMN_RENAME_MAP)

    drop_cols = [c for c in out.columns if c.startswith("data_sour")]
    if drop_cols:
        out = out.drop(columns=drop_cols, errors="ignore")
        log_decision(
            step="clean_summary_table",
            dataset=df_name,
            decision="Dropped source descriptor columns",
            rationale="Summary sheets should keep only analysis fields",
            columns_removed=" | ".join(drop_cols),
        )

    out = clean_dupes_and_nans(out, df_name)
    out = date_fixer(out, df_name)
    if "quarter_ending" in out.columns:
        before_rows = len(out)
        out = out[out["quarter_ending"] >= PRE_TRANSITION_START].copy()
        after_rows = len(out)
        log_decision(
            step="clean_summary_table",
            dataset=df_name,
            decision="Dropped pre-cutoff summary rows",
            rationale="Keep summary tables aligned to post-2018 comparable period",
            rule=f"quarter_ending >= {PRE_TRANSITION_START.date()}",
            before_rows=before_rows,
            after_rows=after_rows,
            rows_removed=before_rows - after_rows,
        )
    out = normalise_dataset(out)
    out = cast_dim_cols(out)

    if "unseen_patients" in out.columns:
        out["unseen_patients"] = pd.to_numeric(
            out["unseen_patients"], errors="coerce"
        ).astype("Int64")
    if "median_weeks" in out.columns:
        out["median_weeks"] = pd.to_numeric(
            out["median_weeks"], errors="coerce"
        ).astype("Float64")
    if "p95_weeks" in out.columns:
        out["p95_weeks"] = pd.to_numeric(out["p95_weeks"], errors="coerce").astype(
            "Float64"
        )

    if "miscellaneous" in out.columns:
        out["miscellaneous"] = out["miscellaneous"].astype("string").str.strip()
        out["is_miscellaneous"] = out["miscellaneous"].str.upper().eq("Y")

    out = add_specialty_simplified_column(out, df_name)
    return out


# --------------------- RUN ALL FUNCTIONS OVER ALL DFS ---------------------#
def total_cleanup(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """
    Runs all cleaning functions over the given dataframe.

    Parameters
    ----------
    df : pd.DataFrame
        The dataframe to clean.
    name : str
        The name of the dataframe, used to determine which cleaning functions to run.

    Returns
    -------
    pd.DataFrame
        The cleaned dataframe.
    """
    out = df.copy()
    out = drop_redundant_columns(out, name)
    out = standardise_column_names(out, name)
    out = date_fixer(out, name)

    # Apply only to pre-encompass diagnostics
    if name == "diagnostic_pre_encompass":
        out = drop_legacy_diagnostics(out, name)

    out = out.rename(
        columns=WAIT_BANDS_RENAME_MAP
    )  # this automatically renames only the columns that exist as keys in that map dictionary
    out = clean_dupes_and_nans(out, name)
    out = normalise_dataset(out)
    out = apply_dim_maps(out)
    out = cast_dim_cols(out)
    out = cast_count_cols(out)
    out = add_source_system(out, name)
    if name.startswith("diagnostic"):
        out = add_diagnostic_interpolated_median(out, name)
    return out


# ---------------------------
# TRANSFORMATION FUNCTIONS
# ---------------------------


def melt_wait_bands_only(df: pd.DataFrame, id_cols: list[str]) -> pd.DataFrame:
    """
    Transforms a dataframe with wait band columns into a long format dataframe for easier analysis.

    Parameters
    ----------
    df : pd.DataFrame
        The dataframe to transform.
    id_cols : List[str]
        The columns to use as identifiers when melting the dataframe.

    Returns
    -------
    pd.DataFrame
        The transformed dataframe.

    Raises
    ------
    ValueError
        If the dataframe is missing any of the required columns.
    """
    out = df.copy()
    melt_ids = list(id_cols)
    if "source_system" in out.columns and "source_system" not in melt_ids:
        melt_ids.append("source_system")

    missing_ids = [c for c in melt_ids if c not in out.columns]
    if len(missing_ids) > 0:
        raise ValueError(f"Missing columns: {missing_ids}")

    wait_cols = [c for c in df.columns if c.startswith("w_")]
    if not wait_cols:
        raise ValueError("No wait band columns found")

    long_df = out.melt(
        id_vars=melt_ids,
        value_vars=wait_cols,
        var_name="wait_in_weeks",
        value_name="unseen_patients",
    )
    long_df["wait_in_weeks"] = long_df["wait_in_weeks"].astype("string")
    long_df["unseen_patients"] = (
        pd.to_numeric(long_df["unseen_patients"], errors="coerce").astype("Int64")
    )
    return long_df


# COLLAPSING WAIT BANDS
def grouped_bands(df: pd.DataFrame, id_cols: list[str], df_name: str) -> pd.DataFrame:
    """
    Transforms a dataframe with wait band columns into a dataframe with grouped wait bands (0-6, 6-13, 13-26, 26-52, 52-78, 78+).

    Parameters
    ----------
    df : pd.DataFrame
        The dataframe to transform.
    id_cols : List[str]
        The columns to use as identifiers when grouping the dataframe.

    Returns
    -------
    pd.DataFrame
        The transformed dataframe.
    """
    out = df.copy()
    group_keys = list(id_cols)
    if "source_system" in out.columns and "source_system" not in group_keys:
        group_keys.append("source_system")

    out["grouped_wait_band"] = out["wait_in_weeks"].map(GROUPED_WAIT_BAND_MAP)
    if get_domain_from_table_name(df_name) == "diagnostic":
        out["grouped_wait_band"] = out["grouped_wait_band"].replace(
            {
                "52-65": "52-78",
                "65-78": "52-78",
                "78-91": "78+",
                "91-104": "78+",
                "104+": "78+",
            }
        )
    out = out[out["grouped_wait_band"].notna()].copy()

    collapsed = out.groupby(
        group_keys + ["grouped_wait_band"],
        as_index=False,
        observed=True,
        dropna=False,
    )["unseen_patients"].agg(sum_complete_counts)

    order = get_required_bands_for_table(df_name)
    if len(order) == 0:
        order = sorted(collapsed["grouped_wait_band"].dropna().unique())
    collapsed["grouped_wait_band"] = pd.Categorical(
        collapsed["grouped_wait_band"], categories=order, ordered=True
    )
    collapsed["unseen_patients"] = collapsed["unseen_patients"].astype("Int64")
    return collapsed


# -------------------------------
# AUDIT FUNCTIONS
# -------------------------------


def strict_disagg_completeness(
    collapsed_df: pd.DataFrame, source_label: str, required_bands: list[str]
) -> pd.DataFrame:
    """
    Checks for completeness of wait band data at trust-quarter level.

    Parameters
    ----------
    collapsed_df : pd.DataFrame
        The dataframe to check for completeness.
    source_label : str
        The label to use for the output column.

    Returns
    -------
    pd.DataFrame
        The dataframe with an additional column indicating completeness of wait band data.

    Raises
    ------
    ValueError
        If the dataframe is missing any of the required columns.

    Notes
    ----
    TODO: define what makes it strict. completeness check at disaggregated grain. "complete" = trust-quarter has at least one row for every required band within source data. Can tighten further with expected specialty/service coverage if needed.
    """

    x = collapsed_df.copy()
    x = x[x["hsc_trust"].isin(STANDARD_TRUSTS)]

    # At least one record per required band for each trust-quarter
    band_cov = (
        x[x["grouped_wait_band"].isin(required_bands)]
        .groupby(["quarter_ending", "hsc_trust"])["grouped_wait_band"]
        .nunique()
        .rename("n_bands_present")
        .reset_index()
    )

    # Any NA counts at trust-quarter (can indicate incomplete disaggregation feeding aggregate)
    na_cov = (
        x.groupby(["quarter_ending", "hsc_trust"])["unseen_patients"]
        .apply(lambda s: s.isna().any())
        .rename("has_na_counts")
        .reset_index()
    )

    out = band_cov.merge(na_cov, on=["quarter_ending", "hsc_trust"], how="outer")
    out["n_bands_present"] = out["n_bands_present"].fillna(0).astype(int)
    out["has_na_counts"] = out["has_na_counts"].fillna(True)

    out[source_label] = np.where(
        (out["n_bands_present"] == len(required_bands)) & (~out["has_na_counts"]),
        "complete",
        "incomplete",
    )

    return out[["quarter_ending", "hsc_trust", source_label]]


def strict_disagg_pivot(
    pre_df: pd.DataFrame, enc_df: pd.DataFrame, required_bands: list[str]
) -> pd.DataFrame:
    """
    Pivot table comparing strict completeness of wait band data at trust-quarter level for pre-encompass and encompass data.

    Parameters
    ----------
    pre_df : pd.DataFrame
        The pre-encompass dataframe to compare.
    enc_df : pd.DataFrame
        The Encompass dataframe to compare.

    Returns
    -------
    pd.DataFrame
        A dataframe with columns "pre_encompass" and "encompass" indicating the completeness of wait band data for each trust-quarter.

    Raises
    ------
    ValueError
        If the dataframe is missing any of the required columns.
    """
    pre = strict_disagg_completeness(pre_df, "pre_encompass", required_bands)
    enc = strict_disagg_completeness(enc_df, "encompass", required_bands)

    quarters = sorted(
        set(pre_df["quarter_ending"].dropna()) | set(enc_df["quarter_ending"].dropna())
    )
    grid = pd.MultiIndex.from_product(
        [quarters, STANDARD_TRUSTS], names=["quarter_ending", "hsc_trust"]
    ).to_frame(index=False)

    out = grid.merge(pre, on=["quarter_ending", "hsc_trust"], how="left").merge(
        enc, on=["quarter_ending", "hsc_trust"], how="left"
    )
    out["pre_encompass"] = out["pre_encompass"].fillna("incomplete")
    out["encompass"] = out["encompass"].fillna("incomplete")

    return out.sort_values(["quarter_ending", "hsc_trust"]).reset_index(drop=True)


# ---------------------------
# STACKING
# ---------------------------


def group_domains(df_name: str) -> str:
    """
    Return the domain of a dataframe based on its name, where domain refers to diagnostic, inpatient and outpatient.

    Parameters
    ----------
    df_name : str
        The name of the dataframe.

    Returns
    -------
    str
        The domain of the dataframe.

    Examples
    --------
    >>> group_domains("diagnostic_pre_encompass")
    "diagnostic"

    >>> group_domains("inpatients_day_enc_long")
    "inpatients_day"

    >>> group_domains("outpatients_pre_enc_long")
    "outpatients"
    """
    return get_domain_from_table_name(df_name)


def stack_all(table_dict: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Stack all dataframes in the given dictionary and add a domain column based on the dataframe name.

    Parameters
    ----------
    table_dict : dict
        A dictionary of dataframes to stack.

    Returns
    -------
    pd.DataFrame
        The stacked dataframe with a domain column.

    Examples
    --------
    >>> stacked_all = stack_all(CLEANED_DATAFRAMES)
    >>> stacked_all.head()
    """
    if not table_dict:
        return pd.DataFrame()

    parts = []
    for name, df in table_dict.items():
        x = df.copy()
        x["dataset"] = name
        x["domain"] = group_domains(name)
        parts.append(x)
    return pd.concat(parts, ignore_index=True)


def add_trust_mapping_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["hsc_trust_raw"] = out["hsc_trust"].astype("string")

    # Bundle explicit DPC trust labels into parent trust
    out["hsc_trust_reporting"] = (
        out["hsc_trust_raw"]
        .str.replace(
            r"^Dpc \((Belfast|Northern|South Eastern|Southern|Western)\)$",
            r"\1",
            regex=True,
        )
        .replace({"Dpc": "Dpc_Unassigned"})
    )

    out["trust_mapping_status"] = np.select(
        [
            out["hsc_trust_raw"].str.match(r"^Dpc \(", na=False),
            out["hsc_trust_raw"].eq("Dpc"),
        ],
        ["dpc_explicit_to_trust", "dpc_unassigned"],
        default="exact_trust",
    )
    out["trust_is_mapped"] = out["trust_mapping_status"] != "exact_trust"
    return out


# ---------------------------
# ADD FLAGS FOR THE DIFFERENT TIME PERIODS
# ---------------------------
def add_comparability_flag(stacked_all: pd.DataFrame) -> pd.DataFrame:
    """
    Add a flag to the stacked dataframe to indicate which time period each row belongs to.

    The flag takes one of the following values:

    - "pre_benchmark_window": rows where the source system is "pre_encompass" and the quarter ending is between PRE_TRANSITION_START and PRE_TRANSITION_END.
    - "encompass_comparable": rows where the source system is "encompass" and the quarter ending is on/after ENCOMPASS_START.
    - "transition_caveat": rows where the quarter ending is between TRANSITION_START and TRANSITION_END.
    - "out_of_scope": all other rows.

    Parameters
    ----------
    stacked_all : pd.DataFrame
        The stacked dataframe to add the flag to.

    Returns
    -------
    pd.DataFrame
        The dataframe with the added flag.
    """
    out = stacked_all.copy()
    out["comparability_flag"] = np.select(
        [
            (out["source_system"] == "pre_encompass")
            & (out["quarter_ending"] >= PRE_TRANSITION_START)
            & (out["quarter_ending"] <= PRE_TRANSITION_END),
            (out["source_system"] == "encompass")
            & (out["quarter_ending"] >= ENCOMPASS_START),
            (out["quarter_ending"] >= TRANSITION_START)
            & (out["quarter_ending"] <= TRANSITION_END),
        ],
        ["pre_benchmark_window", "encompass_comparable", "transition_caveat"],
        default="out_of_scope",
    )
    return out


def extract_encompass_comparable_from_dict(
    table_dict: dict[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    """
    Extract encompass comparable rows from the given dictionary where quarter
    ending is on/after ENCOMPASS_START.

    Parameters
    ----------
    table_dict : dict[str, pd.DataFrame]
        A dictionary where the keys are the table names and the values are the pandas DataFrames.

    Returns
    -------
    dict[str, pd.DataFrame]
        A dictionary with the same keys as the input, but values are filtered
        to encompass comparable quarters.
    """
    out = {}
    for name, df in table_dict.items():
        if "encompass" in name and "pre_encompass" not in name:
            out[name] = df[df["quarter_ending"] >= ENCOMPASS_START].copy()
    return out


# ---------------------------
# IO
# ---------------------------


# READING
def _latest_input_file(
    dataset_dir: Path, patterns: str | list[str], label: str
) -> Path:
    if isinstance(patterns, str):
        pattern_list = [patterns]
    else:
        pattern_list = patterns

    candidates = []
    for pattern in pattern_list:
        candidates.extend(dataset_dir.glob(pattern))
    candidates = sorted({p.resolve(): p for p in candidates}.values())
    if len(candidates) == 0:
        raise FileNotFoundError(
            f"Missing input file for {label}. Expected one of patterns: {pattern_list}"
        )
    # Prefer the most recently modified workbook so newly dropped quarter files
    # are automatically picked up (e.g., q3 replacing q2).
    return max(candidates, key=lambda p: p.stat().st_mtime)


def read_input_tables(dataset_dir: Path) -> dict[str, pd.DataFrame]:
    """
    Reads in the input tables from the given dataset directory.

    Parameters
    ----------
    dataset_dir : Path
        The path to the dataset directory.

    Returns
    -------
    dict[str, pd.DataFrame]
        A dictionary where the keys are the table names and the values are the pandas DataFrames.
    """
    diagnostic_path = _latest_input_file(
        dataset_dir,
        "hs-niwts-tables-diagnostic-waiting-times-*.xlsx",
        "diagnostic",
    )
    inpatients_path = _latest_input_file(
        dataset_dir,
        "hs-niwts-tables-inpatient-and-day-case-waiting-*.xlsx",
        "inpatients/day-case",
    )
    outpatients_path = _latest_input_file(
        dataset_dir, "hs-niwts-tables-outpatients-*.xlsx", "outpatients"
    )

    for p in [diagnostic_path, inpatients_path, outpatients_path]:
        if not p.exists():
            raise FileNotFoundError(f"Missing input file: {p}")

    diagnostic = pd.read_excel(diagnostic_path, sheet_name=[1, 2], header=0)
    inpatients_day = pd.read_excel(inpatients_path, sheet_name=[1, 2, 3, 4], header=0)
    outpatients = pd.read_excel(outpatients_path, sheet_name=[1, 2, 3, 4], header=0)

    (
        diagnostic_pre_encompass,
        diagnostic_encompass,
    ) = diagnostic.values()
    (
        inpatients_day_pre_encompass,
        inpatients_day_encompass,
        inpatients_day_summary,
        inpatients_day_spec_summary,
    ) = inpatients_day.values()
    (
        outpatients_pre_encompass,
        outpatients_encompass,
        outpatients_summary,
        outpatients_spec_summary,
    ) = outpatients.values()

    return {
        "diagnostic_pre_encompass": diagnostic_pre_encompass,
        "diagnostic_encompass": diagnostic_encompass,
        "inpatients_day_summary": inpatients_day_summary,
        "inpatients_day_spec_summary": inpatients_day_spec_summary,
        "inpatients_day_pre_encompass": inpatients_day_pre_encompass,
        "inpatients_day_encompass": inpatients_day_encompass,
        "outpatients_pre_encompass": outpatients_pre_encompass,
        "outpatients_encompass": outpatients_encompass,
        "outpatients_summary": outpatients_summary,
        "outpatients_spec_summary": outpatients_spec_summary,
    }


# WRITING
def export_df(df: pd.DataFrame, base_path: Path) -> None:
    """
    Exports a pandas DataFrame to a CSV and Parquet file at the given base path.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to be exported.
    base_path : Path
        The base path for the export files.

    Returns
    -------
    None
    """
    base_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path = base_path.with_suffix(".csv")
    parquet_path = base_path.with_suffix(".parquet")
    df.to_csv(csv_path, index=False)
    try:
        df.to_parquet(parquet_path, index=False)
    except Exception as exc:
        warnings.warn(f"Parquet export failed for {parquet_path.name}: {exc}")


def export_dict_tables(table_dict: dict[str, pd.DataFrame], out_dir: Path) -> None:
    """
    Exports a dictionary of pandas DataFrames to CSV and Parquet files at the given output directory.

    Parameters
    ----------
    table_dict : dict[str, pd.DataFrame]
        A dictionary where the keys are the table names and the values are the pandas DataFrames to be exported.
    out_dir : Path
        The output directory where the tables will be exported to.

    Returns
    -------
    None
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in table_dict.items():
        export_df(df, out_dir / name)


def enforce_model_date_cutoff(
    model_tables: dict[str, pd.DataFrame], cutoff: pd.Timestamp
) -> dict[str, pd.DataFrame]:
    """
    Enforce a minimum quarter cutoff across model tables.

    Rules:
    - `dim_date` is filtered to `quarter_ending >= cutoff`
    - Any model table with `date_id` is filtered to date ids retained in `dim_date`
    - Any model table with `quarter_ending` is directly filtered by cutoff
    """
    out = {name: df.copy() for name, df in model_tables.items()}

    if "dim_date" in out and "quarter_ending" in out["dim_date"].columns:
        dim_date = out["dim_date"].copy()
        dim_date["quarter_ending"] = pd.to_datetime(
            dim_date["quarter_ending"], errors="coerce"
        ).dt.normalize()
        out["dim_date"] = dim_date[dim_date["quarter_ending"] >= cutoff].copy()

    valid_date_ids: set[int] = set()
    if "dim_date" in out and "date_id" in out["dim_date"].columns:
        valid_date_ids = set(
            out["dim_date"]["date_id"].dropna().astype("int64").tolist()
        )

    for name, df in out.items():
        x = df.copy()
        if name != "dim_date" and "date_id" in x.columns and len(valid_date_ids) > 0:
            x = x[x["date_id"].isin(valid_date_ids)].copy()

        if "quarter_ending" in x.columns:
            q = pd.to_datetime(x["quarter_ending"], errors="coerce").dt.normalize()
            x = x[q >= cutoff].copy()

        out[name] = x

    return out


def resolve_trust_boundaries_geojson_path(dataset_dir: Path) -> Path | None:
    """
    Resolve a trust boundaries GeoJSON path from common locations.

    Search order:
    1) dataset_dir
    2) user's Downloads folder
    """
    candidates = [
        dataset_dir / "trustboundaries.geojson",
        dataset_dir / "trust_boundaries.geojson",
        Path.home() / "Downloads" / "trustboundaries.geojson",
        Path.home() / "Downloads" / "trust_boundaries.geojson",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def export_trust_boundaries_topojson(dataset_dir: Path, output_path: Path) -> None:
    """
    Convert trust boundaries GeoJSON to TopoJSON for Power BI Shape Map.

    If the source file or optional dependencies are missing, this function warns
    and returns without failing the full pipeline.
    """
    geojson_path = resolve_trust_boundaries_geojson_path(dataset_dir)
    if geojson_path is None:
        warnings.warn(
            "Trust boundaries GeoJSON not found. Checked datasets and Downloads."
        )
        return

    try:
        import geopandas as gpd
    except Exception as exc:
        warnings.warn(
            f"Skipping trust TopoJSON export: geopandas not available ({exc})"
        )
        return

    try:
        import topojson as tp
    except Exception as exc:
        warnings.warn(f"Skipping trust TopoJSON export: topojson not available ({exc})")
        return

    try:
        gdf = gpd.read_file(geojson_path)
        col_lookup = {str(c).lower(): c for c in gdf.columns}
        code_col = col_lookup.get("trustcode")
        name_col = col_lookup.get("trustname")
        geom_col = gdf.geometry.name

        if code_col is None or name_col is None:
            warnings.warn(
                f"Skipping trust TopoJSON export: expected TrustCode/TrustName columns not found in {geojson_path.name}"
            )
            return

        export_gdf = gdf[[code_col, name_col, geom_col]].rename(
            columns={code_col: "TrustCode", name_col: "TrustName"}
        )

        if export_gdf.crs is not None and export_gdf.crs.to_epsg() != 4326:
            export_gdf = export_gdf.to_crs(4326)

        topo = tp.Topology(export_gdf, prequantize=False)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        topo.to_json(str(output_path))
    except Exception as exc:
        warnings.warn(f"Trust TopoJSON export failed: {exc}")


# ---------------------------
#  MAIN
# ---------------------------


def main():
    dataset_dir = Path("../datasets")
    output_dir = Path("../outputs/waiting_lists_pipeline")

    raw_tables = read_input_tables(dataset_dir)

    # schema QA
    redundancy_check = verify_redundant_by_table(raw_tables, REDUNDANT_BY_TABLE)

    wait_band_raw_tables = {
        name: raw_tables[name] for name in WAIT_BAND_TABLES if name in raw_tables
    }
    summary_raw_tables = {
        name: raw_tables[name] for name in SUMMARY_TABLES if name in raw_tables
    }

    # clean (wait-band sheets)
    cleaned_wait_tables = {}
    for name, df in wait_band_raw_tables.items():
        cleaned_wait_tables[name] = total_cleanup(df, name)

    # clean (summary sheets: 3/4)
    cleaned_summary_tables = {}
    for name, df in summary_raw_tables.items():
        cleaned_summary_tables[name] = clean_summary_table(df, name)

    # melt (wait-band sheets only)
    melted_tables = {}
    for name, df in cleaned_wait_tables.items():
        melted_tables[name] = melt_wait_bands_only(df, GRAIN_COLS[name])

    # collapse (wait-band sheets only)
    collapsed_tables = {}
    for name, df in melted_tables.items():
        collapsed = grouped_bands(df, GRAIN_COLS[name], name)
        collapsed = add_specialty_simplified_column(collapsed, name)
        collapsed = add_wait_band_sort_column(collapsed, name)
        collapsed_tables[name] = sort_wait_band_rows(collapsed)

    # stack once, then flag once
    stacked_all = stack_all(collapsed_tables)
    stacked_all = add_comparability_flag(stacked_all)
    stacked_all = add_trust_mapping_columns(stacked_all)
    stacked_all = add_targets_column(stacked_all)
    stacked_all = add_wait_band_sort_column(stacked_all)
    stacked_all = sort_wait_band_rows(stacked_all)

    summary_date_tables = {
        name: df
        for name, df in cleaned_summary_tables.items()
        if name.endswith("_summary") and "_spec_" not in name
    }
    summary_specialty_tables = {
        name: df
        for name, df in cleaned_summary_tables.items()
        if "_spec_summary" in name
    }
    summary_by_date = stack_all(summary_date_tables)
    summary_by_specialty = stack_all(summary_specialty_tables)

    # Trust-level interpolated quantiles (median + p95) from wait-band distributions.
    interpolated_summary_by_date, interpolated_summary_by_specialty = (
        build_interpolated_summary_tables(cleaned_wait_tables)
    )
    interpolated_quantiles_unified = build_interpolated_quantiles_unified(
        cleaned_wait_tables
    )

    if "hsc_trust" in summary_by_date.columns:
        summary_by_date["hsc_trust_reporting"] = (
            summary_by_date["hsc_trust"]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
            .fillna("All")
        )
    else:
        summary_by_date["hsc_trust_reporting"] = pd.Series(
            "All", index=summary_by_date.index, dtype="string"
        )

    if "hsc_trust" in summary_by_specialty.columns:
        summary_by_specialty["hsc_trust_reporting"] = (
            summary_by_specialty["hsc_trust"]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
            .fillna("All")
        )
    else:
        summary_by_specialty["hsc_trust_reporting"] = pd.Series(
            "All", index=summary_by_specialty.index, dtype="string"
        )

    summary_by_date = summary_by_date.merge(
        interpolated_summary_by_date,
        on=["quarter_ending", "domain", "hsc_trust_reporting"],
        how="outer",
    )
    summary_by_date["hsc_trust"] = (
        summary_by_date.get("hsc_trust", pd.Series(pd.NA, index=summary_by_date.index))
        .astype("string")
        .replace("", pd.NA)
    )
    summary_by_date["hsc_trust"] = summary_by_date["hsc_trust"].fillna(
        summary_by_date["hsc_trust_reporting"]
    )
    if "dataset" not in summary_by_date.columns:
        summary_by_date["dataset"] = pd.Series(
            pd.NA, index=summary_by_date.index, dtype="string"
        )
    summary_by_date["dataset"] = (
        summary_by_date["dataset"]
        .astype("string")
        .fillna(summary_by_date["interpolated_dataset"])
    )

    summary_by_specialty = summary_by_specialty.merge(
        interpolated_summary_by_specialty,
        on=[
            "quarter_ending",
            "domain",
            "hsc_trust_reporting",
            "specialty",
            "specialty_simplified",
        ],
        how="outer",
    )
    summary_by_specialty["hsc_trust"] = (
        summary_by_specialty.get(
            "hsc_trust", pd.Series(pd.NA, index=summary_by_specialty.index)
        )
        .astype("string")
        .replace("", pd.NA)
    )
    summary_by_specialty["hsc_trust"] = summary_by_specialty["hsc_trust"].fillna(
        summary_by_specialty["hsc_trust_reporting"]
    )
    if "dataset" not in summary_by_specialty.columns:
        summary_by_specialty["dataset"] = pd.Series(
            pd.NA, index=summary_by_specialty.index, dtype="string"
        )
    summary_by_specialty["dataset"] = (
        summary_by_specialty["dataset"]
        .astype("string")
        .fillna(summary_by_specialty["interpolated_dataset"])
    )
    if "specialty_mapping_status" in summary_by_specialty.columns:
        summary_by_specialty["specialty_mapping_status"] = (
            summary_by_specialty["specialty_mapping_status"]
            .astype("string")
            .fillna("interpolated_from_wait_bands")
        )

    for col in ["interp_unseen_patients"]:
        if col in summary_by_date.columns:
            summary_by_date[col] = pd.to_numeric(
                summary_by_date[col], errors="coerce"
            ).astype("Int64")
        if col in summary_by_specialty.columns:
            summary_by_specialty[col] = pd.to_numeric(
                summary_by_specialty[col], errors="coerce"
            ).astype("Int64")
    for col in ["interp_median_weeks", "interp_p95_weeks"]:
        if col in summary_by_date.columns:
            summary_by_date[col] = pd.to_numeric(
                summary_by_date[col], errors="coerce"
            ).astype("Float64")
        if col in summary_by_specialty.columns:
            summary_by_specialty[col] = pd.to_numeric(
                summary_by_specialty[col], errors="coerce"
            ).astype("Float64")

    diagnostic_wide_tables = {
        name: df.copy()
        for name, df in cleaned_wait_tables.items()
        if name.startswith("diagnostic")
    }
    diagnostic_quantiles_fact = stack_all(
        {
            name: df[
                [
                    c
                    for c in [
                        "quarter_ending",
                        "hsc_trust",
                        "diagnostic_service",
                        "category",
                        "source_system",
                        "diag_total",
                        "diag_median_weeks",
                        "diag_p95_weeks",
                    ]
                    if c in df.columns
                ]
            ].copy()
            for name, df in diagnostic_wide_tables.items()
        }
    )
    diagnostic_wide_stack = stack_all(diagnostic_wide_tables)
    diagnostic_quantiles_by_quarter = build_diagnostic_quantiles_table(
        diagnostic_wide_stack, ["quarter_ending"], "quarter"
    )
    diagnostic_quantiles_by_quarter_diagnostic_service = (
        build_diagnostic_quantiles_table(
            diagnostic_wide_stack,
            ["quarter_ending", "diagnostic_service"],
            "quarter_diagnostic_service",
        )
    )
    diagnostic_quantiles_by_quarter_trust = build_diagnostic_quantiles_table(
        diagnostic_wide_stack, ["quarter_ending", "hsc_trust"], "quarter_trust"
    )
    if "management" in diagnostic_wide_stack.columns:
        diagnostic_quantiles_by_quarter_management = build_diagnostic_quantiles_table(
            diagnostic_wide_stack,
            ["quarter_ending", "management"],
            "quarter_management",
        )
    else:
        diagnostic_quantiles_by_quarter_management = pd.DataFrame(
            columns=[
                "quarter_ending",
                "management",
                "source_system",
                "diag_total",
                "diag_median_weeks",
                "diag_p95_weeks",
                "quantile_grain",
                "domain",
            ]
        )
        log_decision(
            step="diagnostic_quantiles",
            dataset="diagnostic",
            decision="Skipped quarter_management aggregation",
            rationale="management is not present in diagnostic tables",
        )

    # keep only benchmark + encompass comparable period
    reporting_stack_detail = stacked_all[
        (stacked_all["comparability_flag"] == "pre_benchmark_window")
        | (stacked_all["comparability_flag"] == "encompass_comparable")
    ].copy()
    if TARGETS_COLUMN_NAME not in reporting_stack_detail.columns:
        reporting_stack_detail = add_targets_column(reporting_stack_detail)

    # optional bundled trust reporting table
    bundle_keys = [
        c
        for c in reporting_stack_detail.columns
        if c
        not in [
            "unseen_patients",
            "hsc_trust",
            "hsc_trust_raw",
            "hsc_trust_reporting",
            "trust_mapping_status",
            "trust_is_mapped",
            "specialty",
        ]
    ]
    bundle_keys.append("hsc_trust_reporting")

    reporting_stack = reporting_stack_detail.groupby(
        bundle_keys, as_index=False, observed=True, dropna=False
    )["unseen_patients"].agg(sum_complete_counts)
    reporting_stack = add_targets_column(reporting_stack)
    reporting_stack = add_wait_band_sort_column(reporting_stack)
    reporting_stack = add_wait_band_key(reporting_stack)
    reporting_stack = sort_wait_band_rows(reporting_stack)
    if TARGETS_COLUMN_NAME not in reporting_stack.columns:
        raise ValueError(f"{TARGETS_COLUMN_NAME} was not created in reporting_stack")

    # Specialty-target fact needed for specialty matrix by target status.
    summary_by_specialty_targets = build_summary_by_specialty_targets(reporting_stack)
    summary_by_specialty_targets_raw = build_summary_by_specialty_targets_raw(
        reporting_stack_detail
    )

    # Build conformed specialty dim from both detail and summary specialty facts.
    specialty_dim_parts = [reporting_stack[["domain", "specialty_simplified"]].copy()]
    if {"domain", "specialty_simplified"}.issubset(summary_by_specialty.columns):
        specialty_dim_parts.append(
            summary_by_specialty[["domain", "specialty_simplified"]].copy()
        )
    specialty_dim_source = pd.concat(specialty_dim_parts, ignore_index=True)
    dim_specialty = build_dim_specialty(specialty_dim_source)

    # Add specialty_id to the reporting fact grain via domain + specialty_simplified.
    if len(dim_specialty) > 0:
        reporting_stack = reporting_stack.merge(
            dim_specialty[["specialty_id", "domain", "specialty_simplified"]],
            on=["domain", "specialty_simplified"],
            how="left",
        )
        reporting_stack["specialty_id"] = reporting_stack["specialty_id"].astype(
            "Int64"
        )
    else:
        reporting_stack["specialty_id"] = pd.Series(
            pd.NA, index=reporting_stack.index, dtype="Int64"
        )

    # Add specialty_id to summary_by_specialty for direct relationship to dim_specialty.
    if len(dim_specialty) > 0 and {"domain", "specialty_simplified"}.issubset(
        summary_by_specialty.columns
    ):
        summary_by_specialty = summary_by_specialty.merge(
            dim_specialty[["specialty_id", "domain", "specialty_simplified"]],
            on=["domain", "specialty_simplified"],
            how="left",
        )
        summary_by_specialty["specialty_id"] = summary_by_specialty[
            "specialty_id"
        ].astype("Int64")
    else:
        summary_by_specialty["specialty_id"] = pd.Series(
            pd.NA, index=summary_by_specialty.index, dtype="Int64"
        )

    # Add specialty_id to summary_by_specialty_targets for direct relationship.
    if len(dim_specialty) > 0 and {"domain", "specialty_simplified"}.issubset(
        summary_by_specialty_targets.columns
    ):
        summary_by_specialty_targets = summary_by_specialty_targets.merge(
            dim_specialty[["specialty_id", "domain", "specialty_simplified"]],
            on=["domain", "specialty_simplified"],
            how="left",
        )
        summary_by_specialty_targets["specialty_id"] = summary_by_specialty_targets[
            "specialty_id"
        ].astype("Int64")
    else:
        summary_by_specialty_targets["specialty_id"] = pd.Series(
            pd.NA, index=summary_by_specialty_targets.index, dtype="Int64"
        )

    # Add specialty_id to raw specialty targets fact via simplified specialty.
    if len(dim_specialty) > 0 and {"domain", "specialty_simplified"}.issubset(
        summary_by_specialty_targets_raw.columns
    ):
        summary_by_specialty_targets_raw = summary_by_specialty_targets_raw.merge(
            dim_specialty[["specialty_id", "domain", "specialty_simplified"]],
            on=["domain", "specialty_simplified"],
            how="left",
        )
        summary_by_specialty_targets_raw["specialty_id"] = (
            summary_by_specialty_targets_raw["specialty_id"].astype("Int64")
        )
    else:
        summary_by_specialty_targets_raw["specialty_id"] = pd.Series(
            pd.NA, index=summary_by_specialty_targets_raw.index, dtype="Int64"
        )

    # 3 fact tables
    diagnostics_fact = reporting_stack[reporting_stack["domain"] == "diagnostic"].copy()
    inpatients_fact = reporting_stack[
        reporting_stack["domain"] == "inpatients_day"
    ].copy()
    outpatients_fact = reporting_stack[
        reporting_stack["domain"] == "outpatients"
    ].copy()

    # optional period-only outputs
    historical_pre_encompass = reporting_stack[
        reporting_stack["comparability_flag"] == "pre_benchmark_window"
    ].copy()
    encompass_comparable_period = reporting_stack[
        reporting_stack["comparability_flag"] == "encompass_comparable"
    ].copy()
    transition_period_observational = stacked_all[
        stacked_all["comparability_flag"] == "transition_caveat"
    ].copy()

    # strict completeness flags (trust-quarter, per domain)
    diagnostic_strict = strict_disagg_pivot(
        collapsed_tables["diagnostic_pre_encompass"],
        collapsed_tables["diagnostic_encompass"],
        REQUIRED_BANDS_BY_DOMAIN["diagnostic"],
    )
    inpatients_strict = strict_disagg_pivot(
        collapsed_tables["inpatients_day_pre_encompass"],
        collapsed_tables["inpatients_day_encompass"],
        REQUIRED_BANDS_BY_DOMAIN["inpatients_day"],
    )
    outpatients_strict = strict_disagg_pivot(
        collapsed_tables["outpatients_pre_encompass"],
        collapsed_tables["outpatients_encompass"],
        REQUIRED_BANDS_BY_DOMAIN["outpatients"],
    )

    transition_completeness_flags = pd.concat(
        [
            diagnostic_strict.assign(domain="diagnostic"),
            inpatients_strict.assign(domain="inpatients_day"),
            outpatients_strict.assign(domain="outpatients"),
        ],
        ignore_index=True,
    )

    # Encompass comparable probe (melted, uncollapsed)
    encompass_not_collapsed = stack_all(
        extract_encompass_comparable_from_dict(melted_tables)
    )

    analysis_windows = pd.DataFrame(
        [
            {
                "window": "pre_benchmark_window",
                "start": PRE_TRANSITION_START,
                "end": PRE_TRANSITION_END,
                "purpose": "Historical pre-transition context",
            },
            {
                "window": "transition_caveat",
                "start": TRANSITION_START,
                "end": TRANSITION_END,
                "purpose": "Transition period, observational only",
            },
            {
                "window": "encompass_comparable",
                "start": ENCOMPASS_START,
                "end": pd.NaT,
                "purpose": "All comparable encompass quarters (>= ENCOMPASS_START)",
            },
        ]
    )

    dim_trust = build_dim_trust(reporting_stack, reporting_stack_detail)
    date_dim_sources = [reporting_stack[["quarter_ending"]].copy()]
    if "quarter_ending" in summary_by_date.columns:
        date_dim_sources.append(summary_by_date[["quarter_ending"]].copy())
    if "quarter_ending" in summary_by_specialty.columns:
        date_dim_sources.append(summary_by_specialty[["quarter_ending"]].copy())
    if "quarter_ending" in summary_by_specialty_targets.columns:
        date_dim_sources.append(summary_by_specialty_targets[["quarter_ending"]].copy())
    if "quarter_ending" in diagnostic_quantiles_fact.columns:
        date_dim_sources.append(diagnostic_quantiles_fact[["quarter_ending"]].copy())
    if "quarter_ending" in interpolated_quantiles_unified.columns:
        date_dim_sources.append(
            interpolated_quantiles_unified[["quarter_ending"]].copy()
        )
    dim_date_source = pd.concat(date_dim_sources, ignore_index=True)
    dim_date = build_dim_date(dim_date_source)
    dim_wait_band = build_dim_wait_band(reporting_stack)
    dim_target_status = build_dim_target_status(reporting_stack)
    dim_source_system = build_dim_source_system(reporting_stack)
    dim_domain = build_dim_domain(reporting_stack)
    dim_comparability_window = build_dim_comparability_window(analysis_windows)

    # Include any aggregate trust labels used in summary/quantile facts
    # (e.g., 'All') so trust_id mapping remains complete.
    trust_label_parts = []
    if "hsc_trust" in summary_by_date.columns:
        trust_label_parts.append(summary_by_date["hsc_trust"].fillna("All"))
    if "hsc_trust" in summary_by_specialty.columns:
        trust_label_parts.append(summary_by_specialty["hsc_trust"])
    if "hsc_trust" in diagnostic_quantiles_fact.columns:
        trust_label_parts.append(diagnostic_quantiles_fact["hsc_trust"])
    if "hsc_trust_reporting" in interpolated_quantiles_unified.columns:
        trust_label_parts.append(interpolated_quantiles_unified["hsc_trust_reporting"])
    if len(trust_label_parts) > 0:
        dim_trust = extend_dim_trust_with_labels(
            dim_trust, pd.concat(trust_label_parts, ignore_index=True)
        )

    if (
        len(dim_target_status) > 0
        and TARGETS_COLUMN_NAME in summary_by_specialty_targets
    ):
        summary_by_specialty_targets = summary_by_specialty_targets.merge(
            dim_target_status[["target_status_id", TARGETS_COLUMN_NAME]],
            on=TARGETS_COLUMN_NAME,
            how="left",
        )
        summary_by_specialty_targets["target_status_id"] = summary_by_specialty_targets[
            "target_status_id"
        ].astype("Int64")
    else:
        summary_by_specialty_targets["target_status_id"] = pd.Series(
            pd.NA, index=summary_by_specialty_targets.index, dtype="Int64"
        )

    if (
        len(dim_target_status) > 0
        and TARGETS_COLUMN_NAME in summary_by_specialty_targets_raw
    ):
        summary_by_specialty_targets_raw = summary_by_specialty_targets_raw.merge(
            dim_target_status[["target_status_id", TARGETS_COLUMN_NAME]],
            on=TARGETS_COLUMN_NAME,
            how="left",
        )
        summary_by_specialty_targets_raw["target_status_id"] = (
            summary_by_specialty_targets_raw["target_status_id"].astype("Int64")
        )
    else:
        summary_by_specialty_targets_raw["target_status_id"] = pd.Series(
            pd.NA, index=summary_by_specialty_targets_raw.index, dtype="Int64"
        )

    # ---------------------------
    # MODEL FACTS WITH SURROGATE IDS
    # ---------------------------
    fact_wait_bands = reporting_stack.copy()
    fact_summary_by_date = summary_by_date.copy()
    fact_summary_by_specialty = summary_by_specialty.copy()
    fact_summary_by_specialty_targets = summary_by_specialty_targets.copy()
    fact_summary_by_specialty_targets_raw = summary_by_specialty_targets_raw.copy()
    fact_summary_by_diagnostic = diagnostic_quantiles_fact.copy()
    fact_interpolated_quantiles_unified = interpolated_quantiles_unified.copy()
    if "diag_total" in fact_summary_by_diagnostic.columns:
        fact_summary_by_diagnostic = fact_summary_by_diagnostic.rename(
            columns={"diag_total": "unseen_patients"}
        )

    # Date and domain ids for all model facts.
    fact_wait_bands = map_id_from_dim(
        fact_wait_bands, dim_date, "date_id", "quarter_ending", "quarter_ending"
    )
    fact_wait_bands = map_id_from_dim(
        fact_wait_bands, dim_domain, "domain_id", "domain", "domain"
    )

    if "hsc_trust" in fact_summary_by_date.columns:
        # Summary-by-date rows are aggregate level; if trust is blank, treat as All.
        fact_summary_by_date["hsc_trust"] = (
            fact_summary_by_date["hsc_trust"]
            .astype("string")
            .str.strip()
            .fillna("All")
            .replace("", "All")
        )
    fact_summary_by_date = map_id_from_dim(
        fact_summary_by_date, dim_date, "date_id", "quarter_ending", "quarter_ending"
    )
    fact_summary_by_date = map_id_from_dim(
        fact_summary_by_date, dim_domain, "domain_id", "domain", "domain"
    )

    fact_summary_by_specialty = map_id_from_dim(
        fact_summary_by_specialty,
        dim_date,
        "date_id",
        "quarter_ending",
        "quarter_ending",
    )
    fact_summary_by_specialty = map_id_from_dim(
        fact_summary_by_specialty, dim_domain, "domain_id", "domain", "domain"
    )

    fact_summary_by_specialty_targets = map_id_from_dim(
        fact_summary_by_specialty_targets,
        dim_date,
        "date_id",
        "quarter_ending",
        "quarter_ending",
    )
    fact_summary_by_specialty_targets = map_id_from_dim(
        fact_summary_by_specialty_targets, dim_domain, "domain_id", "domain", "domain"
    )

    fact_summary_by_specialty_targets_raw = map_id_from_dim(
        fact_summary_by_specialty_targets_raw,
        dim_date,
        "date_id",
        "quarter_ending",
        "quarter_ending",
    )
    fact_summary_by_specialty_targets_raw = map_id_from_dim(
        fact_summary_by_specialty_targets_raw,
        dim_domain,
        "domain_id",
        "domain",
        "domain",
    )

    fact_summary_by_diagnostic = map_id_from_dim(
        fact_summary_by_diagnostic,
        dim_date,
        "date_id",
        "quarter_ending",
        "quarter_ending",
    )
    fact_summary_by_diagnostic = map_id_from_dim(
        fact_summary_by_diagnostic, dim_domain, "domain_id", "domain", "domain"
    )
    fact_interpolated_quantiles_unified = map_id_from_dim(
        fact_interpolated_quantiles_unified,
        dim_date,
        "date_id",
        "quarter_ending",
        "quarter_ending",
    )
    fact_interpolated_quantiles_unified = map_id_from_dim(
        fact_interpolated_quantiles_unified,
        dim_domain,
        "domain_id",
        "domain",
        "domain",
    )

    # Trust ids (trust key column differs by fact).
    fact_wait_bands = map_id_from_dim(
        fact_wait_bands,
        dim_trust,
        "trust_id",
        "hsc_trust_reporting",
        "hsc_trust_reporting",
    )
    fact_summary_by_specialty_targets = map_id_from_dim(
        fact_summary_by_specialty_targets,
        dim_trust,
        "trust_id",
        "hsc_trust_reporting",
        "hsc_trust_reporting",
    )
    fact_summary_by_specialty_targets_raw = map_id_from_dim(
        fact_summary_by_specialty_targets_raw,
        dim_trust,
        "trust_id",
        "hsc_trust_reporting",
        "hsc_trust_reporting",
    )
    fact_summary_by_specialty = map_id_from_dim(
        fact_summary_by_specialty,
        dim_trust,
        "trust_id",
        "hsc_trust_reporting",
        "hsc_trust_reporting",
    )
    fact_summary_by_diagnostic = map_id_from_dim(
        fact_summary_by_diagnostic,
        dim_trust,
        "trust_id",
        "hsc_trust",
        "hsc_trust_reporting",
    )
    fact_summary_by_date = map_id_from_dim(
        fact_summary_by_date,
        dim_trust,
        "trust_id",
        "hsc_trust_reporting",
        "hsc_trust_reporting",
    )
    fact_interpolated_quantiles_unified = map_id_from_dim(
        fact_interpolated_quantiles_unified,
        dim_trust,
        "trust_id",
        "hsc_trust_reporting",
        "hsc_trust_reporting",
    )

    # Optional ids by fact grain.
    fact_wait_bands = map_id_from_dim(
        fact_wait_bands,
        dim_source_system,
        "source_system_id",
        "source_system",
        "source_system",
    )
    fact_summary_by_diagnostic = map_id_from_dim(
        fact_summary_by_diagnostic,
        dim_source_system,
        "source_system_id",
        "source_system",
        "source_system",
    )
    fact_summary_by_specialty_targets_raw = map_id_from_dim(
        fact_summary_by_specialty_targets_raw,
        dim_source_system,
        "source_system_id",
        "source_system",
        "source_system",
    )
    fact_interpolated_quantiles_unified = map_id_from_dim(
        fact_interpolated_quantiles_unified,
        dim_source_system,
        "source_system_id",
        "source_system",
        "source_system",
    )
    fact_wait_bands = map_id_from_dim(
        fact_wait_bands,
        dim_wait_band,
        "wait_band_id",
        WAIT_BAND_KEY_COLUMN,
        WAIT_BAND_KEY_COLUMN,
    )
    fact_wait_bands = map_id_from_dim(
        fact_wait_bands,
        dim_target_status,
        "target_status_id",
        TARGETS_COLUMN_NAME,
        TARGETS_COLUMN_NAME,
    )
    fact_wait_bands = map_id_from_dim(
        fact_wait_bands,
        dim_comparability_window,
        "comparability_window_id",
        "comparability_flag",
        "comparability_flag",
    )

    log_decision(
        step="analysis_windows",
        dataset="global",
        decision="Defined analysis windows and comparability flags",
        rationale="Separate defensible benchmark period from transition period and first comparable encompass point",
    )

    decision_log_df = get_decision_log()

    # exports: raw transformed tables
    export_dict_tables(cleaned_wait_tables, output_dir / "tables" / "cleaned")
    export_dict_tables(
        cleaned_summary_tables, output_dir / "tables" / "summary_cleaned"
    )
    export_dict_tables(melted_tables, output_dir / "tables" / "melted")
    export_dict_tables(collapsed_tables, output_dir / "tables" / "collapsed")

    # exports: reporting
    export_df(analysis_windows, output_dir / "reporting" / "analysis_windows")
    export_df(stacked_all, output_dir / "reporting" / "stacked_all_with_flags")
    export_df(reporting_stack, output_dir / "reporting" / "reporting_stack")
    export_trust_boundaries_topojson(
        dataset_dir, output_dir / "reporting" / "trustboundaries.topojson"
    )
    export_df(dim_trust, output_dir / "reporting" / "dim_trust")
    export_df(dim_specialty, output_dir / "reporting" / "dim_specialty")
    export_df(dim_date, output_dir / "reporting" / "dim_date")
    export_df(dim_wait_band, output_dir / "reporting" / "dim_wait_band")
    export_df(dim_target_status, output_dir / "reporting" / "dim_target_status")
    export_df(dim_source_system, output_dir / "reporting" / "dim_source_system")
    export_df(dim_domain, output_dir / "reporting" / "dim_domain")
    export_df(
        dim_comparability_window, output_dir / "reporting" / "dim_comparability_window"
    )
    export_df(summary_by_date, output_dir / "reporting" / "summary_by_date")
    export_df(summary_by_specialty, output_dir / "reporting" / "summary_by_specialty")
    export_df(
        summary_by_specialty_targets,
        output_dir / "reporting" / "summary_by_specialty_targets",
    )
    export_df(
        summary_by_specialty_targets_raw,
        output_dir / "reporting" / "summary_by_specialty_targets_raw",
    )
    export_df(
        diagnostic_quantiles_fact,
        output_dir / "reporting" / "diagnostic_quantiles_fact",
    )
    # Fact-style aliases for cleaner BI naming.
    export_df(reporting_stack, output_dir / "reporting" / "fact_wait_bands")
    export_df(fact_summary_by_date, output_dir / "reporting" / "fact_summary_by_date")
    export_df(
        summary_by_specialty,
        output_dir / "reporting" / "fact_summary_by_specialty",
    )
    export_df(
        summary_by_specialty_targets,
        output_dir / "reporting" / "fact_summary_by_specialty_targets",
    )
    export_df(
        summary_by_specialty_targets_raw,
        output_dir / "reporting" / "fact_summary_by_specialty_targets_raw",
    )
    export_df(
        fact_summary_by_diagnostic,
        output_dir / "reporting" / "fact_summary_by_diagnostic",
    )
    export_df(
        fact_interpolated_quantiles_unified,
        output_dir / "reporting" / "fact_interpolated_quantiles_unified",
    )
    export_df(
        diagnostic_quantiles_by_quarter,
        output_dir / "reporting" / "diagnostic_quantiles_by_quarter",
    )
    export_df(
        diagnostic_quantiles_by_quarter_diagnostic_service,
        output_dir / "reporting" / "diagnostic_quantiles_by_quarter_diagnostic_service",
    )
    export_df(
        diagnostic_quantiles_by_quarter_trust,
        output_dir / "reporting" / "diagnostic_quantiles_by_quarter_trust",
    )
    export_df(
        diagnostic_quantiles_by_quarter_management,
        output_dir / "reporting" / "diagnostic_quantiles_by_quarter_management",
    )
    if EXPORT_DOMAIN_FACT_TABLES:
        export_df(diagnostics_fact, output_dir / "reporting" / "diagnostics_fact")
        export_df(inpatients_fact, output_dir / "reporting" / "inpatients_fact")
        export_df(outpatients_fact, output_dir / "reporting" / "outpatients_fact")
    export_df(
        historical_pre_encompass, output_dir / "reporting" / "historical_pre_encompass"
    )
    export_df(
        encompass_comparable_period,
        output_dir / "reporting" / "encompass_comparable_period",
    )
    export_df(
        transition_period_observational,
        output_dir / "reporting" / "transition_period_observational",
    )

    # exports: model (curated tables for BI model building)
    # Keep model facts lean: conformed dimension IDs + measures + only
    # unavoidable degenerate attributes (e.g., raw specialty label).
    fact_wait_bands_model_cols = [
        "date_id",
        "trust_id",
        "domain_id",
        "source_system_id",
        "specialty_id",
        "target_status_id",
        "wait_band_id",
        "comparability_window_id",
        "diagnostic_service",
        "category",
        "management",
        "programme_of_care",
        "unseen_patients",
    ]
    fact_summary_by_specialty_model_cols = [
        "date_id",
        "trust_id",
        "domain_id",
        "specialty_id",
        "specialty",
        "unseen_patients",
        "median_weeks",
        "p95_weeks",
        "interp_unseen_patients",
        "interp_median_weeks",
        "interp_p95_weeks",
    ]
    fact_summary_by_date_model_cols = [
        "date_id",
        "trust_id",
        "domain_id",
        "unseen_patients",
        "median_weeks",
        "p95_weeks",
        "interp_unseen_patients",
        "interp_median_weeks",
        "interp_p95_weeks",
    ]
    fact_summary_by_specialty_targets_model_cols = [
        "date_id",
        "trust_id",
        "domain_id",
        "specialty_id",
        "target_status_id",
        "unseen_patients",
        "specialty_total_unseen",
        "target_share_within_specialty",
    ]
    fact_summary_by_specialty_targets_raw_model_cols = [
        "date_id",
        "trust_id",
        "domain_id",
        "source_system_id",
        "specialty_id",
        "target_status_id",
        "specialty",
        "unseen_patients",
        "specialty_total_unseen",
        "target_share_within_specialty",
    ]
    fact_summary_by_diagnostic_model_cols = [
        "date_id",
        "trust_id",
        "domain_id",
        "source_system_id",
        "diagnostic_service",
        "category",
        "unseen_patients",
        "diag_median_weeks",
        "diag_p95_weeks",
    ]
    fact_interpolated_quantiles_unified_model_cols = [
        "date_id",
        "trust_id",
        "domain_id",
        "source_system_id",
        "interp_unseen_patients",
        "interp_median_weeks",
        "interp_p95_weeks",
        "quantile_method",
    ]

    fact_wait_bands_model = fact_wait_bands[
        [c for c in fact_wait_bands_model_cols if c in fact_wait_bands.columns]
    ].copy()
    fact_summary_by_specialty_model = fact_summary_by_specialty[
        [
            c
            for c in fact_summary_by_specialty_model_cols
            if c in fact_summary_by_specialty.columns
        ]
    ].copy()
    fact_summary_by_date_model = fact_summary_by_date[
        [
            c
            for c in fact_summary_by_date_model_cols
            if c in fact_summary_by_date.columns
        ]
    ].copy()
    fact_summary_by_specialty_targets_model = fact_summary_by_specialty_targets[
        [
            c
            for c in fact_summary_by_specialty_targets_model_cols
            if c in fact_summary_by_specialty_targets.columns
        ]
    ].copy()
    fact_summary_by_specialty_targets_raw_model = fact_summary_by_specialty_targets_raw[
        [
            c
            for c in fact_summary_by_specialty_targets_raw_model_cols
            if c in fact_summary_by_specialty_targets_raw.columns
        ]
    ].copy()
    fact_summary_by_diagnostic_model = fact_summary_by_diagnostic[
        [
            c
            for c in fact_summary_by_diagnostic_model_cols
            if c in fact_summary_by_diagnostic.columns
        ]
    ].copy()
    fact_interpolated_quantiles_unified_model = fact_interpolated_quantiles_unified[
        [
            c
            for c in fact_interpolated_quantiles_unified_model_cols
            if c in fact_interpolated_quantiles_unified.columns
        ]
    ].copy()

    model_dir = output_dir / "model"
    model_tables = {
        # dimensions
        "dim_date": dim_date,
        "dim_trust": dim_trust,
        "dim_domain": dim_domain,
        "dim_specialty": dim_specialty,
        "dim_target_status": dim_target_status,
        "dim_source_system": dim_source_system,
        "dim_wait_band": dim_wait_band,
        "dim_comparability_window": dim_comparability_window,
        # facts
        "fact_wait_bands": fact_wait_bands_model,
        "fact_summary_by_date": fact_summary_by_date_model,
        "fact_summary_by_specialty": fact_summary_by_specialty_model,
        "fact_summary_by_specialty_targets": fact_summary_by_specialty_targets_model,
        "fact_summary_by_specialty_targets_raw": fact_summary_by_specialty_targets_raw_model,
        "fact_summary_by_diagnostic": fact_summary_by_diagnostic_model,
        "fact_interpolated_quantiles_unified": fact_interpolated_quantiles_unified_model,
    }
    model_tables = enforce_model_date_cutoff(model_tables, PRE_TRANSITION_START)
    export_dict_tables(model_tables, model_dir)

    # exports: QA
    export_df(redundancy_check, output_dir / "qa" / "redundant_verification")
    export_df(
        transition_completeness_flags,
        output_dir / "qa" / "transition_completeness_flags",
    )
    export_df(decision_log_df, output_dir / "qa" / "decision_log")

    # exports: Sep-2025 deep probe
    export_df(encompass_not_collapsed, output_dir / "probe" / "encompass_not_collapsed")

    print(f"Pipeline complete. Outputs: {output_dir.resolve()}")


if __name__ == "__main__":
    main()
