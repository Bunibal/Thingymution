"""Die Oekologie hinter dem Spiel: Gene und natuerliche Auslese, Unterarten, Seuchen, Boden und Oekosystem-Index.

Gene: jede Herde traegt fuenf Gene (0 = wie die Stammart). Sie veraendern sich von selbst - durch Auslese (Klima,
Hunger, Raeuber, Krankheiten) und durch Zufall, wenn sich eine Herde teilt. Weicht ein Gen weit genug ab, ist eine neue
Unterart entstanden (Schneekaninchen, Riesenkrabbe, ...). Jedes Gen hat Vor- und Nachteile.
"""
import collections
import math
import random

GENE = ["Klima", "Größe", "Tempo", "Tarnung", "Abwehr"]
KLIMA, GROESSE, TEMPO, TARNUNG, ABWEHR = range(5)
GENTEXT = {  # (niedrig, hoch)
    KLIMA: ("liebt Kälte", "liebt Hitze"),
    GROESSE: ("klein: braucht wenig Futter", "groß: stark, aber hungrig"),
    TEMPO: ("langsam und sparsam", "schnell, aber hungrig"),
    TARNUNG: ("auffällig, viel Nachwuchs", "schwer zu entdecken"),
    ABWEHR: ("anfällig, viel Nachwuchs", "widersteht Seuchen"),
}
# Vorsilbe der Unterart, wenn dieses Gen am staerksten abweicht: (niedrig, hoch)
VORSILBEN = {KLIMA: ("Schnee", "Wüsten"), GROESSE: ("Zwerg", "Riesen"), TEMPO: ("Schleich", "Blitz"),
             TARNUNG: ("Bunt", "Schatten"), ABWEHR: ("Samt", "Eisen")}
ALLE_VORSILBEN = [v for paar in VORSILBEN.values() for v in paar]
GEN_MAX = 4.0
UNTERART_AB = 1.8      # so weit muss ein Gen abweichen, damit eine Unterart entsteht
UNTERART_HERDE = 5     # ... in einer Herde mit mindestens so vielen Tieren
EVOLUTION_TAKT = 3     # Sekunden zwischen zwei Auslese-Schritten
EVOLUTION_TEMPO = 0.028

ROLLEN = ["Pflanzenfresser", "Jäger", "Spitzenräuber", "Aufräumer", "Ingenieur"]
ROLLENTEXT = {
    "Pflanzenfresser": "machen aus Pflanzen Beute",
    "Jäger": "halten kleine Pflanzenfresser im Zaum",
    "Spitzenräuber": "stehen ganz oben in der Nahrungskette",
    "Aufräumer": "fressen Aas, bevor es Seuchen bringt",
    "Ingenieur": "bestäuben Pflanzen und bauen Feuchtgebiete",
}

# Seuchen
SEUCHE_DICHTE = 55        # so viele Artgenossen auf 5x5 Feldern gelten als Gedraenge
SEUCHE_CHANCE = 0.0025    # pro Sekunde und Herde bei doppelter Dichte
SEUCHE_DAUER = 18
SEUCHE_IMMUN = 150
SEUCHE_STERBEN = 0.035    # Sterberate pro Sekunde
SEUCHE_RADIUS = 34        # Pixel
SEUCHE_ANSTECKUNG = 0.12  # pro Sekunde und kranker Herde in der Naehe

# Aas und Boden
AAS_ZERFALL = 45          # Sekunden, bis Aas zu Humus geworden ist
HUMUS_PRO_FLEISCH = 0.02
BODEN_MAX, BODEN_MIN = 2.0, 0.45

# Oekosystem-Index: 0 bis 100; die Punkte werden mit 1 + Index / 50 multipliziert
INDEX_VIELFALT, INDEX_NETZ, INDEX_GLEICHGEWICHT, INDEX_GENE = 32, 33, 19, 16
VIELFALT_ZIEL, UNTERARTEN_ZIEL, KETTEN_ZIEL = 13, 10, 12
REIFE_RUNDEN = 2          # so lange muss eine Art bei dir leben, bis sie voll zaehlt (am Anfang zur Haelfte)
# Monokultur: was eine einzige Art ueber diesen Anteil deiner Punkte hinaus bringt, zaehlt nur noch zu einem Viertel
MONO_AB, MONO_REST = 0.22, 0.15
MONO_FREI = 300           # so viele Punkte pro Wertung darf jede Art auf jeden Fall voll einbringen
BESTAND_ZIEL = 2.5        # erst ab so vielen Startgruppen zaehlt eine Art voll
BEUTE_ZIEL = 1.5          # so viel Mal schwerer als die Raeuber sollte ihre Beute zusammen sein
MINDESTBESTAND = 3        # ab so vielen Tieren zaehlt eine Art


