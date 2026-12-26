"""Coordinate delle sedi delle fonti culturali, per le fermate vicine.

Da Wikipedia (voci delle sedi), lette il 14/12/2026.
"""
CIRCOLO_LETTORI = (45.068522, 7.687972)    # Palazzo Graneri della Roccia, via Bogino 9
OGR = (45.064943, 7.658350)                # Officine Grandi Riparazioni di Torino, corso Castelfidardo 22
MUSEI_REALI = (45.072831, 7.686333)        # Palazzo Reale, piazzetta Reale 1
# Case del quartiere: indirizzi dai siti delle Case, coordinate da OpenStreetMap (Nominatim), lette il 18/12/2026.
CASCINA_ROCCAFRANCA = (45.041104, 7.624543)  # via Rubino 45
CECCHI_POINT = (45.085631, 7.682242)       # via Antonio Cecchi 17
# Fonti piccole e indipendenti: indirizzi dai siti delle sedi, coordinate da OpenStreetMap (Nominatim), lette il 26/12/2026.
MAGAZZINO_SUL_PO = (45.065184, 7.698419)   # Murazzi del Po, lato sinistro, 18-20
OFF_TOPIC = (45.073314, 7.703320)          # via Giorgio Pallavicino 35
MAU = (45.081668, 7.654131)                # Galleria del MAU, via Rocciamelone 7/c
MAO = (45.074644, 7.680254)                # via San Domenico 11
# Le gallerie di Torino Art Galleries: nome della pagina → indirizzo e coordinate. Una galleria nuova resta senza fermate.
GALLERIE = {
    "febo-e-dafne": ("via Vanchiglia 16", (45.067658, 7.698347)),
    "apickgallery": ("via Bernardino Galliari 15/C", (45.059800, 7.682325)),
    "galleria-accademia-torino": ("via Po 39", (45.067240, 7.691882)),
    "galleria-umberto-benappi": ("via Andrea Doria 10", (45.063858, 7.684731)),
    "gagliardi-e-domke": ("via Cervino 16", (45.091392, 7.686801)),
    "giorgio-persano": ("via Stampatori 4", (45.073015, 7.678723)),
    "simondi": ("via Stampatori 4", (45.073015, 7.678723)),
    "crag-chiono-reisova-art-gallery": ("via Parma 66/D", (45.074698, 7.696326)),
    "mazzoleni": ("piazza Solferino 2", (45.070049, 7.677439)),
    "luce-gallery": ("largo Montebello 40", (45.071998, 7.695455)),
    "photo-contemporary": ("via dei Mille 36", (45.061874, 7.689151)),
    "riccardo-costantini": ("via Luigi Mercantini 5", (45.070173, 7.675637)),
    "metroquadro": ("corso San Maurizio 73/F", (45.066569, 7.698072)),
    "roccarte": ("via della Rocca 3/B", (45.064117, 7.693787)),
    "weber-weber": ("via San Tommaso 7", (45.071405, 7.682197)),
    "tucci-russo": ("via Davide Bertolotti 2", (45.068639, 7.676040)),
}
# Seconde sedi delle gallerie, scritte nella scheda della mostra. Una sede che manca qui resta senza fermate.
ALTRE_SEDI = {
    "via menabrea 1": (45.043182, 7.673132),   # Seconda Soluzione Project
}
