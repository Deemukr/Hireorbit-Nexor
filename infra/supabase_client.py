import os
from supabase import create_client, Client
import logging

logger = logging.getLogger(__name__)

class SupabaseManager:
    """Manager for Supabase interactions with RLS support."""
    
    def __init__(self):
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")
        
        if not url or not key:
            logger.warning("Supabase credentials missing. Persistent storage will be disabled.")
            self.client = None
        else:
            try:
                self.client: Client = create_client(url, key)
                logger.info("Connected to Supabase successfully.")
            except Exception as e:
                logger.error(f"Supabase connection failed: {e}")
                self.client = None

    def insert(self, table: str, data: dict):
        if not self.client: return None
        return self.client.table(table).insert(data).execute()

    def update(self, table: str, filters: dict, data: dict):
        if not self.client: return None
        return self.client.table(table).update(data).match(filters).execute()

    def query(self, table: str, filters: dict = None):
        if not self.client: return []
        q = self.client.table(table).select("*")
        if filters:
            for k, v in filters.items():
                q = q.eq(k, v)
        return q.execute().data
