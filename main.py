from proctap import ProcTap, StreamConfig  
import numpy
import psutil
import pygame


def on_audio(pcm: bytes, frames: int):
    print(f"Recieved{len(pcm)} bytes in {frames} frames")

pid = 9392
