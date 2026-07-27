from proctap import ProcessAudioCapture 
import numpy as np
import psutil
import pygame
from proctap.contrib import AudioAnalyzer, CLIVisualizer    

PID = 9392
WIDTH , HEIGHT = 900, 500

analyzer = AudioAnalyzer(sample_rate=48000, fft_size=2048)

def on_audio(pcm: bytes, frames: int):
    analyzer.process_audio(pcm)


def main():

    # tap = ProcessAudioCapture(pid=PID, on_data=on_audio)
    # tap.start()

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    pygame.display.set_caption("Audio visualizer")
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        screen.fill((15,15,20))
        pygame.draw.rect(screen, (40,40,50), (100,100,200,200))
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()


if __name__ == "__main__":
    main()