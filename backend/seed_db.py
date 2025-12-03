#!/usr/bin/env python3
"""
Database Seeding Script
Creates admin and regular user accounts
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from models import db, User, UserRole

def seed_database():
    """Seed database with admin and user accounts"""
    app = create_app()
    
    with app.app_context():
        # Check if admin already exists
        admin = User.query.filter_by(email='admin@projectms.com').first()
        if admin:
            print("Admin account already exists. Skipping...")
        else:
            # Also check by username
            admin = User.query.filter_by(username='admin').first()
            if admin:
                print("Admin username already exists. Skipping...")
            else:
                admin = User(
                    username='admin',
                    email='admin@projectms.com',
                    name='Administrator',
                    role=UserRole.ADMIN
                )
                admin.set_password('admin123')
                db.session.add(admin)
                print("✓ Created admin account: admin@projectms.com / admin123")
        
        # Check if user already exists
        user = User.query.filter_by(email='user@projectms.com').first()
        if user:
            print("User account already exists. Skipping...")
        else:
            # Also check by username
            user = User.query.filter_by(username='user').first()
            if user:
                print("User username already exists. Skipping...")
            else:
                user = User(
                    username='user',
                    email='user@projectms.com',
                    name='Regular User',
                    role=UserRole.MEMBER
                )
                user.set_password('user123')
                db.session.add(user)
                print("✓ Created user account: user@projectms.com / user123")
        
        try:
            db.session.commit()
            print("\n✅ Database seeded successfully!")
            print("\nLogin credentials:")
            print("  Admin: admin@projectms.com / admin123")
            print("  User:  user@projectms.com / user123")
        except Exception as e:
            db.session.rollback()
            print(f"\n❌ Error seeding database: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

if __name__ == '__main__':
    seed_database()

