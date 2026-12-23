"""Optional PostgreSQL reader for published aggregate estimates."""
import os


def published_estimates():
    url = os.environ.get("DATABASE_URL")
    if not url:
        return []
    import psycopg
    from psycopg.rows import dict_row
    with psycopg.connect(url, row_factory=dict_row) as connection:
        return connection.execute("""
            SELECT g.name AS geography, g.level, parent.name AS parent,
                   d.code AS indicator, e.value::float AS value, e.population,
                   s.survey_year AS year, src.name AS source
            FROM indicator_estimates e
            JOIN geographic_units g ON g.id = e.geographic_unit_id
            LEFT JOIN geographic_units parent ON parent.id = g.parent_id
            JOIN indicator_definitions d ON d.id = e.indicator_id
            JOIN survey_metadata s ON s.id = e.survey_id
            JOIN data_sources src ON src.id = s.source_id
            WHERE e.published = true AND g.level IN ('national','state','district')
              AND d.code IN ('stunting','wasting','underweight')
        """).fetchall()

