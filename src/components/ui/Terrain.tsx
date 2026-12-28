import { memo, useRef } from "react";
import { gsap, useGSAP } from "@/motion/register";
import "./terrain.css";

// Draw the contour lines on resize. Scroll and pointer motion only transform the layers.
function engrave(canvas: HTMLCanvasElement, layer: number) {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  const ratio = Math.min(devicePixelRatio, 2, 2400 / w);
  canvas.width = w * ratio;
  canvas.height = h * ratio;
  const ctx = canvas.getContext("2d");
  if (!ctx || !w || !h) return;
  ctx.scale(ratio, ratio);
  const { sin, exp } = Math;
  const count = Math.min(128, Math.ceil(h / 6));
  const ink = ["#819883","#375e4a","#102f26"][layer];
  const base = ["#edf1df","#dfe9ca","#bace98"][layer];
  const gradient = ctx.createLinearGradient(0, h * .55, 0, h);
  gradient.addColorStop(0, base);
  gradient.addColorStop(1, ink);
  for (let i = 0; i <= count; i++) {
    const t = i / count;
    ctx.beginPath();
    for (let x = 0; x <= w + 3; x += 3) {
      const u = x / w;
      const p = u + t * .13 * (layer === 1 ? -1 : 1);
      const hill = (center: number, spread: number) => exp(-(((p - center) / spread) ** 2));
      const crest = layer === 0 ? .47 * hill(.79,.14) + .22 * hill(.99,.09)
        : layer === 1 ? .42 * hill(.9,.18) + .18 * hill(.66,.095)
        : .25 * hill(.65,.16) + .23 * hill(1,.17) + .09 * hill(.08,.18);
      const ripple = sin(p*30+layer*3+t*4) + .39*sin(p*65+t*8) + .18*sin(p*138+layer+t*3);
      const y = .77 + layer*.057 + t*.42 - (crest + ripple*(.007+crest*.05))*(1-t);
      ctx.lineTo(x, y*h);
    }
    if (!i) {
      ctx.lineTo(w,h);
      ctx.lineTo(0,h);
      ctx.fillStyle = gradient;
      ctx.fill();
    } else {
      ctx.lineWidth = i%8 === 0 ? 1.4 : .75;
      ctx.strokeStyle = ink;
      ctx.stroke();
    }
  }
}

export const Terrain = memo(function Terrain() {
  const root = useRef<HTMLDivElement>(null);
  useGSAP(() => {
    const scene = root.current!;
    const host = scene.closest("section")!;
    const plates = Array.from(scene.querySelectorAll("canvas"));
    const resize = new ResizeObserver(() => plates.forEach(engrave));
    resize.observe(scene);
    const media = gsap.matchMedia();
    media.add("(prefers-reduced-motion: no-preference)", () => {
      const layers = Array.from(scene.children);
      gsap.from(plates, { yPercent: 15, duration: 1.35, stagger: .09, ease: "power4.out" });
      gsap.from(".terrain-sun", { scale: .65, opacity: 0, duration: 1.1, ease: "power3.out" });
      gsap.to(layers, { yPercent: i => i === 0 ? 42 : 15 - i*5, scale: i => 1 + i*.115,
          transformOrigin: "74% 60%", ease: "none",
          scrollTrigger: { trigger: host.parentElement!, start: "top top", end: "bottom top", scrub: .45 } });
      gsap.to(".terrain-flight", { xPercent: -105, yPercent: -46, ease: "none",
          scrollTrigger: { trigger: host.parentElement!, start: "top top", end: "bottom top", scrub: .7 } });
      const shifts = layers.map(el => gsap.quickTo(el, "x", { duration: .85, ease: "power3.out" }));
      function move(event: PointerEvent) {
        if (event.pointerType !== "mouse") return;
        const bounds = host.getBoundingClientRect();
        const x = event.type === "pointerleave" ? 0 : (event.clientX-bounds.left)/bounds.width-.5;
        shifts.forEach((shift,i) => shift(x*(i+1)*12));
      }
      host.addEventListener("pointermove", move);
      host.addEventListener("pointerleave", move);
      return () => {
        host.removeEventListener("pointermove", move);
        host.removeEventListener("pointerleave", move);
      };
    });
    return () => { resize.disconnect(); media.revert(); };
  }, { scope: root });
  return <div ref={root} className="terrain" aria-hidden="true">
    <div>
      <i className="terrain-sun" />
      <svg className="terrain-flight" viewBox="0 0 160 80" fill="#273b2c">
        {[ [8,48,.6], [50,31,1], [79,46,.7], [99,15,.55], [123,36,.45] ].map(([x,y,size]) =>
          <path key={x} transform={`translate(${x} ${y}) scale(${size}) rotate(-12)`}
            d="M0 0Q10 0 15 6Q20 1 31 2Q19 3 15 10Q10 3 0 0Z" />)}
      </svg>
    </div>
    {[0,1,2].map(i => <div key={i}><canvas /></div>)}
  </div>;
});
