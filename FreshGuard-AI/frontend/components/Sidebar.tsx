"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, Bell, Boxes, ClipboardCheck, FileText, HelpCircle, LayoutDashboard, LogOut, Package, Settings, ShoppingCart, Thermometer, Truck, Users, X } from "lucide-react";
import { useAppState } from "./AppProviders";

const allLinks = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER", "PACKING_OPERATOR", "DISPATCH_MANAGER", "RIDER"] },
  { href: "/dashboard/orders", label: "Orders", icon: ShoppingCart, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER", "PACKING_OPERATOR"] },
  { href: "/inspect", label: "Inspect", icon: ClipboardCheck, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER"] },
  { href: "/dashboard/packing", label: "Packing", icon: Boxes, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "PACKING_OPERATOR", "QUALITY_MANAGER"] },
  { href: "/dashboard/riders", label: "Riders", icon: Users, roles: ["ADMIN", "DISPATCH_MANAGER"] },
  { href: "/dashboard/deliveries", label: "Deliveries", icon: Truck, roles: ["ADMIN", "DISPATCH_MANAGER", "RIDER"] },
  { href: "/dashboard/telemetry", label: "Telemetry", icon: Thermometer, roles: ["ADMIN", "QUALITY_MANAGER", "DISPATCH_MANAGER", "RIDER"] },
  { href: "/dashboard/alerts", label: "Alerts", icon: Bell, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER", "PACKING_OPERATOR", "DISPATCH_MANAGER"] },
  { href: "/inventory", label: "Inventory", icon: Package, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE"] },
  { href: "/history", label: "History", icon: FileText, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER"] },
  { href: "/analytics", label: "Analytics", icon: BarChart3, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER"] },
];
const secondary = [{ href: "/reports", label: "Reports", icon: FileText }, { href: "/settings", label: "Settings", icon: Settings }, { href: "/help", label: "Help", icon: HelpCircle }];
export default function Sidebar({ mobileOpen, closeMobile }: { mobileOpen: boolean; closeMobile: () => void }) {
  const pathname = usePathname();
  const { logout, user } = useAppState();
  const links = allLinks.filter((item) => item.roles.includes(user.role));
  const secondary = [
    { href: "/reports", label: "Reports", icon: FileText, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER"] },
    { href: "/settings", label: "Settings", icon: Settings, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER"] },
    { href: "/help", label: "Help", icon: HelpCircle, roles: ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER", "PACKING_OPERATOR", "DISPATCH_MANAGER", "RIDER"] },
  ].filter((item) => item.roles.includes(user.role));
  const nav = (items: typeof links) => items.map(({ href, label, icon: Icon }) => <Link onClick={closeMobile} className={pathname === href ? "nav-link active" : "nav-link"} href={href} key={href}><Icon size={18} />{label}</Link>);
  return <aside className={`sidebar ${mobileOpen ? "open" : ""}`}><div className="sidebar-brand"><span className="brand-mark"><ClipboardCheck size={19} /></span><span>FreshGuard <b>AI</b></span><button className="mobile-close icon-button" aria-label="Close navigation" onClick={closeMobile}><X size={18} /></button></div><div className="warehouse-pill"><span className="online-dot" /><div><small>Active warehouse</small><strong>{user.warehouseId}</strong></div></div><nav><p className="nav-label">Workspace</p>{nav(links)}{secondary.length > 0 && <><p className="nav-label secondary-label">Manage</p>{nav(secondary)}</>}</nav><button className="logout-link" onClick={logout}><LogOut size={18} />Logout</button></aside>;
}
