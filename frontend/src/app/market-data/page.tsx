"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { marketApi } from "@/lib/api";
import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    Area,
    AreaChart,
} from "recharts";
import { format, subDays } from "date-fns";
import {
    TrendingUp,
    TrendingDown,
    Search,
    Calendar,
    BarChart3,
} from "lucide-react";

export default function MarketDataPage() {
    const [selectedStock, setSelectedStock] = useState("RELIND");
    const [interval, setInterval] = useState("1day");
    const [days, setDays] = useState(30);
    const [searchQuery, setSearchQuery] = useState("");
    const [debouncedSearch, setDebouncedSearch] = useState("");

    // Debounce search
    const handleSearch = (e: React.ChangeEvent<HTMLInputElement>) => {
        const value = e.target.value;
        setSearchQuery(value);
        const timeout = setTimeout(() => {
            setDebouncedSearch(value);
        }, 500);
        return () => clearTimeout(timeout);
    };

    const { data: stocks, isLoading: isLoadingStocks } = useQuery({
        queryKey: ["stocks", debouncedSearch],
        queryFn: () => marketApi.getStocks(debouncedSearch),
    });

    const { data: quote } = useQuery({
        queryKey: ["quote", selectedStock],
        queryFn: () => marketApi.getQuote(selectedStock),
        refetchInterval: 10000,
    });

    const { data: historical, isLoading } = useQuery({
        queryKey: ["historical", selectedStock, interval, days],
        queryFn: () =>
            marketApi.getHistorical({
                stock_code: selectedStock,
                from_date: subDays(new Date(), days).toISOString(),
                to_date: new Date().toISOString(),
                interval,
            }),
    });

    const chartData = historical?.data?.map((d) => ({
        date: format(new Date(d.datetime), interval === "1day" ? "MMM d" : "HH:mm"),
        price: d.close,
        volume: d.volume,
        high: d.high,
        low: d.low,
    })) || [];

    const quoteData = quote?.data;
    const closePrice = quoteData ? Number(quoteData.close) : 0;
    const priceChange = quoteData ? Number(quoteData.ltp) - closePrice : 0;
    const priceChangePercent = quoteData && closePrice !== 0 ? (priceChange / closePrice) * 100 : 0;

    return (
        <div className="space-y-6">
            {/* Header */}
            <div>
                <h1 className="text-3xl font-bold gradient-text">Market Data</h1>
                <p className="text-gray-400 mt-1">
                    Explore historical prices and market trends
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
                {/* Stock Selector */}
                <div className="lg:col-span-1 space-y-4">
                    <div className="glass-card p-4">
                        <div className="relative mb-4">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                            <input
                                type="text"
                                placeholder="Search all stocks..."
                                className="input pl-10"
                                value={searchQuery}
                                onChange={handleSearch}
                            />
                        </div>
                        <div className="space-y-2 max-h-[400px] overflow-y-auto">
                            {isLoadingStocks ? (
                                <div className="p-4 text-center text-gray-400">Loading...</div>
                            ) : stocks?.length === 0 ? (
                                <div className="p-4 text-center text-gray-400">No stocks found</div>
                            ) : (
                                stocks?.map((stock) => (
                                    <button
                                        key={stock.stock_code}
                                        onClick={() => setSelectedStock(stock.stock_code)}
                                        className={`w-full text-left p-3 rounded-lg transition-all ${selectedStock === stock.stock_code
                                            ? "bg-indigo-600/20 border border-indigo-500/30"
                                            : "bg-gray-800/50 hover:bg-gray-700/50"
                                            }`}
                                    >
                                        <p className="font-medium">{stock.stock_code}</p>
                                        <p className="text-xs text-gray-400">{stock.name}</p>
                                    </button>
                                ))
                            )}
                        </div>
                    </div>
                </div>

                {/* Charts */}
                <div className="lg:col-span-3 space-y-4">
                    {/* Quote Card */}
                    {quoteData && (
                        <div className="glass-card p-6">
                            <div className="flex items-center justify-between">
                                <div>
                                    <h2 className="text-2xl font-bold">{selectedStock}</h2>
                                    <p className="text-gray-400">
                                        {stocks?.find((s) => s.stock_code === selectedStock)?.name}
                                    </p>
                                </div>
                                <div className="text-right">
                                    <p className="text-3xl font-bold">₹{Number(quoteData.ltp).toFixed(2)}</p>
                                    <p
                                        className={`flex items-center justify-end gap-1 ${priceChange >= 0 ? "text-emerald-400" : "text-red-400"
                                            }`}
                                    >
                                        {priceChange >= 0 ? (
                                            <TrendingUp className="w-4 h-4" />
                                        ) : (
                                            <TrendingDown className="w-4 h-4" />
                                        )}
                                        {priceChange >= 0 ? "+" : ""}
                                        {priceChange.toFixed(2)} ({priceChangePercent.toFixed(2)}%)
                                    </p>
                                </div>
                            </div>

                            <div className="grid grid-cols-4 gap-4 mt-6 pt-4 border-t border-gray-700">
                                <div>
                                    <p className="text-sm text-gray-400">Open</p>
                                    <p className="font-medium">₹{Number(quoteData.open).toFixed(2)}</p>
                                </div>
                                <div>
                                    <p className="text-sm text-gray-400">High</p>
                                    <p className="font-medium text-emerald-400">₹{Number(quoteData.high).toFixed(2)}</p>
                                </div>
                                <div>
                                    <p className="text-sm text-gray-400">Low</p>
                                    <p className="font-medium text-red-400">₹{Number(quoteData.low).toFixed(2)}</p>
                                </div>
                                <div>
                                    <p className="text-sm text-gray-400">Volume</p>
                                    <p className="font-medium">{quoteData.volume.toLocaleString()}</p>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Chart Controls */}
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                            <Calendar className="w-4 h-4 text-gray-400" />
                            <span className="text-sm text-gray-400">Period:</span>
                            {[7, 30, 90, 365].map((d) => (
                                <button
                                    key={d}
                                    onClick={() => setDays(d)}
                                    className={`px-3 py-1 rounded text-sm ${days === d
                                        ? "bg-indigo-600 text-white"
                                        : "bg-gray-800 text-gray-400 hover:bg-gray-700"
                                        }`}
                                >
                                    {d === 365 ? "1Y" : `${d}D`}
                                </button>
                            ))}
                        </div>
                        <div className="flex items-center gap-2">
                            <BarChart3 className="w-4 h-4 text-gray-400" />
                            <span className="text-sm text-gray-400">Interval:</span>
                            {["1minute", "5minute", "1day"].map((i) => (
                                <button
                                    key={i}
                                    onClick={() => setInterval(i)}
                                    className={`px-3 py-1 rounded text-sm ${interval === i
                                        ? "bg-indigo-600 text-white"
                                        : "bg-gray-800 text-gray-400 hover:bg-gray-700"
                                        }`}
                                >
                                    {i === "1minute" ? "1M" : i === "5minute" ? "5M" : "1D"}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Price Chart */}
                    <div className="glass-card p-6">
                        <h3 className="text-lg font-semibold mb-4">Price Chart</h3>
                        {isLoading ? (
                            <div className="flex items-center justify-center h-64">
                                <div className="spinner" />
                            </div>
                        ) : chartData.length > 0 ? (
                            <div className="h-64">
                                <ResponsiveContainer width="100%" height="100%">
                                    <AreaChart data={chartData}>
                                        <defs>
                                            <linearGradient id="priceGradient" x1="0" y1="0" x2="0" y2="1">
                                                <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                                                <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                                            </linearGradient>
                                        </defs>
                                        <XAxis
                                            dataKey="date"
                                            axisLine={false}
                                            tickLine={false}
                                            tick={{ fill: "#9ca3af", fontSize: 12 }}
                                        />
                                        <YAxis
                                            domain={["auto", "auto"]}
                                            axisLine={false}
                                            tickLine={false}
                                            tick={{ fill: "#9ca3af", fontSize: 12 }}
                                            tickFormatter={(v) => `₹${v}`}
                                        />
                                        <Tooltip
                                            contentStyle={{
                                                backgroundColor: "#1f2937",
                                                border: "1px solid #374151",
                                                borderRadius: "8px",
                                            }}
                                            formatter={(value) => [`₹${Number(value).toFixed(2)}`, "Price"]}
                                        />
                                        <Area
                                            type="monotone"
                                            dataKey="price"
                                            stroke="#6366f1"
                                            strokeWidth={2}
                                            fill="url(#priceGradient)"
                                        />
                                    </AreaChart>
                                </ResponsiveContainer>
                            </div>
                        ) : (
                            <div className="h-64 flex items-center justify-center text-gray-400">
                                No data available
                            </div>
                        )}
                    </div>

                    {/* Volume Chart */}
                    <div className="glass-card p-6">
                        <h3 className="text-lg font-semibold mb-4">Volume</h3>
                        {chartData.length > 0 ? (
                            <div className="h-32">
                                <ResponsiveContainer width="100%" height="100%">
                                    <LineChart data={chartData}>
                                        <XAxis dataKey="date" hide />
                                        <YAxis hide domain={[0, "auto"]} />
                                        <Tooltip
                                            contentStyle={{
                                                backgroundColor: "#1f2937",
                                                border: "1px solid #374151",
                                                borderRadius: "8px",
                                            }}
                                            formatter={(value) => [Number(value).toLocaleString(), "Volume"]}
                                        />
                                        <Line
                                            type="monotone"
                                            dataKey="volume"
                                            stroke="#8b5cf6"
                                            strokeWidth={2}
                                            dot={false}
                                        />
                                    </LineChart>
                                </ResponsiveContainer>
                            </div>
                        ) : (
                            <div className="h-32 flex items-center justify-center text-gray-400">
                                No data available
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
