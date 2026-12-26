import sqlite3

def add_columns():
    conn = sqlite3.connect('local.db')
    c = conn.cursor()
    
    columns = [
        "ALTER TABLE practitioners ADD COLUMN profile_picture_url VARCHAR(500)",
        "ALTER TABLE practitioners ADD COLUMN gender VARCHAR(50)",
        "ALTER TABLE practitioners ADD COLUMN languages VARCHAR(500)",
        "ALTER TABLE practitioners ADD COLUMN consultation_fee INTEGER DEFAULT 0 NOT NULL",
        "ALTER TABLE practitioners ADD COLUMN consultation_modes VARCHAR(100)",
        "ALTER TABLE practitioners ADD COLUMN bio VARCHAR(1000)",
        "ALTER TABLE practitioners ADD COLUMN online_status VARCHAR(20) DEFAULT 'offline' NOT NULL",
        "ALTER TABLE practitioners ADD COLUMN avg_rating FLOAT DEFAULT 0.0 NOT NULL",
        "ALTER TABLE practitioners ADD COLUMN total_reviews INTEGER DEFAULT 0 NOT NULL",
        "ALTER TABLE practitioners ADD COLUMN total_consultations INTEGER DEFAULT 0 NOT NULL",
        "ALTER TABLE practitioners ADD COLUMN estimated_wait_minutes INTEGER DEFAULT 0 NOT NULL"
    ]
    
    for query in columns:
        try:
            c.execute(query)
            print(f"Executed: {query}")
        except sqlite3.OperationalError as e:
            print(f"Skipped (likely already exists): {query} - {e}")
            
    conn.commit()
    conn.close()
    print("Done")

if __name__ == '__main__':
    add_columns()
