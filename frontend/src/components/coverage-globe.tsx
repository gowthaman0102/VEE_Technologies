"use client";

import type { GlobeMethods } from "react-globe.gl";
import dynamic from "next/dynamic";
import { Component, type ReactNode, useCallback, useEffect, useState, useRef } from "react";
import * as THREE from 'three';

const Globe = dynamic(() => import("./coverage-globe-renderer"), { ssr: false });

export type CoverageMarker = {
  id: string;
  label: string;
  latitude: number;
  longitude: number;
  color: string;
  size: number;
  locationType: string;
  city?: string;
  country?: string;
  imageUrl?: string;
  imageAlt?: string;
  imageKind?: string;
  imageSource?: string;
  imageLicense?: string;
  isHQ?: boolean;
};

class GlobeBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    return this.state.failed
      ? <p className="p-6 text-center text-white">3D visualization unavailable.</p>
      : this.props.children;
  }
}

export function CoverageGlobe(props: GlobeProps) {
  return <GlobeBoundary><GlobeStage {...props} /></GlobeBoundary>;
}

type GlobeProps = {
  selected?: CoverageMarker | null;
  markers: CoverageMarker[];
  onMarkerClick?: (marker: CoverageMarker) => void;
};

function GlobeStage({
  selected,
  markers,
  onMarkerClick,
}: GlobeProps) {
  const globeRef = useRef<GlobeMethods | undefined>(undefined);
  const initialized = useRef<GlobeMethods | undefined>(undefined);
  const container = useRef<HTMLDivElement>(null);
  const card = useRef<HTMLButtonElement>(null);
  const line = useRef<SVGLineElement>(null);
  const [size, setSize] = useState({ width: 0, height: 0 });
  const [supported, setSupported] = useState<boolean | null>(null);
  const [ready, setReady] = useState(false);
  const [material] = useState(
    () =>
      new THREE.MeshPhongMaterial({
        color: 0xffffff,
        emissive: new THREE.Color(0x0b132b),
        emissiveIntensity: 0.35,
        specular: new THREE.Color(0x283858),
        shininess: 14,
        bumpScale: 0.04,
      })
  );
  useEffect(() => () => material.dispose(), [material]);
  const hq = selected ?? markers.find(marker => marker.isHQ);

  useEffect(() => {
    const frame = requestAnimationFrame(() => {
      const context = document.createElement("canvas").getContext("webgl2");
      setSupported(Boolean(context));
      context?.getExtension("WEBGL_lose_context")?.loseContext();
    });
    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect;
      setSize({ width, height });
    });
    observer.observe(container.current!);
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
    };
  }, []);

  useEffect(() => {
    const globe = globeRef.current;
    const root = container.current;
    if (!ready || !globe || !root) return;
    const canvas = globe.renderer().domElement;
    const onContextLost = () => {
      setSupported(false);
      setReady(false);
    };
    canvas.addEventListener("webglcontextlost", onContextLost);
    let visible = false;
    const update = () => {
      if (visible && !document.hidden) globe.resumeAnimation();
      else globe.pauseAnimation();
    };
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      update();
    });
    observer.observe(root);
    update();
    document.addEventListener("visibilitychange", update);
    return () => {
      observer.disconnect();
      document.removeEventListener("visibilitychange", update);
      canvas.removeEventListener("webglcontextlost", onContextLost);
    };
  }, [ready]);

  useEffect(() => {
    const globe = globeRef.current;
    const button = card.current;
    const connector = line.current;
    if (!ready || !globe || !hq || !button || !connector) return;
    const point = new THREE.Vector3().copy(globe.getCoords(hq.latitude, hq.longitude, 0));
    const projected = new THREE.Vector3();
    const direction = new THREE.Vector3();
    const root = container.current!;
    const dot = connector.nextElementSibling;
    const draw = () => {
      const camera = globe.camera();
      camera.updateMatrixWorld();
      projected.copy(point).project(camera);
      const canvas = globe.renderer().domElement.getBoundingClientRect();
      const bounds = root.getBoundingClientRect();
      const x = canvas.left - bounds.left + (projected.x + 1) * canvas.width / 2;
      const y = canvas.top - bounds.top + (1 - projected.y) * canvas.height / 2;
      const visible = point.dot(direction.subVectors(camera.position, point)) > point.length() * 0.01 && Math.abs(projected.z) <= 1
        && x >= 0 && x <= size.width && y >= 0 && y <= size.height;
      button.style.visibility = connector.style.visibility = visible ? "visible" : "hidden";
      connector.setAttribute("x1", String(button.offsetLeft + button.offsetWidth / 2));
      connector.setAttribute("y1", String(button.offsetTop + button.offsetHeight));
      if (dot instanceof SVGCircleElement) {
        dot.style.visibility = visible ? "visible" : "hidden";
        dot.setAttribute("cx", String(x));
        dot.setAttribute("cy", String(y));
      }
      connector.setAttribute("x2", String(x));
      connector.setAttribute("y2", String(y));
    };
    const controls = globe.controls();
    controls.addEventListener("change", draw);
    const observer = new ResizeObserver(draw);
    observer.observe(button);
    const frame = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      controls.removeEventListener("change", draw);
    };
  }, [ready, hq, size]);

  useEffect(() => {
    const globe = globeRef.current;
    if (!ready || !globe || !selected) return;
    globe.pointOfView({ lat: selected.latitude, lng: selected.longitude }, 450);
  }, [ready, selected]);

  const onReady = useCallback(() => {
    const globe = globeRef.current;
    if (!globe || initialized.current === globe) return;
    const controls = globe.controls();
    controls.autoRotate = false;
    controls.minDistance = globe.getGlobeRadius() * 1.6;
    controls.maxDistance = globe.getGlobeRadius() * 5;
    const target = hq ?? markers[0];
    globe.pointOfView({ lat: target?.latitude ?? 15, lng: target?.longitude ?? 0, altitude: Math.max(2.3, 2.3 * size.height / size.width) }, 0);
    const sun = new THREE.DirectionalLight(0xfff7e9, 2.2);
    sun.position.copy(globe.camera().position).applyAxisAngle(new THREE.Vector3(0, 1, 0), -0.65);
    globe.lights([
      new THREE.AmbientLight(0x8fa8ff, 0.35),
      new THREE.HemisphereLight(0xe1edff, 0x1e2948, 1.25),
      sun,
    ]);
    initialized.current = globe;
    setReady(true);
  }, [hq, markers, size]);

  return (
    <div ref={container} className="globe-root relative h-full w-full max-w-[760px] overflow-hidden">
      {supported === false && <p className="p-6 text-center text-white">3D visualization unavailable. WebGL 2 is required.</p>}
      {supported && size.width > 0 && <Globe
        instanceRef={globeRef}
        width={size.width}
        height={size.height}
        onMounted={onReady}
        animateIn={false}
        globeMaterial={material}
        globeImageUrl="/earth-blue-marble.jpg"
        bumpImageUrl="/earth-topology.png"
        backgroundColor="rgba(0,0,0,0)"
        pointsData={markers}
        pointLat="latitude"
        pointLng="longitude"
        pointColor="color"
        pointRadius="size"
        pointAltitude={0}
        pointsTransitionDuration={0}
        onPointClick={(d: object) => onMarkerClick?.(d as CoverageMarker)}
        atmosphereColor="#94c3f5"
        atmosphereAltitude={0.085}
      />}
      {ready && hq && <>
        <svg className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden="true">
          <line key={`location-tether:${hq.id}`} className={selected ? "location-tether" : undefined} pathLength="1" ref={line} style={{ visibility: "hidden" }} stroke="#b4d2ed" strokeWidth="1" />
          {selected && <circle key={`location-ripple:${selected.id}`} className="location-ripple" r="7" fill="none" stroke="#fff2b3" style={{ visibility: "hidden" }} />}
        </svg>
        <button ref={card} type="button" onClick={() => onMarkerClick?.(hq)}
          style={{ visibility: "hidden" }}
          className="absolute left-3 top-3 max-w-[calc(100%_-_1.5rem)] flex flex-col rounded-xl border border-slate-400/70 bg-slate-950/90 px-4 py-2 text-left text-white">
          <strong className="text-sm">{hq.label}{hq.isHQ ? " (HQ)" : ""}</strong>
          <span className="text-xs">{[hq.city, hq.country].filter(Boolean).join(", ")}</span>
          <span className="text-xs text-slate-300">Click for details</span>
        </button>
      </>}
    </div>
  );
}
