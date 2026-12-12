-- Run from the repository root. Q2/Q3 concern the evening of lifelog_date.
WITH steps AS (
    SELECT subject_id, timestamp::DATE + 1 AS day, sum(step) AS steps
    FROM 'research/data/ch2025_data_items/ch2025_wPedo.parquet'
    WHERE step >= 0
    GROUP BY subject_id, day
), hr AS (
    SELECT subject_id, timestamp::DATE + 1 AS day, avg(bpm) AS heart_rate,
           count(*) AS heart_samples, count(DISTINCT hour(timestamp)) AS heart_hours
    FROM 'research/data/ch2025_data_items/ch2025_wHr.parquet', unnest(heart_rate) AS sample(bpm)
    WHERE bpm > 0
    GROUP BY subject_id, day
), labels AS (
    SELECT subject_id, lifelog_date::DATE AS day, 1 - Q2 AS fatigue, 1 - Q3 AS stress
    FROM 'research/data/ch2026_metrics_train.csv'
), dates AS (
    SELECT subject_id, day FROM steps UNION SELECT subject_id, day FROM hr
    UNION SELECT subject_id, day FROM labels
), bounds AS (
    SELECT subject_id, min(day) AS first_day, max(day) AS last_day FROM dates GROUP BY subject_id
), calendar AS (
    SELECT subject_id, observation::DATE AS day
    FROM bounds, generate_series(first_day, last_day, INTERVAL 1 DAY) AS days(observation)
)
SELECT subject_id AS user_id, day, steps, heart_rate, NULL AS sleep_minutes, fatigue, stress, heart_samples, heart_hours
FROM calendar
LEFT JOIN labels USING (subject_id, day)
LEFT JOIN steps USING (subject_id, day)
LEFT JOIN hr USING (subject_id, day)
ORDER BY user_id, day
