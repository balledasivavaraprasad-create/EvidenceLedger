import { useCallback, useEffect, useRef, useState } from "react";
import { mapScrollToVideoProgress, VIDEO_MEDIA_CONFIG } from "@/data/cinematicScenes";
import { gsap } from "@/motion/register";

interface CinematicFrameCanvasProps {
  initialProgressRef: React.MutableRefObject<number>;
  subscribeProgress: (listener: (scrollProgress: number) => void) => () => void;
  isVisible: boolean;
  posterSrc?: string;
  posterAlt: string;
}

const TOTAL_FRAMES = VIDEO_MEDIA_CONFIG.frame4kCount;
const ANCHOR_STEP = 10;
const MAX_CONCURRENT_DECODES = 4;

function getMaxLruBitmaps(): number {
  if (typeof window === "undefined") return 64;
  return window.innerWidth < 768 ? 32 : 96;
}

function getTargetDecodeWidth(): number {
  if (typeof window === "undefined") return 1920;
  const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
  const desired = Math.round(window.innerWidth * dpr);
  if (window.innerWidth < 768) {
    return Math.min(1280, Math.max(720, desired));
  }
  return Math.min(1920, Math.max(1280, desired));
}

function decodeBitmapFast(blob: Blob): Promise<ImageBitmap> {
  return createImageBitmap(blob, {
    resizeWidth: getTargetDecodeWidth(),
    resizeQuality: "high",
  });
}

