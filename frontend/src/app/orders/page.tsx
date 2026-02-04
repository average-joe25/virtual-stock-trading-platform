"use client";

import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { ordersApi, portfolioApi, marketApi, PlaceOrderRequest } from "@/lib/api";
import { format } from "date-fns";
import {
    ShoppingCart,
    TrendingUp,
    TrendingDown,
    X,
    Filter,
} from "lucide-react";

export default function OrdersPage() {
    const [showOrderForm, setShowOrderForm] = useState(false);
    const [statusFilter, setStatusFilter] = useState<string>("");

    const { data: orders, isLoading, refetch } = useQuery({
        queryKey: ["orders", statusFilter],
        queryFn: () => ordersApi.getOrders({ status: statusFilter || undefined }),
    });

    const { data: portfolios } = useQuery({
        queryKey: ["portfolios"],
        queryFn: portfolioApi.getPortfolios,
    });

    const { data: stocks } = useQuery({
        queryKey: ["stocks"],
        queryFn: marketApi.getStocks,
    });

    const cancelOrder = useMutation({
        mutationFn: ordersApi.cancelOrder,
        onSuccess: () => refetch(),
    });

    const placeOrder = useMutation({
        mutationFn: ordersApi.placeOrder,
        onSuccess: () => {
            refetch();
            setShowOrderForm(false);
        },
    });

    const handlePlaceOrder = (data: PlaceOrderRequest) => {
        placeOrder.mutate(data);
    };

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold gradient-text">Orders</h1>
                    <p className="text-gray-400 mt-1">
                        Manage your trading orders
                    </p>
                </div>
                <button
                    onClick={() => setShowOrderForm(true)}
                    className="btn-primary flex items-center gap-2"
                >
                    <ShoppingCart className="w-5 h-5" />
                    Place Order
                </button>
            </div>

            {/* Filters */}
            <div className="flex items-center gap-4">
                <div className="flex items-center gap-2">
                    <Filter className="w-4 h-4 text-gray-400" />
                    <span className="text-sm text-gray-400">Status:</span>
                </div>
                <div className="flex gap-2">
                    {["", "pending", "open", "filled", "cancelled"].map((status) => (
                        <button
                            key={status}
                            onClick={() => setStatusFilter(status)}
                            className={`px-3 py-1 rounded-lg text-sm transition-all ${statusFilter === status
                                    ? "bg-indigo-600 text-white"
                                    : "bg-gray-800 text-gray-400 hover:bg-gray-700"
                                }`}
                        >
                            {status || "All"}
                        </button>
                    ))}
                </div>
            </div>

            {/* Orders Table */}
            <div className="glass-card p-6">
                {isLoading ? (
                    <div className="flex items-center justify-center h-32">
                        <div className="spinner" />
                    </div>
                ) : orders && orders.length > 0 ? (
                    <div className="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Stock</th>
                                    <th>Side</th>
                                    <th>Type</th>
                                    <th>Quantity</th>
                                    <th>Price</th>
                                    <th>Status</th>
                                    <th>Time</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {orders.map((order) => (
                                    <tr key={order.id}>
                                        <td className="font-medium">{order.stock_code}</td>
                                        <td>
                                            <span
                                                className={`flex items-center gap-1 ${order.order_side === "buy"
                                                        ? "text-emerald-400"
                                                        : "text-red-400"
                                                    }`}
                                            >
                                                {order.order_side === "buy" ? (
                                                    <TrendingUp className="w-4 h-4" />
                                                ) : (
                                                    <TrendingDown className="w-4 h-4" />
                                                )}
                                                {order.order_side.toUpperCase()}
                                            </span>
                                        </td>
                                        <td className="capitalize">{order.order_type}</td>
                                        <td>
                                            {order.filled_quantity}/{order.quantity}
                                        </td>
                                        <td>
                                            ₹{(order.average_fill_price || order.price || 0).toFixed(2)}
                                        </td>
                                        <td>
                                            <span
                                                className={`px-2 py-1 rounded text-xs font-medium ${order.status === "filled"
                                                        ? "bg-emerald-500/20 text-emerald-400"
                                                        : order.status === "open" || order.status === "pending"
                                                            ? "bg-blue-500/20 text-blue-400"
                                                            : order.status === "cancelled"
                                                                ? "bg-gray-500/20 text-gray-400"
                                                                : "bg-red-500/20 text-red-400"
                                                    }`}
                                            >
                                                {order.status}
                                            </span>
                                        </td>
                                        <td className="text-gray-400 text-sm">
                                            {format(new Date(order.placed_at), "MMM d, HH:mm")}
                                        </td>
                                        <td>
                                            {(order.status === "open" || order.status === "pending") && (
                                                <button
                                                    onClick={() => cancelOrder.mutate(order.id)}
                                                    className="text-red-400 hover:text-red-300"
                                                >
                                                    <X className="w-4 h-4" />
                                                </button>
                                            )}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                ) : (
                    <div className="text-center py-12 text-gray-400">
                        <ShoppingCart className="w-12 h-12 mx-auto mb-3 opacity-50" />
                        <p>No orders found</p>
                    </div>
                )}
            </div>

            {/* Order Form Modal */}
            {showOrderForm && (
                <OrderFormModal
                    portfolios={portfolios || []}
                    stocks={stocks || []}
                    onClose={() => setShowOrderForm(false)}
                    onSubmit={handlePlaceOrder}
                    isLoading={placeOrder.isPending}
                />
            )}
        </div>
    );
}

function OrderFormModal({
    portfolios,
    stocks,
    onClose,
    onSubmit,
    isLoading,
}: {
    portfolios: { id: string; name: string }[];
    stocks: { stock_code: string; name: string }[];
    onClose: () => void;
    onSubmit: (data: PlaceOrderRequest) => void;
    isLoading: boolean;
}) {
    const [formData, setFormData] = useState({
        portfolio_id: portfolios[0]?.id || "",
        stock_code: "",
        order_side: "buy",
        order_type: "market",
        quantity: 1,
        price: undefined as number | undefined,
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        onSubmit({
            ...formData,
            price: formData.order_type === "limit" ? formData.price : undefined,
        });
    };

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
            <div className="glass-card p-6 w-full max-w-md">
                <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-semibold">Place Order</h2>
                    <button onClick={onClose} className="text-gray-400 hover:text-white">
                        <X className="w-5 h-5" />
                    </button>
                </div>

                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-sm text-gray-400 mb-2">Portfolio</label>
                        <select
                            value={formData.portfolio_id}
                            onChange={(e) => setFormData({ ...formData, portfolio_id: e.target.value })}
                            className="input"
                            required
                        >
                            {portfolios.map((p) => (
                                <option key={p.id} value={p.id}>
                                    {p.name}
                                </option>
                            ))}
                        </select>
                    </div>

                    <div>
                        <label className="block text-sm text-gray-400 mb-2">Stock</label>
                        <select
                            value={formData.stock_code}
                            onChange={(e) => setFormData({ ...formData, stock_code: e.target.value })}
                            className="input"
                            required
                        >
                            <option value="">Select stock...</option>
                            {stocks.map((s) => (
                                <option key={s.stock_code} value={s.stock_code}>
                                    {s.stock_code} - {s.name}
                                </option>
                            ))}
                        </select>
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm text-gray-400 mb-2">Side</label>
                            <div className="flex">
                                <button
                                    type="button"
                                    onClick={() => setFormData({ ...formData, order_side: "buy" })}
                                    className={`flex-1 py-2 rounded-l-lg font-medium ${formData.order_side === "buy"
                                            ? "bg-emerald-600 text-white"
                                            : "bg-gray-800 text-gray-400"
                                        }`}
                                >
                                    Buy
                                </button>
                                <button
                                    type="button"
                                    onClick={() => setFormData({ ...formData, order_side: "sell" })}
                                    className={`flex-1 py-2 rounded-r-lg font-medium ${formData.order_side === "sell"
                                            ? "bg-red-600 text-white"
                                            : "bg-gray-800 text-gray-400"
                                        }`}
                                >
                                    Sell
                                </button>
                            </div>
                        </div>

                        <div>
                            <label className="block text-sm text-gray-400 mb-2">Type</label>
                            <select
                                value={formData.order_type}
                                onChange={(e) => setFormData({ ...formData, order_type: e.target.value })}
                                className="input"
                            >
                                <option value="market">Market</option>
                                <option value="limit">Limit</option>
                            </select>
                        </div>
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm text-gray-400 mb-2">Quantity</label>
                            <input
                                type="number"
                                value={formData.quantity}
                                onChange={(e) => setFormData({ ...formData, quantity: Number(e.target.value) })}
                                className="input"
                                min={1}
                                required
                            />
                        </div>

                        {formData.order_type === "limit" && (
                            <div>
                                <label className="block text-sm text-gray-400 mb-2">Price</label>
                                <input
                                    type="number"
                                    value={formData.price || ""}
                                    onChange={(e) => setFormData({ ...formData, price: Number(e.target.value) })}
                                    className="input"
                                    step={0.05}
                                    required
                                />
                            </div>
                        )}
                    </div>

                    <button
                        type="submit"
                        disabled={isLoading || !formData.stock_code}
                        className="btn-primary w-full py-3 disabled:opacity-50"
                    >
                        {isLoading ? "Placing..." : "Place Order"}
                    </button>
                </form>
            </div>
        </div>
    );
}
