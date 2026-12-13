SELECT * FROM result WHERE origin_at=:origin_at AND projection_date=:projection_date
 AND risk_horizon=:risk_horizon AND balance_policy=:balance_policy AND scenario_id=:scenario_id
 AND baseline_id=:baseline_id AND entity_id=:entity_id AND currency=:currency AND metric_id=:metric_id
 AND model_id=:model_id AND cube_id=:cube_id;