function frameUrl(indexZeroBased: number): string {
  const num = String(Math.min(TOTAL_FRAMES, Math.max(1, indexZeroBased + 1))).padStart(4, "0");
  return VIDEO_MEDIA_CONFIG.frame4kPattern.replace("{index}", num);
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - edge0) / Math.max(0.0001, edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

/**
 * High-FPS Scroll-Synchronized Frame Compositor:
 * - Downsamples 4K source WebPs once during async decode (`<=1920px`) to eliminate VRAM thrashing.
 * - Prefetches directionally ahead without pausing during wheel/touch input.
 * - Uses crisp single-stage exponential tracking with sub-frame crossfades.
 */
export function CinematicFrameCanvas({
  initialProgressRef,
  subscribeProgress,
  isVisible,
  posterSrc = VIDEO_MEDIA_CONFIG.initialPoster,
  posterAlt,
}: CinematicFrameCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const targetFloatIdxRef = useRef(0);
  const renderedFloatIdxRef = useRef(0);
  const scrollDirRef = useRef(1);
  const lastRenderKeyRef = useRef("");
  const videoProgressRef = useRef(0);
  const visibleRef = useRef(isVisible);
  visibleRef.current = isVisible;

  const firstFrameSignaledRef = useRef(false);
  const [firstFrameReady, setFirstFrameReady] = useState(false);

  const blobCacheRef = useRef<Map<number, Blob>>(new Map());
  const inFlightFetchRef = useRef<Set<number>>(new Set());
  const anchorBitmapsRef = useRef<Map<number, ImageBitmap>>(new Map());
  const bitmapLruRef = useRef<Map<number, ImageBitmap>>(new Map());
  const activeDecodesRef = useRef(0);
  const inFlightDecodeSetRef = useRef<Set<number>>(new Set());

  const getCachedBitmap = useCallback((idx: number): ImageBitmap | null => {
    const anchor = anchorBitmapsRef.current.get(idx);
    if (anchor) return anchor;
    const map = bitmapLruRef.current;
    const bmp = map.get(idx);
    if (!bmp) return null;
    map.delete(idx);
    map.set(idx, bmp);
    return bmp;
  }, []);

  const drawCompositeFrame = useCallback(
    (bmpA: ImageBitmap, bmpB: ImageBitmap | null, blendAlpha: number, renderKey: string) => {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext("2d", { alpha: false, desynchronized: true });
      if (!ctx) return;

      const cw = canvas.width;
      const ch = canvas.height;
      if (cw === 0 || ch === 0) return;

      const iw = bmpA.width;
      const ih = bmpA.height;
      const coverScale = Math.max(cw / iw, ch / ih);

      const viewportAspect = cw / ch;
      const vp = videoProgressRef.current;
      const portraitBlend =
        viewportAspect < 0.85 && vp > 0.68 ? smoothstep(0.68, 0.82, vp) : 0;
      const calligraphySafeScale = cw / (iw * 0.68);
      const targetScale =
        portraitBlend > 0
          ? coverScale * (1 - portraitBlend) +
            Math.min(coverScale, calligraphySafeScale) * portraitBlend
          : coverScale;

      if (targetScale < coverScale) {
        ctx.fillStyle = "#080B12";
        ctx.fillRect(0, 0, cw, ch);
      }

      const dw = iw * targetScale;
      const dh = ih * targetScale;
      const dx = (cw - dw) * 0.5;
      const dy = (ch - dh) * 0.5;

      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = "medium";
      ctx.globalAlpha = 1;
      ctx.drawImage(bmpA, dx, dy, dw, dh);

      if (bmpB && blendAlpha > 0.04 && blendAlpha < 0.96) {
        ctx.globalAlpha = blendAlpha;
        ctx.drawImage(bmpB, dx, dy, dw, dh);
        ctx.globalAlpha = 1;
      }

      if (dy > 4) {
        const feather = Math.min(44, Math.max(16, dh * 0.08));
        const topGrad = ctx.createLinearGradient(0, dy, 0, dy + feather);
        topGrad.addColorStop(0, "#080B12");
        topGrad.addColorStop(1, "rgba(8, 11, 18, 0)");
        ctx.fillStyle = topGrad;
        ctx.fillRect(0, dy - 1, cw, feather + 1);

        const botY = dy + dh;
        const botGrad = ctx.createLinearGradient(0, botY - feather, 0, botY);
        botGrad.addColorStop(0, "rgba(8, 11, 18, 0)");
        botGrad.addColorStop(1, "#080B12");
        ctx.fillStyle = botGrad;
        ctx.fillRect(0, botY - feather, cw, feather + 2);
      }

      lastRenderKeyRef.current = renderKey;
      if (!firstFrameSignaledRef.current) {
        firstFrameSignaledRef.current = true;
        setFirstFrameReady(true);
      }
    },
    [],
  );

  const insertLruBitmap = useCallback((idx: number, bmp: ImageBitmap, isAnchor: boolean) => {
    if (isAnchor) {
      const old = anchorBitmapsRef.current.get(idx);
      anchorBitmapsRef.current.set(idx, bmp);
      if (old && old !== bmp) old.close();
      return;
    }

    const map = bitmapLruRef.current;
    if (map.has(idx)) {
      const old = map.get(idx)!;
      map.delete(idx);
      if (old !== bmp) old.close();
    }
    map.set(idx, bmp);
    const maxBitmaps = getMaxLruBitmaps();
    while (map.size > maxBitmaps) {
      const oldestKey = map.keys().next().value;
      if (oldestKey === undefined) break;
      const oldestBmp = map.get(oldestKey);
      map.delete(oldestKey);
      oldestBmp?.close();
    }
  }, []);

  const renderAtFloatIndex = useCallback(
    (floatIdx: number) => {
      const idxA = Math.min(TOTAL_FRAMES - 1, Math.max(0, Math.floor(floatIdx)));
      const idxB = Math.min(TOTAL_FRAMES - 1, idxA + 1);
      const frac = floatIdx - idxA;

      const cw = canvasRef.current?.width ?? 1440;
      const ch = canvasRef.current?.height ?? 900;
      const vp = videoProgressRef.current;
      const portraitModeKey = Math.round(
        (cw / ch < 0.85 && vp > 0.68 ? smoothstep(0.68, 0.82, vp) : 0) * 100,
      );

      const bmpA = getCachedBitmap(idxA);
      const bmpB = idxB !== idxA ? getCachedBitmap(idxB) : null;

      if (bmpA) {
        const useBlend = Boolean(bmpB && frac > 0.04 && frac < 0.96);
        const quantizedAlpha = useBlend ? Math.round(frac * 16) / 16 : 0;
        const renderKey = `${idxA}:${useBlend ? idxB : idxA}:${quantizedAlpha}:${portraitModeKey}:${cw}`;
        if (lastRenderKeyRef.current !== renderKey) {
          drawCompositeFrame(bmpA, useBlend ? bmpB : null, quantizedAlpha, renderKey);
        }
        return;
      }

      // Nearest cached frame fallback
      const target = Math.round(floatIdx);
      let bestIdx = -1;
      let bestDist = Infinity;
      for (const k of bitmapLruRef.current.keys()) {
        const d = Math.abs(k - target);
        if (d < bestDist) {
          bestDist = d;
          bestIdx = k;
        }
      }
      for (const k of anchorBitmapsRef.current.keys()) {
        const d = Math.abs(k - target);
        if (d < bestDist) {
          bestDist = d;
          bestIdx = k;
        }
      }
      if (bestIdx !== -1) {
        const renderKey = `near:${bestIdx}:${portraitModeKey}:${cw}`;
        if (lastRenderKeyRef.current !== renderKey) {
          const nearest = getCachedBitmap(bestIdx);
          if (nearest) drawCompositeFrame(nearest, null, 0, renderKey);
        }
      }
    },
    [drawCompositeFrame, getCachedBitmap],
  );

  const pumpDecodes = useCallback(() => {
    if (activeDecodesRef.current >= MAX_CONCURRENT_DECODES) return;
    const target = Math.round(targetFloatIdxRef.current);
    const dir = scrollDirRef.current;

    const candidates: number[] = [target];
    for (let step = 1; step <= 14; step++) {
      candidates.push(target + dir * step);
      if (step <= 5) candidates.push(target - dir * step);
    }

    for (const idx of candidates) {
      if (activeDecodesRef.current >= MAX_CONCURRENT_DECODES) break;
      if (idx < 0 || idx >= TOTAL_FRAMES) continue;
      if (anchorBitmapsRef.current.has(idx) || bitmapLruRef.current.has(idx)) continue;
      if (inFlightDecodeSetRef.current.has(idx)) continue;
      const blob = blobCacheRef.current.get(idx);
      if (!blob) continue;

      activeDecodesRef.current += 1;
      inFlightDecodeSetRef.current.add(idx);
      const isAnchor = idx % ANCHOR_STEP === 0 || idx === TOTAL_FRAMES - 1;

      void decodeBitmapFast(blob)
        .then((bmp) => {
          insertLruBitmap(idx, bmp, isAnchor);
          if (Math.abs(idx - renderedFloatIdxRef.current) <= 2.5) {
            renderAtFloatIndex(renderedFloatIdxRef.current);
          }
        })
        .catch(() => {
          // Ignore teardown
        })
        .finally(() => {
          inFlightDecodeSetRef.current.delete(idx);
          activeDecodesRef.current -= 1;
          pumpDecodes();
        });
    }
  }, [insertLruBitmap, renderAtFloatIndex]);

  const fetchFrameBlob = useCallback(
    async (idx: number, decodeAsAnchor = false): Promise<void> => {
      if (idx < 0 || idx >= TOTAL_FRAMES) return;
      if (blobCacheRef.current.has(idx)) {
        if (decodeAsAnchor && !anchorBitmapsRef.current.has(idx)) {
          const blob = blobCacheRef.current.get(idx)!;
          try {
            const bmp = await decodeBitmapFast(blob);
            insertLruBitmap(idx, bmp, true);
            renderAtFloatIndex(renderedFloatIdxRef.current);
          } catch {
            // Ignore unmount
          }
        }
        return;
      }
      if (inFlightFetchRef.current.has(idx)) return;

      inFlightFetchRef.current.add(idx);
      try {
        const res = await fetch(frameUrl(idx));
        if (!res.ok) return;
        const blob = await res.blob();
        blobCacheRef.current.set(idx, blob);
        if (decodeAsAnchor && !anchorBitmapsRef.current.has(idx)) {
          const bmp = await decodeBitmapFast(blob);
          insertLruBitmap(idx, bmp, true);
          renderAtFloatIndex(renderedFloatIdxRef.current);
        } else if (Math.abs(idx - targetFloatIdxRef.current) <= 10) {
          pumpDecodes();
        }
      } catch {
        // Fallback keeps poster visible
      } finally {
        inFlightFetchRef.current.delete(idx);
      }
    },
    [insertLruBitmap, pumpDecodes, renderAtFloatIndex],
  );

  // Sync canvas dimensions cleanly with capped DPR for locked 60/120fps blitting
  useEffect(() => {
    const syncSize = () => {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const parent = canvas.parentElement;
      const rect = (parent ?? canvas).getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      const nextW = Math.max(320, Math.floor(rect.width * dpr));
      const nextH = Math.max(200, Math.floor(rect.height * dpr));
      if (canvas.width !== nextW || canvas.height !== nextH) {
        canvas.width = nextW;
        canvas.height = nextH;
        lastRenderKeyRef.current = "";
        renderAtFloatIndex(renderedFloatIdxRef.current);
      }
    };
    syncSize();
    const ro = new ResizeObserver(syncSize);
    if (canvasRef.current?.parentElement) {
      ro.observe(canvasRef.current.parentElement);
    }
    window.addEventListener("resize", syncSize);
    return () => {
      ro.disconnect();
      window.removeEventListener("resize", syncSize);
    };
  }, [renderAtFloatIndex]);

  // Continuous background streaming (anchors first, then nearest to scroll cursor + direction)
  useEffect(() => {
    let cancelled = false;

    const run = async () => {
      const anchorIndices: number[] = [];
      for (let i = 0; i < TOTAL_FRAMES; i += ANCHOR_STEP) anchorIndices.push(i);
      if (anchorIndices[anchorIndices.length - 1] !== TOTAL_FRAMES - 1) {
        anchorIndices.push(TOTAL_FRAMES - 1);
      }

      await Promise.all([
        fetchFrameBlob(0, true),
        fetchFrameBlob(1, false),
        fetchFrameBlob(2, false),
        fetchFrameBlob(TOTAL_FRAMES - 1, true),
      ]);
      await Promise.all(anchorIndices.map((idx) => fetchFrameBlob(idx, true)));

      const pending = Array.from({ length: TOTAL_FRAMES }, (_, i) => i).filter(
        (i) => !blobCacheRef.current.has(i),
      );

      const worker = async () => {
        while (!cancelled && pending.length > 0) {
          if (document.visibilityState === "hidden") {
            await new Promise((r) => setTimeout(r, 200));
            continue;
          }
          const cur = Math.round(targetFloatIdxRef.current);
          const dir = scrollDirRef.current;
          let bestPos = 0;
          let bestScore = Infinity;
          for (let j = 0; j < pending.length; j++) {
            const idx = pending[j];
            const ahead = (idx - cur) * dir >= 0 ? 0.5 : 1.0;
            const score = Math.abs(idx - cur) * ahead;
            if (score < bestScore) {
              bestScore = score;
              bestPos = j;
            }
          }
          const [nextIdx] = pending.splice(bestPos, 1);
          await fetchFrameBlob(nextIdx, false);
        }
      };

      await Promise.all([worker(), worker(), worker(), worker()]);
    };

    void run();

    return () => {
      cancelled = true;
      anchorBitmapsRef.current.forEach((bmp) => bmp.close());
      anchorBitmapsRef.current.clear();
      bitmapLruRef.current.forEach((bmp) => bmp.close());
      bitmapLruRef.current.clear();
      blobCacheRef.current.clear();
    };
  }, [fetchFrameBlob]);

  // Snappy 60/120fps ticker & directional scroll prefetch
  useEffect(() => {
    const tickFrame = () => {
      if (!visibleRef.current) return;
      const target = targetFloatIdxRef.current;
      const cur = renderedFloatIdxRef.current;
      const diff = target - cur;

      if (Math.abs(diff) < 0.012) {
        if (cur !== target) {
          renderedFloatIdxRef.current = target;
          renderAtFloatIndex(target);
        }
        return;
      }

      const dt = Math.min(0.05, gsap.ticker.deltaRatio(60) / 60);
      const speed = Math.abs(diff) > 15 ? 42 : 30;
      const ease = 1 - Math.exp(-speed * dt);
      const next = cur + diff * ease;
      renderedFloatIdxRef.current = next;
      renderAtFloatIndex(next);
    };

    const applyScrollProgress = (scrollP: number) => {
      const vp = mapScrollToVideoProgress(scrollP);
      videoProgressRef.current = vp;
      const floatIdx = Math.min(TOTAL_FRAMES - 1, Math.max(0, vp * (TOTAL_FRAMES - 1)));
      if (Math.abs(floatIdx - targetFloatIdxRef.current) > 0.01) {
        scrollDirRef.current = floatIdx >= targetFloatIdxRef.current ? 1 : -1;
      }
      targetFloatIdxRef.current = floatIdx;

      pumpDecodes();
      const tRound = Math.round(floatIdx);
      const dir = scrollDirRef.current;
      for (const offset of [0, dir, dir * 2, dir * 3]) {
        const probe = tRound + offset;
        if (probe >= 0 && probe < TOTAL_FRAMES && !blobCacheRef.current.has(probe)) {
          void fetchFrameBlob(probe, false);
        }
      }
    };

    gsap.ticker.add(tickFrame);
    applyScrollProgress(initialProgressRef.current);
    renderAtFloatIndex(targetFloatIdxRef.current);
    const unsub = subscribeProgress(applyScrollProgress);

    return () => {
      gsap.ticker.remove(tickFrame);
      unsub();
    };
  }, [initialProgressRef, subscribeProgress, renderAtFloatIndex, pumpDecodes, fetchFrameBlob]);

  return (
    <div className="relative h-full w-full overflow-hidden bg-[#080B12]">
      {!firstFrameReady && (
        <img
          src={posterSrc}
          alt=""
          aria-hidden="true"
          className="absolute inset-0 h-full w-full object-cover object-center"
        />
      )}
      <canvas
        ref={canvasRef}
        role="img"
        aria-label={posterAlt}
        className="block h-full w-full"
      />
    </div>
  );
}
