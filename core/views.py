from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib.auth.models import User
from django.contrib import messages
from core.forms import SignUpForm, ProfileForm
from core.models import Subject, StudySession, Quiz, Question, QuizAttempt, ContactMessage, Topic, JournalEntry, OTPVerification, DocumentChunk
from django.core.mail import send_mail
import random
import string
from django.db.models import Sum
from datetime import date, timedelta
from django.http import JsonResponse
import json
import requests
from django.conf import settings
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q
from core.models import Channel, EduSubject, EduTopic, PlatformVideo, PlatformNote, VideoLike, ChannelSubscription, TeacherPlaylist, TeacherPlaylistItem, StudentPlaylist, StudentPlaylistItem, LiveClass
from core.forms import ChannelForm, PlatformVideoForm, PlatformNoteForm, TeacherPlaylistForm, StudentPlaylistForm, LiveClassForm

def custom_login(request):
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        if profile and profile.is_teacher:
            return redirect('teacher_dashboard')
        return redirect('home')

    if request.method == 'POST':
        u = request.POST.get('username', '').strip()
        p = request.POST.get('password', '')
        user = authenticate(request, username=u, password=p)
        if user is not None:
            login(request, user)
            # Role-based redirect after login
            profile = getattr(user, 'profile', None)
            if profile and profile.is_teacher:
                return redirect('teacher_dashboard')
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'core/auth/login.html')


def role_select(request):
    """Step 1 of signup/login: pick Student or Teacher role."""
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        if profile and profile.is_teacher:
            return redirect('teacher_dashboard')
        return redirect('home')
    if request.method == 'POST':
        role = request.POST.get('role', 'student')
        if role not in ('student', 'teacher'):
            role = 'student'
        request.session['selected_role'] = role
        next_url = request.POST.get('next', 'signup')
        return redirect(next_url)
    return render(request, 'core/auth/role_select.html')


def forgot_password(request):
    if request.method == 'POST':
        u = request.POST.get('username', '').strip()
        try:
            user_obj = User.objects.get(username=u)
            code = ''.join(random.choices(string.digits, k=6))
            OTPVerification.objects.create(user=user_obj, code=code)
            send_mail(
                'Your Password Reset OTP',
                f'Your OTP for resetting your password is {code}. It is valid for 15 minutes.',
                'noreply@studyai.com',
                [user_obj.email],
                fail_silently=False,
            )
            request.session['reset_username'] = u
            return redirect('otp_verify')
        except User.DoesNotExist:
            messages.error(request, 'If that username exists, an OTP was sent to its registered email.')
    return render(request, 'core/auth/forgot_password.html')

def otp_verify(request):
    username = request.session.get('reset_username')
    if not username:
        return redirect('login')

    if request.method == 'POST':
        code = request.POST.get('code', '').strip()
        try:
            user_obj = User.objects.get(username=username)
            otp = OTPVerification.objects.filter(user=user_obj, code=code).last()
            if otp and otp.is_valid():
                request.session['otp_verified'] = True
                return redirect('reset_password')
            else:
                messages.error(request, 'Invalid or expired OTP')
        except User.DoesNotExist:
            return redirect('login')
    return render(request, 'core/auth/otp_verify.html')

def reset_password(request):
    if not request.session.get('otp_verified'):
        return redirect('login')

    username = request.session.get('reset_username')
    if request.method == 'POST':
        p1 = request.POST.get('password')
        p2 = request.POST.get('confirm_password')
        if p1 != p2:
            messages.error(request, 'Passwords do not match')
        else:
            user_obj = User.objects.get(username=username)
            if user_obj.check_password(p1):
                messages.error(request, 'New password cannot be the same as old password.')
            else:
                user_obj.set_password(p1)
                user_obj.save()

                del request.session['reset_username']
                del request.session['otp_verified']

                messages.success(request, 'Password reset successful. Please login.')
                return redirect('login')

    return render(request, 'core/auth/reset_password.html')

def signup_view(request):
    # If no role in session, redirect to role selection first
    if not request.session.get('selected_role'):
        return redirect('role_select')
    role = request.session.get('selected_role', 'student')

    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Assign role to profile
            try:
                user.profile.role = role
                user.profile.save()
            except Exception:
                from core.models import Profile
                Profile.objects.filter(user=user).update(role=role)
            # Clear session role
            request.session.pop('selected_role', None)
            login(request, user)
            if role == 'teacher':
                messages.success(request, f'Welcome, {user.first_name or user.username}! Your teacher account is ready.')
                return redirect('teacher_dashboard')
            messages.success(request, f'Welcome, {user.first_name or user.username}! Start learning.')
            return redirect('home')
    else:
        form = SignUpForm()

    return render(request, 'core/auth/signup.html', {'form': form, 'role': role})


