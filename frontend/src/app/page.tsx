"use client";

import { useQuery } from "@tanstack/react-query";
import { healthApi, portfolioApi } from "@/lib/api";
import {
  Activity,
  TrendingUp,
  TrendingDown,
  Wallet,
  LineChart,
  Clock,
  Server,
  Database,
  Zap,
} from "lucide-react";

export default function DashboardPage() {
  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: healthApi.getHealth,
    refetchInterval: 30000,
  });

  const { data: metrics } = useQuery({
    queryKey: ["metrics"],
    queryFn: healthApi.getMetrics,
    refetchInterval: 10000,
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold gradient-text">Dashboard</h1>
          <p className="text-gray-400 mt-1">
            Monitor your trading platform and performance
          </p>
        </div>
        <div className="flex items-center gap-2 text-sm text-gray-400">
          <Clock className="w-4 h-4" />
          <span>{new Date().toLocaleString()}</span>
        </div>
      </div>

      {/* Health Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <HealthCard
          title="System Status"
          status={health?.status || "unknown"}
          icon={Server}
          color="indigo"
        />
        <HealthCard
          title="Database"
          status={health?.database || "unknown"}
          icon={Database}
          color="emerald"
        />
        <HealthCard
          title="Breeze API"
          status={health?.breeze || "disconnected"}
          icon={Zap}
          color={health?.breeze === "connected" ? "emerald" : "red"}
        />
        <HealthCard
          title="Redis Cache"
          status={health?.redis || "unknown"}
          icon={Activity}
          color="purple"
        />
      </div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Active Simulations"
          value={metrics?.active_simulations || 0}
          icon={LineChart}
          color="blue"
        />
        <MetricCard
          title="Orders Today"
          value={metrics?.total_orders_today || 0}
          icon={TrendingUp}
          color="green"
        />
        <MetricCard
          title="API Calls Left"
          value={metrics?.api_calls_remaining || 100}
          icon={Activity}
          color="yellow"
          suffix="/100"
        />
        <MetricCard
          title="Uptime"
          value={formatUptime(metrics?.uptime_seconds || 0)}
          icon={Clock}
          color="purple"
          isText
        />
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Portfolio Summary */}
        <div className="lg:col-span-2 glass-card p-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <Wallet className="w-5 h-5 text-indigo-400" />
            Portfolio Overview
          </h2>
          <PortfolioSummarySection />
        </div>

        {/* Quick Actions */}
        <div className="glass-card p-6">
          <h2 className="text-xl font-semibold mb-4">Quick Actions</h2>
          <div className="space-y-3">
            <QuickActionButton
              label="Start Simulation"
              description="Backtest on historical data"
              href="/simulation"
              color="indigo"
            />
            <QuickActionButton
              label="Train Model"
              description="Create new ML model"
              href="/training"
              color="purple"
            />
            <QuickActionButton
              label="View Market Data"
              description="Explore historical prices"
              href="/market-data"
              color="emerald"
            />
            <QuickActionButton
              label="Connect Breeze"
              description="Setup ICICI API"
              href="/settings"
              color="orange"
            />
          </div>
        </div>
      </div>

      {/* Recent Activity */}
      <div className="glass-card p-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <Activity className="w-5 h-5 text-indigo-400" />
          Recent Activity
        </h2>
        <RecentActivitySection />
      </div>
    </div>
  );
}

function HealthCard({
  title,
  status,
  icon: Icon,
  color,
}: {
  title: string;
  status: string;
  icon: React.ElementType;
  color: string;
}) {
  const isHealthy = status === "healthy" || status === "connected";

  const colorClasses: Record<string, string> = {
    indigo: "from-indigo-500/20 to-indigo-600/10 border-indigo-500/30",
    emerald: "from-emerald-500/20 to-emerald-600/10 border-emerald-500/30",
    red: "from-red-500/20 to-red-600/10 border-red-500/30",
    purple: "from-purple-500/20 to-purple-600/10 border-purple-500/30",
  };

  return (
    <div
      className={`glass-card p-4 bg-gradient-to-br ${colorClasses[color]} border`}
    >
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-400">{title}</p>
          <p className="text-lg font-semibold capitalize mt-1">{status}</p>
        </div>
        <div
          className={`w-12 h-12 rounded-lg flex items-center justify-center ${isHealthy ? "bg-emerald-500/20" : "bg-red-500/20"
            }`}
        >
          <Icon
            className={`w-6 h-6 ${isHealthy ? "text-emerald-400" : "text-red-400"
              }`}
          />
        </div>
      </div>
    </div>
  );
}

