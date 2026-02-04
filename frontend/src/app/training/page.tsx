"use client";

import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { trainingApi, TrainingRequest } from "@/lib/api";
import { format } from "date-fns";
import {
    Brain,
    Zap,
    CheckCircle,
    XCircle,
    Clock,
    TrendingUp,
    Settings,
} from "lucide-react";

export default function TrainingPage() {
    const [showTrainingForm, setShowTrainingForm] = useState(false);

    const { data: features } = useQuery({
        queryKey: ["features"],
        queryFn: trainingApi.getFeatures,
    });

    const { data: jobs, refetch: refetchJobs } = useQuery({
        queryKey: ["training-jobs"],
        queryFn: trainingApi.getJobs,
        refetchInterval: 5000,
    });

    const { data: models, refetch: refetchModels } = useQuery({
        queryKey: ["models"],
        queryFn: trainingApi.getModels,
    });

    const startTraining = useMutation({
        mutationFn: trainingApi.startTraining,
        onSuccess: () => {
            refetchJobs();
            setShowTrainingForm(false);
        },
    });

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold gradient-text">ML Training</h1>
                    <p className="text-gray-400 mt-1">
                        Train machine learning models for trading predictions
                    </p>
                </div>
                <button
                    onClick={() => setShowTrainingForm(true)}
                    className="btn-primary flex items-center gap-2"
                >
                    <Brain className="w-5 h-5" />
                    Train New Model
                </button>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="glass-card p-4">
                    <div className="flex items-center gap-3">
                        <div className="p-2 rounded-lg bg-indigo-500/20 text-indigo-400">
                            <Brain className="w-5 h-5" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-400">Total Models</p>
                            <p className="text-2xl font-bold">{models?.length || 0}</p>
                        </div>
                    </div>
                </div>
                <div className="glass-card p-4">
                    <div className="flex items-center gap-3">
                        <div className="p-2 rounded-lg bg-blue-500/20 text-blue-400">
                            <Clock className="w-5 h-5" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-400">Active Jobs</p>
                            <p className="text-2xl font-bold">
                                {jobs?.filter((j) => j.status === "running").length || 0}
                            </p>
                        </div>
                    </div>
                </div>
                <div className="glass-card p-4">
                    <div className="flex items-center gap-3">
                        <div className="p-2 rounded-lg bg-emerald-500/20 text-emerald-400">
                            <TrendingUp className="w-5 h-5" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-400">Best Accuracy</p>
                            <p className="text-2xl font-bold">
                                {models?.length
                                    ? Math.max(...models.map((m) => m.accuracy || 0)).toFixed(1)
                                    : 0}
                                %
                            </p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Training Jobs */}
            <div className="glass-card p-6">
                <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                    <Zap className="w-5 h-5 text-indigo-400" />
                    Training Jobs
                </h2>
                {jobs && jobs.length > 0 ? (
                    <div className="space-y-3">
                        {jobs.map((job) => (
                            <div
                                key={job.id}
                                className="flex items-center justify-between p-4 bg-gray-800/50 rounded-lg"
                            >
                                <div className="flex items-center gap-4">
                                    <div
                                        className={`w-10 h-10 rounded-lg flex items-center justify-center ${job.status === "completed"
                                            ? "bg-emerald-500/20"
                                            : job.status === "running"
                                                ? "bg-blue-500/20"
                                                : job.status === "failed"
                                                    ? "bg-red-500/20"
                                                    : "bg-gray-500/20"
                                            }`}
                                    >
                                        {job.status === "completed" ? (
                                            <CheckCircle className="w-5 h-5 text-emerald-400" />
                                        ) : job.status === "running" ? (
                                            <div className="spinner" />
                                        ) : job.status === "failed" ? (
                                            <XCircle className="w-5 h-5 text-red-400" />
                                        ) : (
                                            <Clock className="w-5 h-5 text-gray-400" />
                                        )}
                                    </div>
                                    <div>
                                        <p className="font-medium">{job.model_type}</p>
                                        <p className="text-sm text-gray-400">
                                            {format(new Date(job.created_at), "MMM d, yyyy HH:mm")}
                                        </p>
                                    </div>
                                </div>
                                <div className="flex items-center gap-4">
                                    <div className="w-32">
                                        <div className="flex justify-between text-xs text-gray-400 mb-1">
                                            <span>Progress</span>
                                            <span>{job.progress.toFixed(0)}%</span>
                                        </div>
                                        <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                                            <div
                                                className={`h-full transition-all ${job.status === "completed"
                                                    ? "bg-emerald-500"
                                                    : job.status === "failed"
                                                        ? "bg-red-500"
                                                        : "bg-blue-500"
                                                    }`}
                                                style={{ width: `${job.progress}%` }}
                                            />
                                        </div>
                                    </div>
                                    <span
                                        className={`px-2 py-1 rounded text-xs font-medium ${job.status === "completed"
                                            ? "bg-emerald-500/20 text-emerald-400"
                                            : job.status === "running"
                                                ? "bg-blue-500/20 text-blue-400"
                                                : job.status === "failed"
                                                    ? "bg-red-500/20 text-red-400"
                                                    : "bg-gray-500/20 text-gray-400"
                                            }`}
                                    >
                                        {job.status}
                                    </span>
                                </div>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="text-center py-8 text-gray-400">
                        <Zap className="w-12 h-12 mx-auto mb-3 opacity-50" />
                        <p>No training jobs yet</p>
                    </div>
                )}
            </div>

            {/* Trained Models */}
            <div className="glass-card p-6">
                <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                    <Brain className="w-5 h-5 text-indigo-400" />
                    Trained Models
                </h2>
                {models && models.length > 0 ? (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {models.map((model) => (
                            <div
                                key={model.id}
                                className="p-4 bg-gray-800/50 rounded-lg border border-gray-700 hover:border-indigo-500/30 transition-all"
                            >
                                <div className="flex items-center justify-between mb-3">
                                    <h3 className="font-semibold">{model.name}</h3>
                                    <span className="px-2 py-1 rounded text-xs bg-indigo-500/20 text-indigo-400">
                                        {model.model_type}
                                    </span>
                                </div>
                                <div className="grid grid-cols-2 gap-3 text-sm">
                                    <div>
                                        <p className="text-gray-400">Accuracy</p>
                                        <p className="font-medium text-emerald-400">
                                            {((model.accuracy || 0) * 100).toFixed(1)}%
                                        </p>
                                    </div>
                                    <div>
                                        <p className="text-gray-400">Precision</p>
                                        <p className="font-medium">
                                            {((model.precision || 0) * 100).toFixed(1)}%
                                        </p>
                                    </div>
                                    <div>
                                        <p className="text-gray-400">F1 Score</p>
                                        <p className="font-medium">
                                            {((model.f1_score || 0) * 100).toFixed(1)}%
                                        </p>
                                    </div>
                                    <div>
                                        <p className="text-gray-400">Sharpe Ratio</p>
                                        <p className="font-medium">{(model.sharpe_ratio || 0).toFixed(2)}</p>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="text-center py-8 text-gray-400">
                        <Brain className="w-12 h-12 mx-auto mb-3 opacity-50" />
                        <p>No trained models yet</p>
                    </div>
                )}
            </div>

            {/* Training Form Modal */}
            {showTrainingForm && features && (
                <TrainingFormModal
                    features={features}
                    onClose={() => setShowTrainingForm(false)}
                    onSubmit={(data) => startTraining.mutate(data)}
                    isLoading={startTraining.isPending}
                />
            )}
        </div>
    );
}

function TrainingFormModal({
    features,
    onClose,
    onSubmit,
    isLoading,
}: {
    features: ReturnType<typeof trainingApi.getFeatures> extends Promise<infer T> ? T : never;
    onClose: () => void;
    onSubmit: (data: TrainingRequest) => void;
    isLoading: boolean;
}) {
    const [formData, setFormData] = useState({
        model_name: "",
        model_type: "random_forest",
        stock_codes: ["RELIND"],
        features: ["sma_20", "rsi_14", "macd"],
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        const today = new Date();
        const yearAgo = new Date(today);
        yearAgo.setFullYear(yearAgo.getFullYear() - 1);

        onSubmit({
            ...formData,
            from_date: yearAgo.toISOString(),
            to_date: today.toISOString(),
        });
    };

    const toggleFeature = (feature: string) => {
        setFormData((prev) => ({
            ...prev,
            features: prev.features.includes(feature)
                ? prev.features.filter((f) => f !== feature)
                : [...prev.features, feature],
        }));
    };

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="glass-card p-6 w-full max-w-2xl max-h-[90vh] overflow-y-auto">
                <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-semibold">Train New Model</h2>
                    <button onClick={onClose} className="text-gray-400 hover:text-white">
                        ✕
                    </button>
                </div>

                <form onSubmit={handleSubmit} className="space-y-6">
                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm text-gray-400 mb-2">Model Name</label>
                            <input
                                type="text"
                                value={formData.model_name}
                                onChange={(e) => setFormData({ ...formData, model_name: e.target.value })}
                                className="input"
                                placeholder="My Trading Model"
                                required
                            />
                        </div>
                        <div>
                            <label className="block text-sm text-gray-400 mb-2">Model Type</label>
                            <select
                                value={formData.model_type}
                                onChange={(e) => setFormData({ ...formData, model_type: e.target.value })}
                                className="input"
                            >
                                <option value="random_forest">Random Forest</option>
                                <option value="xgboost">XGBoost</option>
                                <option value="gradient_boost">Gradient Boosting</option>
                            </select>
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm text-gray-400 mb-2">
                            Features ({formData.features.length} selected)
                        </label>
                        <div className="grid grid-cols-3 gap-2 max-h-48 overflow-y-auto p-2 bg-gray-800/50 rounded-lg">
                            {features?.technical_indicators.map((f) => (
                                <label
                                    key={f.name}
                                    className={`flex items-center gap-2 p-2 rounded cursor-pointer ${formData.features.includes(f.name)
                                        ? "bg-indigo-600/20 border border-indigo-500/30"
                                        : "hover:bg-gray-700"
                                        }`}
                                >
                                    <input
                                        type="checkbox"
                                        checked={formData.features.includes(f.name)}
                                        onChange={() => toggleFeature(f.name)}
                                        className="hidden"
                                    />
                                    <span className="text-sm">{f.name}</span>
                                </label>
                            ))}
                        </div>
                    </div>

                    <button
                        type="submit"
                        disabled={isLoading || !formData.model_name}
                        className="btn-primary w-full py-3 disabled:opacity-50"
                    >
                        {isLoading ? "Starting..." : "Start Training"}
                    </button>
                </form>
            </div>
        </div>
    );
}
