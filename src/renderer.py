import pygame

class Renderer:
    def __init__(self, width, height):
        pygame.init()
        self.window = pygame.display.set_mode((width, height))
        self.width = width
        self.height = height
        self.imagesMap = {}
    
    def flip(self):
        pygame.display.flip()

    def drawSquare(self, pos, size, r, g, b, a=255):
        pygame.draw.rect(self.window, (r, g, b, a), (pos[0], pos[1], size[0], size[1]))
    
    def drawTexture(self, pos, size, texture):
        key = (texture, tuple(size))
        if key not in self.imagesMap:
            # load once, scaled to the requested size and converted for fast blits
            image = pygame.image.load(texture).convert_alpha()
            self.imagesMap[key] = pygame.transform.smoothscale(image, size)
        self.window.blit(self.imagesMap[key], (pos[0], pos[1]))

    def fillBackground(self, r, g, b, a=255):
        pygame.draw.rect(self.window, (r, g, b, a), (0, 0, self.width, self.height))
