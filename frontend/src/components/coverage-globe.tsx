"use client";

import type { GlobeMethods } from "react-globe.gl";
import dynamic from "next/dynamic";
import { Building2, Globe2, MapPin } from "lucide-react";
import { Component, type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";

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

type NetworkArc = {
  startLat: number;
  startLng: number;
  endLat: number;
  endLng: number;
};

class GlobeBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <div className="flex h-full items-center justify-center p-6 text-center text-sm text-violet-200">
        3D globe visualization unavailable in this browser.
      </div>
    ) : (
      this.props.children
    );
  }
}

export function CoverageGlobe(props: GlobeProps) {
  return (
    <GlobeBoundary>
      <GlobeStage {...props} />
    </GlobeBoundary>
  );
}

type GlobeProps = {
  selected?: CoverageMarker | null;
  markers: CoverageMarker[];
  onMarkerClick?: (marker: CoverageMarker) => void;
};

function GlobeFallbackMap({
  markers,
  activeId,
  onMarkerClick,
}: {
  markers: CoverageMarker[];
  activeId?: string;
  onMarkerClick?: (marker: CoverageMarker) => void;
}) {
  return (
    <div className="relative flex h-full w-full flex-col items-center justify-center px-6 py-8 text-center">
      <div className="relative flex h-44 w-44 items-center justify-center rounded-full border border-violet-300/35 bg-[radial-gradient(circle_at_35%_30%,rgba(155,123,255,0.45),rgba(38,26,94,0.85)_65%,rgba(14,10,44,0.95))] shadow-[0_0_60px_rgba(123,92,255,0.35)]">
        <div className="absolute inset-4 rounded-full border border-dashed border-violet-200/30 animate-[spin_28s_linear_infinite]" />
        <Globe2 className="h-14 w-14 text-violet-200/85" aria-hidden="true" />
      </div>
      <p className="mt-4 text-xs font-semibold uppercase tracking-[0.16em] text-violet-200/80">
        Global Operations Network · {markers.length} {markers.length === 1 ? "Location" : "Locations"}
      </p>
      {markers.length > 0 && (
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          {markers.map((marker) => {
            const active = marker.id === activeId;
            return (
              <button
                key={marker.id}
                type="button"
                onClick={() => onMarkerClick?.(marker)}
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? "border-amber-200/70 bg-violet-600/80 text-white"
                    : "border-violet-300/30 bg-[#15103d]/80 text-violet-100 hover:border-violet-200/60"
                }`}
              >
                <MapPin className="h-3 w-3 text-amber-200" aria-hidden="true" />
                <span>{marker.city || marker.label}</span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

function GlobeStage({ selected, markers, onMarkerClick }: GlobeProps) {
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
        color: new THREE.Color("#8b72ff"),
        emissive: new THREE.Color("#1c134c"),
        emissiveIntensity: 0.72,
        specular: new THREE.Color("#dfd4ff"),
        shininess: 22,
        bumpScale: 0.065,
      }),
  );
  useEffect(() => () => material.dispose(), [material]);

  const hqMarker = markers.find((marker) => marker.isHQ) ?? markers[0];
  const activeMarker = selected ?? hqMarker;

  // Orbital arcs connecting every branch/office back to HQ
  const arcsData = useMemo<NetworkArc[]>(() => {
    if (!hqMarker || markers.length < 2) return [];
    return markers
      .filter((marker) => marker.id !== hqMarker.id)
      .map((marker) => ({
        startLat: hqMarker.latitude,
        startLng: hqMarker.longitude,
        endLat: marker.latitude,
        endLng: marker.longitude,
      }));
  }, [hqMarker, markers]);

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
    if (container.current) {
      observer.observe(container.current);
    }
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

    let visible = true;
    const update = () => {
      const controls = globe.controls();
      if (visible && !document.hidden) {
        controls.autoRotate = true;
        controls.autoRotateSpeed = 0.65;
        globe.resumeAnimation();
      } else {
        globe.pauseAnimation();
      }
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
    if (!ready || !globe || !activeMarker || !button || !connector) return;

    const point = new THREE.Vector3().copy(
      globe.getCoords(
        activeMarker.latitude,
        activeMarker.longitude,
        activeMarker.isHQ ? 0.04 : 0.015,
      ),
    );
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
      const x = canvas.left - bounds.left + ((projected.x + 1) * canvas.width) / 2;
      const y = canvas.top - bounds.top + ((1 - projected.y) * canvas.height) / 2;
      const visible =
        point.dot(direction.subVectors(camera.position, point)) > point.length() * 0.05 &&
        Math.abs(projected.z) <= 1 &&
        x >= 0 &&
        x <= size.width &&
        y >= 0 &&
        y <= size.height;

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
  }, [ready, activeMarker, size]);

  useEffect(() => {
    const globe = globeRef.current;
    if (!ready || !globe || !selected) return;
    globe.pointOfView({ lat: selected.latitude, lng: selected.longitude }, 650);
  }, [ready, selected]);

  const onReady = useCallback(() => {
    const globe = globeRef.current;
    if (!globe || initialized.current === globe) return;
    const controls = globe.controls();
    controls.autoRotate = true;
    controls.autoRotateSpeed = 0.65;
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.minDistance = globe.getGlobeRadius() * 1.55;
    controls.maxDistance = globe.getGlobeRadius() * 4.5;

    const target = activeMarker ?? markers[0];
    const safeWidth = Math.max(size.width, 360);
    globe.pointOfView(
      {
        lat: target?.latitude ?? 22,
        lng: target?.longitude ?? -35,
        altitude: Math.max(2.15, (2.15 * size.height) / safeWidth),
      },
      0,
    );

    const keyLight = new THREE.DirectionalLight(0xf6f0ff, 2.3);
    keyLight.position.copy(globe.camera().position).applyAxisAngle(new THREE.Vector3(0, 1, 0), -0.6);
    const rimLight = new THREE.DirectionalLight(0x9b7bff, 1.35);
    rimLight.position.copy(globe.camera().position).applyAxisAngle(new THREE.Vector3(0, 1, 0), 2.1);

    globe.lights([
      new THREE.AmbientLight(0xb8a6ff, 0.55),
      new THREE.HemisphereLight(0xf1ebff, 0x261a5e, 1.45),
      keyLight,
      rimLight,
    ]);
    initialized.current = globe;
    setReady(true);
  }, [activeMarker, markers, size]);

  return (
    <div ref={container} className="globe-root relative h-full w-full max-w-[920px] overflow-hidden">
      {supported === false && (
        <GlobeFallbackMap
          markers={markers}
          activeId={activeMarker?.id}
          onMarkerClick={onMarkerClick}
        />
      )}

      {supported && size.width > 0 && (
        <Globe
          instanceRef={globeRef}
          width={size.width}
          height={size.height}
          onMounted={onReady}
          animateIn={false}
          globeMaterial={material}
          globeImageUrl="/earth-topology.png"
          bumpImageUrl="/earth-topology.png"
          backgroundColor="rgba(0,0,0,0)"
          pointsData={markers}
          pointLat="latitude"
          pointLng="longitude"
          pointColor="color"
          pointRadius={(d: object) => ((d as CoverageMarker).isHQ ? 1.05 : 0.55)}
          pointAltitude={(d: object) => ((d as CoverageMarker).isHQ ? 0.04 : 0.015)}
          pointsTransitionDuration={0}
          onPointClick={(d: object) => onMarkerClick?.(d as CoverageMarker)}
          arcsData={arcsData}
          arcStartLat="startLat"
          arcStartLng="startLng"
          arcEndLat="endLat"
          arcEndLng="endLng"
          arcColor={() => ["#ffe6a3", "#c7b8ff"]}
          arcDashLength={0.45}
          arcDashGap={0.25}
          arcDashAnimateTime={2400}
          arcStroke={0.55}
          arcAltitudeAutoScale={0.35}
          ringsData={markers}
          ringLat="latitude"
          ringLng="longitude"
          ringColor={(d: object) =>
            (d as CoverageMarker).isHQ
              ? (t: number) => `rgba(255, 230, 163, ${1 - t})`
              : (t: number) => `rgba(199, 184, 255, ${0.85 * (1 - t)})`
          }
          ringMaxRadius={(d: object) => ((d as CoverageMarker).isHQ ? 4.2 : 2.6)}
          ringPropagationSpeed={1.6}
          ringRepeatPeriod={1800}
          atmosphereColor="#9b7bff"
          atmosphereAltitude={0.14}
        />
      )}

      {ready && activeMarker && (
        <>
          <svg className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden="true">
            <line
              key={`location-tether:${activeMarker.id}`}
              className={selected ? "location-tether" : undefined}
              pathLength="1"
              ref={line}
              style={{ visibility: "hidden" }}
              stroke="#c7b8ff"
              strokeOpacity="0.85"
              strokeWidth="1.25"
              strokeDasharray="3 3"
            />
            <circle
              key={`location-ripple:${activeMarker.id}`}
              className={selected ? "location-ripple" : undefined}
              r="7"
              fill="none"
              stroke="#ffe6a3"
              strokeWidth="1.5"
              style={{ visibility: "hidden" }}
            />
          </svg>

          <button
            ref={card}
            type="button"
            onClick={() => onMarkerClick?.(activeMarker)}
            style={{ visibility: "hidden" }}
            className="absolute left-3 top-3 max-w-[calc(100%_-_1.5rem)] flex items-start gap-2.5 rounded-xl border border-violet-300/35 bg-[#120d38]/85 px-3.5 py-2.5 text-left text-white backdrop-blur-md shadow-[0_10px_28px_rgba(12,8,38,0.65)] transition-colors hover:border-violet-200/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-violet-300"
          >
            <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-violet-500/25 text-amber-200">
              <Building2 className="h-3.5 w-3.5" aria-hidden="true" />
            </span>
            <span className="flex flex-col min-w-0">
              <strong className="truncate text-xs font-bold text-white">
                {activeMarker.label}
                {activeMarker.isHQ ? " (HQ)" : ""}
              </strong>
              <span className="truncate text-[11px] text-violet-200">
                {[activeMarker.city, activeMarker.country].filter(Boolean).join(", ")}
              </span>
              <span className="mt-0.5 text-[10px] font-medium text-violet-300/80">
                Click for location details
              </span>
            </span>
          </button>
        </>
      )}

      {/* Interactive Location Strip for continuous rotation */}
      {markers.length > 0 && (
        <div className="pointer-events-none absolute inset-x-0 bottom-3 z-10 flex justify-center px-3">
          <div className="pointer-events-auto flex max-w-full items-center gap-1.5 overflow-x-auto rounded-full border border-violet-300/25 bg-[#120d38]/80 px-2 py-1.5 backdrop-blur-md shadow-[0_8px_24px_rgba(8,6,28,0.55)]">
            {markers.map((marker) => {
              const isSelected = activeMarker?.id === marker.id;
              return (
                <button
                  key={marker.id}
                  type="button"
                  onClick={() => onMarkerClick?.(marker)}
                  className={`inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1 text-[11px] font-semibold transition-colors ${
                    isSelected
                      ? "bg-violet-500/85 text-white shadow-xs"
                      : "text-violet-200 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  <span
                    className={`h-1.5 w-1.5 rounded-full ${
                      marker.isHQ ? "bg-amber-300" : "bg-violet-300"
                    }`}
                    aria-hidden="true"
                  />
                  <span>{marker.isHQ ? `${marker.city || marker.label} (HQ)` : marker.city || marker.label}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
