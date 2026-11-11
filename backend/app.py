"""
FastAPI + WebSocket backend for AudioVis.
Captures Spotify audio via proctap, runs FFT analysis,
and streams smoothed bar heights to the React frontend over a WebSocket.
"""

import asyncio
import json
import threading
import time

import numpy as np
import psutil as ps
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from proctap import ProcessAudioCapture
from proctap.contrib import AudioAnalyzer

# ── Audio / FFT constants ────────────────────────────────────────────────────
FFT_SIZE = 2048
FFT_NORM = 21 * np.log10(FFT_SIZE / 4)
N_BARS = 24
MIN_FREQ = 20
MAX_FREQ = 20000
RISE_SPEED = 0.4
FALL_SPEED = 0.12
SAMPLE_RATE = 48000
TARGET_FPS = 60
FRAME_INTERVAL = 1.0 / TARGET_FPS

# ── Audio analyser (shared across threads) ───────────────────────────────────
analyzer = AudioAnalyzer(sample_rate=SAMPLE_RATE, fft_size=FFT_SIZE)


# ── DSP helpers ──────────────────────────────────────────────────────────────
def make_log_bin_edges(freqs, n_bars, min_freq, max_freq):
    """Return index edges into *freqs* for *n_bars* log-spaced bands."""
    edges_hz = np.logspace(np.log10(min_freq), np.log10(max_freq), n_bars + 1)
    edges_idx = np.searchsorted(freqs, edges_hz)
    # Force strictly increasing so no bin is ever empty
    for i in range(1, len(edges_idx)):
        if edges_idx[i] <= edges_idx[i - 1]:
            edges_idx[i] = edges_idx[i - 1] + 1
    return edges_idx

def bar_levels(spectrum, bin_edges):
    """Average dB in each frequency band."""
    levels = []
    for i in range(len(bin_edges) - 1):
        lo, hi = bin_edges[i], bin_edges[i + 1]
        if hi > lo:
            levels.append(float(np.mean(spectrum[lo:hi])))
        else:
            levels.append(-80.0)
    return levels

def db_to_unit(db, min_db=-80.0, max_db=0.0):
    return float(np.clip((db - min_db) / (max_db - min_db), 0.0, 1.0))

# ── Spotify PID discovery ────────────────────────────────────────────────────
def find_spotify_pid():
    """Return the PID of a running Spotify.exe process, or None."""
    for proc in ps.process_iter(["pid", "cmdline"]):
        try:
            if proc.info["cmdline"] == ["Spotify.exe"]:
                return proc.info["pid"]
        except (ps.NoSuchProcess, ps.AccessDenied):
            continue
    return None

# ── Audio capture ────────────────────────────────────────────────────────────
def on_audio(pcm, frames):
    analyzer.process_audio(pcm)

_tap = None
_tap_lock = threading.Lock()

def ensure_capture():
    """Start the audio capture once; raises if Spotify is not running."""
    global _tap
    with _tap_lock:
        if _tap is not None:
            return
        pid = find_spotify_pid()
        if pid is None:
            raise RuntimeError(
                "Spotify.exe not found – make sure the desktop app is running."
            )
        _tap = ProcessAudioCapture(pid=pid, on_data=on_audio)
        _tap.start()


# ── FastAPI app ──────────────────────────────────────────────────────────────
app = FastAPI(title="AudioVis Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.websocket("/ws")
async def ws_audio(websocket: WebSocket):
    """
    Stream audio visualisation data to the client at ~60 fps.
    Each message is a JSON object:
        {"bars": [float, …], "rms_db": float}
    """
    await websocket.accept()

    # Start audio capture on first connection (thread-safe, runs once)
    loop = asyncio.get_event_loop()
    try:
        await loop.run_in_executor(None, ensure_capture)
    except RuntimeError as e:
        await websocket.send_text(json.dumps({"error": str(e)}))
        await websocket.close()
        return

    bar_units = [0.0] * N_BARS

    try:
        while True:
            t0 = time.perf_counter()

            # Offload DSP to a thread so the event loop stays free
            payload = await loop.run_in_executor(None, _compute_frame, bar_units)

            await websocket.send_text(payload)

            elapsed = time.perf_counter() - t0
            sleep_time = FRAME_INTERVAL - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

    except WebSocketDisconnect:
        # Clean disconnect — browser closed/reloaded; nothing to do
        pass
    except Exception:
        # Any other send/receive error; just drop the connection
        pass


def _compute_frame(bar_units: list) -> str:
    """DSP: build one JSON frame and mutate bar_units in-place."""
    rms = analyzer.rms_db

    # Spotify silent / no data yet — return flat bars
    if rms <= -190:
        return json.dumps({"bars": bar_units[:], "rms_db": -200.0})

    spectrum = analyzer.spectrum
    bin_edges = make_log_bin_edges(analyzer.freqs, N_BARS, MIN_FREQ, MAX_FREQ)
    levels = bar_levels(spectrum, bin_edges)

    for i, level_db in enumerate(levels):
        norm_db = level_db - FFT_NORM
        target_u = db_to_unit(norm_db, -60, 0)
        speed = RISE_SPEED if target_u > bar_units[i] else FALL_SPEED
        bar_units[i] += (target_u - bar_units[i]) * speed

    return json.dumps({
        "bars": [round(b, 4) for b in bar_units],
        "rms_db": round(float(rms), 2),
    })


# ── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=5000, reload=False)
