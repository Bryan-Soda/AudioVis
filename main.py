from proctap import ProcessAudioCapture 
import numpy as np
import psutil as ps
import pygame
from proctap.contrib import AudioAnalyzer
import time

PID = None

for proc in ps.process_iter(['name','pid','cmdline']):
    if proc.info['cmdline'] == ['Spotify.exe']:
        PID = proc.info['pid']
        # print(proc.info)
        # print(f"THE HOLY PID IS {proc.info['pid']}")

# print(f'PID = {PID}')

WIDTH , HEIGHT = 1280, 720
FFT_SIZE = 2048
FFT_NORM = 21 * np.log10(FFT_SIZE/4)
WIDTH_RATIO = 0.35
FPS = 75
N_BARS = 24                
BAR_GAP = 2               
MIN_FREQ, MAX_FREQ = 20, 20000
RISE_SPEED = 0.4
FALL_SPEED = 0.12
 
def make_log_bin_edges(freqs, n_bars, min_freq, max_freq):
    edges_hz = np.logspace(np.log10(min_freq), np.log10(max_freq), n_bars + 1)
    edges_idx = [int(np.searchsorted(freqs, f)) for f in edges_hz]

    # force strictly increasing so no bin is ever empty
    for i in range(1, len(edges_idx)):
        if edges_idx[i] <= edges_idx[i - 1]:
            edges_idx[i] = edges_idx[i - 1] + 1

    return edges_idx

def bar_levels(spectrum, bin_edges):
    levels = []
    for i in range(len(bin_edges) - 1):
        lo, hi = bin_edges[i], bin_edges[i + 1]
        if hi > lo:
            levels.append(float(np.mean(spectrum[lo:hi])))
        else:
            levels.append(-80.0)
    return levels

analyzer = AudioAnalyzer(sample_rate=48000, fft_size=FFT_SIZE)

def on_audio(pcm: bytes, frames: int):
    analyzer.process_audio(pcm)
 
 
def db_to_unit(db, min_db = -80.0, max_db = 0.0):
    return float(np.clip((db - min_db) / (max_db - min_db), 0.0, 1.0))

def main():
    tap = ProcessAudioCapture(pid=PID, on_data=on_audio)
    tap.start()
    pygame.init()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    fullscreen = False
    clock = pygame.time.Clock()
    pygame.display.set_caption("Audio visualizer")

    running = True

    color_cycle = ((0, 95, 212), (215, 38, 22), (255, 65, 150), (171, 71, 255), (215, 225, 235))
    screen_cycle = ((10, 10, 15), (212, 222, 224) )
    screen_index = 0
    color_index = 0
    color = color_cycle[color_index]
    bar_units = [0.0] * N_BARS  

    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_F11:
                        fullscreen = not fullscreen
                        if fullscreen:
                            screen = pygame.display.set_mode((0,0), pygame.FULLSCREEN)
                        else:
                            screen = pygame.display.set_mode((WIDTH, HEIGHT))
                    elif event.key == pygame.K_RIGHT:
                        color_index = (color_index + 1) % len(color_cycle)
                        color = color_cycle[color_index]
                    elif event.key == pygame.K_LEFT:
                        color_index = (color_index - 1) % len(color_cycle)
                        color = color_cycle[color_index]
                    elif event.key == pygame.K_UP:
                        screen_index = (screen_index + 1) % len(screen_cycle)
                    elif event.key == pygame.K_DOWN:
                        screen_index = (screen_index - 1) % len(screen_cycle)   
            # optimizes memory usage by killing unneeded calculations
            if analyzer.rms_db == -200:
                time.sleep(0.25)
                continue
            spectrum = analyzer.spectrum
            # print(analyzer.rms_db)
            width = screen.get_width()
            height = screen.get_height()
            screen.fill(screen_cycle[screen_index])
            # --- band bars (middle) ---
            bars_top = 0 # adjust for the bar visual cieling
            bars_bottom = height
            bar_area_h = bars_bottom - bars_top
            bin_edges = make_log_bin_edges(analyzer.freqs, N_BARS, MIN_FREQ, MAX_FREQ)
            levels = bar_levels(spectrum, bin_edges)

            total_gap = BAR_GAP * (N_BARS -1)
            bar_w = (width - 40 - total_gap) / N_BARS

            for i, level_db in enumerate(levels):
                norm_db = level_db - FFT_NORM
                target_u = db_to_unit(norm_db, -60, 0)

                if target_u > bar_units[i]:
                    speed = RISE_SPEED
                else:
                    speed = FALL_SPEED  
                bar_units[i] += (target_u - bar_units[i]) * speed
                h = int(bar_units[i] * bar_area_h)
                x = i * (bar_w + BAR_GAP)
                rect = pygame.Rect(int(x), bars_bottom - h, int(bar_w), h)

                # color = (0, 160, 255)

                pygame.draw.rect(screen, color, rect)

                highlight_h = min(4,h)

                if highlight_h > 0:
                    highlight_color = tuple(min(255, c + 80) for c in color)
                    highlight_rect = pygame.Rect(rect.x, rect.y, rect.width, highlight_h)
                    pygame.draw.rect(screen, highlight_color, highlight_rect)

            pygame.display.flip()
            clock.tick(FPS)
                
    finally:
        tap.close()
        pygame.quit()

if __name__ == "__main__":
    main()