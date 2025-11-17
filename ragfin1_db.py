"""
Simple SQLite database for RAGFIN1
Stores provider data, corridors, fees, rates
"""
import sqlite3
from typing import Dict, List, Optional
from datetime import datetime
import json

class RAGFIN1Database:
    def __init__(self, db_path: str = "ragfin1_data.db"):
        self.db_path = db_path
        self.conn = None
        self._init_database()
    
    def _init_database(self):
        """Initialize database with tables"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        cursor = self.conn.cursor()
        
        # Corridors table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS corridors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                send_amount REAL NOT NULL,
                fee REAL NOT NULL,
                exchange_rate REAL NOT NULL,
                total_cost REAL NOT NULL,
                recipient_receives REAL NOT NULL,
                estimated_delivery TEXT,
                delivery_method TEXT,
                timestamp TEXT NOT NULL,
                data_source TEXT,
                note TEXT
            )
        """)
        
        # Create index for faster queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_corridor 
            ON corridors(provider, origin, destination, timestamp)
        """)
        
        self.conn.commit()
    
    def insert_corridor_data(self, data: Dict) -> int:
        """Insert corridor data and return row id"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT INTO corridors (
                provider, origin, destination, send_amount, fee,
                exchange_rate, total_cost, recipient_receives,
                estimated_delivery, delivery_method, timestamp,
                data_source, note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get('provider'),
            data.get('origin'),
            data.get('destination'),
            data.get('send_amount'),
            data.get('fee'),
            data.get('exchange_rate'),
            data.get('total_cost'),
            data.get('recipient_receives'),
            data.get('estimated_delivery'),
            data.get('delivery_method'),
            data.get('timestamp'),
            data.get('data_source'),
            data.get('note')
        ))
        
        self.conn.commit()
        return cursor.lastrowid
    
    def get_latest_corridor(
        self,
        provider: str,
        origin: str,
        destination: str
    ) -> Optional[Dict]:
        """Get most recent data for a corridor"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT * FROM corridors
            WHERE provider = ? AND origin = ? AND destination = ?
            ORDER BY timestamp DESC
            LIMIT 1
        """, (provider, origin, destination))
        
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_corridor_history(
        self,
        provider: str,
        origin: str,
        destination: str,
        limit: int = 10
    ) -> List[Dict]:
        """Get historical data for a corridor"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT * FROM corridors
            WHERE provider = ? AND origin = ? AND destination = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (provider, origin, destination, limit))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def compare_providers(
        self,
        origin: str,
        destination: str,
        amount: float
    ) -> List[Dict]:
        """Get latest data from all providers for a corridor"""
        cursor = self.conn.cursor()
        
        # Get most recent entry for each provider
        cursor.execute("""
            SELECT DISTINCT provider FROM corridors
            WHERE origin = ? AND destination = ?
        """, (origin, destination))
        
        providers = [row[0] for row in cursor.fetchall()]
        
        results = []
        for provider in providers:
            data = self.get_latest_corridor(provider, origin, destination)
            if data:
                results.append(data)
        
        return results
    
    def get_stats(self) -> Dict:
        """Get database statistics"""
        cursor = self.conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM corridors")
        total_records = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(DISTINCT provider) FROM corridors")
        total_providers = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(DISTINCT origin || '-' || destination) 
            FROM corridors
        """)
        total_corridors = cursor.fetchone()[0]
        
        return {
            "total_records": total_records,
            "total_providers": total_providers,
            "total_corridors": total_corridors,
            "database_path": self.db_path
        }
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


def test_database():
    """Test database functionality"""
    db = RAGFIN1Database("test_ragfin1.db")
    
    print("📊 Testing Database...")
    print("=" * 50)
    
    # Insert test data
    test_data = {
        "provider": "Western Union",
        "origin": "US",
        "destination": "MX",
        "send_amount": 500.0,
        "fee": 12.0,
        "exchange_rate": 20.15,
        "total_cost": 512.0,
        "recipient_receives": 10075.0,
        "estimated_delivery": "Minutes",
        "delivery_method": "Cash pickup",
        "timestamp": datetime.now().isoformat(),
        "data_source": "test",
        "note": "Test data"
    }
    
    row_id = db.insert_corridor_data(test_data)
    print(f"✅ Inserted row {row_id}")
    
    # Get latest
    latest = db.get_latest_corridor("Western Union", "US", "MX")
    print(f"✅ Retrieved latest: {json.dumps(latest, indent=2)}")
    
    # Get stats
    stats = db.get_stats()
    print(f"✅ Stats: {json.dumps(stats, indent=2)}")
    
    db.close()
    print("✅ Database test complete")


if __name__ == "__main__":
    test_database()
