"""Netzwerk fuer Mehrspieler-Partien, nur im eigenen Netz (WLAN oder Kabel am selben Router).

So bleibt das Spiel zu Hause:
- Verbindungen gehen nur von und zu privaten Adressen (ERLAUBT), alle anderen werden sofort getrennt. Es gibt nur IPv4, denn
  mit IPv6 haette jeder Rechner eine Adresse, die auch von aussen gilt.
- Jedes Paket hat die Lebensdauer 1 (TTL): der erste Router wirft es weg, es kommt also nie aus dem eigenen Netz heraus.
- Mitspielen kann nur, wer den vierstelligen Code des Gastgebers kennt (server.py).
- Nachrichten sind JSON, also reine Daten. Anders als bei pickle kann niemand damit Programme einschleusen. Groesse ist begrenzt.

Eine Nachricht ist ein dict mit "typ", davor steht die Laenge (4 Bytes); der Inhalt ist mit zlib gepackt."""
import ipaddress
import json
import queue
import socket
import struct
import threading
import time
import zlib

PORT = 5555             # der Server nimmt den ersten freien ab hier
PORTS = 5
SUCHPORT = 5554         # hier antwortet er auf die Frage, ob es ein Spiel gibt
VERSION = 2             # nur gleiche Versionen spielen miteinander
SUCHFRAGE = b"THINGYMUTION?"
MAX_VOM_CLIENT = 16 * 1024
MAX_VOM_SERVER = 8 * 1024 * 1024
STILLE = 12             # Sekunden ohne ein Lebenszeichen: die Verbindung gilt als abgebrochen
PING = 2