def logout_view(request):
    logout(request)
    return redirect('login')


# ---------------- HOME ---------------- #

@login_required
def home(request):
    # Teachers belong in EduStream, not StudyAI student home
    if _require_teacher(request):
        return redirect('teacher_dashboard')

    subjects = Subject.objects.filter(user=request.user)

    total_study_time = StudySession.objects.filter(
        user=request.user
    ).aggregate(total=Sum('duration_seconds'))['total'] or 0

    today_sessions = StudySession.objects.filter(
        user=request.user,
        completed_at__date=date.today()
    )

    today_minutes = (today_sessions.aggregate(
        total=Sum('duration_seconds')
    )['total'] or 0) // 60

    context = {
        'subjects': subjects,
        'total_sessions': StudySession.objects.filter(user=request.user).count(),
        'total_minutes': (total_study_time // 60),
        'subjects_count': subjects.count(),
        'quizzes_taken': QuizAttempt.objects.filter(user=request.user).count(),
        'recent_sessions': StudySession.objects.filter(
            user=request.user
        ).select_related('subject').order_by('-completed_at')[:5],
    }

    return render(request, 'core/home.html', context)


# ---------------- PROFILE ---------------- #

@login_required
def profile(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user.profile)
        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user.profile)

    return render(request, 'core/profile.html', {'form': form})




# ---------------- SUBJECTS ---------------- #

@login_required
def subjects(request):
    user_subjects = Subject.objects.filter(user=request.user)
    return render(request, 'core/subjects.html', {'subjects': user_subjects})


