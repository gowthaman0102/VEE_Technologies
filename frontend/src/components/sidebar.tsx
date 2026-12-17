"use client";

import { useState } from "react";
import { PanelLeftClose, PanelLeftOpen } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { navigation } from "@/lib/navigation";

export function Sidebar() {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const ToggleIcon = collapsed ? PanelLeftOpen : PanelLeftClose;
  return (
    <aside className={`nova-sidebar sticky top-0 hidden h-screen shrink-0 flex-col border-r border-sidebar-border bg-sidebar lg:flex ${collapsed ? "w-16" : "w-64"}`}>
      <div className="border-b border-sidebar-border px-5 py-5">
        <button type="button" aria-label={collapsed ? "Expand navigation" : "Collapse navigation"} aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)} className="mb-2 flex size-8 items-center justify-center text-white"><ToggleIcon size={18} /></button>
        <div hidden={collapsed}><p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-white">NOVA COPS</p>
        <h2 className="mt-1.5 text-[17px] font-semibold text-white">Media Intelligence</h2></div>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Primary navigation">
        {navigation.map((item) => {
          const isActive = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              scroll={!isActive}
              title={collapsed ? item.label : undefined}
              aria-label={item.label}
              aria-current={isActive ? "page" : undefined}
              className={`relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium nova-nav ${
                isActive
                  ? "before:absolute before:left-0 before:h-5 before:w-[3px] before:rounded-r-full before:bg-white bg-sidebar-active font-semibold shadow-[inset_0_0_0_1px_rgba(255,255,255,0.06)]"
                  : "hover:bg-white/[0.06]"
              }`}
              style={{ color: "#ffffff" }}
            >
              <Icon size={16} strokeWidth={1.75} aria-hidden="true" style={{ color: "#ffffff" }} />
              {!collapsed && item.label}
            </Link>
          );
        })}
      </nav>

      <div hidden={collapsed} className="border-t border-sidebar-border px-5 py-4">
        <p className="break-words text-[11px] leading-5 text-white">Nova Cops Media Intelligence</p>
      </div>
    </aside>
  );
}
