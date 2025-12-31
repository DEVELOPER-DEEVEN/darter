"""
Add firebase_uid column and remove password fields

Revision ID: 002_firebase_auth
Revises: 001_initial
Create Date: 2025-12-31
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '002_firebase_auth'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add Firebase authentication fields"""
    # Add firebase_uid column
    op.add_column('users', sa.Column('firebase_uid', sa.String(length=128), nullable=True))
    
    # Create index on firebase_uid
    op.create_index('ix_users_firebase_uid', 'users', ['firebase_uid'], unique=True)
    
    # Make username nullable (Firebase may not provide username)
    op.alter_column('users', 'username',
                    existing_type=sa.String(length=100),
                    nullable=True)
    
    # Remove MFA columns (Firebase handles MFA)
    op.drop_column('users', 'mfa_enabled')
    op.drop_column('users', 'mfa_secret')
    
    # Note: We keep hashed_password column temporarily for migration
    # After all users are migrated to Firebase, you can remove it with another migration


def downgrade() -> None:
    """Revert to password-based authentication"""
    # Add MFA columns back
    op.add_column('users', sa.Column('mfa_enabled', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('users', sa.Column('mfa_secret', sa.String(length=32), nullable=True))
    
    # Make username required again
    op.alter_column('users', 'username',
                    existing_type=sa.String(length=100),
                    nullable=False)
    
    # Drop firebase_uid index and column
    op.drop_index('ix_users_firebase_uid', table_name='users')
    op.drop_column('users', 'firebase_uid')
