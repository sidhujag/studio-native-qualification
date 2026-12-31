"""Owner navigation. Read channel headings and DM order without opening conversations."""
from base64 import urlsafe_b64decode, urlsafe_b64encode
from hashlib import sha256
import re
import struct
import unicodedata

from . import org_chat_cleanup, org_discussions, org_groups


_SIZE = 48
_KEY = struct.Struct(">qBq")


def _fold(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


def _cursor(key, search):
    # A position, never authority. Reject a cursor from a different search.
    data = _KEY.pack(*key)
    check = sha256(data + search.encode()).digest()[:8]
    return urlsafe_b64encode(data + check).decode().rstrip("=")


def _position(before, search):
    if before is None or before == "":
        return None
    if isinstance(before, str) and re.fullmatch("[a-zA-Z0-9_-]{34}", before):
        key = _KEY.unpack_from(urlsafe_b64decode(before + "=="))
        if key[0] >= 0 and key[1] <= 1 and key[2] > 0 and _cursor(key, search) == before:
            return key
    raise ValueError("Refresh the channel list.")


def _rooms(db, before, *, limit=None):
    # Follow org_groups.groups' current revision and last-post rules. Neither
    # a conclusion nor a historical archive decision hides an active channel.
    if org_discussions.indexed(db):
        heads = """SELECT g.id,g.title,g.revision,coalesce(d.last,0) AS last,
                coalesce(d.stamp,g.created_at) AS updated_at
            FROM org_chat_groups g LEFT JOIN org_discussion_rooms d ON d.thread='group:'||g.id"""
    else:
        # Trash, restore or a correction can dirty discussion ancestry.
        # The two exact chat-log indexes remain current in the same write.
        heads = """SELECT g.id,g.title,g.revision,
                CASE WHEN d.dirty=1 THEN coalesce((SELECT max(event_id) FROM org_chat_log
                    WHERE thread='group:'||g.id AND nav_stamp IS NOT NULL),0) ELSE coalesce(d.last,0) END AS last,
                CASE WHEN d.dirty=1 THEN coalesce((SELECT max(nav_stamp) FROM org_chat_log
                    WHERE thread='group:'||g.id AND nav_stamp IS NOT NULL),g.created_at)
                    ELSE coalesce(d.stamp,g.created_at) END AS updated_at
            FROM org_chat_groups g LEFT JOIN org_discussion_rooms d ON d.thread='group:'||g.id"""
    where = []
    if org_groups._installed(db):
        from . import org_peer_access
        # Native archives remain closed across membership edits; owner shelves
        # retain their last-post reopening semantics, as in org_groups.groups.
        native = (" OR EXISTS(SELECT 1 FROM org_agent_channels c WHERE c.room=h.id)"
                  if org_peer_access.installed(db,"org_agent_channels") else "")
        where.append(f"""(SELECT a.action FROM org_group_actions a
            WHERE a.room=h.id AND (a.after_event=h.last{native})
              AND a.action IN ('archived','restored') ORDER BY a.id DESC LIMIT 1) IS DISTINCT FROM 'archived'""")
    if org_chat_cleanup.installed(db):
        where.append("NOT EXISTS(SELECT 1 FROM org_closed_chats c WHERE c.id=h.id)")
    # Match org_chat.index including empty rooms and multiple posts in one second.
    # Restrict the later page before evaluating per-room archive status.
    query = "WITH heads AS (" + heads + ")"
    source = "heads"
    if before:
        query += """, eligible AS MATERIALIZED (SELECT * FROM heads
            WHERE (updated_at,last=0,coalesce(nullif(last,0),id)) < (%s,%s,%s))"""
        source = "eligible"
    query += " SELECT id,title,updated_at,last FROM " + source + " h"
    if where:
        query += " WHERE " + " AND ".join(where)
    query += " ORDER BY updated_at DESC,(last=0) DESC,coalesce(nullif(last,0),id) DESC"
    # The cursor's compact byte is a 0/1 integer; the SQL sort expression
    # is native boolean. Keep the same ordered key and bind its exact type.
    args=(before[0],bool(before[1]),before[2]) if before else ()
    # A plain page needs only its exact visible rows and one lookahead.
    # Search must still inspect the source-masked title before filtering.
    if limit is not None:
        query += " LIMIT %s"
        args += (limit,)
    rows = db.execute(query, args)
    while batch := rows.fetchmany(_SIZE+1):
        rooms = {row["id"]:dict(row) for row in batch}
        yield from rooms.values()


def page(db, *, before=None, search=""):
    """Search only visible titles. The same recent contacts apply on every page."""
    if not isinstance(search, str) or len(search) > 128:
        raise ValueError("Enter a channel name of up to 128 characters.")
    search = _fold(search)
    position = _position(before, search)
    channels, cursor = [], None
    for room in _rooms(db, position, limit=None if search else _SIZE+1):
        if search and search not in _fold(room["title"]):
            continue
        if len(channels) == _SIZE:
            cursor = _cursor(key, search)
            break
        last = room.pop("last")
        key = room["updated_at"], last == 0, last or room["id"]
        channels.append(room)
    # One backward history-index seek returns each populated DM's latest ID.
    # Roster entries without a DM no longer require a chat-log seek.
    recent = [r[0] for r in db.execute("""WITH RECURSIVE heads(thread,event_id) AS (
            (SELECT thread,event_id FROM org_chat_log WHERE thread>='dm:' AND thread<'dm;'
             ORDER BY thread DESC,event_id DESC LIMIT 1)
            UNION ALL
            SELECT next.thread,next.event_id FROM heads h
            CROSS JOIN LATERAL (SELECT l.thread,l.event_id FROM org_chat_log l
                WHERE l.thread<h.thread AND l.thread>='dm:'
                ORDER BY l.thread DESC,l.event_id DESC LIMIT 1) next
        )
        SELECT m.id FROM heads h JOIN org_members m ON m.id=substr(h.thread,4) AND m.active=1
        JOIN org_events e ON e.id=h.event_id
        ORDER BY e.created_at DESC,e.id DESC LIMIT %s""", (_SIZE,))]
    return dict(channels=channels, before=cursor, recent=recent)
