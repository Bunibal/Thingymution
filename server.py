"""Server fuer Mehrspieler-Partien:  python server.py [Kartennummer]   (0 = grosse Insel, 1 = kleine Insel)"""
import sys
import threading
import traceback
from _thread import start_new_thread

from gameclass import *
from network import *
from pygame.time import Clock, get_ticks
from gameelements import TIERE, EVENTS, POINTS

pygame.quit() # weil pygame gestartet wird
TIERCAP = 10000

try:
    IPAddr = socket.gethostbyname(socket.gethostname())
except OSError:
    IPAddr = "unbekannt"
mapNr = int(sys.argv[1] if len(sys.argv) > 1 else input("Karte (0 = gross, 1 = klein): "))
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("", PORT))
s.listen(2)
print("Server laeuft. IP-Adresse fuer die Mitspieler:", IPAddr)
game = Game(mapNr)
game.wildtiereAussetzen()  # wilde Herden beim Start
activePlayers = []
forcePausing = []
doingTurn = []
gameover = False
over = False
points = []
notifications = []
# Die Simulation und jeder Spieler laufen in eigenen Threads: wer das Spiel liest oder veraendert, haelt diese Sperre
sperre = threading.RLock()


def threaded_simulation():
    print("Simulation gestartet")
    uhr = Clock()
    lastFrames = 0
    lastTime = get_ticks()
    while True:
        uhr.tick(FPSGAME * SPIELTEMPO)
        with sperre:
            lastFrames, lastTime = simulationsschritt(lastFrames, lastTime)


def simulationsschritt(lastFrames, lastTime):
    global forcePausing, gameover
    if not isBlocking():
        game.step()
        if (game.frames - lastFrames) >= 5*FPSGAME:
            now = get_ticks()
            print("Game Laeuft, Kreaturen:", len(game.livingThings))
            print("FPS:", (game.frames - lastFrames) / (now-lastTime) * 1000)
            lastTime = get_ticks()
            lastFrames = game.frames
        if game.frames >= FPSGAME * GAMELENGTH:
            gameover = True
        elif game.frames % (FPSGAME * SEKUNDENZUG) == 0:
            forcePausing = playerCount * [True]
        if game.frames % (FPSGAME * SEKUNDENPUNKTE) == 0:
            pointsRN = game.getpoints(playerCount, POINTS)
            for i in range(len(points)):
                points[i] += pointsRN[i]
    else:
        if game.frames > lastFrames:
            now = get_ticks()
            print("FPS:", (game.frames - lastFrames) / (now-lastTime) * 1000)
            lastFrames = game.frames
        lastTime = get_ticks()
    newNots = game.retrieveNotifications()
    for notf in newNots:
        for plI in activePlayers:
            notifications[plI].append(notf)
    return lastFrames, lastTime


def isBlocking():
    if True in [forcePausing[i] for i in activePlayers]:
        return True
    if True in [doingTurn[i] for i in activePlayers]:
        return True
    return False


def threaded_client(conn, player):
    global over
    print("Player %i joined" % player)
    tile = (0, 0)
    infoAnimals = []
    try:
        senden(conn, (player, mapNr))
        while True:
            msg = empfangen(conn)
            with sperre:
                amKartenSpielen = msg[0]
                doingTurn[player] = amKartenSpielen
                for i in range(1, len(msg)):
                    if msg[i][0] == SPAWNTIER:
                        for j in range(msg[i][3]):
                            game.addCreature(TIERE[msg[i][1]], msg[i][2], player)
                    elif msg[i][0] == EVOLUTION:
                        game.evolutionsschub(msg[i][1], player)
                    elif msg[i][0] == GENFLUSS:
                        game.genfluss(msg[i][1], player)
                    elif msg[i][0] == DOEVENT:
                        EVENTS[msg[i][1]](game, msg[i][2])
                    elif msg[i][0] == MOUSETILE:
                        tile = msg[i][1]
                    elif msg[i][0] == ADVANCE:
                        game.mutate(msg[i][1], player)
                    elif msg[i][0] == INFOANIMALS:
                        infoAnimals = msg[i][1]
                    elif msg[i][0] == UNLOCK:
                        game.unlockMutation(msg[i][1], player)
                    elif msg[i][0] == KILLSERVER:
                        over = True
                antwort = msgToClient(player, tile, infoAnimals)
            senden(conn, antwort)
    except (OSError, EOFError, pickle.UnpicklingError) as e:
        print("Spieler %i ist weg: %s" % (player, e))
    except Exception:  # eine kaputte Nachricht darf nur diesen Spieler kosten, nicht die Partie der anderen
        print("Spieler %i wird getrennt, unerwarteter Fehler:" % player)
        traceback.print_exc()
    finally:  # sonst wartet das Spiel fuer immer auf seinen Zug
        with sperre:
            activePlayers.remove(player)
        conn.close()


def msgToClient(player, tilemouse, infoAnimals):
    startturn = forcePausing[player]
    if startturn:
        forcePausing[player] = False
    stateall, statetile = game.encodeGameState(tilemouse, infoAnimals)
    sendNots = notifications[player]
    notifications[player] = notifications[player][len(sendNots):] # um keine notifications zu verlieren
    if len(stateall) > TIERCAP:
        stateall = stateall[:TIERCAP]
        print("Warnung: Zu viele Tiere")
    if gameover:
        action = GAMEOVER
    elif startturn:
        action = TURN
    else:
        action = NOTURN
    return [action, (points, playerCount), stateall, statetile, sendNots, game.frames]

playerCount = 0
s.settimeout(10)
while True:
    print("Now listening to connections")
    connfound = True
    try:
        conn, addr = s.accept()
    except socket.timeout:
        connfound = False
    if connfound:
        print("Connected to:", addr)
        if playerCount == 0:
            start_new_thread(threaded_simulation, ())

        with sperre:
            activePlayers.append(playerCount)
            doingTurn.append(False)
            forcePausing.append(True)
            points.append(0)
            notifications.append([])
            game.addPlayer()
            start_new_thread(threaded_client, (conn, playerCount))
            playerCount += 1
    if over:
        break
