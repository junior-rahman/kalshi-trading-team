#!/usr/bin/env python3
"""
Migration creation script for Sentient Alpha Supabase migrations.
Scaffolds migrations with timestamp and rollback safety.
"""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path


MIGRATIONS_DIR = Path("engine/migrations")


MIGRATION_TEMPLATE = """-- Migration: {description}
-- For: Sentient Alpha - Ghost Engine
-- Date: {date}
-- Author: {author}

-- ============================================
-- UP MIGRATION
-- ============================================

-- Add your migration here
-- Example: Create table
-- CREATE TABLE IF NOT EXISTS public.{table_name} (
--     id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
--     name TEXT NOT NULL,
--     created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
--     updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
-- );

-- Example: Add column
-- ALTER TABLE public.existing_table
-- ADD COLUMN IF NOT EXISTS new_column TEXT;

-- Example: Create index
-- CREATE INDEX IF NOT EXISTS idx_table_column ON public.table_name(column);

-- Example: Enable RLS
-- ALTER TABLE public.{table_name} ENABLE ROW LEVEL SECURITY;
--
-- CREATE POLICY "Enable all operations for authenticated users" ON public.{table_name}
--     FOR ALL USING (auth.role() = 'authenticated');

-- ============================================
-- DOWN MIGRATION (Rollback)
-- ============================================

-- Add rollback statements here (commented out for safety)
-- Uncomment and run manually if rollback needed

-- Example: Drop table
-- DROP TABLE IF EXISTS public.{table_name};

-- Example: Drop column
-- ALTER TABLE public.existing_table
-- DROP COLUMN IF EXISTS new_column;

-- Example: Drop index
-- DROP INDEX IF EXISTS idx_table_column;

-- Example: Disable RLS
-- ALTER TABLE public.{table_name} DISABLE ROW LEVEL SECURITY;

-- ============================================
-- TRIGGERS (Optional)
-- ============================================

-- Function to auto-update updated_at timestamp
-- CREATE OR REPLACE FUNCTION update_updated_at_column()
-- RETURNS TRIGGER AS $$
-- BEGIN
--     NEW.updated_at = NOW();
--     RETURN NEW;
-- END;
-- $$ language 'plpgsql';
--
-- DROP TRIGGER IF EXISTS update_{table_name}_updated_at ON public.{table_name};
-- CREATE TRIGGER update_{table_name}_updated_at
--     BEFORE UPDATE ON public.{table_name}
--     FOR EACH ROW
--     EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- COMMENTS (Optional)
-- ============================================

-- COMMENT ON TABLE public.{table_name} IS 'Description of table purpose';
"""


def to_snake_case(name: str) -> str:
    """Convert description to snake_case."""
    # Replace hyphens and spaces with underscores
    name = re.sub(r'[-\s]+', '_', name)
    # Remove non-alphanumeric characters except underscores
    name = re.sub(r'[^\w_]', '', name)
    # Convert to lowercase
    return name.lower().strip('_')


def get_next_migration_number() -> int:
    """Get the next migration number based on existing files."""
    if not MIGRATIONS_DIR.exists():
        return 1

    existing = list(MIGRATIONS_DIR.glob("*.sql"))
    if not existing:
        return 1

    max_num = 0
    for file in existing:
        match = re.match(r'^(\d+)_', file.name)
        if match:
            max_num = max(max_num, int(match.group(1)))

    return max_num + 1


def extract_table_name(description: str) -> str:
    """Extract probable table name from description."""
    # Common patterns
    patterns = [
        r'create[_\s]?table[_\s]?([\w_]+)',
        r'add[_\s]?([\w_]+)[_\s]?table',
        r'create[_\s]?([\w_]+)',
    ]

    desc_lower = description.lower()
    for pattern in patterns:
        match = re.search(pattern, desc_lower)
        if match:
            return match.group(1)

    # Default: use description as table name
    return to_snake_case(description)


def create_migration(description: str, author: str = "developer") -> Path:
    """Create a new migration file."""
    # Ensure migrations directory exists
    MIGRATIONS_DIR.mkdir(parents=True, exist_ok=True)

    # Get migration number and format filename
    number = get_next_migration_number()
    safe_description = to_snake_case(description)
    filename = f"{number:03d}_{safe_description}.sql"
    filepath = MIGRATIONS_DIR / filename

    # Check if file already exists
    if filepath.exists():
        print(f"Error: Migration file already exists: {filepath}")
        sys.exit(1)

    # Generate content
    table_name = extract_table_name(description)
    date = datetime.now().strftime("%Y-%m-%d")

    content = MIGRATION_TEMPLATE.format(
        description=description.replace('_', ' ').title(),
        date=date,
        author=author,
        table_name=table_name,
    )

    # Write file
    filepath.write_text(content, encoding='utf-8')

    return filepath


def list_migrations() -> None:
    """List all existing migrations."""
    if not MIGRATIONS_DIR.exists():
        print("No migrations directory found.")
        return

    migrations = sorted(MIGRATIONS_DIR.glob("*.sql"))

    if not migrations:
        print("No migrations found.")
        return

    print(f"\nExisting Migrations ({len(migrations)} total):")
    print("=" * 60)

    for migration in migrations:
        # Extract number and description
        match = re.match(r'^(\d+)_(.+)\.sql$', migration.name)
        if match:
            num = match.group(1)
            desc = match.group(2).replace('_', ' ').title()
            print(f"  [{num}] {desc}")
        else:
            print(f"  {migration.name}")

    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="Create Supabase migrations for Sentient Alpha"
    )
    parser.add_argument(
        "description",
        nargs="?",
        help="Migration description (e.g., 'add_user_preferences', 'create_trade_history')",
    )
    parser.add_argument(
        "--author",
        default="developer",
        help="Author name for migration header",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List existing migrations",
    )

    args = parser.parse_args()

    if args.list:
        list_migrations()
        return

    if not args.description:
        parser.print_help()
        print("\nError: description is required (unless using --list)")
        sys.exit(1)

    # Validate description
    if not re.match(r'^[\w\s-]+$', args.description):
        print("Error: Description should only contain letters, numbers, spaces, hyphens, and underscores")
        sys.exit(1)

    # Create migration
    filepath = create_migration(args.description, args.author)

    print(f"\n✓ Created migration: {filepath}")
    print(f"\nNext steps:")
    print(f"  1. Edit the file to add your migration SQL")
    print(f"  2. Review the rollback section")
    print(f"  3. Apply to Supabase:")
    print(f"     - Use Supabase Dashboard SQL Editor, or")
    print(f"     - Run: psql $DATABASE_URL -f {filepath}")


if __name__ == "__main__":
    main()
