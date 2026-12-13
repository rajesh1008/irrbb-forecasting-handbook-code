PRAGMA foreign_keys = ON;

CREATE TABLE run_header (
    cube_id TEXT PRIMARY KEY,
    origin_at TEXT NOT NULL,
    balance_policy TEXT NOT NULL CHECK(balance_policy IN ('runoff', 'constant', 'dynamic_plan')),
    baseline_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    currency TEXT NOT NULL CHECK(length(currency) = 3),
    model_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    served_id TEXT,
    UNIQUE(origin_at, balance_policy, baseline_id, entity_id, currency, model_id, version_id),
    UNIQUE(cube_id, origin_at, balance_policy, baseline_id, entity_id, currency, model_id, version_id)
);

CREATE TABLE flow_cell (
    cube_id TEXT NOT NULL REFERENCES run_header(cube_id),
    origin_at TEXT NOT NULL,
    projection_date TEXT NOT NULL,
    risk_horizon INTEGER NOT NULL CHECK(risk_horizon IN (6, 12, 24, 36)),
    balance_policy TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    baseline_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    currency TEXT NOT NULL,
    metric_id TEXT NOT NULL CHECK(metric_id IN ('NII', 'DELTA_NII', 'CASH_FLOW')),
    product_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    PRIMARY KEY (origin_at, projection_date, risk_horizon, balance_policy, scenario_id, baseline_id, entity_id, currency, metric_id, product_id, model_id, version_id),
    FOREIGN KEY (cube_id, origin_at, balance_policy, baseline_id, entity_id, currency, model_id, version_id)
        REFERENCES run_header(cube_id, origin_at, balance_policy, baseline_id, entity_id, currency, model_id, version_id)
);

CREATE TABLE stock_cell (
    cube_id TEXT NOT NULL REFERENCES run_header(cube_id),
    origin_at TEXT NOT NULL,
    projection_date TEXT NOT NULL,
    risk_horizon INTEGER NOT NULL CHECK(risk_horizon = 0),
    balance_policy TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    baseline_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    currency TEXT NOT NULL,
    metric_id TEXT NOT NULL CHECK(metric_id IN ('CLOSING_PRINCIPAL', 'EVE_PV', 'DELTA_EVE')),
    product_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    PRIMARY KEY (origin_at, projection_date, risk_horizon, balance_policy, scenario_id, baseline_id, entity_id, currency, metric_id, product_id, model_id, version_id),
    FOREIGN KEY (cube_id, origin_at, balance_policy, baseline_id, entity_id, currency, model_id, version_id)
        REFERENCES run_header(cube_id, origin_at, balance_policy, baseline_id, entity_id, currency, model_id, version_id)
);

CREATE TABLE rate_cell (
    cube_id TEXT NOT NULL REFERENCES run_header(cube_id),
    origin_at TEXT NOT NULL,
    projection_date TEXT NOT NULL,
    risk_horizon INTEGER NOT NULL,
    balance_policy TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    baseline_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    currency TEXT NOT NULL,
    metric_id TEXT NOT NULL CHECK(metric_id IN ('COUPON_BP', 'NIM_BP', 'DEPOSIT_BETA_BP')),
    product_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    numerator_minor INTEGER NOT NULL,
    denominator_minor INTEGER NOT NULL CHECK(denominator_minor > 0),
    PRIMARY KEY (origin_at, projection_date, risk_horizon, balance_policy, scenario_id, baseline_id, entity_id, currency, metric_id, product_id, model_id, version_id),
    FOREIGN KEY (cube_id, origin_at, balance_policy, baseline_id, entity_id, currency, model_id, version_id)
        REFERENCES run_header(cube_id, origin_at, balance_policy, baseline_id, entity_id, currency, model_id, version_id)
);

CREATE VIEW v_valid_product_flow_rollup AS
SELECT
    cube_id,
    origin_at,
    projection_date,
    risk_horizon,
    balance_policy,
    scenario_id,
    baseline_id,
    entity_id,
    currency,
    metric_id,
    model_id,
    version_id,
    COUNT(DISTINCT product_id) AS product_count,
    SUM(amount_minor) AS total_amount_minor
FROM flow_cell
GROUP BY cube_id, origin_at, projection_date, risk_horizon, balance_policy, scenario_id, baseline_id, entity_id, currency, metric_id, model_id, version_id;
