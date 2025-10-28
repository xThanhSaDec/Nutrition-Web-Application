from __future__ import annotations
import os
import uuid
from datetime import date
from typing import Any, Dict, Optional

from supabase import create_client, Client

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "food-uploads")


class SupabaseService:
    def __init__(self) -> None:
        if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
            raise RuntimeError("Missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY")
        self.client: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

    # Profiles
    def get_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        res = self.client.table('profiles').select('*').eq('user_id', user_id).maybe_single().execute()
        return res.data

    def upsert_profile(self, user_id: str, fields: Dict[str, Any]) -> Dict[str, Any]:
        payload = {"user_id": user_id, **fields}
        res = self.client.table('profiles').upsert(payload, on_conflict='user_id').select('*').maybe_single().execute()
        return res.data or payload

    # Logs
    def insert_food_log(self, record: Dict[str, Any]) -> Dict[str, Any]:
        res = self.client.table('food_logs').insert(record).select('*').maybe_single().execute()
        return res.data or record

    def get_food_logs_by_day(self, user_id: str, d: date):
        start = f"{d.isoformat()}T00:00:00"
        end = f"{d.isoformat()}T23:59:59.999"
        res = (self.client.table('food_logs').select('*')
               .eq('user_id', user_id).gte('created_at', start).lte('created_at', end).order('created_at', desc=False).execute())
        return res.data or []

    # Daily summaries
    def upsert_daily_summary(self, record: Dict[str, Any]) -> Dict[str, Any]:
        res = self.client.table('daily_summaries').upsert(record, on_conflict='user_id,day').select('*').maybe_single().execute()
        return res.data or record

    # Storage
    def upload_image(self, user_id: str, content: bytes, filename: str) -> str:
        ext = (os.path.splitext(filename)[1] or '.jpg').lower()
        key = f"{user_id}/{uuid.uuid4().hex}{ext}"
        self.client.storage.from_(SUPABASE_BUCKET).upload(path=key, file=content, file_options={"contentType": "image/jpeg", "upsert": True})
        return self.client.storage.from_(SUPABASE_BUCKET).get_public_url(key).get('publicUrl')


_singleton: Optional[SupabaseService] = None

def get_supabase_service() -> SupabaseService:
    global _singleton
    if _singleton is None:
        _singleton = SupabaseService()
    return _singleton
