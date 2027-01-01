"""Karte und Tiere muessen beim Verschieben und Zoomen zusammenbleiben, und die Karte muss das ganze Bild fuellen."""
import numpy as np
import pygame
import pytest

LUECKE = (255, 0, 255)


@pytest.fixture
def buehne(monkeypatch):
    import client
    from darstellung import Kartenlupe

    ex = object.__new__(client.Execute)
    ex.screen = client.screen
    ex.mapPicture = pygame.Surface((960, 960), 0, client.screen)
    ex.tilenbrx = ex.tilenbry = 60
    ex.saisonNr, ex.meerfarben = 0, [LUECKE] * 4
    ex.wasserpunkte, ex.kartenlupe = np.zeros((0, 3)), Kartenlupe()
    ex.mapzoomed = ex.vegetationGross = ex.vegetation = None
    ex.vegetationZeit = 10 ** 12
    monkeypatch.setattr(ex, "saisonWechseln", lambda: None, raising=False)
    return ex


@pytest.mark.parametrize("zoom", [1.3, 1.7, 2.3, 3.1, 4.0])
def test_karte_bleibt_beim_verschieben_unter_den_tieren(buehne, zoom):
    import client
    ex, breite, hoehe = buehne, client.BARBREITE, client.HOEHE
    pygame.draw.rect(ex.mapPicture, (255, 255, 255), (400, 0, 8, 960))
    ex.zoomfaktor = zoom
    abstaende = []
    for k in range(0, 260, 13):  # weiter als der vorbereitete Rand
        ex.posmap = ex.kartenGrenze((breite // 2 - 404 * zoom - k, hoehe // 2 - 480 * zoom - k), breite)
        ex.karteNeuBreite = breite
        ex.karteZeichnen()
        bild = pygame.surfarray.array3d(ex.screen)[:breite].astype(int)
        zeile = np.where(bild[:, hoehe // 2, 0] == bild[:, hoehe // 2, 1], bild[:, hoehe // 2, 1], 0)
        abstaende.append((zeile * (np.arange(breite) + 0.5)).sum() / zeile.sum() - ex.getScreenPos((404, 0))[0])
        if min(960 * zoom - breite, 960 * zoom - hoehe) > 0:
            assert not (bild == LUECKE).all(axis=2).any(), "offener Streifen am Bildrand"
    assert max(map(abs, abstaende)) < 1.6
    assert max(abstaende) - min(abstaende) < 1.2


def test_kartenlupe_ohne_naht(buehne):
    """Aus Stuecken zusammengesetzt muss dasselbe herauskommen wie am Stueck vergroessert."""
    from darstellung import Kartenlupe
    rng = np.random.default_rng(1)
    pygame.surfarray.blit_array(buehne.mapPicture, rng.integers(0, 255, (960, 960, 3)))
    lupe = Kartenlupe()
    klein = lupe.ausschnitt(buehne.mapPicture, pygame.Rect(100, 90, 200, 180), 4)
    lupe.STUECK, lupe.stuecke = 960, {}
    ganz = lupe.ausschnitt(buehne.mapPicture, pygame.Rect(100, 90, 200, 180), 4)
    assert (pygame.surfarray.array3d(klein) == pygame.surfarray.array3d(ganz)).all()


@pytest.mark.parametrize("nr", [0, 1])
def test_feine_karte_passt_zur_normalen(nr):
    """Beim Zoomen wird auf die feinere Fassung gewechselt: dort muss dasselbe an derselben Stelle liegen."""
    import Bildermusicsounds as bms
    fein, karte = bms.feineKarte(nr), bms.MAPPICTURES[nr]
    f = fein.get_width() // karte.get_width()
    w = karte.get_width()
    for stelle in (pygame.Rect(w // 2, w // 2, 160, 160), pygame.Rect(w - 192, w // 3, 160, 160)):
        klein = pygame.transform.smoothscale(fein.subsurface([v * f for v in stelle]), stelle.size)
        unterschied = pygame.surfarray.array3d(klein).astype(int) - pygame.surfarray.array3d(karte.subsurface(stelle))
        assert abs(unterschied).mean() < 6


def test_geaenderte_felder_auch_auf_der_feinen_karte(buehne):
    """Ein Biberdamm oder Wald, der im Spiel entsteht, muss auch hineingezoomt zu sehen sein, und wieder verschwinden koennen."""
    from darstellung import Kartenlupe, Malerei
    from terrainstats import COASTWATER
    fein = pygame.Surface((3840, 3840), 0, 24)
    fein.fill((200, 30, 30))
    lupe = Kartenlupe(fein, 960)
    felder = [(x, y) for x in range(8, 12) for y in range(8, 12)]
    rect = pygame.Rect(128, 128, 64, 64)
    lupe.malereien.append(Malerei(felder, COASTWATER))
    assert lupe.ausschnitt(buehne.mapPicture, rect, 4).get_at((128, 128)).b > 150
    lupe.malereien.append(Malerei(felder, None))
    lupe.leeren()
    assert lupe.ausschnitt(buehne.mapPicture, rect, 4).get_at((128, 128)).r > 150


def test_fluesse_muenden_ins_meer():
    """Jede Karte hat Deltas: Flussfelder, die direkt ans Kuestenwasser stossen."""
    from gameclass import getTileTerrainAndSet
    import Bildermusicsounds as bms
    from terrainstats import COASTWATER, RIVER
    for karte, (nx, ny) in bms.MAPFILES[:2]:
        gelaende = {(x, y): getTileTerrainAndSet(karte, (x, y))[0] for x in range(nx) for y in range(ny)}
        muendungen = [f for f, t in gelaende.items() if t == RIVER and any(
            gelaende.get((f[0] + dx, f[1] + dy)) == COASTWATER for dx in (-1, 0, 1) for dy in (-1, 0, 1))]
        assert len(muendungen) >= 4
