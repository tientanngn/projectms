#!/usr/bin/env python3
"""
Script to create or update admin account
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from models import db, User, UserRole

def create_admin():
    """Create or update admin account"""
    app = create_app()
    
    with app.app_context():
        # Check if admin exists by email
        admin = User.query.filter_by(email='admin@projectms.com').first()
        
        if not admin:
            # Check by username
            admin = User.query.filter_by(username='admin').first()
        
        if admin:
            print(f"Found existing admin account (ID: {admin.id})")
            print(f"  Username: {admin.username}")
            print(f"  Email: {admin.email}")
            print(f"  Role: {admin.role}")
            print(f"  Is Active: {admin.is_active}")
            
            # Update to ensure it's admin
            admin.role = UserRole.ADMIN
            admin.is_active = True
            admin.set_password('admin123')
            
            # Update email if different
            if admin.email != 'admin@projectms.com':
                print(f"  Updating email from {admin.email} to admin@projectms.com")
                admin.email = 'admin@projectms.com'
            
            db.session.commit()
            print("\n✓ Admin account updated!")
            print("  Password reset to: admin123")
        else:
            # Create new admin
            admin = User(
                username='admin',
                email='admin@projectms.com',
                name='Administrator',
                role=UserRole.ADMIN,
                is_active=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("✓ Created new admin account!")
        
        print("\n" + "="*50)
        print("ADMIN ACCOUNT CREDENTIALS:")
        print("="*50)
        print(f"  Email:    {admin.email}")
        print(f"  Username: {admin.username}")
        print(f"  Password: admin123")
        print(f"  Role:     {admin.role.value}")
        print("="*50)
        
        # Verify the account
        print("\nVerifying account...")
        if admin.check_password('admin123'):
            print("✓ Password verification: OK")
        else:
            print("✗ Password verification: FAILED")
        
        if admin.role == UserRole.ADMIN:
            print("✓ Role verification: OK (ADMIN)")
        else:
            print(f"✗ Role verification: FAILED (Current: {admin.role})")
        
        if admin.is_active:
            print("✓ Account status: ACTIVE")
        else:
            print("✗ Account status: INACTIVE")

if __name__ == '__main__':
    create_admin()

