"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { simulationApi, marketApi, trainingApi, SimulationResponse } from "@/lib/api";
import { format } from "date-fns";
import {
    PlayCircle,
    PauseCircle,
    StopCircle,
    TrendingUp,
    TrendingDown,
    Calendar,
    Zap,
    Target,
    Clock,
    DollarSign,
} from "lucide-react";

export default function SimulationPage() {
    const queryClient = useQueryClient();
    const [selectedDate, setSelectedDate] = useState("");
    const [selectedStocks, setSelectedStocks] = useState<string[]>(["RELIND"]);
    const [speedMultiplier, setSpeedMultiplier] = useState(1);
    const [initialCapital, setInitialCapital] = useState(1000000);
    const [activeSimulation, setActiveSimulation] = useState<SimulationResponse | null>(null);

    const { data: stocks } = useQuery({
        queryKey: ["stocks"],
        queryFn: marketApi.getStocks,
    });

    const { data: availableDates } = useQuery({
        queryKey: ["available-dates", selectedStocks[0]],
        queryFn: () => simulationApi.getAvailableDates(selectedStocks[0] || "RELIND"),
        enabled: selectedStocks.length > 0,
    });

    const { data: simulations, refetch: refetchSimulations } = useQuery({
        queryKey: ["simulations"],
        queryFn: simulationApi.getSimulations,
    });

    const { data: models } = useQuery({
        queryKey: ["ml-models"],
        queryFn: trainingApi.getModels,
    });

    const createSimulation = useMutation({
        mutationFn: simulationApi.createSimulation,
        onSuccess: (data) => {
            setActiveSimulation(data);
            refetchSimulations();
        },
    });

    const startSimulation = useMutation({
        mutationFn: simulationApi.startSimulation,
        onSuccess: (data) => {
            setActiveSimulation(data);
        },
    });

    const pauseSimulation = useMutation({
        mutationFn: simulationApi.pauseSimulation,
        onSuccess: () => {
            if (activeSimulation) {
                setActiveSimulation({ ...activeSimulation, status: "paused" });
            }
        },
    });

    const handleCreateAndStart = async () => {
        if (!selectedDate || selectedStocks.length === 0) return;

        const sim = await createSimulation.mutateAsync({
            name: `Simulation - ${selectedDate}`,
            simulation_date: new Date(selectedDate).toISOString(),
            stock_codes: selectedStocks,
            speed_multiplier: speedMultiplier,
            initial_capital: initialCapital,
        });

        await startSimulation.mutateAsync(sim.id);
    };

    const handleToggleStock = (code: string) => {
        setSelectedStocks((prev) =>
            prev.includes(code)
                ? prev.filter((s) => s !== code)
                : [...prev, code]
        );
    };

    return (
        <div className="space-y-6">
            {/* Header */}
            <div>
                <h1 className="text-3xl font-bold gradient-text">Historical Simulation</h1>
                <p className="text-gray-400 mt-1">
                    Backtest your trading strategies on historical market data
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Configuration Panel */}
                <div className="lg:col-span-1 space-y-4">
                    {/* Date Selection */}
                    <div className="glass-card p-6">
                        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                            <Calendar className="w-5 h-5 text-indigo-400" />
                            Simulation Date
                        </h2>
                        <select
                            value={selectedDate}
                            onChange={(e) => setSelectedDate(e.target.value)}
                            className="input"
                        >
                            <option value="">Select a date...</option>
                            {availableDates?.dates.map((date) => (
                                <option key={date} value={date}>
                                    {format(new Date(date), "EEEE, MMMM d, yyyy")}
                                </option>
                            ))}
                        </select>
                    </div>

                    {/* Stock Selection */}
                    <div className="glass-card p-6">
                        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                            <Target className="w-5 h-5 text-indigo-400" />
                            Select Stocks
                        </h2>
                        <div className="space-y-2 max-h-48 overflow-y-auto">
                            {stocks?.map((stock) => (
                                <label
                                    key={stock.stock_code}
                                    className={`flex items-center gap-3 p-3 rounded-lg cursor-pointer transition-all ${selectedStocks.includes(stock.stock_code)
                                            ? "bg-indigo-600/20 border border-indigo-500/30"
                                            : "bg-gray-800/50 hover:bg-gray-700/50"
                                        }`}
                                >
                                    <input
                                        type="checkbox"
                                        checked={selectedStocks.includes(stock.stock_code)}
                                        onChange={() => handleToggleStock(stock.stock_code)}
                                        className="hidden"
                                    />
                                    <div
                                        className={`w-4 h-4 rounded border-2 flex items-center justify-center ${selectedStocks.includes(stock.stock_code)
                                                ? "bg-indigo-500 border-indigo-500"
                                                : "border-gray-500"
                                            }`}
                                    >
                                        {selectedStocks.includes(stock.stock_code) && (
                                            <svg className="w-3 h-3 text-white" fill="currentColor" viewBox="0 0 20 20">
                                                <path d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" />
                                            </svg>
                                        )}
                                    </div>
                                    <div>
                                        <p className="font-medium">{stock.stock_code}</p>
                                        <p className="text-xs text-gray-400">{stock.name}</p>
                                    </div>
                                </label>
                            ))}
                        </div>
                    </div>

                    {/* Simulation Settings */}
                    <div className="glass-card p-6">
                        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                            <Zap className="w-5 h-5 text-indigo-400" />
                            Settings
                        </h2>
                        <div className="space-y-4">
                            <div>
                                <label className="block text-sm text-gray-400 mb-2">Speed Multiplier</label>
                                <div className="flex gap-2">
                                    {[1, 10, 50, 100].map((speed) => (
                                        <button
                                            key={speed}
                                            onClick={() => setSpeedMultiplier(speed)}
                                            className={`flex-1 py-2 rounded-lg text-sm font-medium transition-all ${speedMultiplier === speed
                                                    ? "bg-indigo-600 text-white"
                                                    : "bg-gray-800 text-gray-400 hover:bg-gray-700"
                                                }`}
                                        >
                                            {speed}x
                                        </button>
                                    ))}
                                </div>
                            </div>

                            <div>
                                <label className="block text-sm text-gray-400 mb-2">Initial Capital (₹)</label>
                                <input
                                    type="number"
                                    value={initialCapital}
                                    onChange={(e) => setInitialCapital(Number(e.target.value))}
                                    className="input"
                                />
                            </div>

                            <div>
                                <label className="block text-sm text-gray-400 mb-2">ML Model (Optional)</label>
                                <select className="input">
                                    <option value="">No model - Manual trading</option>
                                    {models?.map((model) => (
                                        <option key={model.id} value={model.id}>
                                            {model.name} ({model.model_type})
                                        </option>
                                    ))}
                                </select>
                            </div>
                        </div>
                    </div>

                    {/* Start Button */}
                    <button
                        onClick={handleCreateAndStart}
                        disabled={!selectedDate || selectedStocks.length === 0 || createSimulation.isPending}
                        className="btn-primary w-full py-3 flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        {createSimulation.isPending ? (
                            <div className="spinner" />
                        ) : (
                            <>
                                <PlayCircle className="w-5 h-5" />
                                Start Simulation
                            </>
                        )}
                    </button>
                </div>

                {/* Simulation View */}
                <div className="lg:col-span-2 space-y-4">
                    {activeSimulation ? (
                        <ActiveSimulationView
                            simulation={activeSimulation}
                            onPause={() => pauseSimulation.mutate(activeSimulation.id)}
                            onResume={() => startSimulation.mutate(activeSimulation.id)}
                        />
                    ) : (
                        <div className="glass-card p-12 text-center">
                            <PlayCircle className="w-16 h-16 mx-auto text-gray-600 mb-4" />
                            <h3 className="text-xl font-semibold mb-2">No Active Simulation</h3>
                            <p className="text-gray-400">
                                Select a date and stocks, then click &quot;Start Simulation&quot; to begin backtesting
                            </p>
                        </div>
                    )}

                    {/* Previous Simulations */}
                    <div className="glass-card p-6">
                        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                            <Clock className="w-5 h-5 text-indigo-400" />
                            Previous Simulations
                        </h2>
                        <div className="table-container">
                            <table>
                                <thead>
                                    <tr>
                                        <th>Date</th>
                                        <th>Stocks</th>
                                        <th>Status</th>
                                        <th>P&L</th>
                                        <th>Win Rate</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {simulations?.slice(0, 5).map((sim) => (
                                        <tr
                                            key={sim.id}
                                            className="cursor-pointer"
                                            onClick={() => setActiveSimulation(sim)}
                                        >
                                            <td>{format(new Date(sim.simulation_date), "MMM d, yyyy")}</td>
                                            <td>{sim.stock_codes.join(", ")}</td>
                                            <td>
                                                <span
                                                    className={`px-2 py-1 rounded text-xs font-medium ${sim.status === "completed"
                                                            ? "bg-emerald-500/20 text-emerald-400"
                                                            : sim.status === "running"
                                                                ? "bg-blue-500/20 text-blue-400"
                                                                : "bg-gray-500/20 text-gray-400"
                                                        }`}
                                                >
                                                    {sim.status}
                                                </span>
                                            </td>
                                            <td
                                                className={
                                                    sim.total_pnl >= 0 ? "text-emerald-400" : "text-red-400"
                                                }
                                            >
                                                {sim.total_pnl >= 0 ? "+" : ""}₹{sim.total_pnl.toLocaleString()}
                                            </td>
                                            <td>
                                                {sim.total_trades > 0
                                                    ? ((sim.winning_trades / sim.total_trades) * 100).toFixed(0)
                                                    : 0}
                                                %
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

function ActiveSimulationView({
    simulation,
    onPause,
    onResume,
}: {
    simulation: SimulationResponse;
    onPause: () => void;
    onResume: () => void;
}) {
    const progress = simulation.total_ticks > 0
        ? (simulation.current_tick / simulation.total_ticks) * 100
        : 0;

    return (
        <div className="glass-card p-6 space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h2 className="text-xl font-semibold">{simulation.name}</h2>
                    <p className="text-sm text-gray-400">
                        {format(new Date(simulation.simulation_date), "MMMM d, yyyy")}
                    </p>
                </div>
                <div className="flex items-center gap-3">
                    {simulation.status === "running" ? (
                        <button onClick={onPause} className="btn-secondary flex items-center gap-2">
                            <PauseCircle className="w-5 h-5" />
                            Pause
                        </button>
                    ) : simulation.status === "paused" ? (
                        <button onClick={onResume} className="btn-primary flex items-center gap-2">
                            <PlayCircle className="w-5 h-5" />
                            Resume
                        </button>
                    ) : null}
                    <span
                        className={`px-3 py-1 rounded-full text-sm font-medium ${simulation.status === "running"
                                ? "bg-blue-500/20 text-blue-400"
                                : simulation.status === "completed"
                                    ? "bg-emerald-500/20 text-emerald-400"
                                    : "bg-gray-500/20 text-gray-400"
                            }`}
                    >
                        {simulation.status}
                    </span>
                </div>
            </div>

            {/* Progress Bar */}
            <div>
                <div className="flex justify-between text-sm text-gray-400 mb-2">
                    <span>Progress</span>
                    <span>
                        {simulation.current_tick} / {simulation.total_ticks} ticks ({progress.toFixed(1)}%)
                    </span>
                </div>
                <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
                    <div
                        className="h-full bg-gradient-to-r from-indigo-500 to-purple-500 transition-all duration-300"
                        style={{ width: `${progress}%` }}
                    />
                </div>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <StatCard
                    label="Initial Capital"
                    value={`₹${simulation.initial_capital.toLocaleString()}`}
                    icon={DollarSign}
                />
                <StatCard
                    label="Current Value"
                    value={`₹${(simulation.final_capital || simulation.initial_capital).toLocaleString()}`}
                    icon={DollarSign}
                />
                <StatCard
                    label="Total P&L"
                    value={`${simulation.total_pnl >= 0 ? "+" : ""}₹${simulation.total_pnl.toLocaleString()}`}
                    icon={simulation.total_pnl >= 0 ? TrendingUp : TrendingDown}
                    valueColor={simulation.total_pnl >= 0 ? "text-emerald-400" : "text-red-400"}
                />
                <StatCard
                    label="Trades"
                    value={`${simulation.winning_trades}W / ${simulation.losing_trades}L`}
                    icon={Target}
                />
            </div>

            {/* Chart Placeholder */}
            <div className="h-64 bg-gray-800/50 rounded-lg flex items-center justify-center">
                <p className="text-gray-500">Equity Curve Chart</p>
            </div>
        </div>
    );
}

function StatCard({
    label,
    value,
    icon: Icon,
    valueColor = "text-white",
}: {
    label: string;
    value: string;
    icon: React.ElementType;
    valueColor?: string;
}) {
    return (
        <div className="bg-gray-800/50 rounded-lg p-4">
            <div className="flex items-center gap-2 text-gray-400 mb-1">
                <Icon className="w-4 h-4" />
                <span className="text-sm">{label}</span>
            </div>
            <p className={`text-xl font-semibold ${valueColor}`}>{value}</p>
        </div>
    );
}