def artName(desc, vorsilbe):
    return vorsilbe + desc.lower() if vorsilbe else desc


# ---------------------------------------------------------------- Gene
def geneMutieren(gene, staerke):
    return [max(-GEN_MAX, min(GEN_MAX, g + random.gauss(0, staerke))) for g in gene]


def geneNachTeilung(gene, groesse, tempo=1.0):
    """Gruendereffekt: je kleiner die abgespaltene Gruppe, desto staerker weicht sie zufaellig ab."""
    return geneMutieren(gene, tempo * (0.08 + 0.35 / math.sqrt(max(1, groesse))))


def auslese(gene, abweichungTemp, hungerstress, tempo=1.0):
    """Ein Schritt natuerlicher Auslese. abweichungTemp: Grad ueber (+) oder unter (-) dem Optimum in Einheiten des
    Wohlfuehlbereichs; hungerstress: Hunger / Hungerresistenz."""
    rate = EVOLUTION_TEMPO * tempo
    if abs(abweichungTemp) > 0.25:
        gene[KLIMA] += rate * max(-1.6, min(1.6, abweichungTemp))
    if hungerstress > 0.9:        # Hungersnot: kleine, sparsame Tiere ueberleben
        gene[GROESSE] -= rate * 0.9
        gene[TEMPO] -= rate * 0.4
    elif hungerstress < 0.25:     # Ueberfluss (und Kaelte): grosse Tiere setzen sich durch
        gene[GROESSE] += rate * (0.6 if abweichungTemp < 0 else 0.35)
    for i in range(len(gene)):
        gene[i] = max(-GEN_MAX, min(GEN_MAX, gene[i] + random.gauss(0, rate * 0.5)))


def geneAufStats(gene, stats):
    """Rechnet die Gene in die Werte der Herde ein (stats wird veraendert)."""
    klima, groesse, tempo, tarnung, abwehr = gene
    stats["OptimalTemp"] += 6 * klima
    bedarf = (1 + 0.10 * groesse) * (1 + 0.05 * tempo)
    schnell = (1 + 0.12 * tempo) * (1 - 0.04 * groesse)
    for name in ("Hungerpersec", "HungerpersecFLY"):
        if name in stats:
            stats[name] *= bedarf
    for name in ("Speed", "SpeedFLY", "SpeedHUNT"):
        if name in stats:
            stats[name] *= schnell
    stats["Eatspeed"] *= 1 + 0.12 * groesse
    stats["Size"] *= 1 + 0.15 * groesse
    stats["Power"] = max(0, stats["Power"] + 0.8 * groesse)
    stats["Evasion"] += 0.5 * tarnung + 0.35 * tempo
    stats["Fitness"] -= 0.0004 * tarnung + 0.0005 * abwehr + 0.0003 * groesse


def staerkstesGen(gene):
    return max(range(len(gene)), key=lambda i: abs(gene[i]))


def unterartVon(gene, bisher=None):
    """Vorsilbe der Unterart oder None. Eine Unterart bleibt, bis ein anderes Gen deutlich staerker abweicht."""
    i = staerkstesGen(gene)
    if abs(gene[i]) < (UNTERART_AB if bisher is None else UNTERART_AB * 0.6):
        return None
    neu = VORSILBEN[i][gene[i] > 0]
    if bisher is not None and neu != bisher:
        alt = next(k for k, paar in VORSILBEN.items() if bisher in paar)
        altWert = gene[alt] if VORSILBEN[alt][1] == bisher else -gene[alt]
        if altWert >= UNTERART_AB * 0.6 and abs(gene[i]) < altWert + 0.7:
            return bisher
    return neu


# ---------------------------------------------------------------- Oekosystem-Index
def bestandVon(herden, spieler):
    """Counter {(Art, Form): Tiere} eines Spielers; Form = Unterart und Spezialform oder None."""
    bestand = collections.Counter()
    for t in herden:
        if t.alive and t.player == spieler:
            bestand[(t.desc, (t.unterart or "") + (t.spezial or "") or None)] += t.popGroesse
    return bestand


