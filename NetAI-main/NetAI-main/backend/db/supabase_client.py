from supabase import Client, create_client

from config import REAL_SUPABASE, SUPABASE_SERVICE_KEY, SUPABASE_URL

sb: Client | None = None
if REAL_SUPABASE:
    sb = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)