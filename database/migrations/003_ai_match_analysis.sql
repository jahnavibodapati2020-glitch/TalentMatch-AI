USE talentmatch_db;

ALTER TABLE match_results
    ADD COLUMN tfidf_score DECIMAL(5,2) NULL,
    ADD COLUMN semantic_score DECIMAL(5,2) NULL,
    ADD COLUMN skill_coverage DECIMAL(5,2) NULL,
    ADD COLUMN explanation TEXT NULL;
