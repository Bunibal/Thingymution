from Bildermusicsounds import *


# Widget-Klassen
class ButtonNormal:
    def __init__(self, pos, label):
        self.font = FONT1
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
        return self.rect.collidepoint(pos)


class ButtonGame(ButtonNormal):
    def __init__(self, pos, label):
        ButtonNormal.__init__(self, pos, label)
        self.font = FONT2
        self.text = self.font.render(self.label, 1, TINTE)
        self.rect = pygame.rect.Rect(self.pos, (GROESSEBUTTONSGAME, GROESSEBUTTONSGAME // 5))
        self.image = buttons1


class TextFeld:
    def __init__(self, pos, initText, font, laenge=400):
        self.pos = pos
        self.font = font
        self.text = initText
        self.rendered = font.render(self.text, 1, TINTE)
        self.laenge = laenge

    def blitTextFeld(self, screen):
        rect = pygame.rect.Rect(self.pos, (self.laenge, 60))
        pygame.draw.rect(screen, (252, 246, 232), rect, border_radius=14)
        pygame.draw.rect(screen, TINTE, rect, 3, border_radius=14)
        screen.blit(self.rendered, self.rendered.get_rect(midleft=(rect.left + 16, rect.centery)))

    def keystroke(self, event):
        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        else:
            self.text = self.text + event.unicode
        self.rendered = self.font.render(self.text, 1, TINTE)


class MessageToPlayer:
    def __init__(self, text, kind):
        self.image = MESSAGEIMAGES[kind]
        self.pos = (BREITE // 5 * 2, HOEHE + 200)
        self.rendered = FONT1.render(text, 1, SCHWARZ)

    def blitmessage(self, window):
        window.blit(self.rendered, self.pos)
