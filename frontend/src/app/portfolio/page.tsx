"use client";

import { useQuery } from "@tanstack/react-query";
import { portfolioApi } from "@/lib/api";
import {
    Wallet,
    TrendingUp,
    TrendingDown,
    PieChart,
    History,
    Plus,
} from "lucide-react";

export default function PortfolioPage() {
    const { data: portfolios, isLoading } = useQuery({
        queryKey: ["portfolios"],
        queryFn: portfolioApi.getPortfolios,
    });

    const { data: positions } = useQuery({
        queryKey: ["positions"],
        queryFn: () => portfolioApi.getPositions(),
    });

    const { data: history } = useQuery({
        queryKey: ["history"],
        queryFn: () => portfolioApi.getHistory(undefined, 20),
    });

    if (isLoading) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="spinner" />
            </div>
        );
    }

    const activePortfolio = portfolios?.[0];

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold gradient-text">Portfolio</h1>
                    <p className="text-gray-400 mt-1">
                        Manage your virtual trading portfolios
                    </p>
                </div>
                <button className="btn-primary flex items-center gap-2">
                    <Plus className="w-5 h-5" />
                    New Portfolio
                </button>
            </div>

            {/* Portfolio Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {portfolios?.map((portfolio) => (
                    <div
                        key={portfolio.id}
                        className="glass-card p-6 cursor-pointer hover:border-indigo-500/30 transition-all"
                    >
                        <div className="flex items-center justify-between mb-4">
                            <h3 className="font-semibold text-lg">{portfolio.name}</h3>
                            <Wallet className="w-5 h-5 text-indigo-400" />
                        </div>
                        <div className="space-y-3">
                            <div>
                                <p className="text-sm text-gray-400">Current Balance</p>
                                <p className="text-2xl font-bold">
                                    ₹{portfolio.current_balance.toLocaleString()}
                                </p>
                            </div>
                            <div className="flex items-center justify-between">
                                <div>
                                    <p className="text-sm text-gray-400">Total P&L</p>
                                    <p
                                        className={`font-semibold flex items-center gap-1 ${(portfolio.total_pnl || 0) >= 0
                                                ? "text-emerald-400"
                                                : "text-red-400"
                                            }`}
                                    >
                                        {(portfolio.total_pnl || 0) >= 0 ? (
                                            <TrendingUp className="w-4 h-4" />
                                        ) : (
                                            <TrendingDown className="w-4 h-4" />
                                        )}
                                        ₹{Math.abs(portfolio.total_pnl || 0).toLocaleString()}
                                    </p>
                                </div>
                                <div className="text-right">
                                    <p className="text-sm text-gray-400">Return</p>
                                    <p
                                        className={`font-semibold ${(portfolio.total_pnl_percent || 0) >= 0
                                                ? "text-emerald-400"
                                                : "text-red-400"
                                            }`}
                                    >
                                        {(portfolio.total_pnl_percent || 0) >= 0 ? "+" : ""}
                                        {(portfolio.total_pnl_percent || 0).toFixed(2)}%
                                    </p>
                                </div>
                            </div>
                        </div>
                    </div>
                ))}
            </div>

            {/* Positions & History Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Current Positions */}
                <div className="glass-card p-6">
                    <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                        <PieChart className="w-5 h-5 text-indigo-400" />
                        Current Positions
                    </h2>
                    {positions && positions.length > 0 ? (
                        <div className="space-y-3">
                            {positions.map((position) => (
                                <div
                                    key={position.id}
                                    className="flex items-center justify-between p-4 bg-gray-800/50 rounded-lg"
                                >
                                    <div>
                                        <p className="font-medium">{position.stock_code}</p>
                                        <p className="text-sm text-gray-400">
                                            {position.quantity} shares @ ₹{position.average_price.toFixed(2)}
                                        </p>
                                    </div>
                                    <div className="text-right">
                                        <p className="font-medium">
                                            ₹{(position.quantity * position.current_price).toLocaleString()}
                                        </p>
                                        <p
                                            className={`text-sm ${position.unrealized_pnl >= 0
                                                    ? "text-emerald-400"
                                                    : "text-red-400"
                                                }`}
                                        >
                                            {position.unrealized_pnl >= 0 ? "+" : ""}₹
                                            {position.unrealized_pnl.toLocaleString()}
                                        </p>
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="text-center py-8 text-gray-400">
                            <PieChart className="w-12 h-12 mx-auto mb-3 opacity-50" />
                            <p>No active positions</p>
                        </div>
                    )}
                </div>

                {/* Recent Transactions */}
                <div className="glass-card p-6">
                    <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                        <History className="w-5 h-5 text-indigo-400" />
                        Recent Transactions
                    </h2>
                    {history && history.length > 0 ? (
                        <div className="space-y-3">
                            {history.slice(0, 8).map((tx) => (
                                <div
                                    key={tx.id}
                                    className="flex items-center justify-between p-3 bg-gray-800/30 rounded-lg"
                                >
                                    <div className="flex items-center gap-3">
                                        <div
                                            className={`w-8 h-8 rounded-lg flex items-center justify-center ${tx.order_side === "buy"
                                                    ? "bg-emerald-500/20"
                                                    : "bg-red-500/20"
                                                }`}
                                        >
                                            {tx.order_side === "buy" ? (
                                                <TrendingUp className="w-4 h-4 text-emerald-400" />
                                            ) : (
                                                <TrendingDown className="w-4 h-4 text-red-400" />
                                            )}
                                        </div>
                                        <div>
                                            <p className="font-medium">{tx.stock_code}</p>
                                            <p className="text-xs text-gray-400">
                                                {tx.quantity} @ ₹{tx.average_fill_price?.toFixed(2) || tx.price?.toFixed(2)}
                                            </p>
                                        </div>
                                    </div>
                                    <div className="text-right">
                                        <p
                                            className={`font-medium ${tx.order_side === "buy" ? "text-emerald-400" : "text-red-400"
                                                }`}
                                        >
                                            {tx.order_side === "buy" ? "-" : "+"}₹
                                            {((tx.average_fill_price || tx.price || 0) * tx.quantity).toLocaleString()}
                                        </p>
                                        <p className="text-xs text-gray-500 capitalize">{tx.status}</p>
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="text-center py-8 text-gray-400">
                            <History className="w-12 h-12 mx-auto mb-3 opacity-50" />
                            <p>No transactions yet</p>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
