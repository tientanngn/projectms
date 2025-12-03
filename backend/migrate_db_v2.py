#!/usr/bin/env python3
"""
Migration script to add new features:
- Project visibility (public/private)
- ProjectMember role (admin/lead/member)
- Progress calculation support
"""

import sqlite3
import os
import sys

def migrate_database():
    # Get database path
    db_path = os.path.join(os.path.dirname(__file__), 'instance', 'projectms.db')
    
    if not os.path.exists(db_path):
        print(f"Database not found at {db_path}")
        print("Please run the application first to create the database.")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check if migration already done
        cursor.execute("PRAGMA table_info(projects)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'visibility' not in columns:
            print("Adding 'visibility' column to projects table...")
            cursor.execute("ALTER TABLE projects ADD COLUMN visibility VARCHAR(20) DEFAULT 'private'")
            # Update existing projects to private
            cursor.execute("UPDATE projects SET visibility = 'private' WHERE visibility IS NULL")
            print("✓ Added visibility column")
        else:
            print("✓ visibility column already exists")
        
        # Check ProjectMember table
        cursor.execute("PRAGMA table_info(project_members)")
        columns = [col[1] for col in cursor.fetchall()]
        
        # Note: SQLite doesn't support ALTER COLUMN, so we need to recreate the table
        # But first check if role column exists and what type it is
        role_col = None
        for col in columns:
            if col[1] == 'role':
                role_col = col
                break
        
        if role_col:
            print("✓ role column already exists")
            # Update role values if needed (from UserRole to ProjectMemberRole)
            # admin -> admin, project-manager -> lead, member -> member
            try:
                cursor.execute("UPDATE project_members SET role = 'lead' WHERE role = 'project-manager'")
                print("✓ Updated role values in project_members (project-manager -> lead)")
            except:
                pass  # Ignore if no project-manager roles exist
        else:
            print("Adding 'role' column to project_members table...")
            try:
                cursor.execute("ALTER TABLE project_members ADD COLUMN role VARCHAR(20) DEFAULT 'member'")
                cursor.execute("UPDATE project_members SET role = 'member' WHERE role IS NULL")
                print("✓ Added role column")
            except sqlite3.OperationalError as e:
                if 'duplicate column' in str(e).lower():
                    print("✓ role column already exists (skipped)")
                else:
                    raise
        
        conn.commit()
        print("\n✅ Migration completed successfully!")
        return True
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Migration failed: {e}")
        return False
    finally:
        conn.close()

if __name__ == '__main__':
    success = migrate_database()
    sys.exit(0 if success else 1)