_ketten = {}


def _beuteVon(artStats, art):
    if art not in _ketten:
        _ketten[art] = frozenset(artStats[art]["Targets"])
    return _ketten[art]


def anteile(werte):
    """{Art: Punkte} nach dem Abzug fuer Monokulturen."""
    grenze = max(MONO_FREI, MONO_AB * sum(werte.values()))
    return {art: w if w <= grenze else grenze + MONO_REST * (w - grenze) for art, w in werte.items()}


def wertung(werte):
    """Summe der Punkte aller Arten {Art: Punkte}, nach Abzug fuer Monokulturen."""
    return sum(anteile(werte).values())


def versorgung(arten, artStats):
    """{Raeuber: 0 bis 1}: wie weit die eigene Beute fuer die eigenen Raeuber reicht (nach Biomasse). arten: {Art: Tiere}."""
    masse = {a: n * artStats[a]["Size"] for a, n in arten.items()}
    return {a: min(1.0, sum(masse[b] for b in _beuteVon(artStats, a) if b in masse) / (BEUTE_ZIEL * masse[a]))
            for a in arten if _beuteVon(artStats, a)}


def indexFaktor(index):
    """Womit alle Punkte malgenommen werden: 1 bis 3. Steigt immer steiler, ein halbes Oekosystem ist kein halber Sieg."""
    return 1 + 2 * (index / 100) ** 1.5


def oekoIndex(bestand, artStats, reife=None):
    """Bewertet ein Oekosystem. bestand: {(Art, Form): Tiere}, artStats: {Art: Grundwerte}.
    reife: {Art: 0 bis 1}, wie fest eine Art schon Fuss gefasst hat (fehlt sie, zaehlt sie voll).
    Ergebnis: {"index", "faktor", "arten", "unterarten", "rollen", "ketten", und die vier Teilwerte}."""
    proArt = collections.Counter()
    unterarten = 0
    for (art, unterart), n in bestand.items():
        proArt[art] += n
        if unterart and n >= MINDESTBESTAND:
            unterarten += 1
    arten = {a: n for a, n in proArt.items() if n >= MINDESTBESTAND}
    rollen = {artStats[a]["Rolle"] for a in arten}
    ketten = [(jaeger, beute) for jaeger in arten for beute in _beuteVon(artStats, jaeger) if beute in arten]
    # eine Handvoll Tiere zaehlt erst wenig, eine gefestigte Art voll; Verbindungen zaehlen, soweit die Beute reicht
    gewicht = {a: (0.5 + 0.5 * reife.get(a, 0) if reife is not None else 1.0)
               * min(1.0, 0.4 + 0.6 * n / (BESTAND_ZIEL * artStats[a]["Startpop"])) for a, n in arten.items()}
    satt = versorgung(arten, artStats)
    vielfalt = min(1.0, sum(gewicht.values()) / VIELFALT_ZIEL)
    netz = 0.5 * len(rollen) / len(ROLLEN) + 0.5 * min(1.0, sum(min(gewicht[a], gewicht[b]) * (0.3 + 0.7 * satt[a]) for a, b in ketten) / KETTEN_ZIEL)
    gleich = 0.0
    if len(arten) > 1:  # Shannon-Gleichverteilung ueber die Biomasse, etwas gedaempft (Raeuber sind immer selten)
        masse = [(n * artStats[a]["Size"]) ** 0.75 for a, n in arten.items()]
        summe = sum(masse)
        gleich = -sum(m / summe * math.log(m / summe) for m in masse) / math.log(max(4, len(masse)))
        gleich *= min(1.0, 1.6 * (1 - max(masse) / summe))  # eine Art, die alles beherrscht, kostet extra
    gene = min(1.0, unterarten / UNTERARTEN_ZIEL)
    teile = {"vielfalt": INDEX_VIELFALT * vielfalt, "netz": INDEX_NETZ * netz,
             "gleichgewicht": INDEX_GLEICHGEWICHT * gleich, "gene": INDEX_GENE * gene}
    index = sum(teile.values()) if arten else 0.0
    return dict(teile, index=index, faktor=indexFaktor(index), arten=len(arten), unterarten=unterarten, rollen=rollen,
                ketten=ketten, versorgung=satt)