ERLAUBT = [ipaddress.ip_network(n) for n in ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16")]


class NetzFehler(OSError):
    """Verbindung nicht moeglich oder abgebrochen; der Text ist fuer die Spieler gedacht."""


def imEigenenNetz(adresse):
    try:
        ip = ipaddress.ip_address(adresse)
    except ValueError:
        return False
    return ip.version == 4 and any(ip in netz for netz in ERLAUBT)


def eigeneAdresse():
    """Adresse dieses Rechners im eigenen Netz oder None. Es wird dabei nichts verschickt (UDP-connect waehlt nur den Weg)."""
    for ziel in ("192.168.255.254", "10.255.255.254", "172.31.255.254"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((ziel, 9))
            adresse = s.getsockname()[0]
            if imEigenenNetz(adresse) and not adresse.startswith("127."):
                return adresse
        except OSError:
            pass
        finally:
            s.close()
    return None


def einrichten(s):
    """Nichts geht ueber den ersten Router hinaus."""
    s.setsockopt(socket.IPPROTO_IP, socket.IP_TTL, 1)
    if s.type == socket.SOCK_STREAM:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return s


# ---------------------------------------------------------------- Nachrichten
def _keineKonstante(wert):
    # NaN und Infinity gehoeren nicht ins Spiel; sie wuerden Vergleiche und die Simulation durcheinanderbringen.
    raise ValueError("keine endliche Zahl: %s" % wert)


def packen(nachricht):
    # default: Zahlen aus numpy
    daten = zlib.compress(json.dumps(nachricht, separators=(",", ":"), allow_nan=False, default=lambda n: n.item()).encode(), 1)
    return struct.pack("!I", len(daten)) + daten


class Leser:
    """Setzt Nachrichten aus den ankommenden Stuecken zusammen. ValueError bei allem, was nicht nach diesem Spiel aussieht."""

    def __init__(self, maximal):
        self.puffer, self.maximal = bytearray(), maximal

    def lesen(self, daten):
        self.puffer += daten
        nachrichten = []
        while len(self.puffer) >= 4:
            laenge, = struct.unpack_from("!I", self.puffer)
            if laenge > self.maximal:
                raise ValueError("Nachricht zu lang")
            if len(self.puffer) < 4 + laenge:
                break
            nachrichten.append(self.auspacken(bytes(self.puffer[4:4 + laenge])))
            del self.puffer[:4 + laenge]
        return nachrichten

    def auspacken(self, daten):
        entpacker = zlib.decompressobj()
        try:
            text = entpacker.decompress(daten, self.maximal)
            if not entpacker.eof:  # wuerde entpackt groesser als erlaubt
                raise ValueError("Nachricht zu lang")
            nachricht = json.loads(text, parse_constant=_keineKonstante)
        except (zlib.error, RecursionError) as e:
            raise ValueError("unlesbare Nachricht") from e
        if not isinstance(nachricht, dict) or not isinstance(nachricht.get("typ"), str):
            raise ValueError("unbekannte Nachricht")
        return nachricht


# ---------------------------------------------------------------- Seite der Spieler
class Verbindung:
    """Verbindung zum Server. Ein Thread liest mit, damit nichts liegen bleibt, waehrend ein Menue offen ist."""

    def __init__(self, adresse, port, hallo):
        """hallo: {"name", "code", "marke"}. NetzFehler, wenn der Server nicht da ist oder ablehnt."""
        try:
            ip = socket.gethostbyname(adresse)
        except (OSError, UnicodeError):
            raise NetzFehler("Diese Adresse gibt es im eigenen Netz nicht") from None
        if not imEigenenNetz(ip):
            raise NetzFehler("Nur Adressen im eigenen Netz sind erlaubt")
        self.ziel = (ip, port)
        self.sperre = threading.Lock()
        self.eingang = queue.Queue()
        self.offen = True
        self.s = einrichten(socket.socket(socket.AF_INET, socket.SOCK_STREAM))
        self.s.settimeout(4)
        leser = Leser(MAX_VOM_SERVER)
        try:
            self.s.connect(self.ziel)
            self.s.sendall(packen(dict(hallo, typ="hallo", version=VERSION)))
            antwort = []
            while not antwort:
                daten = self.s.recv(65536)
                if not daten:
                    raise NetzFehler("Der Server hat die Verbindung getrennt")
                antwort = leser.lesen(daten)
        except NetzFehler:
            self.s.close()
            raise
        except (OSError, ValueError):
            self.s.close()
            raise NetzFehler("Unter dieser Adresse antwortet kein Spiel") from None
        if antwort[0]["typ"] == "nein":
            self.s.close()
            raise NetzFehler(str(antwort[0].get("grund", "Abgelehnt"))[:120])
        for n in antwort:
            self.eingang.put(n)
        self.s.settimeout(PING)
        threading.Thread(target=self._lesen, args=(leser,), daemon=True).start()

    def _lesen(self, leser):
        zuletzt = ping = time.monotonic()
        try:
            while self.offen:
                try:
                    daten = self.s.recv(262144)
                    if not daten:
                        break
                    zuletzt = time.monotonic()
                    for n in leser.lesen(daten):
                        if n["typ"] != "ping":
                            self.eingang.put(n)
                except socket.timeout:
                    if time.monotonic() - zuletzt > STILLE:
                        break
                if time.monotonic() - ping > PING:
                    ping = time.monotonic()
                    self.senden({"typ": "ping"})
        except (OSError, ValueError):
            pass
        self.schliessen()

    def senden(self, nachricht):
        try:
            with self.sperre:
                self.s.sendall(packen(nachricht))
        except OSError:
            self.schliessen()

    def nachrichten(self):
        """Alles, was seit dem letzten Aufruf angekommen ist."""
        liste = []
        while True:
            try:
                liste.append(self.eingang.get_nowait())
            except queue.Empty:
                return liste

    def schliessen(self):
        self.offen = False
        try:
            self.s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.s.close()


class Suche:
    """Fragt im eigenen Netz regelmaessig herum, wer gerade ein Spiel eroeffnet hat."""

    def __init__(self):
        self.gefunden = {}  # (Adresse, Port) -> {"name", "spieler", "karte", "gesehen"}
        self.naechste = 0
        self.s = einrichten(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
        self.s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.s.setblocking(False)

    def ziele(self):
        ziele = ["127.0.0.1", "255.255.255.255"]
        eigene = eigeneAdresse()
        return ziele + ([eigene.rsplit(".", 1)[0] + ".255"] if eigene else [])

    def schritt(self):
        """In jedem Bild aufrufen; gibt die Liste der offenen Spiele zurueck."""
        jetzt = time.monotonic()
        if jetzt >= self.naechste:
            self.naechste = jetzt + 1.5
            for ziel in self.ziele():
                try:
                    self.s.sendto(SUCHFRAGE, (ziel, SUCHPORT))
                except OSError:
                    pass  # zum Beispiel ohne WLAN
        while True:
            try:
                daten, (adresse, _) = self.s.recvfrom(2048)
                antwort = json.loads(daten, parse_constant=_keineKonstante)
                if imEigenenNetz(adresse) and antwort["version"] == VERSION:
                    self.gefunden[(adresse, int(antwort["port"]))] = {
                        "name": str(antwort["name"])[:16], "spieler": int(antwort["spieler"]), "karte": int(antwort["karte"]),
                        "id": str(antwort["id"])[:16], "gesehen": jetzt}
            except OSError:  # nichts mehr da
                break
            except (ValueError, KeyError, TypeError, RecursionError):
                continue
        self.gefunden = {k: v for k, v in self.gefunden.items() if jetzt - v["gesehen"] < 5}
        einmal = {}  # derselbe Server kann ueber mehrere Adressen antworten
        for ziel, spiel in self.gefunden.items():
            einmal.setdefault(spiel["id"], (ziel, spiel))
        return sorted(einmal.values(), key=lambda e: e[1]["name"])

    def schliessen(self):
        self.s.close()
