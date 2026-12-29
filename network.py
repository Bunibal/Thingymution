"""Verbindung zwischen client.py und server.py: Python-Objekte (pickle) mit vorangestellter Laenge.
Nur im eigenen Netz und mit Leuten benutzen, denen man vertraut: pickle ist nicht gegen boesartige Daten geschuetzt."""
import pickle
import socket
import struct

PORT = 5555


def senden(verbindung, objekt):
    daten = pickle.dumps(objekt)
    verbindung.sendall(struct.pack("!I", len(daten)) + daten)


def _genau(verbindung, anzahl):
    teile = []
    while anzahl > 0:
        teil = verbindung.recv(min(anzahl, 65536))
        if not teil:
            raise ConnectionError("Verbindung beendet")
        teile.append(teil)
        anzahl -= len(teil)
    return b"".join(teile)


def empfangen(verbindung):
    """Wartet auf eine ganze Nachricht (sie kann in vielen Stuecken ankommen)."""
    laenge, = struct.unpack("!I", _genau(verbindung, 4))
    return pickle.loads(_genau(verbindung, laenge))


class Network:
    def __init__(self, serverIp):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client.settimeout(10)
        self.client.connect((serverIp, PORT))
        self.client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.startInfo = empfangen(self.client)

    def getStartInfo(self):
        """(eigene Spielernummer, Kartennummer)"""
        return self.startInfo

    def schliessen(self):
        self.client.close()

    def send(self, data):
        """Schickt die eigenen Aktionen und gibt den neuen Spielstand zurueck."""
        senden(self.client, data)
        action, (points, playerCount), gameInfo, feld, notifications, frames = empfangen(self.client)
        return action, points, playerCount, gameInfo, feld[0], feld[1:], notifications, frames
