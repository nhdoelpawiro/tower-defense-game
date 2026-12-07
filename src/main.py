import renderer
import pygame

def main():
    render = renderer.Renderer(1280, 720)
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        render.fillBackground(255, 0, 255)
        render.flip()

if __name__ == "__main__":
    main()