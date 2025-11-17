"""
Populate RAGFIN1 database with Western Union data
"""
import sys
sys.path.append('core')
from wu_scraper_v2 import WesternUnionScraperV2
from ragfin1_db import RAGFIN1Database
import json

def populate_database():
    print("🚀 Populating RAGFIN1 Database...")
    print("=" * 50)
    
    # Initialize
    scraper = WesternUnionScraperV2()
    db = RAGFIN1Database("ragfin1_data.db")
    
    # Define corridors to scrape
    corridors = [
        {"origin": "US", "destination": "MX", "amount": 100},
        {"origin": "US", "destination": "MX", "amount": 500},
        {"origin": "US", "destination": "MX", "amount": 1000},
        {"origin": "US", "destination": "VE", "amount": 100},
        {"origin": "US", "destination": "VE", "amount": 500},
        {"origin": "US", "destination": "VE", "amount": 1000},
        {"origin": "US", "destination": "CO", "amount": 100},
        {"origin": "US", "destination": "CO", "amount": 500},
        {"origin": "US", "destination": "CO", "amount": 1000},
        {"origin": "US", "destination": "PE", "amount": 500},
        {"origin": "US", "destination": "BR", "amount": 500},
    ]
    
    print(f"📊 Scraping {len(corridors)} corridors...")
    
    # Get data from scraper
    results = scraper.compare_corridors(corridors)
    
    # Insert into database
    inserted = 0
    for result in results:
        if result.get('success'):
            row_id = db.insert_corridor_data(result)
            inserted += 1
            print(f"✅ {result['origin']} → {result['destination']} () - Row {row_id}")
    
    print("=" * 50)
    print(f"✅ Inserted {inserted} records")
    
    # Show stats
    stats = db.get_stats()
    print(f"📊 Database Stats: {json.dumps(stats, indent=2)}")
    
    # Test a query
    print("\n🔍 Testing query: US → MX latest")
    latest = db.get_latest_corridor("Western Union", "US", "MX")
    print(json.dumps(latest, indent=2))
    
    db.close()
    print("\n✅ Database populated successfully!")
    print(f"📁 Database file: ragfin1_data.db")

if __name__ == "__main__":
    populate_database()
