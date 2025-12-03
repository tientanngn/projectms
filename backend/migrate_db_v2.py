#!/usr/bin/env python3
"""
Database Migration Script v2
Adds: visibility, project member roles, progress tracking
"""
import sqlite3
import os
import sys

def migrate_database():
    """Migrate database to add new features"""
    db_path = os.path.join(os.path.dirname(__file__), 'instance', 'projectms.db')
    
    if not os.path.exists(db_path):
        print(f"Database not found at {db_path}")
        print("Please run the application first to create the database.")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check if migration already done
        cursor.execute("PRAGMA table_info(projects)")
        columns = [col[1] for col in cursor.fetchall()]
        
        # Add visibility column to projects if not exists
        if 'visibility' not in columns:
            print("Adding visibility column to projects table...")
            cursor.execute("ALTER TABLE projects ADD COLUMN visibility VARCHAR(20) DEFAULT 'PRIVATE'")
            # Update existing projects to PRIVATE (uppercase)
            cursor.execute("UPDATE projects SET visibility = 'PRIVATE' WHERE visibility IS NULL")
            print("✓ Added visibility column")
        else:
            print("✓ visibility column already exists")
            # Fix existing lowercase values to uppercase
            print("Fixing visibility values (converting lowercase to uppercase)...")
            cursor.execute("UPDATE projects SET visibility = 'PRIVATE' WHERE visibility = 'private'")
            cursor.execute("UPDATE projects SET visibility = 'PUBLIC' WHERE visibility = 'public'")
            print("✓ Fixed visibility values")
        
        # Check project_members table
        cursor.execute("PRAGMA table_info(project_members)")
        member_columns = [col[1] for col in cursor.fetchall()]
        
        # Update role column to use ProjectMemberRole enum values
        if 'role' in member_columns:
            print("Updating project_members role values...")
            # Map old UserRole values to new ProjectMemberRole values
            cursor.execute("UPDATE project_members SET role = 'member' WHERE role = 'member' OR role IS NULL")
            cursor.execute("UPDATE project_members SET role = 'lead' WHERE role = 'project-manager'")
            cursor.execute("UPDATE project_members SET role = 'admin' WHERE role = 'admin'")
            print("✓ Updated role values")
        else:
            print("Adding role column to project_members table...")
            cursor.execute("ALTER TABLE project_members ADD COLUMN role VARCHAR(20) DEFAULT 'member'")
            print("✓ Added role column")
        
        conn.commit()
        print("\n✅ Migration completed successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Migration failed: {e}")
        sys.exit(1)
    finally:
        conn.close()

if __name__ == '__main__':
    migrate_database()

