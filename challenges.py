"""Hand-written Hindi-first challenges. Keep answer indices zero-based."""
FEATURED = {
    "Physics": (
        "बिजली चमकने के 6 सेकंड बाद गरज सुनाई दी। ध्वनि की चाल 340 मीटर/सेकंड हो, तो बिजली लगभग कितनी दूर चमकी?",
        "You hear thunder 6 seconds after a flash. At a sound speed of 340 m/s, how far away was the lightning?",
        ["0.34 किमी", "1.02 किमी", "2.04 किमी", "4.08 किमी"],
        ["0.34 km", "1.02 km", "2.04 km", "4.08 km"], 2,
        "रोशनी हमें लगभग तुरंत दिखती है। 6 सेकंड ध्वनि को तुम तक पहुँचने में लगे। दूरी = चाल × समय = 340 × 6 = 2040 मीटर = 2.04 किमी। 1.02 चुना? गूँज में ध्वनि आती और लौटती है, यहाँ सिर्फ एक तरफ़ चली है।",
        "The flash reaches you almost instantly. Sound travels 340 × 6 = 2040 metres, or 2.04 km. Picked 1.02? You halve the distance for an echo because it travels both ways. Thunder makes a one-way trip.",
    ),
    "Maths": (
        "₹500 के बैग पर पहले 20% और फिर घटी हुई कीमत पर 10% की छूट मिली। तुमने कुल कितने रुपये बचाए?",
        "A ₹500 bag gets 20% off, then another 10% off the reduced price. How much did you save in total?",
        ["₹100", "₹140", "₹150", "₹360"], ["₹100", "₹140", "₹150", "₹360"], 1,
        "पहली बचत ₹500 का 20% यानी ₹100 है। अब कीमत ₹400 है, इसलिए अगली बचत सिर्फ ₹40 है। कुल बचत ₹140। अगर ₹150 चुना, तो याद रखो कि दूसरी छूट नई कीमत पर मिलती है। ₹360 वह रकम है जो तुमने चुकाई।",
        "First you save ₹100, leaving ₹400. The next 10% saves ₹40, so you save ₹140 in all. Picked ₹150? The second discount uses the new price. ₹360 is what you paid.",
    ),
}

SUBJECTS_HI = dict(zip(
    "English Reasoning Maths StaticGK History Polity Economy Computer Geography Environment Physics Chemistry Biology CurrentAffairs Science".split(),
    ["अंग्रेज़ी", "तर्कशक्ति", "गणित", "सामान्य ज्ञान", "इतिहास", "राजव्यवस्था", "अर्थव्यवस्था", "कंप्यूटर", "भूगोल", "पर्यावरण", "भौतिकी", "रसायन विज्ञान", "जीव विज्ञान", "समसामयिकी", "विज्ञान"],
    strict=True,
))

def label(subject, n, total=20):
    stage = ("🌱 शुरुआत / Warm-up", "🧩 अभ्यास / Practice", "🎯 चुनौती / Challenge", "🏁 अंतिम दौर / Final round")[min(3,4*(n-1)//total)]
    if total == 1:
        stage = "🎯 आज की चुनौती / Daily challenge"
    return f"{stage} · {n}/{total}\n{SUBJECTS_HI[subject]} / {subject}"
