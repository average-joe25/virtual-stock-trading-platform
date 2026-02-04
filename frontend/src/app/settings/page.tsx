"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { authApi, healthApi } from "@/lib/api";
import {
    Zap,
    Check,
    AlertTriangle,
    CheckCircle,
    XCircle,
    Info,
} from "lucide-react";

export default function SettingsPage() {
    const [sessionToken, setSessionToken] = useState("");
    const [connectStatus, setConnectStatus] = useState<"idle" | "success" | "error">("idle");
    const [errorMessage, setErrorMessage] = useState("");

    const { data: health } = useQuery({
        queryKey: ["health"],
        queryFn: healthApi.getHealth,
        refetchInterval: 30000,
    });

    const isConnected = health?.breeze === "connected";

    const connectBreeze = useMutation({
        mutationFn: (data: { session_token: string }) => authApi.connectBreeze(data),
        onSuccess: () => {
            setConnectStatus("success");
            setErrorMessage("");
            setSessionToken("");
            setTimeout(() => setConnectStatus("idle"), 3000);
        },
        onError: (error: Error) => {
            setConnectStatus("error");
            setErrorMessage(error.message || "Connection failed");
        },
    });

    const handleConnectBreeze = (e: React.FormEvent) => {
        e.preventDefault();
        if (!sessionToken.trim()) {
            setConnectStatus("error");
            setErrorMessage("Session token is required");
            return;
        }
        connectBreeze.mutate({ session_token: sessionToken });
    };

    return (
        <div className="space-y-6 max-w-4xl">
            {/* Header */}
            <div>
                <h1 className="text-3xl font-bold gradient-text">Settings</h1>
                <p className="text-gray-400 mt-1">
                    Configure your trading platform
                </p>
            </div>

            {/* ICICI Breeze API */}
            <div className="glass-card p-6">
                <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                    <Zap className="w-5 h-5 text-indigo-400" />
                    ICICI Breeze API
                </h2>

                {/* Connection Status */}
                <div className={`p-4 rounded-lg mb-6 flex items-center gap-3 ${isConnected
                    ? "bg-emerald-500/10 border border-emerald-500/30"
                    : "bg-gray-800/50 border border-gray-700"
                    }`}>
                    {isConnected ? (
                        <>
                            <CheckCircle className="w-6 h-6 text-emerald-400" />
                            <div>
                                <p className="font-medium text-emerald-400">Connected</p>
                                <p className="text-sm text-gray-400">Breeze API is connected and ready</p>
                            </div>
                        </>
                    ) : (
                        <>
                            <XCircle className="w-6 h-6 text-gray-400" />
                            <div>
                                <p className="font-medium text-gray-300">Disconnected</p>
                                <p className="text-sm text-gray-500">Enter your session token to connect</p>
                            </div>
                        </>
                    )}
                </div>

                {/* Info about credentials */}
                <div className="p-4 rounded-lg bg-indigo-500/10 border border-indigo-500/20 mb-6 flex items-start gap-3">
                    <Info className="w-5 h-5 text-indigo-400 mt-0.5 shrink-0" />
                    <div>
                        <p className="text-sm text-gray-300">
                            <strong>API Key and Secret</strong> are configured via environment variables (.env file).
                        </p>
                        <p className="text-sm text-gray-500 mt-1">
                            Only the session token needs to be entered here for 2FA authentication.
                        </p>
                    </div>
                </div>

                <form onSubmit={handleConnectBreeze} className="space-y-4">
                    <div>
                        <label className="block text-sm text-gray-400 mb-2">Session Token (TOTP)</label>
                        <input
                            type="text"
                            value={sessionToken}
                            onChange={(e) => setSessionToken(e.target.value)}
                            className="input"
                            placeholder="Enter your TOTP session token"
                        />
                        <p className="text-xs text-gray-500 mt-2">
                            To get your session token:
                        </p>
                        <ol className="text-xs text-gray-500 mt-1 ml-4 list-decimal space-y-1">
                            <li>Log into <a href="https://api.icicidirect.com/" target="_blank" rel="noopener noreferrer" className="text-indigo-400 hover:underline">api.icicidirect.com</a></li>
                            <li>Complete the 2FA verification</li>
                            <li>Copy the session token from the redirected URL</li>
                        </ol>
                    </div>

                    <div className="flex items-center gap-4">
                        <button
                            type="submit"
                            disabled={connectBreeze.isPending || isConnected}
                            className="btn-primary flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                            {connectBreeze.isPending ? (
                                <div className="spinner" />
                            ) : (
                                <Zap className="w-4 h-4" />
                            )}
                            {isConnected ? "Already Connected" : "Connect Breeze API"}
                        </button>

                        {connectStatus === "success" && (
                            <span className="flex items-center gap-2 text-emerald-400">
                                <Check className="w-4 h-4" />
                                Connected successfully
                            </span>
                        )}
                        {connectStatus === "error" && (
                            <span className="flex items-center gap-2 text-red-400">
                                <AlertTriangle className="w-4 h-4" />
                                {errorMessage || "Connection failed"}
                            </span>
                        )}
                    </div>
                </form>
            </div>
        </div>
    );
}
