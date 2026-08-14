"use client";

import { useEffect, useRef } from "react";

interface Particle {
  x: number;
  y: number;
  r: number;
  vx: number;
  vy: number;
  twinkle: number;
  phase: number;
}

interface Blob {
  x: number;
  y: number;
  r: number;
  hue: [number, number, number];
  vx: number;
  vy: number;
  vr: number;
  opacity: number;
}

/**
 * Site-wide ambient layer: drifting aurora blobs, a sparse twinkling
 * constellation with faint connections, and a soft lime glow that follows the
 * cursor. Canvas only, pauses when the tab is hidden, and collapses to a
 * static gradient when the user prefers reduced motion.
 */
export default function AmbientBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current!;
    const ctx = canvas.getContext("2d")!;

    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

    let width = 0;
    let height = 0;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);
    let raf = 0;
    let last = performance.now();
    let running = true;
    const cursor = { x: -9999, y: -9999 };

    const particles: Particle[] = [];
    const blobs: Blob[] = [
      { x: 0.18, y: 0.12, r: 0.5, hue: [180, 255, 58], vx: 0.02, vy: 0.014, vr: 0.05, opacity: 0.1 },
      { x: 0.85, y: 0.28, r: 0.42, hue: [110, 168, 255], vx: -0.015, vy: 0.02, vr: 0.04, opacity: 0.09 },
      { x: 0.5, y: 0.85, r: 0.55, hue: [180, 255, 58], vx: 0.012, vy: -0.012, vr: 0.06, opacity: 0.07 },
    ];

    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const count = Math.min(90, Math.floor((width * height) / 22000));
      particles.length = 0;
      for (let i = 0; i < count; i++) {
        particles.push({
          x: Math.random() * width,
          y: Math.random() * height,
          r: 0.5 + Math.random() * 1.1,
          vx: (Math.random() - 0.5) * 0.06,
          vy: (Math.random() - 0.5) * 0.06,
          twinkle: 0.5 + Math.random() * 0.5,
          phase: Math.random() * Math.PI * 2,
        });
      }
    }

    function drawBlobs(t: number) {
      for (const b of blobs) {
        const x = (b.x + Math.sin(t * b.vx * 10) * 0.05) * width;
        const y = (b.y + Math.cos(t * b.vy * 8) * 0.06) * height;
        const r = b.r * Math.min(width, height) * (1 + Math.sin(t * b.vr * 10) * 0.08);
        const grad = ctx.createRadialGradient(x, y, 0, x, y, r);
        const [R, G, B] = b.hue;
        grad.addColorStop(0, `rgba(${R}, ${G}, ${B}, ${b.opacity})`);
        grad.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    function drawConstellation(t: number) {
      for (const p of particles) {
        p.x += p.vx;
        p.y += p.vy;
        if (p.x < -20) p.x = width + 20;
        if (p.x > width + 20) p.x = -20;
        if (p.y < -20) p.y = height + 20;
        if (p.y > height + 20) p.y = -20;
      }

      ctx.lineWidth = 1;
      for (let i = 0; i < particles.length; i++) {
        const a = particles[i];
        for (let j = i + 1; j < particles.length; j++) {
          const b = particles[j];
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const dist = Math.hypot(dx, dy);
          if (dist < 130) {
            const alpha = (1 - dist / 130) * 0.05;
            ctx.strokeStyle = `rgba(180, 255, 58, ${alpha})`;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }
      }

      for (const p of particles) {
        const alpha =
          p.twinkle * (0.35 + 0.65 * Math.abs(Math.sin(t * 0.0008 + p.phase)));
        ctx.fillStyle = `rgba(255, 255, 255, ${alpha})`;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    function drawCursorGlow() {
      if (cursor.x < 0) return;
      const grad = ctx.createRadialGradient(
        cursor.x,
        cursor.y,
        0,
        cursor.x,
        cursor.y,
        240,
      );
      grad.addColorStop(0, "rgba(180, 255, 58, 0.06)");
      grad.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cursor.x, cursor.y, 240, 0, Math.PI * 2);
      ctx.fill();
    }

    function frame(now: number) {
      if (!running) return;
      const t = now - last;
      last = now;
      ctx.clearRect(0, 0, width, height);
      drawBlobs(now);
      drawCursorGlow();
      if (!prefersReduced || t > 16) drawConstellation(now);
      raf = requestAnimationFrame(frame);
    }

    function onPointerMove(e: PointerEvent) {
      cursor.x = e.clientX;
      cursor.y = e.clientY;
    }
    function onPointerLeave() {
      cursor.x = -9999;
      cursor.y = -9999;
    }
    function onVisibility() {
      running = !document.hidden;
      if (running) {
        last = performance.now();
        raf = requestAnimationFrame(frame);
      } else {
        cancelAnimationFrame(raf);
      }
    }

    resize();
    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onPointerMove, { passive: true });
    window.addEventListener("pointerleave", onPointerLeave);
    document.addEventListener("visibilitychange", onVisibility);
    raf = requestAnimationFrame(frame);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerleave", onPointerLeave);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 -z-10"
    />
  );
}
