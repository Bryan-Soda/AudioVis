import { useRef, useEffect, useState, useCallback } from 'react';

const BAR_COLORS = ['#005FD4', '#D72616', '#FF4196', '#AB47FF', '#D7E1EB'];
const BG_COLORS = ['#0A0A0F', '#D4DEE0'];
const N_BARS = 24;

function lightenColor(hex, amount = 0.4) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  const lightenR = Math.min(255, Math.round(r + (255 - r) * amount));
  const lightenG = Math.min(255, Math.round(g + (255 - g) * amount));
  const lightenB = Math.min(255, Math.round(b + (255 - b) * amount));
  return `rgb(${lightenR},${lightenG},${lightenB})`;
}

export default function Visualizer() {
  const canvasRef = useRef(null);
  const barsRef = useRef(new Float32Array(N_BARS));
  const wsRef = useRef(null);
  const animFrameRef = useRef(null);
  const [barColorIdx, setBarColorIdx] = useState(0);
  const [bgColorIdx, setBgColorIdx] = useState(0);

  // Keep refs for colors so the draw loop doesn't depend on state
  const barColorIdxRef = useRef(barColorIdx);
  const bgColorIdxRef = useRef(bgColorIdx);
  useEffect(() => { barColorIdxRef.current = barColorIdx; }, [barColorIdx]);
  useEffect(() => { bgColorIdxRef.current = bgColorIdx; }, [bgColorIdx]);

  // WebSocket connection with auto-reconnect
  const connectWs = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
    const wsUrl = `${protocol}://${window.location.host}/ws`;
    const ws = new WebSocket(wsUrl);

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.bars && data.bars.length === N_BARS) {
          for (let i = 0; i < N_BARS; i++) {
            barsRef.current[i] = data.bars[i];
          }
        }
      } catch (e) {
        // ignore malformed frames
      }
    };

    ws.onclose = () => {
      setTimeout(() => {
        if (wsRef.current === ws) {
          connectWs();
        }
      }, 1000);
    };

    ws.onerror = () => {
      ws.close();
    };

    wsRef.current = ws;
  }, []);

  // Render loop
  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };
    resize();
    window.addEventListener('resize', resize);

    const draw = () => {
      const w = canvas.width;
      const h = canvas.height;
      const bgColor = BG_COLORS[bgColorIdxRef.current];
      const barColor = BAR_COLORS[barColorIdxRef.current];
      const highlightColor = lightenColor(barColor, 0.45);

      // Clear background
      ctx.fillStyle = bgColor;
      ctx.fillRect(0, 0, w, h);

      const gap = 4;
      const totalGap = gap * (N_BARS + 1);
      const barWidth = (w - totalGap) / N_BARS;
      const highlightHeight = Math.max(3, barWidth * 0.12);

      for (let i = 0; i < N_BARS; i++) {
        const level = barsRef.current[i];
        const barH = level * h * 0.95;
        const x = gap + i * (barWidth + gap);
        const y = h - barH;

        // Main bar
        ctx.fillStyle = barColor;
        ctx.fillRect(x, y, barWidth, barH);

        // Highlight strip at top of bar
        if (barH > highlightHeight) {
          ctx.fillStyle = highlightColor;
          ctx.fillRect(x, y, barWidth, highlightHeight);
        }
      }

      animFrameRef.current = requestAnimationFrame(draw);
    };

    animFrameRef.current = requestAnimationFrame(draw);

    return () => {
      window.removeEventListener('resize', resize);
      cancelAnimationFrame(animFrameRef.current);
    };
  }, []);

  // WebSocket lifecycle
  useEffect(() => {
    connectWs();
    return () => {
      if (wsRef.current) {
        // Prevent reconnect on intentional close
        const ws = wsRef.current;
        wsRef.current = null;
        ws.onclose = null;
        ws.close();
      }
    };
  }, [connectWs]);

  // Keyboard controls
  useEffect(() => {
    const handleKeyDown = (e) => {
      switch (e.key) {
        case 'ArrowRight':
          setBarColorIdx((prev) => (prev + 1) % BAR_COLORS.length);
          break;
        case 'ArrowLeft':
          setBarColorIdx((prev) => (prev - 1 + BAR_COLORS.length) % BAR_COLORS.length);
          break;
        case 'ArrowDown':
          setBgColorIdx((prev) => (prev + 1) % BG_COLORS.length);
          break;
        case 'ArrowUp':
          setBgColorIdx((prev) => (prev - 1 + BG_COLORS.length) % BG_COLORS.length);
          break;
        case 'F11':
          e.preventDefault();
          if (!document.fullscreenElement) {
            document.documentElement.requestFullscreen();
          } else {
            document.exitFullscreen();
          }
          break;
        default:
          break;
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  return (
    <canvas
      ref={canvasRef}
      style={{
        display: 'block',
        position: 'fixed',
        top: 0,
        left: 0,
        width: '100vw',
        height: '100vh',
      }}
    />
  );
}
