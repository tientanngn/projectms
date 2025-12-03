"""
Database migration script to add new columns to existing tables
Run this once to update your existing database schema

Usage:
    cd backend
    source ../venv/bin/activate  # or activate your venv
    python migrate_db.py
"""
import sqlite3
import os
import sys

def migrate_database():
    """Add new columns to existing tables"""
    # Check multiple possible locations
    possible_paths = [
        'projectms.db',
        'instance/projectms.db',
        '../instance/projectms.db'
    ]
    
    db_path = None
    for path in possible_paths:
        if os.path.exists(path):
            db_path = path
            break
    
    if not db_path:
        print("Database file not found in common locations.")
        print("Just restart the app and it will create the database with the new schema.")
        return
    
    print(f"Found database at: {db_path}")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("Starting database migration...")
        
        # Get existing columns
        cursor.execute("PRAGMA table_info(users)")
        user_columns = [row[1] for row in cursor.fetchall()]
        
        # Add new columns to users table if they don't exist
        if 'name' not in user_columns:
            print("Adding 'name' column to users table...")
            cursor.execute("ALTER TABLE users ADD COLUMN name VARCHAR(100)")
            print("✓ Added 'name' column")
        
        if 'avatar' not in user_columns:
            print("Adding 'avatar' column to users table...")
            cursor.execute("ALTER TABLE users ADD COLUMN avatar VARCHAR(500)")
            print("✓ Added 'avatar' column")
        
        if 'timezone' not in user_columns:
            print("Adding 'timezone' column to users table...")
            cursor.execute("ALTER TABLE users ADD COLUMN timezone VARCHAR(50) DEFAULT 'UTC'")
            print("✓ Added 'timezone' column")
        
        if 'role' not in user_columns:
            print("Adding 'role' column to users table...")
            # SQLite doesn't support ENUM, so we'll use VARCHAR
            cursor.execute("ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'member'")
            print("✓ Added 'role' column")
        
        # Check existing tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        existing_tables = [row[0] for row in cursor.fetchall()]
        
        # Create project_members table if it doesn't exist
        if 'project_members' not in existing_tables:
            print("Creating 'project_members' table...")
            cursor.execute("""
                CREATE TABLE project_members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    role VARCHAR(20) DEFAULT 'member',
                    joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (project_id) REFERENCES projects(id),
                    FOREIGN KEY (user_id) REFERENCES users(id),
                    UNIQUE(project_id, user_id)
                )
            """)
            print("✓ Created 'project_members' table")
        
        # Create task_assignees table if it doesn't exist
        if 'task_assignees' not in existing_tables:
            print("Creating 'task_assignees' table...")
            cursor.execute("""
                CREATE TABLE task_assignees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    assigned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (task_id) REFERENCES tasks(id),
                    FOREIGN KEY (user_id) REFERENCES users(id),
                    UNIQUE(task_id, user_id)
                )
            """)
            print("✓ Created 'task_assignees' table")
        
        # Create activity_logs table if it doesn't exist
        if 'activity_logs' not in existing_tables:
            print("Creating 'activity_logs' table...")
            cursor.execute("""
                CREATE TABLE activity_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    task_id INTEGER,
                    project_id INTEGER,
                    action VARCHAR(50) NOT NULL,
                    activity_metadata TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id),
                    FOREIGN KEY (task_id) REFERENCES tasks(id),
                    FOREIGN KEY (project_id) REFERENCES projects(id)
                )
            """)
            print("✓ Created 'activity_logs' table")
        
        conn.commit()
        conn.close()
        
        print("\n✅ Database migration completed successfully!")
        print("You can now use the application with all new features.")
        
    except Exception as e:
        print(f"\n❌ Migration failed: {str(e)}")
        print("\nAlternative: Delete the database and let the app create a fresh one:")
        print("  rm backend/projectms.db")
        print("  python app.py")
        sys.exit(1)

if __name__ == '__main__':
    migrate_database()
