import pygame

class Renderer:
    def __init__(self, width, height):
        pygame.init()
        self.window = pygame.display.set_mode((width, height))
        self.width = width
        self.height = height
    
    def flip(self):
        pygame.display.flip()

    def fillBackground(self, r, g, b, a=255):
        pygame.draw.rect(self.window, (r, g, b, a), (0, 0, self.width, self.height))