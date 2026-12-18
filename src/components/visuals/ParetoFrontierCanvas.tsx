import { useEffect, useMemo, useRef, useState } from "react";
import {
  ILLUSTRATIVE_PARETO_POINTS,
  type ParetoPoint,
  type PrecisionFilter,
  type WorkloadRegime,
} from "@/data/landingData";
import { gsap } from "@/motion/register";

interface ParetoFrontierCanvasProps {
  regime: WorkloadRegime;
  precisionFilter: PrecisionFilter;
  selectedId: string;
  onSelectPoint: (id: string) => void;
}

interface AnimatedDotState {
  x: number;
  y: number;
  alpha: number;
  radius: number;
}

export function ParetoFrontierCanvas({
  regime,
  precisionFilter,
  selectedId,
  onSelectPoint,
}: ParetoFrontierCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const wrapRef = useRef<HTMLDivElement>(null);
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  const stateRef = useRef<Record<string, AnimatedDotState>>({});
  const propsRef = useRef({ regime, precisionFilter, selectedId, hoveredId });
  propsRef.current = { regime, precisionFilter, selectedId, hoveredId };

  const visiblePoints = useMemo(() => {
    return ILLUSTRATIVE_PARETO_POINTS.filter(
      (pt) => precisionFilter === "all" || pt.precision === precisionFilter,
    );
  }, [precisionFilter]);

  const drawChartRef = useRef<() => void>(() => {});

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const getDomain = (r: WorkloadRegime) =>
      r === "short-chat"
        ? { minX: 10, maxX: 56, minY: 300, maxY: 1600 }
        : { minX: 20, maxX: 80, minY: 150, maxY: 850 };

    const getPlotBox = (w: number, h: number) => ({
      left: w < 520 ? 52 : 70,
      right: w - 26,
      top: 28,
      bottom: h - 46,
    });

    const toPixel = (pt: ParetoPoint, r: WorkloadRegime, w: number, h: number) => {
      const box = getPlotBox(w, h);
      const d = getDomain(r);
      const coord = pt.coords[r];
      const nx = (coord.tpotMs - d.minX) / (d.maxX - d.minX);
      const ny = (coord.throughputPerGpu - d.minY) / (d.maxY - d.minY);
      return {
        px: box.left + nx * (box.right - box.left),
        py: box.bottom - ny * (box.bottom - box.top),
      };
    };

    const drawChart = () => {
      const parent = canvas.parentElement;
      if (!parent) return;
      const rect = parent.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.max(rect.width, 300);
      const h = w < 520 ? 300 : 380;

      if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {
        canvas.width = Math.floor(w * dpr);
        canvas.height = Math.floor(h * dpr);
        canvas.style.width = `${w}px`;
        canvas.style.height = `${h}px`;
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      const { regime: curRegime, precisionFilter: curFilter, selectedId: curSel, hoveredId: curHover } =
        propsRef.current;
      const box = getPlotBox(w, h);
      const domain = getDomain(curRegime);

      // Grid lines + ticks
      ctx.font = '11px "JetBrains Mono", monospace';
      ctx.lineWidth = 1;

      for (let i = 0; i <= 4; i++) {
        const y = box.top + (i / 4) * (box.bottom - box.top);
        const val = Math.round(domain.maxY - (i / 4) * (domain.maxY - domain.minY));
        ctx.strokeStyle = "rgba(14, 20, 27, 0.08)";
        ctx.beginPath();
        ctx.moveTo(box.left, y);
        ctx.lineTo(box.right, y);
        ctx.stroke();

        ctx.fillStyle = "#545454";
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";
        ctx.fillText(String(val), box.left - 10, y);
      }

      for (let i = 0; i <= 4; i++) {
        const x = box.left + (i / 4) * (box.right - box.left);
        const val = Math.round(domain.minX + (i / 4) * (domain.maxX - domain.minX));
        ctx.strokeStyle = "rgba(14, 20, 27, 0.06)";
        ctx.beginPath();
        ctx.moveTo(x, box.top);
        ctx.lineTo(x, box.bottom);
        ctx.stroke();

        ctx.fillStyle = "#545454";
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.fillText(`${val} ms`, x, box.bottom + 10);
      }

      // Axes frame
      ctx.strokeStyle = "rgba(14, 20, 27, 0.25)";
      ctx.beginPath();
      ctx.moveTo(box.left, box.top);
      ctx.lineTo(box.left, box.bottom);
      ctx.lineTo(box.right, box.bottom);
      ctx.stroke();

      // Axis labels
      ctx.fillStyle = "#545454";
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText("THROUGHPUT (TOK/S PER GPU ↑)", box.left + 8, box.top);
      ctx.textAlign = "right";
      ctx.textBaseline = "bottom";
      ctx.fillText("DECODE TPOT (MS/TOK ← FASTER)", box.right, box.bottom - 8);

      // Draw compatible Pareto Frontier curve using current animated positions
      const frontierCoords = ILLUSTRATIVE_PARETO_POINTS.filter(
        (pt) =>
          pt.compatible &&
          pt.coords[curRegime].onFrontier &&
          (curFilter === "all" || pt.precision === curFilter),
      )
        .map((pt) => {
          const st = stateRef.current[pt.id];
          if (st) return { x: st.x, y: st.y, tpot: pt.coords[curRegime].tpotMs };
          const p = toPixel(pt, curRegime, w, h);
          return { x: p.px, y: p.py, tpot: pt.coords[curRegime].tpotMs };
        })
        .sort((a, b) => a.tpot - b.tpot);

      if (frontierCoords.length >= 2) {
        ctx.save();
        ctx.strokeStyle = "#606060";
        ctx.lineWidth = 2;
        ctx.setLineDash([]);
        ctx.beginPath();
        ctx.moveTo(frontierCoords[0].x, frontierCoords[0].y);
        for (let i = 1; i < frontierCoords.length; i++) {
          ctx.lineTo(frontierCoords[i].x, frontierCoords[i].y);
        }
        ctx.stroke();
        ctx.restore();
      }

      // Draw Crosshair for active/hovered point
      const focusId = curHover ?? curSel;
      const focusState = stateRef.current[focusId];
      if (focusState && focusState.alpha > 0.2) {
        ctx.save();
        ctx.strokeStyle = "rgba(125, 104, 71, 0.35)";
        ctx.lineWidth = 1;
        ctx.setLineDash([4, 4]);
        ctx.beginPath();
        ctx.moveTo(focusState.x, box.top);
        ctx.lineTo(focusState.x, box.bottom);
        ctx.moveTo(box.left, focusState.y);
        ctx.lineTo(box.right, focusState.y);
        ctx.stroke();
        ctx.restore();
      }

      // Draw points
      for (const pt of ILLUSTRATIVE_PARETO_POINTS) {
        const st = stateRef.current[pt.id];
        if (!st || st.alpha <= 0.02) continue;

        const isFocus = pt.id === curSel || pt.id === curHover;
        ctx.save();
        ctx.globalAlpha = st.alpha;

        if (!pt.compatible) {
          // Excluded regime: dashed amber outer ring
          ctx.strokeStyle = "#C26A0A";
          ctx.lineWidth = 1.6;
          ctx.setLineDash([3, 3]);
          ctx.beginPath();
          ctx.arc(st.x, st.y, st.radius + 5, 0, Math.PI * 2);
          ctx.stroke();
          ctx.setLineDash([]);
          ctx.fillStyle = "rgba(194, 106, 10, 0.28)";
        } else if (pt.coords[curRegime].onFrontier) {
          ctx.fillStyle = isFocus ? "#606060" : "#0E8A61";
        } else {
          ctx.fillStyle = "#727272";
        }

        ctx.beginPath();
        ctx.arc(st.x, st.y, isFocus ? st.radius + 2 : st.radius, 0, Math.PI * 2);
        ctx.fill();

        if (isFocus) {
          ctx.strokeStyle = "#131313";
          ctx.lineWidth = 1.75;
          ctx.beginPath();
          ctx.arc(st.x, st.y, st.radius + 6, 0, Math.PI * 2);
          ctx.stroke();
        }

        ctx.fillStyle = pt.compatible ? "#131313" : "#C26A0A";
        ctx.font = isFocus
          ? '600 11px "JetBrains Mono", monospace'
          : '11px "JetBrains Mono", monospace';
        const placeBelow = pt.compatible && !pt.coords[curRegime].onFrontier;
        ctx.textAlign = st.x > w * 0.68 || placeBelow ? "right" : "left";
        ctx.textBaseline = placeBelow ? "top" : "bottom";
        const labelOffset = st.x > w * 0.68 || placeBelow ? -10 : 10;
        const labelY = placeBelow ? st.y + 8 : st.y - 7;
        ctx.fillText(pt.id.toUpperCase(), st.x + labelOffset, labelY);

        ctx.restore();
      }
    };

    drawChartRef.current = drawChart;

    // Initialize positions on mount
    const parent = canvas.parentElement;
    if (parent) {
      const rect = parent.getBoundingClientRect();
      const w = Math.max(rect.width, 300);
      const h = w < 520 ? 300 : 380;
      for (const pt of ILLUSTRATIVE_PARETO_POINTS) {
        const target = toPixel(pt, propsRef.current.regime, w, h);
        const matched =
          propsRef.current.precisionFilter === "all" ||
          pt.precision === propsRef.current.precisionFilter;
        stateRef.current[pt.id] = {
          x: target.px,
          y: target.py,
          alpha: matched ? (pt.compatible ? 1 : 0.72) : 0.14,
          radius: pt.coords[propsRef.current.regime].onFrontier ? 6.5 : 5,
        };
      }
      drawChart();
    }

    const onResize = () => {
      const p = canvas.parentElement;
      if (!p) return;
      const r = p.getBoundingClientRect();
      const w = Math.max(r.width, 300);
      const h = w < 520 ? 300 : 380;
      for (const pt of ILLUSTRATIVE_PARETO_POINTS) {
        const target = toPixel(pt, propsRef.current.regime, w, h);
        if (stateRef.current[pt.id]) {
          stateRef.current[pt.id].x = target.px;
          stateRef.current[pt.id].y = target.py;
        }
      }
      drawChart();
    };

    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  // Tween points smoothly whenever regime, filter, selection, or hover changes
  useEffect(() => {
    const canvas = canvasRef.current;
    const parent = canvas?.parentElement;
    if (!canvas || !parent) return;

    const rect = parent.getBoundingClientRect();
    const w = Math.max(rect.width, 300);
    const h = w < 520 ? 300 : 380;
    const box = {
      left: w < 520 ? 52 : 70,
      right: w - 26,
      top: 28,
      bottom: h - 46,
    };
    const d =
      regime === "short-chat"
        ? { minX: 10, maxX: 56, minY: 300, maxY: 1600 }
        : { minX: 20, maxX: 80, minY: 150, maxY: 850 };

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const tweens: gsap.core.Tween[] = [];

    for (const pt of ILLUSTRATIVE_PARETO_POINTS) {
      const st = stateRef.current[pt.id];
      if (!st) continue;
      const coord = pt.coords[regime];
      const tx = box.left + ((coord.tpotMs - d.minX) / (d.maxX - d.minX)) * (box.right - box.left);
      const ty =
        box.bottom -
        ((coord.throughputPerGpu - d.minY) / (d.maxY - d.minY)) * (box.bottom - box.top);
      const matched = precisionFilter === "all" || pt.precision === precisionFilter;
      const tAlpha = matched ? (pt.compatible ? 1 : 0.72) : 0.14;
      const tRadius = coord.onFrontier ? 6.5 : 5;

      if (reduced) {
        st.x = tx;
        st.y = ty;
        st.alpha = tAlpha;
        st.radius = tRadius;
      } else {
        tweens.push(
          gsap.to(st, {
            x: tx,
            y: ty,
            alpha: tAlpha,
            radius: tRadius,
            duration: 0.55,
            ease: "power3.out",
            onUpdate: () => drawChartRef.current(),
          }),
        );
      }
    }

    drawChartRef.current();
    return () => {
      tweens.forEach((tw) => tw.kill());
    };
  }, [regime, precisionFilter, selectedId, hoveredId]);

  const handlePointer = (clientX: number, clientY: number, isClick: boolean) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const x = clientX - rect.left;
    const y = clientY - rect.top;

    let closestId: string | null = null;
    let bestDist = 28;

    for (const pt of visiblePoints) {
      const st = stateRef.current[pt.id];
      if (!st) continue;
      const dist = Math.hypot(st.x - x, st.y - y);
      if (dist < bestDist) {
        bestDist = dist;
        closestId = pt.id;
      }
    }

    if (isClick && closestId) {
      onSelectPoint(closestId);
    } else if (!isClick) {
      setHoveredId(closestId);
    }
  };

  return (
    <div ref={wrapRef} className="relative w-full">
      <canvas
        ref={canvasRef}
        onPointerMove={(e) => handlePointer(e.clientX, e.clientY, false)}
        onPointerLeave={() => setHoveredId(null)}
        onClick={(e) => handlePointer(e.clientX, e.clientY, true)}
        className="block w-full cursor-crosshair touch-manipulation"
        aria-label={`Illustrative Pareto frontier plot for ${regime} workload regime`}
      />
    </div>
  );
}
