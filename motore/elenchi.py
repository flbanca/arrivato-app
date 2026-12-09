# motore/elenchi.py
CATEGORIE = {
    "stadi-e-arene": "Stadi e arene",
    "musei": "Musei",
    "stazioni-e-aeroporto": "Stazioni e aeroporto",
    "piazze-e-mercati": "Piazze e mercati",
    "teatri-e-concerti": "Teatri e concerti",
    "parchi": "Parchi",
    "universita-e-ospedali": "Università e ospedali",
}
ZONE = {
    "centro": "Centro e Crocetta",
    "san-salvario": "San Salvario, Cavoretto e Borgo Po",
    "santa-rita": "Santa Rita e Mirafiori Nord",
    "mirafiori-sud": "Mirafiori Sud",
    "nord-ovest": "Vallette, Madonna di Campagna e Borgo Vittoria",
    "nord-est": "Barriera di Milano, Regio Parco e Barca",
    "ovest": "San Paolo, Cenisia, Pozzo Strada e Parella",
    "nizza-lingotto": "Nizza Millefonti, Lingotto e Filadelfia",
    "fuori-torino": "Fuori Torino",
}
POSIZIONI = ("home", "stop", "nearby")
CATEGORIE_EVENTO = {
    "concerti": "Concerti",
    "sport": "Sport",
    "mercatini-e-feste": "Mercatini e feste",
    "cultura": "Cultura",
    "manifestazioni-e-cortei": "Manifestazioni e cortei",
}
STATI_EVENTO = ("confermato", "anticipato dalla stampa")
# Eventi con biglietto o posti limitati: mai «per tutta la città», restano avvisi sulle fermate del luogo
# (regola editoriale del 2026-12-05). «spettacoli» vale anche se oggi non è una categoria degli eventi.
CATEGORIE_CON_BIGLIETTO = ("concerti", "sport", "spettacoli")
CATEGORIE_LOCALE = {
    "ristoranti": "Ristoranti",
    "bar-e-caffe": "Bar e caffè",
    "locali-serali": "Locali serali",
    "pasticcerie-e-gelaterie": "Pasticcerie e gelaterie",
}
# Tipo schema.org per categoria: solo nome, indirizzo, coordinate e sito; mai orari, prezzi o valutazioni.
SCHEMA_LOCALE = {
    "ristoranti": "Restaurant",
    "bar-e-caffe": "CafeOrCoffeeShop",
    "locali-serali": "BarOrPub",
    "pasticcerie-e-gelaterie": "FoodEstablishment",
}
