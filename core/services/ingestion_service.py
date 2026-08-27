import threading
import logging
import re
from core.models import JournalEntry, Topic, Video, PlatformVideo, Subject
from .embedding_service import store_document

logger = logging.getLogger(__name__)

def _ingest_note_background(user_id: int, note_id: int):
    try:
        note = JournalEntry.objects.get(id=note_id, topic__user__id=user_id)
        topic_title = note.topic.title
        full_text = f"{note.title or ''}\n{note.content}"
        if note.content_after_image:
            full_text += f"\n{note.content_after_image}"
        
        source_label = f"Note: {note.title or 'Untitled'} (Topic: {topic_title})"
        store_document(
            user_id=user_id,
            content_id=note_id,
            content_type='note',
            source_label=source_label,
            text=full_text
        )
        logger.info(f"Ingested note {note_id} for user {user_id}")
    except Exception as e:
        logger.error(f"Error ingesting note: {e}")

def trigger_note_ingestion(user_id: int, note_id: int):
    """Trigger background job to ingest a note into ChromaDB."""
    t = threading.Thread(target=_ingest_note_background, args=(user_id, note_id))
    t.daemon = True
    t.start()

def _ingest_video_background(user_id: int, video_id: str, is_platform_video: bool = True):
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        
        video = None
        topic_title = ""
        youtube_url = ""
        
        if is_platform_video:
            video = PlatformVideo.objects.get(id=video_id)
            youtube_url = video.youtube_url
            topic_title = video.title
        else:
            video = Video.objects.get(id=video_id)
            youtube_url = video.youtube_url
            topic_title = video.topic_title

        if not youtube_url:
            return

        match = re.search(r'(?:v=|youtu\.be\/|embed\/|shorts\/)([^&?\/]+)', youtube_url)
        if match:
            yt_id = match.group(1)[:11]
            transcript = YouTubeTranscriptApi.get_transcript(yt_id)
            full_text = " ".join([st['text'] for st in transcript])

            source_label = f"Video: {topic_title}"
            store_document(
                user_id=user_id,
                content_id=video.id if not is_platform_video else hash(str(video.id)) % 2147483647, # convert UUID to int if PlatformVideo
                content_type='video' if not is_platform_video else 'platform_video',
                source_label=source_label,
                text=full_text
            )
            logger.info(f"Ingested video {video_id} for user {user_id}")
    except Exception as e:
        logger.error(f"Error ingesting video: {e}")

def trigger_video_ingestion(user_id: int, video_id, is_platform_video: bool = True):
    """Trigger background job to ingest a video transcript."""
    t = threading.Thread(target=_ingest_video_background, args=(user_id, video_id, is_platform_video))
    t.daemon = True
    t.start()
