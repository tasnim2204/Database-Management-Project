from datetime import datetime
from decimal import Decimal
import math
from typing import Any, Optional
from psycopg2.pool import SimpleConnectionPool
from config.dbconfig import POOL_CONFIG, PG_DB_CONFIG
from psycopg2.extras import DictCursor
import json

class LocationPingDAO:
    def __init__(self) -> None:
        #Connection pools serve to create several connections to the DB
        #This makes the app faster because creating connections is
        #expensive. With the pool, you recycle existing connections
        self.pool = SimpleConnectionPool(POOL_CONFIG["minconn"],
                                         POOL_CONFIG["maxconn"],
                                         **PG_DB_CONFIG)

    def create_location_ping(self, new_ping_data: dict[str,Any]) -> dict:
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory=DictCursor)    
            query = """
            insert into location_ping(vehicle_id, ts, geom, speed_kph, heading_deg)
            values (%(vehicle_id)s, %(ts)s, ST_SetSRID(ST_GeomFromGeoJSON(%(geom)s), 4326), %(speed_kph)s, %(heading_deg)s)
            returning ping_id, vehicle_id, ts, ST_AsGeoJSON(geom)::json AS geom, speed_kph, heading_deg""" 
            
            params = dict(new_ping_data)
            params["geom"] = json.dumps(params["geom"]) 
            
            cur.execute(query, params)
            result = dict(cur.fetchone()) #type: ignore
            conn.commit()
            return result
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()
            self.pool.putconn(conn)

    def get_all_pings(self, limit: int, offset: int, vehicle_id: Optional[int]=None, from_ts: Optional[datetime]=None, to_ts: Optional[datetime]=None, bbox: Optional[dict]=None) -> dict:
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory=DictCursor)
            where_conditions = []
            params: dict[str, Any] = {"limit": limit, "offset": offset}

            if vehicle_id is not None:
                where_conditions.append("vehicle_id = %(vehicle_id)s")
                params["vehicle_id"] = vehicle_id
            if from_ts is not None:
                where_conditions.append("ts >= %(from_ts)s")
                params["from_ts"] = from_ts
            if to_ts is not None:
                where_conditions.append("ts <= %(to_ts)s")
                params["to_ts"] = to_ts

            if bbox is not None:
                where_conditions.append("ST_Intersects(geom, ST_MakeEnvelope(%(min_lon)s, %(min_lat)s, %(max_lon)s, %(max_lat)s, 4326))")
                params.update(bbox)

            full_sql = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""
                    
            count_query = f"""
            SELECT COUNT(*) AS result
            FROM location_ping
            {full_sql}"""  
                    
            cur.execute(count_query, params)
            result = cur.fetchone()['result'] #type: ignore
                    
            query = f"""
            SELECT ping_id, vehicle_id, ts, speed_kph, heading_deg
            FROM location_ping
            {full_sql}
            ORDER BY ping_id
            LIMIT %(limit)s OFFSET %(offset)s"""
        
            cur.execute(query, params)
            results = [dict(row) for row in cur.fetchall()]
                                
            return {"items": results, "limit": limit, "offset": offset, "count": result}
        finally:
            cur.close()
            self.pool.putconn(conn)

    def get_ping_by_id(self, ping_id: int) -> dict:
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory=DictCursor)

            params: dict[str, Any] = {"ping_id": ping_id}
            
            
            query = """
            SELECT ping_id, vehicle_id, ts,
            ST_AsGeoJSON(geom)::json AS geom, speed_kph, heading_deg
            FROM location_ping
            WHERE ping_id = %(ping_id)s"""
                        
            cur.execute(query, params)
            result = cur.fetchone()
            if result is None:
                return None #type: ignore
            return dict(result)
        finally:
            cur.close()
            self.pool.putconn(conn)

    def update_location_ping(self, ping_id: int, new_ping_data: dict[str, Any]) -> dict:
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory=DictCursor)
            fields = []
            params = dict(new_ping_data)
            for field in new_ping_data.keys():
                if field == "geom":
                    fields.append("geom = ST_SetSRID(ST_GeomFromGeoJSON(%(geom)s), 4326)")
                    params["geom"] = json.dumps(new_ping_data["geom"])
                else:
                    fields.append(f"{field} = %({field})s")
            set_sql = ", ".join(fields)
            params["ping_id"] = ping_id

            query = f"""
            UPDATE location_ping
            SET {set_sql}
            WHERE ping_id = %(ping_id)s
            RETURNING ping_id, vehicle_id, ts, ST_AsGeoJSON(geom)::json AS geom, speed_kph, heading_deg"""

            cur.execute(query, params)
            result = cur.fetchone()
            if result is None:
                return None #type: ignore

            conn.commit()
            return dict(result)
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()
            self.pool.putconn(conn)

    def delete_location_ping(self, ping_id: int):
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory=DictCursor)
            query = """
            DELETE FROM location_ping
            WHERE ping_id = %s
            RETURNING ping_id"""

            cur.execute(query, (ping_id,))
            result = cur.fetchone()
            if result is None:
                return None  #type: ignore
            
            conn.commit()
            return dict(result)
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()
            self.pool.putconn(conn)

    def get_pings_by_vehicle(self, vehicle_id: int, limit: int, offset: int, from_ts: Optional[datetime]=None, to_ts: Optional[datetime]=None) -> dict:
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory=DictCursor)
            where_conditions = []
            params: dict[str, Any] = {"limit": limit, "offset": offset}
        
            if vehicle_id:
                where_conditions.append("vehicle_id = %(vehicle_id)s")
                params["vehicle_id"] = vehicle_id
        
            if from_ts is not None:
                where_conditions.append("ts >= %(from_ts)s")
                params["from_ts"] = from_ts
            if to_ts is not None:
                where_conditions.append("ts <= %(to_ts)s")
                params["to_ts"] = to_ts
                    
            full_sql = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""
            count_query = f"""
            SELECT COUNT(*) AS result
            FROM location_ping
            {full_sql}"""  
                                
            cur.execute(count_query, params)
            result = cur.fetchone()['result'] #type: ignore
        
            query = f"""
            SELECT ping_id, vehicle_id, ts, 
            ST_AsGeoJSON(geom)::json AS geom, speed_kph, heading_deg
            FROM location_ping
            {full_sql}
            ORDER BY ping_id
            LIMIT %(limit)s OFFSET %(offset)s"""
                    
            cur.execute(query, params)
            results = [dict(row) for row in cur.fetchall()]
            if results is None:
                return None #type: ignore
            
            return {"vehicle_id": vehicle_id, "items": results, "limit": limit, "offset": offset, "count": result}
        finally:
            cur.close()
            self.pool.putconn(conn)

    # ---------- HELPER FUNCTIONS -----------
    def vehicle_exists(self, vehicle_id: int) -> bool:
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory=DictCursor)

            query = """
            SELECT 1
            FROM vehicle
            WHERE vehicle_id = %s"""

            cur.execute(query, (vehicle_id,))
            result = cur.fetchone()
            return result is not None
        finally:
            cur.close()
            self.pool.putconn(conn)
    
    # ---------- HELPER FUNCTIONS -----------
    def location_exists(self, ping_id: int) -> bool:
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory=DictCursor)

            query = """
            SELECT 1
            FROM location_ping
            WHERE ping_id = %s"""

            cur.execute(query, (ping_id,))
            result = cur.fetchone()
            return result is not None
        finally:
            cur.close()
            self.pool.putconn(conn)

    # ---------- PHASE III FUNCTIONS ----------
    def get_pings_daily_counts(self, from_ts: Optional[str]=None, to_ts:Optional[str]=None):
        conn = self.pool.getconn()
        params: dict[str, Any] = {"from_ts": from_ts, "to_ts":to_ts}
        try:
            cur = conn.cursor(cursor_factory=DictCursor)
            query = """
            SELECT date_trunc('day', ts)::date AS day,
            COUNT(*) AS count
            FROM location_ping
            WHERE (%(from_ts)s IS NULL OR ts >= %(from_ts)s)
            AND (%(to_ts)s IS NULL OR ts <= %(to_ts)s)
            GROUP BY day
            ORDER BY day ASC;"""

            cur.execute(query, params)

            return [dict(row) for row in cur.fetchall()]
        finally:
            cur.close()
            self.pool.putconn(conn)

    def get_location_pings_with_geom(self, vehicle_id: Optional[int]=None, from_ts: Optional[str]=None, to_ts: Optional[str]=None, bbox: Optional[dict]=None):
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory=DictCursor)
            where_conditions = []
            params: dict[str, Any] = {"vehicle_id": vehicle_id, "from_ts": from_ts, "to_ts":to_ts}

            if vehicle_id is not None:
                where_conditions.append("vehicle_id = %(vehicle_id)s")
                params["vehicle_id"] = vehicle_id
            if from_ts is not None:
                where_conditions.append("ts >= %(from_ts)s")
                params["from_ts"] = from_ts
            if to_ts is not None:
                where_conditions.append("ts <= %(to_ts)s")
                params["to_ts"] = to_ts

            full_sql = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""
                    
            count_query = f"""
            SELECT COUNT(*) AS result
            FROM location_ping
            {full_sql}"""  
                    
            cur.execute(count_query, params)
            result = cur.fetchone()['result'] #type: ignore
                    
            query = f"""
            WITH LatestPings AS (
                SELECT DISTINCT ON (vehicle_id)
                    ping_id, vehicle_id, ts, speed_kph, heading_deg, geom
                FROM location_ping
                ORDER BY vehicle_id, ts DESC, ping_id DESC
            )            
            SELECT lp.ping_id, lp.vehicle_id, lp.ts, lp.speed_kph, lp.heading_deg,
            ST_AsGeoJSON(lp.geom)::json AS geom, v.plate_number
            FROM LatestPings AS lp
            JOIN vehicle v ON lp.vehicle_id = v.vehicle_id
            {full_sql}
            WEHERE ST_Intersects(geom, ST_MakeEnvelope(%(min_lon)s, %(min_lat)s, %(max_lon)s, %(max_lat)s, 4326));"""

            cur.execute(query, params)
            results = [dict(row) for row in cur.fetchall()]
                                
            return {"items": results, "count": result}
        finally:
            cur.close()
            self.pool.putconn(conn)

    def get_breadcrumbs(self, limit, offset, vehicle_id, from_ts: Optional[str]=None, to_ts: Optional[str]=None):
        conn = self.pool.getconn()
        try:
            cur = conn.cursor(cursor_factory= DictCursor)
            params = {
            "limit": limit,
            "offset": offset,
            "vehicle_id": vehicle_id,
            "from_ts": from_ts,
            "to_ts": to_ts,
        }

            cur.execute(
                    """
                    SELECT
                        ping_id,
                        ts,
                        ST_AsGeoJSON(geom)::json AS geom,
                        speed_kph,
                        heading_deg
                    FROM location_ping
                    WHERE vehicle_id = %(vehicle_id)s
                      AND (%(from_ts)s IS NULL OR ts >= %(from_ts)s)
                      AND (%(to_ts)s IS NULL OR ts <= %(to_ts)s)
                    ORDER BY ts ASC, ping_id ASC;
                    """,
                    params,
                )
            raw_items = [dict(row) for row in cur.fetchall()]

            def _sanitize_value(v):
                if v is None:
                    return None
                if isinstance(v, Decimal):
                    try:
                        if v == v.to_integral_value():
                            return int(v)
                    except Exception:
                        pass
                    try:
                                fv = float(v)
                                if math.isnan(fv) or math.isinf(fv):
                                    return None
                                return fv
                    except Exception:
                        return None
                if isinstance(v, float):
                    if math.isnan(v) or math.isinf(v):
                        return None
                    return v
                return v

            items = [{k: _sanitize_value(v) for k, v in row.items()} for row in raw_items]
            cur.execute(
                """
                SELECT ST_AsGeoJSON(ST_MakeLine(sub.geom))::json AS geom
                FROM (
                    SELECT geom
                    FROM location_ping
                    WHERE vehicle_id = %(vehicle_id)s
                      AND (%(from_ts)s IS NULL OR ts >= %(from_ts)s)
                      AND (%(to_ts)s IS NULL OR ts <= %(to_ts)s)
                    ORDER BY ts ASC, ping_id ASC
                ) AS sub;
                """,
                params,
            )
            line_row = cur.fetchone()
            geom = line_row["geom"] if line_row and line_row["geom"] is not None else None
            trip_id = None
            if raw_items:
                ping_start = raw_items[0]["ts"]
                ping_end = raw_items[-1]["ts"]
                trip_params = {
                    "vehicle_id": vehicle_id,
                    "ping_start": ping_start,
                    "ping_end": ping_end,
                }
                cur.execute(
                    """
                    SELECT trip_id
                    FROM trip
                    WHERE vehicle_id = %(vehicle_id)s
                      AND start_ts <= %(ping_end)s
                      AND (end_ts IS NULL OR end_ts >= %(ping_start)s)
                    ORDER BY start_ts DESC
                    LIMIT 1;
                    """,
                    trip_params,
                )
                trip_row = cur.fetchone()
                trip_id = trip_row["trip_id"] if trip_row else None
            return {
                "vehicle_id": vehicle_id,
                "trip_id": trip_id,
                "geom": geom,
                "items": items,
            }
        finally:
            cur.close()
            self.pool.putconn(conn)