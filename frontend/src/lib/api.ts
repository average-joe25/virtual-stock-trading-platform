const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface ApiOptions {
    method?: "GET" | "POST" | "PUT" | "DELETE";
    body?: unknown;
    headers?: Record<string, string>;
}

class ApiError extends Error {
    status: number;

    constructor(message: string, status: number) {
        super(message);
        this.status = status;
    }
}

async function fetchApi<T>(endpoint: string, options: ApiOptions = {}): Promise<T> {
    const { method = "GET", body, headers = {} } = options;

    const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method,
        headers: {
            "Content-Type": "application/json",
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
            ...headers,
        },
        body: body ? JSON.stringify(body) : undefined,
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: "Unknown error" }));
        throw new ApiError(error.detail || "Request failed", response.status);
    }

    return response.json();
}

// Health API
export const healthApi = {
    getHealth: () => fetchApi<HealthStatus>("/api/health"),
    getBreezeHealth: () => fetchApi<BreezeHealth>("/api/health/breeze"),
    getMetrics: () => fetchApi<MetricsData>("/api/health/metrics"),
};

// Auth API
export const authApi = {
    register: (data: { email: string; username: string; password: string }) =>
        fetchApi<UserResponse>("/api/auth/register", { method: "POST", body: data }),

    login: (username: string, password: string) =>
        fetchApi<TokenResponse>("/api/auth/login", {
            method: "POST",
            body: new URLSearchParams({ username, password }).toString(),
            headers: { "Content-Type": "application/x-www-form-urlencoded" },
        }),

    getMe: () => fetchApi<UserResponse>("/api/auth/me"),

    connectBreeze: (data: { session_token: string; api_key?: string; api_secret?: string }) =>
        fetchApi<BreezeConnectResponse>("/api/auth/breeze-connect", { method: "POST", body: data }),
};

// Portfolio API
export const portfolioApi = {
    getPortfolios: () => fetchApi<PortfolioResponse[]>("/api/portfolio"),
    getPortfolio: (id: string) => fetchApi<PortfolioResponse>(`/api/portfolio/${id}`),
    getSummary: (id: string) => fetchApi<PortfolioSummary>(`/api/portfolio/${id}/summary`),
    getPositions: (portfolioId?: string) =>
        fetchApi<PositionResponse[]>(`/api/portfolio/positions${portfolioId ? `?portfolio_id=${portfolioId}` : ""}`),
    getHistory: (portfolioId?: string, limit = 50) =>
        fetchApi<TransactionResponse[]>(`/api/portfolio/history?limit=${limit}${portfolioId ? `&portfolio_id=${portfolioId}` : ""}`),
};

// Orders API
export const ordersApi = {
    placeOrder: (data: PlaceOrderRequest) =>
        fetchApi<OrderResponse>("/api/orders", { method: "POST", body: data }),

    getOrders: (params?: { portfolio_id?: string; status?: string; limit?: number }) => {
        const query = new URLSearchParams();
        if (params?.portfolio_id) query.set("portfolio_id", params.portfolio_id);
        if (params?.status) query.set("status", params.status);
        if (params?.limit) query.set("limit", params.limit.toString());
        return fetchApi<OrderResponse[]>(`/api/orders?${query.toString()}`);
    },

    getOrder: (id: string) => fetchApi<OrderResponse>(`/api/orders/${id}`),
    modifyOrder: (id: string, data: Partial<PlaceOrderRequest>) =>
        fetchApi<OrderResponse>(`/api/orders/${id}`, { method: "PUT", body: data }),
    cancelOrder: (id: string) =>
        fetchApi<{ message: string }>(`/api/orders/${id}`, { method: "DELETE" }),
};

