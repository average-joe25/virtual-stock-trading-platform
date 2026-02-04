"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
    LayoutDashboard,
    LineChart,
    Wallet,
    ShoppingCart,
    Database,
    Brain,
    PlayCircle,
    Settings,
    Zap,
} from "lucide-react";

const navItems = [
    { href: "/", label: "Dashboard", icon: LayoutDashboard },
    { href: "/portfolio", label: "Portfolio", icon: Wallet },
    { href: "/orders", label: "Orders", icon: ShoppingCart },
    { href: "/market-data", label: "Market Data", icon: LineChart },
    { href: "/simulation", label: "Simulation", icon: PlayCircle },
    { href: "/training", label: "ML Training", icon: Brain },
    { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
    const pathname = usePathname();

    return (
        <aside className="fixed left-0 top-0 h-screen w-64 bg-gray-900 border-r border-gray-800 flex flex-col">
            {/* Logo */}
            <div className="p-6 border-b border-gray-800">
                <Link href="/" className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
                        <Zap className="w-6 h-6 text-white" />
                    </div>
                    <div>
                        <h1 className="font-bold text-lg gradient-text">VirtualTrade</h1>
                        <p className="text-xs text-gray-500">ICICI Breeze API</p>
                    </div>
                </Link>
            </div>

            {/* Navigation */}
            <nav className="flex-1 p-4 space-y-1">
                {navItems.map((item) => {
                    const isActive = pathname === item.href;
                    const Icon = item.icon;

                    return (
                        <Link
                            key={item.href}
                            href={item.href}
                            className={`flex items-center gap-3 px-4 py-3 rounded-lg transition-all duration-200 ${isActive
                                    ? "bg-indigo-600/20 text-indigo-400 border border-indigo-500/30"
                                    : "text-gray-400 hover:text-gray-200 hover:bg-gray-800"
                                }`}
                        >
                            <Icon className="w-5 h-5" />
                            <span className="font-medium">{item.label}</span>
                        </Link>
                    );
                })}
            </nav>

            {/* Status Footer */}
            <div className="p-4 border-t border-gray-800">
                <div className="glass-card p-4 space-y-3">
                    <div className="flex items-center justify-between">
                        <span className="text-sm text-gray-400">Breeze API</span>
                        <div className="flex items-center gap-2">
                            <span className="w-2 h-2 rounded-full status-disconnected"></span>
                            <span className="text-xs text-gray-500">Disconnected</span>
                        </div>
                    </div>
                    <div className="flex items-center justify-between">
                        <span className="text-sm text-gray-400">Database</span>
                        <div className="flex items-center gap-2">
                            <span className="w-2 h-2 rounded-full status-connected"></span>
                            <span className="text-xs text-gray-500">Connected</span>
                        </div>
                    </div>
                </div>
            </div>
        </aside>
    );
}
