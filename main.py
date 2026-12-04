from core.database import get_connection, init_db
from interface.app import InvestorProApp


def main() -> None:
    conn = get_connection()
    init_db(conn)
    conn.close()

    app = InvestorProApp()
    app.mainloop()


if __name__ == "__main__":
    main()