// Market Data API
export const marketApi = {
    getHistorical: (params: {
        stock_code: string;
        from_date: string;
        to_date: string;
        interval?: string;
        exchange_code?: string;
    }) => {
        const query = new URLSearchParams({
            stock_code: params.stock_code,
            from_date: params.from_date,
            to_date: params.to_date,
            interval: params.interval || "1minute",
            exchange_code: params.exchange_code || "NSE",
        });
        return fetchApi<HistoricalDataResponse>(`/api/market/historical?${query.toString()}`);
    },

    getQuote: (stockCode: string, exchangeCode = "NSE") =>
        fetchApi<QuoteResponse>(`/api/market/quotes?stock_code=${stockCode}&exchange_code=${exchangeCode}`),

    getStocks: (search?: string, exchange?: string) => {
        const query = new URLSearchParams();
        if (search) query.set("search", search);
        if (exchange) query.set("exchange", exchange);
        return fetchApi<StockInfo[]>(`/api/market/stocks?${query.toString()}`);
    },

    getExpiryDates: (stockCode: string) =>
        fetchApi<ExpiryDatesResponse>(`/api/market/expiry-dates?stock_code=${stockCode}`),
};

// Training API
export const trainingApi = {
    getFeatures: () => fetchApi<AvailableFeatures>("/api/training/features"),

    startTraining: (data: TrainingRequest) =>
        fetchApi<TrainingJobResponse>("/api/training/start", { method: "POST", body: data }),

    getJobStatus: (jobId: string) => fetchApi<TrainingJobResponse>(`/api/training/status/${jobId}`),
    getJobs: () => fetchApi<TrainingJobResponse[]>("/api/training/jobs"),
    getModels: () => fetchApi<MLModelResponse[]>("/api/training/models"),
    getModel: (id: string) => fetchApi<MLModelResponse>(`/api/training/models/${id}`),
};

// Simulation API
export const simulationApi = {
    getAvailableDates: (stockCode: string) =>
        fetchApi<AvailableDatesResponse>(`/api/simulation/available-dates?stock_code=${stockCode}`),

    createSimulation: (data: SimulationCreateRequest) =>
        fetchApi<SimulationResponse>("/api/simulation", { method: "POST", body: data }),

    startSimulation: (id: string) =>
        fetchApi<SimulationResponse>(`/api/simulation/${id}/start`, { method: "POST" }),

    pauseSimulation: (id: string) =>
        fetchApi<{ message: string }>(`/api/simulation/${id}/pause`, { method: "POST" }),

    resumeSimulation: (id: string) =>
        fetchApi<{ message: string }>(`/api/simulation/${id}/resume`, { method: "POST" }),

    getSimulation: (id: string) => fetchApi<SimulationResponse>(`/api/simulation/${id}`),
    getCurrentTick: (id: string) => fetchApi<SimulationTickData>(`/api/simulation/${id}/tick`),

    placeOrder: (simulationId: string, data: SimulationOrderRequest) =>
        fetchApi<SimulationOrderResponse>(`/api/simulation/${simulationId}/order`, { method: "POST", body: data }),

    getResults: (id: string) => fetchApi<SimulationResultsResponse>(`/api/simulation/${id}/results`),
    getSimulations: () => fetchApi<SimulationResponse[]>("/api/simulation"),
};

// Types
export interface HealthStatus {
    status: string;
    timestamp: string;
    database: string;
    breeze: string;
    redis: string;
    version: string;
}

export interface BreezeHealth {
    connected: boolean;
    session_active: boolean;
    session_expiry: string | null;
    websocket_connected: boolean;
}

export interface MetricsData {
    active_simulations: number;
    total_orders_today: number;
    api_calls_remaining: number;
    uptime_seconds: number;
}

export interface UserResponse {
    id: string;
    email: string;
    username: string;
    is_active: boolean;
    created_at: string;
}

export interface TokenResponse {
    access_token: string;
    token_type: string;
    expires_in: number;
}

export interface BreezeConnectResponse {
    success: boolean;
    message: string;
    session_expiry?: string;
}

export interface PortfolioResponse {
    id: string;
    name: string;
    initial_balance: number;
    current_balance: number;
    is_active: boolean;
    created_at: string;
    total_pnl?: number;
    total_pnl_percent?: number;
}

export interface PortfolioSummary {
    portfolio_id: string;
    portfolio_name: string;
    initial_capital: number;
    current_capital: number;
    invested_value: number;
    current_value: number;
    total_pnl: number;
    total_pnl_percent: number;
    day_pnl: number;
    total_positions: number;
}

export interface PositionResponse {
    id: string;
    stock_code: string;
    exchange_code: string;
    product_type: string;
    quantity: number;
    average_price: number;
    current_price: number;
    realized_pnl: number;
    unrealized_pnl: number;
}

