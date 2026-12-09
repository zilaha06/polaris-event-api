import pyodbc

SERVER = r".\SQLEXPRESS"
DATABASE = "PolarisEventsDB"
DRIVER = "{ODBC Driver 17 for SQL Server}"

CONN_STR = (
    f"DRIVER={DRIVER};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def get_db():
    return pyodbc.connect(CONN_STR, autocommit=False)


def init_db():
    conn = get_db()
    cursor = conn.cursor()
    try:
        # 1. Tədbirlər cədvəli
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='events' AND xtype='U')
            CREATE TABLE events (
                id INT IDENTITY(1,1) PRIMARY KEY,
                name NVARCHAR(255) NOT NULL,
                event_date DATETIME2 NOT NULL,
                capacity INT NOT NULL CHECK (capacity > 0)
            )
        """)

        # 2. Qeydiyyatlar cədvəli
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='registrations' AND xtype='U')
            CREATE TABLE registrations (
                id INT IDENTITY(1,1) PRIMARY KEY,
                event_id INT NOT NULL,
                name NVARCHAR(255) NOT NULL,
                email NVARCHAR(255) NOT NULL,
                CONSTRAINT FK_Event_Registration FOREIGN KEY (event_id)
                    REFERENCES events(id) ON DELETE CASCADE,
                CONSTRAINT UQ_Event_Email UNIQUE (event_id, email)
            )
        """)
        conn.commit()
        print("Baza ve cedveller ugurla yaradildi!")
    finally:
        cursor.close()
        conn.close()