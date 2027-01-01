"""Probe: zwei echte Spielfenster spielen kurz miteinander, so wie auf zwei Rechnern (ueber die Netzadresse, nicht localhost).

    python weitergeben/zwei_spieler.py Spielordner Bilderordner"""
import os
import subprocess
import sys
import time


def spieler(rolle, ordner, bilder):
    sys.path.insert(0, ordner)
    import client
    import einstellungen
    import network
    import pygame
    codedatei = os.path.join(bilder, "code.txt")
    einstellungen.speichern = lambda: None
    einstellungen.werte["name"] = rolle
    takt, seit = client.Execute.netzTakt, []

    def netzTakt(self):
        takt(self)
        if self.game.bereit and self.zugWartet | self.zugpause:
            seit.append(time.monotonic())
            if seit[-1] - seit[0] > (6 if rolle == "Gast" else 12):
                pygame.image.save(self.screen, os.path.join(bilder, rolle + ".png"))
                print(rolle, "spielt mit", [b.name for b in self.bots], "Herden:", len(self.game.livingThings), flush=True)
                self.serverBeenden()
                os._exit(0)

    def menu(self):
        if rolle == "Gastgeber":
            lobby = client.Execute.netz_lobby

            def netz_lobby(self, n):
                lobby(self, n)
                with open(codedatei, "w") as f:
                    f.write(n["code"])
                if len(n["spieler"]) == 2:
                    self.netzSchicken("start")
            client.Execute.netz_lobby = netz_lobby
            self.spielen(eroeffnen=(1, []))
        else:
            suche, ende = network.Suche(), time.monotonic() + 60
            if network.eigeneAdresse():  # sonst hat dieser Rechner kein eigenes Netz, dann geht nur localhost
                suche.ziele = lambda z=suche.ziele: [a for a in z() if a != "127.0.0.1"]
            while not (os.path.exists(codedatei) and suche.schritt()):
                assert time.monotonic() < ende, "kein Spiel gefunden"
                time.sleep(.05)
            ziel, spiel = suche.schritt()[0]
            print("gefunden:", ziel, spiel, flush=True)
            assert not ziel[0].startswith("127.") or not network.eigeneAdresse()
            with open(codedatei) as f:
                self.spielen(*ziel, f.read())
        print(rolle, "ist zu frueh wieder im Menue", flush=True)
        os._exit(1)

    client.Execute.netzTakt, client.Execute.menu = netzTakt, menu
    client.Execute(client.screen, client.prepareAnimalImages())


if __name__ == "__main__":
    if sys.argv[1] in ("Gastgeber", "Gast"):
        spieler(*sys.argv[1:])
    ordner, bilder = map(os.path.abspath, sys.argv[1:3])
    os.makedirs(bilder, exist_ok=True)
    laufen = [subprocess.Popen([sys.executable, os.path.abspath(__file__), rolle, ordner, bilder]) for rolle in ("Gastgeber", "Gast")]
    sys.exit(max(abs(p.wait(240)) for p in laufen))
