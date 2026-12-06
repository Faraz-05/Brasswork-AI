
import csv
import sqlite3

from datetime import datetime, timezone
from pathlib import Path


VALID_DECISIONS = {
    "book_induction",
    "ask_more_information",
    "decline"
}


class DecisionStore:
    """Store human decisions independently of AI drafts."""

    def __init__(self, db_path):

        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize_database()

    def connect(self):
        """Create a database connection."""

        connection = sqlite3.connect(
            self.db_path
        )

        connection.row_factory = sqlite3.Row

        return connection

    def initialize_database(self):
        """Create the decision history table."""

        connection = self.connect()

        try:

            with connection:

                connection.execute("""
                    CREATE TABLE IF NOT EXISTS decisions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        application_id TEXT NOT NULL,
                        decision TEXT NOT NULL CHECK (
                            decision IN (
                                'book_induction',
                                'ask_more_information',
                                'decline'
                            )
                        ),
                        reason TEXT NOT NULL,
                        reviewer TEXT NOT NULL,
                        decided_at TEXT NOT NULL
                    )
                """)

                connection.execute("""
                    CREATE INDEX IF NOT EXISTS
                    idx_decisions_application
                    ON decisions(application_id, id)
                """)

        finally:

            connection.close()

    def record_decision(
        self,
        application_id,
        decision,
        reason,
        reviewer
    ):
        """Append a human decision to the audit history."""

        if (
            not isinstance(application_id, str)
            or not application_id.strip()
        ):
            raise ValueError(
                "Application ID is required"
            )

        if decision not in VALID_DECISIONS:
            raise ValueError("Invalid decision")

        if (
            not isinstance(reason, str)
            or not reason.strip()
        ):
            raise ValueError(
                "A decision reason is required"
            )

        if (
            not isinstance(reviewer, str)
            or not reviewer.strip()
        ):
            raise ValueError(
                "Reviewer name is required"
            )

        decided_at = datetime.now(
            timezone.utc
        ).isoformat()

        connection = self.connect()

        try:

            with connection:

                cursor = connection.execute("""
                    INSERT INTO decisions (
                        application_id,
                        decision,
                        reason,
                        reviewer,
                        decided_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    application_id.strip(),
                    decision,
                    reason.strip(),
                    reviewer.strip(),
                    decided_at
                ))

                decision_id = cursor.lastrowid

            return decision_id

        finally:

            connection.close()

    def get_latest_decision(self, application_id):
        """Return the most recent human decision."""

        connection = self.connect()

        try:

            row = connection.execute("""
                SELECT *
                FROM decisions
                WHERE application_id = ?
                ORDER BY id DESC
                LIMIT 1
            """, (
                application_id,
            )).fetchone()

            return dict(row) if row else None

        finally:

            connection.close()

    def get_decision_history(self, application_id):
        """Return all decisions for an application."""

        connection = self.connect()

        try:

            rows = connection.execute("""
                SELECT *
                FROM decisions
                WHERE application_id = ?
                ORDER BY id DESC
            """, (
                application_id,
            )).fetchall()

            return [
                dict(row)
                for row in rows
            ]

        finally:

            connection.close()

    def get_all_latest_decisions(self):
        """Return the latest decision for each application."""

        connection = self.connect()

        try:

            rows = connection.execute("""
                SELECT d.*
                FROM decisions d
                INNER JOIN (
                    SELECT
                        application_id,
                        MAX(id) AS latest_id
                    FROM decisions
                    GROUP BY application_id
                ) latest
                ON d.id = latest.latest_id
                ORDER BY d.application_id
            """).fetchall()

            return [
                dict(row)
                for row in rows
            ]

        finally:

            connection.close()

    def export_decisions(self, output_path):
        """Export the latest human decisions to CSV."""

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        decisions = self.get_all_latest_decisions()

        fields = [
            "application_id",
            "decision",
            "reason",
            "reviewer",
            "decided_at"
        ]

        with output_path.open(
            "w",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields,
                extrasaction="ignore"
            )

            writer.writeheader()
            writer.writerows(decisions)

        return output_path
