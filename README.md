# AudioVis
An audio equalizer visualizer for Spotify, with a Flask backend for audio processing and a React + Vite frontend for rendering.

## Architecture

- **Backend** (`backend/`) — Python/Flask server that captures Spotify's audio via `proctap`, runs FFT analysis, and streams smoothed bar data over WebSocket at ~60fps.
- **Frontend** (`frontend/`) — React + Vite app with a Canvas-based visualizer that connects to the backend WebSocket and renders the frequency bars.

## Pre-reqs

- Python 3.10+ with a virtual environment
- Node.js 18+ (with npm or pnpm)
- Spotify desktop application running

## Setup & Run

### 1. Backend
```bash
# Advised to use a virtual enviroment!
cd backend
pip install -r requirements.txt
python app.py
```
The Flask server starts on `http://localhost:5000`.

### 2. Frontend
```bash
cd frontend
npm install       
npm run dev       
```
The Vite dev server starts on `http://localhost:5173` and proxies WebSocket connections to the backend.

### 3. Open the visualizer
Navigate to `http://localhost:5173` in your browser.

## Controls

| Key | Action |
|-----|--------|
| ← / → | Cycle bar colors |
| ↑ / ↓ | Cycle background colors |
| F11 | Toggle fullscreen |

## Legacy Program

The original pygame-based visualizer is preserved at `main_pygame.py`.
