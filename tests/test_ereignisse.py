import pytest

import ereignisse
from gameconstants import *
from test_spiel import pruefen


def test_plan_kuendigt_ereignisse_rechtzeitig_an(spiel):
    plan = ereignisse.planen(15)
    assert 4 <= len(plan) <= 7 and min(plan) >= ereignisse.ERSTE_RUNDE
    spiel.ereignisse = {2: "Frost"}
    assert ereignisse.vorhersage(spiel) is None
    spiel.frames = SEKUNDENZUG * FPSGAME
    assert ereignisse.vorhersage(spiel) == ("Frost", 1)


@pytest.mark.parametrize("name", ereignisse.EREIGNISSE)
def test_ereignis_tritt_ein(spiel, name):
    spiel.wildtiereAussetzen(20)
    spiel.ereignisse = {0: name}
    for _ in range((ereignisse.VERZOEGERUNG + 8) * FPSGAME):
        spiel.step()
    assert not spiel.ereignisse and spiel.ereignisJetzt == (name, 0)
    assert "Ereignis" in {typ for typ, _ in spiel.retrieveNotifications()}
    pruefen(spiel)
