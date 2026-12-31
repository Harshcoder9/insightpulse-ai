import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

SCHEMA = """
create table if not exists interviews(
    company_id TEXT NOT NULL,
    interview_id TEXT NOT NULL,
    transcript TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'english',
    recording_path TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    PRIMARY KEY (company_id, interview_id)
);

ALTER TABLE interviews
    ADD COLUMN IF NOT EXISTS language TEXT NOT NULL DEFAULT 'english';
ALTER TABLE interviews
    ADD COLUMN IF NOT EXISTS recording_path TEXT;

CREATE TABLE IF NOT EXISTS insights(
    id SERIAL PRIMARY KEY,
    company_id TEXT NOT NULL,
    interview_id TEXT NOT NULL,
    category TEXT NOT NULL,
    insight TEXT NOT NULL,
    severity TEXT,
    evidence TEXT NOT NULL,
    evidence_start DOUBLE PRECISION,
    evidence_end DOUBLE PRECISION,
    evidence_precision TEXT NOT NULL DEFAULT 'segment',
    recommendation TEXT,
    FOREIGN KEY (company_id, interview_id)
        REFERENCES interviews(company_id,interview_id) ON DELETE CASCADE
);

ALTER TABLE insights
    ADD COLUMN IF NOT EXISTS evidence_start DOUBLE PRECISION;
ALTER TABLE insights
    ADD COLUMN IF NOT EXISTS evidence_end DOUBLE PRECISION;
ALTER TABLE insights
    ADD COLUMN IF NOT EXISTS evidence_precision TEXT NOT NULL DEFAULT 'segment';
ALTER TABLE insights
    ADD COLUMN IF NOT EXISTS recommendation TEXT;
"""


def get_connection():
    return psycopg.connect(os.environ["DATABASE_URL"])


def create_tables():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(SCHEMA)


def get_companies():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT DISTINCT company_id FROM interviews ORDER BY company_id")
            return [row[0] for row in cursor.fetchall()]


def delete_company(company_id):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "DELETE FROM interviews WHERE company_id = %s",
                (company_id,),
            )
            return cursor.rowcount


def get_insights(company_id):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT i.id, i.interview_id, i.category, i.insight, i.severity,
                       i.evidence, i.evidence_start, i.evidence_end,
                       i.evidence_precision, i.recommendation, v.recording_path
                FROM insights AS i
                JOIN interviews AS v
                  ON v.company_id = i.company_id
                 AND v.interview_id = i.interview_id
                WHERE i.company_id = %s
                ORDER BY i.id
                """,
                (company_id,),
            )
            return cursor.fetchall()


def get_insight_for_recommendation(insight_id):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT company_id, interview_id, category, insight, evidence,
                       recommendation
                FROM insights
                WHERE id = %s
                """,
                (insight_id,),
            )
            row = cursor.fetchone()
            if not row:
                return None
            keys = [
                "company_id", "interview_id", "category", "insight", "evidence",
                "recommendation",
            ]
            return dict(zip(keys, row))


def save_recommendation(insight_id, recommendation):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE insights SET recommendation = %s WHERE id = %s",
                (recommendation, insight_id),
            )
            return cursor.rowcount


def get_recording_path(company_id, interview_id):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT recording_path FROM interviews
                WHERE company_id = %s AND interview_id = %s
                """,
                (company_id, interview_id),
            )
            row = cursor.fetchone()
            return row[0] if row else None


def save_insights(
    company_id, interview_id, transcript, insights, language, recording_path=None
):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO interviews
                    (company_id,interview_id,transcript,language,recording_path)
                VALUES(%s,%s,%s,%s,%s)
                ON CONFLICT (company_id,interview_id)
                DO UPDATE SET transcript = EXCLUDED.transcript,
                    language=EXCLUDED.language,
                    recording_path=COALESCE(EXCLUDED.recording_path,
                                            interviews.recording_path)
                """,
                (company_id, interview_id, transcript, language, recording_path),
            )
            cursor.execute(
                "DELETE FROM insights WHERE company_id=%s AND interview_id=%s",
                (company_id, interview_id)
            )
            for item in insights:
                cursor.execute(
                    """
                    insert into insights
                    (company_id,interview_id,category,insight,severity,evidence,
                     evidence_start,evidence_end,evidence_precision)
                    values(%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (company_id, interview_id,
                     item["category"], item["insight"], item["severity"],
                     item["evidence"], item.get("evidence_start"),
                     item.get("evidence_end"),
                     item.get("evidence_precision", "segment"))
                )
