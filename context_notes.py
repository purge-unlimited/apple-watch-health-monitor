"""Store hand-picked context and review it alongside wearable measurements."""

import argparse
from contextlib import closing
from datetime import date, timedelta

import core


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="Enter a note interactively")
    add.add_argument("date", type=date.fromisoformat)
    commands.add_parser("list", help="List saved notes and IDs")
    delete = commands.add_parser("delete", help="Delete a note by ID")
    delete.add_argument("id", type=int)
    commands.add_parser("report", help="Review the last seven days in this terminal")
    args = parser.parse_args()

    core.init_db()
    with closing(core.get_conn()) as conn, conn:
        if args.command == "add":
            note = input("Context note: ").strip()
            if not note or len(note) > 500 or not note.isprintable():
                parser.error("Enter 1 to 500 printable characters")
            row = conn.execute(
                "INSERT INTO context_notes (date, note) VALUES (?, ?)",
                (args.date.isoformat(), note),
            )
            print(f"Saved note #{row.lastrowid}.")
        elif args.command == "delete":
            row = conn.execute("DELETE FROM context_notes WHERE id = ?", (args.id,))
            print("Note deleted." if row.rowcount else "Note ID not found.")
        elif args.command == "list":
            for note_id, day, note in conn.execute(
                "SELECT id, date, note FROM context_notes ORDER BY date DESC, id DESC"
            ):
                print(f"{day} [note #{note_id}]: {note}")
        else:
            today = date.today()
            notes = conn.execute(
                """SELECT id, date, note FROM context_notes WHERE date BETWEEN ? AND ?
                   ORDER BY date DESC, id DESC LIMIT 10""",
                ((today - timedelta(days=6)).isoformat(), today.isoformat()),
            ).fetchall()
            if not notes:
                print("No context notes in the last seven days.")
                return
            result = core.build_report(context_notes=notes)
            print("Report mode:", "local model" if result["llm"] else "rule-based")
            print(result["report"])


if __name__ == "__main__":
    main()
