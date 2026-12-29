from Bildermusicsounds import *


# Widget-Klassen
class ButtonNormal:
    def __init__(self, pos, label):
        self.font = FONT1 if FONT1.size(label)[0] < GROESSEBUTTONS - 30 else FONT2B
        self.pos, self.label = pos, label
        self.rect = pygame.rect.Rect(self.pos, (GROESSEBUTTONS, GROESSEBUTTONS // 5))
        self.text = self.font.render(self.label, 1, TINTE)
        self.image = buttonbig

    def blitButton(self, screen):
        rect = self.rect
        if rect.collidepoint(pygame.mouse.get_pos()):  # kleiner Hover-Effekt
            rect = rect.move(0, -3)
        screen.blit(self.image, rect)
        screen.blit(self.text, self.text.get_rect(center=rect.center))

    def checkCollision(self, pos):
        # inklusive der 3 Pixel, um die der Knopf beim Hover nach oben rutscht
        return self.rect.union(self.rect.move(0, -3)).collidepoint(pos)


class ButtonGame(ButtonNormal):
    """Knopf in der Seitenleiste: so breit, wie die Leiste es erlaubt (sonst ragt er auf kleinen Bildschirmen hinaus)."""
    BREITE = BREITE // 6 - 24  # ganze Leistenbreite minus Rand
    HOEHE = 44

    def __init__(self, pos, label):
        ButtonNormal.__init__(self, pos, label)
        breite = ButtonGame.BREITE
        # Platz rechts fuer das Punkte-Abzeichen lassen
        self.font = next((f for f in (FONT2B, FONT2, FONT3) if f.size(label)[0] < breite - 80), FONT3)
        self.text = self.font.render(self.label, 1, TINTE)
        x = BARBREITE + (BREITE - BARBREITE - breite) // 2  # mittig in der Leiste
        self.rect = pygame.rect.Rect((x, self.pos[1]), (breite, ButtonGame.HOEHE))
        self.image = pygame.transform.smoothscale(buttons1, self.rect.size)


class TextFeld:
    def __init__(self, pos, text, font, breite=400, maximal=40, erlaubt=str.isprintable):
        self.pos, self.text, self.font, self.breite, self.maximal, self.erlaubt = pos, text, font, breite, maximal, erlaubt

    def blitTextFeld(self, screen):
        rect = pygame.rect.Rect(self.pos, (self.breite, 60))
        pygame.draw.rect(screen, (252, 246, 232), rect, border_radius=14)
        pygame.draw.rect(screen, TINTE, rect, 3, border_radius=14)
        bild = self.font.render(self.text, 1, TINTE)
        ort = bild.get_rect(midleft=(rect.left + 16, rect.centery))
        screen.blit(bild, ort)
        if pygame.time.get_ticks() // 500 % 2:  # Schreibmarke
            pygame.draw.line(screen, TINTE, (ort.right + 3, rect.top + 14), (ort.right + 3, rect.bottom - 14), 2)

    def keystroke(self, event):
        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.unicode and self.erlaubt(event.unicode):
            self.text = (self.text + event.unicode)[:self.maximal]


class MessageToPlayer:
    def __init__(self, text, kind):
        self.image = MESSAGEIMAGES[kind]
        self.pos = (BREITE // 5 * 2, HOEHE + 200)
        self.rendered = FONT1.render(text, 1, SCHWARZ)

    def blitmessage(self, window):
        window.blit(self.rendered, self.pos)