export interface TransactionResponse {
    id: string;
    stock_code: string;
    order_side: string;
    order_type: string;
    quantity: number;
    price?: number;
    average_fill_price?: number;
    status: string;
    placed_at: string;
    filled_at?: string;
}

export interface PlaceOrderRequest {
    portfolio_id: string;
    stock_code: string;
    exchange_code?: string;
    product_type?: string;
    order_side: string;
    order_type?: string;
    quantity: number;
    price?: number;
    trigger_price?: number;
}

export interface OrderResponse {
    id: string;
    stock_code: string;
    exchange_code: string;
    order_side: string;
    order_type: string;
    quantity: number;
    filled_quantity: number;
    price?: number;
    average_fill_price?: number;
    status: string;
    placed_at: string;
    filled_at?: string;
}

export interface HistoricalDataResponse {
    success: boolean;
    data: OHLCVData[];
    error?: string;
    count: number;
}

export interface OHLCVData {
    datetime: string;
    stock_code: string;
    exchange_code: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
}

export interface QuoteResponse {
    success: boolean;
    data?: {
        stock_code: string;
        exchange_code: string;
        ltp: number;
        open: number;
        high: number;
        low: number;
        close: number;
        volume: number;
    };
    error?: string;
}

export interface StockInfo {
    stock_code: string;
    name: string;
    exchange: string;
    sector?: string;
    lot_size: number;
}

export interface ExpiryDatesResponse {
    stock_code: string;
    weekly_expiries: string[];
    monthly_expiries: string[];
}

export interface AvailableFeatures {
    technical_indicators: FeatureConfig[];
    price_features: FeatureConfig[];
    volume_features: FeatureConfig[];
}

export interface FeatureConfig {
    name: string;
    enabled: boolean;
    parameters?: Record<string, number>;
}

export interface TrainingRequest {
    model_name: string;
    model_type: string;
    stock_codes: string[];
    from_date: string;
    to_date: string;
    features: string[];
    hyperparameters?: Record<string, unknown>;
}

export interface TrainingJobResponse {
    id: string;
    status: string;
    progress: number;
    model_type: string;
    created_at: string;
    started_at?: string;
    completed_at?: string;
    error_message?: string;
}

export interface MLModelResponse {
    id: string;
    name: string;
    model_type: string;
    features?: string[];
    accuracy?: number;
    precision?: number;
    recall?: number;
    f1_score?: number;
    sharpe_ratio?: number;
    is_active: boolean;
    created_at: string;
}

export interface SimulationCreateRequest {
    name?: string;
    description?: string;
    simulation_date: string;
    stock_codes: string[];
    start_time?: string;
    end_time?: string;
    speed_multiplier?: number;
    initial_capital?: number;
    ml_model_id?: string;
}

export interface SimulationResponse {
    id: string;
    name?: string;
    simulation_date: string;
    stock_codes: string[];
    status: string;
    current_tick: number;
    total_ticks: number;
    initial_capital: number;
    final_capital?: number;
    total_pnl: number;
    total_trades: number;
    winning_trades: number;
    losing_trades: number;
    max_drawdown: number;
    created_at: string;
    started_at?: string;
    completed_at?: string;
}

export interface SimulationTickData {
    tick_number: number;
    timestamp: string;
    prices: Record<string, { ltp: number; change: number }>;
    portfolio_value: number;
    unrealized_pnl: number;
    positions: unknown[];
}

export interface SimulationOrderRequest {
    stock_code: string;
    order_side: string;
    order_type?: string;
    quantity: number;
    price?: number;
}

export interface SimulationOrderResponse {
    success: boolean;
    order_id: string;
    fill_price: number;
    remaining_cash: number;
}

export interface SimulationResultsResponse {
    simulation_id: string;
    summary: {
        initial_capital: number;
        final_capital: number;
        total_pnl: number;
        total_trades: number;
        winning_trades: number;
        losing_trades: number;
        win_rate: number;
    };
    trades: unknown[];
    equity_curve: unknown[];
    metrics: {
        max_drawdown: number;
        sharpe_ratio: number;
        sortino_ratio: number;
    };
}

export interface AvailableDatesResponse {
    dates: string[];
    stock_code: string;
}
