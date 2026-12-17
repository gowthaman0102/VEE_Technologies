"use client";

import type { GlobeMethods } from "react-globe.gl";
import dynamic from "next/dynamic";
import { Building2, Globe2, MapPin } from "lucide-react";
import { Component, type ReactNode, useCallback, useEffect, useRef, useState } from "react";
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

const GLOBE_ROTATE_SPEED = 1.35;

function getFixedAltitude(width: number, height: number) {
  const safeWidth = Math.max(width, 320);
  const safeHeight = Math.max(height, 320);
  return Math.max(2.15, (2.15 * safeHeight) / safeWidth);
}

function getMarkerAltitude(marker: CoverageMarker) {
  return marker.isHQ ? 0.022 : 0.014;
}

function lockFixedCameraSize(globe: GlobeMethods, width: number, height: number) {
  const altitude = getFixedAltitude(width, height);
  const distance = globe.getGlobeRadius() * (1 + altitude);
  const controls = globe.controls();
  controls.enableZoom = false;
  controls.zoomToCursor = false;
  controls.enablePan = false;
  controls.minDistance = distance;
  controls.maxDistance = distance;
  return altitude;
}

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
        color: new THREE.Color(0xffffff),
        emissive: new THREE.Color(0x0a1428),
        emissiveIntensity: 0.3,
        specular: new THREE.Color(0x284066),
        shininess: 10,
        bumpScale: 0.045,
      }),
  );
  useEffect(() => () => material.dispose(), [material]);

  const hqMarker = markers.find((marker) => marker.isHQ) ?? markers[0];
  const activeMarker = selected ?? hqMarker;

  const sizeRef = useRef(size);
  const targetRef = useRef(activeMarker ?? markers[0]);
  const onMarkerClickRef = useRef(onMarkerClick);
  const selectedRef = useRef(selected);
  const hoveredRef = useRef(false);
  const syncAnimationRef = useRef<() => void>(() => {});

  useEffect(() => {
    sizeRef.current = size;
    targetRef.current = activeMarker ?? markers[0];
    onMarkerClickRef.current = onMarkerClick;
    selectedRef.current = selected;
  }, [size, activeMarker, markers, onMarkerClick, selected]);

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
    const reducedMotionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onContextLost = () => {
      setSupported(false);
      setReady(false);
    };
    canvas.addEventListener("webglcontextlost", onContextLost);

    let visible = true;
    const update = () => {
      const controls = globe.controls();
      if (visible && !document.hidden) {
        controls.autoRotate =
          !reducedMotionQuery.matches && !hoveredRef.current && !selectedRef.current;
        controls.autoRotateSpeed = GLOBE_ROTATE_SPEED;
        globe.resumeAnimation();
      } else {
        globe.pauseAnimation();
      }
    };
    syncAnimationRef.current = update;
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      update();
    });
    observer.observe(root);
    update();
    document.addEventListener("visibilitychange", update);
    reducedMotionQuery.addEventListener("change", update);
    return () => {
      syncAnimationRef.current = () => {};
      observer.disconnect();
      document.removeEventListener("visibilitychange", update);
      reducedMotionQuery.removeEventListener("change", update);
      canvas.removeEventListener("webglcontextlost", onContextLost);
    };
  }, [ready]);

  useEffect(() => {
    hoveredRef.current = false;
    syncAnimationRef.current();
  }, [selected]);

  useEffect(() => {
    const globe = globeRef.current;
    if (!ready || !globe || size.width <= 0 || size.height <= 0) return;
    const altitude = lockFixedCameraSize(globe, size.width, size.height);
    globe.pointOfView({ altitude }, 0);
  }, [ready, size.width, size.height]);

  useEffect(() => {
    const globe = globeRef.current;
    const button = card.current;
    const connector = line.current;
    if (!ready || !globe || !activeMarker || !button || !connector) return;

    const point = new THREE.Vector3().copy(
      globe.getCoords(
        activeMarker.latitude,
        activeMarker.longitude,
        getMarkerAltitude(activeMarker),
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
  }, [ready, activeMarker, selected, size]);

  useEffect(() => {
    const globe = globeRef.current;
    if (!ready || !globe || !selected) return;
    globe.pointOfView({ lat: selected.latitude, lng: selected.longitude }, 650);
  }, [ready, selected]);

  const onReady = useCallback(() => {
    const globe = globeRef.current;
    if (!globe || initialized.current === globe) return;
    const controls = globe.controls();
    controls.autoRotate = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    controls.autoRotateSpeed = GLOBE_ROTATE_SPEED;
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    globe.renderer().domElement.style.touchAction = "pan-y";

    const currentSize = sizeRef.current;
    const altitude = lockFixedCameraSize(globe, currentSize.width, currentSize.height);
    const target = targetRef.current;
    globe.pointOfView(
      {
        lat: target?.latitude ?? 22,
        lng: target?.longitude ?? -35,
        altitude,
      },
      0,
    );

    const sun = new THREE.DirectionalLight(0xfff7ea, 2.05);
    sun.position
      .copy(globe.camera().position)
      .applyAxisAngle(new THREE.Vector3(0, 1, 0), -0.65);
    sun.position.y += globe.getGlobeRadius() * 0.85;

    const fillLight = new THREE.DirectionalLight(0x8db6ff, 0.72);
    fillLight.position
      .copy(globe.camera().position)
      .applyAxisAngle(new THREE.Vector3(0, 1, 0), 2.35);

    globe.lights([
      new THREE.AmbientLight(0x9fb8eb, 0.48),
      new THREE.HemisphereLight(0xdcebff, 0x2e4166, 1.1),
      sun,
      fillLight,
    ]);
    initialized.current = globe;
    setReady(true);
  }, []);

  const createHtmlMarker = useCallback((d: object) => {
    const marker = d as CoverageMarker;
    const el = document.createElement("div");
    const place = [marker.city, marker.country].filter(Boolean).join(", ");
    el.title = `${marker.label}${marker.isHQ ? " (HQ)" : ""}${place ? ` — ${place}` : ""}`;
    el.style.width = "24px";
    el.style.height = "24px";
    el.style.borderRadius = "9999px";
    el.style.cursor = "pointer";
    el.style.pointerEvents = "auto";
    el.style.display = "flex";
    el.style.alignItems = "center";
    el.style.justifyContent = "center";
    el.style.transition = "box-shadow 150ms ease, background-color 150ms ease";

    const hoverColor = marker.isHQ ? "rgba(255, 209, 102, 0.28)" : "rgba(125, 211, 252, 0.25)";
    const hoverRing = marker.isHQ ? "0 0 0 2px rgba(255, 209, 102, 0.75)" : "0 0 0 2px rgba(125, 211, 252, 0.75)";
    el.addEventListener("mouseenter", () => {
      el.style.backgroundColor = hoverColor;
      el.style.boxShadow = hoverRing;
      hoveredRef.current = true;
      syncAnimationRef.current();
    });
    el.addEventListener("mouseleave", () => {
      el.style.backgroundColor = "transparent";
      el.style.boxShadow = "none";
      hoveredRef.current = false;
      syncAnimationRef.current();
    });
    el.addEventListener("click", (event) => {
      event.stopPropagation();
      onMarkerClickRef.current?.(marker);
    });
    return el;
  }, []);

  const updateHtmlVisibility = useCallback((el: HTMLElement, isVisible: boolean) => {
    el.style.opacity = isVisible ? "1" : "0";
    el.style.pointerEvents = isVisible ? "auto" : "none";
  }, []);

  return (
    <div
      ref={container}
      className="globe-root relative h-full w-full max-w-[920px] overflow-hidden"
    >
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
          globeImageUrl="/earth-blue-marble.jpg"
          bumpImageUrl="/earth-topology.png"
          backgroundColor="rgba(0,0,0,0)"
          pointsData={markers}
          pointLat="latitude"
          pointLng="longitude"
          pointColor={(d: object) => ((d as CoverageMarker).isHQ ? "#ffd166" : "#7dd3fc")}
          pointRadius={(d: object) => ((d as CoverageMarker).isHQ ? 1.1 : 0.78)}
          pointAltitude={(d: object) => getMarkerAltitude(d as CoverageMarker)}
          pointsTransitionDuration={0}
          onPointClick={(d: object) => onMarkerClick?.(d as CoverageMarker)}
          htmlElementsData={markers}
          htmlLat="latitude"
          htmlLng="longitude"
          htmlAltitude={(d: object) => getMarkerAltitude(d as CoverageMarker)}
          htmlElement={createHtmlMarker}
          htmlElementVisibilityModifier={updateHtmlVisibility}
          htmlTransitionDuration={0}
          ringsData={markers}
          ringLat="latitude"
          ringLng="longitude"
          ringAltitude={0.004}
          ringColor={(d: object) =>
            (d as CoverageMarker).isHQ
              ? (t: number) => `rgba(255, 209, 102, ${1 - t})`
              : (t: number) => `rgba(125, 211, 252, ${0.8 * (1 - t)})`
          }
          ringMaxRadius={(d: object) => ((d as CoverageMarker).isHQ ? 3.5 : 2.3)}
          ringPropagationSpeed={1.3}
          ringRepeatPeriod={2000}
          atmosphereColor="#8cc4ff"
          atmosphereAltitude={0.095}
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
              stroke="#93c5fd"
              strokeOpacity="0.85"
              strokeWidth="1.25"
              strokeDasharray="3 3"
            />
            {selected && (
              <circle
                key={`location-ripple:${activeMarker.id}`}
                className="location-ripple"
                r="7"
                fill="none"
                stroke="#ffd166"
                strokeWidth="1.5"
                style={{ visibility: "hidden" }}
              />
            )}
          </svg>

          <button
            ref={card}
            type="button"
            onClick={() => onMarkerClick?.(activeMarker)}
            onMouseEnter={() => {
              hoveredRef.current = true;
              syncAnimationRef.current();
            }}
            onMouseLeave={() => {
              hoveredRef.current = false;
              syncAnimationRef.current();
            }}
            style={{ visibility: "hidden" }}
            className="absolute left-3 top-3 max-w-[calc(100%_-_1.5rem)] flex items-start gap-2.5 rounded-xl border border-sky-300/30 bg-[#0b132b]/88 px-3.5 py-2.5 text-left text-white backdrop-blur-md shadow-[0_10px_28px_rgba(6,10,24,0.65)] transition-colors hover:border-sky-200/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-300"
          >
            <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-sky-500/20 text-amber-200">
              <Building2 className="h-3.5 w-3.5" aria-hidden="true" />
            </span>
            <span className="flex flex-col min-w-0">
              <strong className="truncate text-xs font-bold text-white">
                {activeMarker.label}
                {activeMarker.isHQ ? " (HQ)" : ""}
              </strong>
              <span className="truncate text-[11px] text-sky-100/85">
                {[activeMarker.city, activeMarker.country].filter(Boolean).join(", ")}
              </span>
              <span className="mt-0.5 text-[10px] font-medium text-sky-200/75">
                Click for location details
              </span>
            </span>
          </button>
        </>
      )}
    </div>
  );
}
