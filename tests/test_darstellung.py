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
