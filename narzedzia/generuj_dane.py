"""Generuje dane produktu dla Google z jednego miejsca:
- blok JSON-LD (Product + Offer na każdy pakiet) wstawiany do index.html między znacznikami,
- plik produktow.tsv do wgrania w Merchant Center (8 pozycji: 4 pakiety × 2 kolory).

Ceny MUSZĄ się zgadzać z USTAWIENIA w index.html – skrypt je stamtąd czyta.
Uruchomienie: python narzedzia/generuj_dane.py
"""
import json
import pathlib
import re

KATALOG = pathlib.Path(__file__).resolve().parent.parent
STRONA = KATALOG / "index.html"
ADRES = "https://fryczu7.github.io/naklejka-opinii/"

# Koszt wysyłki w zł podawany Google (Merchant Center + dane strukturalne). None = nie podajemy.
WYSYLKA_ZL = None
DNI_OBSLUGI = (0, 2)   # wysyłka w ciągu 2 dni roboczych
DNI_DOSTAWY = (1, 2)   # paczkomat/kurier po Polsce

html = STRONA.read_text(encoding="utf-8")
pakiety = [(int(a), int(b)) for a, b in re.findall(r"\{\s*ile:\s*(\d+),\s*cena:\s*(\d+)", html)]
assert len(pakiety) == 4, f"Oczekiwano 4 pakietów w USTAWIENIA, jest {len(pakiety)}"

zwroty = {
    "@type": "MerchantReturnPolicy",
    "applicableCountry": "PL",
    "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
    "merchantReturnDays": 14,
    "returnMethod": "https://schema.org/ReturnByMail",
    "returnFees": "https://schema.org/ReturnShippingFees",
    "merchantReturnLink": ADRES + "zasady.html#zwroty",
}


def wysylka():
    if WYSYLKA_ZL is None:
        return None
    return {
        "@type": "OfferShippingDetails",
        "shippingRate": {"@type": "MonetaryAmount", "value": WYSYLKA_ZL, "currency": "PLN"},
        "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "PL"},
        "deliveryTime": {
            "@type": "ShippingDeliveryTime",
            "handlingTime": {"@type": "QuantitativeValue", "minValue": DNI_OBSLUGI[0], "maxValue": DNI_OBSLUGI[1], "unitCode": "DAY"},
            "transitTime": {"@type": "QuantitativeValue", "minValue": DNI_DOSTAWY[0], "maxValue": DNI_DOSTAWY[1], "unitCode": "DAY"},
        },
    }


def sztuk(n):
    return "1 sztuka" if n == 1 else (f"{n} sztuki" if n < 5 else f"{n} sztuk")


oferty = []
for ile, cena in pakiety:
    o = {
        "@type": "Offer",
        "name": sztuk(ile),
        "sku": f"NFC-OPINIE-{ile}",
        "price": f"{cena}.00",
        "priceCurrency": "PLN",
        "availability": "https://schema.org/InStock",
        "itemCondition": "https://schema.org/NewCondition",
        "url": f"{ADRES}?ile={ile}",
        "eligibleQuantity": {"@type": "QuantitativeValue", "value": ile, "unitCode": "C62"},
        "hasMerchantReturnPolicy": zwroty,
    }
    if wysylka():
        o["shippingDetails"] = wysylka()
    oferty.append(o)

produkt = {
    "@context": "https://schema.org",
    "@type": "Product",
    "name": "Naklejka NFC do opinii Google 12×12 cm – zaprogramowana",
    "description": "Naklejka NFC z napisem „Oceń nas w Google”, 12×12 cm, czarna lub biała. Programowana pod wizytówkę lokalu w Google – klient przykłada telefon i otwiera formularz opinii.",
    "image": [ADRES + "img/czarna.webp", ADRES + "img/biala.webp", ADRES + "img/para.webp"],
    "brand": {"@type": "Brand", "name": "Naklejka Opinii"},
    "sku": "NFC-OPINIE",
    "color": "czarna, biała",
    "size": "12 × 12 cm",
    "offers": oferty,
}
blok = json.dumps(produkt, ensure_ascii=False, indent=2)
nowy, ile_zamian = re.subn(
    r"(<!-- DANE-PRODUKTU:START -->\n<script type=\"application/ld\+json\">\n).*?(\n</script>\n<!-- DANE-PRODUKTU:KONIEC -->)",
    lambda m: m.group(1) + blok + m.group(2), html, flags=re.S)
assert ile_zamian == 1, "Brak znaczników DANE-PRODUKTU w index.html"
STRONA.write_text(nowy, encoding="utf-8")

# Plik produktów dla Merchant Center (tabulatory, nagłówki po angielsku – tak wymaga Google)
kolory = [("czarna", "czarna", "Czarna", "czarna.webp", "czarna-x3.webp"),
          ("biala", "biała", "Biała", "biala.webp", "biala-x3.webp")]
kolumny = ["id", "item_group_id", "title", "description", "link", "image_link", "additional_image_link",
           "availability", "price", "condition", "brand", "identifier_exists", "multipack", "color",
           "size", "google_product_category", "shipping"]
wiersze = ["\t".join(kolumny)]
for ile, cena in pakiety:
    for slug, kolor, Kolor, foto, foto3 in kolory:
        tytul = f"Naklejka NFC do opinii Google 12×12 cm {kolor} – zaprogramowana pod lokal" + ("" if ile == 1 else f" – zestaw {ile} szt.")
        opis = ("Naklejka NFC z napisem „Oceń nas w Google”, 12×12 cm. Programuję ją pod wizytówkę Twojego lokalu: "
                "klient przykłada telefon i od razu otwiera formularz opinii. Bez aplikacji, bez kodu QR, bez abonamentu. "
                "Każda naklejka sprawdzona na iPhonie i Androidzie.")
        wiersze.append("\t".join([
            f"NFC-{slug}-{ile}", "NFC-OPINIE", tytul, opis,
            f"{ADRES}?ile={ile}&kolor={slug}", ADRES + "img/" + (foto if ile == 1 else foto3),
            ADRES + "img/jak-dziala.webp", "in_stock", f"{cena}.00 PLN", "new", "Naklejka Opinii", "no",
            "" if ile == 1 else str(ile), Kolor, "12x12 cm", "976",  # 976 = Signs (Office Supplies > ... ) – kategoria Google
            "" if WYSYLKA_ZL is None else f"PL:::{WYSYLKA_ZL:.2f} PLN",
        ]))
(KATALOG / "narzedzia" / "produkty.tsv").write_text("\n".join(wiersze) + "\n", encoding="utf-8")
print(f"OK: {len(oferty)} ofert w JSON-LD, {len(wiersze) - 1} pozycji w produkty.tsv, wysyłka={WYSYLKA_ZL}")
