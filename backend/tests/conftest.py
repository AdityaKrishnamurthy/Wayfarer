import os
import tempfile

# Point the app at a throwaway database before any app module is imported,
# so test runs never write trips into the developer's wayfarer.db.
_test_db_dir = tempfile.mkdtemp(prefix="wayfarer-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_test_db_dir, 'test.db')}"

# Tests must not pick up real provider credentials from backend/.env
for _key in ("SERPAPI_API_KEY", "DUFFEL_ACCESS_TOKEN", "HOTELBEDS_API_KEY", "HOTELBEDS_SECRET", "ACTIVITIES_API_KEY"):
    os.environ[_key] = ""
