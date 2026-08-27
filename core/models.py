from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
import random
import string

class Profile(models.Model):
    ROLE_STUDENT = 'student'
    ROLE_TEACHER = 'teacher'
    ROLE_CHOICES = [(ROLE_STUDENT, 'Student'), (ROLE_TEACHER, 'Teacher')]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_STUDENT)
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    gender = models.CharField(max_length=10, blank=True, choices=[('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')])
    field_of_interest = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_teacher(self):
        return self.role == self.ROLE_TEACHER

    @property
    def is_student(self):
        return self.role == self.ROLE_STUDENT

    def __str__(self):
        return f"{self.user.username}'s Profile ({self.role})"


@receiver(post_save, sender=User)
def _create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)



class Subject(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=100)
    progress = models.IntegerField(default=0)
    difficulty = models.IntegerField(default=3, choices=[(i, i) for i in range(1, 6)])
    youtube_url = models.URLField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class StudySession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    duration_seconds = models.IntegerField(default=0)
    xp_earned = models.IntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.subject.name}"


class Quiz(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    title = models.TextField()
    topic = models.CharField(max_length=200, blank=True)
    difficulty = models.CharField(max_length=20, default='Medium')
    generated_by = models.CharField(max_length=20, default='Manual')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Question(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    option_a = models.CharField(max_length=200)
    option_b = models.CharField(max_length=200)
    option_c = models.CharField(max_length=200)
    option_d = models.CharField(max_length=200)
    correct = models.CharField(max_length=1, choices=[('A','A'),('B','B'),('C','C'),('D','D')])
    difficulty = models.CharField(max_length=10, choices=[('Low', 'Low'), ('Medium', 'Medium'), ('High', 'High')], default='Medium')

    def __str__(self):
        return self.text[:50]


class QuizAttempt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    score = models.IntegerField(default=0)
    total = models.IntegerField(default=0)   # ✅ FIXED (was CharField ❌)
    xp_earned = models.IntegerField(default=0)
    completed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.quiz.title}"


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class OTPVerification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_valid(self):
        # 15 minutes validity
        return (timezone.now() - self.created_at).total_seconds() < 900

    def __str__(self):
        return f"{self.user.username} - {self.code}"


# ---------------- NOTES / LEARNING JOURNAL ---------------- #

class Topic(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='topics')
    title = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class JournalEntry(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='entries')
    title = models.CharField(max_length=200, blank=True)
    content = models.TextField(blank=True, null=True)
    attached_file = models.FileField(upload_to='notes/files/', blank=True, null=True)
    attached_image = models.ImageField(upload_to='notes/images/', blank=True, null=True)
    content_after_image = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title if self.title else f"Entry on {self.created_at.strftime('%Y-%m-%d')}"

class Video(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='videos')
    topic_title = models.CharField(max_length=200)
    youtube_url = models.URLField(max_length=500, blank=True, null=True)
    video_file = models.FileField(upload_to='videos/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.topic_title

    @property
    def embed_url(self):
        if self.youtube_url:
            import re
            match = re.search(r'(?:v=|youtu\.be\/|embed\/|shorts\/)([^&?]+)', self.youtube_url)
            if match:
                video_id = match.group(1)
                return f"https://www.youtube.com/embed/{video_id}"
        return self.youtube_url


# ---------------- RAG DOCUMENT CHUNKS ---------------- #

class DocumentChunk(models.Model):
    """Stores text chunks and their vector embeddings for RAG retrieval."""
    SOURCE_TYPES = [
        ('note', 'Note Entry'),
        ('topic', 'Topic'),
        ('subject', 'Subject'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='doc_chunks')
    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES)
    source_id = models.IntegerField()           # PK of the source object
    source_label = models.CharField(max_length=300, blank=True)  # human-readable label
    content = models.TextField()               # the raw text chunk
    embedding = models.TextField()             # JSON-encoded float list
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['user', 'source_type', 'source_id']),
        ]

    def __str__(self):
        return f"[{self.source_type}:{self.source_id}] {self.content[:60]}"


class EmbeddingReference(models.Model):
    """Bridge between Django objects and ChromaDB vector vectors."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='embedding_refs')
    content_id = models.IntegerField()
    content_type = models.CharField(max_length=50)  # e.g., 'note', 'topic', 'video'
    vector_id = models.CharField(max_length=100, unique=True) # UUID stored in ChromaDB
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['user', 'content_type', 'content_id']),
            models.Index(fields=['vector_id']),
        ]

    def __str__(self):
        return f"Ref [{self.content_type}:{self.content_id}] -> vector {self.vector_id}"

# --- EDUSTREAM MIGRATED MODELS ---
import uuid




# ---------------------------------------------------------------------------
# Channel
# ---------------------------------------------------------------------------

class Channel(models.Model):
    """A teacher's channel — one per teacher."""
    owner = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='channel'
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    banner = models.ImageField(upload_to='edustream/banners/', blank=True, null=True)
    verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def video_count(self):
        return self.videos.count()

    @property
    def subscriber_count(self):
        return self.subscriptions.count()


