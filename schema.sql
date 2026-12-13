PRAGMA foreign_keys = ON;
CREATE TABLE plan(plan TEXT PRIMARY KEY, origin_at TEXT NOT NULL, entity_id TEXT NOT NULL, currency TEXT NOT NULL, balance_policy TEXT NOT NULL);
CREATE TABLE position(plan TEXT REFERENCES plan NOT NULL, position_id TEXT NOT NULL, side TEXT NOT NULL, principal_m INTEGER NOT NULL CHECK(principal_m>0), rate_bp INTEGER NOT NULL, reset_month INTEGER NOT NULL, origination TEXT NOT NULL,effective TEXT NOT NULL,known_at TEXT NOT NULL,PRIMARY KEY(plan,position_id));
CREATE TABLE snapshot(plan TEXT REFERENCES plan NOT NULL, projection_date TEXT NOT NULL, assets_m INTEGER NOT NULL,PRIMARY KEY(plan,projection_date));
CREATE TABLE shock(scenario_set TEXT NOT NULL,scenario_id TEXT NOT NULL,bp INTEGER NOT NULL,PRIMARY KEY(scenario_set,scenario_id));
CREATE TABLE cube(cube_id TEXT PRIMARY KEY, plan TEXT REFERENCES plan NOT NULL,model_id TEXT NOT NULL,curve_set TEXT NOT NULL,scenario_set TEXT NOT NULL,baseline_id TEXT NOT NULL,beta_pct INTEGER NOT NULL,input_hash TEXT NOT NULL,UNIQUE(cube_id,plan,scenario_set));
CREATE TABLE cell(cube_id TEXT NOT NULL,plan TEXT NOT NULL,scenario_set TEXT NOT NULL,projection_date TEXT NOT NULL,risk_horizon INTEGER NOT NULL CHECK(risk_horizon IN (6,12)),scenario_id TEXT NOT NULL,metric_id TEXT NOT NULL CHECK(metric_id='NII'),base_gbp INTEGER NOT NULL,shock_gbp INTEGER NOT NULL,
PRIMARY KEY(cube_id,projection_date,risk_horizon,scenario_id,metric_id),
FOREIGN KEY(cube_id,plan,scenario_set) REFERENCES cube(cube_id,plan,scenario_set),
FOREIGN KEY(plan,projection_date) REFERENCES snapshot(plan,projection_date),
FOREIGN KEY(scenario_set,scenario_id) REFERENCES shock);
CREATE TABLE receipt(served_id TEXT PRIMARY KEY,cube_id TEXT REFERENCES cube NOT NULL,audience TEXT NOT NULL,workbook TEXT NOT NULL,extract_id TEXT NOT NULL,view_name TEXT NOT NULL,content_hash TEXT NOT NULL);
CREATE VIEW result AS SELECT p.origin_at,p.plan,c.projection_date,c.risk_horizon,p.balance_policy,c.scenario_id,b.baseline_id,p.entity_id,p.currency,c.metric_id,b.model_id,c.cube_id,b.curve_set,c.scenario_set,c.base_gbp,c.shock_gbp,c.shock_gbp-c.base_gbp AS delta_gbp FROM cell c JOIN cube b USING(cube_id,plan,scenario_set) JOIN plan p USING(plan);
