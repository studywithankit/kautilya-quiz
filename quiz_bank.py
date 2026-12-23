"""
Central Question Bank Loader — Kautilya Telegram Quiz Automation
Loads curated questions, quiz_bank_extra.py, and quiz_bank_generated.json (20,860+ Qs).
"""

import json
import os

BANK_DIR = os.path.dirname(os.path.abspath(__file__))

QUESTIONS = {
    "Science": [
        ("What is the SI unit of force?", ["Joule", "Newton", "Watt", "Pascal"], 1, "Force = mass x acceleration; kg.m/s2 is named the Newton."),
        ("What is the SI unit of electric current?", ["Volt", "Ohm", "Ampere", "Coulomb"], 2, "The Ampere (A) is the SI base unit of electric current."),
        ("Which gas is most abundant in Earth's atmosphere?", ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], 1, "Nitrogen makes up about 78% of the atmosphere."),
        ("What is the chemical formula of common salt?", ["KCl", "NaOH", "NaCl", "CaCO3"], 2, "Common table salt is sodium chloride, NaCl."),
        ("What is the basic structural and functional unit of life?", ["Cell", "Tissue", "Organ", "Atom"], 0, "The cell is the smallest unit that can carry out all life processes."),
        ("What is the speed of light in vacuum?", ["3 x 10^6 m/s", "3 x 10^8 m/s", "3 x 10^10 m/s", "1.5 x 10^8 m/s"], 1, "Light travels at approximately 3 x 10^8 metres per second in vacuum."),
        ("What is the SI unit of power?", ["Joule", "Newton", "Watt", "Calorie"], 2, "Power is work done per unit time; 1 watt = 1 joule per second."),
        ("Which organ pumps blood throughout the body?", ["Lungs", "Liver", "Heart", "Kidney"], 2, "The heart is a muscular pump that circulates blood."),
        ("What is the pH value of a neutral solution?", ["0", "7", "10", "14"], 1, "A neutral solution has pH 7 at 25 degrees Celsius."),
        ("Which planet is known as the Red Planet?", ["Venus", "Mars", "Jupiter", "Saturn"], 1, "Mars appears red due to iron oxide (rust) on its surface."),
        ("What is the chemical symbol of gold?", ["Go", "Au", "Ag", "Gd"], 1, "Gold's symbol Au comes from the Latin word 'aurum'."),
        ("By which process do plants prepare their food?", ["Respiration", "Photosynthesis", "Transpiration", "Diffusion"], 1, "Plants use sunlight, CO2 and water to make glucose by photosynthesis."),
        ("What is the SI unit of electrical resistance?", ["Ohm", "Volt", "Ampere", "Farad"], 0, "Resistance is measured in ohms, symbol Omega."),
        ("Which is the largest organ of the human body?", ["Liver", "Brain", "Skin", "Lungs"], 2, "The skin is the largest organ by surface area and weight."),
        ("Which gas is commonly used in fire extinguishers?", ["Oxygen", "Hydrogen", "Carbon dioxide", "Nitrogen"], 2, "CO2 displaces oxygen and does not support combustion."),
        ("At what temperature does water freeze on the Celsius scale?", ["0 degrees C", "4 degrees C", "10 degrees C", "-10 degrees C"], 0, "Pure water freezes at 0 degrees Celsius (273 K)."),
        ("What is the SI unit of frequency?", ["Hertz", "Decibel", "Newton", "Rad/s"], 0, "One hertz equals one cycle per second."),
        ("Deficiency of which vitamin causes scurvy?", ["Vitamin A", "Vitamin B", "Vitamin C", "Vitamin D"], 2, "Scurvy results from a lack of vitamin C (ascorbic acid)."),
        ("How many chambers does the human heart have?", ["2", "3", "4", "5"], 2, "The heart has two atria and two ventricles."),
        ("Which instrument is used to measure electric current?", ["Voltmeter", "Ammeter", "Thermometer", "Barometer"], 1, "An ammeter is connected in series to measure current."),
        ("What causes hardness of water?", ["Sodium salts", "Calcium and magnesium salts", "Potassium salts", "Chlorine"], 1, "Dissolved calcium and magnesium ions cause water hardness."),
        ("What is the approximate refractive index of water?", ["1.00", "1.33", "1.50", "2.42"], 1, "Water has a refractive index of about 1.33."),
        ("Which organelle is known as the powerhouse of the cell?", ["Ribosome", "Mitochondria", "Nucleus", "Golgi body"], 1, "Mitochondria produce most of the cell's ATP energy."),
        ("Which rays are absorbed by the ozone layer?", ["Infrared", "Ultraviolet", "X-rays", "Radio waves"], 1, "The ozone layer absorbs harmful ultraviolet radiation."),
        ("How many watts are there in one horsepower?", ["500 W", "746 W", "1000 W", "735 W"], 1, "One mechanical horsepower is about 746 watts."),
        ("What is the SI unit of pressure?", ["Pascal", "Newton", "Joule", "Bar"], 0, "Pressure is force per unit area; SI unit is the pascal (Pa)."),
        ("What is the chemical symbol of iron?", ["Ir", "Fe", "In", "F"], 1, "Iron's symbol Fe comes from the Latin 'ferrum'."),
        ("Which blood cells help fight infections?", ["Red blood cells", "White blood cells", "Platelets", "Plasma cells"], 1, "White blood cells (leucocytes) defend the body against pathogens."),
        ("What is the approximate acceleration due to gravity on Earth?", ["1.6 m/s2", "9.8 m/s2", "24.8 m/s2", "3.7 m/s2"], 1, "The standard value of g is about 9.8 m/s2."),
        ("Which acid is present in vinegar?", ["Citric acid", "Acetic acid", "Hydrochloric acid", "Sulphuric acid"], 1, "Vinegar contains acetic acid, typically 4-8%."),
        ("In which medium does sound travel the fastest?", ["Vacuum", "Air", "Water", "Steel"], 3, "Sound travels fastest in solids; about 5960 m/s in steel."),
        ("Which is the largest planet in the solar system?", ["Earth", "Saturn", "Jupiter", "Neptune"], 2, "Jupiter is the largest planet, with a mass greater than all others combined."),
        ("Which gland produces insulin?", ["Thyroid", "Pancreas", "Adrenal", "Pituitary"], 1, "Insulin is produced by the beta cells of the pancreas."),
        ("What is the SI unit of work or energy?", ["Watt", "Newton", "Joule", "Pascal"], 2, "Work and energy are measured in joules (J)."),
        ("Which pigment gives plants their green colour?", ["Xanthophyll", "Chlorophyll", "Carotene", "Anthocyanin"], 1, "Chlorophyll absorbs red and blue light and reflects green."),
        ("Which metal is most commonly used for electrical wiring?", ["Aluminium", "Copper", "Iron", "Silver"], 1, "Copper is widely used due to its high conductivity and cost."),
        ("What is the normal human body temperature?", ["35 degrees C", "37 degrees C", "39 degrees C", "42 degrees C"], 1, "Normal body temperature is about 37 degrees Celsius (98.6 F)."),
        ("Which gas is essential for human respiration?", ["Nitrogen", "Oxygen", "Hydrogen", "Helium"], 1, "Cells use oxygen for aerobic respiration to release energy."),
        ("What is the SI unit of electric charge?", ["Ampere", "Coulomb", "Volt", "Farad"], 1, "One coulomb is the charge transported by one ampere in one second."),
        ("What is Earth's natural satellite called?", ["Moon", "Phobos", "Titan", "Europa"], 0, "The Moon is Earth's only natural satellite."),
    ],
}

try:
    import sys
    if BANK_DIR not in sys.path:
        sys.path.insert(0, BANK_DIR)
    from quiz_bank_extra import EXTRA
    for _sub, _items in EXTRA.items():
        QUESTIONS.setdefault(_sub, []).extend(_items)
except Exception:
    pass

_GEN_PATH = os.path.join(BANK_DIR, "quiz_bank_generated.json")
try:
    with open(_GEN_PATH, encoding="utf-8") as _f:
        _gen = json.load(_f)
    for _sub, _items in _gen.items():
        _existing = {x[0] for x in QUESTIONS.get(_sub, [])}
        for _it in _items:
            if _it[0] not in _existing:
                QUESTIONS.setdefault(_sub, []).append(tuple(_it))
                _existing.add(_it[0])
except Exception as _e:
    print("Generated bank merge failed:", _e)

from challenges import FEATURED
for subject, (_, question, _, options, answer, _, explanation) in FEATURED.items():
    QUESTIONS[subject].append((question, options, answer, explanation))
SUBJECTS = list(QUESTIONS.keys())
