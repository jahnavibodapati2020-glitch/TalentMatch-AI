USE talentmatch_db;

ALTER TABLE users
    ADD COLUMN company_name VARCHAR(150) NULL;

ALTER TABLE jobs
    ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE;

ALTER TABLE resumes
    ADD COLUMN extracted_text LONGTEXT NULL;