function MetricCard({
  title,
  value,
  icon: Icon,
  color,
  suffix = "",
  isText = false,
}: {
  title: string;
  value: number | string;
  icon: React.ElementType;
  color: string;
  suffix?: string;
  isText?: boolean;
}) {
  const colorClasses: Record<string, string> = {
    blue: "text-blue-400",
    green: "text-emerald-400",
    yellow: "text-yellow-400",
    purple: "text-purple-400",
  };

  return (
    <div className="glass-card p-4">
      <div className="flex items-center gap-3">
        <div className={`p-2 rounded-lg bg-gray-800 ${colorClasses[color]}`}>
          <Icon className="w-5 h-5" />
        </div>
        <div>
          <p className="text-sm text-gray-400">{title}</p>
          <p className="text-2xl font-bold">
            {isText ? value : value.toLocaleString()}
            {suffix && <span className="text-sm text-gray-500">{suffix}</span>}
          </p>
        </div>
      </div>
    </div>
  );
}

function PortfolioSummarySection() {
  const { data: portfolios, isLoading } = useQuery({
    queryKey: ["portfolios"],
    queryFn: portfolioApi.getPortfolios,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-32">
        <div className="spinner"></div>
      </div>
    );
  }

  if (!portfolios?.length) {
    return (
      <div className="text-center py-8 text-gray-400">
        <Wallet className="w-12 h-12 mx-auto mb-3 opacity-50" />
        <p>No portfolios found</p>
        <p className="text-sm">Create a portfolio to get started</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {portfolios.slice(0, 3).map((portfolio) => (
        <div
          key={portfolio.id}
          className="flex items-center justify-between p-4 bg-gray-800/50 rounded-lg"
        >
          <div>
            <h3 className="font-medium">{portfolio.name}</h3>
            <p className="text-sm text-gray-400">
              Balance: ₹{portfolio.current_balance.toLocaleString()}
            </p>
          </div>
          <div className="text-right">
            <p
              className={`font-semibold ${(portfolio.total_pnl || 0) >= 0
                  ? "text-emerald-400"
                  : "text-red-400"
                }`}
            >
              {(portfolio.total_pnl || 0) >= 0 ? (
                <TrendingUp className="w-4 h-4 inline mr-1" />
              ) : (
                <TrendingDown className="w-4 h-4 inline mr-1" />
              )}
              ₹{Math.abs(portfolio.total_pnl || 0).toLocaleString()}
            </p>
            <p className="text-xs text-gray-500">
              {(portfolio.total_pnl_percent || 0).toFixed(2)}%
            </p>
          </div>
        </div>
      ))}
    </div>
  );
}

function QuickActionButton({
  label,
  description,
  href,
  color,
}: {
  label: string;
  description: string;
  href: string;
  color: string;
}) {
  const colorClasses: Record<string, string> = {
    indigo: "hover:border-indigo-500/50 hover:bg-indigo-500/10",
    purple: "hover:border-purple-500/50 hover:bg-purple-500/10",
    emerald: "hover:border-emerald-500/50 hover:bg-emerald-500/10",
    orange: "hover:border-orange-500/50 hover:bg-orange-500/10",
  };

  return (
    <a
      href={href}
      className={`block p-4 rounded-lg border border-gray-700 transition-all ${colorClasses[color]}`}
    >
      <p className="font-medium">{label}</p>
      <p className="text-sm text-gray-400">{description}</p>
    </a>
  );
}

function RecentActivitySection() {
  // Mock data - would come from API
  const activities = [
    { type: "order", message: "Bought 100 RELIANCE @ ₹2,500", time: "2 min ago", status: "success" },
    { type: "simulation", message: "Simulation completed - NIFTY 2025-01-15", time: "1 hour ago", status: "success" },
    { type: "training", message: "Model training started - RF_v2", time: "3 hours ago", status: "pending" },
    { type: "order", message: "Sold 50 TCS @ ₹3,800", time: "5 hours ago", status: "success" },
  ];

  return (
    <div className="space-y-3">
      {activities.map((activity, i) => (
        <div
          key={i}
          className="flex items-center justify-between p-3 bg-gray-800/30 rounded-lg"
        >
          <div className="flex items-center gap-3">
            <div
              className={`w-2 h-2 rounded-full ${activity.status === "success"
                  ? "bg-emerald-400"
                  : "bg-yellow-400"
                }`}
            />
            <p className="text-sm">{activity.message}</p>
          </div>
          <span className="text-xs text-gray-500">{activity.time}</span>
        </div>
      ))}
    </div>
  );
}

function formatUptime(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  return `${hours}h ${minutes}m`;
}