# ---------------------------------------------------------------------------
# Subjects & Topics  (platform-level, not per-user like core.Subject)
# ---------------------------------------------------------------------------

class EduSubject(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class EduTopic(models.Model):
    subject = models.ForeignKey(
        EduSubject, on_delete=models.CASCADE, related_name='topics'
    )
    name = models.CharField(max_length=200)

    class Meta:
        unique_together = ('subject', 'name')

    def __str__(self):
        return f"{self.subject.name} → {self.name}"


# ---------------------------------------------------------------------------
# Platform Video
# ---------------------------------------------------------------------------

class PlatformVideo(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    channel = models.ForeignKey(
        Channel, on_delete=models.CASCADE, related_name='videos'
    )
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    subject = models.ForeignKey(
        EduSubject, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='videos'
    )
    topic = models.ForeignKey(
        EduTopic, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='videos'
    )
    youtube_url = models.URLField(max_length=500, blank=True, null=True)
    video_file = models.FileField(
        upload_to='edustream/videos/', blank=True, null=True
    )
    thumbnail = models.ImageField(
        upload_to='edustream/thumbnails/', blank=True, null=True
    )
    likes_count = models.PositiveIntegerField(default=0)
    views_count = models.PositiveIntegerField(default=0)
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-likes_count', '-created_at']

    def __str__(self):
        return self.title

    @property
    def embed_url(self):
        if self.youtube_url:
            import re
            match = re.search(
                r'(?:v=|youtu\.be\/|embed\/|shorts\/)([^&?/]+)',
                self.youtube_url
            )
            if match:
                return f"https://www.youtube.com/embed/{match.group(1)}"
        return None


# ---------------------------------------------------------------------------
# Platform Note (PDF)
# ---------------------------------------------------------------------------

class PlatformNote(models.Model):
    channel = models.ForeignKey(
        Channel, on_delete=models.CASCADE, related_name='notes'
    )
    title = models.CharField(max_length=300)
    subject = models.ForeignKey(
        EduSubject, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='notes'
    )
    topic = models.ForeignKey(
        EduTopic, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='notes'
    )
    pdf_file = models.FileField(upload_to='edustream/notes/')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


# ---------------------------------------------------------------------------
# Video Like  (unique per user+video)
# ---------------------------------------------------------------------------

class VideoLike(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    video = models.ForeignKey(
        PlatformVideo, on_delete=models.CASCADE, related_name='likes'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'video')


# ---------------------------------------------------------------------------
# Channel Subscription
# ---------------------------------------------------------------------------

class ChannelSubscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    channel = models.ForeignKey(Channel, on_delete=models.CASCADE, related_name='subscriptions')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'channel')


# ---------------------------------------------------------------------------
# Teacher Playlist  (for organising uploads)
# ---------------------------------------------------------------------------

class TeacherPlaylist(models.Model):
    channel = models.ForeignKey(
        Channel, on_delete=models.CASCADE, related_name='playlists'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class TeacherPlaylistItem(models.Model):
    playlist = models.ForeignKey(
        TeacherPlaylist, on_delete=models.CASCADE, related_name='items'
    )
    video = models.ForeignKey(
        PlatformVideo, on_delete=models.CASCADE, related_name='playlist_items'
    )
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['position']
        unique_together = ('playlist', 'video')


# ---------------------------------------------------------------------------
# Student Playlist  (saved / watchlist)
# ---------------------------------------------------------------------------

class StudentPlaylist(models.Model):
    student = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='student_playlists'
    )
    name = models.CharField(max_length=200, default='Watch Later')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} – {self.name}"


class StudentPlaylistItem(models.Model):
    playlist = models.ForeignKey(
        StudentPlaylist, on_delete=models.CASCADE, related_name='items'
    )
    video = models.ForeignKey(
        PlatformVideo, on_delete=models.CASCADE, related_name='saved_items'
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('playlist', 'video')
        ordering = ['-added_at']


# ---------------------------------------------------------------------------
# Live Class
# ---------------------------------------------------------------------------

class LiveClass(models.Model):
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='live_classes'
    )
    title = models.CharField(max_length=300)
    subject = models.ForeignKey(
        EduSubject, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='live_classes'
    )
    description = models.TextField(blank=True)
    meet_link = models.URLField(max_length=500)
    scheduled_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['scheduled_at']

    def __str__(self):
        return self.title
