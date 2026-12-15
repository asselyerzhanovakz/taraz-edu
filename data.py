"""Seed data supplied for the EduAccess Taraz prototype.

IMPORTANT: these are user-provided illustrative inputs, not independently verified
official statistics. Verify every coordinate, capacity, population estimate and
classification before using results for policy or competition claims.
"""
import pandas as pd

DISTRICTS_DATA = [
    ("Шолдала*", 42.8455, 71.2980, 15.0, 0.36, True),
    ("Кумшагал*", 42.8620, 71.3350, 12.0, 0.35, True),
    ("Сахпоселок*", 42.9210, 71.4350, 12.0, 0.33, True),
    ("Байтерек (13 мкр)", 42.8850, 71.3320, 22.0, 0.38, True),
    ("Улы Дала (15 мкр)", 42.8805, 71.3210, 28.0, 0.40, True),
    ("Карасу (5 мкр)", 42.8935, 71.3520, 18.0, 0.31, False),
    ("Солнечный", 42.8840, 71.3440, 18.0, 0.32, False),
    ("Центр-Север (Пушкина)", 42.9080, 71.3850, 15.0, 0.28, False),
    ("Акбулак (1 мкр)", 42.8975, 71.3680, 18.0, 0.30, False),
    ("Центр", 42.9000, 71.3770, 25.0, 0.27, False),
    ("Салтанат (4 мкр)", 42.8955, 71.3590, 20.0, 0.31, False),
    ("Астана (12 мкр)", 42.8910, 71.3450, 25.0, 0.34, False),
    ("Талас (3 мкр)", 42.8920, 71.3630, 18.0, 0.30, False),
    ("Жайлау (6 мкр)", 42.8890, 71.3560, 20.0, 0.31, False),
    ("Самал (7 мкр)", 42.8870, 71.3610, 22.0, 0.32, False),
]
SCHOOLS_DATA = [
    ("НИШ ФМН Тараз", 42.8825, 71.3265, "top", 720),
    ("БИЛ (КТЛ) Тараз", 42.9045, 71.3810, "top", 600),
    ("Школа-интернат Дарын", 42.8990, 71.3740, "top", 500),
    ("Гимназия №40", 42.8985, 71.3795, "strong", 1200),
    ("Гимназия №8", 42.9015, 71.3720, "strong", 1100),
    ("Школа-гимназия №24", 42.8930, 71.3540, "strong", 1300),
    ("Школа №55 (Шолдала)", 42.8430, 71.2950, "regular", 900),
    ("Школа №56 (Кумшагал)", 42.8605, 71.3310, "regular", 850),
    ("Школа №70", 42.8510, 71.3100, "regular", 1000),
    ("Школа №23 (Сахпоселок)", 42.9195, 71.4320, "regular", 950),
    ("Школа №18", 42.9060, 71.3910, "regular", 1000),
]
AMENITIES_DATA = [
    ("Областная библиотека им. Ш. Уалиханова", 42.9005, 71.3760, "library"),
    ("Дворец школьников", 42.8960, 71.3650, "arts_centre"),
    ("Городская библиотека №4", 42.8925, 71.3480, "library"),
    ("Центр детского творчества", 42.9050, 71.3840, "community_centre"),
]

def load_data():
    districts = pd.DataFrame(DISTRICTS_DATA, columns=[
        "district", "lat", "lon", "pop_k", "child_share", "is_periphery"
    ])
    districts["children"] = districts["pop_k"] * 1000 * districts["child_share"]
    schools = pd.DataFrame(SCHOOLS_DATA, columns=["name","lat","lon","tier","capacity"])
    amenities = pd.DataFrame(AMENITIES_DATA, columns=["name","lat","lon","type"])
    return districts, schools, amenities