@login_required
def add_subject(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        difficulty = request.POST.get('difficulty', 3)
        youtube_url = request.POST.get('youtube_url', '').strip()

        subject = Subject.objects.create(
            user=request.user,
            name=name,
            difficulty=difficulty,
            youtube_url=youtube_url if youtube_url else None
        )

        if youtube_url:
            try:
                from youtube_transcript_api import YouTubeTranscriptApi

                # Extract video ID
                import re
                video_id = None
                match = re.search(r'(?:v=|youtu\.be\/|embed\/|shorts\/)([^&?]+)', youtube_url)
                if match:
                    video_id = match.group(1)[:11]

                if video_id:
                    transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                    transcript_text = " ".join([st['text'] for st in transcript_list])

                    prompt = f"""
                    Generate exactly 3 multiple choice questions based on this YouTube transcript.
                    Make one 'Low' difficulty, one 'Medium', and one 'High'.
                    Transcript extract: {transcript_text[:8000]}

                    Return ONLY a JSON array in exactly this format, nothing else:
                    [
                      {{
                        "text": "Question text here",
                        "option_a": "First option",
                        "option_b": "Second option",
                        "option_c": "Third option",
                        "option_d": "Fourth option",
                        "correct": "A",
                        "difficulty": "Low"
                      }}
                    ]
                    """

                    response = requests.post(
                        'https://api.groq.com/openai/v1/chat/completions',
                        headers={
                            'Authorization': f'Bearer {settings.GROQ_API_KEY}',
                            'Content-Type': 'application/json'
                        },
                        json={
                            'model': 'llama-3.1-8b-instant',
                            'messages': [
                                {'role': 'system', 'content': 'You are a helpful study tutor specialized in making multiple choice questions.'},
                                {'role': 'user', 'content': prompt}
                            ]
                        }
                    )

                    if response.status_code == 200:
                        result = response.json()
                        reply = result['choices'][0]['message']['content'].strip()

                        if '```json' in reply:
                            reply = reply.split('```json')[1].split('```')[0].strip()
                        elif '```' in reply:
                            reply = reply.split('```')[1].split('```')[0].strip()

                        questions_data = json.loads(reply)

                        quiz = Quiz.objects.create(
                            subject=subject,
                            title=f"{subject.name} - Video Quiz"
                        )

                        diff_map = {'Low': 0, 'Medium': 1, 'High': 2}
                        questions_data.sort(key=lambda x: diff_map.get(x.get('difficulty'), 1))

                        for qd in questions_data:
                            Question.objects.create(
                                quiz=quiz,
                                text=qd.get('text', '')[:2000],
                                option_a=qd.get('option_a', '')[:200],
                                option_b=qd.get('option_b', '')[:200],
                                option_c=qd.get('option_c', '')[:200],
                                option_d=qd.get('option_d', '')[:200],
                                correct=qd.get('correct', 'A'),
                                difficulty=qd.get('difficulty', 'Medium')
                            )
                        messages.success(request, f'Subject "{name}" added with an AI-generated Video Quiz!')
                    else:
                        messages.error(request, 'Failed to generate quiz from OpenAI.')
            except Exception as e:
                messages.error(request, f"Could not create video quiz: {str(e)}")

    return redirect('subjects')


@login_required
def delete_subject(request, pk):
    Subject.objects.filter(pk=pk, user=request.user).delete()
    return redirect('subjects')



# ---------------- QUIZ ---------------- #

@login_required
def quiz_list(request):
    quizzes = Quiz.objects.all()
    return render(request, 'core/quiz_list.html', {'quizzes': quizzes})


@login_required
def take_quiz(request, quiz_id):
    quiz = Quiz.objects.get(pk=quiz_id)
    questions = quiz.questions.all()

    if request.method == 'POST':
        score = 0

        for q in questions:
            answer = request.POST.get(f'q_{q.pk}')
            if answer == q.correct:
                score += 1

        xp = score * 5

        QuizAttempt.objects.create(
            user=request.user,
            quiz=quiz,
            score=score,
            total=questions.count(),
            xp_earned=xp
        )

        return render(request, 'core/quiz_result.html', {
            'score': score,
            'total': questions.count(),
            'xp': xp
        })

    return render(request, 'core/quiz.html', {
        'quiz': quiz,
        'questions': questions
    })


# ---------------- CHATBOT ---------------- #

@login_required
def chatbot(request):
    # Check if user has any indexed documents
    has_docs = DocumentChunk.objects.filter(user=request.user).exists()
    return render(request, 'core/chatbot.html', {'has_docs': has_docs})


@login_required
def chat_api(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        user_message = data.get('message', '')

        from core.services.ai_tutor_service import build_smart_response
        result = build_smart_response(request.user.id, user_message)

        return JsonResponse(result)

    return JsonResponse({'error': 'Invalid method'}, status=405)


@login_required
def rag_index_all(request):
    """Re-index all user documents for RAG. Returns a JSON summary."""
    if request.method == 'POST':
        try:
            from core.rag import index_all_user_documents
            stats = index_all_user_documents(request.user)
            return JsonResponse({
                'status': 'success',
                'message': f"Indexed {stats['chunks']} chunks from {stats['topics']} topics, {stats['notes']} notes, {stats['subjects']} subjects.",
                'stats': stats,
            })
        except ImportError:
            return JsonResponse({'status': 'error', 'message': 'sentence-transformers is not installed. Run: pip install sentence-transformers'}, status=500)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    return JsonResponse({'error': 'POST only'}, status=405)


# ---------------- CONTACT ---------------- #

def contact(request):
    if request.method == 'POST':
        ContactMessage.objects.create(
            name=request.POST['name'],
            email=request.POST['email'],
            message=request.POST['message']
        )
        return render(request, 'core/contact.html', {'sent': True})

    return render(request, 'core/contact.html')


# ---------------- PROGRESS ---------------- #

@login_required
def progress(request):
    subjects = Subject.objects.filter(user=request.user)
    chart_data = []

    for s in subjects:
        total_time = StudySession.objects.filter(
            user=request.user,
            subject=s
        ).aggregate(total=Sum('duration_seconds'))['total'] or 0

        chart_data.append({
            'name': s.name,
            'hours': round(total_time / 3600, 1),
            'progress': s.progress,
        })

    return render(request, 'core/progress.html', {
        'chart_data': json.dumps(chart_data)
    })


# ---------------- SETTINGS ---------------- #

@login_required
def settings_view(request):
    return render(request, 'core/settings.html')


# ---------------- NOTES / LEARNING JOURNAL ---------------- #

@login_required
def notes_list(request):
    topics = request.user.topics.all().order_by('-updated_at')
    return render(request, 'core/notes_list.html', {'topics': topics})

@login_required
def note_create_topic(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        if title:
            Topic.objects.create(user=request.user, title=title)
            return redirect('notes_list')
    return render(request, 'core/note_form.html', {'type': 'topic'})

@login_required
def note_detail(request, topic_id):
    topic = request.user.topics.get(id=topic_id)
    entries = topic.entries.all().order_by('-created_at')
    return render(request, 'core/note_detail.html', {'topic': topic, 'entries': entries})

@login_required
def note_create_entry(request, topic_id):
    topic = request.user.topics.get(id=topic_id)
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        content_after_image = request.POST.get('content_after_image', '')
        attached_file = request.FILES.get('attached_file')
        attached_image = request.FILES.get('attached_image')
        if content or attached_file or attached_image:
            entry = JournalEntry.objects.create(
                topic=topic,
                title=title,
                content=content,
                content_after_image=content_after_image,
                attached_file=attached_file,
                attached_image=attached_image
            )
            topic.save()

            # --- Auto-index this entry for RAG using Chroma service ---
            try:
                from core.services.ingestion_service import trigger_note_ingestion
                trigger_note_ingestion(user_id=request.user.id, note_id=entry.id)
            except Exception:
                pass  # Ignore ingestion failures in view

            return redirect('note_detail', topic_id=topic.id)
    return render(request, 'core/note_form.html', {'type': 'entry', 'topic': topic})

@login_required
def note_edit_entry(request, entry_id):
    entry = JournalEntry.objects.get(id=entry_id, topic__user=request.user)
    if request.method == 'POST':
        entry.title = request.POST.get('title')
        entry.content = request.POST.get('content')
        entry.content_after_image = request.POST.get('content_after_image', '')

        if 'attached_file' in request.FILES:
            entry.attached_file = request.FILES.get('attached_file')
        if 'attached_image' in request.FILES:
            entry.attached_image = request.FILES.get('attached_image')

        if entry.content or entry.attached_file or entry.attached_image:
            entry.save()
            entry.topic.save()

            # --- Auto-index updated entry for RAG using Chroma service ---
            try:
                from core.services.ingestion_service import trigger_note_ingestion
                trigger_note_ingestion(user_id=request.user.id, note_id=entry.id)
            except Exception:
                pass  # Ignore ingestion failures in view

            return redirect('note_detail', topic_id=entry.topic.id)
    return render(request, 'core/note_form.html', {'type': 'edit_entry', 'entry': entry, 'topic': entry.topic})

@login_required
def note_delete_topic(request, topic_id):
    if request.method == 'POST':
        topic = request.user.topics.get(id=topic_id)
        topic.delete()
        messages.success(request, 'Topic deleted successfully.')
    return redirect('notes_list')

@login_required
def note_delete_entry(request, entry_id):
    if request.method == 'POST':
        entry = JournalEntry.objects.get(id=entry_id, topic__user=request.user)
        topic_id = entry.topic.id
        entry.delete()
        messages.success(request, 'Note deleted successfully.')
        return redirect('note_detail', topic_id=topic_id)
    return redirect('notes_list')

# NOTE: Legacy video_learning and video_delete views have been removed.
# Videos are now managed through EduStream (PlatformVideo model).


# ---------------- QUIZ GAME ---------------- #
@login_required
def quiz_game(request):
    from core.models import Subject, Video
    subjects = Subject.objects.filter(user=request.user)
    topics = request.user.topics.all()
    videos = Video.objects.filter(subject__user=request.user)
    return render(request, 'core/quiz_game.html', {'subjects': subjects, 'topics': topics, 'videos': videos})

@login_required
def generate_quiz_api(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        source_type = data.get('source_type')
        source_id = data.get('source_id')
        level = data.get('level', 1)
        
        context_hint = ""
        
        if source_type == 'topic':
            topic = request.user.topics.get(id=source_id)
            context_hint = topic.title
        elif source_type == 'video':
            from core.models import Video
            video = Video.objects.get(id=source_id, subject__user=request.user)
            context_hint = video.topic_title
        elif source_type == 'subject':
            from core.models import Subject
            subject = Subject.objects.get(id=source_id, user=request.user)
            context_hint = subject.name
                
        from core.services.quiz_service import generate_dynamic_quiz
        result = generate_dynamic_quiz(request.user.id, source_type, source_id, context_hint, int(level))
        
        if 'error' in result:
            return JsonResponse(result, status=500)
            
        return JsonResponse(result)
            
    return JsonResponse({'error': 'Invalid method'}, status=400)


# --- EDUSTREAM MIGRATED VIEWS ---
# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _require_teacher(request):
    """Return True if user is a teacher, else False."""
    try:
        return request.user.profile.is_teacher
    except Exception:
        return False


def _require_student(request):
    """Return True if user is a student, else False."""
    try:
        return request.user.profile.is_student
    except Exception:
        return False


def _get_or_create_subject_topic(subject_name, topic_name):
    """Helper: get or create EduSubject + optional EduTopic."""
    subject = topic = None
    if subject_name:
        subject, _ = EduSubject.objects.get_or_create(
            name__iexact=subject_name,
            defaults={'name': subject_name.strip()}
        )
        if topic_name:
            topic, _ = EduTopic.objects.get_or_create(
                subject=subject,
                name__iexact=topic_name,
                defaults={'name': topic_name.strip()}
            )
    return subject, topic


# ---------------------------------------------------------------------------
# Landing — role-aware redirect
# ---------------------------------------------------------------------------

def edustream_landing(request):
    """Smart landing: redirect based on role or show choice page."""
    if request.user.is_authenticated:
        if _require_teacher(request):
            return redirect('teacher_dashboard')
        return redirect('student_dashboard')
    return redirect('login')


# ===========================================================================
# TEACHER VIEWS
# ===========================================================================

@login_required
def teacher_dashboard(request):
    if not _require_teacher(request):
        messages.error(request, "You need a teacher account to access this area.")
        return redirect('student_dashboard')

    channel = Channel.objects.filter(owner=request.user).first()
    
    context = {
        'channel': channel,
        'recent_videos': channel.videos.order_by('-created_at')[:10] if channel else [],
        'recent_notes': channel.notes.order_by('-created_at')[:10] if channel else [],
    }
    return render(request, 'core/teacher/dashboard.html', context)


@login_required
def create_channel(request):
    if not _require_teacher(request):
        return redirect('student_dashboard')

    channel = Channel.objects.filter(owner=request.user).first()
    form = ChannelForm(request.POST or None, request.FILES or None, instance=channel)

    if request.method == 'POST' and form.is_valid():
        ch = form.save(commit=False)
        ch.owner = request.user
        ch.save()
        messages.success(request, "Channel saved successfully!")
        return redirect('teacher_dashboard')

    return render(request, 'core/teacher/create_channel.html', {'form': form, 'channel': channel})


@login_required
def upload_video(request):
    if not _require_teacher(request):
        return redirect('student_dashboard')

    channel = Channel.objects.filter(owner=request.user).first()

    if not channel:
        messages.error(request, "Please create a channel first.")
        return redirect('create_channel')
    form = PlatformVideoForm(
        request.POST or None, request.FILES or None, channel=channel
    )

    if request.method == 'POST' and form.is_valid():
        subject, topic = _get_or_create_subject_topic(
            form.cleaned_data.get('subject_name'),
            form.cleaned_data.get('topic_name'),
        )
        video = form.save(commit=False)
        video.channel = channel
        video.subject = subject
        video.topic = topic
        video.save()
        
        try:
            from core.services.ingestion_service import trigger_video_ingestion
            trigger_video_ingestion(user_id=request.user.id, video_id=video.id, is_platform_video=True)
        except Exception:
            pass  # Ignore background ingestion failures in view

        # Optionally add to playlist
        playlist = form.cleaned_data.get('playlist')
        if playlist:
            TeacherPlaylistItem.objects.get_or_create(
                playlist=playlist, video=video,
                defaults={'position': playlist.items.count()}
            )

        messages.success(request, f'"{video.title}" uploaded successfully!')
        return redirect('teacher_videos')

    return render(request, 'core/teacher/upload_video.html', {'form': form, 'channel': channel})


@login_required
def upload_notes(request):
    if not _require_teacher(request):
        return redirect('student_dashboard')

    channel = Channel.objects.filter(owner=request.user).first()

    if not channel:
        messages.error(request, "Please create a channel first.")
        return redirect('create_channel')
    form = PlatformNoteForm(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        subject, topic = _get_or_create_subject_topic(
            form.cleaned_data.get('subject_name'),
            form.cleaned_data.get('topic_name'),
        )
        note = form.save(commit=False)
        note.channel = channel
        note.subject = subject
        note.topic = topic
        note.save()
        messages.success(request, f'Notes "{note.title}" uploaded!')
        return redirect('teacher_notes')

    return render(request, 'core/teacher/upload_notes.html', {'form': form, 'channel': channel})


@login_required
def teacher_videos(request):
    if not _require_teacher(request):
        return redirect('student_dashboard')

    channel = Channel.objects.filter(owner=request.user).first()
    videos = channel.videos.order_by('-created_at') if channel else []
    return render(request, 'core/teacher/videos.html', {
        'channel': channel, 'videos': videos
    })


@login_required
def teacher_notes(request):
    if not _require_teacher(request):
        return redirect('student_dashboard')

    channel = Channel.objects.filter(owner=request.user).first()
    notes = channel.notes.order_by('-created_at') if channel else []
    return render(request, 'core/teacher/notes.html', {
        'channel': channel, 'notes': notes
    })


@login_required
def delete_video(request, video_id):
    if not _require_teacher(request):
        return redirect('student_dashboard')

    video = get_object_or_404(PlatformVideo, id=video_id, channel__owner=request.user)
    video.delete()
    messages.success(request, "Video deleted.")
    return redirect('teacher_videos')


@login_required
def delete_note(request, note_id):
    if not _require_teacher(request):
        return redirect('student_dashboard')

    note = get_object_or_404(PlatformNote, id=note_id, channel__owner=request.user)
    note.delete()
    messages.success(request, "Notes deleted.")
    return redirect('teacher_notes')


@login_required
def teacher_playlists(request):
    if not _require_teacher(request):
        return redirect('student_dashboard')

    channel = Channel.objects.filter(owner=request.user).first()

    if not channel:
        messages.error(request, "Please create a channel first.")
        return redirect('create_channel')
    form = TeacherPlaylistForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        pl = form.save(commit=False)
        pl.channel = channel
        pl.save()
        messages.success(request, "Playlist created!")
        return redirect('teacher_playlists')

    playlists = channel.playlists.prefetch_related('items__video').order_by('-created_at')
    return render(request, 'core/teacher/playlists.html', {
        'channel': channel, 'playlists': playlists, 'form': form
    })


@login_required
def teacher_live_classes(request):
    if not _require_teacher(request):
        return redirect('student_dashboard')

    form = LiveClassForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        subject_name = form.cleaned_data.get('subject_name')
        subject = None
        if subject_name:
            subject, _ = EduSubject.objects.get_or_create(
                name__iexact=subject_name, defaults={'name': subject_name.strip()}
            )
        lc = form.save(commit=False)
        lc.created_by = request.user
        lc.subject = subject
        lc.save()
        messages.success(request, "Live class scheduled!")
        return redirect('teacher_live_classes')

    classes = LiveClass.objects.filter(
        created_by=request.user
    ).order_by('scheduled_at')
    return render(request, 'core/teacher/live_classes.html', {
        'form': form, 'classes': classes
    })


# ===========================================================================
# STUDENT VIEWS
# ===========================================================================

@login_required
def student_dashboard(request):
    """Student EduStream home: top videos, subjects, playlists."""
    # Redirect teachers away from student dashboard
    if _require_teacher(request):
        return redirect('teacher_dashboard')

    top_videos = PlatformVideo.objects.filter(is_public=True).order_by('-likes_count', '-created_at')[:8]
    subjects = EduSubject.objects.all()
    upcoming_classes = LiveClass.objects.filter(
        is_active=True, scheduled_at__gte=timezone.now()
    ).order_by('scheduled_at')[:4]

    liked_ids = set(
        VideoLike.objects.filter(user=request.user).values_list('video_id', flat=True)
    )
    playlists = StudentPlaylist.objects.filter(student=request.user).prefetch_related('items')[:5]

    context = {
        'top_videos': top_videos,
        'subjects': subjects,
        'upcoming_classes': upcoming_classes,
        'liked_ids': liked_ids,
        'playlists': playlists,
        'section': 'home',
    }
    return render(request, 'core/student/dashboard.html', context)


@login_required
def browse_videos(request):
    q = request.GET.get('q', '').strip()
    subject_id = request.GET.get('subject', '')

    videos = PlatformVideo.objects.filter(is_public=True)

    if q:
        videos = videos.filter(
            Q(title__icontains=q) |
            Q(channel__name__icontains=q) |
            Q(subject__name__icontains=q) |
            Q(topic__name__icontains=q) |
            Q(description__icontains=q)
        )
    if subject_id:
        videos = videos.filter(subject_id=subject_id)

    videos = videos.order_by('-likes_count', '-created_at')[:25]

    liked_ids = set(
        VideoLike.objects.filter(user=request.user).values_list('video_id', flat=True)
    )
    subjects = EduSubject.objects.all()

    return render(request, 'core/student/browse_videos.html', {
        'videos': videos,
        'subjects': subjects,
        'q': q,
        'selected_subject': subject_id,
        'liked_ids': liked_ids,
        'section': 'browse',
    })


@login_required
def video_detail(request, video_id):
    video = get_object_or_404(PlatformVideo, id=video_id, is_public=True)

    # Increment view count
    PlatformVideo.objects.filter(id=video_id).update(views_count=video.views_count + 1)

    is_liked = VideoLike.objects.filter(user=request.user, video=video).exists()

    # Related videos (same subject, exclude this video)
    related = PlatformVideo.objects.filter(
        is_public=True, subject=video.subject
    ).exclude(id=video.id).order_by('-likes_count')[:6]

    # Student playlists
    student_playlists = StudentPlaylist.objects.filter(student=request.user)

    # Channel subscription
    is_subscribed = False
    if video.channel:
        is_subscribed = ChannelSubscription.objects.filter(
            user=request.user, channel=video.channel
        ).exists()

    context = {
        'video': video,
        'is_liked': is_liked,
        'related': related,
        'student_playlists': student_playlists,
        'is_subscribed': is_subscribed,
        'section': 'browse',
    }
    return render(request, 'core/student/video_detail.html', context)


@login_required
def browse_notes(request):
    q = request.GET.get('q', '').strip()
    subject_id = request.GET.get('subject', '')

    notes = PlatformNote.objects.all()
    if q:
        notes = notes.filter(
            Q(title__icontains=q) | Q(channel__name__icontains=q) |
            Q(subject__name__icontains=q)
        )
    if subject_id:
        notes = notes.filter(subject_id=subject_id)

    subjects = EduSubject.objects.all()
    return render(request, 'core/student/browse_notes.html', {
        'notes': notes, 'subjects': subjects, 'q': q, 'selected_subject': subject_id,
        'section': 'notes',
    })


@login_required
def search_channels(request):
    q = request.GET.get('q', '').strip()
    channels = Channel.objects.all()
    if q:
        channels = channels.filter(name__icontains=q)

    subscribed_ids = set(
        ChannelSubscription.objects.filter(user=request.user).values_list('channel_id', flat=True)
    )
    return render(request, 'core/student/channels.html', {
        'channels': channels, 'q': q, 'subscribed_ids': subscribed_ids,
        'section': 'channels',
    })


@login_required
def channel_detail(request, channel_id):
    channel = get_object_or_404(Channel, id=channel_id)
    videos = channel.videos.filter(is_public=True).order_by('-likes_count', '-created_at')
    notes = channel.notes.order_by('-created_at')
    playlists = channel.playlists.prefetch_related('items__video')
    is_subscribed = ChannelSubscription.objects.filter(
        user=request.user, channel=channel
    ).exists()
    return render(request, 'core/student/channel_detail.html', {
        'channel': channel, 'videos': videos, 'notes': notes,
        'playlists': playlists, 'is_subscribed': is_subscribed,
        'section': 'channels',
    })


@login_required
def my_playlists(request):
    form = StudentPlaylistForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        pl = form.save(commit=False)
        pl.student = request.user
        pl.save()
        messages.success(request, "Playlist created!")
        return redirect('my_playlists')

    playlists = StudentPlaylist.objects.filter(student=request.user).prefetch_related('items__video')
    return render(request, 'core/student/playlists.html', {
        'playlists': playlists, 'form': form, 'section': 'playlists',
    })


@login_required
def live_classes(request):
    classes = LiveClass.objects.filter(
        is_active=True, scheduled_at__gte=timezone.now()
    ).order_by('scheduled_at')
    past_classes = LiveClass.objects.filter(
        is_active=True, scheduled_at__lt=timezone.now()
    ).order_by('-scheduled_at')[:5]
    return render(request, 'core/student/live_classes.html', {
        'classes': classes, 'past_classes': past_classes, 'section': 'live',
    })


@login_required
def video_action(request, video_id):
    """Handle like and save-to-playlist actions from video detail page."""
    video = get_object_or_404(PlatformVideo, id=video_id)
    action = request.POST.get('action')

    if action == 'like':
        like, created = VideoLike.objects.get_or_create(user=request.user, video=video)
        if not created:
            like.delete()
            PlatformVideo.objects.filter(id=video_id).update(
                likes_count=max(0, video.likes_count - 1)
            )
        else:
            PlatformVideo.objects.filter(id=video_id).update(
                likes_count=video.likes_count + 1
            )
        messages.success(request, 'Video liked!' if created else 'Like removed.')

    elif action == 'save':
        playlist_id = request.POST.get('playlist_id')
        if playlist_id:
            playlist = get_object_or_404(StudentPlaylist, id=playlist_id, student=request.user)
            _, created = StudentPlaylistItem.objects.get_or_create(playlist=playlist, video=video)
            messages.success(request, 'Added to playlist!' if created else 'Already in playlist.')

    return redirect('video_detail', video_id=video_id)


# Public video watch (no login required)
def public_watch(request, video_id):
    video = get_object_or_404(PlatformVideo, id=video_id, is_public=True)
    PlatformVideo.objects.filter(id=video_id).update(views_count=video.views_count + 1)
    return render(request, 'core/public_watch.html', {'video': video})


# ===========================================================================
# API / AJAX ENDPOINTS
# ===========================================================================

@login_required
@require_POST
def api_like_video(request, video_id):
    video = get_object_or_404(PlatformVideo, id=video_id)
    like, created = VideoLike.objects.get_or_create(user=request.user, video=video)
    if not created:
        like.delete()
        PlatformVideo.objects.filter(id=video_id).update(
            likes_count=max(0, video.likes_count - 1)
        )
        liked = False
    else:
        PlatformVideo.objects.filter(id=video_id).update(
            likes_count=video.likes_count + 1
        )
        liked = True

    video.refresh_from_db()
    return JsonResponse({'liked': liked, 'count': video.likes_count})


@login_required
@require_POST
def api_subscribe(request, channel_id):
    channel = get_object_or_404(Channel, id=channel_id)
    sub, created = ChannelSubscription.objects.get_or_create(
        user=request.user, channel=channel
    )
    if not created:
        sub.delete()
        subscribed = False
    else:
        subscribed = True
    return JsonResponse({'subscribed': subscribed, 'count': channel.subscriber_count})


@login_required
@require_POST
def api_playlist_add(request):
    data = json.loads(request.body)
    video_id = data.get('video_id')
    playlist_id = data.get('playlist_id')
    create_name = data.get('create_name', '').strip()

    video = get_object_or_404(PlatformVideo, id=video_id)

    if create_name:
        playlist = StudentPlaylist.objects.create(student=request.user, name=create_name)
    else:
        playlist = get_object_or_404(StudentPlaylist, id=playlist_id, student=request.user)

    _, created = StudentPlaylistItem.objects.get_or_create(playlist=playlist, video=video)
    return JsonResponse({'added': created, 'playlist': playlist.name})


@login_required
@require_POST
def api_playlist_remove(request):
    data = json.loads(request.body)
    video_id = data.get('video_id')
    playlist_id = data.get('playlist_id')

    item = StudentPlaylistItem.objects.filter(
        playlist_id=playlist_id, video_id=video_id, playlist__student=request.user
    ).first()
    if item:
        item.delete()
        return JsonResponse({'removed': True})
    return JsonResponse({'removed': False})


def api_search_videos(request):
    q = request.GET.get('q', '').strip()
    subject = request.GET.get('subject', '')
    qs = PlatformVideo.objects.filter(is_public=True)
    if q:
        qs = qs.filter(
            Q(title__icontains=q) | Q(channel__name__icontains=q) |
            Q(subject__name__icontains=q) | Q(topic__name__icontains=q)
        )
    if subject:
        qs = qs.filter(subject_id=subject)
    qs = qs.order_by('-likes_count')[:20]
    data = [
        {
            'id': str(v.id),
            'title': v.title,
            'channel': v.channel.name,
            'likes': v.likes_count,
            'views': v.views_count,
            'subject': v.subject.name if v.subject else '',
        }
        for v in qs
    ]
    return JsonResponse({'videos': data})


def api_subjects_topics(request, subject_id):
    topics = EduTopic.objects.filter(subject_id=subject_id).values('id', 'name')
    return JsonResponse({'topics': list(topics)})
